import asyncio
from datetime import timedelta

from fastapi import HTTPException

from app.ai.nlp import URGENCIES, ComplaintReader, is_similar
from app.core.clock import now
from app.core.geo import LngLat, point
from app.core.security import hash_token, new_code, new_token
from app.repositories.base import Repository, Row, near
from app.services.incidents import OPEN, Incidents
from app.services.live import Live

SAME_PLACE_METRES = 150
SAME_TIME = timedelta(minutes=30)


class Complaints:
    def __init__(self, rows: Repository, incidents: Incidents, live: Live) -> None:
        self.rows = rows
        self._incidents = incidents
        self._live = live
        self.reader = ComplaintReader(None)  # knows emergency words; the model comes later

    async def report(self, text: str, spot: LngLat | None, zone_id: str | None) -> Row:
        if zone_id and zone_id not in self._live.zones:
            raise HTTPException(422, "This zone does not exist.")
        if spot:
            zone_id = self._live.zone_at(spot) or zone_id
        elif zone_id and self._live.zones[zone_id]["centre"]:
            spot = tuple(self._live.zones[zone_id]["centre"]["coordinates"])
        result = await asyncio.to_thread(self.reader.read, text)

        incident = await self._same_problem(text, result, spot)
        if incident:
            worse = max(incident["urgency"], result["urgency"], key=URGENCIES.index)
            incident = await self._incidents.update(
                incident["id"], {"$inc": {"report_count": 1}, "$set": {"urgency": worse}}
            )
        else:
            incident = await self._incidents.create(
                result["type"], result["urgency"], zone_id, spot, text=text,
                confidence=result["confidence"], needs_review=result["needs_review"],
            )  # fmt: skip

        code = new_code()
        await self.rows.add(
            {
                "text": text,
                **result,
                "location": point(*spot) if spot else None,
                "zone_id": zone_id,
                "incident_id": incident["id"],
                "tracking_hash": hash_token(code),
                "at": now(),
            }
        )
        return {"tracking_code": code, "status": incident["status"], **result}

    async def _same_problem(self, text: str, result: Row, spot: LngLat | None) -> Row | None:
        # Two medical reports may be two people, so they are never joined by a computer.
        if spot is None or result["type"] == "medical":
            return None
        nearby = await self._incidents.rows.find(
            {
                "type": result["type"],
                "status": {"$in": OPEN},
                "created_at": {"$gt": now() - SAME_TIME},
                "location": near(*spot, max_metres=SAME_PLACE_METRES),
            },
            limit=20,
        )
        return next((row for row in nearby if is_similar(text, row.get("text", ""))), None)

    async def status(self, code: str) -> Row:
        complaint = await self.rows.find_one({"tracking_hash": hash_token(code.upper())})
        if complaint is None:
            raise HTTPException(404, "No report has this code. Please check it.")
        incident = await self._incidents.rows.get(complaint["incident_id"])
        return {
            "type": incident["type"],
            "urgency": incident["urgency"],
            "status": incident["status"],
            "reported_at": complaint["at"],
        }

    async def sos(self, spot: LngLat | None, device: str | None) -> tuple[Row, str]:
        """One tap for help. The same phone tapping again updates its open call."""
        device = device or new_token()
        zone_id = self._live.zone_at(spot) if spot else None
        open_call = await self._incidents.rows.find_one(
            {"device_hash": hash_token(device), "status": {"$in": OPEN}}
        )
        if open_call:
            changes: Row = {"$inc": {"report_count": 1}}
            if spot:
                changes["$set"] = {"location": point(*spot), "zone_id": zone_id}
            incident = await self._incidents.update(open_call["id"], changes)
        else:
            incident = await self._incidents.create(
                "sos", "critical", zone_id, spot, text="SOS", device_hash=hash_token(device)
            )
        return {"id": incident["id"], "status": incident["status"]}, device
