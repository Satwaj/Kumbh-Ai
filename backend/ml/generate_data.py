"""Simulated days for the forecast: many kinds of days, so the model cannot learn just one."""

import numpy as np

from app.ai.forecast import HORIZONS, features
from app.core.assumptions import ZONES
from app.services.simulator import DAY, DayPlan, Simulator


def random_plan(rng: np.random.Generator) -> DayPlan:
    snan = bool(rng.random() < 0.3)
    plan = DayPlan(size=float(rng.uniform(1.2, 1.9) if snan else rng.uniform(0.6, 1.3)), snan=snan)
    if rng.random() < 0.5:
        plan.surge_zone = str(rng.choice(["ramkund", "panchavati", "tapovan", "trimbakeshwar"]))
        plan.surge_start = int(rng.integers(240, 1200))
        plan.surge_people = float(rng.uniform(60, 280))
    if rng.random() < 0.2:
        plan.closed = {("cbs", "ramkund"), ("ramkund", "cbs")}
    return plan


def simulate_day(seed: int, every: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """One day as (features, future shares). `seed` decides everything about the day."""
    rng = np.random.default_rng(seed)
    simulator = Simulator(seed=seed, plan=random_plan(rng))
    shares: dict[str, list[float]] = {zone: [] for zone in ZONES}
    inputs: list[tuple[str, int, list[float]]] = []
    for _ in range(DAY + max(HORIZONS)):
        simulator.step()
        for zone, facts in ZONES.items():
            # Live readings are never exact, so the model must learn from slightly noisy ones.
            noise = rng.normal(1, 0.025)
            shares[zone].append(simulator.people[zone] / facts["capacity"] * noise)
            at = len(shares[zone]) - 1
            if 30 <= at < DAY and at % every == 0:
                row = features(
                    shares[zone], simulator.minute, simulator.plan.snan,
                    simulator.incoming(zone, 15) / facts["capacity"],
                    simulator.incoming(zone, 30) / facts["capacity"],
                )  # fmt: skip
                inputs.append((zone, at, row))
    future = [[shares[zone][at + h] for h in HORIZONS] for zone, at, _ in inputs]
    return np.array([row for _, _, row in inputs]), np.array(future)
