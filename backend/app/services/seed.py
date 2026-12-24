import asyncio
import json
from pathlib import Path
from typing import TYPE_CHECKING

from app.core.assumptions import DEMO_CAPACITY, DEMO_RADIUS, DEMO_ZONE, ZONES
from app.core.geo import circle, point
from app.core.security import hash_password
from app.repositories.base import Repository, Row

if TYPE_CHECKING:
    from app.services.container import Container

DATA = Path(__file__).resolve().parents[2] / "data"

# (id, name, type, zone where the team waits). Sample teams for the demo.
TEAMS = [
    ("medical_1", "Medical team 1", "medical", "ramkund"),
    ("medical_2", "Medical team 2", "medical", "tapovan"),
    ("medical_3", "Medical team 3", "medical", "trimbakeshwar"),
    ("police_1", "Police team 1", "police", "panchavati"),
    ("police_2", "Police team 2", "police", "cbs"),
    ("police_3", "Police team 3", "police", "nashik_road"),
    ("police_4", "Police team 4", "police", "kushavarta"),
    ("sanitation_1", "Sanitation team 1", "sanitation", "ramkund"),
    ("utility_1", "Water and power team 1", "utility", "kalaram"),
]
LIVE_DATA = [
    "zone_states", "readings", "phone_sessions", "complaints", "incidents", "alerts",
    "lost_cases", "photos", "bands", "family_groups", "plans", "events",
]  # fmt: skip


def zone_rows() -> list[Row]:
    places = json.loads((DATA / "zones.json").read_text(encoding="utf-8"))["zones"]
    rows = [
        {
            "id": place["id"], "name": place["name"], "mode": "simulated",
            "centre": point(*place["centre"]), "radius": ZONES[place["id"]]["radius"],
            "polygon": circle(place["centre"], ZONES[place["id"]]["radius"]),
            "safe_capacity": ZONES[place["id"]]["capacity"], "osm": place["osm"],
        }
        for place in places
    ]  # fmt: skip
    demo = {
        "id": DEMO_ZONE, "name": "Demo Zone", "mode": "real", "centre": None, "polygon": None,
        "radius": DEMO_RADIUS, "safe_capacity": DEMO_CAPACITY, "osm": None,
    }  # fmt: skip
    return [demo, *rows]


async def load_sample_data(services: "Container", clear: bool = False) -> None:
    """Zones, facilities and teams. With `clear`, everything people entered is removed too."""
    db = services.zones.rows.database
    if clear:
        for name in LIVE_DATA:
            await db[name].delete_many({})
    zones = zone_rows()
    await services.zones.replace_all(zones)
    facilities = json.loads((DATA / "facilities.json").read_text(encoding="utf-8"))
    await services.facilities.replace_all(
        [
            {**{k: row[k] for k in ("id", "type", "name", "sample")}, "location": point(*row["at"])}
            for row in facilities
        ]
    )
    if not clear and await services.teams.rows.count_documents({}):
        return  # seeding again must not free a team that is out on a task
    centres = {zone["id"]: zone["centre"] for zone in zones}
    await services.teams.replace_all(
        [
            {
                "id": team_id, "name": name, "type": kind, "location": centres[zone_id],
                "status": "free", "incident_id": None, "sample": True,
            }
            for team_id, name, kind, zone_id in TEAMS
        ]
    )  # fmt: skip


async def prepare(services: "Container") -> None:
    """First start on a new database: fills it, so nobody has to run a script on the host."""
    if not await services.zones.rows.count_documents({}):
        await load_sample_data(services)


async def prepare_demo_users(services: "Container") -> None:
    """The sign-ins always follow the passwords in the settings."""
    settings = services.settings
    admin, field = settings.demo_admin_password, settings.demo_field_password
    if settings.demo_mode and admin and field:
        await add_demo_users(
            services.accounts.users, admin.get_secret_value(), field.get_secret_value()
        )


async def add_demo_users(users: Repository, admin_password: str, field_password: str) -> None:
    people = [
        ("admin@demo.local", "Control room", "admin", None, admin_password),
        ("medical@demo.local", "Medical team 1", "field", "medical_1", field_password),
        ("police@demo.local", "Police team 1", "field", "police_1", field_password),
    ]
    for email, name, role, team_id, password in people:
        user = {
            "email": email, "name": name, "role": role, "team_id": team_id,
            "password_hash": await asyncio.to_thread(hash_password, password),
        }  # fmt: skip
        await users.rows.replace_one({"_id": email}, user, upsert=True)
