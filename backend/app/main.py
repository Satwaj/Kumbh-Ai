from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import Settings, load_settings
from app.core.db import connect
from app.core.errors import add_error_handlers
from app.routers import health


def create_app(settings: Settings | None = None) -> FastAPI:
    """Run with: uvicorn app.main:create_app --factory"""
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.mongo = connect(settings)
        yield
        await app.state.mongo.close()

    app = FastAPI(title="Kumbh Suraksha AI", lifespan=lifespan)
    app.state.settings = settings
    add_error_handlers(app)
    app.include_router(health.router, prefix="/api/v1")
    return app
