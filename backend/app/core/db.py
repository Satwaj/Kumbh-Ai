from pymongo import AsyncMongoClient

from app.core.config import Settings


def connect(settings: Settings) -> AsyncMongoClient:
    # A short timeout: a stopped database must show as "unavailable", not hang the page.
    return AsyncMongoClient(
        settings.mongodb_url.get_secret_value(), serverSelectionTimeoutMS=2000, tz_aware=True
    )
