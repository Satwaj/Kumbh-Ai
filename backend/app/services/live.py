"""The live picture: reads every source, joins them, scores the risk and tells the screens."""

import asyncio
import logging
from collections import deque

from fastapi import HTTPException

from app.ai.forecast import HISTORY_MINUTES, HORIZONS, Forecaster, features
from app.core.clock import now
from app.core.geo import LngLat, lat_lng, metres
from app.core.websocket import Hub
from app.repositories.base import Repository, Row
from app.services.alerts import Alerts
from app.services.events import Events
from app.services.fusion import fuse
from app.services.incidents import Incidents
from app.services.risk import LevelTracker, RiskInput, score_risk
from app.services.simulator import SCENARIOS, Simulator, day_plan
from app.sources.base import CrowdSource
from app.sources.simulated import SimulatorSource, TelecomSimSource

log = logging.getLogger(__name__)

START_MINUTE = 5 * 60  # the demo day opens at 5 in the morning
SAVE_EVERY = 5  # ticks


class Live:
    def __init__(
        self, zones: Repository, states: Repository, real_sources: list[CrowdSource],
        incidents: Incidents, alerts: Alerts, events: Events, hub: Hub,
    ) -> None:  # fmt: skip
        self._zone_rows = zones
        self._states = states
        self._real_sources = real_sources
        self._incidents = incidents
        self._alerts = alerts
        self._events = events
        self._hub = hub
        self.forecaster: Forecaster | None = None  # loaded after the start
        self.zones: dict[str, Row] = {}
        self.current: dict[str, Row] = {}
        self.running = False
        self.speed = 1
        self.scenario = "normal_day"
        self._ticks = 0
        self._unsaved = False
        self._forecasts: tuple[int, dict[str, Row]] = (-1, {})
        self._new_day()

    def _new_day(self) -> None:
        self._forecasts = (-1, {})
        self.simulator = Simulator()
        self._simulated_sources = [
            SimulatorSource(self.simulator), TelecomSimSource(self.simulator)
        ]  # fmt: skip
        self._history: dict[str, deque[float]] = {}
        self._trackers: dict[str, LevelTracker] = {}

    async def load(self) -> None:
        self.zones = {zone["id"]: zone for zone in await self._zone_rows.find()}
        if self.simulator.minute == 0:
            # Live through the night first, so the day opens with people and with history.
            while self.simulator.minute < START_MINUTE:
                await self._advance(record=self.simulator.minute >= START_MINUTE - 70)
        await self.refresh()

    async def run(self) -> None:
        while True:
            started = asyncio.get_running_loop().time()
            try:
                await self.tick()
            except Exception as error:
                # The next second may work, for example when the database is back.
                log.warning("Live update failed: %s", type(error).__name__)
            spent = asyncio.get_running_loop().time() - started
            await asyncio.sleep(max(0.05, 1 - spent))

    async def tick(self) -> None:
        if not self.zones:
            await self.load()
        if self.running:
            for _ in range(self.speed):
                await self._advance()
        await self.refresh()

    async def _advance(self, record: bool = True) -> None:
        self.simulator.step()
        if not record:
            return
        for zone in self.zones.values():
            if zone["mode"] == "simulated":
                joined = await self._join(zone)
                share = joined["people"] / zone["safe_capacity"]
                self._history.setdefault(zone["id"], deque(maxlen=61)).append(share)

    async def _join(self, zone: Row) -> Row | None:
        simulated = zone["mode"] == "simulated"
        sources = self._simulated_sources if simulated else self._real_sources
        readings = [await source.latest(zone["id"]) for source in sources]
        return fuse([r for r in readings if r], simulated, now())

    async def refresh(self) -> None:
        """Score every zone again and send what changed."""
        joined = {zone_id: await self._join(zone) for zone_id, zone in self.zones.items()}
        if self.forecaster and self._forecasts[0] != self.simulator.minute:
            # The slowest part of an update, and the answer only changes when time moves on.
            self._forecasts = (self.simulator.minute, await self._forecast())
        forecasts = self._forecasts[1]
        urgencies = await self._incidents.open_by_zone()
        teams = self._incidents.teams.rows
        free_teams = await teams.count_documents({"status": "free"})
        waiting = await self._incidents.rows.rows.count_documents({"status": "new"})

        at = now()
        fresh = {}
        for zone_id, zone in self.zones.items():
            state = self._state(zone, joined[zone_id], forecasts.get(zone_id), at)
            if joined[zone_id]:
                await self._score(
                    state, zone, urgencies.get(zone_id, []), free_teams, max(1, waiting)
                )
            fresh[zone_id] = state
        changed = [s for z, s in fresh.items() if _differs(self.current.get(z), s)]
        self.current = fresh
        if changed:
            self._unsaved = True
            await self._hub.send("zone.updated", changed)
        if self._ticks % SAVE_EVERY == 0:
            await self._alerts.escalate(at)
        self._ticks += 1
        # While nothing changes nothing is written: a free online database is small.
        if self._ticks % SAVE_EVERY == 1 and self._unsaved:
            self._unsaved = False
            await self._states.rows.insert_many([dict(state) for state in fresh.values()])

    def _state(self, zone: Row, joined: Row | None, forecast: Row | None, at: object) -> Row:
        return {
            "zone_id": zone["id"], "name": zone["name"], "mode": zone["mode"],
            "centre": lat_lng(zone["centre"]), "safe_capacity": zone["safe_capacity"],
            "people": None, "confidence": None, "sources_disagree": False, "sources": [],
            "score": None, "level": "no_data", "reasons": {}, "safety_rule": None, "missing": [],
            "forecast": forecast,
            "forecast_note": None if forecast else self._why_no_forecast(zone),
            "sim_minute": self.simulator.minute if zone["mode"] == "simulated" else None,
            "at": at, **(joined or {}),
        }  # fmt: skip

    def _why_no_forecast(self, zone: Row) -> str:
        if zone["mode"] == "simulated" and self.forecaster is None:
            return "model_unavailable"
        return "not_enough_history"

    async def _score(
        self, state: Row, zone: Row, urgencies: list[str], free_teams: int, needed: int
    ) -> None:
        capacity = zone["safe_capacity"]
        simulated = zone["mode"] == "simulated"
        history = self._history.get(zone["id"], [])
        growth = (history[-1] - history[-16]) * capacity if len(history) > 15 else 0
        result = score_risk(
            RiskInput(
                people=state["people"], capacity=capacity, growth=growth,
                predicted=state["forecast"]["30"] if state["forecast"] else None,
                traffic=self.simulator.traffic(zone["id"]) if simulated else None,
                urgencies=urgencies, free_teams=free_teams, teams_needed=needed,
            )
        )  # fmt: skip
        tracker = self._trackers.setdefault(zone["id"], LevelTracker())
        before = tracker.level
        went_up = tracker.update(result["level"])
        state |= {**result, "level": tracker.level}
        if tracker.level != before:
            await self._events.add(
                "level_changed", zone["id"],
                {"from": before, "to": tracker.level, "score": result["score"],
                 "people": state["people"]},
            )  # fmt: skip
        if went_up and tracker.level in {"high", "critical"}:
            await self._alerts.crowd(zone, tracker.level, result["reasons"])

    async def _forecast(self) -> dict[str, Row]:
        """People in 15, 30 and 60 minutes for every zone with enough history."""
        ready = [
            zone for zone_id, zone in self.zones.items()
            if len(self._history.get(zone_id, [])) >= HISTORY_MINUTES
        ]  # fmt: skip
        if not self.forecaster or not ready:
            return {}
        sim = self.simulator
        rows = [
            features(
                list(self._history[zone["id"]]), sim.minute, sim.plan.snan,
                sim.incoming(zone["id"], 15) / zone["safe_capacity"],
                sim.incoming(zone["id"], 30) / zone["safe_capacity"],
            )
            for zone in ready
        ]  # fmt: skip
        shares = await asyncio.to_thread(self.forecaster.predict, rows)
        return {
            zone["id"]: {str(h): round(share[h] * zone["safe_capacity"]) for h in HORIZONS}
            for zone, share in zip(ready, shares, strict=True)
        }

    # What the demo buttons do

    async def set_scenario(self, name: str) -> None:
        if name not in SCENARIOS:
            raise HTTPException(422, "Unknown scenario.")
        self.scenario = name
        self.simulator.plan = day_plan(name, self.simulator.minute)
        self.simulator.held.clear()
        self.simulator.diverted.clear()
        self.running = True
        if name == "medical_emergency":
            zone = self.zones["ramkund"]
            await self._incidents.create(
                "medical", "critical", "ramkund", tuple(zone["centre"]["coordinates"]),
                text="A pilgrim is unconscious near the steps.", simulated=True,
            )  # fmt: skip
        await self._events.add("scenario_started", None, {"scenario": name})

    async def reset(self) -> None:
        self.running, self.speed, self.scenario = False, 1, "normal_day"
        self._new_day()
        await self.load()

    def simulation(self) -> Row:
        sim = self.simulator
        return {
            "running": self.running, "speed": self.speed, "scenario": self.scenario,
            "scenarios": SCENARIOS, "minute": sim.minute, "snan": sim.plan.snan,
            "clock": f"{sim.minute % 1440 // 60:02}:{sim.minute % 60:02}",
        }  # fmt: skip

    # Small questions other services ask

    def scores(self) -> dict[str, float]:
        return {zone_id: state["score"] or 0 for zone_id, state in self.current.items()}

    def zone_at(self, spot: LngLat, margin: float = 400) -> str | None:
        """The zone a place belongs to: the nearest one, if it is close enough."""
        found = [
            (metres(spot, tuple(zone["centre"]["coordinates"])) - zone["radius"], zone_id)
            for zone_id, zone in self.zones.items()
            if zone["centre"]
        ]
        distance, zone_id = min(found, default=(margin + 1, None))
        return zone_id if distance <= margin else None


def _differs(old: Row | None, new: Row) -> bool:
    keys = ["people", "level", "score", "confidence", "forecast"]
    return old is None or any(old[key] != new[key] for key in keys)
