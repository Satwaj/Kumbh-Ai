"""Download zones, walking roads and facilities from OpenStreetMap once, and save them in data/.

Run from backend/:  python -m scripts.fetch_osm
Data (c) OpenStreetMap contributors, ODbL.
"""

import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import httpx
import networkx as nx

DATA = Path(__file__).resolve().parents[1] / "data"
SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# Every zone is a real OpenStreetMap object, so no coordinate is typed by hand.
ZONES = {
    "ramkund": ("Ramkund", "relation", 20140840),
    "panchavati": ("Panchavati", "node", 2629584786),
    "kalaram": ("Kalaram Temple", "way", 361247890),
    "tapovan": ("Tapovan", "way", 390062470),
    "nashik_road": ("Nashik Road Station", "node", 794350354),
    # Mapped only as "Bus Stand" (a transport building on Trimbak Road).
    "cbs": ("CBS", "way", 321114668),
    "trimbakeshwar": ("Trimbakeshwar Temple", "way", 431774966),
    "kushavarta": ("Kushavarta Kund", "way", 1533200243),
}
AREAS = ["19.935,73.765,20.022,73.855", "19.920,73.515,19.945,73.545"]
ROADS = (
    "trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|"
    "footway|path|steps|service|trunk_link|primary_link|secondary_link|tertiary_link"
)
FACILITIES = {
    "hospital": ["hospital", "clinic"],
    "pharmacy": ["pharmacy"],
    "toilet": ["toilets"],
    "water": ["drinking_water"],
    "food": ["restaurant", "fast_food", "food_court", "cafe"],
    "police": ["police"],
    "parking": ["parking"],
}


def ask(query: str) -> list[dict]:
    for server in SERVERS:
        try:
            reply = httpx.post(
                server,
                data={"data": f"[out:json][timeout:90];{query}"},
                headers={"User-Agent": "osm-fetch-script/1.0"},
                timeout=100,
            )
            reply.raise_for_status()
            return reply.json()["elements"]
        except (httpx.HTTPError, ValueError) as error:
            print(f"{server}: {type(error).__name__}", file=sys.stderr)
    raise SystemExit("OpenStreetMap did not answer. Try again in a few minutes.")


def place(element: dict) -> list[float]:
    point = element.get("center", element)
    return [round(point["lon"], 6), round(point["lat"], 6)]


def metres(a: list[float], b: list[float]) -> float:
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(x, math.radians(b[1] - a[1])) * 6_371_000


def fetch_zones() -> list[dict]:
    parts = "".join(f"{kind}({number});" for _, kind, number in ZONES.values())
    found = {(e["type"], e["id"]): place(e) for e in ask(f"({parts});out center;")}
    missing = [name for name, kind, number in ZONES.values() if (kind, number) not in found]
    if missing:
        raise SystemExit(f"Not found on OpenStreetMap, check by hand: {', '.join(missing)}")
    return [
        {"id": key, "name": name, "centre": found[kind, number], "osm": f"{kind}/{number}"}
        for key, (name, kind, number) in ZONES.items()
    ]


def fetch_facilities() -> list[dict]:
    kind_of = {value: kind for kind, values in FACILITIES.items() for value in values}
    pattern = "|".join(kind_of)
    parts = "".join(f'nwr["amenity"~"^({pattern})$"]({area});' for area in AREAS)
    rows = []
    for element in ask(f"({parts});out center tags;"):
        tags = element["tags"]
        if tags.get("access") in {"private", "no"}:
            continue
        kind = kind_of[tags["amenity"]]
        rows.append(
            {
                "id": f"{element['type']}/{element['id']}",
                "type": kind,
                "name": tags.get("name:en") or tags.get("name"),
                "at": place(element),
                "sample": False,
            }
        )
    return sorted(rows, key=lambda row: row["id"])


def fetch_roads() -> dict:
    graph = nx.Graph()
    points: dict[int, list[float]] = {}
    for area in AREAS:
        part = nx.Graph()
        ways = ask(f'way["highway"~"^({ROADS})$"]["access"!~"private|no"]({area});out geom;')
        for way in ways:
            ids = way["nodes"]
            for node, point in zip(ids, way["geometry"], strict=True):
                points[node] = [round(point["lon"], 6), round(point["lat"], 6)]
            for a, b in zip(ids, ids[1:], strict=False):
                part.add_edge(a, b)
        # Small islands of road cannot be walked to, so routes must not start on them.
        graph.update(part.subgraph(max(nx.connected_components(part), key=len)))
    return simplify(graph, points)


def simplify(graph: nx.Graph, points: dict[int, list[float]]) -> dict:
    """Keep only junctions and dead ends as nodes. The bends between them stay in the edge line."""
    junctions = [node for node in graph if graph.degree(node) != 2]
    index = {node: i for i, node in enumerate(junctions)}
    best: dict[tuple[int, int], tuple[float, list]] = {}
    seen: dict[int, set[int]] = defaultdict(set)
    for start in junctions:
        for first in graph[start]:
            if first in seen[start]:
                continue
            path = [start, first]
            while path[-1] not in index:
                path.append(next(n for n in graph[path[-1]] if n != path[-2]))
            seen[path[-1]].add(path[-2])
            line = [points[node] for node in path]
            length = sum(metres(a, b) for a, b in zip(line, line[1:], strict=False))
            a, b = index[start], index[path[-1]]
            if a == b:
                continue
            if a > b:
                a, b, line = b, a, line[::-1]
            if (a, b) not in best or length < best[a, b][0]:
                best[a, b] = (length, line)
    return {
        "nodes": [points[node] for node in junctions],
        "edges": [[a, b, round(length, 1), line[1:-1]] for (a, b), (length, line) in best.items()],
    }


def main() -> None:
    zones = fetch_zones()
    facilities = fetch_facilities()
    roads = fetch_roads()
    text = json.dumps({"zones": zones}, indent=1, ensure_ascii=False)
    (DATA / "zones.json").write_text(text + "\n", encoding="utf-8")
    text = json.dumps(facilities, indent=0, ensure_ascii=False)
    (DATA / "facilities.json").write_text(text + "\n", encoding="utf-8")
    packed = json.dumps(roads, separators=(",", ":")).encode()
    (DATA / "roads.json.gz").write_bytes(gzip.compress(packed, mtime=0))
    counts = defaultdict(int)
    for row in facilities:
        counts[row["type"]] += 1
    print(f"{len(zones)} zones, facilities {dict(counts)}")
    print(f"{len(roads['nodes'])} junctions, {len(roads['edges'])} roads")


if __name__ == "__main__":
    main()
