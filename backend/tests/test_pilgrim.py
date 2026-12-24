import base64
import io
from datetime import timedelta

import cv2
import numpy as np
import pytest
from PIL import Image

from app.core.clock import now
from app.core.security import sign_zone

V1 = "/api/v1"
CBS = {"lat": 19.997732, "lng": 73.78033}
KALARAM = {"lat": 20.00695, "lng": 73.795219}
# The shortest way here from CBS runs through the Kalaram zone, but does not end in it.
BEYOND = {"lat": 20.0085, "lng": 73.7975}
TRIMBAK = {"lat": 19.93213, "lng": 73.530745}


def picture(colour: tuple, kind: str = "JPEG", **extra) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (300, 300), colour).save(out, format=kind, **extra)
    return out.getvalue()


def scanned(png: bytes) -> str:
    """What a phone camera reads from a QR picture."""
    pixels = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
    # The older cv2.QRCodeDetector misses about 1 in 30 perfectly good codes.
    return cv2.QRCodeDetectorAruco().detectAndDecode(pixels)[0]


class FakeFaces:
    """Red and orange are the same person, blue is another one, black is no face."""

    is_ready = True

    def read(self, pixels: np.ndarray):
        blue, green, red = (int(v) for v in pixels[0, 0])
        if red + green + blue < 30:
            return 0, None
        vector = np.array([red, green * 0.3, blue], dtype=float)
        return 1, (vector / np.linalg.norm(vector)).tolist()


@pytest.fixture
def faces(api):
    api.services.lost.faces = FakeFaces()


def missing(browser, colour=(250, 0, 0), **changes):
    form = {
        "name": "Asha", "age": "70", "clothes": "green sari", "last_seen": "Ramkund",
        "contact": "+91 90000 00000", "consent": "true", **changes,
    }  # fmt: skip
    return browser.post(f"{V1}/lost", data=form, files={"photo": ("a.jpg", picture(colour))})


def found(browser, colour=(250, 60, 0)):
    form = {"place": "Tapovan gate", "consent": "true", "contact": "+91 91111 11111"}
    return browser.post(f"{V1}/found", data=form, files={"photo": ("b.jpg", picture(colour))})


def test_lost_person_from_report_to_deleted_photo(api, admin, faces) -> None:
    code = missing(api.anyone).json()["code"]
    found(api.anyone)
    found(api.anyone, colour=(0, 0, 250))
    cases = admin.get(f"{V1}/lost").json()["items"]
    case = next(c for c in cases if c["kind"] == "missing")
    assert all("face_vector" not in c and "code_hash" not in c for c in cases)

    matches = admin.get(f"{V1}/lost/{case['id']}/matches").json()["items"]
    assert len(matches) == 1 and matches[0]["details"]["place"] == "Tapovan gate"
    assert admin.get(f"{V1}/lost/{case['id']}/photo").content[:2] == b"\xff\xd8"

    status = f"{V1}/lost/{code}/status"
    assert api.anyone.get(status).json()["status"] == "open"
    url = f"{V1}/lost/{case['id']}"
    body = {"match_id": matches[0]["id"]}
    assert admin.post(f"{url}/confirm", json=body).json()["status"] == "matched"
    assert set(api.anyone.get(status).json()) == {"kind", "status", "reported_at"}

    assert admin.post(f"{url}/close").json()["details"] == {}
    assert admin.get(f"{url}/photo").status_code == 404
    assert api.run(api.services.lost.photos.rows.count_documents, {}) == 1  # the other person
    seen = {row["action"] for row in api.run(api.services.events.audit.find)}
    assert {"view_face_matches", "view_lost_photo", "confirm_face_match"} <= seen


def test_expired_cases_are_hidden_even_before_the_database_deletes_them(api, admin, faces) -> None:
    code = missing(api.anyone).json()["code"]
    case = admin.get(f"{V1}/lost").json()["items"][0]
    old = {"$set": {"delete_after": now() - timedelta(seconds=1)}}
    api.run(api.services.lost.cases.rows.update_many, {}, old)
    api.run(api.services.lost.photos.rows.update_many, {}, old)
    assert admin.get(f"{V1}/lost").json()["items"] == []
    assert admin.get(f"{V1}/lost/{case['id']}/photo").status_code == 404
    assert api.anyone.get(f"{V1}/lost/{code}/status").status_code == 404


def test_consent_and_one_clear_face_are_needed(api, faces) -> None:
    assert missing(api.anyone, consent="false").status_code == 422
    assert missing(api.anyone, colour=(0, 0, 0)).status_code == 422


@pytest.mark.parametrize("data", [b"not a photo", b"<svg/>", picture((9, 9, 9), "GIF"), b""])
def test_only_real_photos_are_accepted(api, faces, data: bytes) -> None:
    form = {"place": "x", "consent": "true"}
    reply = api.anyone.post(f"{V1}/found", data=form, files={"photo": ("a.jpg", data)})
    assert reply.status_code == 422


def test_large_photos_are_refused_and_hidden_data_is_removed() -> None:
    from fastapi import HTTPException

    from app.services.photos import MAX_BYTES, safe_photo

    with pytest.raises(HTTPException):
        safe_photo(b"0" * (MAX_BYTES + 1))
    exif = Image.Exif()
    exif[271] = "Secret phone"
    dirty = picture((200, 10, 10), exif=exif)
    assert b"Secret phone" in dirty
    assert b"Secret phone" not in safe_photo(dirty)[0]


def test_a_finder_never_sees_the_family_number(api, admin, medic) -> None:
    made = medic.post(f"{V1}/bands", json={"first_name": "Aarav", "contact": "+91 98765 43210"})
    token = made.json()["token"]
    assert scanned(base64.b64decode(made.json()["qr"].partition(",")[2])) == (
        f"http://localhost:5180/band#{token}"
    )
    scan = api.anyone.post(f"{V1}/bands/scan", json={"token": token, "place": CBS})
    assert scan.json()["first_name"] == "Aarav"
    assert "98765" not in scan.text
    desk = admin.get(f"{V1}/bands/scans").json()["items"]
    assert desk[0]["contact"] == "+91 98765 43210"

    stored = api.run(api.services.bands.rows.find)[0]
    assert token not in str(stored)
    band = made.json()["id"]
    assert admin.delete(f"{V1}/bands/{band}").status_code == 404  # not the owner
    assert medic.delete(f"{V1}/bands/{band}").status_code == 204
    assert api.anyone.post(f"{V1}/bands/scan", json={"token": token}).status_code == 404


def group(api, *names: str) -> list:
    browsers = [api.browser() for _ in names]
    code = browsers[0].post(f"{V1}/groups", json={"name": names[0]}).json()["code"]
    for browser, name in zip(browsers[1:], names[1:], strict=True):
        body = {"code": code, "name": name}
        assert browser.post(f"{V1}/groups/join", json=body).status_code == 204
    return browsers


def alerts(browser) -> dict:
    members = browser.get(f"{V1}/groups/status").json()["members"]
    return {m["name"]: m["alert"] for m in members}


def test_family_is_warned_after_30_seconds_too_far_away(api, admin) -> None:
    mother, son = group(api, "Mother", "Son")
    place = f"{V1}/groups/position"
    mother.post(place, json={**CBS, "accuracy": 10})
    far = {"lat": CBS["lat"] + 0.002, "lng": CBS["lng"], "accuracy": 10}
    son.post(place, json={**far, "accuracy": 90})  # a bad reading is ignored
    assert mother.get(f"{V1}/groups/status").json()["members"][1]["location"] is None
    son.post(place, json=far)
    assert alerts(mother)["Son"] is None

    rows = api.services.family.groups.rows
    earlier = {"$set": {"members.1.far_since": now() - timedelta(seconds=31)}}
    api.run(rows.update_one, {}, earlier)
    son.post(place, json=far)
    assert alerts(mother)["Son"] == "too_far"
    assert admin.get(f"{V1}/groups/overview").json() == {"groups": 1, "groups_with_alert": 1}
    son.post(place, json={**CBS, "accuracy": 10})
    assert alerts(mother)["Son"] is None


def test_family_classroom_mode_warns_about_another_zone(api) -> None:
    mother, son = group(api, "Mother", "Son")
    for browser, zone in ((mother, "ramkund"), (son, "tapovan")):
        body = {"token": sign_zone(zone, "s" * 32)}
        assert browser.post(f"{V1}/groups/position", json=body).status_code == 204
    assert alerts(son)["Son"] == "different_zone"


def test_group_is_private_limited_and_can_be_left(api) -> None:
    browsers = group(api, *[f"P{i}" for i in range(10)])
    assert api.browser().get(f"{V1}/groups/status").status_code == 404
    code = "AAAAAA"
    assert (
        api.browser().post(f"{V1}/groups/join", json={"code": code, "name": "X"}).status_code == 404
    )
    full = api.run(api.services.family.groups.find)[0]
    assert len(full["members"]) == 10
    assert browsers[0].post(f"{V1}/groups/leave").status_code == 204
    members = browsers[1].get(f"{V1}/groups/status").json()["members"]
    assert len(members) == 9 and members[0]["leader"] is True


def test_an_eleventh_member_is_refused(api) -> None:
    first = api.browser()
    code = first.post(f"{V1}/groups", json={"name": "Lead"}).json()["code"]
    codes = [
        api.browser().post(f"{V1}/groups/join", json={"code": code, "name": f"M{i}"}).status_code
        for i in range(10)
    ]
    assert codes == [204] * 9 + [409]


def test_nearest_hospitals_come_first(api) -> None:
    query = {**CBS, "type": "hospital", "limit": 5}
    items = api.anyone.get(f"{V1}/facilities/near", params=query).json()["items"]
    assert len(items) == 5 and {i["type"] for i in items} == {"hospital"}
    assert [i["metres"] for i in items] == sorted(i["metres"] for i in items)
    assert api.anyone.get(f"{V1}/facilities/near", params={"lat": 99, "lng": 0}).status_code == 422


def set_state(api, zone_id: str, score: float, level: str) -> None:
    api.services.live.current[zone_id] |= {"score": score, "level": level}


def route(api, start=CBS, goal=BEYOND, **extra):
    return api.anyone.post(f"{V1}/routes", json={"start": start, "goal": goal, **extra})


def test_safest_route_goes_around_a_critical_zone(api) -> None:
    for zone in list(api.services.live.current):
        set_state(api, zone, 5, "low")
    calm = route(api).json()
    crossed = calm["shortest"]["zones"][-1]
    assert crossed == "kalaram"
    set_state(api, crossed, 95, "critical")
    busy = route(api).json()
    assert crossed in busy["shortest"]["zones"]
    assert crossed not in busy["safest"]["zones"]
    assert busy["safest"]["metres"] >= busy["shortest"]["metres"]
    assert busy["warning"] is None


def test_warns_when_the_goal_itself_is_critical(api) -> None:
    set_state(api, "kalaram", 95, "critical")
    result = route(api, goal=KALARAM).json()
    assert result["warning"] == "passes_critical_zone"
    assert result["safest"]["highest_risk"]["level"] == "critical"


def test_no_route_and_no_data_are_said_clearly(api) -> None:
    assert route(api, goal=TRIMBAK).status_code == 422
    assert route(api, goal={"lat": 19.0, "lng": 73.0}).status_code == 422
    far_from_zones = {"lat": 19.975, "lng": 73.80}
    result = route(api, start=far_from_zones, goal={"lat": 19.978, "lng": 73.806}).json()
    assert result["safest"]["highest_risk"] is None
    assert result["safest"]["share_with_data"] == 0


def test_large_crowds_are_shared_between_routes(api) -> None:
    used = [route(api, people=50).json() for _ in range(6)]
    assert len(used[0]["options"]) > 1
    assert len({r["use_option"] for r in used}) > 1


def test_zone_qr_opens_a_page_that_can_join(api, admin) -> None:
    link = scanned(admin.get(f"{V1}/zones/demo/qr").content)
    page, _, token = link.partition("?token=")
    assert page == "http://localhost:5180/join"
    assert api.browser().post(f"{V1}/presence/join", json={"token": token}).status_code == 200
