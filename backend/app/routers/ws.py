from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.deps import SESSION_COOKIE

router = APIRouter()


@router.websocket("/ws")
async def live_updates(screen: WebSocket) -> None:
    services = screen.app.state.container
    user = await services.accounts.who(screen.cookies.get(SESSION_COOKIE))
    allowed = user is not None and user["role"] in {"admin", "field"}
    # Browsers send cookies with a socket from any site, so the site itself must be checked.
    if not allowed or screen.headers.get("origin") not in services.settings.origins:
        await screen.close(code=1008)
        return
    await screen.accept()
    services.hub.add(screen, user["role"])
    try:
        while True:
            await screen.receive_text()
    except WebSocketDisconnect:
        services.hub.remove(screen)
