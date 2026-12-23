from datetime import timedelta

from fastapi import HTTPException

from app.core.assumptions import DEMO_ZONE, MAX_GPS_ERROR_METRES, PHONE_SILENCE_SECONDS
from app.core.clock import now
from app.core.security import hash_token, new_token, read_zone_token
from app.core.websocket import Hub
from app.repositories.base import Repository


class Presence:
    """Counts phones that joined a zone. Stores a random session only: no name, no number."""

    def __init__(self, sessions: Repository, zones: Repository, hub: Hub, secret: str) -> None:
        self.sessions = sessions
        self._zones = zones
        self._hub = hub
        self._secret = secret

    async def join_by_code(self, token: str, session: str | None) -> tuple[str, str]:
        zone_id = read_zone_token(token, self._secret)
        if zone_id is None:
            raise HTTPException(422, "This QR code is not valid. Please scan the zone's QR again.")
        return await self._join(zone_id, session)

    async def join_by_place(
        self, lng: float, lat: float, accuracy: float, session: str | None
    ) -> tuple[str, str]:
        if accuracy > MAX_GPS_ERROR_METRES:
            raise HTTPException(422, "Your location is not exact enough. Move outdoors and retry.")
        spot = {"type": "Point", "coordinates": [lng, lat]}
        zone = await self._zones.find_one(
            {"mode": "real", "polygon": {"$geoIntersects": {"$geometry": spot}}}
        )
        if zone is None:
            raise HTTPException(422, "You are not inside a zone that counts phones.")
        return await self._join(zone["id"], session)

    async def _join(self, zone_id: str, session: str | None) -> tuple[str, str]:
        if zone_id != DEMO_ZONE:
            raise HTTPException(422, "This zone shows simulated data, so phones cannot join it.")
        # The same browser keeps its session, so a refresh is not a second person.
        session = session or new_token()
        await self.sessions.rows.update_one(
            {"_id": hash_token(session)},
            {"$set": {"zone_id": zone_id, "last_seen": now()}},
            upsert=True,
        )
        await self._tell(zone_id)
        return session, zone_id

    async def heartbeat(self, session: str | None) -> None:
        seen = session and await self.sessions.change(hash_token(session), {"last_seen": now()})
        if not seen:
            raise HTTPException(409, "You are not in a zone. Please join again.")

    async def leave(self, session: str | None) -> None:
        if not session:
            return
        row = await self.sessions.get(hash_token(session))
        if row:
            await self.sessions.remove({"_id": row["id"]})
            await self._tell(row["zone_id"])

    async def count(self, zone_id: str) -> int:
        since = now() - timedelta(seconds=PHONE_SILENCE_SECONDS)
        return await self.sessions.rows.count_documents(
            {"zone_id": zone_id, "last_seen": {"$gt": since}}
        )

    async def _tell(self, zone_id: str) -> None:
        phones = await self.count(zone_id)
        await self._hub.send("presence.updated", {"zone_id": zone_id, "phones": phones})
