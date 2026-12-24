"""Crowd Fusion: many readings become one number and a confidence. Plain data in and out."""

from datetime import datetime

from app.core.assumptions import DEFAULT_MAX_AGE, MAX_AGE
from app.sources.base import SourceReading


def freshness(reading: SourceReading, at: datetime) -> float:
    age = max(0.0, (at - reading.measured_at).total_seconds())
    return max(0.0, 1 - age / MAX_AGE.get(reading.source, DEFAULT_MAX_AGE))


def _average(used: list[tuple[SourceReading, float]]) -> float:
    """Fresher and more exact sources count more."""
    weights = [fresh / r.relative_error**2 for r, fresh in used]
    return sum(w * r.value for w, (r, _) in zip(weights, used, strict=True)) / sum(weights)


def fuse(readings: list[SourceReading], simulated_zone: bool, at: datetime) -> dict | None:
    """None means "No data". Readings of the wrong kind (real or simulated) are left out."""
    used = [(r, freshness(r, at)) for r in readings if r.is_simulated == simulated_zone]
    used = [(r, fresh) for r, fresh in used if fresh > 0]
    # When nobody has joined by phone, the phones know nothing. That is not "zero people", so it
    # must not argue with a camera. Alone, it still means that the check-in is open and empty.
    used = [(r, fresh) for r, fresh in used if r.value or r.source != "phone"] or used
    if not used:
        return None

    values = [r.value for r, _ in used]
    # Phones count only the people who joined, so they say "at least this many". They may raise
    # the number, but must never pull down what a camera or a volunteer sees.
    joined = [r.value for r, _ in used if r.source == "phone"]
    others = [(r, fresh) for r, fresh in used if r.source != "phone"]
    people = max([_average(others or used), *joined])

    gap = max(values) - min(values)
    share = gap / max(values) if max(values) else 0.0
    disagree = share > 0.5 and gap > 2
    if disagree:
        # When sources disagree, the higher number is the safe one to act on.
        people = max(values)

    fresh_count = sum(fresh >= 0.5 for _, fresh in used)
    if disagree or fresh_count == 0:
        confidence = "low"
    elif fresh_count >= 2 and (share <= 0.25 or gap <= 2):
        confidence = "high"
    else:
        confidence = "medium"
    return {
        "people": round(people),
        "confidence": confidence,
        "sources_disagree": disagree,
        "sources": [
            {
                "source": r.source,
                "value": round(r.value),
                "freshness": round(fresh, 2),
                "simulated": r.is_simulated,
            }
            for r, fresh in used
        ],
    }
