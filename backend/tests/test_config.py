import pytest
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError

from app.core import config
from app.core.db import why_not

GOOD = {
    "MONGODB_URL": "mongodb://localhost:27017",
    "MONGODB_DB": "test",
    "JWT_SECRET": "j" * 32,
    "SIGNING_SECRET": "s" * 32,
}


@pytest.fixture(autouse=True)
def only_fake_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(config.Settings.model_config, "env_file", None)
    for name, value in GOOD.items():
        monkeypatch.setenv(name, value)


def test_good_settings_load() -> None:
    assert config.load_settings().mongodb_db == "test"


@pytest.mark.parametrize("name", GOOD)
def test_empty_setting_stops_the_app_and_is_named(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.setenv(name, "")
    with pytest.raises(SystemExit, match=f"{name}: missing"):
        config.load_settings()


def test_bad_secret_is_never_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "my-weak-secret")
    with pytest.raises(SystemExit) as stop:
        config.load_settings()
    assert "JWT_SECRET: too short" in str(stop.value)
    assert "my-weak-secret" not in str(stop.value)


@pytest.mark.parametrize(
    ("error", "word"),
    [
        (ConfigurationError("The DNS query name does not exist: ss-word"), "Copy it again"),
        (OperationFailure("bad auth", code=8000), "refused"),
        (ServerSelectionTimeoutError("no answer"), "Network Access"),
    ],
)
def test_a_database_problem_is_explained_without_its_own_text(error, word: str) -> None:
    # MongoDB's message can hold a piece of the password when the address is written wrongly.
    assert word in why_not(error)
    assert str(error) not in why_not(error)
