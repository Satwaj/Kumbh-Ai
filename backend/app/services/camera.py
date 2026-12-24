import asyncio
import io
import time
from collections import deque
from collections.abc import Awaitable, Callable
from statistics import median_high

import cv2
import numpy as np
from PIL import Image

from app.ai.vision import PeopleFinder, inside
from app.core.clock import now
from app.repositories.base import Row
from app.sources.camera import CameraSource

MAX_FRAME_BYTES = 600_000
MAX_SIDE = 1920
SMOOTH_OVER = 5

Send = Callable[[Row], Awaitable[None]]


def read_frame(data: bytes) -> np.ndarray | None:
    """The pixels of one JPEG, or None when it is not a normal camera picture."""
    if len(data) > MAX_FRAME_BYTES:
        return None
    try:
        # Reads only the header, so a tiny file that claims to be huge is stopped here.
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as header:
            if max(header.size) > MAX_SIDE:
                return None
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


class CameraRun:
    """One open camera page. Works on the newest frame only; frames are never stored."""

    def __init__(self, finder: PeopleFinder, source: CameraSource, send: Send) -> None:
        self._finder = finder
        self._source = source
        self._send = send
        self._newest: bytes | None = None
        self._arrived = asyncio.Event()
        self._counts: deque[int] = deque(maxlen=SMOOTH_OVER)
        self._times: deque[float] = deque(maxlen=10)
        self.dropped = 0
        self.zone_id: str | None = None
        self.area: list[tuple[float, float]] = []
        self.area_m2: float | None = None

    def set_up(self, zone_id: str | None, area: list, area_m2: float | None) -> None:
        """`zone_id` is None while the count must not be used, for example for a video file."""
        if self.zone_id and self.zone_id != zone_id:
            self._source.stop(self.zone_id)
        self.zone_id, self.area, self.area_m2 = zone_id, area, area_m2
        self._counts.clear()

    def frame(self, data: bytes) -> None:
        if self._newest is not None:
            self.dropped += 1  # still busy: the older waiting frame is thrown away
        self._newest = data
        self._arrived.set()

    async def work(self) -> None:
        while True:
            await self._arrived.wait()
            self._arrived.clear()
            data, self._newest = self._newest, None
            if data is not None:
                await self._send(await self._count(data))

    async def _count(self, data: bytes) -> Row:
        started = time.perf_counter()
        picture = await asyncio.to_thread(read_frame, data)
        if picture is None:
            return {"error": "This picture could not be read."}
        boxes = await asyncio.to_thread(self._finder.find, picture)
        counted = inside(self.area, boxes)
        self._counts.append(sum(counted))
        # The middle of the last 5 counts, so one bad frame does not make the number jump. With an
        # even number of counts the higher of the two middle ones is the careful choice.
        people = median_high(self._counts)
        if self.zone_id:
            self._source.report(self.zone_id, people, now())
        self._times.append(time.perf_counter())
        return {
            "people": people,
            "in_this_frame": sum(counted),
            "boxes": [
                {"x": b.x, "y": b.y, "w": b.width, "h": b.height, "score": b.score, "counted": c}
                for b, c in zip(boxes, counted, strict=True)
            ],
            "per_m2": round(people / self.area_m2, 2) if self.area_m2 else None,
            "milliseconds": round((time.perf_counter() - started) * 1000),
            "frames_per_second": self._speed(),
            "dropped": self.dropped,
            "used_for": self.zone_id,
        }

    def _speed(self) -> float | None:
        if len(self._times) < 2:
            return None
        return round((len(self._times) - 1) / (self._times[-1] - self._times[0]), 1)

    def stop(self) -> None:
        if self.zone_id:
            self._source.stop(self.zone_id)
