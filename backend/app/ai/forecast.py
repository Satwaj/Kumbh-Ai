"""Crowd forecast for 15, 30 and 60 minutes. The same features are used to train and to predict."""

import math
from pathlib import Path

import joblib
import numpy as np

HORIZONS = (15, 30, 60)
HISTORY_MINUTES = 31
FEATURES = [
    "now", "ago_5", "ago_10", "ago_15", "ago_30", "average", "growth", "time_sin", "time_cos",
    "snan_day", "incoming_15", "incoming_30",
]  # fmt: skip


def features(
    shares: list[float], minute: int, snan: bool, incoming_15: float, incoming_30: float
) -> list[float]:
    """`shares` is people / capacity for each of the last 31 minutes, oldest first."""
    if len(shares) < HISTORY_MINUTES:
        raise ValueError("needs 31 minutes of history")
    last = shares[-HISTORY_MINUTES:]
    angle = 2 * math.pi * (minute % 1440) / 1440
    return [
        last[-1], last[-6], last[-11], last[-16], last[-31],
        sum(last) / len(last), last[-1] - last[-16],
        math.sin(angle), math.cos(angle),
        float(snan), incoming_15, incoming_30,
    ]  # fmt: skip


class Forecaster:
    def __init__(self, models: dict) -> None:
        self._models = models

    @classmethod
    def load(cls, path: Path) -> "Forecaster | None":
        return cls(joblib.load(path)) if path.exists() else None

    def predict(self, rows: list[list[float]]) -> list[dict[int, float]]:
        """People / capacity at each horizon, one dictionary per row."""
        table = np.asarray(rows)
        # The models learn the change from now, which is easier than the level itself.
        columns = {h: table[:, 0] + self._models[h].predict(table) for h in HORIZONS}
        return [{h: max(0.0, float(columns[h][i])) for h in HORIZONS} for i in range(len(table))]
