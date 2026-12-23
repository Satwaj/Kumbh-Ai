from typing import Protocol

from app.schemas.health import Health, ServiceState


class DatabaseCheck(Protocol):
    async def database_is_up(self) -> bool: ...


def _state(works: bool) -> ServiceState:
    return "ok" if works else "unavailable"


async def check_health(database: DatabaseCheck, models: dict[str, bool]) -> Health:
    up = await database.database_is_up()
    return Health(
        status="ok" if up and all(models.values()) else "degraded",
        api="ok",
        database=_state(up),
        models={name: _state(ready) for name, ready in models.items()},
    )
