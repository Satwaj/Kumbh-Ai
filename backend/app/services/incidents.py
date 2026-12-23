from fastapi import HTTPException

from app.core.assumptions import URGENCY_WEIGHT
from app.core.clock import now
from app.core.geo import LngLat, lat_lng, metres, point
from app.core.websocket import Hub
from app.repositories.base import Repository, Row, near
from app.services.alerts import Alerts
from app.services.events import Events

TEAM_FOR = {
    "medical": "medical", "sos": "medical", "crowd": "police", "security": "police",
    "traffic": "police", "sanitation": "sanitation", "water": "utility",
    "electricity": "utility", "infrastructure": "utility", "other": "police",
}  # fmt: skip
OPEN = ["new", "assigned", "accepted", "reached"]
NEXT_STEP = {"accepted": "assigned", "reached": "accepted", "resolved": "reached"}


def priority(urgency: str, zone_score: float, free_share: float, minutes_old: float) -> float:
    """0 to 100. More urgent, riskier, scarcer and newer goes first."""
    recency = max(0.0, 1 - minutes_old / 60)
    value = (
        0.35 * URGENCY_WEIGHT[urgency]
        + 0.30 * zone_score / 100
        + 0.20 * (1 - free_share)
        + 0.15 * recency
    )
    return round(100 * value, 1)


class Incidents:
    def __init__(
        self, rows: Repository, teams: Repository, alerts: Alerts, events: Events, hub: Hub
    ) -> None:
        self.rows = rows
        self.teams = teams
        self._alerts = alerts
        self._events = events
        self._hub = hub

    async def create(
        self, kind: str, urgency: str, zone_id: str | None, at: LngLat | None, **extra: object
    ) -> Row:
        incident = await self.rows.add(
            {
                "type": kind, "urgency": urgency, "zone_id": zone_id,
                "location": point(*at) if at else None, "status": "new", "report_count": 1,
                "team_id": None, "created_at": now(), **extra,
            }
        )  # fmt: skip
        await self._events.add(
            "incident_created", zone_id, {"incident_id": incident["id"], "type": kind}
        )
        await self._hub.send("incident.created", self.view(incident))
        # A crowd incident comes from an alert, so it must not raise a second one.
        if urgency in {"high", "critical"} and kind != "crowd":
            await self._alerts.incident(incident)
        return incident

    async def from_crowd_alert(self, alert: Row, zone: Row) -> Row:
        place = tuple(zone["centre"]["coordinates"]) if zone["centre"] else None
        urgency = "critical" if alert["level"] == "critical" else "high"
        incident = await self.create(
            "crowd",
            urgency,
            zone["id"],
            place,
            text=alert["title"],
            simulated=alert["simulated"],
        )
        return await self._alerts.rows.change(alert["id"], {"incident_id": incident["id"]})

    async def show(self, incident_id: str, user: Row) -> Row:
        incident = await self._must_get(incident_id)
        if user["role"] == "field" and incident["team_id"] != user.get("team_id"):
            raise HTTPException(403, "This task belongs to another team.")
        return self.view(incident)

    async def update(self, incident_id: str, changes: Row) -> Row:
        incident = await self.rows.change(incident_id, changes)
        if incident is None:
            raise HTTPException(404, "This incident does not exist.")
        await self._hub.send("incident.updated", self.view(incident))
        return incident

    async def open_by_zone(self) -> dict[str, list[str]]:
        """Urgency of every open incident. Crowd ones are left out: the crowd is already scored."""
        found: dict[str, list[str]] = {}
        for row in await self.rows.find({"status": {"$in": OPEN}, "type": {"$ne": "crowd"}}):
            if row["zone_id"]:
                found.setdefault(row["zone_id"], []).append(row["urgency"])
        return found

    async def worklist(self, where: Row, scores: dict[str, float], limit: int, skip: int) -> Row:
        page = await self.rows.page(where, sort="created_at", limit=limit, skip=skip)
        total = await self.teams.rows.count_documents({})
        free = await self.teams.rows.count_documents({"status": "free"})
        at = now()
        items = []
        for row in page["items"]:
            minutes = (at - row["created_at"]).total_seconds() / 60
            score = scores.get(row["zone_id"], 0)
            rank = priority(row["urgency"], score, free / total if total else 0, minutes)
            items.append({**self.view(row), "priority": rank})
        page["items"] = sorted(items, key=lambda row: -row["priority"])
        return page

    @staticmethod
    def view(incident: Row) -> Row:
        hidden = {"device_hash", "location"}
        shown = {key: value for key, value in incident.items() if key not in hidden}
        return {**shown, "location": lat_lng(incident["location"])}

    async def suggestions(self, incident_id: str) -> list[Row]:
        """The 3 nearest free teams of the right kind."""
        incident = await self._must_get(incident_id)
        where: Row = {"status": "free", "type": TEAM_FOR[incident["type"]]}
        spot = tuple(incident["location"]["coordinates"]) if incident["location"] else None
        if spot:
            where["location"] = near(*spot, max_metres=60_000)
        teams = await self.teams.find(where, limit=3)
        return [
            {
                "id": team["id"], "name": team["name"], "type": team["type"],
                "location": lat_lng(team["location"]),
                "metres": round(metres(spot, tuple(team["location"]["coordinates"])))
                if spot else None,
            }
            for team in teams
        ]  # fmt: skip

    async def assign(self, incident_id: str, team_id: str, user: Row) -> Row:
        await self._must_get(incident_id)
        # The database changes the team only while it is free, so two admins cannot both win.
        team = await self.teams.change(
            team_id, {"status": "busy", "incident_id": incident_id}, {"status": "free"}
        )
        if team is None:
            raise HTTPException(409, "This team is no longer free. Please choose another.")
        incident = await self.rows.change(
            incident_id,
            {"status": "assigned", "team_id": team_id, "assigned_at": now()},
            {"status": "new"},
        )
        if incident is None:
            await self._free(team_id)
            raise HTTPException(409, "This incident already has a team.")
        await self._events.add(
            "team_assigned", incident["zone_id"], {"incident_id": incident_id, "team": team["name"]}
        )
        await self._events.did(user, "assign_team", incident_id)
        await self._alerts.follow_incident(incident_id, "assigned")
        await self._hub.send("incident.updated", self.view(incident))
        await self._hub.send("team.updated", self.team_view(team))
        return self.view(incident)

    async def step(self, incident_id: str, step: str, user: Row) -> Row:
        """A field team moves its own task: accepted, reached, resolved."""
        incident = await self._must_get(incident_id)
        if user["role"] == "field" and incident["team_id"] != user.get("team_id"):
            raise HTTPException(403, "This task belongs to another team.")
        # An admin may close anything that is open; a team goes step by step.
        closing = user["role"] == "admin" and step == "resolved"
        allowed = OPEN if closing else [NEXT_STEP[step]]
        moved = await self.rows.change(
            incident_id, {"status": step, f"{step}_at": now()}, {"status": {"$in": allowed}}
        )
        if moved is None:
            raise HTTPException(409, f"This task cannot move from {incident['status']} to {step}.")
        if step == "resolved":
            if moved["team_id"]:
                await self._free(moved["team_id"])
            await self._alerts.follow_incident(incident_id, "resolved")
        await self._events.add(f"incident_{step}", moved["zone_id"], {"incident_id": incident_id})
        await self._hub.send("incident.updated", self.view(moved))
        return self.view(moved)

    async def _free(self, team_id: str) -> None:
        team = await self.teams.change(team_id, {"status": "free", "incident_id": None})
        if team:
            await self._hub.send("team.updated", self.team_view(team))

    @staticmethod
    def team_view(team: Row) -> Row:
        return {**team, "location": lat_lng(team["location"])}

    async def _must_get(self, incident_id: str) -> Row:
        incident = await self.rows.get(incident_id)
        if incident is None:
            raise HTTPException(404, "This incident does not exist.")
        return incident
