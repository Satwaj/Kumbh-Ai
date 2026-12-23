from fastapi import APIRouter, HTTPException

from app.core.deps import Admin, Services
from app.schemas.inputs import Scenario, Speed
from app.services.seed import load_sample_data

router = APIRouter(tags=["simulator"])


@router.get("/sim")
async def simulation(services: Services, _: Admin):
    return services.live.simulation()


@router.post("/sim/start")
async def start(services: Services, _: Admin):
    services.live.running = True
    return services.live.simulation()


@router.post("/sim/pause")
async def pause(services: Services, _: Admin):
    services.live.running = False
    return services.live.simulation()


@router.post("/sim/reset")
async def reset(services: Services, _: Admin):
    await services.live.reset()
    return services.live.simulation()


@router.post("/sim/scenario")
async def scenario(body: Scenario, services: Services, _: Admin):
    await services.live.set_scenario(body.name)
    return services.live.simulation()


@router.post("/sim/speed")
async def speed(body: Speed, services: Services, _: Admin):
    services.live.speed = body.speed
    return services.live.simulation()


@router.post("/demo/reset")
async def demo_reset(services: Services, admin: Admin):
    """Back to the first second of the demo. Accounts are kept."""
    if not services.settings.demo_mode:
        raise HTTPException(403, "Demo mode is off.")
    await load_sample_data(services, clear=True)
    await services.live.reset()
    await services.events.did(admin, "demo_reset", "all")
    return services.live.simulation()
