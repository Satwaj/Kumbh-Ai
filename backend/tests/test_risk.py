import pytest

from app.services.risk import LevelTracker, RiskInput, level_of, score_risk


@pytest.mark.parametrize(
    ("phones", "score", "level", "rule"),
    [
        (0, 0, "low", None),
        (1, 8, "low", None),
        (2, 16, "low", None),
        (3, 24, "low", None),
        (4, 32, "moderate", None),
        (5, 40, "high", "full"),
        (6, 40, "critical", "over_120_percent"),
    ],
)
def test_phone_demo_table(phones: int, score: float, level: str, rule: str | None) -> None:
    result = score_risk(RiskInput(people=phones, capacity=5))
    assert (result["score"], result["level"], result["safety_rule"]) == (score, level, rule)


@pytest.mark.parametrize(
    ("score", "level"),
    [
        (0, "low"), (24.9, "low"), (25, "moderate"), (49.9, "moderate"),
        (50, "high"), (74.9, "high"), (75, "critical"), (100, "critical"),
    ],
)  # fmt: skip
def test_level_limits(score: float, level: str) -> None:
    assert level_of(score) == level


def test_each_factor_stops_at_its_limit() -> None:
    result = score_risk(
        RiskInput(
            people=900, capacity=100, growth=900, predicted=900, traffic=9,
            urgencies=["critical"] * 5, free_teams=0, teams_needed=3,
        )
    )  # fmt: skip
    assert result["score"] == 100
    assert result["reasons"] == {
        "crowd": 25, "growth": 15, "traffic": 20, "incidents": 20, "capacity": 15, "teams": 5,
    }  # fmt: skip


def test_a_shrinking_crowd_gives_no_negative_points() -> None:
    assert score_risk(RiskInput(people=10, capacity=100, growth=-50))["reasons"]["growth"] == 0


def test_missing_traffic_is_named_and_not_counted_as_safe() -> None:
    assert score_risk(RiskInput(people=1, capacity=5))["missing"] == ["traffic"]
    assert score_risk(RiskInput(people=1, capacity=5, traffic=0))["missing"] == []


def test_level_goes_up_at_once_and_down_after_three_readings() -> None:
    tracker = LevelTracker()
    assert tracker.update("critical") is True
    assert tracker.update("low") is False
    assert tracker.update("moderate") is False
    assert tracker.level == "critical"
    tracker.update("low")
    assert tracker.level == "moderate"  # the highest of the three, to stay careful


def test_one_high_reading_restarts_the_count_down() -> None:
    tracker = LevelTracker()
    for level in ("high", "low", "low", "high", "low", "low"):
        tracker.update(level)
    assert tracker.level == "high"
