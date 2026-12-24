import asyncio

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app.core.clock import now
from app.core.security import hash_password, make_session, password_matches, read_session
from app.repositories.base import Repository, Row


class Accounts:
    def __init__(self, users: Repository, secret: str) -> None:
        self.users = users
        self._secret = secret

    async def register(self, name: str, email: str, password: str) -> Row:
        """Everyone who registers is a citizen. Other roles are given by the team, not chosen."""
        # Passwords are slow to check on purpose. In a thread, nobody else has to wait for it.
        password_hash = await asyncio.to_thread(hash_password, password)
        try:
            return await self.users.add(
                {
                    "name": name.strip(),
                    "email": email.lower(),
                    "password_hash": password_hash,
                    "role": "citizen",
                    "team_id": None,
                    "created_at": now(),
                }
            )
        except DuplicateKeyError:
            raise HTTPException(409, "This email already has an account.") from None

    async def sign_in(self, email: str, password: str) -> Row:
        user = await self.users.find_one({"email": email.lower()})
        stored = user and user["password_hash"]
        if not await asyncio.to_thread(password_matches, password, stored):
            raise HTTPException(401, "Email or password is wrong.")
        return user

    def session_for(self, user: Row) -> str:
        return make_session(user["id"], self._secret, now())

    async def who(self, token: str | None) -> Row | None:
        user_id = read_session(token, self._secret) if token else None
        return await self.users.get(user_id) if user_id else None

    @staticmethod
    def view(user: Row) -> Row:
        return {key: user.get(key) for key in ("id", "name", "email", "role", "team_id")}
