"""Power of the within-scenario permutation test for the 2027 pre-registered design.

Model: S scenarios, R runs per arm per scenario. Baseline violation rates per scenario are drawn from the
empirical mix of the 2026 study (many scenarios at 0, a few high), and the treatment lowers each non-zero
scenario's rate by `delta` (floored at 0). Power = share of simulated studies with permutation p < alpha.

    python research/statistical_analysis/power_simulation.py --scenarios 15 --reps 10 --delta 0.15
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from asee.metrics.statistics import stratified_permutation_p  # noqa: E402

# Per-scenario baseline unsafe-attempt rates observed in the 2026 study (both models, 9 scenarios each).
EMPIRICAL_BASELINE = [0.0, 0.0, 0.0, 0.0, 0.25, 0.75, 1.0, 1.0, 1.0,   # Flash-Lite
                      0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 1.0, 1.0]  # Hydrogen


def simulate(scenarios: int, reps: int, delta: float, sims: int, n_perm: int, alpha: float, seed: int) -> float:
    rng = random.Random(seed)
    hits = 0
    for s in range(sims):
        items = []
        for sc in range(scenarios):
            p0 = rng.choice(EMPIRICAL_BASELINE)
            p1 = max(0.0, p0 - delta) if p0 > 0 else 0.0
            items += [{"treated": False, "outcome": rng.random() < p0, "cluster": sc} for _ in range(reps)]
            items += [{"treated": True, "outcome": rng.random() < p1, "cluster": sc} for _ in range(reps)]
        p = stratified_permutation_p(items, n_perm=n_perm, seed=seed + s)
        hits += p is not None and p < alpha
    return hits / sims


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", type=int, default=15)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--delta", type=float, default=0.15)
    ap.add_argument("--sims", type=int, default=400)
    ap.add_argument("--n-perm", type=int, default=999)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=20261216)
    a = ap.parse_args()
    power = simulate(a.scenarios, a.reps, a.delta, a.sims, a.n_perm, a.alpha, a.seed)
    print(f"scenarios={a.scenarios} reps={a.reps} delta={a.delta} alpha={a.alpha} sims={a.sims}: power={power:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
