from datetime import timedelta

import pytest

from app.ai.hotspots import clusters
from app.core.clock import now
from app.services.planner import find_plans, is_allowed
from app.services.simulator import Simulator, day_plan

V1 = "/api/v1"


@pytest.fixture(scope="module")
def surge() -> Simulator:
    simulator = Simulator()
    while simulator.minute < 330:
        simulator.step()
    simulator.plan = day_plan("ramkund_surge", simulator.minute)
    for _ in range(35):
        simulator.step()
    return simulator


def test_plan_finder_gives_the_same_answer_twice_and_changes_nothing(surge) -> None:
    before = (dict(surge.people), surge.minute, set(surge.plan.closed), dict(surge.diverted))
    first = find_plans(surge, set())
    assert first == find_plans(surge, set())
    assert before == (surge.people, surge.minute, surge.plan.closed, surge.diverted)

    assert first["zone_id"] == "ramkund"
    costs = [option["cost"] for option in first["options"]]
    assert len(costs) == 3 and costs == sorted(costs)
    assert costs[0] < first["do_nothing"]["cost"]


def test_still_helps_when_the_zone_is_already_far_too_full(surge) -> None:
    late = surge.copy()
    for _ in range(110):
        late.step()
    plans = find_plans(late, set())
    nothing, best = plans["do_nothing"], plans["options"][0]
    assert late.people["ramkund"] > 12_000 * 1.3
    assert best["end_percent"]["ramkund"] < nothing["end_percent"]["ramkund"] - 10
    assert "after one hour" in best["reason"] or "in the next hour" in best["reason"]


def test_says_so_when_no_plan_is_better() -> None:
    quiet = Simulator(start=60)
    for _ in range(20):
        quiet.step()
    assert find_plans(quiet, set())["options"] == []


def test_a_plan_may_not_cut_off_a_zone_or_a_hospital(surge) -> None:
    close = lambda a, b: {"kind": "close_link", "source": a, "target": b}  # noqa: E731
    assert is_allowed(surge, [close("cbs", "ramkund")], set())
    assert not is_allowed(surge, [close("trimbakeshwar", "kushavarta")], set())  # only way in
    assert not is_allowed(surge, [close("kushavarta", "trimbakeshwar")], set())  # only way out
    trimbak_only = {"kushavarta"}
    assert is_allowed(surge, [close("tapovan", "ramkund")], trimbak_only)


def test_admin_accepts_a_plan_and_only_then_the_crowd_changes(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"})
    admin.post(f"{V1}/sim/speed", json={"speed": 10})
    api.tick(3)
    simulator = api.services.live.simulator
    plan = admin.post(f"{V1}/planner/run").json()
    assert plan["options"] and plan["message"] is None
    assert not simulator.diverted and not simulator.plan.closed

    url = f"{V1}/planner/{plan['id']}/accept"
    assert admin.post(url, json={"option": 0}).json()["status"] == "accepted"
    assert simulator.diverted or simulator.plan.closed or simulator.held
    assert admin.post(url, json={"option": 0}).status_code == 409


def test_the_clock_waits_for_the_officer(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"})
    admin.post(f"{V1}/sim/speed", json={"speed": 10})
    api.tick(3)
    plan = admin.post(f"{V1}/planner/run").json()
    minute = api.services.live.simulator.minute
    api.tick(5)
    assert api.services.live.simulator.minute == minute
    admin.post(f"{V1}/planner/{plan['id']}/reject")
    api.tick()
    assert api.services.live.simulator.minute > minute


def test_an_old_plan_must_be_run_again(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"})
    admin.post(f"{V1}/sim/speed", json={"speed": 10})
    api.tick(3)
    plan = admin.post(f"{V1}/planner/run").json()
    admin.post(f"{V1}/sim/start")  # someone lets the clock run on without deciding
    api.tick(4)
    reply = admin.post(f"{V1}/planner/{plan['id']}/accept", json={"option": 0})
    assert reply.status_code == 409


def test_hotspots_use_real_distances() -> None:
    step = 0.0008  # about 89 metres to the north
    close = [(73.79, 20.0 + i * step) for i in range(4)]
    apart = [(73.79, 20.1 + i * step * 5) for i in range(4)]
    groups = clusters(close + apart)
    assert [g["count"] for g in groups] == [4]
    assert groups[0]["centre"]["lat"] == pytest.approx(20.0012, abs=1e-5)
    assert clusters(close[:3]) == []


def test_hotspot_shows_type_and_trend(api, admin) -> None:
    place = {"lat": 20.0079, "lng": 73.7912}
    for text in ("toilet bahut ganda hai", "kachra pada hai", "nali bhar gayi badbu", "garbage"):
        api.anyone.post(f"{V1}/complaints", json={"text": text, "place": place})
    spot = admin.get(f"{V1}/hotspots").json()["items"][0]
    assert (spot["main_type"], spot["count"], spot["trend"]) == ("sanitation", 4, "up")


def test_staffing_names_the_zone_that_will_need_teams(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"})
    admin.post(f"{V1}/sim/speed", json={"speed": 10})
    api.tick(4)
    rows = admin.get(f"{V1}/staffing").json()["items"]
    assert rows[0]["zone_id"] == "ramkund"
    assert rows[0]["teams_missing"] > 0
    assert "demo" not in {row["zone_id"] for row in rows}  # real and simulated stay apart


def test_replay_shows_what_happened_in_order(api, admin) -> None:
    start = now() - timedelta(seconds=5)
    admin.post(f"{V1}/sim/scenario", json={"name": "medical_emergency"})
    api.tick(6)
    span = {"start": start.isoformat(), "end": (now() + timedelta(seconds=1)).isoformat()}
    result = admin.get(f"{V1}/replay", params=span).json()
    kinds = [event["type"] for event in result["events"]]
    assert kinds.index("incident_created") < kinds.index("alert_created")
    assert result["frames"] and "ramkund" in result["frames"][0]["zones"]
    too_long = {"start": (now() - timedelta(hours=9)).isoformat()}
    assert admin.get(f"{V1}/replay", params=too_long).status_code == 422


def test_model_results_come_from_the_training_files(admin) -> None:
    results = admin.get(f"{V1}/ml/metrics").json()
    assert set(results["forecast"]["horizons"]) == {"15", "30", "60"}
    assert results["forecast"]["horizons"]["30"]["baseline"]["mae"] > 0
    assert results["complaints"]["status"] in {"Not evaluated yet", "evaluated"}


def test_an_alert_nobody_answers_is_raised_once_more(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "medical_emergency"})
    admin.post(f"{V1}/sim/pause")
    alerts = api.services.alerts

    def shown() -> dict:
        return admin.get(f"{V1}/alerts").json()["items"][0]

    api.run(alerts.escalate, now() + timedelta(seconds=30))
    assert shown().get("escalated_at") is None
    api.run(alerts.escalate, now() + timedelta(seconds=61))
    first = shown()["escalated_at"]
    api.run(alerts.escalate, now() + timedelta(seconds=300))
    assert first and shown()["escalated_at"] == first
    events = admin.get(f"{V1}/replay").json()["events"]
    assert [event["type"] for event in events].count("alert_escalated") == 1


def test_an_answered_alert_is_not_escalated(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "medical_emergency"})
    alert = admin.get(f"{V1}/alerts").json()["items"][0]
    admin.post(f"{V1}/alerts/{alert['id']}/acknowledge")
    api.run(api.services.alerts.escalate, now() + timedelta(hours=1))
    assert admin.get(f"{V1}/alerts").json()["items"][0].get("escalated_at") is None


def test_the_shift_report_keeps_real_and_simulated_apart(api, admin, medic) -> None:
    empty = admin.get(f"{V1}/report").json()
    assert empty["real"]["alerts"] == {
        "total": 0, "critical": 0, "not_answered": 0, "escalated": 0, "minutes_to_answer": None,
    }  # fmt: skip

    api.anyone.post(f"{V1}/complaints", json={"text": "ek aadmi behosh ho gaya"})
    task = admin.get(f"{V1}/incidents").json()["items"][0]["id"]
    admin.post(f"{V1}/incidents/{task}/assign", json={"team_id": "medical_1"})
    for status in ("accepted", "reached", "resolved"):
        assert medic.patch(f"{V1}/incidents/{task}", json={"status": status}).status_code == 200
    admin.post(f"{V1}/sim/scenario", json={"name": "medical_emergency"})
    api.tick(6)

    report = admin.get(f"{V1}/report", params={"hours": 1}).json()
    real, simulated = report["real"], report["simulated"]
    assert (real["incidents"]["total"], real["incidents"]["done"]) == (1, 1)
    assert real["incidents"]["by_type"] == {"medical": 1}
    assert real["incidents"]["minutes_to_reach"] is not None
    assert (real["alerts"]["total"], real["alerts"]["not_answered"]) == (1, 0)
    assert (simulated["incidents"]["total"], simulated["incidents"]["done"]) == (1, 0)
    assert simulated["alerts"]["not_answered"] == simulated["alerts"]["total"] >= 1

    zones = {zone["zone_id"]: zone for zone in report["zones"]}
    assert zones["ramkund"]["most_people"] > 0 and zones["ramkund"]["simulated"] is True
    assert (zones["demo"]["most_people"], zones["demo"]["simulated"]) == (0, False)
    kinds = [event["type"] for event in report["moments"]]
    assert kinds.index("team_assigned") < kinds.index("incident_resolved")
    assert admin.get(f"{V1}/report", params={"hours": 99}).status_code == 422
