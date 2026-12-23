from datetime import timedelta

from fastapi import HTTPException

from app.core.assumptions import (
    FAMILY_DISTANCE_METRES,
    FAMILY_GRACE_SECONDS,
    MAX_GPS_ERROR_METRES,
)  # fmt: skip
from app.core.clock import now
from app.core.geo import LngLat, metres
from app.core.security import hash_token, new_code, new_token, read_zone_token
from app.repositories.base import Repository, Row

LIFETIME = timedelta(hours=12)
MAX_MEMBERS = 10
OLD_POSITION = timedelta(seconds=60)


class Family:
    """A small group that lasts 12 hours. Only its members see each other."""

    def __init__(self, groups: Repository, secret: str) -> None:
        self.groups = groups
        self._secret = secret

    async def create(self, name: str) -> tuple[Row, str]:
        code, key = new_code(6), new_token()
        await self.groups.add(
            {
                "code_hash": hash_token(code), "members": [_member(name, key)],
                "delete_after": now() + LIFETIME,
            }
        )  # fmt: skip
        return {"code": code}, key

    async def join(self, code: str, name: str) -> str:
        key = new_token()
        group = await self.groups.find_one({"code_hash": hash_token(code.upper()), **_alive()})
        if group is None:
            raise HTTPException(404, "No group has this code. Please check it.")
        # "No tenth member yet" is checked by the same write that adds the member.
        joined = await self.groups.change(
            group["id"],
            {"$push": {"members": _member(name, key)}},
            {f"members.{MAX_MEMBERS - 1}": {"$exists": False}},
        )
        if joined is None:
            raise HTTPException(409, f"This group is full ({MAX_MEMBERS} people).")
        return key

    async def leave(self, key: str | None) -> None:
        group = await self._group_of(key)
        mine = hash_token(key)
        left = await self.groups.change(group["id"], {"$pull": {"members": {"key_hash": mine}}})
        if left and not left["members"]:
            await self.groups.remove({"_id": group["id"], "members": []})

    async def at_place(self, key: str | None, spot: LngLat, accuracy: float) -> None:
        if accuracy > MAX_GPS_ERROR_METRES:
            return  # a bad reading would raise a false alarm, so it is ignored
        group = await self._group_of(key)
        me, leader = _find(group, key), group["members"][0]
        far_since = None
        if me["key_hash"] != leader["key_hash"] and _is_fresh(leader) and leader["spot"]:
            if metres(spot, tuple(leader["spot"])) > FAMILY_DISTANCE_METRES:
                far_since = me["far_since"] or now()
        await self._save(group, key, spot=list(spot), zone_id=None, far_since=far_since)

    async def at_zone(self, key: str | None, token: str) -> None:
        zone_id = read_zone_token(token, self._secret)
        if zone_id is None:
            raise HTTPException(422, "This QR code is not valid. Please scan the zone's QR again.")
        group = await self._group_of(key)
        await self._save(group, key, spot=None, zone_id=zone_id, far_since=None)

    async def status(self, key: str | None) -> Row:
        group = await self._group_of(key)
        leader = group["members"][0]
        mine = hash_token(key)
        return {
            "ends_at": group["delete_after"],
            "members": [
                {
                    "name": m["name"],
                    "me": m["key_hash"] == mine,
                    "leader": m is leader,
                    "location": m["spot"] and {"lng": m["spot"][0], "lat": m["spot"][1]},
                    "zone_id": m["zone_id"],
                    "seen_at": m["seen_at"],
                    "alert": _alert(m, leader),
                }
                for m in group["members"]
            ],
        }

    async def overview(self) -> Row:
        """For the control room: counts only. Nobody's place is shown."""
        groups = await self.groups.find(_alive())
        alerts = sum(
            any(_alert(m, g["members"][0]) for m in g["members"]) for g in groups if g["members"]
        )
        return {"groups": len(groups), "groups_with_alert": alerts}

    async def _group_of(self, key: str | None) -> Row:
        group = key and await self.groups.find_one(
            {"members.key_hash": hash_token(key), **_alive()}
        )
        if not group:
            raise HTTPException(404, "You are not in a family group.")
        return group

    async def _save(self, group: Row, key: str, **changes: object) -> None:
        fields = {f"members.$.{name}": value for name, value in changes.items()}
        fields["members.$.seen_at"] = now()
        await self.groups.rows.update_one(
            {"_id": group["id"], "members.key_hash": hash_token(key)}, {"$set": fields}
        )


def _member(name: str, key: str) -> Row:
    return {
        "name": name, "key_hash": hash_token(key), "spot": None, "zone_id": None,
        "far_since": None, "seen_at": now(),
    }  # fmt: skip


def _alive() -> Row:
    # MongoDB may delete an old group a little late, so its age is checked as well.
    return {"delete_after": {"$gt": now()}}


def _find(group: Row, key: str) -> Row:
    mine = hash_token(key)
    return next(member for member in group["members"] if member["key_hash"] == mine)


def _is_fresh(member: Row) -> bool:
    return now() - member["seen_at"] < OLD_POSITION


def _alert(member: Row, leader: Row) -> str | None:
    if member is leader:
        return None
    if member["zone_id"] and leader["zone_id"] and member["zone_id"] != leader["zone_id"]:
        return "different_zone"
    since = member["far_since"]
    if since and (now() - since).total_seconds() >= FAMILY_GRACE_SECONDS:
        return "too_far"
    return None
