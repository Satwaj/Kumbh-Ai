from datetime import datetime

from app.core.assumptions import RELATIVE_ERROR
from app.sources.base import SourceReading


class CameraSource:
    """The newest smoothed count of the running camera. Kept in memory only."""

    name = "camera"

    def __init__(self) -> None:
        self._counts: dict[str, tuple[int, datetime]] = {}

    def report(self, zone_id: str, people: int, at: datetime) -> None:
        self._counts[zone_id] = (people, at)

    def stop(self, zone_id: str) -> None:
        self._counts.pop(zone_id, None)

    async def latest(self, zone_id: str) -> SourceReading | None:
        if zone_id not in self._counts:
            return None
        people, at = self._counts[zone_id]
        return SourceReading(self.name, people, RELATIVE_ERROR[self.name], at, False)
