import asyncio

from fastapi import HTTPException

from app.services.seed import load_sample_data

V1 = "/api/v1"
RAMKUND = {"lat": 20.007867, "lng": 73.791201}


def complain(browser, text, place=RAMKUND):
    reply = browser.post(f"{V1}/complaints", json={"text": text, "place": place})
    assert reply.status_code == 201, reply.text
    return reply.json()


def test_the_whole_way_from_complaint_to_done(api, admin, medic, police) -> None:
    report = complain(api.anyone, "Ramkund pe ek aadmi behosh ho gaya")
    assert (report["type"], report["urgency"]) == ("medical", "critical")

    alert = admin.get(f"{V1}/alerts").json()["items"][0]
    assert alert["type"] == "medical"
    incident = alert["incident_id"]
    admin.post(f"{V1}/alerts/{alert['id']}/acknowledge")

    teams = admin.get(f"{V1}/incidents/{incident}/suggestions").json()["items"]
    assert teams[0]["id"] == "medical_1"
    assert [t["metres"] for t in teams] == sorted(t["metres"] for t in teams)
    assert {t["type"] for t in teams} == {"medical"}

    assigned = admin.post(f"{V1}/incidents/{incident}/assign", json={"team_id": "medical_1"})
    assert assigned.json()["status"] == "assigned"
    assert [i["id"] for i in medic.get(f"{V1}/incidents").json()["items"]] == [incident]
    assert police.get(f"{V1}/incidents").json()["items"] == []

    url = f"{V1}/incidents/{incident}"
    assert police.patch(url, json={"status": "accepted"}).status_code == 403
    assert medic.patch(url, json={"status": "reached"}).status_code == 409  # not accepted yet
    for step in ("accepted", "reached", "resolved"):
        assert medic.patch(url, json={"status": step}).json()["status"] == step

    track = api.anyone.get(f"{V1}/complaints/{report['tracking_code']}").json()
    assert track["status"] == "resolved"
    assert admin.get(f"{V1}/alerts").json()["items"] == []
    team = next(t for t in admin.get(f"{V1}/teams").json()["items"] if t["id"] == "medical_1")
    assert team["status"] == "free"


def test_two_admins_cannot_take_the_same_team(api) -> None:
    services = api.services
    user = {"id": "someone", "role": "admin"}

    async def race():
        spot = (RAMKUND["lng"], RAMKUND["lat"])
        a = await services.incidents.create("medical", "high", "ramkund", spot)
        b = await services.incidents.create("medical", "high", "ramkund", spot)
        return await asyncio.gather(
            *(services.incidents.assign(i["id"], "medical_1", user) for i in (a, b)),
            return_exceptions=True,
        )

    results = api.run(race)
    refused = [r for r in results if isinstance(r, HTTPException)]
    assert len(refused) == 1 and refused[0].status_code == 409
    assert len([r for r in results if isinstance(r, dict)]) == 1


def test_two_teams_cannot_get_the_same_incident(api, admin) -> None:
    complain(api.anyone, "ek aadmi behosh ho gaya")
    incident = admin.get(f"{V1}/incidents").json()["items"][0]["id"]
    url = f"{V1}/incidents/{incident}/assign"
    assert admin.post(url, json={"team_id": "medical_1"}).status_code == 200
    assert admin.post(url, json={"team_id": "medical_2"}).status_code == 409
    teams = {t["id"]: t["status"] for t in admin.get(f"{V1}/teams").json()["items"]}
    assert teams["medical_2"] == "free"  # given back


def test_the_same_problem_nearby_is_counted_once_but_people_are_not_merged(api, admin) -> None:
    complain(api.anyone, "toilet bahut ganda hai")
    complain(api.anyone, "yahan toilet bahut ganda hai")
    complain(api.anyone, "ek aadmi behosh ho gaya")
    complain(api.anyone, "ek aadmi behosh ho gaya")
    items = admin.get(f"{V1}/incidents").json()["items"]
    counts = sorted((i["type"], i["report_count"]) for i in items)
    assert counts == [("medical", 1), ("medical", 1), ("sanitation", 2)]


def test_sos_needs_no_login_and_repeats_update_one_call(api, admin) -> None:
    phone = api.browser()
    first = phone.post(f"{V1}/sos", json={"place": RAMKUND}).json()
    again = phone.post(f"{V1}/sos", json={}).json()
    assert first["id"] == again["id"]
    assert api.browser().post(f"{V1}/sos", json={}).json()["id"] != first["id"]
    items = admin.get(f"{V1}/incidents").json()["items"]
    assert {i["urgency"] for i in items} == {"critical"}
    assert all("device_hash" not in i for i in items)


def test_a_crowd_alert_can_send_police(api, admin) -> None:
    admin.post(f"{V1}/sim/scenario", json={"name": "ramkund_surge"})
    admin.post(f"{V1}/sim/speed", json={"speed": 10})
    api.tick(9)
    alert = next(a for a in admin.get(f"{V1}/alerts").json()["items"] if a["zone_id"] == "ramkund")
    assert alert["simulated"] is True
    seen = admin.post(f"{V1}/alerts/{alert['id']}/acknowledge").json()
    teams = admin.get(f"{V1}/incidents/{seen['incident_id']}/suggestions").json()["items"]
    assert teams[0]["id"] == "police_1"
    assert admin.post(f"{V1}/alerts/{alert['id']}/acknowledge").status_code == 409


def test_admin_can_correct_an_unclear_complaint(api, admin, medic) -> None:
    complain(api.anyone, "asdf qwer zxcv")
    item = admin.get(f"{V1}/incidents").json()["items"][0]
    assert item["needs_review"] is True
    url = f"{V1}/incidents/{item['id']}"
    assert medic.patch(url, json={"type": "water"}).status_code == 403
    fixed = admin.patch(url, json={"type": "water", "urgency": "low"}).json()
    assert (fixed["type"], fixed["urgency"], fixed["needs_review"]) == ("water", "low", False)


def test_seeding_again_does_not_free_a_busy_team(api, admin) -> None:
    complain(api.anyone, "ek aadmi behosh ho gaya")
    incident = admin.get(f"{V1}/incidents").json()["items"][0]["id"]
    admin.post(f"{V1}/incidents/{incident}/assign", json={"team_id": "medical_1"})
    api.run(load_sample_data, api.services)
    teams = {t["id"]: t["status"] for t in admin.get(f"{V1}/teams").json()["items"]}
    assert teams["medical_1"] == "busy"
