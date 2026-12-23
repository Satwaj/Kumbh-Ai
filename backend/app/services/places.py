from app.core.geo import LngLat, lat_lng, metres
from app.repositories.base import Repository, Row, near

FACILITY_TYPES = ["hospital", "pharmacy", "toilet", "water", "food", "police", "parking"]


class Places:
    def __init__(self, facilities: Repository) -> None:
        self._rows = facilities

    async def near(self, spot: LngLat, kind: str | None, limit: int) -> list[Row]:
        where: Row = {"location": near(*spot, max_metres=5000)}
        if kind:
            where["type"] = kind
        return [
            {
                "id": row["id"],
                "type": row["type"],
                "name": row["name"],
                "sample": row["sample"],
                "location": lat_lng(row["location"]),
                "metres": round(metres(spot, tuple(row["location"]["coordinates"]))),
            }
            for row in await self._rows.find(where, limit=limit)
        ]

    async def counts(self) -> dict[str, int]:
        return {
            kind: await self._rows.rows.count_documents({"type": kind}) for kind in FACILITY_TYPES
        }
