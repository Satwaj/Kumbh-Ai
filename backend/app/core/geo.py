"""The one place that turns [lng, lat] (GeoJSON, our data files) into anything else."""

import math

LngLat = tuple[float, float]


def point(lng: float, lat: float) -> dict:
    return {"type": "Point", "coordinates": [lng, lat]}


def lat_lng(geometry: dict | None) -> dict | None:
    if geometry is None:
        return None
    lng, lat = geometry["coordinates"]
    return {"lat": lat, "lng": lng}


def metres(a: LngLat, b: LngLat) -> float:
    """Straight distance. Flat-earth maths is exact enough inside one city."""
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(x, math.radians(b[1] - a[1])) * 6_371_000


def circle(centre: LngLat, radius: float, corners: int = 24) -> dict:
    lng, lat = centre
    up = math.degrees(radius / 6_371_000)
    side = up / math.cos(math.radians(lat))
    ring = [
        [
            round(lng + side * math.cos(2 * math.pi * i / corners), 6),
            round(lat + up * math.sin(2 * math.pi * i / corners), 6),
        ]
        for i in range(corners)
    ]
    return {"type": "Polygon", "coordinates": [[*ring, ring[0]]]}
