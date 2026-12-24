from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.core.deps import Admin, Paging, Services, Staff, set_cookie
from app.core.rate_limit import limit
from app.schemas.inputs import AssignTeam, Complaint, IncidentChange, Sos

router = APIRouter(tags=["help"])

DEVICE_COOKIE = "kumbh_device"


@router.post("/complaints", status_code=201, dependencies=[Depends(limit("complaint", 10))])
async def complain(body: Complaint, services: Services):
    spot = body.place.spot() if body.place else None
    return await services.complaints.report(body.text, spot, body.zone_id)


@router.get("/complaints/{code}", dependencies=[Depends(limit("track", 30))])
async def complaint_status(code: str, services: Services):
    return await services.complaints.status(code)


@router.post("/sos", status_code=201, dependencies=[Depends(limit("sos", 20))])
async def sos(body: Sos, request: Request, response: Response, services: Services):
    spot = body.place.spot() if body.place else None
    call, device = await services.complaints.sos(spot, request.cookies.get(DEVICE_COOKIE))
    set_cookie(request, response, DEVICE_COOKIE, device, 24 * 3600)
    return call


@router.get("/incidents")
async def incidents(services: Services, page: Paging, user: Staff, open_only: bool = True):
    where: dict = {"status": {"$ne": "resolved"}} if open_only else {}
    if user["role"] == "field":
        where["team_id"] = user["team_id"] or "none"
    return await services.incidents.worklist(where, services.live.scores(), page.limit, page.skip)


@router.patch("/incidents/{incident_id}")
async def change_incident(incident_id: str, body: IncidentChange, services: Services, user: Staff):
    changes = body.model_dump(exclude={"status"}, exclude_none=True)
    if changes:
        if user["role"] != "admin":
            raise HTTPException(403, "Only the control room can change the type or urgency.")
        await services.incidents.update(incident_id, {**changes, "needs_review": False})
        await services.events.did(user, "review_incident", incident_id)
    if body.status:
        return await services.incidents.step(incident_id, body.status, user)
    return await services.incidents.show(incident_id, user)


@router.get("/incidents/{incident_id}/suggestions")
async def suggestions(incident_id: str, services: Services, _: Admin):
    return {"items": await services.incidents.suggestions(incident_id)}


@router.post("/incidents/{incident_id}/assign")
async def assign(incident_id: str, body: AssignTeam, services: Services, admin: Admin):
    return await services.incidents.assign(incident_id, body.team_id, admin)


@router.get("/teams")
async def teams(services: Services, _: Staff):
    return {"items": [services.incidents.team_view(t) for t in await services.teams.find()]}


@router.get("/alerts")
async def alerts(services: Services, page: Paging, _: Admin, open_only: bool = True):
    where = {"status": {"$ne": "resolved"}} if open_only else {}
    return await services.alerts.rows.page(
        where, sort="created_at", limit=page.limit, skip=page.skip
    )


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge(alert_id: str, services: Services, admin: Admin):
    alert = await services.alerts.move(alert_id, "acknowledged", admin["id"])
    if alert["type"] != "crowd" or alert["incident_id"]:
        return alert
    # A crowd alert has no incident yet. Now that a person has seen it, a team can be sent.
    zone = services.live.zones[alert["zone_id"]]
    return await services.incidents.from_crowd_alert(alert, zone)


@router.post("/alerts/{alert_id}/resolve")
async def resolve(alert_id: str, services: Services, admin: Admin):
    return await services.alerts.move(alert_id, "resolved", admin["id"])
