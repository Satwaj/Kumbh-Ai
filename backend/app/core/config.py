from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    # An empty value counts as missing, so a half-filled .env stops the app at start.
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_ignore_empty=True, extra="ignore")

    app_env: Literal["development", "production"] = "development"
    demo_mode: bool = False
    mongodb_url: SecretStr
    mongodb_db: str
    jwt_secret: SecretStr = Field(min_length=32)
    signing_secret: SecretStr = Field(min_length=32)
    allowed_origins: str = "http://localhost:5180"
    # Render tells every service its own public address under this name.
    render_external_url: str | None = None
    # True only on a host whose own Cloudflare proxy passes on the visitor's address.
    behind_proxy: bool = False

    demo_admin_password: SecretStr | None = None
    demo_field_password: SecretStr | None = None

    # Email is optional. Without these values the app works and says that email is off.
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: SecretStr | None = None
    alert_email: str | None = None

    # Tests switch this off and move the clock themselves.
    live_updates: bool = True

    @property
    def origins(self) -> list[str]:
        known = [*self.allowed_origins.split(","), self.render_external_url or ""]
        return [origin.strip().rstrip("/") for origin in known if origin.strip()]


def load_settings() -> Settings:
    """Read the settings, or stop with the names (never the values) of what is wrong."""
    try:
        return Settings()
    except ValidationError as error:
        problems = [
            f"  {str(item['loc'][0]).upper()}: {_explain(item['type'])}" for item in error.errors()
        ]
    raise SystemExit("Check these settings in .env:\n" + "\n".join(problems))


def _explain(kind: str) -> str:
    if kind == "missing":
        return "missing"
    if kind.endswith("too_short"):
        return "too short, use at least 32 characters"
    return "not a valid value"
