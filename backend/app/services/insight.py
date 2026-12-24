import asyncio
import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import HTTPException

from app.ai.hotspots import clusters
from app.core.assumptions import PEOPLE_PER_TEAM
from app.core.clock import now
from app.core.geo import metres
from app.repositories.base import Repository, Row
from app.services.events import Events
from app.services.live import Live

WINDOW = timedelta(minutes=30)
MAX_REPLAY = timedelta(hours=3)


class Insight:
    """Read-only answers for the control room: hotspots, staff needed, replay, model results."""

    def __init__(
        self,
        complaints: Repository,
        teams: Repository,
        states: Repository,
        events: Events,
        live: Live,
    ) -> None:
        self._complaints = complaints
        self._teams = teams
        self._states = states
        self._events = events
        self._live = live

    async def hotspots(self) -> list[Row]:
        at = now()
        rows = await self._complaints.find(
            {"at": {"$gt": at - 2 * WINDOW}, "location": {"$ne": None}}, sort="at", limit=2000
        )
        recent = [row for row in rows if row["at"] > at - WINDOW]
        before = [_spot(row) for row in rows if row["at"] <= at - WINDOW]
        found = []
        groups = await asyncio.to_thread(clusters, [_spot(row) for row in recent])
        for group in groups:
            centre = (group["centre"]["lng"], group["centre"]["lat"])
            earlier = sum(metres(centre, spot) <= 200 for spot in before)
            types = Counter(recent[i]["type"] for i in group["members"])
            trend = "up" if group["count"] > earlier else "down"
            found.append(
                {
                    "centre": group["centre"],
                    "count": group["count"],
                    "count_before": earlier,
                    "trend": "same" if group["count"] == earlier else trend,
                    "main_type": types.most_common(1)[0][0],
                }
            )
        return found

    async def staffing(self) -> list[Row]:
        """Teams each zone will need in 30 minutes, next to the free teams waiting there."""
        free = await self._teams.find({"status": "free"})
        here = Counter(self._live.zone_at(_spot(team)) for team in free)
        rows = []
        for zone_id, state in self._live.current.items():
            if state["people"] is None or state["mode"] != "simulated":
                continue
            soon = max(state["people"], state["forecast"]["30"] if state["forecast"] else 0)
            need = math.ceil(soon / PEOPLE_PER_TEAM)
            rows.append(
                {
                    "zone_id": zone_id,
                    "name": state["name"],
                    "level": state["level"],
                    "people_in_30_minutes": soon,
                    "teams_needed": need,
                    "teams_here": here[zone_id],
                    "teams_missing": max(0, need - here[zone_id]),
                    "simulated": True,
                }
            )
        return sorted(rows, key=lambda row: -row["teams_missing"])

    async def replay(self, start: datetime, end: datetime) -> Row:
        if not timedelta(0) < end - start <= MAX_REPLAY:
            raise HTTPException(422, "Choose a start and an end, at most 3 hours apart.")
        between = {"at": {"$gte": start, "$lte": end}}
        events = await self._events.events.find(between, sort="at", limit=2000)
        frames: dict[datetime, dict] = {}
        for row in await self._states.find(between, sort="at", limit=30_000):
            frames.setdefault(row["at"], {})[row["zone_id"]] = {
                key: row[key] for key in ("people", "level", "score")
            }
        return {
            "replay": True,
            "events": events[::-1],
            "frames": [{"at": at, "zones": frames[at]} for at in sorted(frames)],
        }

    @staticmethod
    def model_results(folder: Path) -> Row:
        """Exactly what the training scripts measured. A missing file is said to be missing."""
        results = {}
        for name in ("forecast", "complaints"):
            path = folder / f"{name}_metrics.json"
            text = path.read_text(encoding="utf-8") if path.exists() else None
            results[name] = json.loads(text) if text else {"status": "Not evaluated yet"}
        return results


def _spot(row: Row) -> tuple[float, float]:
    return tuple(row["location"]["coordinates"])
