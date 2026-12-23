"""Risk score from 0 to 100, with the points of every reason. Plain numbers in, plain data out."""

from dataclasses import dataclass, field

from app.core.assumptions import FULL_GROWTH, RISK_WEIGHTS, URGENCY_WEIGHT

LEVELS = ["low", "moderate", "high", "critical"]


@dataclass(frozen=True)
class RiskInput:
    people: float
    capacity: float
    growth: float = 0  # people added in the last 15 minutes
    predicted: float | None = None  # people in 30 minutes; None means "same as now"
    traffic: float | None = None  # 0 to 1; None means we have no traffic data
    urgencies: list[str] = field(default_factory=list)  # one per open incident
    free_teams: int = 1
    teams_needed: int = 1


def _limit(value: float) -> float:
    return min(1.0, max(0.0, value))


def level_of(score: float) -> str:
    if score < 25:
        return "low"
    if score < 50:
        return "moderate"
    return "high" if score < 75 else "critical"


def higher(a: str, b: str) -> str:
    return max(a, b, key=LEVELS.index)


def score_risk(data: RiskInput) -> dict:
    if data.capacity <= 0:
        raise ValueError("capacity must be above zero")
    predicted = data.people if data.predicted is None else data.predicted
    factors = {
        "crowd": _limit(data.people / data.capacity),
        "growth": _limit(data.growth / (FULL_GROWTH * data.capacity)),
        "traffic": _limit(data.traffic or 0),
        "incidents": _limit(sum(URGENCY_WEIGHT[u] for u in data.urgencies)),
        "capacity": _limit(predicted / data.capacity),
        "teams": 1 - _limit(data.free_teams / max(1, data.teams_needed)),
    }
    reasons = {name: round(RISK_WEIGHTS[name] * value, 1) for name, value in factors.items()}
    # Summed before rounding, so the score never drifts from the formula.
    score = round(sum(RISK_WEIGHTS[name] * value for name, value in factors.items()), 1)

    level = level_of(score)
    occupancy = data.people / data.capacity  # not limited: 120% must be visible here
    rule = None
    if occupancy >= 1.2 and level != "critical":
        level, rule = "critical", "over_120_percent"
    elif occupancy >= 1 and LEVELS.index(level) < LEVELS.index("high"):
        level, rule = "high", "full"
    return {
        "score": score,
        "level": level,
        "reasons": reasons,
        "safety_rule": rule,
        "missing": ["traffic"] if data.traffic is None else [],
    }


class LevelTracker:
    """Goes up at once, but comes down only after 3 lower readings in a row."""

    def __init__(self) -> None:
        self.level = "low"
        self._lower: list[str] = []

    def update(self, level: str) -> bool:
        """Returns True when the level has just gone up."""
        if LEVELS.index(level) >= LEVELS.index(self.level):
            went_up = level != self.level
            self.level = level
            self._lower.clear()
            return went_up
        self._lower.append(level)
        if len(self._lower) == 3:
            self.level = max(self._lower, key=LEVELS.index)
            self._lower.clear()
        return False
