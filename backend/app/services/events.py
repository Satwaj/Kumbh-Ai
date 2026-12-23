from app.core.clock import now
from app.repositories.base import Repository, Row


class Events:
    """The diary behind incident replay, and the audit log of who did what."""

    def __init__(self, events: Repository, audit: Repository) -> None:
        self.events = events
        self.audit = audit

    async def add(self, kind: str, zone_id: str | None, data: Row) -> None:
        await self.events.add({"type": kind, "zone_id": zone_id, "data": data, "at": now()})

    async def did(self, user: Row, action: str, target: str) -> None:
        await self.audit.add(
            {"user_id": user["id"], "action": action, "target": target, "at": now()}
        )
