from typing import Protocol

from app.schemas.health import Health


class DatabaseCheck(Protocol):
    async def database_is_up(self) -> bool: ...


async def check_health(database: DatabaseCheck) -> Health:
    up = await database.database_is_up()
    return Health(
        status="ok" if up else "degraded",
        api="ok",
        database="ok" if up else "unavailable",
        models={},
    )
