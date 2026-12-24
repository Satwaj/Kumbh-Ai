"""AI Plan Finder: tries plans on copies of the crowd and keeps the safest."""

import asyncio
from itertools import combinations

import networkx as nx
from fastapi import HTTPException

from app.core.assumptions import ZONES
from app.core.clock import now
from app.repositories.base import Repository, Row
from app.services.events import Events
from app.services.live import Live
from app.services.simulator import FLOWS, Simulator

MINUTES = 60
ACTION_COST = 0.03
WORTH_IT = 0.02  # a plan must beat "do nothing" by more than this
TOO_OLD_MINUTES = 30
NAMES = {
    "ramkund": "Ramkund", "panchavati": "Panchavati", "kalaram": "Kalaram Temple",
    "tapovan": "Tapovan", "nashik_road": "Nashik Road Station", "cbs": "CBS",
    "trimbakeshwar": "Trimbakeshwar Temple", "kushavarta": "Kushavarta Kund",
}  # fmt: skip


def try_plan(simulator: Simulator, actions: list[Row]) -> Row:
    """Runs one hour on a copy. The simulator that comes in is never changed."""
    copy = simulator.copy()
    for action in actions:
        copy.apply(action)
    peak = dict.fromkeys(FLOWS, 0.0)
    end: dict[str, float] = {}
    minutes_over = 0
    crush = 0.0  # how far above the limit, added up over every minute
    for _ in range(MINUTES):
        copy.step()
        for zone_id, people in copy.people.items():
            share = end[zone_id] = people / ZONES[zone_id]["capacity"]
            peak[zone_id] = max(peak[zone_id], share)
            minutes_over += share > 1
            crush += max(0.0, share - 1)
    # Without `crush`, a zone that is already too full makes all plans look the same: the peak
    # is behind us and every minute is over the limit, however quickly the crowd thins out.
    cost = max(peak.values()) + (minutes_over + crush) / MINUTES + ACTION_COST * len(actions)
    return {"cost": round(cost, 4), "peak": peak, "end": end, "minutes_over": minutes_over}


def possible_actions(simulator: Simulator, zone_id: str) -> list[Row]:
    """Things officers can really do about one zone."""
    into = [link for link in simulator.open_links() if link.target == zone_id]
    actions: list[Row] = [
        {"kind": "close_link", "source": link.source, "target": zone_id} for link in into
    ]
    # Send people where there is most room, and only where a road leads.
    neighbours = {link.target for link in simulator.open_links() if link.source == zone_id}
    roomy = sorted(neighbours, key=lambda z: simulator.people[z] / ZONES[z]["capacity"])[:3]
    actions += [
        {"kind": "divert", "source": zone_id, "target": target, "percent": percent}
        for target in roomy
        for percent in (20, 30, 40)
    ]
    return [*actions, {"kind": "hold_gate", "zone": zone_id, "minutes": 10}]


def is_allowed(simulator: Simulator, actions: list[Row], hospital_zones: set[str]) -> bool:
    """No plan may cut a zone off, or block its way to a hospital."""
    if len([a for a in actions if a["kind"] == "divert"]) > 1:
        return False
    closed = {(a["source"], a["target"]) for a in actions if a["kind"] == "close_link"}
    if not closed:
        return True
    before, after = nx.DiGraph(), nx.DiGraph()
    for link in simulator.open_links():
        before.add_edge(link.source, link.target)
        if (link.source, link.target) not in closed:
            after.add_edge(link.source, link.target)
    after.add_nodes_from(before)
    for zone_id in before:
        if before.in_degree(zone_id) and not after.in_degree(zone_id):
            return False
        if before.out_degree(zone_id) and not after.out_degree(zone_id):
            return False
        reachable = nx.descendants(after, zone_id) | {zone_id}
        if hospital_zones and not reachable & hospital_zones:
            return False
    return True


def find_plans(simulator: Simulator, hospital_zones: set[str]) -> Row:
    nothing = try_plan(simulator, [])
    worst = max(nothing["peak"], key=nothing["peak"].get)
    actions = possible_actions(simulator, worst)
    plans = [[a] for a in actions] + [list(pair) for pair in combinations(actions, 2)]
    allowed = [plan for plan in plans if is_allowed(simulator, plan, hospital_zones)]
    results = [{"actions": plan, **try_plan(simulator, plan)} for plan in allowed]
    results.sort(key=lambda result: result["cost"])
    best = [r for r in results if r["cost"] < nothing["cost"] - WORTH_IT][:3]
    return {
        "zone_id": worst,
        "tested": len(allowed) + 1,
        "do_nothing": _shown(nothing),
        "options": [
            {
                **_shown(result),
                "actions": result["actions"],
                "steps": [describe(action) for action in result["actions"]],
                "reason": _reason(worst, nothing, result),
            }
            for result in best
        ],
    }


def _shown(result: Row) -> Row:
    def percent(shares: dict[str, float]) -> dict[str, int]:
        return {zone: round(100 * share) for zone, share in shares.items()}

    return {
        "cost": result["cost"],
        "peak_percent": percent(result["peak"]),
        "end_percent": percent(result["end"]),
        "minutes_over": result["minutes_over"],
    }


def describe(action: Row) -> str:
    if action["kind"] == "close_link":
        return f"Close the way from {NAMES[action['source']]} to {NAMES[action['target']]}"
    if action["kind"] == "divert":
        return (
            f"Send {action['percent']}% of people arriving at {NAMES[action['source']]} "
            f"to {NAMES[action['target']]}"
        )
    return f"Hold the gate at {NAMES[action['zone']]} for {action['minutes']} minutes"


def _reason(zone_id: str, nothing: Row, plan: Row) -> str:
    before, after = (round(100 * r["peak"][zone_id]) for r in (nothing, plan))
    if before - after < 3:
        before, after = (round(100 * r["end"][zone_id]) for r in (nothing, plan))
        return (
            f"{NAMES[zone_id]} would be at {after}% of its safe limit after one hour, "
            f"instead of {before}%."
        )
    return (
        f"{NAMES[zone_id]} would reach {after}% of its safe limit in the next hour, "
        f"instead of {before}%."
    )


class Planner:
    def __init__(
        self, plans: Repository, facilities: Repository, live: Live, events: Events
    ) -> None:
        self.plans = plans
        self._facilities = facilities
        self._live = live
        self._events = events
        self._resume = False

    async def run(self) -> Row:
        # Copied before the first wait, so the plan is about one exact moment.
        simulator = self._live.simulator.copy()
        # The clock stops while the officer decides. At demo speed the plan would be old in seconds.
        self._resume = self._live.running or self._resume
        self._live.running = False
        hospitals = await self._facilities.find({"type": "hospital"})
        spots = [tuple(row["location"]["coordinates"]) for row in hospitals]
        zones = {zone for spot in spots if (zone := self._live.zone_at(spot, margin=1000))}
        result = await asyncio.to_thread(find_plans, simulator, zones)
        plan = await self.plans.add(
            {
                **result,
                "status": "waiting",
                "sim_minute": simulator.minute,
                "simulated": True,
                "decided_by": None,
                "created_at": now(),
            }
        )
        if not plan["options"]:
            self._go_on()
            return {**plan, "message": "No plan is better than waiting."}
        return {**plan, "message": None}

    async def accept(self, plan_id: str, option: int, user: Row) -> Row:
        plan = await self.plans.get(plan_id)
        if plan is None or option >= len(plan["options"]):
            raise HTTPException(404, "This plan does not exist.")
        age = self._live.simulator.minute - plan["sim_minute"]
        if not 0 <= age <= TOO_OLD_MINUTES:
            raise HTTPException(409, "The crowd has changed since this plan. Please run it again.")
        plan = await self._decide(plan_id, "accepted", user, option)
        for action in plan["options"][option]["actions"]:
            self._live.simulator.apply(action)
        self._go_on()
        steps = plan["options"][option]["steps"]
        await self._events.add(
            "plan_accepted", plan["zone_id"], {"plan_id": plan_id, "steps": steps}
        )
        return plan

    async def reject(self, plan_id: str, user: Row) -> Row:
        plan = await self._decide(plan_id, "rejected", user, None)
        self._go_on()
        return plan

    def _go_on(self) -> None:
        self._live.running = self._live.running or self._resume
        self._resume = False

    async def _decide(self, plan_id: str, status: str, user: Row, option: int | None) -> Row:
        changes = {
            "status": status, "decided_by": user["id"], "option": option, "decided_at": now()
        }  # fmt: skip
        plan = await self.plans.change(plan_id, changes, {"status": "waiting"})
        if plan is None:
            raise HTTPException(409, "This plan has already been decided.")
        await self._events.did(user, f"plan_{status}", plan_id)
        return plan
