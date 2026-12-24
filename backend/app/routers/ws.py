import asyncio
import contextlib

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.core.deps import SESSION_COOKIE
from app.schemas.inputs import CameraSetup
from app.services.camera import CameraRun
from app.services.container import Container

router = APIRouter()

NOT_ALLOWED = 1008
NOT_AVAILABLE = 1013


async def _let_in(screen: WebSocket, *roles: str) -> dict | None:
    """Opens the socket for the right people on our own site, and closes it for everyone else."""
    services: Container = screen.app.state.container
    user = await services.accounts.who(screen.cookies.get(SESSION_COOKIE))
    # Browsers send cookies with a socket from any site, so the site itself must be checked.
    ours = screen.headers.get("origin") in services.settings.origins
    if user is None or user["role"] not in roles or not ours:
        await screen.close(code=NOT_ALLOWED)
        return None
    await screen.accept()
    return user


@router.websocket("/ws")
async def live_updates(screen: WebSocket) -> None:
    user = await _let_in(screen, "admin", "field")
    if user is None:
        return
    hub = screen.app.state.container.hub
    hub.add(screen, user["role"])
    try:
        while True:
            await screen.receive_text()
    except WebSocketDisconnect:
        hub.remove(screen)


@router.websocket("/ws/camera")
async def camera(screen: WebSocket) -> None:
    """Text is the set-up, bytes are JPEG frames. Answers with the people found in each frame."""
    if await _let_in(screen, "admin") is None:
        return
    services: Container = screen.app.state.container
    if services.people_finder is None:
        await screen.close(code=NOT_AVAILABLE)
        return
    run = CameraRun(services.people_finder, services.camera, screen.send_json)
    worker = asyncio.create_task(run.work())
    try:
        while True:
            message = await screen.receive()
            if message["type"] == "websocket.disconnect":
                break
            if message.get("bytes"):
                run.frame(message["bytes"])
            elif message.get("text"):
                await _set_up(screen, services, run, message["text"])
    finally:
        worker.cancel()
        run.stop()
        with contextlib.suppress(asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
            await worker


async def _set_up(screen: WebSocket, services: Container, run: CameraRun, text: str) -> None:
    try:
        setup = CameraSetup.model_validate_json(text)
    except ValidationError:
        await screen.send_json({"error": "The camera settings are not valid."})
        return
    zone = services.live.zones.get(setup.zone_id) if setup.zone_id else None
    if setup.zone_id and (zone is None or zone["mode"] != "real"):
        await screen.send_json({"error": "A camera can only count for a real zone."})
        return
    run.set_up(setup.zone_id, setup.area, setup.area_m2)
