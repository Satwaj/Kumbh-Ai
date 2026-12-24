"""Places where many complaints come from."""

import numpy as np

EARTH = 6_371_000


def clusters(points: list[tuple[float, float]], metres: float = 200, least: int = 4) -> list[dict]:
    """`points` are (lng, lat). Returns the groups, biggest first."""
    if len(points) < least:
        return []
    # Imported here because it is slow to load and the site can open without it.
    from sklearn.cluster import DBSCAN

    lat_lng = np.array([(lat, lng) for lng, lat in points])
    # Haversine works on radians, so the distance must be an angle too.
    found = DBSCAN(eps=metres / EARTH, min_samples=least, metric="haversine").fit(
        np.radians(lat_lng)
    )
    groups = []
    for label in sorted(set(found.labels_) - {-1}):
        members = np.flatnonzero(found.labels_ == label)
        lat, lng = lat_lng[members].mean(axis=0)
        groups.append(
            {
                "centre": {"lat": round(float(lat), 6), "lng": round(float(lng), 6)},
                "count": len(members),
                "members": members.tolist(),
            }
        )
    return sorted(groups, key=lambda group: -group["count"])
