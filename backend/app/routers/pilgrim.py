import asyncio
import base64
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)  # fmt: skip

from app.core.deps import Admin, Paging, Services, User, set_cookie
from app.core.qr import our_address, qr_png
from app.core.rate_limit import limit
from app.schemas.inputs import (
    Email,
    FacilityType,
    JoinGroup,
    Lat,
    Lng,
    Match,
    MemberPlace,
    Name,
    NewBand,
    NewGroup,
    Phone,
    RouteAsk,
    ScanBand,
)  # fmt: skip
from app.services.photos import MAX_BYTES

router = APIRouter(tags=["pilgrim"])

FAMILY_COOKIE = "kumbh_family"
Text = Annotated[str, Form(max_length=200)]


@router.get("/facilities/near")
async def facilities(
    lat: Annotated[Lat, Query()], lng: Annotated[Lng, Query()], services: Services,
    type: FacilityType | None = None, limit: Annotated[int, Query(ge=1, le=50)] = 10,
):  # fmt: skip
    return {"items": await services.places.near((lng, lat), type, limit)}


@router.get("/facilities/counts")
async def facility_counts(services: Services, _: Admin):
    return await services.places.counts()


@router.post("/routes", dependencies=[Depends(limit("routes", 60))])
async def routes(body: RouteAsk, services: Services):
    return await asyncio.to_thread(
        services.routes.plan, body.start.spot(), body.goal.spot(), body.people,
        list(services.live.zones.values()), dict(services.live.current),
    )  # fmt: skip


async def _read(photo: UploadFile) -> bytes:
    # One byte more than allowed is enough to know that the file is too big.
    return await photo.read(MAX_BYTES + 1)


def _needs_consent(consent: bool) -> None:
    if not consent:
        raise HTTPException(422, "Please agree that the photo may be used to find this person.")


@router.post("/lost", status_code=201, dependencies=[Depends(limit("lost", 10))])
async def report_missing(
    services: Services, photo: Annotated[UploadFile, File()], name: Annotated[Name, Form()],
    age: Annotated[int, Form(ge=0, le=120)], clothes: Text, last_seen: Text,
    contact: Annotated[Phone, Form()], consent: Annotated[bool, Form()],
    email: Annotated[Email | None, Form()] = None,
):  # fmt: skip
    _needs_consent(consent)
    details = {
        "name": name, "age": age, "clothes": clothes, "place": last_seen, "contact": contact,
        "email": email,
    }  # fmt: skip
    return await services.lost.open_case("missing", await _read(photo), details)


@router.post("/found", status_code=201, dependencies=[Depends(limit("lost", 10))])
async def report_found(
    services: Services, photo: Annotated[UploadFile, File()], place: Text,
    consent: Annotated[bool, Form()], clothes: Text = "",
    contact: Annotated[Phone | None, Form()] = None,
):  # fmt: skip
    _needs_consent(consent)
    details = {"place": place, "clothes": clothes, "contact": contact}
    return await services.lost.open_case("found", await _read(photo), details)


@router.get("/lost/{code}/status", dependencies=[Depends(limit("track", 30))])
async def lost_status(code: str, services: Services):
    return await services.lost.status(code)


@router.get("/lost")
async def lost_cases(services: Services, page: Paging, _: Admin):
    return await services.lost.listing(page.limit, page.skip)


@router.get("/lost/{case_id}/photo")
async def lost_photo(case_id: str, services: Services, admin: Admin):
    jpeg = await services.lost.photo(case_id, admin)
    return Response(jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get("/lost/{case_id}/matches")
async def lost_matches(case_id: str, services: Services, admin: Admin):
    return await services.lost.matches(case_id, admin)


@router.post("/lost/{case_id}/confirm")
async def confirm_match(case_id: str, body: Match, services: Services, admin: Admin):
    return await services.lost.confirm(case_id, body.match_id, admin)


@router.post("/lost/{case_id}/close")
async def close_case(case_id: str, services: Services, admin: Admin):
    return await services.lost.close(case_id, admin)


@router.get("/bands")
async def my_bands(services: Services, user: User):
    return {"items": await services.bands.mine(user)}


@router.post("/bands", status_code=201)
async def new_band(body: NewBand, request: Request, services: Services, user: User):
    band = await services.bands.create(user, body.first_name, body.contact)
    # In the part after "#", so the token is never sent to a server or written to its logs.
    picture = qr_png(f"{our_address(request)}/band#{band['token']}")
    return {**band, "qr": "data:image/png;base64," + base64.b64encode(picture).decode()}


@router.delete("/bands/{band_id}", status_code=204)
async def switch_band_off(band_id: str, services: Services, user: User) -> None:
    await services.bands.switch_off(band_id, user)


@router.post("/bands/scan", dependencies=[Depends(limit("band", 20))])
async def scan_band(body: ScanBand, services: Services):
    return await services.bands.scan(body.token, body.place.spot() if body.place else None)


@router.get("/bands/scans")
async def band_scans(services: Services, _: Admin):
    return {"items": await services.bands.scans()}


@router.post("/groups", status_code=201, dependencies=[Depends(limit("group", 10))])
async def new_group(body: NewGroup, request: Request, response: Response, services: Services):
    group, key = await services.family.create(body.name)
    set_cookie(request, response, FAMILY_COOKIE, key, 12 * 3600)
    return group


# The same slow limit as making a group, because a short code could otherwise be guessed.
@router.post("/groups/join", status_code=204, dependencies=[Depends(limit("group-join", 15))])
async def join_group(
    body: JoinGroup, request: Request, response: Response, services: Services
) -> None:
    key = await services.family.join(body.code, body.name)
    set_cookie(request, response, FAMILY_COOKIE, key, 12 * 3600)


@router.post("/groups/leave", status_code=204)
async def leave_group(request: Request, response: Response, services: Services) -> None:
    await services.family.leave(request.cookies.get(FAMILY_COOKIE))
    response.delete_cookie(FAMILY_COOKIE, path="/")


@router.post("/groups/position", status_code=204)
async def member_position(body: MemberPlace, request: Request, services: Services) -> None:
    key = request.cookies.get(FAMILY_COOKIE)
    if body.token:
        await services.family.at_zone(key, body.token)
    else:
        await services.family.at_place(key, (body.lng, body.lat), body.accuracy)


@router.get("/groups/status")
async def group_status(request: Request, services: Services):
    return await services.family.status(request.cookies.get(FAMILY_COOKIE))


@router.get("/groups/overview")
async def group_overview(services: Services, _: Admin):
    return await services.family.overview()
