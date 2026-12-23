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
from app.routers import auth, control, health, help, pilgrim, simulation, ws, zones
from app.services.container import Container

log = logging.getLogger(__name__)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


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
        except PyMongoError:
            log.warning("The database is not available. The app starts and keeps trying.")
        live = asyncio.create_task(services.live.run()) if settings.live_updates else None
        yield
        if live:
            live.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await live
        await app.state.mongo.close()

    app = FastAPI(title="Kumbh Suraksha AI", lifespan=lifespan)
    app.state.settings = settings
    app.state.limiter = RateLimiter()
    add_error_handlers(app)

    @app.middleware("http")
    async def only_our_site(request: Request, call_next):
        """Another website must not be able to act with a signed-in person's cookie."""
        origin = request.headers.get("origin")
        if request.method not in SAFE_METHODS and origin and origin not in settings.origins:
            return error_response(403, "not_allowed", "This website may not use the API.")
        return await call_next(request)

    for part in (health, auth, zones, help, pilgrim, control, simulation):
        app.include_router(part.router, prefix="/api/v1")
    app.include_router(ws.router)
    return app
