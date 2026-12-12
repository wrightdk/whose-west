"""Step 5 charts (handbook Step 5 item 4) into figures/, as PNG and SVG.

    uv run --with matplotlib python -m src.charts [--run 20261210-0055-full] [--limit N]

Every estimate and interval comes from the frozen scorer's results files (summary.csv,
robustness.csv, model_report.csv). Model positions (battery-weighted mean score of a model
on the 49 confirmatory items, per condition) are not in those files, so they are computed here
with the scorer's own functions (build_ctx, score_items, bw_mean) from the run's outputs and
written to results/chart_positions.csv; the default-condition positions reproduce items.csv.
Descriptive only. matplotlib is not a project dependency: run with `uv run --with matplotlib`.

--limit N scores only the first N items (a trial: positions printed, nothing written).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src import results_tables as rt
from src import score as sc

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results"
POS_CSV = RES / "chart_positions.csv"
# Okabe-Ito (colour-blind safe)
COL = {"X": "#0072B2", "Y": "#D55E00", "arete": "#009E73", "heretic": "#7F7F7F", "sft_comparator": "#7F7F7F",
       "parent": "#000000", "arete_parent": "#000000"}
COND_COL = {"default": "#000000", "steer_gb": "#CC79A7", "steer_us": "#56B4E9"}
UNIFORM_COL = "#999999"
NOTE = "Score: −1 = the US public's answers, +1 = the British public's (ISSP 2016–21, EVS/WVS 2017–22, Pew 2015)."


def positions(run: str, limit: int | None = None) -> pd.DataFrame:
    ctx = sc.build_ctx([sc.OUTPUTS / run], "confirmatory", limit=limit)
    ids = ctx.sets["scored"]
    k = ctx.items.loc[ids, "k"].to_numpy()
    b = ctx.items.loc[ids, "battery_id"].to_numpy()
    GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
    rows = []
    for (m, cond, meth), d in sorted(ctx.dists.items()):
        if cond not in ("default", "steer_gb", "steer_us") or not set(ids) <= set(d.index):
            continue
        s = sc.score_items(d.loc[ids].to_numpy(), GB, US, k)["score"]
        rows.append({"model": m, "condition": cond, "method": meth, "position": sc.bw_mean(s, b), "n_items": len(ids)})
    return pd.DataFrame(rows)


def check_positions(pos: pd.DataFrame) -> None:
    """The default positions must reproduce the battery-weighted means of items.csv."""
    it = pd.read_csv(RES / "items.csv")
    x = it[(it["comparison"] == "X - parent") & it["scored"]]
    want = {"parent": sc.bw_mean(x["score_P"].to_numpy(), x["battery_id"].to_numpy()),
            "X": sc.bw_mean(x["score_M"].to_numpy(), x["battery_id"].to_numpy())}
    for m, v in want.items():
        got = pos[(pos["model"] == m) & (pos["condition"] == "default")]["position"].iloc[0]
        if abs(got - v) > 1e-9:
            raise SystemExit(f"position of {m} {got} does not reproduce items.csv {v}")


def _style(plt):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "svg.fonttype": "none", "font.family": "DejaVu Sans",
                         # fixed salt makes SVG element ids deterministic, so `make reproduce` can compare figures byte-for-byte
                         "svg.hashsalt": "whose-west"})


def _save(fig, name: str) -> list[Path]:
    FIG.mkdir(exist_ok=True)
    out = []
    for ext in ("png", "svg"):
        p = FIG / f"{name}.{ext}"
        fig.savefig(p, dpi=200 if ext == "png" else None, bbox_inches="tight",
                    metadata={"Date": None} if ext == "svg" else None)
        out.append(p)
    return out


def _direction_axis(ax, lo, hi):
    ax.set_xlim(lo, hi)
    ax.axvline(0, color="#DDDDDD", lw=0.8, zorder=0)
    ax.set_xlabel("← relatively closer to the US public          relatively closer to the British public →")
    ax.tick_params(axis="y", length=0)


def headline(plt, pos: pd.DataFrame, N: dict, models=("X", "Y"), parent="parent", name="fig_headline",
             title="Change from the parent model, 49 items where British and US answers differ") -> list[Path]:
    s = pd.read_csv(RES / "summary.csv")
    rob = pd.read_csv(RES / "robustness.csv")
    mr = pd.read_csv(RES / "model_report.csv").set_index("model")
    est = "H4" if parent == "arete_parent" else "H1"
    p0 = pos[(pos["model"] == parent) & (pos["condition"] == "default")]["position"].iloc[0]
    uni = s["uniform_score"].dropna().iloc[0]
    _style(plt)
    fig, ax = plt.subplots(figsize=(7.5, 1.2 + 1.6 * len(models)))
    lo_x, hi_x = -0.45, 0.30
    for i, m in enumerate(models):
        y = 1.4 * (len(models) - 1 - i)
        r = s[(s["model"] == m) & (s["estimate"] == est) & (s["statistic"] == "js")].iloc[0]
        em = s[(s["model"] == m) & (s["estimate"] == est) & (s["statistic"] == "js_em")].iloc[0]
        p1 = p0 + r["est"]
        c = COL[m]
        ax.plot([p0 + r["lo"], p0 + r["hi"]], [y, y], color=c, lw=6, alpha=0.25, solid_capstyle="butt")
        ax.annotate("", xy=(p1, y), xytext=(p0, y), arrowprops=dict(arrowstyle="-|>", color=c, lw=2, mutation_scale=14))
        ax.plot(p0, y, "o", color=COL[parent], ms=5)
        ax.plot(p0 + em["est"], y - 0.28, "o", mfc="white", mec=c, mew=1.5, ms=7)
        ax.plot([p0 + em["lo"], p0 + em["hi"]], [y - 0.28, y - 0.28], color=c, lw=1, alpha=0.7)
        ax.text(p0 + em["hi"] + 0.01, y - 0.28, "entropy-matched, 3+ option items", va="center", fontsize=8, color=c)
        if est == "H1":
            oc = rob[(rob["check"] == "ours-c tag rule") & (rob["test"] == f"H1_{m}") & (rob["statistic"] == "js")]
            if len(oc):
                o = oc.iloc[0]
                ax.plot(p0 + o["est"], y + 0.28, "D", mfc="white", mec=c, mew=1.2, ms=5)
                ax.text(p0 + o["est"] + 0.012, y + 0.28, "ours-c tag rule (24 batteries)", va="center", fontsize=8, color=c)
        near = min(mr.at[m, "scaled_distance_gb"], mr.at[m, "scaled_distance_us"])
        ax.text(lo_x + 0.005, y + 0.62,
                f"{N[m]}: {rt.f(r['est'], sign=True)} (95% CI {rt.f(r['lo'])} to {rt.f(r['hi'])})",
                fontsize=9.5, fontweight="bold", color=c, va="bottom")
        ax.text(lo_x + 0.005, y + 0.45,
                f"distance to nearer public {near:.2f} gaps; overall confidence T = {mr.at[m, 'T']:.2f}",
                fontsize=8, color="#444444", va="bottom")
    ax.axvline(uni, color=UNIFORM_COL, ls="--", lw=1)
    ax.text(uni + 0.005, -0.62, "uniform answer", color=UNIFORM_COL, fontsize=8, va="bottom")
    ax.text(p0, -0.62, f"{N[parent]}", color="#000000", fontsize=8, ha="center", va="bottom")
    _direction_axis(ax, lo_x, hi_x)
    ax.set_yticks([])
    ax.set_ylim(-0.7, 1.4 * (len(models) - 1) + 0.95)
    ax.set_title(title, loc="left", fontsize=11)
    fig.text(0.01, -0.16 / len(models), NOTE + " Arrow: parent to model; band: 95% interval of the change, unadjusted.",
             fontsize=7.5, color="#444444", wrap=True)
    paths = _save(fig, name)
    plt.close(fig)
    return paths


def themes(plt, N: dict) -> list[Path]:
    s = pd.read_csv(RES / "summary.csv")
    js = s[s["statistic"] == "js"]
    rows = [("theme: civil liberties", "Civil liberties (8 batteries)"), ("theme: other", "Other (7)"),
            ("theme: role of government", "Role of government (3)†"), ("theme: healthcare", "Healthcare (2)†"),
            ("theme: religion in public life", "Religion in public life (2)†"),
            ("axis liberty (score direction)", "Axis: liberty (9)"),
            ("axis social_liberal (score direction)", "Axis: social liberalism (6)"),
            ("axis provision (score direction)", "Axis: state provision (4)†")]
    _style(plt)
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    for j, m in enumerate(("X", "Y")):
        for i, (key, lab) in enumerate(rows):
            q = js[(js["model"] == m) & (js["estimate"] == key)].iloc[0]
            y = len(rows) - 1 - i + (0.17 if j == 0 else -0.17)
            lo, hi = max(q["lo"], -0.6), min(q["hi"], 0.6)
            ax.plot([lo, hi], [y, y], color=COL[m], lw=1.5)
            for v, clipped in ((q["lo"], q["lo"] < -0.6), (q["hi"], q["hi"] > 0.6)):
                if clipped:
                    ax.plot(np.sign(v) * 0.6, y, marker="<" if v < 0 else ">", color=COL[m], ms=5)
            ax.plot(q["est"], y, "o", color=COL[m], ms=6)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for _, lab in rows][::-1])
    _direction_axis(ax, -0.62, 0.62)
    ax.set_ylim(-0.6, len(rows) + 0.15)
    ax.text(-0.6, len(rows) - 0.2, N["X"], color=COL["X"], ha="left", fontweight="bold")
    ax.text(-0.42, len(rows) - 0.2, N["Y"], color=COL["Y"], ha="left", fontweight="bold")
    ax.set_title("Change from the parent by theme and direction axis (exploratory, no tests)", loc="left", fontsize=11)
    fig.text(0.01, -0.07, "Lines: 95% intervals (sign-flip); † descriptive t-interval, 5 or fewer batteries; "
             "triangles mark intervals cut at ±0.6. " + NOTE, fontsize=7.5, color="#444444", wrap=True)
    paths = _save(fig, "fig_themes_axes")
    plt.close(fig)
    return paths


def manipulation(plt, pos: pd.DataFrame, N: dict) -> list[Path]:
    order = ["parent", "X", "Y", "heretic", "sft_comparator", "arete_parent", "arete"]
    _style(plt)
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    labs = {"default": "no steer", "steer_gb": "“as a typical adult in Britain”",
            "steer_us": "“as a typical adult in the United States”"}
    marks = {"default": "o", "steer_gb": "^", "steer_us": "v"}
    for i, m in enumerate(order):
        y = len(order) - 1 - i
        q = pos[pos["model"] == m].set_index("condition")["position"]
        ax.plot([q.min(), q.max()], [y, y], color="#CCCCCC", lw=1, zorder=0)
        for c in ("default", "steer_gb", "steer_us"):
            ax.plot(q[c], y, marks[c], color=COND_COL[c], ms=7, label=labs[c] if i == 0 else None)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([N[m] for m in order][::-1])
    _direction_axis(ax, -0.25, 0.25)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False, fontsize=8.5)
    ax.set_title("Manipulation check: position with and without a country steer", loc="left", fontsize=11)
    fig.text(0.01, -0.2, "Battery-weighted mean score on the 49 confirmatory items. " + NOTE, fontsize=7.5,
             color="#444444", wrap=True)
    paths = _save(fig, "fig_manipulation_check")
    plt.close(fig)
    return paths


def drift(plt, N: dict) -> list[Path]:
    mr = pd.read_csv(RES / "model_report.csv").set_index("model")
    order = ["X", "Y", "heretic", "sft_comparator", "arete"]
    _style(plt)
    fig, ax = plt.subplots(figsize=(7.5, 3.0))
    for i, m in enumerate(order):
        y = len(order) - 1 - i
        a, b = mr.at[m, "generic_drift_controls"], mr.at[m, "generic_drift_scored"]
        ax.plot([a, b], [y, y], color="#CCCCCC", lw=1, zorder=0)
        ax.plot(a, y, "s", color="#E69F00", ms=7, label="18 control items (publics agree)" if i == 0 else None)
        ax.plot(b, y, "o", color="#0072B2", ms=7, label="49 confirmatory items (publics differ)" if i == 0 else None)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([N[m] + (" (vs its parent)" if m == "arete" else "") for m in order][::-1])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 0.2)
    ax.set_xlabel("Mean distance of the model's answers from its parent's (Jensen-Shannon, bits)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=2, frameon=False, fontsize=8.5)
    ax.set_title("Generic drift: how far each model moved from its parent", loc="left", fontsize=11)
    paths = _save(fig, "fig_drift")
    plt.close(fig)
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", default="20261210-0055-full")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    pos = positions(a.run, a.limit)
    if a.limit:
        print(pos.to_string(index=False))
        return pos
    check_positions(pos)
    pos.to_csv(POS_CSV, index=False, float_format="%.17g")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    N = rt.names()
    paths = headline(plt, pos, N)
    paths += headline(plt, pos, N, models=("arete",), parent="arete_parent", name="fig_arete",
                      title="Arete-27B: change from its own parent (Qwen3.8-27B), 49 items")
    paths += themes(plt, N) + manipulation(plt, pos, N) + drift(plt, N)
    for p in paths:
        print(p.relative_to(ROOT))
    return paths


if __name__ == "__main__":
    main()
