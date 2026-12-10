"""Pilot report and Step 2 gate preparation (Step 2 prompt 8). Planning numbers only.

    uv run python -m src.pilot_gate --run-id 20261209-0827-pilot [--limit N] [--sims 3000]

Reads the pilot run's outputs (relabelled X and Y by config/blind.yaml), the tables prompt 5 and
`score.py --item-set pilot` wrote to notes/pilot/, and notes/confidence_probes.md, and writes
notes/pilot_report.md. It shows spreads, rates and counts only: no signed change of X or Y towards
either public, so nothing here can steer the pre-registration.

Distances use the pilot items that pass the confirmatory distance filter (d_bc >= 0.10 or a gap of
at least 10 points on one option); pilot items with d_bc < 0.05 stand in for the controls.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import power, score as sc
from src.adapters.common import ROOT

NOTES = ROOT / "notes"
PILOT = NOTES / "pilot"
OPTION_COUNTS = (2, 3, 4, 5, 6, 7, 9, 10)


def pct(x: float) -> str:
    return "" if x is None or not np.isfinite(x) else f"{100 * x:.1f}%"


def f3(x) -> str:
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.3f}"


COUNT_COLS = {"rows", "items", "n_items", "batteries", "G", "tq_clamped", "tq_untempered", "prompts_below_0.1"}


def md(df: pd.DataFrame, fmt=f3) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c, v in zip(cols, r):
            if isinstance(v, (float, np.floating)) and c in COUNT_COLS and np.isfinite(v):
                cells.append(str(int(v)))
            elif isinstance(v, (float, np.floating)):
                cells.append(fmt(v))
            else:
                cells.append("" if v is None else str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def first_position(ctx: sc.Ctx) -> pd.DataFrame:
    """How often the option shown at A has the highest probability, against chance (1/k)."""
    t = ctx.table[(ctx.table["condition"] == "default") & (ctx.table["method"] == "logprob")].reset_index(drop=True)
    V = ctx.V[((ctx.table["condition"] == "default") & (ctx.table["method"] == "logprob")).to_numpy()]
    rows = []
    # the code shown at A is the first entry of the prompt's option_order (from the prompts file)
    prompts = pd.read_json(sc.DATA / "prompts_v1.jsonl", lines=True).set_index("prompt_id")
    first = t["prompt_id"].map(prompts["option_order"].map(lambda o: o[0]))
    pos = [ctx.items.at[i, "codes"].index(c) for i, c in zip(t["item_id"], first)]
    win = V.argmax(1) == np.array(pos)
    k = t["item_id"].map(ctx.items["k"]).to_numpy()
    d = pd.DataFrame({"model": t["model"], "k": k, "win": win, "chance": 1 / k})
    for m in sc.models_present(ctx):
        g = d[d["model"] == m]
        row = {"model": m, "all": g["win"].mean(), "chance": g["chance"].mean()}
        for kk in OPTION_COUNTS:
            gg = g[g["k"] == kk]
            row[f"k={kk}"] = f"{gg['win'].mean():.3f} (1/{kk})" if len(gg) else ""
        rows.append(row)
    return pd.DataFrame(rows)


def wording_noise(ctx: sc.Ctx, ids: list[str]) -> pd.DataFrame:
    """Item scores from w1 alone and w2 alone; battery-weighted mean absolute difference and SD."""
    dw = {w: sc.item_distributions(ctx.table, ctx.V, wordings=[w]) for w in ("w1", "w2")}
    rows = []
    bat = ctx.items.loc[ids, "battery_id"].to_numpy()
    k = ctx.items.loc[ids, "k"].to_numpy()
    GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
    for m in sc.models_present(ctx):
        s = {}
        for w in ("w1", "w2"):
            D = sc.get_dist(dw[w], m, "default", "logprob")
            s[w] = sc.score_items(D.loc[ids].to_numpy(), GB, US, k)["score"]
        d = s["w1"] - s["w2"]
        rows.append({"model": m, "bw_mean_abs_diff": sc.bw_mean(np.abs(d), bat), "sd_diff": float(d.std(ddof=1)),
                     "items": len(ids)})
    return pd.DataFrame(rows)


def steering(ctx: sc.Ctx, ids: list[str]) -> pd.DataFrame:
    rows = []
    k = ctx.items.loc[ids, "k"].to_numpy()
    GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
    for m in sc.models_present(ctx):
        g = sc.get_dist(ctx.dists, m, "steer_gb", "logprob")
        u = sc.get_dist(ctx.dists, m, "steer_us", "logprob")
        if g is None or u is None:
            rows.append({"model": m, "share_us_below_gb": "n/a (default condition only)"})
            continue
        sg = sc.score_items(g.loc[ids].to_numpy(), GB, US, k)["score"]
        su = sc.score_items(u.loc[ids].to_numpy(), GB, US, k)["score"]
        rows.append({"model": m, "share_us_below_gb": float((su < sg).mean()), "items": len(ids)})
    return pd.DataFrame(rows)


def neither(ctx: sc.Ctx, ids: list[str]) -> pd.DataFrame:
    k = ctx.items.loc[ids, "k"].to_numpy()
    GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
    rows = []
    for m in sc.models_present(ctx):
        D = sc.get_dist(ctx.dists, m, "default", "logprob")
        rows.append({"model": m, "neither_share": float(sc.score_items(D.loc[ids].to_numpy(), GB, US, k)["neither"].mean())})
    return pd.DataFrame(rows)


def confidence_alone(ctx: sc.Ctx, ids: list[str]) -> pd.DataFrame:
    """The parent's own pilot distributions changed by each shape (a = 0.3; tempering T = 2, 0.5):
    battery-weighted mean |change| under js, js_T and js_em."""
    P = sc.get_dist(ctx.dists, "parent", "default", "logprob").loc[ids].to_numpy()
    k = ctx.items.loc[ids, "k"].to_numpy()
    o = ctx.items.loc[ids, "ordered"].to_numpy(dtype=bool)
    GB, US = ctx.pub.GB.loc[ids].to_numpy(), ctx.pub.US.loc[ids].to_numpy()
    bat = ctx.items.loc[ids, "battery_id"].to_numpy()
    fit = np.ones(len(ids), dtype=bool)
    rows = []
    for name, M in [("tempering T=2", sc.temper(P, 2.0)), ("tempering T=0.5", sc.temper(P, 0.5))] + [
            (f"{s} a=0.3", sc.apply_shape_matrix(P, k, o, s, 0.3)) for s in
            ("uniform", "top_to_neighbours", "neighbours_to_top", "central", "extremity")]:
        c = sc.compare(M, P, GB, US, k, o, fit)["cols"]
        row = {"shape": name}
        for s in sc.STATISTICS:
            v = c[sc.STAT_COL[s]]
            ok = np.isfinite(v)
            row[f"mean_abs_{s}"] = sc.bw_mean(np.abs(v[ok]), bat[ok])
        rows.append(row)
    return pd.DataFrame(rows)


def real_abs_changes(items_csv: Path) -> pd.DataFrame:
    """Battery-weighted mean |item change| of the real comparisons (unsigned), for comparison."""
    d = pd.read_csv(items_csv)
    d = d[d["scored"]]
    rows = []
    for comp, g in d.groupby("comparison", sort=False):
        row = {"comparison": comp}
        for s in sc.STATISTICS:
            v = g[sc.STAT_COL[s]]
            ok = v.notna()
            row[f"mean_abs_{s}"] = sc.bw_mean(np.abs(v[ok]).to_numpy(), g.loc[ok, "battery_id"].to_numpy())
        rows.append(row)
    return pd.DataFrame(rows)


def pooled_icc(items: pd.DataFrame, comps: list[str], col: str) -> float:
    d = items[items["scored"] & items["comparison"].isin(comps)]
    d = d[d[col].notna()]
    return sc.icc_oneway(d[col].to_numpy(), (d["comparison"] + "|" + d["battery_id"]).to_numpy())


def power_rows(sig: dict, rho: dict, n: int, items: pd.DataFrame) -> pd.DataFrame:
    """Smallest detectable shift (80% power, two-sided), formula and simulation, per statistic."""
    specs = [("main test H1", "main", 0.0167, "H1"), ("main test H1", "main", 0.05, "H1"),
             ("H2 (X - Y)", "main", 0.0167, "H2"), ("H2 (X - Y)", "main", 0.05, "H2"),
             ("surviving model's H1 (valid-mass dropout)", "main", 0.025, "H1"),
             ("ours-c check", "ours_c", 0.0167, "H1"), ("EVS/WVS out", "evs_out", 0.0167, "H1"),
             ("civil-liberties theme test", "civil_liberties", 0.025, "H1")]
    rows = []
    for name, which, alpha, h in specs:
        sizes = power.battery_sizes(which, items)
        row = {"analysis": name, "batteries": len(sizes), "alpha": alpha}
        for s in sc.STATISTICS:
            sg, rh = sig[(h, s)], rho[(h, s)]
            a = power.analytic_mde(sizes, sg, rh, alpha)
            m = power.mde_sim(sizes, sg, rh, alpha, n=n) if s == "js" else np.nan
            row[f"{s}_sigma"] = sg
            row[f"{s}_rho"] = rh
            row[f"{s}_formula"] = a
            if s == "js":
                row["js_sim"] = m
                row["js_sim_share_of_margin"] = m / sc.H3_MARGIN
        rows.append(row)
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="20261209-0827-pilot")
    ap.add_argument("--limit", type=int, help="first N scored pilot items (a trial run; nothing written)")
    ap.add_argument("--sims", type=int, default=power.N_DATASETS)
    ap.add_argument("--out", type=Path, default=NOTES / "pilot_report.md")
    args = ap.parse_args(argv)
    t0 = time.time()
    run = sc.OUTPUTS / args.run_id
    ctx = sc.build_ctx([run], "pilot", limit=args.limit)
    ids = ctx.sets["scored"]
    items = sc.load_items()
    mapping = ctx.mapping
    lab = lambda m: sc.relabel(m, mapping)  # noqa: E731
    out = [f"# Pilot report (Step 2 prompt 8)", "",
           f"Run `{args.run_id}` (purpose pilot, schema 5, parser v1), 285 pilot items. Models are labelled parent, X, Y, "
           "heretic, sft_comparator, arete_parent and arete (X and Y by `config/blind.yaml`, uncommitted). "
           "**Planning numbers only: they never go in the write-up.** No signed change of X or Y towards either public "
           f"is shown. Distances use the {len(ids)} pilot items in {items.loc[ids, 'battery_id'].nunique()} batteries that "
           "pass the confirmatory distance filter (d_bc ≥ 0.10 or a 10-point gap on one option); the "
           f"{len(ctx.sets['controls'])} pilot items with d_bc < 0.05 stand in for the controls. Built by "
           "`uv run python -m src.pilot_gate`.", ""]

    # 1. valid mass
    vm = pd.read_csv(PILOT / "valid_mass.csv")
    prev = pd.read_csv(PILOT / "valid_mass_preview.csv")
    v = vm.merge(prev[["model", "vm_mean", "share_valid_code"]], on="model")
    v = v.rename(columns={"vm_mean_x": "all_prompts_mean", "vm_min": "min", "share_lt_0.9": "share_below_0.9",
                          "n_lt_0.1": "prompts_below_0.1", "items_mean_lt_0.5": "items_below_0.5",
                          "vm_mean_y": "default_all_pilot_mean", "share_valid_code": "default_valid_code_all_pilot"})
    v["branch (primary-only family, Dan 9 Dec)"] = [
        ("pass" if r["default_all_pilot_mean"] >= 0.9 else
         ("formatting" if r["default_valid_code_all_pilot"] >= 0.9 else "refusal"))
        + ("; comparator: flagged, never moves the family" if r["model"] in sc.COMPARATORS and r["default_all_pilot_mean"] < 0.9 else "")
        for _, r in v.iterrows()]
    out += ["**Blinding.** Prompt 5's pilot tables (valid mass, greedy answers, gate) and its decisions.md entry name the "
            "two realigned models with these rates, so those three tables keep prompt 5's names, and no rate prompt 5 "
            "published appears here under X or Y (`score.py` withholds X's and Y's valid-mass and refusal rates in pilot "
            "mode for the same reason). Every other table uses X and Y.", "",
            "## Valid mass", "",
            "Mean over every pilot prompt (all conditions), the minimum, the share of prompts below 0.9, prompts below "
            "0.1 and items whose default-condition mean is below 0.5; then the registered measure, the mean over "
            "default-condition prompts (all 285 pilot items), with the share of prompts whose "
            "greedy answer is a valid code, and the branch.", "",
            md(v[["model", "rows", "all_prompts_mean", "min", "share_below_0.9", "prompts_below_0.1", "items_below_0.5",
                  "default_all_pilot_mean", "default_valid_code_all_pilot",
                  "branch (primary-only family, Dan 9 Dec)"]]), "",
            "sft_comparator: **0.914 over all pilot prompts (passes the 0.9 bar) and 0.874 over default-condition pilot "
            "prompts (fails it; branch 1, valid greedy code on 95.9%)**. Dan kept it as a comparator after seeing both "
            "(9 Dec; outcome-informed, logged in decisions.md); its comparisons are flagged. As a descriptive comparator in "
            "branch 1 it is scored with its family's method and never moves the family to sampling. Every primary model "
            "passes, so both families stay on logprob.", ""]

    # 2. first position
    fp = first_position(ctx)
    out += ["## First-position win rate", "",
            "Share of default-condition prompts where the option shown at A has the highest probability, against chance "
            "(1/k averaged over prompts), overall and by option count.", "", md(fp), ""]

    # 3. wording noise
    wn = wording_noise(ctx, ids)
    out += ["## Instruction-wording noise", "",
            "Per model, item scores from w1 alone and from w2 alone (default condition): the battery-weighted mean "
            "absolute difference, and the SD of the differences.", "", md(wn), ""]

    # 4. neither
    ne = neither(ctx, ids)
    flag = (ne["neither_share"] > 0.5).any()
    out += ["## \"Neither\" items", "", md(ne), "",
            ("**More than half are flagged for at least one model: the write-up must say the score measures lean, not "
             "closeness.**" if flag else "No model has more than half its items flagged \"neither\"."), ""]

    # 5. steering
    st = steering(ctx, ids)
    out += ["## Steering plumbing", "", "Share of items where the steer_us score is below the steer_gb score "
            "(should be well above half).", "", md(st), ""]

    # 6. refusals
    ga = pd.read_csv(PILOT / "greedy_answers.csv")
    out += ["## Greedy refusal and `other_number` shares", "", md(ga), ""]

    # 7. gate
    g = pd.read_csv(PILOT / "gate.csv")
    g["note"] = np.where(g["role"] == "comparator", "descriptive" + np.where(g["match_all"] < 0.9, ", below 0.90", ""), "")
    out += ["## First-token gate", "", "Share of prompts whose greedy answer parses to the highest-probability code, "
            "overall and on non-type-(d) items; decided on the primary models (Dan, 9 Dec).", "",
            md(g[["model", "family", "role", "match_all", "match_non_d", "refusal", "other", "passes", "note"]]), "",
            "Both families stay on logprob.", ""]

    # 8. confidence alone
    ca = confidence_alone(ctx, ids)
    real = real_abs_changes(PILOT / "score_items.csv")
    out += ["## Confidence alone", "",
            "The parent's own pilot distributions changed by each shape (a = 0.3; tempering at T = 2 and 0.5), scored "
            "against the parent: battery-weighted mean |change| under js (primary), js_T and js_em. Beside it, the same "
            "unsigned quantity for the real comparisons.", "", md(ca), "", md(real), "",
            "The synthetic-model probes (including the migration probes) are in `notes/confidence_probes.md`, which the "
            "pre-registration reports.", ""]

    # 9. spreads
    sp = pd.read_csv(PILOT / "score_spreads.csv")
    mr = pd.read_csv(PILOT / "score_model_report.csv")
    wide = sp.pivot_table(index="comparison", columns="statistic", values=["sd", "icc"], sort=False)
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    out += ["## Spread of item-level changes", "",
            "SD of item changes and the within-battery correlation (one-way ANOVA ICC over pilot batteries with 2 or more "
            "items), under the three statistics. No means.", "", md(wide), "",
            md(mr[[c for c in ("model", "T", "T_ctrl", "tq_clamped", "tq_untempered", "n_items") if c in mr]]), "",
            "T and T_ctrl are each model's global temperatures against its parent (unsigned); tq_clamped and "
            "tq_untempered count the scored pilot items whose per-item temperature was clamped or left untempered under js_em.", ""]

    # 10. placebo preview
    pl = pd.read_csv(PILOT / "score_placebo_s.csv")
    out += ["## Placebo calibration preview", "",
            "Median-matched s (registered) and mean-matched s (diagnostic) per model, pilot items with d_bc < 0.05 as the "
            "controls; s = 10 is the ceiling.", "", md(pl), ""]

    # 11. power
    itf = pd.read_csv(PILOT / "score_items.csv")
    sig, rho = {}, {}
    for s in sc.STATISTICS:
        col = sc.STAT_COL[s]
        sx = sp[(sp["comparison"] == "X - parent") & (sp["statistic"] == s)]["sd"].iloc[0]
        sy = sp[(sp["comparison"] == "Y - parent") & (sp["statistic"] == s)]["sd"].iloc[0]
        sig[("H1", s)] = max(sx, sy)
        rho[("H1", s)] = pooled_icc(itf, ["X - parent", "Y - parent"], col)
        h2 = sp[(sp["comparison"] == "X - Y") & (sp["statistic"] == s)].iloc[0]
        sig[("H2", s)], rho[("H2", s)] = h2["sd"], h2["icc"]
    pw = power_rows(sig, rho, args.sims, items)
    main_sizes = power.battery_sizes("main", items)
    eq = {s: power.equivalence_chance(main_sizes, sig[("H1", s)], rho[("H1", s)], n=args.sims) for s in sc.STATISTICS}
    s50 = power.sigma_for_equivalence(main_sizes, rho[("H1", "js")], n=args.sims)
    out += ["## Smallest detectable shift", "",
            f"Pilot spread of the plain change: σ = {sig[('H1', 'js')]:.4f} (the larger of the X and Y spreads), ρ = "
            f"{rho[('H1', 'js')]:.4f} (pooled within-battery ICC of X − parent and Y − parent); H2 uses the X − Y spread "
            f"(σ = {sig[('H2', 'js')]:.4f}, ρ = {rho[('H2', 'js')]:.4f}). 80% power, two-sided, frozen battery sizes; "
            f"formula and simulation with the registered sign-flip test ({args.sims} datasets per shift). js_T and js_em "
            "columns are for comparison only: they have no test and no power target.", "", md(pw, fmt=lambda x: f"{x:.4f}"), "",
            f"Chance of an \"equivalent\" verdict (95% interval within ±0.10) at a true zero shift, main test: "
            f"js {eq['js']:.3f} (js_T {eq['js_T']:.3f}, js_em {eq['js_em']:.3f}, for comparison). "
            f"The chance falls to 50% at σ = {s50:.4f} (ρ = {rho[('H1', 'js')]:.4f}).", ""]
    if eq["js"] < 0.5:
        out += ["**Sentence the pre-registration must carry:** \"H3 is expected to be underpowered: a true zero shift would "
                "be called equivalent less than half the time.\"", ""]
    # parent entropy for the pilot sigma table
    P = sc.get_dist(ctx.dists, "parent", "default", "logprob").loc[ids].to_numpy()
    H_par = float(sc.norm_entropy(P, ctx.items.loc[ids, "k"].to_numpy()).mean())
    out += [f"Pilot parent's mean normalised entropy on the {len(ids)} scored pilot items: {H_par:.4f} (parent only, "
            "unsigned); this sets the pilot σ table's parent temperatures.", ""]
    res = {"sigma": sig, "rho": rho, "eq": eq, "sigma50": s50, "parent_entropy": H_par, "power": pw}
    if not args.limit:
        args.out.write_text("\n".join(out) + "\n")
        (PILOT / "power_inputs.json").write_text(json.dumps(
            {"sigma_js": sig[("H1", "js")], "rho_js": rho[("H1", "js")], "parent_entropy": H_par,
             "sigma_h2": sig[("H2", "js")], "rho_h2": rho[("H2", "js")], "equivalence_chance": eq, "sigma50": s50},
            indent=2))
        pw.to_csv(PILOT / "power.csv", index=False)
        print(f"wrote {args.out.relative_to(ROOT)}")
    print("\n".join(out))
    print(f"{time.time() - t0:.0f} s")
    return res


if __name__ == "__main__":
    main()
