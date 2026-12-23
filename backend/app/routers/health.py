from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.deps import Services
from app.repositories.health import HealthRepository
from app.schemas.health import Health
from app.services.health import DatabaseCheck, check_health

router = APIRouter(tags=["health"])


def health_repository(request: Request) -> DatabaseCheck:
    return HealthRepository(request.app.state.mongo)


@router.get("/health")
async def get_health(
    services: Services, database: Annotated[DatabaseCheck, Depends(health_repository)]
) -> Health:
    return await check_health(database, services.model_states())
