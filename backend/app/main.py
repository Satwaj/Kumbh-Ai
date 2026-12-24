import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from pymongo.errors import PyMongoError

from app.core.config import Settings, load_settings
from app.core.db import connect, ensure_indexes, why_not
from app.core.errors import add_error_handlers, error_response
from app.core.rate_limit import RateLimiter
from app.core.website import SAFETY_HEADERS, add_website
from app.routers import auth, control, health, help, pilgrim, simulation, ws, zones
from app.services.container import BACKEND, Container
from app.services.seed import prepare, prepare_demo_users

log = logging.getLogger(__name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
RETRY_SECONDS = 3


async def _prepare_data(services: Container) -> None:
    """An online database can be slow or away at first, so this keeps trying."""
    while True:
        try:
            await ensure_indexes(services.db)
            await prepare(services)
            return
        except PyMongoError as error:
            log.warning("%s Trying again.", why_not(error))
            await asyncio.sleep(RETRY_SECONDS)


async def _work(services: Container) -> None:
    """Everything that happens behind the open site: data first, then live updates and AI."""
    await _prepare_data(services)
    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(services.live.run())
        tasks.create_task(_warm_up(services))


def _say_if_stopped(work: asyncio.Task) -> None:
    if not work.cancelled() and work.exception():
        log.error("Live updates have stopped.", exc_info=work.exception())


async def _warm_up(services: Container) -> None:
    try:
        await prepare_demo_users(services)
    except PyMongoError as error:
        log.warning("The demo users could not be saved. %s", why_not(error))
    try:
        await asyncio.to_thread(services.load_models)
    except Exception:
        log.exception("The AI models could not be loaded. The site works without them.")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Run with: uvicorn app.main:create_app --factory"""
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.mongo = connect(settings)
        services = app.state.container = Container(app.state.mongo[settings.mongodb_db], settings)
        work = None
        if settings.live_updates:
            work = asyncio.create_task(_work(services))
            work.add_done_callback(_say_if_stopped)
        else:
            services.load_models()
            with contextlib.suppress(PyMongoError):
                await ensure_indexes(services.db)
        yield
        if work:
            work.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await work
        await app.state.mongo.close()

    # The try-it page is handy at home, but no visitor of the public website needs it.
    hidden = {"docs_url": None, "redoc_url": None, "openapi_url": None}
    live_site = settings.app_env == "production"
    app = FastAPI(title="Kumbh Suraksha AI", lifespan=lifespan, **(hidden if live_site else {}))
    app.state.settings = settings
    app.state.limiter = RateLimiter()
    add_error_handlers(app)

    @app.middleware("http")
    async def only_our_site(request: Request, call_next):
        """Another website must not be able to act with a signed-in person's cookie."""
        origin = request.headers.get("origin")
        if request.method not in SAFE_METHODS and origin and origin not in settings.origins:
            return error_response(403, "not_allowed", "This website may not use the API.")
        response = await call_next(request)
        response.headers.update(SAFETY_HEADERS)
        return response

    for part in (health, auth, zones, help, pilgrim, control, simulation):
        app.include_router(part.router, prefix="/api/v1")
    app.include_router(ws.router)
    add_website(app, BACKEND.parent / "frontend" / "dist")
    return app
