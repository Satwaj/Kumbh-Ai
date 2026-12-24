from pymongo import ASCENDING, DESCENDING, GEOSPHERE, AsyncMongoClient, IndexModel
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import (
    ConfigurationError,
    InvalidURI,
    OperationFailure,
    PyMongoError,
    ServerSelectionTimeoutError,
)

from app.core.config import Settings

DAY = 24 * 60 * 60
# A short wait: a stopped database must show as "unavailable", not hang the page.
PAGE_WAIT = 2000
# A script has nobody waiting, and the first contact with an online database is slow.
SCRIPT_WAIT = 20_000
WRONG_LOGIN = {18, 8000}  # MongoDB's own code, and the one Atlas uses


def connect(settings: Settings, wait: int = PAGE_WAIT) -> AsyncMongoClient:
    return AsyncMongoClient(
        settings.mongodb_url.get_secret_value(), serverSelectionTimeoutMS=wait, tz_aware=True
    )


def why_not(error: PyMongoError) -> str:
    """What to repair, in plain words. MongoDB's own text can hold a piece of the password."""
    if isinstance(error, InvalidURI | ConfigurationError):
        return (
            "MONGODB_URL is not a correct address. Copy it again from Atlas. If the password "
            "has signs like @ : / #, choose one with only letters and numbers."
        )
    if isinstance(error, OperationFailure) and error.code in WRONG_LOGIN:
        return (
            "The database refused the user name or password in MONGODB_URL. Is <db_password> "
            "replaced by the password of the database user, without < and >?"
        )
    if isinstance(error, ServerSelectionTimeoutError):
        return (
            "The database does not answer. For Atlas, check that Network Access allows this "
            "computer and that the cluster is not paused."
        )
    return f"The database reported a problem ({type(error).__name__})."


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
