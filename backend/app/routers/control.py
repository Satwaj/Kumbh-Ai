from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AwareDatetime

from app.core.clock import now
from app.core.deps import Admin, Services, Staff
from app.schemas.inputs import PlanChoice
from app.services.container import ARTIFACTS

router = APIRouter(tags=["control room"])


@router.get("/live")
async def live_picture(services: Services, _: Staff):
    """Everything a staff screen needs to start, or to catch up after a lost connection."""
    return {
        "zones": list(services.live.current.values()),
        "simulation": services.live.simulation(),
        "email_is_on": services.mailer.is_on,
    }


@router.post("/planner/run", status_code=201)
async def run_planner(services: Services, _: Admin):
    return await services.planner.run()


@router.post("/planner/{plan_id}/accept")
async def accept_plan(plan_id: str, body: PlanChoice, services: Services, admin: Admin):
    return await services.planner.accept(plan_id, body.option, admin)


@router.post("/planner/{plan_id}/reject")
async def reject_plan(plan_id: str, services: Services, admin: Admin):
    return await services.planner.reject(plan_id, admin)


@router.get("/hotspots")
async def hotspots(services: Services, _: Admin):
    return {"items": await services.insight.hotspots()}


@router.get("/staffing")
async def staffing(services: Services, _: Admin):
    return {"items": await services.insight.staffing()}


@router.get("/replay")
async def replay(
    services: Services, _: Admin,
    start: Annotated[AwareDatetime | None, Query()] = None,
    end: Annotated[AwareDatetime | None, Query()] = None,
):  # fmt: skip
    end = end or now()
    return await services.insight.replay(start or end - timedelta(minutes=30), end)


@router.get("/report")
async def shift_report(services: Services, _: Admin, hours: Annotated[int, Query(ge=1, le=12)] = 8):
    return await services.report.make(hours)


@router.get("/ml/metrics")
async def model_metrics(services: Services, _: Admin):
    return services.insight.model_results(ARTIFACTS)
