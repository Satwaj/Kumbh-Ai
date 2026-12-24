"""Everything a phone or browser may send. Lengths and ranges are checked here."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Lat = Annotated[float, Field(ge=-90, le=90)]
Lng = Annotated[float, Field(ge=-180, le=180)]
Email = Annotated[str, Field(max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Name = Annotated[str, Field(min_length=1, max_length=80)]
Phone = Annotated[str, Field(pattern=r"^\+?[0-9][0-9 \-]{6,17}$")]
Token = Annotated[str, Field(min_length=4, max_length=200)]
ZoneId = Annotated[str, Field(pattern=r"^[a-z_]{2,30}$")]
Level = Literal["low", "medium", "high", "critical"]
Kind = Literal[
    "crowd", "traffic", "medical", "security", "sanitation", "water", "electricity",
    "infrastructure", "other",
]  # fmt: skip


class Input(BaseModel):
    # An unknown field is a mistake or an attack, so it is refused.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Place(Input):
    lat: Lat
    lng: Lng

    def spot(self) -> tuple[float, float]:
        return self.lng, self.lat


class Register(Input):
    name: Name
    email: Email
    password: Annotated[str, Field(min_length=8, max_length=128)]


class Login(Input):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class JoinZone(Input):
    """Either the zone's QR code, or a place."""

    token: Token | None = None
    lat: Lat | None = None
    lng: Lng | None = None
    accuracy: Annotated[float, Field(ge=0, le=100_000)] | None = None

    @model_validator(mode="after")
    def one_way_in(self) -> "JoinZone":
        by_place = None not in (self.lat, self.lng, self.accuracy)
        if (self.token is None) != by_place:
            raise ValueError("send a token, or lat, lng and accuracy")
        return self


class VolunteerReport(Input):
    zone_id: ZoneId
    people: Annotated[int, Field(ge=0, le=1_000_000)]


class Complaint(Input):
    text: Annotated[str, Field(min_length=3, max_length=500)]
    place: Place | None = None
    zone_id: ZoneId | None = None


class Sos(Input):
    place: Place | None = None


class IncidentChange(Input):
    status: Literal["accepted", "reached", "resolved"] | None = None
    type: Kind | None = None
    urgency: Level | None = None


class AssignTeam(Input):
    team_id: Annotated[str, Field(min_length=1, max_length=40)]


class Scenario(Input):
    name: Annotated[str, Field(max_length=40)]


class Speed(Input):
    speed: Annotated[int, Field(ge=1, le=10)]


FacilityType = Literal["hospital", "pharmacy", "toilet", "water", "food", "police", "parking"]


class RouteAsk(Input):
    start: Place
    goal: Place
    people: Annotated[int, Field(ge=1, le=50)] = 1


class PlanChoice(Input):
    option: Annotated[int, Field(ge=0, le=2)]


class Match(Input):
    match_id: Annotated[str, Field(min_length=1, max_length=40)]


class NewBand(Input):
    first_name: Annotated[str, Field(min_length=1, max_length=40)]
    contact: Phone


class ScanBand(Input):
    token: Token
    place: Place | None = None


class NewGroup(Input):
    name: Annotated[str, Field(min_length=1, max_length=40)]


class JoinGroup(NewGroup):
    code: Annotated[str, Field(min_length=6, max_length=6)]


class MemberPlace(JoinZone):
    """Where a family member is: a zone's QR code, or a GPS place."""


Share = Annotated[float, Field(ge=0, le=1)]


class CameraSetup(Input):
    """Which zone the camera sees, and the corners of the area to count in (0 to 1)."""

    zone_id: ZoneId | None = None
    area: Annotated[list[tuple[Share, Share]], Field(max_length=12)] = []
    area_m2: Annotated[float, Field(gt=0, le=100_000)] | None = None
