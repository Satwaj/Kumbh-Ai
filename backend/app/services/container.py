from functools import cache
from pathlib import Path

from pymongo.asynchronous.database import AsyncDatabase

from app.ai.faces import FaceReader
from app.ai.forecast import Forecaster
from app.ai.nlp import ComplaintReader
from app.ai.vision import PeopleFinder
from app.core.config import Settings
from app.core.websocket import Hub
from app.repositories.base import Repository
from app.services.accounts import Accounts
from app.services.alerts import Alerts
from app.services.bands import Bands
from app.services.complaints import Complaints
from app.services.events import Events
from app.services.family import Family
from app.services.incidents import Incidents
from app.services.insight import Insight
from app.services.live import Live
from app.services.lost import LostAndFound
from app.services.notify import Mailer
from app.services.places import Places
from app.services.planner import Planner
from app.services.presence import Presence
from app.services.report import ShiftReport
from app.services.routes import Routes
from app.sources.camera import CameraSource
from app.sources.people import PhoneSource, ReportSource

BACKEND = Path(__file__).resolve().parents[2]
ARTIFACTS = BACKEND / "ml" / "artifacts"


@cache
def trained_models() -> tuple[Forecaster | None, ComplaintReader, PeopleFinder | None]:
    return (
        Forecaster.load(ARTIFACTS / "forecast.joblib"),
        ComplaintReader.load(ARTIFACTS / "complaints.joblib"),
        PeopleFinder.load(BACKEND / "model_files" / "people.onnx"),
    )


class Container:
    """Builds every service once, when the app starts."""

    def __init__(self, db: AsyncDatabase, settings: Settings) -> None:
        def rows(name: str) -> Repository:
            return Repository(db, name)

        self.people_finder: PeopleFinder | None = None
        self.db = db
        self.settings = settings
        self.hub = Hub()
        self.mailer = Mailer(settings)
        self.zones = rows("zones")
        self.states = rows("zone_states")
        self.readings = rows("readings")
        self.facilities = rows("facilities")
        self.teams = rows("teams")

        signing = settings.signing_secret.get_secret_value()
        self.accounts = Accounts(rows("users"), settings.jwt_secret.get_secret_value())
        self.events = Events(rows("events"), rows("audit_logs"))
        self.presence = Presence(rows("phone_sessions"), self.zones, self.hub, signing)
        self.alerts = Alerts(rows("alerts"), self.hub, self.events, self.mailer)
        self.incidents = Incidents(
            rows("incidents"), self.teams, self.alerts, self.events, self.hub
        )
        self.camera = CameraSource()
        self.live = Live(
            self.zones,
            self.states,
            [PhoneSource(self.presence.sessions), ReportSource(self.readings), self.camera],
            self.incidents,
            self.alerts,
            self.events,
            self.hub,
        )
        self.complaints = Complaints(rows("complaints"), self.incidents, self.live)
        self.places = Places(self.facilities)
        self.routes = Routes()
        self.lost = LostAndFound(
            rows("lost_cases"),
            rows("photos"),
            FaceReader(BACKEND / "model_files"),
            self.events,
            self.hub,
            self.mailer,
        )
        self.bands = Bands(rows("bands"), self.hub)
        self.family = Family(rows("family_groups"), signing)
        self.planner = Planner(rows("plans"), self.facilities, self.live, self.events)
        self.insight = Insight(
            self.complaints.rows, self.teams, self.states, self.events, self.live
        )

        self.report = ShiftReport(
            self.alerts.rows, self.incidents.rows, self.states, self.events, self.live
        )

    def load_models(self) -> None:
        """Slow on a small server, so the site opens first. Until then the app says that the
        models are not available, and a person checks every complaint."""
        self.live.forecaster, self.complaints.reader, self.people_finder = trained_models()

    def model_states(self) -> dict[str, bool]:
        return {
            "forecast": self.live.forecaster is not None,
            "complaints": self.complaints.reader.is_ready,
            "faces": self.lost.faces.is_ready,
            "camera": self.people_finder is not None,
        }
