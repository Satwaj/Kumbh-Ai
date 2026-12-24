from pathlib import Path

import pytest

from scripts.make_env import main


def values(file: Path) -> dict[str, str]:
    lines = file.read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))


def test_makes_every_field_and_shows_no_secret(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "settings"
    main(file)
    made = values(file)
    example = values(Path(__file__).resolve().parents[2] / "env.example")
    assert made.keys() == example.keys()
    assert len(made["JWT_SECRET"]) == len(made["SIGNING_SECRET"]) == 64
    assert made["JWT_SECRET"] != made["SIGNING_SECRET"]
    assert made["MONGODB_URL"] == made["DEMO_ADMIN_PASSWORD"] == ""
    assert made["JWT_SECRET"] not in capsys.readouterr().out


def test_never_overwrites_a_file(tmp_path: Path) -> None:
    file = tmp_path / "settings"
    file.write_text("MONGODB_URL=mine")
    main(file)
    assert file.read_text() == "MONGODB_URL=mine"
