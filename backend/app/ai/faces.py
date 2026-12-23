"""Finds one face in a photo (YuNet) and compares faces (SFace). Never says who somebody is."""

from pathlib import Path

import cv2
import numpy as np

SAME_PERSON = 0.363  # starting value from the SFace authors; tune with the team's own photos


class FaceReader:
    def __init__(self, folder: Path) -> None:
        self._finder, self._reader = folder / "yunet.onnx", folder / "sface.onnx"

    @property
    def is_ready(self) -> bool:
        return self._finder.exists() and self._reader.exists()

    def read(self, picture: np.ndarray) -> tuple[int, list[float] | None]:
        """How many faces there are, and the numbers for the face when there is exactly one."""
        height, width = picture.shape[:2]
        # Made fresh each time: the detector keeps the picture size and is not thread-safe.
        finder = cv2.FaceDetectorYN.create(str(self._finder), "", (width, height), 0.8)
        _, faces = finder.detect(picture)
        count = 0 if faces is None else len(faces)
        if count != 1:
            return count, None
        reader = cv2.FaceRecognizerSF.create(str(self._reader), "")
        vector = reader.feature(reader.alignCrop(picture, faces[0])).flatten()
        return 1, (vector / np.linalg.norm(vector)).astype(float).tolist()


def similarity(a: list[float], b: list[float]) -> float:
    return float(np.dot(a, b))
