from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError


class HealthRepository:
    def __init__(self, client: AsyncMongoClient) -> None:
        self._client = client

    async def database_is_up(self) -> bool:
        try:
            await self._client.admin.command("ping")
        except PyMongoError:
            return False
        return True
