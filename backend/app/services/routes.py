"""Shortest and safest walking routes on the OpenStreetMap roads."""

import gzip
import json
import math
from collections import deque
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path

import networkx as nx
import numpy as np
from fastapi import HTTPException

from app.core.clock import now
from app.core.geo import LngLat, metres
from app.repositories.base import Row

ROADS = Path(__file__).resolve().parents[2] / "data" / "roads.json.gz"
UNKNOWN_RISK = 50
WALK_METRES_PER_MINUTE = 70
MAX_START_METRES = 1000
REMEMBER = timedelta(minutes=30)


@cache
def road_graph() -> tuple[nx.Graph, np.ndarray]:
    data = json.loads(gzip.decompress(ROADS.read_bytes()))
    graph = nx.Graph()
    for a, b, length, bends in data["edges"]:
        graph.add_edge(
            a, b, length=length, line=[data["nodes"][a], *bends, data["nodes"][b]], first=a
        )
    return graph, np.array(data["nodes"])


class Risks:
    """Which zone each road runs through, and how risky that zone is right now."""

    def __init__(self, graph: nx.Graph, zones: list[Row], states: dict[str, Row]) -> None:
        self.states = states
        self._zone_of: dict[tuple[int, int], str] = {}
        circles = [(z["id"], z["centre"]["coordinates"], z["radius"]) for z in zones if z["centre"]]
        for a, b, road in graph.edges(data=True):
            middle = road["line"][len(road["line"]) // 2]
            for zone_id, centre, radius in circles:
                # Two cheap comparisons rule out almost every road before the exact distance.
                close = abs(middle[0] - centre[0]) < 0.004 and abs(middle[1] - centre[1]) < 0.004
                if close and metres(tuple(middle), tuple(centre)) <= radius:
                    self._zone_of[min(a, b), max(a, b)] = zone_id
                    break

    def state(self, a: int, b: int) -> Row | None:
        state = self.states.get(self._zone_of.get((min(a, b), max(a, b)), ""))
        return state if state and state["score"] is not None else None

    def cost(self, a: int, b: int, road: Row) -> float:
        state = self.state(a, b)
        return road["length"] * (1 + 4 * (state["score"] if state else UNKNOWN_RISK) / 100)


class Routes:
    def __init__(self) -> None:
        self._sent: deque[tuple[datetime, tuple, int]] = deque()

    def plan(self, start: LngLat, goal: LngLat, people: int, zones: list[Row], states: dict) -> Row:
        graph, _ = road_graph()
        risks = Risks(graph, zones, states)
        a, b = self._nearest(start), self._nearest(goal)
        try:
            shortest = nx.dijkstra_path(graph, a, b, weight="length")
        except nx.NetworkXNoPath:
            raise HTTPException(
                422, "There is no walking route between these two places."
            ) from None

        calm = nx.subgraph_view(graph, filter_edge=lambda x, y: not _is_critical(risks, x, y))
        warning = None
        try:
            safest = nx.dijkstra_path(calm, a, b, weight=risks.cost)
        except nx.NetworkXNoPath:
            safest = nx.dijkstra_path(graph, a, b, weight=risks.cost)
            calm, warning = graph, "passes_critical_zone"

        options = self._different_ways(calm, risks, safest, a, b)
        chosen = self._share_out(options, risks, people)
        return {
            "shortest": self._describe(graph, risks, shortest),
            "safest": self._describe(graph, risks, safest),
            "options": [self._describe(graph, risks, path) for path in options],
            "use_option": chosen,
            "warning": warning,
        }

    @staticmethod
    def _nearest(spot: LngLat) -> int:
        _, nodes = road_graph()
        squeeze = np.array([math.cos(math.radians(spot[1])), 1])
        index = int((((nodes - np.array(spot)) * squeeze) ** 2).sum(axis=1).argmin())
        if metres(spot, tuple(nodes[index])) > MAX_START_METRES:
            raise HTTPException(422, "This place is outside the area we have roads for.")
        return index

    @staticmethod
    def _different_ways(
        graph: nx.Graph, risks: Risks, safest: list[int], a: int, b: int
    ) -> list[list[int]]:
        """Up to 3 good routes. Used roads cost more, so the next search looks elsewhere."""
        found = [safest]
        used = set(_roads(safest))
        limit = 1.6 * _length(graph, safest)

        def cost(x: int, y: int, road: Row) -> float:
            return risks.cost(x, y, road) * (2 if (min(x, y), max(x, y)) in used else 1)

        for _ in range(2):
            path = nx.dijkstra_path(graph, a, b, weight=cost)
            roads = set(_roads(path))
            shared = max(len(roads & set(_roads(old))) / max(1, len(roads)) for old in found)
            used |= roads
            if shared < 0.7 and _length(graph, path) <= limit:
                found.append(path)
        return found

    def _share_out(self, options: list[list[int]], risks: Risks, people: int) -> int:
        """Sends this group where the most room is left for the people already sent."""
        at = now()
        while self._sent and self._sent[0][0] < at - REMEMBER:
            self._sent.popleft()
        keys = [tuple(path) for path in options]
        sent = [sum(n for _, key, n in self._sent if key == mine) for mine in keys]
        room = [max(0.05, _free_share(risks, path)) for path in options]
        best = min(range(len(options)), key=lambda i: (sent[i] + people) / room[i])
        self._sent.append((at, keys[best], people))
        return best

    @staticmethod
    def _describe(graph: nx.Graph, risks: Risks, path: list[int]) -> Row:
        line: list[list[float]] = []
        length = known = 0.0
        zones: dict[str, Row] = {}
        for x, y in zip(path, path[1:], strict=False):
            road = graph.edges[x, y]
            points = road["line"] if road["first"] == x else road["line"][::-1]
            line += points if not line else points[1:]
            length += road["length"]
            state = risks.state(x, y)
            if state:
                known += road["length"]
                zones[state["zone_id"]] = state
        worst = max(zones.values(), key=lambda state: state["score"], default=None)
        return {
            "points": [{"lat": lat, "lng": lng} for lng, lat in line],
            "metres": round(length),
            "minutes": math.ceil(length / WALK_METRES_PER_MINUTE),
            # No data is said as no data. It is never shown as safe.
            "highest_risk": worst and {k: worst[k] for k in ("zone_id", "name", "score", "level")},
            "share_with_data": round(known / length, 2) if length else 0,
            "zones": list(zones),
        }


def _roads(path: list[int]) -> list[tuple[int, int]]:
    return [(min(x, y), max(x, y)) for x, y in zip(path, path[1:], strict=False)]


def _length(graph: nx.Graph, path: list[int]) -> float:
    return sum(graph.edges[road]["length"] for road in _roads(path))


def _is_critical(risks: Risks, a: int, b: int) -> bool:
    state = risks.state(a, b)
    return state is not None and state["level"] == "critical"


def _free_share(risks: Risks, path: list[int]) -> float:
    states = [state for road in _roads(path) if (state := risks.state(*road))]
    return min((1 - s["people"] / s["safe_capacity"] for s in states), default=0.5)
