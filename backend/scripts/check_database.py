"""Can the app reach its database? Run from backend/:  python -m scripts.check_database"""

import asyncio

from pymongo.errors import PyMongoError

from app.core.config import load_settings
from app.core.db import SCRIPT_WAIT, connect, why_not


async def main() -> None:
    settings = load_settings()
    client = connect(settings, SCRIPT_WAIT)
    try:
        # Only a signed-in user may ask this, so it also proves the name and password.
        found = await client[settings.mongodb_db].list_collection_names()
    except PyMongoError as error:
        raise SystemExit(f"NOT CONNECTED. {why_not(error)}") from None
    finally:
        await client.close()
    print(f"CONNECTED. The database has {len(found)} collections.")
    if not found:
        print("It is empty. Fill it with:  python -m scripts.seed")


if __name__ == "__main__":
    asyncio.run(main())
