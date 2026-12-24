import asyncio
import io
import json
import threading
import time
from datetime import timedelta
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image
from starlette.websockets import WebSocketDisconnect

from app.ai.vision import Box, PeopleFinder, inside
from app.core.clock import now
from app.core.security import sign_zone
from app.services.camera import CameraRun, read_frame
from app.services.container import BACKEND
from app.services.fusion import fuse
from app.sources.camera import CameraSource
from tests.conftest import SITE

V1 = "/api/v1"
BUS = (Path(__file__).parent / "files" / "bus.jpg").read_bytes()
HERE = {"origin": SITE}


@pytest.fixture(scope="module")
def finder() -> PeopleFinder:
    return PeopleFinder.load(BACKEND / "model_files" / "people.onnx")


def test_the_bus_picture_has_the_same_4_people_as_the_original_software(finder) -> None:
    picture = cv2.imdecode(np.frombuffer(BUS, np.uint8), cv2.IMREAD_COLOR)
    found = sorted(finder.find(picture), key=lambda box: box.x)
    # Centre x, centre y, width and height, as Ultralytics 8.4 reads the same model file.
    wanted = [
        (0.038, 0.661, 0.077, 0.289),
        (0.172, 0.600, 0.231, 0.476),
        (0.353, 0.586, 0.158, 0.428),
        (0.913, 0.584, 0.175, 0.443),
    ]
    assert len(found) == 4
    for box, right in zip(found, wanted, strict=True):
        ours = (box.x + box.width / 2, box.y + box.height / 2, box.width, box.height)
        assert ours == pytest.approx(right, abs=0.003)


@pytest.mark.parametrize("shape", [(480, 640), (640, 360), (50, 900)])
def test_an_empty_picture_has_nobody(finder, shape) -> None:
    assert finder.find(np.full((*shape, 3), 120, dtype=np.uint8)) == []


def test_only_people_whose_feet_are_in_the_area_count() -> None:
    left, right = Box(0.1, 0.1, 0.1, 0.5, 0.9), Box(0.7, 0.1, 0.1, 0.5, 0.9)
    half = [(0, 0), (0.5, 0), (0.5, 1), (0, 1)]
    assert inside(half, [left, right]) == [True, False]
    assert inside([], [left, right]) == [True, True]


def test_strange_frames_are_refused() -> None:
    assert read_frame(b"not a picture") is None
    assert read_frame(b"\xff\xd8" + b"0" * 700_000) is None
    big = io.BytesIO()
    Image.new("RGB", (4000, 100)).save(big, "JPEG")
    assert read_frame(big.getvalue()) is None
    assert read_frame(BUS).shape == (1080, 810, 3)


class SlowFinder:
    """Takes its time, and remembers which picture sizes it was given."""

    def __init__(self, people: list[int] | None = None) -> None:
        self.gate, self.busy = threading.Event(), threading.Event()
        self.widths: list[int] = []
        self.people = people or []

    def find(self, picture: np.ndarray) -> list[Box]:
        self.widths.append(picture.shape[1])
        self.busy.set()
        self.gate.wait(2)
        count = self.people[len(self.widths) - 1] if self.people else 1
        return [Box(0.4, 0.2, 0.1, 0.5, 0.9)] * count


def jpeg(width: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, 60)).save(out, "JPEG")
    return out.getvalue()


def test_a_busy_model_drops_old_frames_and_takes_the_newest() -> None:
    async def scene() -> tuple[SlowFinder, CameraRun]:
        finder, answers = SlowFinder(), asyncio.Queue()
        run = CameraRun(finder, CameraSource(), answers.put)
        work = asyncio.create_task(run.work())
        run.frame(jpeg(100))
        await asyncio.to_thread(finder.busy.wait, 2)
        for width in (200, 300, 400):
            run.frame(jpeg(width))
        finder.gate.set()
        await answers.get()
        await answers.get()
        work.cancel()
        return finder, run

    finder, run = asyncio.run(asyncio.wait_for(scene(), 5))
    assert finder.widths == [100, 400]
    assert run.dropped == 2


def test_one_bad_frame_does_not_make_the_number_jump() -> None:
    async def scene() -> list[int]:
        finder, source, answers = SlowFinder([5, 5, 0, 5, 9]), CameraSource(), []
        finder.gate.set()
        run = CameraRun(finder, source, None)
        run.set_up("demo", [], 10)
        for _ in range(5):
            answers.append((await run._count(jpeg(100)))["people"])
        assert (await source.latest("demo")).value == 5
        run.stop()
        assert await source.latest("demo") is None
        return answers

    assert asyncio.run(scene()) == [5, 5, 5, 5, 5]


def answer(line) -> dict:
    return json.loads(line.receive_text())


def test_camera_and_phones_give_one_number(api, admin) -> None:
    for _ in range(3):
        token = sign_zone("demo", "s" * 32)
        api.browser().post(f"{V1}/presence/join", json={"token": token})
    with admin.websocket_connect("/ws/camera", headers=HERE) as line:
        line.send_text(json.dumps({"zone_id": "demo", "area": [], "area_m2": 8}))
        line.send_bytes(BUS)
        seen = answer(line)
        assert (seen["people"], seen["per_m2"], seen["used_for"]) == (4, 0.5, "demo")
        api.tick()
        zone = api.zone("demo")
        # Three phones joined, the camera sees four people: phones must not pull the number down.
        assert (zone["people"], zone["confidence"]) == (4, "high")
        assert {s["source"] for s in zone["sources"]} == {"phone", "camera"}

        line.send_text(json.dumps({"zone_id": "ramkund"}))
        assert "real zone" in answer(line)["error"]
        line.send_text("{}{")
        assert "not valid" in answer(line)["error"]
    deadline = time.monotonic() + 3
    while api.run(api.services.camera.latest, "demo") and time.monotonic() < deadline:
        time.sleep(0.02)
    api.tick()
    assert api.zone("demo")["people"] == 3  # the camera page was closed


def test_a_film_is_never_used_for_a_zone(api, admin) -> None:
    with admin.websocket_connect("/ws/camera", headers=HERE) as line:
        line.send_text(json.dumps({"zone_id": None}))
        line.send_bytes(BUS)
        assert answer(line)["used_for"] is None
        assert api.run(api.services.camera.latest, "demo") is None


def test_an_old_camera_count_fades_away() -> None:
    source = CameraSource()
    source.report("demo", 9, now() - timedelta(seconds=61))
    assert fuse([asyncio.run(source.latest("demo"))], False, now()) is None


def test_only_an_admin_on_our_site_may_open_the_camera(api, admin, medic) -> None:
    tries = ((api.browser(), HERE), (medic, HERE), (admin, {"origin": "https://evil.test"}))
    for browser, headers in tries:
        with (
            pytest.raises(WebSocketDisconnect),
            browser.websocket_connect("/ws/camera", headers=headers) as line,
        ):
            line.receive_text()
