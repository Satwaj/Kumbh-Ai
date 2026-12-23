import io

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.core.assumptions import DEMO_RADIUS
from app.core.clock import now
from app.core.deps import Admin, Paging, Services, Staff, set_cookie
from app.core.geo import circle, point
from app.core.rate_limit import limit
from app.core.security import sign_zone
from app.schemas.inputs import JoinZone, Place, VolunteerReport

router = APIRouter(tags=["zones"])

PUBLIC = [
    "zone_id", "name", "mode", "centre", "people", "confidence", "level", "safe_capacity", "at",
]  # fmt: skip
PHONE_COOKIE = "phone"


def _zone(services: Services, zone_id: str) -> dict:
    state = services.live.current.get(zone_id)
    if state is None:
        raise HTTPException(404, "This zone does not exist.")
    return state


@router.get("/zones")
async def zones(services: Services):
    return {
        "items": [
            {
                **{key: state[key] for key in PUBLIC},
                "polygon": services.live.zones[zone_id]["polygon"],
            }
            for zone_id, state in services.live.current.items()
        ]
    }


@router.get("/zones/{zone_id}")
async def zone(zone_id: str, services: Services):
    return {key: _zone(services, zone_id)[key] for key in PUBLIC}


@router.get("/zones/{zone_id}/detail")
async def detail(zone_id: str, services: Services, _: Admin):
    return _zone(services, zone_id)


@router.get("/zones/{zone_id}/history")
async def history(zone_id: str, services: Services, page: Paging, _: Admin):
    _zone(services, zone_id)
    rows = await services.states.find(
        {"zone_id": zone_id}, sort="at", limit=page.limit, skip=page.skip
    )
    keys = ["at", "sim_minute", "people", "score", "level", "confidence"]
    return {"items": [{key: row[key] for key in keys} for row in rows]}


@router.get("/zones/{zone_id}/forecast")
async def forecast(zone_id: str, services: Services, _: Admin):
    state = _zone(services, zone_id)
    return {
        "now": state["people"],
        "forecast": state["forecast"],
        "note": state["forecast_note"],
        "simulated": state["mode"] == "simulated",
    }


@router.get("/zones/{zone_id}/sources")
async def sources(zone_id: str, services: Services, _: Admin):
    state = _zone(services, zone_id)
    return {key: state[key] for key in ("sources", "confidence", "sources_disagree", "people")}


@router.get("/zones/{zone_id}/qr")
async def zone_qr(zone_id: str, request: Request, services: Services, _: Admin):
    _zone(services, zone_id)
    settings = services.settings
    # Use the address the admin is on, but only if it is one of ours.
    host = request.headers.get("host", "")
    site = next((o for o in settings.origins if o.partition("://")[2] == host), settings.origins[0])
    token = sign_zone(zone_id, settings.signing_secret.get_secret_value())
    picture = io.BytesIO()
    qrcode.make(f"{site}/join?token={token}", box_size=14).save(picture, format="PNG")
    return Response(
        picture.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"}
    )


@router.put("/zones/{zone_id}/place")
async def set_place(zone_id: str, body: Place, services: Services, admin: Admin):
    """Puts the Demo Zone where the demo is held. Real places of the Kumbh cannot be moved."""
    if _zone(services, zone_id)["mode"] != "real":
        raise HTTPException(422, "Only the Demo Zone can be moved.")
    changes = {"centre": point(*body.spot()), "polygon": circle(body.spot(), DEMO_RADIUS)}
    services.live.zones[zone_id] = await services.zones.change(zone_id, changes)
    await services.events.did(admin, "move_zone", zone_id)
    return {"zone_id": zone_id, "centre": body}


@router.post("/volunteer-reports", status_code=201, dependencies=[Depends(limit("volunteer", 30))])
async def volunteer_report(body: VolunteerReport, services: Services, user: Staff):
    if _zone(services, body.zone_id)["mode"] != "real":
        raise HTTPException(422, "This zone shows simulated data, so a real count cannot be added.")
    row = await services.readings.add(
        {
            "zone_id": body.zone_id,
            "source": "report",
            "value": body.people,
            "by": user["id"],
            "at": now(),
        }
    )
    return {"id": row["id"]}


@router.post("/presence/join", dependencies=[Depends(limit("join", 60))])
async def join(body: JoinZone, request: Request, response: Response, services: Services):
    session = request.cookies.get(PHONE_COOKIE)
    if body.token:
        session, zone_id = await services.presence.join_by_code(body.token, session)
    else:
        session, zone_id = await services.presence.join_by_place(
            body.lng, body.lat, body.accuracy, session
        )
    set_cookie(request, response, PHONE_COOKIE, session, 12 * 3600)
    return {"zone_id": zone_id, "name": services.live.zones[zone_id]["name"]}


@router.post("/presence/heartbeat", status_code=204)
async def heartbeat(request: Request, services: Services) -> None:
    await services.presence.heartbeat(request.cookies.get(PHONE_COOKIE))


@router.post("/presence/leave", status_code=204)
async def leave(request: Request, services: Services) -> None:
    await services.presence.leave(request.cookies.get(PHONE_COOKIE))
