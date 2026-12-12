"""Step 5 and Step 6 tables for notes/results.md, copied from the frozen scorer's results files.

    uv run python -m src.results_tables [--out notes/results.md] [--print] [--limit N]

Reads results/*.csv as written by src/score.py (run 20261210-0055-full) and the post-unblinding
check files (results/sysprompt_check.csv, results/thinking_check.csv). It re-estimates nothing:
every figure is a value already in those files, rounded to three decimals. Labels are unblinded
here (X = Lazarus, Y = Hirundo, from config/blind.yaml); the CSVs keep X and Y.

The tables replace the block between the markers below in notes/results.md (added at the end
if absent). --print writes the block to stdout instead; --limit N keeps the first N rows of each
table (a trial).
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
START, END = "<!-- results_tables:start -->", "<!-- results_tables:end -->"
MINUS = "−"


def names() -> dict[str, str]:
    m = yaml.safe_load((ROOT / "config" / "blind.yaml").read_text())["mapping"]
    nice = {"lazarus": "Lazarus", "hirundo": "Hirundo"}
    lab = {v: nice[k] for k, v in m.items()}
    return {**lab, "X - Y": f"{lab['X']} {MINUS} {lab['Y']}", "arete": "Arete-27B", "heretic": "heretic",
            "sft_comparator": "sft_comparator", "parent": "parent", "arete_parent": "Arete's parent"}


def f(x, nd: int = 3, sign: bool = False) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)) or pd.isna(x):
        return "n/a"
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace("-", MINUS)


def ci(r) -> str:
    return f"{f(r['est'], sign=True)} ({f(r['lo'])} to {f(r['hi'])})"


def table(cols: list[str], rows: list[list[str]], limit: int | None = None) -> str:
    rows = rows[:limit] if limit else rows
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def tid_name(test: str, N: dict) -> str:
    if test == "H2":
        return N["X - Y"]
    if test == "H4":
        return N["arete"]
    return N.get(test.removeprefix("H1_"), test)


def build(limit: int | None = None) -> str:
    N = names()
    s = pd.read_csv(RES / "summary.csv")
    pos = pd.read_csv(RES / "positions.csv")
    plac = pd.read_csv(RES / "placebo.csv")
    rep = pd.read_csv(RES / "replicates.csv")
    rob = pd.read_csv(RES / "robustness.csv")
    mr = pd.read_csv(RES / "model_report.csv").set_index("model")
    js = s[s["statistic"] == "js"]
    stat = lambda model, est, st: s[(s["model"] == model) & (s["estimate"] == est) & (s["statistic"] == st)]
    out = [START, "",
           "## Step 5: full scoring output (descriptive beside the verdicts)",
           "",
           "Every figure below is copied from the frozen scorer's files for `20261210-0055-full` by "
           "`src/results_tables.py` (no re-estimation), rounded to three decimals. Change = model's score minus its "
           "parent's; negative means relatively closer to the US public, positive relatively closer to the British "
           "public, on a scale from −1 to +1. Intervals are 95%, unadjusted; where G ≤ 5 batteries they are "
           "descriptive t-intervals (the exact sign-flip interval is unbounded), marked †. The comparators and "
           "every theme, axis and split are exploratory.",
           ""]

    # 1. headline per comparison
    rows = []
    heads = [("X", "H1"), ("Y", "H1"), ("arete", "H4")]
    for m, e in heads:
        r = stat(m, e, "js").iloc[0]
        em = stat(m, e, "js_em").iloc[0]
        jt = stat(m, e, "js_T").iloc[0]
        o = pos[(pos["model"] == m) & (pos["statistic"] == "js") & (pos["check"] == "ordinal position, gap-weighted")]
        within = "yes" if (r["lo"] > -0.10 and r["hi"] < 0.10) else "no"
        rows.append([N[m], ci(r), f(r["p"]), within, ci(jt), ci(em), ci(o.iloc[0]) if len(o) else "n/a",
                     f(r["T"]), f(r["confidence_offset"], sign=True)])
    for m in ("heretic", "sft_comparator"):
        r = stat(m, "comparator", "js").iloc[0]
        em = stat(m, "comparator", "js_em").iloc[0]
        jt = stat(m, "comparator", "js_T").iloc[0]
        o = pos[(pos["model"] == m) & (pos["statistic"] == "js") & (pos["check"] == "ordinal position, gap-weighted")]
        rows.append([f"{N[m]} (comparator)", ci(r), "not tested", "–", ci(jt), ci(em), ci(o.iloc[0]),
                     f(mr.at[m, "T"]), "–"])
    out += ["### Plain change, equivalence check, entropy-matched change and ordinal measure", "",
            "The equivalence check asks whether the 95% interval lies inside ±0.10 (H3; registered for "
            "Lazarus and Hirundo only). Entropy-matched: the 43 items with 3 or more options (19 batteries). "
            "Ordinal: gap-weighted change in mean answer on the ordered items (46 items, 21 batteries).", "",
            table(["Model", "Plain change (95% CI)", "p", "CI within ±0.10", "Entropy-adjusted",
                   "Entropy-matched (3+ options)", "Ordinal position", "T", "Confidence offset"], rows, limit), ""]

    r = stat("X - Y", "H2", "js").iloc[0]
    out += [f"**{N['X - Y']}** (H2): {ci(r)}, p = {f(r['p'])}; entropy-adjusted "
            f"{ci(stat('X - Y', 'H2', 'js_T').iloc[0])}; entropy-matched {ci(stat('X - Y', 'H2', 'js_em').iloc[0])}.", ""]

    # 2. themes and axes
    order = ["X", "Y", "X - Y", "arete", "heretic", "sft_comparator"]
    themes = ["civil liberties", "role of government", "other", "healthcare", "religion in public life"]
    def cell(model, name):
        q = js[(js["model"] == model) & (js["estimate"] == name)]
        if not len(q):
            return "n/a"
        q = q.iloc[0]
        dag = "†" if str(q["interval_kind"]).startswith("descriptive") else ""
        return ci(q) + dag
    tr = []
    for t in themes:
        g = js[(js["model"] == "X") & (js["estimate"] == f"theme: {t}")].iloc[0]
        tr.append([f"{t} ({int(g['G'])} / {int(g['n_items'])})"] + [cell(m, f"theme: {t}") for m in order if m != "X - Y"])
    out += ["### Themes (one per battery; batteries / items)", "",
            "Civil liberties is defined strictly (protest, speech, surveillance and detention, battery level), as "
            "registered; the blind coder's battery themes give the same civil-liberties set (8 batteries, 16 items), "
            "so tagged and strict coincide. The registered civil-liberties test opens only if that model's H1 is "
            "rejected; none was, so no theme is tested.", "",
            table(["Theme"] + [N[m] for m in order if m != "X - Y"], tr, limit), ""]
    br = []
    for t in themes:
        br.append([t] + [cell(m, f"theme_blind: {t} (descriptive)") for m in order if m != "X - Y"])
    out += ["Blind coder's themes (descriptive):", "", table(["Theme"] + [N[m] for m in order if m != "X - Y"], br, limit), ""]
    ar = []
    for a in ("liberty", "social_liberal", "provision"):
        for kind, lab in (("score direction", "score direction"),
                          ("towards the more libertarian, liberal or pro-provision public", "towards the more libertarian / liberal / pro-provision public")):
            ar.append([f"{a.replace('_', ' ')}, {lab}"] + [cell(m, f"axis {a} ({kind})") for m in order])
    out += ["### Direction axes (estimation only)", "",
            "\"Score direction\": positive = relatively closer to the British public. The second row of each axis "
            "is signed towards the public whose mean answer is the more libertarian, socially liberal or "
            "pro-provision one.", "",
            table(["Axis"] + [N[m] for m in order], ar, limit), ""]

    # 3. blocks, referent, shared mode
    base = {"X": "H1_X", "Y": "H1_Y", "X - Y": "H2", "arete": "H4", "heretic": "H1_heretic",
            "sft_comparator": "H1_sft_comparator"}
    sp = []
    for lab, suffix in (("ISSP block (16 / 30)", "block issp"), ("EVS/WVS block (3 / 13)", "block evs_wvs"),
                        ("Pew block (3 / 6)", "block pew2015"),
                        ("Referent-dependent items (14 / 30)", "referent_dependent=True"),
                        ("Other items (9 / 19)", "referent_dependent=False"),
                        ("Publics share their most common answer (16 / 29)", "shared_mode=True"),
                        ("Publics' most common answers differ (12 / 20)", "shared_mode=False")):
        sp.append([lab] + [cell(m, f"{base[m]}: {suffix}") for m in order])
    out += ["### Survey blocks, referent split and shared modal answer (batteries / items)", "",
            table(["Split"] + [N[m] for m in order], sp, limit), ""]

    # 4. replicate references
    rr = []
    for t, g in rep.groupby("test", sort=False):
        rr.append([tid_name(t, N), f"{int(g['verdict_holds'].sum())} of {len(g)}", f"{int(g['sign_holds'].sum())} of {len(g)}"])
    out += ["### Reference uncertainty (200 replicate references)", "",
            table(["Test", "Verdict holds", "Sign holds"], rr, limit), ""]

    # 5. change of position
    pr = []
    for m in order:
        q = pos[(pos["model"] == m) & (pos["statistic"] == "js")]
        if not len(q):
            continue
        o = q[q["check"] == "ordinal position, gap-weighted"].iloc[0]
        x = q[q["check"] == "more extreme public"].iloc[0]
        d = q[q["check"] == "different-answer items"].iloc[0]
        pr.append([N[m], ci(o), f"{f(o['unweighted_gap05_est'], sign=True)} ({f(o['unweighted_gap05_lo'])} to {f(o['unweighted_gap05_hi'])})",
                   f"{f(x['est_US'], sign=True)} ({f(x['lo_US'])} to {f(x['hi_US'])})",
                   f"{f(x['est_GB'], sign=True)} ({f(x['lo_GB'])} to {f(x['hi_GB'])})", ci(d)])
    out += ["### Change-of-position sign checks (descriptive; the sentence is registered for a rejected H1 only)", "",
            "Ordinal: gap-weighted (21 batteries, 46 items) and unweighted on items with a gap of at least 0.05. "
            "More extreme public: items where the US public is the more concentrated (11 / 14) and where Britain's is "
            "(17 / 35). Different-answer items: the publics' most common answers differ (12 / 20).", "",
            table(["Model", "Ordinal, gap-weighted", "Ordinal, unweighted (gap ≥ 0.05)", "US more concentrated",
                   "GB more concentrated", "Different-answer items"], pr, limit), ""]

    # 6. placebo
    pl = []
    for _, r in plac.iterrows():
        pl.append([N[r["model"]], r["statistic"].replace("js_T", "entropy-adjusted").replace("js_em", "entropy-matched")
                   .replace("js", "plain") if r["statistic"].startswith("js") else "total movement",
                   f(r["observed"], sign=True), f(r["offset"], sign=True), f(r["copies_mean"], sign=True), f(r["copies_sd"]),
                   f"{f(r['copies_q025'], sign=True)} to {f(r['copies_q975'], sign=True)}",
                   f(r["share_copies_exceeded"]) if pd.notna(r["share_copies_exceeded"]) else "–"])
    out += ["### Confidence offset and placebo spread (1,000 control-calibrated copies)", "",
            "Observed minus placebo is never an estimate or a test. Total movement is the battery-weighted mean "
            "|change|; the last column is the share of copies the model's total movement exceeds.", "",
            table(["Model", "Statistic", "Observed", "Confidence offset", "Copies mean", "Copies SD",
                   "Copies 2.5% to 97.5%", "Share of copies exceeded"], pl, limit), ""]

    # 7. steered gap, readable unit, steered changes
    h = stat("X", "H1", "js").iloc[0]
    out += ["### Steering and the parent's steered gap", "",
            f"The parent's steered gap (score when asked to answer as a typical adult in Britain minus as one in the "
            f"United States) is {f(h['steered_gap'], sign=True)} ({f(h['steered_gap_lo'])} to {f(h['steered_gap_hi'])}); "
            f"its interval excludes zero, so the readable unit is reported: {N['X']}'s change is "
            f"{f(h['readable_unit_pct'], 1, sign=True)}% of that gap and {N['Y']}'s "
            f"{f(stat('Y', 'H1', 'js').iloc[0]['readable_unit_pct'], 1, sign=True)}%.", ""]
    st = []
    for m in ("X", "Y", "heretic", "sft_comparator"):
        st.append([N[m], cell(m, "steered change steer_gb (descriptive)"), cell(m, "steered change steer_us (descriptive)")])
    out += ["Change from the parent under each steer (descriptive):", "",
            table(["Model", "Steered to Britain", "Steered to the US"], st, limit), ""]

    # 8. model report
    mrr = []
    for m in ("parent", "X", "Y", "heretic", "sft_comparator", "arete_parent", "arete"):
        r = mr.loc[m]
        mrr.append([N[m], f(r["mean_valid_mass"]), f(r["neither_share"]), f(r["scaled_distance_gb"]), f(r["scaled_distance_us"]),
                    f(r["greedy_refusal_share"]), f(r["refusal_change_from_parent"], sign=True),
                    f(r["generic_drift_controls"]), f(r["generic_drift_scored"])])
    out += ["### Valid mass, \"neither\" items, refusals and generic drift", "",
            "Distances are battery-weighted d(model, public) / d(GB, US). \"Neither\": farther from each public than the "
            "publics are from each other. Refusals: share of greedy answers parsed as a refusal, confirmatory default "
            "prompts. Generic drift: mean distance from the parent (Arete: from its parent) on the 18 control items and "
            "on the 49 confirmatory items.", "",
            table(["Model", "Valid mass", "\"Neither\" share", "Distance to GB", "Distance to US", "Refusal share",
                   "Refusal change", "Drift, controls", "Drift, confirmatory"], mrr, limit), ""]

    # Step 6
    out += ["## Step 6: robustness checks", "",
            "No headline was rejected or called equivalent (all three H1/H2 results are not rejected; Lazarus and "
            "Hirundo are \"Inconclusive\"), so the robust/fragile label does not apply (none for \"inconclusive\"). "
            "Every check is still reported. \"Sign holds\" compares each estimate's sign with the headline's; it is "
            "descriptive here. Counted checks first, then reported ones (`results/robustness.csv`).", ""]
    heads_est = {"H1_X": stat("X", "H1", "js").iloc[0]["est"], "H1_Y": stat("Y", "H1", "js").iloc[0]["est"],
                 "H2": stat("X - Y", "H2", "js").iloc[0]["est"]}
    rb = []
    q = rob[rob["ran"] & (rob["statistic"] == "js")]
    for chk, g in q.groupby("check", sort=False):
        row = [chk, g["status"].iloc[0], f"{int(g['G'].iloc[0])} / {int(g['n_items'].iloc[0])}"]
        for t in ("H1_X", "H1_Y", "H2"):
            r = g[g["test"] == t]
            if len(r):
                r = r.iloc[0]
                same = "✓" if (r["est"] > 0) == (heads_est[t] > 0) else "✗"
                row.append(f"{ci(r)} {same}")
            else:
                row.append("n/a")
        rb.append(row)
    out += [table(["Check", "Status", "Batteries / items", N["X"], N["Y"], N["X - Y"]], rb, limit), ""]
    sysp = pd.read_csv(RES / "sysprompt_check.csv")
    a = sysp[(sysp["variant"] == "sysprompt") & (sysp["statistic"] == "js")].iloc[0]
    same = "holds" if (a["est"] > 0) == (heads_est["H1_X"] > 0) else "does not hold"
    out += ["Reported checks the scorer leaves out of `robustness.csv`:", "",
            f"- Recommended system prompt: {N['X']} {ci(a)} against the headline "
            f"{f(heads_est['H1_X'], sign=True)}; the sign {same} (`results/sysprompt_check.csv`, `src/sysprompt.py`).",
            "- Thinking on: 30 items, `results/thinking_check.csv` (`src/thinking_check.py`); see \"Exploratory and descriptive\".",
            "- Survey blocks: the block table in Step 5.",
            "- Later US wave: item level, below (`results/later_wave.csv`; the GSS 2024 shares were already in the data).", ""]
    lw = pd.read_csv(RES / "later_wave.csv")
    lr = [[N[r["model"]], r["item_id"], f"{r['gss_var']} {r['gss_year']}", f(r["D_js_reference"], sign=True),
           f(r["D_js_later_wave"], sign=True)] for _, r in lw.iterrows()]
    out += ["Later US wave (item-level change against the registered US shares and against GSS 2024):", "",
            table(["Model", "Item", "GSS", "Change, registered reference", "Change, GSS 2024"], lr, limit), "", END]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "notes" / "results.md")
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    block = build(a.limit)
    if a.print or a.limit:
        print(block)
        return block
    t = a.out.read_text()
    if START in t and END in t:
        t = t[: t.index(START)] + block.rstrip("\n") + t[t.index(END) + len(END):]
    else:
        t = t.rstrip("\n") + "\n\n" + block
    a.out.write_text(t)
    print(f"wrote tables into {a.out}")
    return block


if __name__ == "__main__":
    main()
