from fastapi import HTTPException

from app.core.clock import now
from app.core.geo import LngLat, lat_lng, point
from app.core.security import hash_token, new_token
from app.core.websocket import Hub
from app.repositories.base import Repository, Row


class Bands:
    """A QR band for children and elders. The QR holds a random token and nothing else."""

    def __init__(self, rows: Repository, hub: Hub) -> None:
        self.rows = rows
        self._hub = hub

    async def create(self, owner: Row, first_name: str, contact: str) -> Row:
        if await self.rows.rows.count_documents({"owner_id": owner["id"], "active": True}) >= 10:
            raise HTTPException(409, "You already have 10 bands. Please switch one off first.")
        token = new_token()
        band = await self.rows.add(
            {
                "owner_id": owner["id"], "token_hash": hash_token(token), "first_name": first_name,
                "contact": contact, "active": True, "last_scan": None, "created_at": now(),
            }
        )  # fmt: skip
        # Shown this one time. Only its hash is stored.
        return {"id": band["id"], "first_name": first_name, "token": token}

    async def mine(self, owner: Row) -> list[Row]:
        rows = await self.rows.find({"owner_id": owner["id"], "active": True})
        return [{"id": r["id"], "first_name": r["first_name"], "last_scan": _scan(r)} for r in rows]

    async def switch_off(self, band_id: str, owner: Row) -> None:
        # The owner is part of the search, so another person's band looks like no band.
        gone = await self.rows.remove({"_id": band_id, "owner_id": owner["id"]})
        if not gone:
            raise HTTPException(404, "This band does not exist.")

    async def scan(self, token: str, spot: LngLat | None) -> Row:
        """What a finder may know: the first name and where to go. Never the family's number."""
        band = await self.rows.find_one({"token_hash": hash_token(token), "active": True})
        if band is None:
            raise HTTPException(404, "This band is not active.")
        if spot:
            scan = {"at": now(), "location": point(*spot)}
            await self.rows.change(band["id"], {"last_scan": scan})
            await self._hub.send("band.scanned", {"id": band["id"]})
        return {
            "first_name": band["first_name"],
            "message": "Please stay with this person and contact the help desk.",
            "location_shared": spot is not None,
        }

    async def scans(self) -> list[Row]:
        """For the help desk: who was found, where, and whom to call."""
        rows = await self.rows.find(
            {"active": True, "last_scan": {"$ne": None}}, sort="last_scan.at", limit=50
        )
        return [
            {
                "id": r["id"], "first_name": r["first_name"], "contact": r["contact"],
                "last_scan": _scan(r),
            }
            for r in rows
        ]  # fmt: skip


def _scan(band: Row) -> Row | None:
    scan = band["last_scan"]
    return scan and {"at": scan["at"], "location": lat_lng(scan["location"])}
