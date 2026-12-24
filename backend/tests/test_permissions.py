import re

import pytest

from tests.conftest import PASSWORD, SITE

V1 = "/api/v1"
# Paths that work without signing in. Everything else must refuse a stranger.
OPEN = {
    "GET /health", "POST /auth/register", "POST /auth/login", "POST /auth/logout",
    "GET /zones", "GET /zones/{zone_id}",
    "POST /presence/join", "POST /presence/heartbeat", "POST /presence/leave",
    "POST /complaints", "GET /complaints/{code}", "POST /sos",
    "GET /facilities/near", "POST /routes",
    "POST /lost", "POST /found", "GET /lost/{code}/status", "POST /bands/scan",
    "POST /groups", "POST /groups/join", "POST /groups/leave", "POST /groups/position",
    "GET /groups/status",
}  # fmt: skip
SIGNED_IN = {"GET /auth/me", "GET /bands", "POST /bands", "DELETE /bands/{band_id}"}
FIELD = {
    "POST /volunteer-reports", "GET /incidents", "PATCH /incidents/{incident_id}", "GET /teams",
    "GET /live",
}  # fmt: skip


def paths(app) -> list[str]:
    found = []
    for path, methods in app.openapi()["paths"].items():
        found += [f"{method.upper()} {path.removeprefix(V1)}" for method in methods]
    return found


def status(browser, name: str) -> int:
    method, path = name.split(" ")
    return browser.request(method, V1 + re.sub(r"\{\w+\}", "x", path), json={}).status_code


def test_every_path_checks_the_role(api, medic) -> None:
    citizen = api.browser()
    body = {"name": "A Pilgrim", "email": "pilgrim@example.test", "password": PASSWORD}
    made = citizen.post(f"{V1}/auth/register", json=body)
    assert made.json()["role"] == "citizen"

    for name in paths(api.anyone.app):
        if name in OPEN:
            assert status(api.browser(), name) not in {401, 403}, name
            continue
        assert status(api.browser(), name) == 401, name
        if name in SIGNED_IN:
            continue
        assert status(citizen, name) == 403, name
        assert (status(medic, name) == 403) == (name not in FIELD), name


def test_nobody_can_choose_their_own_role(api) -> None:
    body = {"name": "X", "email": "x@example.test", "password": PASSWORD, "role": "admin"}
    assert api.anyone.post(f"{V1}/auth/register", json=body).status_code == 422


def test_login_hides_whether_the_email_exists(api) -> None:
    wrong = [
        api.anyone.post(f"{V1}/auth/login", json={"email": email, "password": "wrong-password"})
        for email in ("admin@demo.local", "nobody@demo.local")
    ]
    assert [r.status_code for r in wrong] == [401, 401]
    assert wrong[0].json() == wrong[1].json()


def test_login_tries_are_limited(api) -> None:
    body = {"email": "admin@demo.local", "password": "wrong-password"}
    codes = [api.anyone.post(f"{V1}/auth/login", json=body).status_code for _ in range(12)]
    assert codes[-1] == 429


def test_the_cookie_is_safe_and_logout_ends_it(api) -> None:
    body = {"email": "admin@demo.local", "password": PASSWORD}
    https = {"x-forwarded-proto": "https"}
    cookie = api.browser().post(f"{V1}/auth/login", json=body, headers=https).headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie
    browser = api.signed_in("admin")
    browser.post(f"{V1}/auth/logout")
    assert browser.get(f"{V1}/auth/me").status_code == 401


@pytest.mark.parametrize(("origin", "code"), [("https://evil.test", 403), (SITE, 200)])
def test_other_websites_cannot_act_for_a_signed_in_admin(admin, origin: str, code: int) -> None:
    reply = admin.post(f"{V1}/sim/pause", headers={"origin": origin})
    assert reply.status_code == code


def test_a_database_command_in_the_input_is_refused(api) -> None:
    body = {"email": {"$ne": None}, "password": {"$ne": None}}
    assert api.anyone.post(f"{V1}/auth/login", json=body).status_code == 422


def test_demo_reset_clears_reports_and_keeps_accounts(api, admin) -> None:
    api.anyone.post(f"{V1}/sos", json={})
    assert admin.post(f"{V1}/demo/reset").status_code == 200
    assert admin.get(f"{V1}/incidents").json()["total"] == 0
    assert admin.get(f"{V1}/auth/me").status_code == 200
    api.services.settings.demo_mode = False
    assert admin.post(f"{V1}/demo/reset").status_code == 403
