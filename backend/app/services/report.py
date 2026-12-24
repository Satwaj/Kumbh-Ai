from collections import Counter
from datetime import datetime, timedelta
from statistics import median

from app.core.clock import now
from app.repositories.base import Repository, Row
from app.services.events import Events
from app.services.live import Live
from app.services.risk import LEVELS

MOMENTS = {
    "scenario_started", "level_changed", "alert_escalated", "plan_accepted", "team_assigned",
    "incident_resolved", "missing_person_reported", "found_person_reported", "person_found",
}  # fmt: skip
MOST_MOMENTS = 60


class ShiftReport:
    """What happened in the last hours, for the officer who takes over. It changes nothing."""

    def __init__(
        self, alerts: Repository, incidents: Repository, states: Repository, events: Events,
        live: Live,
    ) -> None:  # fmt: skip
        self._alerts = alerts
        self._incidents = incidents
        self._states = states
        self._events = events
        self._live = live

    async def make(self, hours: int) -> Row:
        end = now()
        start = end - timedelta(hours=hours)
        since = {"created_at": {"$gte": start}}
        alerts = await self._alerts.find(since)
        incidents = await self._incidents.find(since)
        events = await self._events.events.find({"at": {"$gte": start}}, sort="at", limit=5000)
        return {
            "start": start,
            "end": end,
            # Two columns, because real and simulated events are never one number.
            **{
                name: {
                    "alerts": _alert_numbers([a for a in alerts if _is_simulated(a) is simulated]),
                    "incidents": _incident_numbers(
                        [i for i in incidents if _is_simulated(i) is simulated]
                    ),
                }
                for name, simulated in (("real", False), ("simulated", True))
            },
            "zones": await self._busiest(start),
            "counts": Counter(event["type"] for event in events),
            "moments": [e for e in events if _matters(e)][:MOST_MOMENTS][::-1],
        }

    async def _busiest(self, start: datetime) -> list[Row]:
        """The fullest moment of every zone, worked out by the database."""
        steps = [
            {"$match": {"at": {"$gte": start}, "people": {"$ne": None}}},
            {"$sort": {"people": -1, "at": 1}},
            {"$group": {
                "_id": "$zone_id", "people": {"$first": "$people"}, "at": {"$first": "$at"},
                "levels": {"$addToSet": "$level"},
            }},
        ]  # fmt: skip
        rows = await self._states.summary(steps)
        found = {row["id"]: row for row in rows}
        return [
            {
                "zone_id": zone["id"],
                "name": zone["name"],
                "simulated": zone["mode"] == "simulated",
                "safe_capacity": zone["safe_capacity"],
                "most_people": row["people"] if row else None,
                "at": row["at"] if row else None,
                "worst_level": _worst(row["levels"]) if row else "no_data",
            }
            for zone in self._live.zones.values()
            for row in [found.get(zone["id"])]
        ]


def _worst(levels: list[str]) -> str:
    known = [level for level in levels if level in LEVELS]
    return max(known, key=LEVELS.index, default="no_data")


def _is_simulated(row: Row) -> bool:
    return bool(row.get("simulated"))


def _matters(event: Row) -> bool:
    if event["type"] == "level_changed":
        return event["data"]["to"] == "critical"
    return event["type"] in MOMENTS


def _minutes(pairs: list[tuple[datetime, datetime | None]]) -> float | None:
    """The middle waiting time. One forgotten alert would spoil an average."""
    waits = [(end - start).total_seconds() / 60 for start, end in pairs if end]
    return round(median(waits), 1) if waits else None


def _alert_numbers(alerts: list[Row]) -> Row:
    def answered(alert: Row) -> datetime | None:
        return next((step["at"] for step in alert["timeline"] if step["status"] != "new"), None)

    return {
        "total": len(alerts),
        "critical": sum(alert["level"] == "critical" for alert in alerts),
        "not_answered": sum(alert["status"] == "new" for alert in alerts),
        "escalated": sum(bool(alert.get("escalated_at")) for alert in alerts),
        "minutes_to_answer": _minutes([(a["created_at"], answered(a)) for a in alerts]),
    }


def _incident_numbers(incidents: list[Row]) -> Row:
    return {
        "total": len(incidents),
        "done": sum(incident["status"] == "resolved" for incident in incidents),
        "by_type": dict(Counter(incident["type"] for incident in incidents).most_common()),
        "minutes_to_reach": _minutes([(i["created_at"], i.get("reached_at")) for i in incidents]),
    }
