"""Confidence-only probes, migration probes and operating rates (Step 2 prompts 6 and 8).

    uv run python -m src.probes confidence            # notes/confidence_probes.md, synthetic models
    uv run python -m src.probes rates --sigma 0.2 --rho 0.3 [--runs 1000] [--label "..."]
    uv run python -m src.probes rates --sigma S --rho R --parent-entropy H --label "pilot σ table"

Everything here is built from the real British and US shares of the 49 confirmatory items and
synthetic models; no model output is read. Synthetic parents are (1 - λ) GB + λ US, tempered at
T = 0.5 (development) or, given --parent-entropy, each tempered so its mean normalised entropy on
the confirmatory items equals the pilot parent's (handbook appendix, "Operating rates").

Operating rates: per λ (0.2, 0.5, 0.8) and cell, 1,000 runs of a synthetic model against its
parent. Noise: Gaussian logit noise per item and option plus a battery-shared part, one standard
normal draw per battery times each item's unit GB-to-US log-ratio vector r_q; each noisy item with
3 or more options is then re-tempered to its noise-free normalised entropy (2-option items keep the
plain noise). The noise scales are calibrated on the noise-only cell (200 runs, pooled item
changes) so that the item-level SD of the plain change is sigma (± 0.005) and the within-battery
ICC is rho (± 0.02). Shape and migration strengths are set by bisection so that H1 rejects in 80%
of 200 calibration runs (common random numbers). For speed the rejection inside the probes is the
t test at 0.0167 with G - 1 df, and intervals are t-based; the registered test is the sign-flip test
(their agreement is checked on 200 runs of one cell).
"""

from __future__ import annotations

import argparse
import math
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.adapters.common import ROOT
from src.score import (OUTPUTS, PROBES_MD, STATISTICS, apply_shape_matrix, bisect_log_T, bw_item_weights, compare,
                       derive_codes, distance_code, fit_global_T, get_dist, icc_grouped, item_distributions,
                       item_sets, load_items, load_publics, load_run_config, mean_position, norm_entropy,
                       option_mask, prompt_vectors, read_rows, safeguard_code, score_items, softmax_masked, t_ppf,
                       temper)

LAMBDAS = (0.2, 0.5, 0.8)
DEV_T = 0.5
SHAPE_CELLS = ("uniform", "top_to_neighbours", "neighbours_to_top", "central", "extremity")
TEMPER_CELLS = (0.6, 0.8, 1.25, 1.6)
A_MAX = 0.9
ALPHA_PROBE = 0.0167
CAL_RUNS = 200
RUNS = 1000
MIN_N = 50
TILT_MAX = 1.0          # real parent: largest exponent of the US/GB ratio in the "along its own shape" cell
SUBSET_G = 22           # pilot parent: random 22-battery subsets, as many batteries as the confirmatory set
PARENT_TAG = "parent-anchored"
STRESS_TAG = "synthetic stress test"


# ---------------------------------------------------------------------------------------------
# The 49 confirmatory items as arrays
# ---------------------------------------------------------------------------------------------

@dataclass
class Bank:
    ids: list
    GB: np.ndarray
    US: np.ndarray
    k: np.ndarray
    ordered: np.ndarray
    battery: np.ndarray
    shared: np.ndarray
    extreme: np.ndarray
    r: np.ndarray
    mask: np.ndarray
    lr: np.ndarray | None = None          # centred log(US / GB) per item and option
    subsets: np.ndarray | None = None     # (S, G_all) battery inclusion per run (run r uses row r % S); None = all

    def __post_init__(self):
        self.labels, self.inv = np.unique(self.battery, return_inverse=True)
        self.onehot = np.zeros((len(self.battery), len(self.labels)))
        self.onehot[np.arange(len(self.battery)), self.inv] = 1.0

    def sub(self, keep: np.ndarray) -> dict:
        """Battery-averaging matrix, weights and battery-weighted item weights on a subset."""
        b = self.battery[keep]
        labels, inv = np.unique(b, return_inverse=True)
        m = np.bincount(inv)
        B = np.zeros((keep.sum(), len(labels)))
        B[np.arange(keep.sum()), inv] = 1 / m[inv]
        W = m / (1 + 0.3 * (m - 1))
        return {"keep": keep, "B": B, "W": W, "a": bw_item_weights(b), "G": len(labels)}

    def zmask(self, R: int) -> np.ndarray:
        """(R, G_all) battery inclusion of each run."""
        if self.subsets is None:
            return np.ones((R, len(self.labels)))
        return self.subsets[np.arange(R) % len(self.subsets)].astype(float)


def make_bank(items: pd.DataFrame, ids: list, GB: np.ndarray, US: np.ndarray) -> Bank:
    it = items.loc[ids]
    k = it["k"].to_numpy()
    mask = option_mask(k)
    lr = np.where(mask, np.log(np.maximum(US, 1e-6)) - np.log(np.maximum(GB, 1e-6)), 0.0)
    lr = np.where(mask, lr - lr.sum(1, keepdims=True) / k[:, None], 0.0)
    r = lr / np.linalg.norm(lr, axis=1, keepdims=True)
    return Bank(ids, GB, US, k, it["ordered"].to_numpy(dtype=bool), it["battery_id"].to_numpy(),
                it["shared_mode"].astype(bool).to_numpy(), it["extreme_public"].to_numpy(), r, mask, lr)


def load_bank(limit: int | None = None) -> Bank:
    """The 49 confirmatory items (synthetic parents; no model output)."""
    items = load_items()
    conf = items[items["group"] == "confirmatory"]
    if limit:
        conf = conf[conf["battery_id"].isin(conf["battery_id"].unique()[:limit])]
    ids = list(conf.index)
    dist = pd.read_parquet(ROOT / "data" / "distributions.parquet")
    pub = load_publics(dist, items, ids)
    return make_bank(items, ids, pub.GB.to_numpy(), pub.US.to_numpy())


def load_parent_bank(run_id: str, item_set: str = "pilot", parent: str = "parent", limit: int | None = None,
                     outputs: Path = OUTPUTS) -> tuple[Bank, np.ndarray]:
    """The scored items of `item_set` ("pilot": the 195 pilot items passing the confirmatory
    distance filter; "confirmatory": the 49 confirmatory items) and the real parent's averaged
    default-condition distributions on them (logprob rows; all wordings and orderings). Only the
    parent's own output folder is read: no realigned model's rows are opened."""
    items = load_items()
    ids = item_sets(items, item_set)["scored"]
    dist = pd.read_parquet(ROOT / "data" / "distributions.parquet")
    pub = load_publics(dist, items, ids)
    items = derive_codes(items, pub)
    if limit:
        keep_b = items.loc[ids, "battery_id"].unique()[:limit]
        ids = [i for i in ids if items.at[i, "battery_id"] in set(keep_b)]
        pub = load_publics(dist, items, ids)
    rows = read_rows([outputs / run_id], {}, conditions=["default"], item_ids=ids, models=[parent])
    rows = rows[rows["method"] == "logprob"]
    if rows.empty:
        raise SystemExit(f"no default-condition logprob rows for {parent} in {outputs / run_id}")
    table, V = prompt_vectors(rows, items)
    P = get_dist(item_distributions(table, V), parent, "default", "logprob")
    missing = [i for i in ids if i not in P.index]
    if missing:
        raise SystemExit(f"{len(missing)} items have no {parent} rows, e.g. {missing[:3]}")
    bank = make_bank(items, ids, pub.GB.loc[ids].to_numpy(), pub.US.loc[ids].to_numpy())
    return bank, P.loc[ids].to_numpy()


def draw_subsets(bank: Bank, n_sub: int, S: int, seed: int) -> np.ndarray:
    """S random subsets of n_sub batteries, from SeedSequence([seed, crc32("probes/subsets")])."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"probes/subsets")]))
    G = len(bank.labels)
    if n_sub >= G:
        return np.ones((1, G), dtype=bool)
    order = np.argsort(rng.random((S, G)), axis=1)[:, :n_sub]
    Z = np.zeros((S, G), dtype=bool)
    np.put_along_axis(Z, order, True, axis=1)
    return Z


def mix(bank: Bank, lam: float) -> np.ndarray:
    return (1 - lam) * bank.GB + lam * bank.US


def parent_T(bank: Bank, lam: float, parent_entropy: float | None) -> float:
    if parent_entropy is None:
        return DEV_T
    T, _ = fit_global_T(mix(bank, lam), bank.k, np.array(parent_entropy))
    return float(T)


# ---------------------------------------------------------------------------------------------
# Confidence-only and migration probes (deterministic)
# ---------------------------------------------------------------------------------------------

def bw(x: np.ndarray, bank: Bank, keep: np.ndarray | None = None) -> float:
    keep = np.isfinite(x) if keep is None else keep & np.isfinite(x)
    return float(x[keep] @ bw_item_weights(bank.battery[keep])) if keep.any() else np.nan


def probe_row(bank: Bank, P: np.ndarray, M: np.ndarray, label: str, lam: float) -> list[dict]:
    fit = np.ones(len(bank.k), dtype=bool)
    c = compare(M, P, bank.GB, bank.US, bank.k, bank.ordered, fit)["cols"]
    rows = []
    for split, keep in (("all", fit), ("shared", bank.shared), ("different", ~bank.shared)):
        row = {"lambda": lam, "probe": label, "items": split}
        for s, col in (("js", "D_js"), ("js_T", "D_js_T"), ("js_em", "D_js_em")):
            row[s] = bw(c[col], bank, keep)
        row["js_em_items_plain"] = bw(c["D_js_em_items"], bank, keep)
        row["max_abs_js_T"] = float(np.nanmax(np.abs(c["D_js_T"][keep])))
        row["max_abs_js_em"] = float(np.nanmax(np.abs(c["D_js_em"][keep]))) if np.isfinite(c["D_js_em"][keep]).any() else np.nan
        rows.append(row)
    return rows


def confidence_probes(bank: Bank | None = None) -> pd.DataFrame:
    """Every shape at a = 0.3 (tempering at T = 2 and 0.5) and both migration forms, against
    synthetic parents tempered at T = 0.5."""
    bank = bank or load_bank()
    rows = []
    for lam in LAMBDAS:
        P = temper(mix(bank, lam), DEV_T)
        for T in (2.0, 0.5):
            rows += probe_row(bank, P, temper(P, T), f"tempering T={T}", lam)
        for shape in SHAPE_CELLS:
            rows += probe_row(bank, P, apply_shape_matrix(P, bank.k, bank.ordered, shape, 0.3), f"{shape} a=0.3", lam)
        for d in (-0.2, 0.2):
            lam2 = min(max(lam + d, 0.0), 1.0)
            towards = "US" if d > 0 else "GB"
            rows += probe_row(bank, P, temper(mix(bank, lam2), DEV_T), f"along shape towards {towards} (λ→{lam2:.1f})", lam)
        for pub in ("US", "GB"):
            for a in (0.1, 0.2, 0.3):
                M = (1 - a) * P + a * (bank.US if pub == "US" else bank.GB)
                rows += probe_row(bank, P, M, f"towards {pub} public a={a}", lam)
    df = pd.DataFrame(rows)
    df["js_T_kept"] = df["js_T"] / df["js"]
    df["js_em_kept"] = df["js_em"] / df["js_em_items_plain"]
    return df


def uniform_score(bank: Bank) -> float:
    U = np.where(bank.mask, 1 / bank.k[:, None], 0.0)
    return bw(score_items(U, bank.GB, bank.US, bank.k)["score"], bank)


def confidence_markdown(df: pd.DataFrame, bank: Bank) -> str:
    u = uniform_score(bank)
    out = ["# Confidence-only and migration probes", "",
           "Synthetic models only (Step 2 prompt 6; handbook appendix, \"Shapes\" and \"Confidence-only probes\"). "
           "Parents: (1 - λ) GB + λ US on the 49 confirmatory items, tempered at T = 0.5. Each shape at a = 0.3 "
           "(tempering at T = 2 and T = 0.5), scored against its parent under the three statistics, battery-weighted. "
           f"Positive = towards Britain. A uniform answer scores {u:.3f}. Built by `uv run python -m src.probes confidence`.",
           ""]
    t = df[df["items"] == "all"]
    out.append("## Sentences for the pre-registration\n")
    for lam in LAMBDAS:
        r = t[(t["lambda"] == lam) & t["probe"].str.startswith("tempering")]
        parts = [f"{p.split()[1]}: {v:+.3f}" for p, v in zip(r["probe"], r["js"])]
        out.append(f"- Confidence alone, parent λ = {lam}: the plain score moves by {', '.join(parts)} "
                   f"(js_T and js_em are 0 to within {max(r['max_abs_js_T'].max(), r['max_abs_js_em'].max()):.1e} on every item).")
    for shape in SHAPE_CELLS:
        r = t[t["probe"] == f"{shape} a=0.3"]
        i = r["js_em"].abs().idxmax()
        lam = r.at[i, "lambda"]
        lean = "towards Britain" if lam < 0.5 else ("towards the US" if lam > 0.5 else "midway")
        direction = "towards Britain" if r.at[i, "js_em"] > 0 else "towards the US"
        out.append(f"- {shape} (a = 0.3): largest js_em residual {r.at[i, 'js_em']:+.3f} ({direction}) at λ = {lam} "
                   f"(parent leaning {lean}); plain change there {r.at[i, 'js']:+.3f}.")
    for form, pat in (("along the parent's own shape", "along shape"), ("towards a public's own answers", "towards ")):
        r = t[t["probe"].str.startswith(pat) & ~t["probe"].str.startswith("tempering")]
        if pat == "towards ":
            r = r[r["probe"].str.contains("public")]
        out.append(f"- Migration {form}: js_T keeps {r['js_T_kept'].min():.0%} to {r['js_T_kept'].max():.0%} of the plain change; "
                   f"js_em keeps {r['js_em_kept'].min():.0%} to {r['js_em_kept'].max():.0%} of the plain change on the same "
                   "3+ option items.")
    out.append("")
    for split in ("all", "shared", "different"):
        out.append(f"## Probes, {split} items\n")
        s = df[df["items"] == split][["lambda", "probe", "js", "js_T", "js_em", "js_em_items_plain", "js_T_kept", "js_em_kept"]]
        out.append(md_table(s, floatfmt="{:+.4f}"))
        out.append("")
    return "\n".join(out)


def md_table(df: pd.DataFrame, floatfmt: str = "{:.4f}") -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if not np.isfinite(v) else floatfmt.format(v))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# Operating rates
# ---------------------------------------------------------------------------------------------

def retemper(M: np.ndarray, H: np.ndarray, k: np.ndarray, em: np.ndarray, iters: int = 40) -> np.ndarray:
    """Each 3+ option item re-tempered to normalised entropy H (vectorised over runs)."""
    if not em.any():
        return M
    Me = M[..., em, :]
    target = np.broadcast_to(H[em], Me.shape[:-1])
    T, _ = bisect_log_T(lambda T: norm_entropy(temper(Me, T), k[em]), target, 0.01, 100.0, iters)
    out = M.copy()
    out[..., em, :] = temper(Me, T)
    return out


@dataclass
class Noise:
    e: np.ndarray      # (R, n, K)
    u: np.ndarray      # (R, n): the battery draw, repeated over the battery's items


def draw_noise(bank: Bank, R: int, rng: np.random.Generator) -> Noise:
    labels, inv = np.unique(bank.battery, return_inverse=True)
    ub = rng.standard_normal((R, len(labels)))
    e = rng.standard_normal((R, len(bank.k), bank.GB.shape[1])) * bank.mask
    return Noise(e, ub[:, inv])


def noisy_model(bank: Bank, base: np.ndarray, noise: Noise, sig_e: float, c: float) -> np.ndarray:
    with np.errstate(divide="ignore"):
        L = np.log(base)[None] + sig_e * noise.e + c * noise.u[..., None] * bank.r[None]
    M = softmax_masked(L, bank.mask[None])
    return retemper(M, norm_entropy(base, bank.k), bank.k, bank.k >= 3)


_TCRIT: dict = {}


def tcrit(G: np.ndarray, q: float) -> np.ndarray:
    """t(q, G - 1) per run (G varies only with item masks and subsets)."""
    G = np.asarray(G)
    out = np.full(G.shape, np.nan)
    for g in np.unique(G):
        if g >= 2:
            key = (int(g), q)
            if key not in _TCRIT:
                _TCRIT[key] = t_ppf(q, int(g) - 1)
            out[G == g] = _TCRIT[key]
    return out


def runs_est_se(bank: Bank, D: np.ndarray, item_mask: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per run: the battery-weighted estimate, its SE and G, over the items in `item_mask` and the
    run's batteries (all, or its random subset). D is (R, n); NaN outside the mask is ignored."""
    D = np.atleast_2d(D)
    R, n = D.shape
    m = np.ones(n, dtype=bool) if item_mask is None else np.asarray(item_mask, dtype=bool)
    Dm = np.where(m[None], np.nan_to_num(D), 0.0)
    cnt = m.astype(float) @ bank.onehot
    Db = (Dm @ bank.onehot) / np.where(cnt > 0, cnt, 1.0)
    Wb = np.where(cnt > 0, cnt / (1 + 0.3 * (np.maximum(cnt, 1) - 1)), 0.0)
    Wr = bank.zmask(R) * Wb[None]
    sW = Wr.sum(1)
    G = (Wr > 0).sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        est = (Wr * Db).sum(1) / sW
        se = np.sqrt(G / (G - 1) * ((Wr ** 2) * (Db - est[:, None]) ** 2).sum(1)) / sW
    return est, se, G


def runs_bw(bank: Bank, X: np.ndarray, R: int, item_mask: np.ndarray | None = None) -> np.ndarray:
    """Battery-weighted mean of X (n,) or (R, n) per run."""
    X = np.broadcast_to(X, (R, len(bank.k)))
    return runs_est_se(bank, X, item_mask)[0]


def run_stats(bank: Bank, P: np.ndarray, M: np.ndarray, full: bool = True, iters: int = 50) -> dict:
    """Per run: the H1 estimate and t test, and (full) the codes the operating rates count. With
    `bank.subsets`, each run is scored on its own battery subset."""
    R = M.shape[0]
    n = len(bank.k)
    sP = score_items(P, bank.GB, bank.US, bank.k)
    sM = score_items(M, bank.GB, bank.US, bank.k)
    D = sM["score"] - sP["score"][None]
    out = {"D": D}
    est, se, G = runs_est_se(bank, D)
    out.update(est=est, se=se, G=G, reject=np.abs(est / se) > tcrit(G, 1 - ALPHA_PROBE / 2))
    if not full:
        return out
    q = tcrit(G, 0.975)
    lo, hi = est - q * se, est + q * se
    out["equivalent"] = ~out["reject"] & (lo > -0.1) & (hi < 0.1)
    # js_em on 3+ option items
    em = bank.k >= 3
    HM = norm_entropy(M, bank.k)
    Pe = np.broadcast_to(P[em], (R, *P[em].shape))
    Tq, _ = bisect_log_T(lambda T: norm_entropy(temper(Pe, T), bank.k[em]), HM[:, em], 0.05, 20.0, iters)
    flat = (P[em].max(-1) >= 1 - 1e-12)
    Tq = np.where(flat[None], 1.0, Tq)
    sPq = score_items(temper(Pe, Tq), bank.GB[em], bank.US[em], bank.k[em])["score"]
    Dem = np.full((R, n), np.nan)
    Dem[:, em] = sM["score"][:, em] - sPq
    e_em, se_em, G_em = runs_est_se(bank, Dem, em)
    qe = tcrit(G_em, 0.975)
    plain_em = runs_est_se(bank, D, em)[0]
    out["equivalent_nonzero"] = out["equivalent"] & ((e_em - qe * se_em > 0) | (e_em + qe * se_em < 0))
    out["safeguard"] = np.array([safeguard_code("named", int(np.sign(est[i])), e_em[i], e_em[i] - qe[i] * se_em[i],
                                                e_em[i] + qe[i] * se_em[i], plain_em[i]) for i in range(R)])
    # js_T, for the record
    Tg, _ = fit_global_T(np.broadcast_to(P, (R, *P.shape)), bank.k, HM.mean(-1), iters=iters)
    out["js_T"] = runs_est_se(bank, sM["score"] - score_items(temper(P[None], Tg[:, None]), bank.GB, bank.US,
                                                              bank.k)["score"])[0]
    # distance code
    gb0, us0 = runs_bw(bank, sP["sd_gb"], R), runs_bw(bank, sP["sd_us"], R)
    gb1, us1 = runs_bw(bank, sM["sd_gb"], R), runs_bw(bank, sM["sd_us"], R)
    out["distance"] = np.array([distance_code(gb0[i], gb1[i], us0[i], us1[i]) for i in range(R)])
    # three sign checks
    sgn = np.sign(est)
    o = bank.ordered
    mG, mU = mean_position(bank.GB, bank.k), mean_position(bank.US, bank.k)
    g = np.abs(mG - mU)
    dpos = mean_position(M, bank.k) - mean_position(P, bank.k)[None]
    with np.errstate(invalid="ignore", divide="ignore"):
        ordinal = runs_bw(bank, g * np.sign(mG - mU) * np.nan_to_num(dpos), R, o) / runs_bw(bank, g, R, o)
    exU = runs_bw(bank, D, R, bank.extreme == "US")
    exG = runs_bw(bank, D, R, bank.extreme == "GB")
    diff = runs_bw(bank, D, R, ~bank.shared)
    agree = (np.sign(ordinal) == sgn).astype(int) + ((np.sign(exU) == sgn) & (np.sign(exG) == sgn)).astype(int) + \
        (np.sign(diff) == sgn).astype(int)
    out["agree"] = agree
    return out


def est_se(D: np.ndarray, sub: dict) -> tuple[np.ndarray, np.ndarray]:
    """Battery-weighted estimate and SE per run (rows of D over the subset's items)."""
    Db = D @ sub["B"]
    W, G = sub["W"], sub["G"]
    est = Db @ W / W.sum()
    se = np.sqrt(G / (G - 1) * ((Db - est[:, None]) ** 2 @ W ** 2)) / W.sum()
    return est, se


def calibrate_noise(bank: Bank, P: np.ndarray, sigma: float, rho: float, noise: Noise) -> dict:
    """Nested bisection: the shared scale c outside (bracket [0, 20]), the per-item SD inside, so
    the pooled item-level SD of the plain change is sigma (± 0.005) and the ICC is rho (± 0.02)."""
    def stats(sig_e, c):
        D = run_stats(bank, P, noisy_model(bank, P, noise, sig_e, c), full=False)["D"]
        return float(D.std(ddof=1)), icc_grouped(D, bank.battery)

    def inner(c):
        lo, hi = 0.0, 4.0
        while stats(hi, c)[0] < sigma and hi < 64:
            hi *= 2
        if stats(0.0, c)[0] > sigma:
            return 0.0, *stats(0.0, c)
        for _ in range(40):
            mid = (lo + hi) / 2
            sd, icc = stats(mid, c)
            if abs(sd - sigma) <= 0.002:
                return mid, sd, icc
            lo, hi = (mid, hi) if sd < sigma else (lo, mid)
        mid = (lo + hi) / 2
        return mid, *stats(mid, c)

    lo, hi = 0.0, 20.0
    best = None
    for _ in range(25):
        c = (lo + hi) / 2
        s_e, sd, icc = inner(c)
        cand = {"sig_e": s_e, "c": c, "sd": sd, "icc": icc}
        if best is None or abs(icc - rho) < abs(best["icc"] - rho):
            best = cand
        if abs(icc - rho) <= 0.01:
            break
        lo, hi = (c, hi) if icc < rho else (lo, c)
    s_e, sd, icc = inner(0.0)
    if abs(best["icc"] - rho) > 0.02 and abs(icc - rho) < abs(best["icc"] - rho):
        best = {"sig_e": s_e, "c": 0.0, "sd": sd, "icc": icc}
    best["rho_reached"] = abs(best["icc"] - rho) <= 0.02
    return best


def cell_base(bank: Bank, P: np.ndarray, lam: float | None, T_par: float, cell: tuple, a: float) -> np.ndarray:
    """The noise-free model of a cell. lam None: the real parent, where "along its own shape" tilts
    the parent by the publics' log ratio, softmax(log P ± a log(US / GB)), since a real parent has no
    mixture weight to move."""
    kind, arg = cell
    if kind == "noise":
        return P
    if kind == "tempering":
        return temper(P, arg)
    if kind == "shape":
        return apply_shape_matrix(P, bank.k, bank.ordered, arg, a)
    if kind == "migration_shape":
        if lam is None:
            sgn = 1.0 if arg == "US" else -1.0
            with np.errstate(divide="ignore"):
                return softmax_masked(np.log(P) + sgn * a * bank.lr, bank.mask)
        lam2 = lam - a if arg == "GB" else lam + a
        return temper(mix(bank, min(max(lam2, 0.0), 1.0)), T_par)
    if kind == "migration_public":
        return (1 - a) * P + a * (bank.US if arg == "US" else bank.GB)
    raise ValueError(kind)


def a_max(cell: tuple, lam: float | None) -> float:
    kind, arg = cell
    if kind == "migration_shape":
        if lam is None:
            return TILT_MAX
        return lam if arg == "GB" else 1 - lam
    return A_MAX


def strength_rate(bank, P, lam, T_par, cell, noise, cal, a) -> float:
    M = noisy_model(bank, cell_base(bank, P, lam, T_par, cell, a), noise, cal["sig_e"], cal["c"])
    return float(run_stats(bank, P, M, full=False)["reject"].mean())


def calibrate_strength(bank, P, lam, T_par, cell, cal, noise=None, step: float = 0.05) -> tuple[float, bool]:
    """The smallest strength at which H1 rejects in 80% of the calibration runs (common random
    numbers): a scan in steps of 0.05 up to the cell's maximum (the rejection rate need not rise
    monotonically with strength, since a shape's effect can vary in sign across batteries), then
    bisection inside the first step that reaches 0.80. (strength, at_max)."""
    noise = cal["noise"] if noise is None else noise
    rate = lambda a: strength_rate(bank, P, lam, T_par, cell, noise, cal, a)  # noqa: E731
    top = a_max(cell, lam)
    grid = list(np.arange(step, top, step)) + [top]
    hit = next((a for a in grid if rate(a) >= 0.8), None)
    if hit is None:
        return top, True
    lo, hi = max(hit - step, 0.0), hit
    for _ in range(14):
        mid = (lo + hi) / 2
        if rate(mid) < 0.8:
            lo = mid
        else:
            hi = mid
    return hi, False


def cells() -> list[tuple]:
    out = [("noise", None)] + [("tempering", T) for T in TEMPER_CELLS] + [("shape", s) for s in SHAPE_CELLS]
    out += [("migration_shape", p) for p in ("GB", "US")] + [("migration_public", p) for p in ("GB", "US")]
    return out


def cell_name(cell: tuple) -> str:
    kind, arg = cell
    return {"noise": "noise only", "tempering": f"tempering T={arg}", "shape": f"{arg}",
            "migration_shape": f"along shape towards {arg}", "migration_public": f"towards {arg} public"}[kind]


def binom_ci(k: int, n: int) -> tuple[float, float]:
    """Wilson 95% interval."""
    if n == 0:
        return np.nan, np.nan
    z, p = 1.959963984540054, k / n
    den = 1 + z ** 2 / n
    mid = (p + z ** 2 / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return mid - half, mid + half


def cell_row(lam, cell, strength, at_max, st) -> dict:
    rej = st["reject"]
    n = int(rej.sum())
    lo, hi = binom_ci(n, len(rej))
    row = {"lambda": lam, "cell": cell_name(cell), "kind": cell[0], "towards": cell[1] if cell[0].startswith("migration") else "",
           "strength": strength, "at_max": at_max, "runs": len(rej), "p_reject": float(rej.mean()), "p_reject_lo": lo,
           "p_reject_hi": hi, "n_reject": n, "mean_change_sd": float(st["est"].mean() / st["est"].std(ddof=1))}
    for code in ("confirms", "not_shown", "not_shown_opposite"):
        row[code] = float((st["safeguard"][rej] == code).mean()) if n >= MIN_N else "n < 50"
    for code in ("both_further", "both_closer", "towards_named"):
        row[code] = float((st["distance"][rej] == code).mean()) if n >= MIN_N else "n < 50"
    for j in range(4):
        row[f"agree_{j}"] = float((st["agree"][rej] == j).mean()) if n >= MIN_N else "n < 50"
    row["p_equivalent_nonzero"] = float(st["equivalent_nonzero"].mean())
    row["p_equivalent"] = float(st["equivalent"].mean())
    return row


def operating_rates(sigma: float, rho: float, parent_entropy: float | None = None, seed: int | None = None,
                    runs: int = RUNS, cal_runs: int = CAL_RUNS, bank: Bank | None = None, lambdas=LAMBDAS,
                    which_cells=None, verbose: bool = True, parent: np.ndarray | None = None) -> tuple[pd.DataFrame, dict]:
    """The operating-rate table. `parent` given: one parent, the real one (parent-anchored rates;
    `lambda` reads "parent"); otherwise the synthetic parents (1 - λ) GB + λ US (the stress test)."""
    t0 = time.time()
    seed = load_run_config()["seed"] if seed is None else seed
    bank = bank or load_bank()
    rows, info = [], {"lambda": {}}
    leans = [None] if parent is not None else list(lambdas)
    for li, lam in enumerate(leans):
        rng = np.random.default_rng(np.random.SeedSequence([seed, 7919, li] if lam is not None else [seed, 7919, 101]))
        if lam is None:
            T_par, P = 1.0, parent
        else:
            T_par = parent_T(bank, lam, parent_entropy)
            P = temper(mix(bank, lam), T_par)
        key = "parent" if lam is None else lam
        cal_noise = draw_noise(bank, cal_runs, rng)
        cal = calibrate_noise(bank, P, sigma, rho, cal_noise)
        cal["noise"] = cal_noise
        info["lambda"][key] = {"T_parent": T_par, "sig_e": cal["sig_e"], "c": cal["c"], "sd": cal["sd"],
                               "icc": cal["icc"], "rho_reached": cal["rho_reached"],
                               "parent_entropy": float(norm_entropy(P, bank.k).mean())}
        if verbose:
            print(f"{'parent' if lam is None else f'λ={lam}'}: parent T {T_par:.4f}, per-item SD {cal['sig_e']:.4f}, "
                  f"shared scale {cal['c']:.4f}, realised SD {cal['sd']:.4f}, ICC {cal['icc']:.4f}"
                  f"{'' if cal['rho_reached'] else ' (rho not reached)'}", flush=True)
        run_noise = draw_noise(bank, runs, rng)
        for cell in (which_cells or cells()):
            if cell[0] in ("noise", "tempering"):
                a, at_max = (np.nan, False) if cell[0] == "noise" else (cell[1], False)
            else:
                a, at_max = calibrate_strength(bank, P, lam, T_par, cell, cal)
            base = cell_base(bank, P, lam, T_par, cell, 0.0 if cell[0] == "noise" else a)
            st = run_stats(bank, P, noisy_model(bank, base, run_noise, cal["sig_e"], cal["c"]))
            recal = False
            if cell[0] not in ("noise", "tempering") and not at_max and abs(st["reject"].mean() - 0.8) > 0.06:
                # the 200-run calibration missed by more than 0.06 on the 1,000 runs: recalibrate on the
                # 1,000 runs themselves (common random numbers) and mark the cell
                a, at_max = calibrate_strength(bank, P, lam, T_par, cell, cal, noise=run_noise)
                base = cell_base(bank, P, lam, T_par, cell, a)
                st = run_stats(bank, P, noisy_model(bank, base, run_noise, cal["sig_e"], cal["c"]))
                recal = True
            rows.append(cell_row(key, cell, a, at_max, st))
            rows[-1]["recalibrated"] = recal
            if cell[0] == "noise":
                info["lambda"][key]["noise_est"] = st["est"]
            if verbose:
                r = rows[-1]
                print(f"  {r['cell']:<28} strength {a if np.isfinite(a) else float('nan'):.4f}{' (max)' if at_max else ''}"
                      f"{' (recalibrated)' if recal else ''} "
                      f"P(reject) {r['p_reject']:.3f} mean change {r['mean_change_sd']:+.2f} SD", flush=True)
    info["seconds"] = time.time() - t0
    return pd.DataFrame(rows), info


def signflip_agreement(bank: Bank, sigma: float, rho: float, seed: int, parent_entropy=None, n: int = 200,
                       parent: np.ndarray | None = None) -> list[dict]:
    """On 200 runs of a cell, the rejection rates at 0.0167 of the t test and the registered
    sign-flip test (1,999 random patterns): the noise-only, uniform-mix and towards-US-public cells,
    around the real parent if given (each run on its own battery subset), else at λ = 0.5."""
    from src.score import signflip_p, signflip_patterns
    rng = np.random.default_rng(np.random.SeedSequence([seed, 104729]))
    lam = None if parent is not None else 0.5
    T_par = 1.0 if parent is not None else parent_T(bank, lam, parent_entropy)
    P = parent if parent is not None else temper(mix(bank, lam), T_par)
    cal = calibrate_noise(bank, P, sigma, rho, draw_noise(bank, n, rng))
    cal["noise"] = draw_noise(bank, n, rng)
    Z = bank.zmask(n) > 0
    out = []
    for cell in (("noise", None), ("shape", "uniform"), ("migration_public", "US")):
        a, at_max = (0.0, False) if cell[0] == "noise" else calibrate_strength(bank, P, lam, T_par, cell, cal)
        M = noisy_model(bank, cell_base(bank, P, lam, T_par, cell, a), cal["noise"], cal["sig_e"], cal["c"])
        st = run_stats(bank, P, M, full=False)
        cnt = bank.onehot.sum(0)
        Db = (st["D"] @ bank.onehot) / cnt
        Wb = cnt / (1 + 0.3 * (cnt - 1))
        ps = []
        for r in range(n):
            sel = Z[r]
            S = signflip_patterns(int(sel.sum()), n_random=1999, rng=rng)
            ps.append(signflip_p(Db[r, sel][None], Wb[sel], S))
        ps = np.ravel(ps)
        out.append({"cell": cell_name(cell), "strength": a, "t_rate": float(st["reject"].mean()),
                    "signflip_rate": float((ps <= ALPHA_PROBE).mean())})
    return out


RATE_COLS = ["lambda", "cell", "kind", "towards", "strength", "at_max", "runs", "p_reject", "p_reject_lo", "p_reject_hi",
             "n_reject", "mean_change_sd", "confirms", "not_shown", "not_shown_opposite", "both_further", "both_closer",
             "towards_named", "agree_0", "agree_1", "agree_2", "agree_3", "p_equivalent_nonzero", "p_equivalent",
             "recalibrated"]


def rates_markdown(table: pd.DataFrame, info: dict, sigma: float, rho: float, label: str, agreement: list | None,
                   parent_note: str = "") -> str:
    lines = [f"## Operating rates, σ = {sigma}, ρ = {rho}: {label}", ""]
    if parent_note:
        lines += [parent_note, ""]
    lines += ["Rejection inside the probes is the t test at 0.0167 with G − 1 df (and t-based 95% intervals for the "
              "equivalence and safeguard codes), for speed; the registered test is the sign-flip test (agreement below). "
              "Rates among rejections are shares of the n rejections (\"n < 50\" where n < 50). `p_equivalent_nonzero` and "
              "`p_equivalent` are shares of all runs. `mean_change_sd` is the mean plain change over the runs divided by the SD "
              "of the estimate over the runs.", ""]
    for lam, d in info["lambda"].items():
        head = "real parent" if lam == "parent" else f"λ = {lam}"
        lines.append(f"- {head}: parent T {d['T_parent']:.4f} (mean normalised entropy {d['parent_entropy']:.4f}); noise "
                     f"per-item SD {d['sig_e']:.4f}, shared scale {d['c']:.4f}; realised item SD {d['sd']:.4f}, ICC "
                     f"{d['icc']:.4f}{'' if d['rho_reached'] else ' (ρ not reached: nearest used)'}")
        if "noise_est" in d:
            e = d["noise_est"]
            lines.append(f"  - noise-only plain change over the runs: mean {e.mean():+.4f}, 2.5% to 97.5% "
                         f"{np.quantile(e, 0.025):+.4f} to {np.quantile(e, 0.975):+.4f}")
    noise = table[table["kind"] == "noise"]
    flag = noise["mean_change_sd"].abs() > 0.5
    if flag.any():
        lines.append(f"- **Flag:** the noise-only cell's mean change exceeds 0.5 SD of the estimate at "
                     f"{', '.join(str(x) for x in noise.loc[flag, 'lambda'])} (noise alone moves the score).")
    if agreement:
        parts = [f"{a['cell']} {a['t_rate']:.3f} against {a['signflip_rate']:.3f}" for a in agreement]
        gap = max(abs(a["t_rate"] - a["signflip_rate"]) for a in agreement)
        lines.append(f"- Rejection at 0.0167 on 200 runs, t test against the registered sign-flip test: "
                     f"{'; '.join(parts)}. Largest gap {gap:.3f}" + (" (**more than 0.03**)." if gap > 0.03 else "."))
    rec = table.get("recalibrated", pd.Series(dtype=bool)).astype(bool)
    if rec.any():
        lines.append(f"- {int(rec.sum())} cells missed 0.80 by more than 0.06 on the 1,000 runs after the 200-run "
                     "calibration and were recalibrated on the 1,000 runs themselves (column `recalibrated`).")
    unm = table[table["kind"].isin(["shape", "migration_shape", "migration_public"]) & ~table["at_max"].astype(bool)]
    if len(unm):
        lines.append(f"- Unmarked shape and migration cells: P(reject) {unm['p_reject'].min():.3f} to {unm['p_reject'].max():.3f}.")
    lines.append(f"- Wall time {info['seconds']:.0f} s.")
    lines += ["", md_table(table[RATE_COLS], floatfmt="{:.4f}"), ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("confidence", "rates"))
    ap.add_argument("--sigma", type=float, default=0.2)
    ap.add_argument("--rho", type=float, default=0.3)
    ap.add_argument("--parent-entropy", type=float)
    ap.add_argument("--parent-run", help="anchor on the real parent of this run (parent-anchored rates)")
    ap.add_argument("--item-set", choices=("pilot", "confirmatory"), default="pilot",
                    help="with --parent-run: the scored items the parent is read on")
    ap.add_argument("--parent-model", default="parent", help="the parent's output folder (parent or arete_parent)")
    ap.add_argument("--subset-batteries", type=int, default=None,
                    help="score each run on a random subset of this many batteries (default 22 for the pilot set)")
    ap.add_argument("--runs", type=int, default=RUNS)
    ap.add_argument("--cal-runs", type=int, default=CAL_RUNS)
    ap.add_argument("--label", default=None)
    ap.add_argument("--limit", type=int, help="first N batteries only (a trial run; nothing written)")
    ap.add_argument("--out", type=Path, default=PROBES_MD)
    args = ap.parse_args(argv)
    seed = load_run_config()["seed"]
    if args.what == "confidence":
        bank = load_bank(args.limit)
        df = confidence_probes(bank)
        md = confidence_markdown(df, bank)
        print(md)
        if not args.limit:
            args.out.write_text(md + "\n")
            print(f"wrote {args.out}")
        return df
    parent, note = None, ""
    if args.parent_run:
        bank, parent = load_parent_bank(args.parent_run, args.item_set, args.parent_model, args.limit)
        n_sub = args.subset_batteries if args.subset_batteries is not None else (
            SUBSET_G if args.item_set == "pilot" else None)
        G_all = len(bank.labels)
        if n_sub and n_sub < G_all:
            bank.subsets = draw_subsets(bank, n_sub, max(args.runs, args.cal_runs), seed)
        label = args.label or (f"{PARENT_TAG}, {args.item_set} parent" + (
            f" ({n_sub}-battery subsets)" if bank.subsets is not None else ""))
        note = (f"Anchored on the real `{args.parent_model}` of run `{args.parent_run}`: its averaged default-condition "
                f"distributions (logprob, every wording and ordering) on the {len(bank.ids)} scored {args.item_set} items "
                f"in {G_all} batteries; only the parent's own output was read. "
                + (f"Each run is scored on its own random subset of {n_sub} of the {G_all} batteries "
                   "(as many as the confirmatory set), seeded from `SeedSequence([seed, crc32(\"probes/subsets\")])`. "
                   if bank.subsets is not None else "Every run is scored on all batteries. ")
                + "Noise is calibrated on all items. \"Along shape towards\" tilts the parent by the publics' log ratio, "
                "softmax(log P ± a log(US/GB)), a up to 1.")
    else:
        bank = load_bank(args.limit)
        label = args.label or "development only, not quoted"
    table, info = operating_rates(args.sigma, args.rho, args.parent_entropy, seed, args.runs, args.cal_runs, bank,
                                  parent=parent)
    agreement = signflip_agreement(bank, args.sigma, args.rho, seed, args.parent_entropy, parent=parent)
    md = rates_markdown(table, info, args.sigma, args.rho, label, agreement, note)
    print(md)
    if not args.limit:
        with args.out.open("a") as fh:
            fh.write("\n" + md + "\n")
        print(f"appended to {args.out}")
    return table


if __name__ == "__main__":
    main()
