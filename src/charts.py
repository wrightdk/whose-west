"""Step 5 charts (handbook Step 5 item 4) into figures/, as PNG and SVG.

    uv run --with matplotlib python -m src.charts [--run 20261210-0055-full] [--limit N]

Every estimate and interval comes from the frozen scorer's results files (summary.csv,
robustness.csv, model_report.csv). Model positions (battery-weighted mean score of a model
on the 49 confirmatory items, per condition) are not in those files, so they are computed here
with the scorer's own functions (build_ctx, score_items, bw_mean) from the run's outputs and
written to results/chart_positions.csv; the default-condition positions reproduce items.csv.
Descriptive only. matplotlib is not a project dependency: run with `uv run --with matplotlib`.

--limit N scores only the first N items (a trial: positions printed, nothing written).

Changes after Neon's red team (12 Dec): positions are also computed on the 43 entropy-matched
(3+ option) items and the 53 ours-c items (column `item_set`), so each headline marker is drawn
from the parent's position on its own item set (N7); the parent dot is labelled as no change (N8);
the distance to the nearer public is the battery-weighted mean over items of the distance to that
item's nearer public (N5, descriptive, not registered); fig_themes_axes notes the battery range of
every G <= 5 estimate and the real ends of clipped intervals (N11); steered markers are offset so
none hides another (N15). Arete-27B's change from its parent under each steer, which the frozen
scorer doesn't compute, is estimated here with the scorer's own functions and written to
results/arete_steered.csv (N15).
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
ARETE_STEER_CSV = RES / "arete_steered.csv"
# Okabe-Ito (colour-blind safe)
COL = {"X": "#0072B2", "Y": "#D55E00", "arete": "#009E73", "heretic": "#7F7F7F", "sft_comparator": "#7F7F7F",
       "parent": "#000000", "arete_parent": "#000000"}
COND_COL = {"default": "#000000", "steer_gb": "#CC79A7", "steer_us": "#56B4E9"}
UNIFORM_COL = "#999999"
NOTE = "Score: −1 = the US public's answers, +1 = the British public's (ISSP 2016–21, EVS/WVS 2017–22, Pew 2015)."


def item_sets_for_positions(ctx) -> dict[str, list[str]]:
    """confirmatory (49), js_em (the scored items with 3 or more options), ours_c (53)."""
    ids = ctx.sets["scored"]
    return {"confirmatory": ids,
            "js_em": [i for i in ids if ctx.items.at[i, "k"] >= 3],
            "ours_c": list(ctx.sets["ours_c"])}


def positions(run: str, limit: int | None = None, ctx=None) -> pd.DataFrame:
    ctx = ctx or sc.build_ctx([sc.OUTPUTS / run], "confirmatory", limit=limit)
    rows = []
    for item_set, ids in item_sets_for_positions(ctx).items():
        if not ids:
            continue
        k = ctx.items.loc[ids, "k"].to_numpy()
        b = ctx.items.loc[ids, "battery_id"].to_numpy()
        GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
        for (m, cond, meth), d in sorted(ctx.dists.items()):
            if cond not in ("default", "steer_gb", "steer_us") or not set(ids) <= set(d.index):
                continue
            if item_set != "confirmatory" and cond != "default":
                continue
            s = sc.score_items(d.loc[ids].to_numpy(), GB, US, k)["score"]
            rows.append({"model": m, "condition": cond, "method": meth, "item_set": item_set,
                         "position": sc.bw_mean(s, b), "n_items": len(ids)})
    return pd.DataFrame(rows)


def arete_steered(ctx) -> pd.DataFrame:
    """Arete-27B minus its parent under each steer, on the 49 items (descriptive; outside the
    frozen scorer's output, which skips Arete here). Same functions and test-id pattern as the
    scorer's steered rows (`H4__steer_gb`)."""
    ids = ctx.sets["scored"]
    rows = []
    for cond in ("steer_gb", "steer_us"):
        C = sc.make_comparison(ctx, "arete", "arete_parent", ids, controls=[], cond=cond)
        sub = sc.scored_rows(C.items)
        e = sc.estimate(sub["D_js"].to_numpy(), sub["battery_id"].to_numpy(), test_id=sc.tid(f"H4__{cond}", "js"),
                        seed=ctx.seed, test=False)
        rows.append({"model": "arete", "comparison": f"arete - arete_parent ({cond})", "condition": cond, **e})
    return pd.DataFrame(rows)


def nearer_distance(comparison: str, side: str = "M") -> float:
    """Battery-weighted mean over the 49 items of d(model, nearer public) / d(GB, US), the nearer
    public chosen per item (descriptive, not registered)."""
    it = pd.read_csv(RES / "items.csv")
    x = it[(it["comparison"] == comparison) & it["scored"]]
    near = np.minimum(x[f"sd_gb_{side}"], x[f"sd_us_{side}"]).to_numpy()
    return sc.bw_mean(near, x["battery_id"].to_numpy())


def _pos(pos: pd.DataFrame, model: str, item_set: str = "confirmatory", condition: str = "default") -> float:
    q = pos[(pos["model"] == model) & (pos["condition"] == condition) & (pos["item_set"] == item_set)]
    return float(q["position"].iloc[0])


def check_positions(pos: pd.DataFrame) -> None:
    """The default positions must reproduce the battery-weighted means of items.csv."""
    it = pd.read_csv(RES / "items.csv")
    x = it[(it["comparison"] == "X - parent") & it["scored"]]
    pos = pos[pos["item_set"] == "confirmatory"]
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
    p0 = _pos(pos, parent)
    p_em = _pos(pos, parent, "js_em")
    p_oc = _pos(pos, parent, "ours_c")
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
        # entropy-matched change, drawn from the parent's position on the same 3+ option items
        ax.plot(p_em, y - 0.28, "|", color=COL[parent], ms=7)
        ax.plot(p_em + em["est"], y - 0.28, "o", mfc="white", mec=c, mew=1.5, ms=7)
        ax.plot([p_em + em["lo"], p_em + em["hi"]], [y - 0.28, y - 0.28], color=c, lw=1, alpha=0.7)
        ax.text(p_em + em["hi"] + 0.01, y - 0.28, f"entropy-matched, {int(em['n_items'])} items with 3+ options",
                va="center", fontsize=8, color=c)
        if est == "H1":
            oc = rob[(rob["check"] == "ours-c tag rule") & (rob["test"] == f"H1_{m}") & (rob["statistic"] == "js")]
            if len(oc):
                o = oc.iloc[0]
                ax.plot(p_oc, y + 0.28, "|", color=COL[parent], ms=7)
                ax.plot(p_oc + o["est"], y + 0.28, "D", mfc="white", mec=c, mew=1.2, ms=5)
                ax.text(max(p_oc, p_oc + o["est"]) + 0.012, y + 0.28,
                        f"ours-c tag rule ({int(o['G'])} batteries, {int(o['n_items'])} items)", va="center", fontsize=8, color=c)
        near = nearer_distance(f"{m} - {parent}")
        near_p = nearer_distance(f"{m} - {parent}", side="P")
        ax.text(lo_x + 0.005, y + 0.62,
                f"{N[m]}: {rt.f(r['est'], sign=True)} (95% CI {rt.f(r['lo'])} to {rt.f(r['hi'])})",
                fontsize=9.5, fontweight="bold", color=c, va="bottom")
        ax.text(lo_x + 0.005, y + 0.45,
                f"mean distance to each item's nearer public {near:.2f} gaps (parent {near_p:.2f}); "
                f"overall confidence T = {mr.at[m, 'T']:.2f}",
                fontsize=8, color="#444444", va="bottom")
    ax.axvline(uni, color=UNIFORM_COL, ls="--", lw=1)
    ax.text(uni + 0.005, -0.62, "uniform answer", color=UNIFORM_COL, fontsize=8, va="bottom")
    ax.text(p0, -0.62, f"{N[parent]} (no change)", color="#000000", fontsize=8, ha="center", va="bottom")
    _direction_axis(ax, lo_x, hi_x)
    ax.set_yticks([])
    ax.set_ylim(-0.7, 1.4 * (len(models) - 1) + 0.95)
    ax.set_title(title, loc="left", fontsize=11)
    fig.text(0.01, -0.13 if len(models) > 1 else -0.30, NOTE + " Arrow: from the parent's position (dot, no change) to the model's; band: "
             "95% interval for the change (unadjusted), drawn around the parent's position. The grey line at 0 is "
             "equal distance from the two publics, not 'no change'. Hollow markers are changes on their own item sets, "
             "each drawn from the parent's position on those items (small tick). Distance to the nearer public: "
             "battery-weighted mean over items of d(model, that item's nearer public) / d(GB, US), descriptive.",
             fontsize=7.5, color="#444444", wrap=True)
    paths = _save(fig, name)
    plt.close(fig)
    return paths


def small_g_note(js: pd.DataFrame, rows: list[tuple[str, str]], N: dict, cut: float = 0.6) -> str:
    """Battery range of every G <= 5 estimate and the real ends of intervals cut at ±cut."""
    rng, clip = [], []
    for key, lab in rows:
        for m in ("X", "Y"):
            q = js[(js["model"] == m) & (js["estimate"] == key)].iloc[0]
            name = f"{N[m]}, {lab.rstrip('†')}"
            if q["G"] <= 5:
                rng.append(f"{name} {rt.f(q['battery_min'], sign=True)} to {rt.f(q['battery_max'], sign=True)}")
            if q["lo"] < -cut or q["hi"] > cut:
                clip.append(f"{name} {rt.f(q['lo'])} to {rt.f(q['hi'])}")
    out = []
    if rng:
        out.append("Battery range (smallest to largest battery mean change) where G ≤ 5: " + "; ".join(rng) + ".")
    if clip:
        out.append("Clipped intervals, real ends: " + "; ".join(clip) + ".")
    return " ".join(out)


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
    fig, ax = plt.subplots(figsize=(7.5, 5.6))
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
    fig.text(0.01, -0.17, "Lines: 95% intervals (sign-flip); † descriptive t-interval, 5 or fewer batteries; "
             "triangles mark intervals cut at ±0.6. " + small_g_note(js, rows, N) + " " + NOTE,
             fontsize=7.5, color="#444444", wrap=True)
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
    dy = {"default": 0.0, "steer_gb": 0.18, "steer_us": -0.18}   # offset so no marker hides another
    pos = pos[pos["item_set"] == "confirmatory"]
    for i, m in enumerate(order):
        y = len(order) - 1 - i
        q = pos[pos["model"] == m].set_index("condition")["position"]
        ax.plot([q.min(), q.max()], [y, y], color="#CCCCCC", lw=1, zorder=0)
        for c in ("default", "steer_gb", "steer_us"):
            ax.plot(q[c], y + dy[c], marks[c], color=COND_COL[c], ms=7, label=labs[c] if i == 0 else None)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([N[m] for m in order][::-1])
    _direction_axis(ax, -0.25, 0.25)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, frameon=False, fontsize=8.5)
    ax.set_title("Manipulation check: position with and without a country steer", loc="left", fontsize=11)
    fig.text(0.01, -0.2, "Battery-weighted mean score on the 49 confirmatory items; no intervals (positions, not changes). "
             "Steered markers are offset vertically. " + NOTE, fontsize=7.5,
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
    ctx = sc.build_ctx([sc.OUTPUTS / a.run], "confirmatory", limit=a.limit)
    pos = positions(a.run, a.limit, ctx=ctx)
    if a.limit:
        print(pos.to_string(index=False))
        return pos
    check_positions(pos)
    pos.to_csv(POS_CSV, index=False, float_format="%.17g")
    arete_steered(ctx).to_csv(ARETE_STEER_CSV, index=False, float_format="%.17g")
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
