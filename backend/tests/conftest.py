import pytest

from app.core.config import Settings


@pytest.fixture
def settings() -> Settings:
    """Fake settings. `_env_file=None` keeps tests away from the real .env."""
    return Settings(
        _env_file=None,
        # Nothing listens on port 1, so a test can never touch a real database.
        mongodb_url="mongodb://127.0.0.1:1",
        mongodb_db="test",
        jwt_secret="t" * 32,
        signing_secret="s" * 32,
    )
