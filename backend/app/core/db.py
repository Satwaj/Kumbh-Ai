from pymongo import ASCENDING, DESCENDING, GEOSPHERE, AsyncMongoClient, IndexModel
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import Settings

DAY = 24 * 60 * 60


def connect(settings: Settings) -> AsyncMongoClient:
    # A short timeout: a stopped database must show as "unavailable", not hang the page.
    return AsyncMongoClient(
        settings.mongodb_url.get_secret_value(), serverSelectionTimeoutMS=2000, tz_aware=True
    )


def _expire(field: str, seconds: int = 0) -> IndexModel:
    return IndexModel([(field, ASCENDING)], expireAfterSeconds=seconds)


INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel("email", unique=True)],
    "zones": [IndexModel([("polygon", GEOSPHERE)])],
    "readings": [IndexModel([("zone_id", 1), ("at", DESCENDING)]), _expire("at", 7 * DAY)],
    "zone_states": [IndexModel([("zone_id", 1), ("at", DESCENDING)]), _expire("at", 7 * DAY)],
    "phone_sessions": [IndexModel([("zone_id", 1), ("last_seen", 1)]), _expire("last_seen", 60)],
    "complaints": [
        IndexModel([("location", GEOSPHERE)]),
        IndexModel("tracking_hash", unique=True),
        IndexModel([("at", DESCENDING)]),
    ],
    "incidents": [
        IndexModel([("location", GEOSPHERE)]),
        IndexModel([("status", 1), ("created_at", DESCENDING)]),
        IndexModel([("device_hash", 1), ("status", 1)]),
    ],
    "alerts": [
        IndexModel([("status", 1), ("created_at", DESCENDING)]),
        # The database itself refuses a second open alert about the same thing.
        IndexModel("open_key", unique=True, partialFilterExpression={"open_key": {"$type": 2}}),
    ],
    "teams": [IndexModel([("location", GEOSPHERE)]), IndexModel([("type", 1), ("status", 1)])],
    "facilities": [IndexModel([("location", GEOSPHERE)]), IndexModel("type")],
    "lost_cases": [
        IndexModel([("status", 1), ("created_at", DESCENDING)]),
        IndexModel("code_hash", unique=True),
        _expire("delete_after"),
    ],
    "photos": [_expire("delete_after")],
    "bands": [IndexModel("token_hash", unique=True), IndexModel("owner_id")],
    "family_groups": [IndexModel("code_hash", unique=True), _expire("delete_after")],
    "plans": [IndexModel([("created_at", DESCENDING)])],
    "events": [IndexModel([("at", DESCENDING)])],
    "audit_logs": [IndexModel([("at", DESCENDING)])],
}


async def ensure_indexes(db: AsyncDatabase) -> None:
    for name, indexes in INDEXES.items():
        await db[name].create_indexes(indexes)
