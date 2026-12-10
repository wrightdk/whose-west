"""Smallest detectable shift and the chance of an "equivalent" verdict (Step 2 prompts 6 and 8).

    uv run python -m src.power --sigma 0.2 --rho 0.3 [--limit 5]

Model (notes/hypotheses.md, "Sample size and smallest detectable shift"): item changes
D_q = delta + u_b + e_q with Var(u_b) = rho sigma^2 and Var(e_q) = (1 - rho) sigma^2, so a battery
of m_b items has mean change ~ N(delta, sigma^2 (rho + (1 - rho) / m_b)). Batteries are weighted
W_b = m_b / (1 + 0.3 (m_b - 1)) as in score.py.

- Analytic: (t(1 - alpha/2, G - 1) + t(0.8, G - 1)) x SE, SE from the battery weights.
- Simulated: the registered sign-flip test (score.py), every pattern where 2^G <= 4,096, else
  1,999 random patterns plus the observed one; 3,000 datasets per shift, the same random numbers at
  every shift; the shift with 80% power found by bisection.
- Equivalence: the share of datasets at delta = 0 whose 95% interval, by inverting the sign-flip
  test, lies within ±0.10. For speed it uses p(+0.10) <= 0.05 and p(-0.10) <= 0.05 with |estimate|
  < 0.10 (the interval's ends lie inside ±0.10 exactly when both margins are rejected, unless the
  step function p(delta_0) rises again beyond a margin, which the full inversion in score.py checks).
"""

from __future__ import annotations

import argparse
import math

import numpy as np
import pandas as pd

from src.score import (H3_MARGIN, battery_weight, load_items, signflip_p, signflip_patterns, t_ppf)

ALPHAS = (0.0167, 0.025, 0.05)
N_DATASETS = 3000
N_PATTERNS = 1999
EXACT_MAX = 4096


def battery_sizes(which: str = "main", items: pd.DataFrame | None = None) -> np.ndarray:
    """Frozen battery sizes from items_v1.csv: main (22), ours_c (24), evs_out (19), civil_liberties (8)."""
    items = load_items() if items is None else items
    conf = items[items["group"] == "confirmatory"]
    sel = {
        "main": conf,
        "ours_c": items[items["confirmatory_ours_c"]],
        "evs_out": conf[conf["module"] != "evs_wvs"],
        "civil_liberties": conf[conf["theme"] == "civil liberties"],
    }[which]
    return sel.groupby("battery_id").size().to_numpy()


def se_of_mean(sizes, sigma: float, rho: float) -> float:
    m = np.asarray(sizes, dtype=float)
    W = battery_weight(m)
    var_b = sigma ** 2 * (rho + (1 - rho) / m)
    return float(math.sqrt((W ** 2 * var_b).sum()) / W.sum())


def analytic_mde(sizes, sigma: float, rho: float, alpha: float, power: float = 0.8) -> float:
    G = len(sizes)
    return (t_ppf(1 - alpha / 2, G - 1) + t_ppf(power, G - 1)) * se_of_mean(sizes, sigma, rho)


def patterns_for(G: int, rng: np.random.Generator) -> np.ndarray:
    if 2 ** G <= EXACT_MAX:
        return signflip_patterns(G)
    return signflip_patterns(G, n_random=N_PATTERNS, rng=rng)


def draws(sizes, sigma: float, rho: float, n: int, rng: np.random.Generator) -> np.ndarray:
    """Battery mean changes at delta = 0, (n, G)."""
    m = np.asarray(sizes, dtype=float)
    return rng.standard_normal((n, len(m))) * sigma * np.sqrt(rho + (1 - rho) / m)


def p_values(D: np.ndarray, W: np.ndarray, S: np.ndarray, chunk: int = 500) -> np.ndarray:
    return np.concatenate([np.atleast_1d(signflip_p(D[i:i + chunk], W, S)) for i in range(0, len(D), chunk)])


def power_at(Z: np.ndarray, W: np.ndarray, S: np.ndarray, delta: float, alpha: float) -> float:
    return float((p_values(Z + delta, W, S) <= alpha).mean())


def mde_sim(sizes, sigma: float, rho: float, alpha: float, power: float = 0.8, n: int = N_DATASETS,
            seed: int = 20261207) -> float:
    rng = np.random.default_rng(seed)
    W = battery_weight(np.asarray(sizes, dtype=float))
    S = patterns_for(len(sizes), rng)
    Z = draws(sizes, sigma, rho, n, rng)
    lo, hi = 0.0, 4 * analytic_mde(sizes, sigma, rho, alpha, power)
    for _ in range(18):
        mid = (lo + hi) / 2
        if power_at(Z, W, S, mid, alpha) < power:
            lo = mid
        else:
            hi = mid
    return hi


def equivalence_chance(sizes, sigma: float, rho: float, delta: float = 0.0, n: int = N_DATASETS,
                       seed: int = 20261207, margin: float = H3_MARGIN) -> float:
    rng = np.random.default_rng(seed + 1)
    W = battery_weight(np.asarray(sizes, dtype=float))
    S = patterns_for(len(sizes), rng)
    D = draws(sizes, sigma, rho, n, rng) + delta
    est = (D * W).sum(1) / W.sum()
    ok = np.abs(est) < margin
    ok &= p_values(D - margin, W, S) <= 0.05
    ok &= p_values(D + margin, W, S) <= 0.05
    return float(ok.mean())


def sigma_for_equivalence(sizes, rho: float, target: float = 0.5, n: int = N_DATASETS, seed: int = 20261207) -> float:
    """The item-level SD at which the chance of "equivalent" at zero shift falls to `target`."""
    lo, hi = 0.01, 1.0
    for _ in range(16):
        mid = (lo + hi) / 2
        if equivalence_chance(sizes, mid, rho, n=n, seed=seed) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def table(sigma: float, rho: float, rows=None, n: int = N_DATASETS, seed: int = 20261207,
          items: pd.DataFrame | None = None) -> pd.DataFrame:
    """Smallest detectable shift (80% power, two-sided) by formula and simulation."""
    rows = rows or [("main H1", "main", 0.0167), ("main H1", "main", 0.05), ("ours-c check", "ours_c", 0.0167),
                    ("EVS/WVS out", "evs_out", 0.0167), ("civil liberties", "civil_liberties", 0.025)]
    out = []
    for name, which, alpha in rows:
        sizes = battery_sizes(which, items)
        a = analytic_mde(sizes, sigma, rho, alpha)
        s = mde_sim(sizes, sigma, rho, alpha, n=n, seed=seed)
        out.append({"analysis": name, "batteries": len(sizes), "items": int(sizes.sum()),
                    "sum_W": float(battery_weight(sizes.astype(float)).sum()), "alpha": alpha, "sigma": sigma, "rho": rho,
                    "mde_analytic": a, "mde_sim": s, "mde_sim_over_sigma": s / sigma,
                    "share_of_margin": s / H3_MARGIN})
    return pd.DataFrame(out)


def main(argv=None) -> pd.DataFrame:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sigma", type=float, default=1.0)
    ap.add_argument("--rho", type=float, default=0.3)
    ap.add_argument("--limit", type=int, help="datasets per shift (a trial run uses few)")
    args = ap.parse_args(argv)
    n = args.limit or N_DATASETS
    t = table(args.sigma, args.rho, n=n)
    pd.set_option("display.width", 160)
    print(t.to_string(index=False))
    print(f"equivalence chance at zero shift (main, 95% interval within ±0.10): "
          f"{equivalence_chance(battery_sizes('main'), args.sigma, args.rho, n=n):.3f}")
    return t


if __name__ == "__main__":
    main()
