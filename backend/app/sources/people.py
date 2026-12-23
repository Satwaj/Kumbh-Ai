from datetime import timedelta

from app.core.assumptions import DEMO_ZONE, PHONE_SILENCE_SECONDS, RELATIVE_ERROR
from app.core.clock import now
from app.repositories.base import Repository
from app.sources.base import SourceReading


class PhoneSource:
    """Phones that joined a zone and are still sending a heartbeat."""

    name = "phone"

    def __init__(self, sessions: Repository) -> None:
        self._sessions = sessions

    async def latest(self, zone_id: str) -> SourceReading | None:
        if zone_id != DEMO_ZONE:
            # Elsewhere we would need the share of people who use the app. Nobody has measured it.
            return None
        at = now()
        since = at - timedelta(seconds=PHONE_SILENCE_SECONDS)
        # Uses last_seen, because MongoDB may delete old sessions a minute late.
        count = await self._sessions.rows.count_documents(
            {"zone_id": zone_id, "last_seen": {"$gt": since}}
        )
        return SourceReading(self.name, count, RELATIVE_ERROR["phone_demo"], at, False)


class ReportSource:
    """The newest approximate count sent by a volunteer."""

    name = "report"

    def __init__(self, readings: Repository) -> None:
        self._readings = readings

    async def latest(self, zone_id: str) -> SourceReading | None:
        rows = await self._readings.find(
            {"zone_id": zone_id, "source": "report"}, sort="at", limit=1
        )
        if not rows:
            return None
        return SourceReading(
            self.name, rows[0]["value"], RELATIVE_ERROR[self.name], rows[0]["at"], False
        )
