import os
import secrets
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.core.config import Settings
from app.main import create_app
from app.services.container import Container
from app.services.seed import add_demo_users, load_sample_data

MONGO = os.environ.get("TEST_MONGODB_URL", "mongodb://127.0.0.1:27017")
PASSWORD = "test-password-1"
SITE = "http://localhost:5180"


def make_settings(url: str, name: str) -> Settings:
    """Fake settings. `_env_file=None` keeps tests away from the real .env."""
    return Settings(
        _env_file=None,
        mongodb_url=url,
        mongodb_db=name,
        jwt_secret="t" * 32,
        signing_secret="s" * 32,
        demo_mode=True,
        live_updates=False,
    )


@pytest.fixture
def settings() -> Settings:
    # Nothing listens on port 1, so this can never touch a real database.
    return make_settings("mongodb://127.0.0.1:1", "test")


@pytest.fixture(scope="session")
def database() -> Iterator[str]:
    """The name of a new, empty database that is dropped at the end."""
    client = MongoClient(MONGO, serverSelectionTimeoutMS=1500)
    try:
        client.admin.command("ping")
    except PyMongoError:
        pytest.skip("MongoDB is not running. Start it with: docker compose up -d")
    name = f"kumbh_test_{secrets.token_hex(4)}"
    yield name
    client.drop_database(name)
    client.close()


class Api:
    """The running app plus one browser per person."""

    def __init__(self, client: TestClient) -> None:
        self.anyone = client
        self.services: Container = client.app.state.container

    def run(self, call: Callable, *args: object):
        return self.anyone.portal.call(call, *args)

    def browser(self) -> TestClient:
        # Shares the running app, but has its own cookies.
        other = TestClient(self.anyone.app)
        other.portal = self.anyone.portal
        return other

    def signed_in(self, name: str) -> TestClient:
        browser = self.browser()
        body = {"email": f"{name}@demo.local", "password": PASSWORD}
        assert browser.post("/api/v1/auth/login", json=body).status_code == 200
        return browser

    def tick(self, times: int = 1) -> None:
        for _ in range(times):
            self.run(self.services.live.tick)

    def zone(self, zone_id: str) -> dict:
        return self.services.live.current[zone_id]


@pytest.fixture
def api(database: str) -> Iterator[Api]:
    with TestClient(create_app(make_settings(MONGO, database))) as client:
        api = Api(client)
        api.run(lambda: load_sample_data(api.services, clear=True))
        users = api.services.accounts.users
        api.run(users.remove, {})
        api.run(add_demo_users, users, PASSWORD, PASSWORD)
        api.run(api.services.live.load)
        yield api


@pytest.fixture
def admin(api: Api) -> TestClient:
    return api.signed_in("admin")


@pytest.fixture
def medic(api: Api) -> TestClient:
    return api.signed_in("medical")


@pytest.fixture
def police(api: Api) -> TestClient:
    return api.signed_in("police")
