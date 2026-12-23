import asyncio
from datetime import timedelta

from fastapi import HTTPException

from app.ai.faces import SAME_PERSON, FaceReader, similarity
from app.core.clock import now
from app.core.security import hash_token, new_code
from app.core.websocket import Hub
from app.repositories.base import Repository, Row
from app.services.events import Events
from app.services.notify import Mailer
from app.services.photos import safe_photo

KEEP = timedelta(days=7)
OTHER = {"missing": "found", "found": "missing"}


class LostAndFound:
    def __init__(
        self, cases: Repository, photos: Repository, faces: FaceReader, events: Events,
        hub: Hub, mailer: Mailer,
    ) -> None:  # fmt: skip
        self.cases = cases
        self.photos = photos
        self.faces = faces
        self._events = events
        self._hub = hub
        self._mailer = mailer

    async def open_case(self, kind: str, photo: bytes, details: Row) -> Row:
        """`kind` is "missing" (from the family) or "found" (from a finder)."""
        clean, pixels = await asyncio.to_thread(safe_photo, photo)
        vector = None
        if self.faces.is_ready:
            count, vector = await asyncio.to_thread(self.faces.read, pixels)
            if vector is None:
                problem = "No face is visible" if count == 0 else "More than one face is visible"
                raise HTTPException(422, f"{problem}. Please send a clear photo of one person.")
        at = now()
        stored = await self.photos.add({"jpeg": clean, "delete_after": at + KEEP})
        code = new_code()
        case = await self.cases.add(
            {
                "kind": kind,
                "details": details,
                "photo_id": stored["id"],
                "face_vector": vector,
                "code_hash": hash_token(code),
                "status": "open",
                "match_id": None,
                "created_at": at,
                "delete_after": at + KEEP,
            }
        )
        await self._events.add(f"{kind}_person_reported", None, {"case_id": case["id"]})
        await self._hub.send("lost.updated", {"id": case["id"], "kind": kind, "status": "open"})
        return {"code": code, "status": "open", "face_check": vector is not None}

    async def status(self, code: str) -> Row:
        """What the family sees: no photo and no match, only whether to call the help desk."""
        case = await self.cases.find_one({"code_hash": hash_token(code.upper())})
        if case is None or case["delete_after"] < now():
            raise HTTPException(404, "No case has this code. Please check it.")
        return {"kind": case["kind"], "status": case["status"], "reported_at": case["created_at"]}

    async def listing(self, limit: int, skip: int) -> Row:
        where = {"delete_after": {"$gt": now()}}
        page = await self.cases.page(where, sort="created_at", limit=limit, skip=skip)
        page["items"] = [self.view(case) for case in page["items"]]
        return page

    @staticmethod
    def view(case: Row) -> Row:
        hidden = {"face_vector", "code_hash"}
        return {key: value for key, value in case.items() if key not in hidden}

    async def matches(self, case_id: str, user: Row) -> Row:
        """The 5 most similar open cases of the other kind. An officer must decide."""
        case = await self._open(case_id)
        await self._events.did(user, "view_face_matches", case_id)
        if case["face_vector"] is None:
            return {"available": False, "items": []}
        others = await self.cases.find(
            {
                "kind": OTHER[case["kind"]],
                "status": "open",
                "face_vector": {"$ne": None},
                "delete_after": {"$gt": now()},
            },
            limit=2000,
        )
        scored = [(similarity(case["face_vector"], o["face_vector"]), o) for o in others]
        best = sorted((s for s in scored if s[0] >= SAME_PERSON), key=lambda s: -s[0])[:5]
        return {
            "available": True,
            "items": [{**self.view(other), "similarity": round(s, 2)} for s, other in best],
            "note": "Possible matches only. Check clothes, age and place before you confirm.",
        }

    async def confirm(self, case_id: str, match_id: str, user: Row) -> Row:
        case, match = await self._open(case_id), await self._open(match_id)
        if {case["kind"], match["kind"]} != {"missing", "found"}:
            raise HTTPException(422, "Choose one missing and one found person.")
        for mine, other in ((case_id, match_id), (match_id, case_id)):
            await self.cases.change(mine, {"status": "matched", "match_id": other})
        await self._events.did(user, "confirm_face_match", f"{case_id}+{match_id}")
        await self._events.add("person_found", None, {"case_id": case_id})
        await self._hub.send("lost.updated", {"id": case_id, "status": "matched"})
        family = case if case["kind"] == "missing" else match
        if family["details"].get("email"):
            self._mailer.send(
                family["details"]["email"],
                "News about your missing person report",
                "Our help desk may have found the person. Please contact the help desk now.",
            )
        return self.view(await self.cases.get(case_id))

    async def close(self, case_id: str, user: Row) -> Row:
        """Closing removes the photos, the face numbers and the family's contact at once."""
        case = await self.cases.get(case_id)
        if case is None:
            raise HTTPException(404, "This case does not exist.")
        for row in (case, await self.cases.get(case["match_id"]) if case["match_id"] else None):
            if row:
                await self.photos.remove({"_id": row["photo_id"]})
                gone = {"status": "closed", "face_vector": None, "photo_id": None, "details": {}}
                await self.cases.change(row["id"], gone)
        await self._events.did(user, "close_lost_case", case_id)
        await self._hub.send("lost.updated", {"id": case_id, "status": "closed"})
        return self.view(await self.cases.get(case_id))

    async def photo(self, case_id: str, user: Row) -> bytes:
        case = await self.cases.get(case_id)
        stored = await self.photos.get(case["photo_id"]) if case and case["photo_id"] else None
        if stored is None or stored["delete_after"] < now():
            raise HTTPException(404, "This photo has been deleted.")
        await self._events.did(user, "view_lost_photo", case_id)
        return stored["jpeg"]

    async def _open(self, case_id: str) -> Row:
        case = await self.cases.get(case_id)
        if case is None or case["delete_after"] < now():
            raise HTTPException(404, "This case does not exist.")
        if case["status"] != "open":
            raise HTTPException(409, "This case is no longer open.")
        return case
