from datetime import timedelta

from app.core.clock import now
from app.core.security import sign_zone

V1 = "/api/v1"


def join(api, browser, zone="demo"):
    token = sign_zone(zone, "s" * 32)
    return browser.post(f"{V1}/presence/join", json={"token": token})


def test_six_phones_turn_the_demo_zone_critical_and_leaving_makes_it_safe(api, admin) -> None:
    phones = [api.browser() for _ in range(6)]
    seen = []
    for phone in phones:
        assert join(api, phone).status_code == 200
        api.tick()
        seen.append((api.zone("demo")["score"], api.zone("demo")["level"]))
    assert seen == [
        (8, "low"), (16, "low"), (24, "low"), (32, "moderate"), (40, "high"), (40, "critical"),
    ]  # fmt: skip
    alerts = admin.get(f"{V1}/alerts").json()["items"]
    assert [(a["zone_id"], a["level"]) for a in alerts] == [("demo", "critical")]

    for phone in phones:
        assert phone.post(f"{V1}/presence/leave").status_code == 204
    api.tick(3)
    assert (api.zone("demo")["people"], api.zone("demo")["level"]) == (0, "low")


def test_a_refreshed_page_is_one_person_and_silence_removes_a_phone(api) -> None:
    phone = api.browser()
    join(api, phone)
    join(api, phone)
    assert api.run(api.services.presence.count, "demo") == 1
    assert phone.post(f"{V1}/presence/heartbeat").status_code == 204

    old = {"$set": {"last_seen": now() - timedelta(seconds=16)}}
    api.run(api.services.presence.sessions.rows.update_many, {}, old)
    assert api.run(api.services.presence.count, "demo") == 0


def test_false_codes_and_simulated_zones_are_refused(api) -> None:
    bad = api.anyone.post(f"{V1}/presence/join", json={"token": "demo." + "0" * 32})
    assert bad.status_code == 422
    assert join(api, api.browser(), "ramkund").status_code == 422


def test_gps_join_needs_a_good_position_inside_the_demo_zone(api, admin) -> None:
    here = {"lat": 19.99, "lng": 73.78}
    assert admin.put(f"{V1}/zones/demo/place", json=here).status_code == 200
    assert admin.put(f"{V1}/zones/ramkund/place", json=here).status_code == 422
    url = f"{V1}/presence/join"
    assert api.browser().post(url, json={**here, "accuracy": 20}).status_code == 200
    assert api.browser().post(url, json={**here, "accuracy": 80}).status_code == 422
    away = {"lat": 19.95, "lng": 73.78, "accuracy": 20}
    assert api.browser().post(url, json=away).status_code == 422


def test_volunteer_report_joins_the_phone_count(api, admin, medic) -> None:
    join(api, api.browser())
    url = f"{V1}/volunteer-reports"
    assert medic.post(url, json={"zone_id": "demo", "people": 4}).status_code == 201
    assert medic.post(url, json={"zone_id": "ramkund", "people": 4}).status_code == 422
    api.tick()
    detail = admin.get(f"{V1}/zones/demo/sources").json()
    assert {s["source"] for s in detail["sources"]} == {"phone", "report"}
    assert detail["sources_disagree"] is True
    assert detail["people"] == 4


def test_ramkund_surge_is_predicted_before_it_becomes_critical(api, admin) -> None:
    assert api.zone("ramkund")["level"] in {"low", "moderate"}
    assert admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"}).status_code == 200
    capacity = api.zone("ramkund")["safe_capacity"]
    predicted = critical = None
    for minute in range(120):
        api.tick()
        zone = api.zone("ramkund")
        if predicted is None and zone["forecast"]["30"] >= capacity:
            predicted = minute
        if critical is None and zone["level"] == "critical":
            critical = minute
            break
    assert predicted is not None and critical is not None
    assert predicted < critical
    assert zone["reasons"]["crowd"] > 0


def test_no_data_is_shown_as_no_data(api) -> None:
    zone = {**api.services.live.zones["demo"], "id": "empty", "name": "Empty"}
    api.services.live.zones["empty"] = zone
    api.tick()
    assert api.zone("empty")["level"] == "no_data"
    assert api.zone("empty")["score"] is None


def test_live_updates_need_a_signed_in_staff_member_on_our_site(api, admin) -> None:
    import pytest
    from starlette.websockets import WebSocketDisconnect

    site = {"origin": "http://localhost:5180"}
    with admin.websocket_connect("/ws", headers=site) as screen:
        join(api, api.browser())
        message = screen.receive_json()
        assert message["type"] == "presence.updated"
        assert message["data"] == {"zone_id": "demo", "phones": 1}
    for browser, headers in ((api.browser(), site), (admin, {"origin": "https://evil.test"})):
        with (
            pytest.raises(WebSocketDisconnect),
            browser.websocket_connect("/ws", headers=headers) as screen,
        ):
            screen.receive_json()


def test_staff_can_load_the_whole_picture_at_once(medic) -> None:
    picture = medic.get(f"{V1}/live").json()
    assert len(picture["zones"]) == 9
    assert picture["simulation"]["clock"] == "05:00"
    assert picture["email_is_on"] is False
