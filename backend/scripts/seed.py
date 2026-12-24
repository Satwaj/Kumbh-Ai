"""Load zones, facilities, teams and demo accounts. Run from backend/:  python -m scripts.seed"""

import asyncio

from pymongo.errors import PyMongoError

from app.core.config import load_settings
from app.core.db import SCRIPT_WAIT, connect, ensure_indexes, why_not
from app.services.container import Container
from app.services.seed import add_demo_users, load_sample_data


async def main() -> None:
    settings = load_settings()
    client = connect(settings, SCRIPT_WAIT)
    db = client[settings.mongodb_db]
    await ensure_indexes(db)
    services = Container(db, settings)
    await load_sample_data(services)
    print("Zones, facilities and teams are loaded.")
    admin, field = settings.demo_admin_password, settings.demo_field_password
    if admin and field:
        await add_demo_users(
            services.accounts.users, admin.get_secret_value(), field.get_secret_value()
        )
        print("Accounts: admin@demo.local, medical@demo.local, police@demo.local")
    else:
        print("No accounts made: DEMO_ADMIN_PASSWORD and DEMO_FIELD_PASSWORD are not set.")
    await client.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except PyMongoError as error:
        raise SystemExit(f"NOT LOADED. {why_not(error)}") from None
