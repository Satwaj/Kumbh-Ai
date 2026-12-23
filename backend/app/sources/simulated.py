import zlib

import numpy as np

from app.core.assumptions import RELATIVE_ERROR
from app.core.clock import now
from app.services.simulator import Simulator
from app.sources.base import SourceReading


class SimulatorSource:
    name = "simulator"

    def __init__(self, simulator: Simulator) -> None:
        self.simulator = simulator

    async def latest(self, zone_id: str) -> SourceReading | None:
        people = self.simulator.people.get(zone_id)
        if people is None:
            return None
        return SourceReading(self.name, people, RELATIVE_ERROR[self.name], now(), True)


class TelecomSimSource(SimulatorSource):
    """Shaped like an operator's density API: a rougher number that changes every 5 minutes."""

    name = "telecom_sim"

    async def latest(self, zone_id: str) -> SourceReading | None:
        exact = await super().latest(zone_id)
        if exact is None:
            return None
        seed = zlib.crc32(f"{zone_id}:{self.simulator.minute // 5}".encode())
        noise = float(np.clip(np.random.default_rng(seed).normal(1, 0.08), 0.8, 1.2))
        value = exact.value * noise
        return SourceReading(self.name, value, exact.relative_error, exact.measured_at, True)
