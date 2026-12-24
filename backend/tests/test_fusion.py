from datetime import timedelta

import pytest

from app.core.clock import now
from app.services.fusion import fuse
from app.sources.base import SourceReading

AT = now()


def reading(source: str, value: float, error: float, age: float = 0, simulated: bool = False):
    return SourceReading(source, value, error, AT - timedelta(seconds=age), simulated)


def test_agreeing_sources_give_high_confidence_and_trust_the_better_one() -> None:
    result = fuse([reading("camera", 100, 0.15), reading("report", 120, 0.35)], False, AT)
    assert result["confidence"] == "high"
    assert 100 < result["people"] < 105


def test_one_source_gives_medium() -> None:
    assert fuse([reading("camera", 100, 0.15)], False, AT)["confidence"] == "medium"


def test_strong_disagreement_uses_the_higher_number() -> None:
    result = fuse([reading("camera", 100, 0.15), reading("report", 300, 0.35)], False, AT)
    assert (result["people"], result["confidence"]) == (300, "low")
    assert result["sources_disagree"] is True


@pytest.mark.parametrize("other", [4, 6, 7])
def test_a_gap_of_two_people_is_not_a_disagreement(other: int) -> None:
    result = fuse([reading("phone", 5, 0.05), reading("camera", other, 0.15)], False, AT)
    assert result["confidence"] == "high"


def test_only_old_data_is_low_and_too_old_is_no_data() -> None:
    assert fuse([reading("camera", 9, 0.15, age=45)], False, AT)["confidence"] == "low"
    assert fuse([reading("camera", 9, 0.15, age=61)], False, AT) is None
    assert fuse([], False, AT) is None


def test_a_volunteer_report_lives_longer() -> None:
    assert fuse([reading("report", 9, 0.35, age=240)], False, AT)["people"] == 9
    assert fuse([reading("report", 9, 0.35, age=601)], False, AT) is None


def test_real_and_simulated_are_never_mixed() -> None:
    both = [reading("phone", 5, 0.05), reading("simulator", 900, 0.15, simulated=True)]
    assert fuse(both, False, AT)["people"] == 5
    assert fuse(both, True, AT)["people"] == 900
    assert [s["source"] for s in fuse(both, True, AT)["sources"]] == ["simulator"]


def test_phones_say_at_least_this_many() -> None:
    camera = reading("camera", 20, 0.15)
    assert fuse([camera, reading("phone", 6, 0.05)], False, AT)["people"] == 20
    assert fuse([camera, reading("phone", 24, 0.05)], False, AT)["people"] == 24
    assert fuse([reading("phone", 6, 0.05)], False, AT)["people"] == 6


def test_no_phones_do_not_argue_with_the_camera() -> None:
    result = fuse([reading("camera", 7, 0.15), reading("phone", 0, 0.05)], False, AT)
    assert (result["people"], result["confidence"]) == (7, "medium")
    assert result["sources_disagree"] is False
    assert fuse([reading("phone", 0, 0.05)], False, AT)["people"] == 0
