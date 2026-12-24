import secrets
from typing import Any

from pymongo import DESCENDING, ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

Row = dict[str, Any]


def clean(row: Row | None) -> Row | None:
    """MongoDB's `_id` becomes `id` everywhere outside the repositories."""
    if row is None:
        return None
    return {"id": row["_id"], **{key: value for key, value in row.items() if key != "_id"}}


class Repository:
    """The common reads and writes of one collection. Filters come from code, never from input."""

    def __init__(self, db: AsyncDatabase, name: str) -> None:
        self.rows = db[name]

    async def add(self, row: Row) -> Row:
        stored = {"_id": row.get("id") or secrets.token_hex(8)}
        stored |= {key: value for key, value in row.items() if key != "id"}
        await self.rows.insert_one(stored)
        return clean(stored)

    async def get(self, row_id: str) -> Row | None:
        return clean(await self.rows.find_one({"_id": row_id}))

    async def find_one(self, where: Row) -> Row | None:
        return clean(await self.rows.find_one(where))

    async def find(
        self, where: Row | None = None, *, sort: str | None = None, limit: int = 0, skip: int = 0
    ) -> list[Row]:
        cursor = self.rows.find(where or {}).skip(skip).limit(limit)
        if sort:
            cursor = cursor.sort(sort, DESCENDING)
        return [clean(row) async for row in cursor]

    async def page(self, where: Row, *, sort: str, limit: int, skip: int) -> Row:
        items = await self.find(where, sort=sort, limit=limit, skip=skip)
        return {"items": items, "total": await self.rows.count_documents(where)}

    async def summary(self, steps: list[Row]) -> list[Row]:
        """Lets the database count, so that thousands of rows are not sent to the app."""
        cursor = await self.rows.aggregate(steps, allowDiskUse=True)
        return [clean(row) async for row in cursor]

    async def change(self, row_id: str, changes: Row, only_if: Row | None = None) -> Row | None:
        """One atomic update. Returns the new row, or None if `only_if` no longer holds."""
        row = await self.rows.find_one_and_update(
            {"_id": row_id, **(only_if or {})},
            changes if any(key.startswith("$") for key in changes) else {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )
        return clean(row)

    async def remove(self, where: Row) -> int:
        return (await self.rows.delete_many(where)).deleted_count

    async def replace_all(self, rows: list[Row]) -> None:
        await self.rows.delete_many({})
        if rows:
            await self.rows.insert_many([{"_id": r["id"], **_without_id(r)} for r in rows])


def _without_id(row: Row) -> Row:
    return {key: value for key, value in row.items() if key != "id"}


def near(lng: float, lat: float, max_metres: float) -> Row:
    """Nearest first."""
    return {
        "$near": {
            "$geometry": {"type": "Point", "coordinates": [lng, lat]},
            "$maxDistance": max_metres,
        }
    }
