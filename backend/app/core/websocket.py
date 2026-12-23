import asyncio
from typing import Any

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder

from app.core.clock import now


class Hub:
    """Sends live updates to every signed-in admin and field screen."""

    def __init__(self) -> None:
        self._screens: dict[WebSocket, str] = {}

    def add(self, screen: WebSocket, role: str) -> None:
        self._screens[screen] = role

    def remove(self, screen: WebSocket) -> None:
        self._screens.pop(screen, None)

    async def send(self, kind: str, data: Any) -> None:
        message = jsonable_encoder({"type": kind, "data": data, "at": now()})
        await asyncio.gather(*(self._send_one(s, message) for s in list(self._screens)))

    async def _send_one(self, screen: WebSocket, message: dict) -> None:
        try:
            # One slow phone must not hold up everyone else.
            await asyncio.wait_for(screen.send_json(message), timeout=2)
        except Exception:
            self.remove(screen)
