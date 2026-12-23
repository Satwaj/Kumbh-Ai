import pytest

from app.services.simulator import DAY, SCENARIOS, Simulator, day_plan


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_no_person_is_lost_or_made_up(scenario: str) -> None:
    simulator = Simulator(seed=3, start=300, plan=day_plan(scenario, 300))
    simulator.apply({"kind": "divert", "source": "ramkund", "target": "tapovan", "percent": 30})
    simulator.apply({"kind": "hold_gate", "zone": "cbs", "minutes": 10})
    simulator.apply({"kind": "close_link", "source": "tapovan", "target": "ramkund"})
    for _ in range(400):
        simulator.step()
        assert simulator.total() + simulator.left == simulator.arrived
        assert min(simulator.people.values()) >= 0


def test_the_same_seed_gives_the_same_day() -> None:
    a, b, other = Simulator(seed=5), Simulator(seed=5), Simulator(seed=6)
    for _ in range(200):
        a.step(), b.step(), other.step()
    assert a.people == b.people
    assert a.people != other.people


def test_a_copy_does_not_touch_the_original() -> None:
    original = Simulator(start=400)
    for _ in range(30):
        original.step()
    before = dict(original.people)
    copy = original.copy()
    copy.apply({"kind": "close_link", "source": "cbs", "target": "ramkund"})
    for _ in range(30):
        copy.step()
    assert original.people == before
    assert original.plan.closed == set()


def test_a_held_gate_lets_nobody_in() -> None:
    simulator = Simulator(start=400)
    for _ in range(20):
        simulator.step()
    simulator.apply({"kind": "hold_gate", "zone": "ramkund", "minutes": 10})
    for _ in range(9):
        simulator.step()
        assert simulator.came_in["ramkund"] == 0


def test_a_whole_day_runs() -> None:
    simulator = Simulator()
    for _ in range(DAY):
        simulator.step()
    assert simulator.arrived > 100_000
