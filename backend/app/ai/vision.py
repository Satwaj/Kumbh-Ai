"""Counts people in one picture with a small YOLO model. It knows no names and no faces."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import onnxruntime

SIZE = 416
MIN_SCORE = 0.35
SAME_BOX = 0.5  # boxes that overlap more than this are the same person
PERSON = 4  # the first class after centre x, centre y, width and height
GREY = 114


@dataclass(frozen=True)
class Box:
    """A person, in shares of the picture (0 to 1), so any screen size can draw it."""

    x: float
    y: float
    width: float
    height: float
    score: float

    @property
    def feet(self) -> tuple[float, float]:
        return self.x + self.width / 2, self.y + self.height


class PeopleFinder:
    def __init__(self, path: Path) -> None:
        options = onnxruntime.SessionOptions()
        # Leaves room for the rest of the app on a small laptop.
        options.intra_op_num_threads = 2
        self._session = onnxruntime.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )
        self._input = self._session.get_inputs()[0].name

    @classmethod
    def load(cls, path: Path) -> "PeopleFinder | None":
        return cls(path) if path.exists() else None

    def find(self, picture: np.ndarray) -> list[Box]:
        """`picture` is what OpenCV reads: height, width, blue-green-red."""
        tensor, scale, left, top = _letterbox(picture)
        rows = self._session.run(None, {self._input: tensor})[0][0].T  # (N, 84)
        rows = rows[rows[:, PERSON] > MIN_SCORE]
        if not len(rows):
            return []
        boxes = np.empty((len(rows), 4), dtype=np.float32)
        boxes[:, 0] = (rows[:, 0] - rows[:, 2] / 2 - left) / scale
        boxes[:, 1] = (rows[:, 1] - rows[:, 3] / 2 - top) / scale
        boxes[:, 2:] = rows[:, 2:4] / scale
        scores = rows[:, PERSON]
        kept = cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(), MIN_SCORE, SAME_BOX)
        height, width = picture.shape[:2]
        return [_box(boxes[i], float(scores[i]), width, height) for i in np.array(kept).flatten()]


def _letterbox(picture: np.ndarray) -> tuple[np.ndarray, float, int, int]:
    """Fits the picture into a square without stretching it, with grey around it."""
    height, width = picture.shape[:2]
    scale = SIZE / max(height, width)
    new_width, new_height = round(width * scale), round(height * scale)
    left, top = (SIZE - new_width) // 2, (SIZE - new_height) // 2
    square = np.full((SIZE, SIZE, 3), GREY, dtype=np.uint8)
    small = cv2.resize(picture, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
    square[top : top + new_height, left : left + new_width] = small
    tensor = square[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
    return np.ascontiguousarray(tensor), scale, left, top


def _box(box: np.ndarray, score: float, width: int, height: int) -> Box:
    x1, y1 = max(0.0, box[0] / width), max(0.0, box[1] / height)
    x2, y2 = min(1.0, (box[0] + box[2]) / width), min(1.0, (box[1] + box[3]) / height)
    return Box(*(round(float(v), 4) for v in (x1, y1, x2 - x1, y2 - y1)), round(score, 2))


def inside(area: list[tuple[float, float]], boxes: list[Box]) -> list[bool]:
    """Who stands in the counting area. An area with fewer than 3 corners means everywhere."""
    if len(area) < 3:
        return [True] * len(boxes)
    corners = np.array(area, dtype=np.float32)
    return [cv2.pointPolygonTest(corners, box.feet, False) >= 0 for box in boxes]
