"""Train the crowd forecast and write the measured errors.

Run from backend/:  python -m ml.train_forecast
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from app.ai.forecast import HORIZONS
from app.core.clock import now
from ml.generate_data import simulate_day

OUT = Path(__file__).parent / "artifacts"
# Whole days are kept apart. A random split would leak the same day into both sides.
TRAIN_DAYS = range(1000, 1040)
TEST_DAYS = range(9000, 9012)


def errors(wanted: np.ndarray, got: np.ndarray) -> dict[str, float]:
    gap = got - wanted
    return {
        "mae": round(float(np.abs(gap).mean()), 4),
        "rmse": round(float(np.sqrt((gap**2).mean())), 4),
    }


def main() -> None:
    with ProcessPoolExecutor(max_workers=4) as pool:
        train = list(pool.map(simulate_day, TRAIN_DAYS))
        test = list(pool.map(simulate_day, TEST_DAYS))
    train_x, train_y = (np.concatenate(part) for part in zip(*train, strict=True))
    test_x, test_y = (np.concatenate(part) for part in zip(*test, strict=True))

    models, horizons = {}, {}
    for column, horizon in enumerate(HORIZONS):
        model = HistGradientBoostingRegressor(max_iter=250, learning_rate=0.08, random_state=0)
        model.fit(train_x, train_y[:, column] - train_x[:, 0])
        models[horizon] = model
        ours = errors(test_y[:, column], test_x[:, 0] + model.predict(test_x))
        baseline = errors(test_y[:, column], test_x[:, 0])
        better = ours["mae"] < baseline["mae"]
        horizons[str(horizon)] = {"model": ours, "baseline": baseline, "model_is_better": better}

    OUT.mkdir(exist_ok=True)
    joblib.dump(models, OUT / "forecast.joblib", compress=3)
    report = {
        "trained_at": now().isoformat(),
        "data": "simulated days only; this does not prove accuracy on a real crowd",
        "unit": "share of safe capacity",
        "baseline": "the crowd stays the same",
        "train_days": len(TRAIN_DAYS),
        "test_days": len(TEST_DAYS),
        "test_rows": len(test_x),
        "horizons": horizons,
    }
    (OUT / "forecast_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
