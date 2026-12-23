"""A repeatable Kumbh crowd. One step is one minute. No person is ever lost or made up."""

import copy
import math
from dataclasses import dataclass, field

import numpy as np

DAY = 24 * 60
SCENARIOS = ["normal_day", "amrit_snan", "ramkund_surge", "bridge_closed", "medical_emergency"]


@dataclass(frozen=True)
class ZoneFlow:
    arrivals: float  # people per minute from outside at the busiest time of a normal day
    stay: float  # average minutes before moving on
    leaves: float  # share of those moving on who go home instead of to another zone


@dataclass(frozen=True)
class Link:
    source: str
    target: str
    minutes: int
    max_flow: int  # people per minute
    share: float  # share of the people moving on from `source`


FLOWS = {
    "ramkund": ZoneFlow(12, 45, 0.35),
    "panchavati": ZoneFlow(22, 25, 0.25),
    "kalaram": ZoneFlow(5, 30, 0.35),
    "tapovan": ZoneFlow(55, 70, 0.35),
    "nashik_road": ZoneFlow(75, 25, 0.25),
    "cbs": ZoneFlow(60, 25, 0.25),
    "trimbakeshwar": ZoneFlow(28, 40, 0.45),
    "kushavarta": ZoneFlow(9, 25, 0.45),
}
LINKS = [
    Link("ramkund", "panchavati", 5, 160, 0.45),
    Link("ramkund", "kalaram", 7, 60, 0.20),
    Link("ramkund", "tapovan", 32, 120, 0.15),
    Link("ramkund", "cbs", 22, 120, 0.20),
    Link("panchavati", "ramkund", 5, 150, 0.60),
    Link("panchavati", "kalaram", 4, 70, 0.22),
    Link("panchavati", "tapovan", 28, 120, 0.18),
    Link("kalaram", "ramkund", 7, 60, 0.45),
    Link("kalaram", "panchavati", 4, 70, 0.55),
    Link("tapovan", "panchavati", 28, 130, 0.55),
    Link("tapovan", "ramkund", 32, 130, 0.45),
    Link("cbs", "ramkund", 22, 140, 0.55),
    Link("cbs", "nashik_road", 30, 90, 0.20),  # by bus
    Link("cbs", "trimbakeshwar", 60, 60, 0.25),  # by bus
    Link("nashik_road", "cbs", 30, 90, 0.75),  # by bus
    Link("nashik_road", "tapovan", 35, 70, 0.25),  # by bus
    Link("trimbakeshwar", "kushavarta", 6, 60, 0.70),
    Link("trimbakeshwar", "cbs", 60, 60, 0.30),  # by bus
    Link("kushavarta", "trimbakeshwar", 6, 50, 1.0),
]


@dataclass
class DayPlan:
    """What makes one simulated day different from another."""

    size: float = 1.0
    snan: bool = False
    surge_zone: str | None = None
    surge_start: int = 0
    surge_people: float = 0  # extra people per minute at the top of the surge
    closed: set[tuple[str, str]] = field(default_factory=set)


def busy(minute: int) -> float:
    """How busy this time of day is, 0 to 1: a dawn bath and a smaller evening aarti."""
    hour = (minute % DAY) / 60
    dawn = math.exp(-(((hour - 6.5) / 2.6) ** 2))
    evening = 0.75 * math.exp(-(((hour - 18.5) / 2.2) ** 2))
    noon = 0.4 * math.exp(-(((hour - 12) / 4) ** 2))
    return min(1.0, 0.04 + dawn + evening + noon)


class Simulator:
    def __init__(self, seed: int = 7, plan: DayPlan | None = None, start: int = 0) -> None:
        self.plan = plan or DayPlan()
        self.minute = start
        self.people = dict.fromkeys(FLOWS, 0)
        self.walking: list[list] = []  # [minutes left, target, people]
        self.arrived = 0
        self.left = 0
        self.flow = {(link.source, link.target): 0 for link in LINKS}
        self.came_in = dict.fromkeys(FLOWS, 0)
        self.held: dict[str, int] = {}  # zone -> minutes its gate stays closed
        self.diverted: dict[tuple[str, str], float] = {}  # (from, to) -> share of arrivals
        self._random = np.random.default_rng(seed)

    def copy(self) -> "Simulator":
        return copy.deepcopy(self)

    def total(self) -> int:
        return sum(self.people.values()) + sum(group[2] for group in self.walking)

    def incoming(self, zone_id: str, minutes: int = 30) -> int:
        """People already on the way who arrive within `minutes`."""
        return sum(n for left, target, n in self.walking if target == zone_id and left <= minutes)

    def traffic(self, zone_id: str) -> float:
        """How full the busiest road into the zone is, 0 to 1."""
        return max(
            (self.flow[link.source, link.target] / link.max_flow)
            for link in LINKS
            if link.target == zone_id
        )

    def open_links(self) -> list[Link]:
        return [link for link in LINKS if (link.source, link.target) not in self.plan.closed]

    def apply(self, action: dict) -> None:
        if action["kind"] == "close_link":
            self.plan.closed.add((action["source"], action["target"]))
        elif action["kind"] == "divert":
            self.diverted[action["source"], action["target"]] = action["percent"] / 100
        elif action["kind"] == "hold_gate":
            self.held[action["zone"]] = action["minutes"]
        else:
            raise ValueError(f"unknown action {action['kind']}")

    def step(self) -> None:
        self.minute += 1
        self.came_in = dict.fromkeys(FLOWS, 0)
        self._finish_walks()
        self._arrive_from_outside()
        self._move_on()
        self.held = {zone: left - 1 for zone, left in self.held.items() if left > 1}

    def _enter(self, zone_id: str, count: int) -> None:
        """Someone reaching a zone goes in, waits at a held gate, or is sent elsewhere."""
        for (source, target), share in self.diverted.items():
            if source == zone_id and count:
                sent = int(self._random.binomial(count, share))
                self._walk(target, sent, _minutes_between(source, target))
                count -= sent
        if zone_id in self.held:
            self._walk(zone_id, count, self.held[zone_id])
            return
        self.people[zone_id] += count
        self.came_in[zone_id] += count

    def _walk(self, target: str, count: int, minutes: int) -> None:
        if count:
            self.walking.append([max(1, minutes), target, count])

    def _finish_walks(self) -> None:
        for group in self.walking:
            group[0] -= 1
        done = [group for group in self.walking if group[0] <= 0]
        self.walking = [group for group in self.walking if group[0] > 0]
        for _, target, count in done:
            self._enter(target, count)

    def _arrive_from_outside(self) -> None:
        now_busy = busy(self.minute) * self.plan.size
        for zone_id, flow in FLOWS.items():
            rate = flow.arrivals * now_busy
            if self.plan.snan and zone_id in {"ramkund", "panchavati", "kushavarta"}:
                rate *= 1.5
            if zone_id == self.plan.surge_zone:
                since = self.minute - self.plan.surge_start
                if 0 <= since < 150:
                    rate += self.plan.surge_people * min(1.0, since / 20)
            count = int(self._random.poisson(rate))
            self.arrived += count
            self._enter(zone_id, count)

    def _move_on(self) -> None:
        closed = self.plan.closed
        for zone_id, flow in FLOWS.items():
            moving = int(self._random.binomial(self.people[zone_id], 1 / flow.stay))
            home = int(self._random.binomial(moving, flow.leaves))
            self.people[zone_id] -= home
            self.left += home
            links = [link for link in LINKS if link.source == zone_id]
            shares = [0 if (link.source, link.target) in closed else link.share for link in links]
            for link in links:
                self.flow[link.source, link.target] = 0
            if not sum(shares):
                continue
            wanted = self._random.multinomial(moving - home, np.array(shares) / sum(shares))
            for link, count in zip(links, wanted, strict=True):
                # A full road sends the rest back: they simply stay in the zone.
                going = min(int(count), link.max_flow)
                self.people[zone_id] -= going
                self.flow[link.source, link.target] = going
                self._walk(link.target, going, link.minutes)


def _minutes_between(source: str, target: str) -> int:
    direct = [x.minutes for x in LINKS if x.source == source and x.target == target]
    return direct[0] if direct else 30


def day_plan(scenario: str, minute: int) -> DayPlan:
    """The day behind each demo button. `minute` is when the button was pressed."""
    if scenario == "normal_day":
        return DayPlan()
    if scenario == "amrit_snan":
        return DayPlan(size=1.6, snan=True)
    if scenario == "ramkund_surge":
        return DayPlan(surge_zone="ramkund", surge_start=minute, surge_people=230)
    if scenario == "bridge_closed":
        return DayPlan(closed={("cbs", "ramkund"), ("ramkund", "cbs")})
    if scenario == "medical_emergency":
        return DayPlan()
    raise ValueError(f"unknown scenario {scenario}")
