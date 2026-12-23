import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.routers.health import health_repository


class FakeDatabase:
    def __init__(self, up: bool) -> None:
        self._up = up

    async def database_is_up(self) -> bool:
        return self._up


@pytest.mark.parametrize(
    ("up", "status", "database"), [(True, "ok", "ok"), (False, "degraded", "unavailable")]
)
def test_health_reports_the_database(
    settings: Settings, up: bool, status: str, database: str
) -> None:
    app = create_app(settings)
    app.dependency_overrides[health_repository] = lambda: FakeDatabase(up)
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert (body["api"], body["database"]) == ("ok", database)
    models_ready = set(body["models"].values()) == {"ok"}
    assert body["status"] == (status if models_ready else "degraded")


def test_real_check_survives_a_stopped_database(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database"] == "unavailable"


def test_errors_share_one_shape(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/nothing-here")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}
