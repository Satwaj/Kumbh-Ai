from typing import Annotated

from fastapi import Depends, HTTPException, Query, Request, Response

from app.repositories.base import Row
from app.services.container import Container

# Named after the app: browsers share cookies between all projects on localhost.
SESSION_COOKIE = "kumbh_session"


def get_container(request: Request) -> Container:
    return request.app.state.container


Services = Annotated[Container, Depends(get_container)]


async def signed_in(request: Request, services: Services) -> Row:
    user = await services.accounts.who(request.cookies.get(SESSION_COOKIE))
    if user is None:
        raise HTTPException(401, "Please sign in.")
    return user


User = Annotated[Row, Depends(signed_in)]


def allow(*roles: str):
    async def check(user: User) -> Row:
        if user["role"] not in roles:
            raise HTTPException(403, "Your account cannot do this.")
        return user

    return check


Admin = Annotated[Row, Depends(allow("admin"))]
Staff = Annotated[Row, Depends(allow("admin", "field"))]


class Page:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
        skip: Annotated[int, Query(ge=0, le=10_000)] = 0,
    ) -> None:
        self.limit = limit
        self.skip = skip


Paging = Annotated[Page, Depends()]


def set_cookie(request: Request, response: Response, name: str, value: str, max_age: int) -> None:
    # The public demo link is https while the app itself still runs in development mode.
    secure = (
        request.app.state.settings.app_env == "production"
        or request.headers.get("x-forwarded-proto") == "https"
    )
    response.set_cookie(
        name, value, max_age=max_age, httponly=True, secure=secure, samesite="lax", path="/"
    )
