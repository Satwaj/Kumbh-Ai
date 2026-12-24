from datetime import datetime, timedelta

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app.core.assumptions import ESCALATE_AFTER
from app.core.clock import now
from app.core.websocket import Hub
from app.repositories.base import Repository, Row
from app.services.events import Events
from app.services.notify import Mailer
from app.services.risk import LEVELS

OPEN = ["new", "acknowledged", "assigned"]


class Alerts:
    def __init__(self, rows: Repository, hub: Hub, events: Events, mailer: Mailer) -> None:
        self.rows = rows
        self._hub = hub
        self._events = events
        self._mailer = mailer

    async def crowd(self, zone: Row, level: str, reasons: Row) -> Row:
        title = f"{zone['name']} is {level}"
        simulated = zone["mode"] == "simulated"
        return await self._raise(
            f"crowd:{zone['id']}", "crowd", zone["id"], level, title, reasons, None, simulated
        )

    async def incident(self, incident: Row) -> Row:
        title = f"{incident['type'].title()} help needed"
        return await self._raise(
            f"incident:{incident['id']}", incident["type"], incident["zone_id"],
            incident["urgency"], title, {}, incident["id"], incident.get("simulated", False),
        )  # fmt: skip

    async def _raise(
        self, key: str, kind: str, zone_id: str | None, level: str, title: str,
        reasons: Row, incident_id: str | None, simulated: bool,
    ) -> Row:  # fmt: skip
        at = now()
        row = {
            "open_key": key, "type": kind, "zone_id": zone_id, "level": level, "title": title,
            "reasons": reasons, "incident_id": incident_id, "simulated": simulated,
            "status": "new", "created_at": at, "timeline": [{"status": "new", "at": at}],
        }  # fmt: skip
        try:
            alert = await self.rows.add(row)
        except DuplicateKeyError:
            return await self._raise_level(key, level, title, reasons)
        await self._events.add("alert_created", zone_id, {"alert_id": alert["id"], "title": title})
        await self._hub.send("alert.created", alert)
        if level == "critical":
            note = "This is simulated data.\n" if simulated else ""
            self._mailer.alert(f"Critical: {title}", f"{note}Open the control room to respond.")
        return alert

    async def _raise_level(self, key: str, level: str, title: str, reasons: Row) -> Row:
        alert = await self.rows.find_one({"open_key": key})
        if alert and LEVELS.index(level) > LEVELS.index(alert["level"]):
            changes = {"level": level, "title": title, "reasons": reasons}
            alert = await self.rows.change(alert["id"], changes)
            await self._hub.send("alert.updated", alert)
            if level == "critical":
                self._mailer.alert(f"Critical: {title}", "Open the control room to respond.")
        return alert

    async def escalate(self, at: datetime) -> None:
        """An alert nobody has answered is raised once more, louder."""
        for level, seconds in ESCALATE_AFTER.items():
            forgotten = {
                "status": "new", "level": level, "escalated_at": None,
                "created_at": {"$lt": at - timedelta(seconds=seconds)},
            }  # fmt: skip
            for row in await self.rows.find(forgotten):
                # Somebody may answer at this very moment, so the database checks again.
                alert = await self.rows.change(row["id"], {"escalated_at": at}, forgotten)
                if alert is None:
                    continue
                data = {"alert_id": alert["id"], "title": alert["title"]}
                await self._events.add("alert_escalated", alert["zone_id"], data)
                await self._hub.send("alert.updated", alert)
                note = "This is simulated data.\n" if alert["simulated"] else ""
                self._mailer.alert(
                    f"Nobody has answered: {alert['title']}",
                    f"{note}This alert is still waiting. Open the control room to respond.",
                )

    async def move(self, alert_id: str, status: str, user_id: str | None = None) -> Row:
        """Alerts only move forward: new, acknowledged, assigned, resolved."""
        before = [*OPEN, "resolved"][: [*OPEN, "resolved"].index(status)]
        step = {"status": status, "at": now(), "by": user_id}
        changes: Row = {"$set": {"status": status}, "$push": {"timeline": step}}
        if status == "resolved":
            changes["$unset"] = {"open_key": ""}
        alert = await self.rows.change(alert_id, changes, {"status": {"$in": before}})
        if alert is None:
            if await self.rows.get(alert_id) is None:
                raise HTTPException(404, "This alert does not exist.")
            raise HTTPException(409, f"This alert is already past '{status}'.")
        await self._events.add(f"alert_{status}", alert["zone_id"], {"alert_id": alert_id})
        await self._hub.send("alert.updated", alert)
        return alert

    async def follow_incident(self, incident_id: str, status: str) -> None:
        """Keeps the alert in step when its incident moves."""
        alert = await self.rows.find_one({"incident_id": incident_id, "status": {"$in": OPEN}})
        if alert and alert["status"] != status:
            await self.move(alert["id"], status)
