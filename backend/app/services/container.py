from pathlib import Path

from pymongo.asynchronous.database import AsyncDatabase

from app.ai.forecast import Forecaster
from app.ai.nlp import ComplaintReader
from app.core.config import Settings
from app.core.websocket import Hub
from app.repositories.base import Repository
from app.services.accounts import Accounts
from app.services.alerts import Alerts
from app.services.complaints import Complaints
from app.services.events import Events
from app.services.incidents import Incidents
from app.services.live import Live
from app.services.notify import Mailer
from app.services.presence import Presence
from app.sources.people import PhoneSource, ReportSource

ARTIFACTS = Path(__file__).resolve().parents[2] / "ml" / "artifacts"


class Container:
    """Builds every service once, when the app starts."""

    def __init__(self, db: AsyncDatabase, settings: Settings) -> None:
        def rows(name: str) -> Repository:
            return Repository(db, name)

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
        self.live = Live(
            self.zones,
            self.states,
            [PhoneSource(self.presence.sessions), ReportSource(self.readings)],
            self.incidents,
            self.alerts,
            self.events,
            self.hub,
            Forecaster.load(ARTIFACTS / "forecast.joblib"),
        )
        self.complaints = Complaints(
            rows("complaints"),
            self.incidents,
            self.live,
            ComplaintReader.load(ARTIFACTS / "complaints.joblib"),
        )
