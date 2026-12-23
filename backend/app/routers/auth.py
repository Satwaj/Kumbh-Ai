from fastapi import APIRouter, Depends, Request, Response

from app.core.deps import SESSION_COOKIE, Services, User, set_cookie
from app.core.rate_limit import limit
from app.core.security import SESSION_HOURS
from app.schemas.inputs import Login, Register

router = APIRouter(prefix="/auth", tags=["login"])


def _start_session(request: Request, response: Response, services: Services, user: dict) -> dict:
    token = services.accounts.session_for(user)
    set_cookie(request, response, SESSION_COOKIE, token, SESSION_HOURS * 3600)
    return services.accounts.view(user)


@router.post("/register", status_code=201, dependencies=[Depends(limit("register", 10))])
async def register(body: Register, request: Request, response: Response, services: Services):
    user = await services.accounts.register(body.name, body.email, body.password)
    return _start_session(request, response, services, user)


@router.post("/login", dependencies=[Depends(limit("login", 10))])
async def login(body: Login, request: Request, response: Response, services: Services):
    user = await services.accounts.sign_in(body.email, body.password)
    return _start_session(request, response, services, user)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.get("/me")
async def me(user: User, request: Request, response: Response, services: Services):
    # Renews the short session, so a control room is not signed out in the middle of a shift.
    return _start_session(request, response, services, user)
