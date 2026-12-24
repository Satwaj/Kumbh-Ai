from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.core.website import add_website
from app.main import create_app
from tests.conftest import MONGO, PASSWORD, make_settings

V1 = "/api/v1"


@pytest.fixture
def site(tmp_path: Path) -> TestClient:
    (tmp_path / "secret.txt").write_text("private")
    built = tmp_path / "dist"
    (built / "assets").mkdir(parents=True)
    (built / "index.html").write_text("the app")
    (built / "icon.svg").write_text("<svg/>")
    (built / "assets" / "main-abc.js").write_text("code")
    app = FastAPI()
    add_website(app, built)
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/route", "/control/planner"])
def test_every_page_address_opens_the_app(site: TestClient, path: str) -> None:
    reply = site.get(path)
    assert reply.text == "the app" and reply.headers["cache-control"] == "no-cache"


def test_files_are_served_and_unknown_api_paths_stay_errors(site: TestClient) -> None:
    assert site.get("/icon.svg").text == "<svg/>"
    assert "immutable" in site.get("/assets/main-abc.js").headers["cache-control"]
    assert site.get("/assets/missing.js").status_code == 404
    assert site.get(f"{V1}/nothing").status_code == 404


@pytest.mark.parametrize(
    "path", ["/%2e%2e/secret.txt", "/..%2fsecret.txt", "/assets/..%2f..%2fsecret.txt"]
)
def test_files_outside_the_website_cannot_be_read(site: TestClient, path: str) -> None:
    assert "private" not in site.get(path).text


def test_the_public_site_hides_the_try_it_page_and_protects_its_pages(database: str) -> None:
    settings = make_settings(MONGO, database)
    settings.app_env = "production"
    with TestClient(create_app(settings)) as client:
        for path in ("/docs", "/openapi.json"):
            assert "swagger" not in client.get(path).text.lower()
            assert '"paths"' not in client.get(path).text
        reply = client.get(f"{V1}/health")
    assert reply.headers["content-security-policy"] == "frame-ancestors 'none'"
    assert reply.headers["x-content-type-options"] == "nosniff"


def test_the_host_address_is_one_of_ours() -> None:
    settings = make_settings(MONGO, "x")
    settings.render_external_url = "https://kumbh.onrender.com"
    assert settings.origins == ["http://localhost:5180", "https://kumbh.onrender.com"]


@pytest.mark.parametrize(("behind_proxy", "last"), [(True, 401), (False, 429)])
def test_visitors_behind_a_proxy_do_not_lock_each_other_out(
    api, behind_proxy: bool, last: int
) -> None:
    api.services.settings.behind_proxy = behind_proxy
    body = {"email": "admin@demo.local", "password": "wrong-password"}
    codes = [
        api.anyone.post(
            f"{V1}/auth/login", json=body, headers={"cf-connecting-ip": f"10.0.0.{i}"}
        ).status_code
        for i in range(12)
    ]
    assert codes[-1] == last


def test_a_new_database_fills_itself(database: str) -> None:
    settings = make_settings(MONGO, f"{database}_new")
    settings.live_updates = True
    settings.demo_admin_password = settings.demo_field_password = SecretStr(PASSWORD)
    try:
        with TestClient(create_app(settings)) as client:
            body = {"email": "admin@demo.local", "password": PASSWORD}
            assert client.post(f"{V1}/auth/login", json=body).status_code == 200
    finally:
        with MongoClient(MONGO) as mongo:
            assert mongo[settings.mongodb_db].zones.count_documents({}) == 9
            mongo.drop_database(settings.mongodb_db)


def test_nothing_is_written_while_nothing_changes(api) -> None:
    api.tick(5)
    count = api.services.states.rows.count_documents
    before = api.run(count, {})
    api.tick(15)
    assert api.run(count, {}) - before <= 9
