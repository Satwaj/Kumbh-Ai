import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from pymongo.errors import PyMongoError

from app.core.config import Settings, load_settings
from app.core.db import connect, ensure_indexes
from app.core.errors import add_error_handlers, error_response
from app.core.rate_limit import RateLimiter
from app.core.website import SAFETY_HEADERS, add_website
from app.routers import auth, control, health, help, pilgrim, simulation, ws, zones
from app.services.container import BACKEND, Container
from app.services.seed import prepare, prepare_demo_users

log = logging.getLogger(__name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


async def _warm_up(services: Container) -> None:
    """The slow part of a start. The site is already open while this runs."""
    try:
        await prepare_demo_users(services)
    except PyMongoError:
        log.warning("The demo users could not be saved.")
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
        db = app.state.mongo[settings.mongodb_db]
        services = app.state.container = Container(db, settings)
        try:
            await ensure_indexes(db)
            if settings.live_updates:
                await prepare(services)
        except PyMongoError:
            log.warning("The database is not available. The app starts and keeps trying.")
        running = []
        if settings.live_updates:
            running = [
                asyncio.create_task(services.live.run()),
                asyncio.create_task(_warm_up(services)),
            ]
        else:
            services.load_models()
        yield
        for task in running:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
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
