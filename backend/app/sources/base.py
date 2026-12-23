from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class SourceReading:
    source: str
    value: float
    relative_error: float
    measured_at: datetime
    is_simulated: bool


class CrowdSource(Protocol):
    """Anything that can say how many people are in a zone. The camera will be one more of these."""

    name: str

    async def latest(self, zone_id: str) -> SourceReading | None: ...
