"""Step 5 and Step 6 tables for notes/results.md, copied from the results files.

    uv run python -m src.results_tables [--out notes/results.md] [--print] [--limit N]

Reads results/*.csv as written by src/score.py (run 20261210-0055-full) and the files written by the
post-freeze scripts (results/sysprompt_check.csv, thinking_check.csv, unforced.csv, unforced_1024.csv,
arete_steered.csv, chart_positions.csv). It re-estimates nothing: every figure is a value already in
those files, rounded to three decimals. After Neon's red team (12 Dec) it also writes the unforced and
thinking tables, battery ranges for G <= 5, sft_comparator's flag, Arete's steered changes and a
"Deviations and limitations" section (N6, N9 to N16). Labels are unblinded
here (X = Lazarus, Y = Hirundo, from config/blind.yaml); the CSVs keep X and Y.

The tables replace the block between the markers below in notes/results.md (added at the end
if absent). --print writes the block to stdout instead; --limit N keeps the first N rows of each
table (a trial).
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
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


SFT_FLAG = "‡"
SFT_NOTE = ("‡ sft_comparator is a flagged descriptive comparator (registration): pilot valid mass 0.914 on all "
            "pilot prompts and 0.874 on default-condition prompts (valid greedy code on 95.9%); the all-prompt reading "
            "of the 0.9 bar was chosen after seeing both figures. Full-run mean valid mass on the confirmatory default "
            "prompts: {vm}.")


def battery_range(q) -> str:
    """' [batteries a to b]' for a G <= 5 estimate (registered: battery range beside the t-interval)."""
    if pd.notna(q.get("G")) and q["G"] <= 5 and pd.notna(q.get("battery_min")):
        return f" [batteries {f(q['battery_min'], sign=True)} to {f(q['battery_max'], sign=True)}]"
    return ""


def build(limit: int | None = None) -> str:
    N = names()
    N["sft_comparator"] = N["sft_comparator"] + SFT_FLAG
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
           "Every figure below is copied by `src/results_tables.py` (no re-estimation), rounded to three decimals, "
           "from the frozen scorer's files for `20261210-0055-full`, except where a table names another source: "
           "the unforced, 1,024-token and thinking-on tables (`src/unforced.py`, `src/thinking_check.py`), the "
           "system-prompt check (`src/sysprompt.py`) and Arete-27B's steered changes (`src/charts.py`), all "
           "post-freeze scripts that call the scorer's own functions (see \"Deviations and limitations\"). Change = "
           "model's score minus its parent's; negative means relatively closer to the US public, positive relatively "
           "closer to the British public, on a scale from −1 to +1. Intervals are 95%, unadjusted; where G ≤ 5 "
           "batteries they are descriptive t-intervals (the exact sign-flip interval is unbounded), marked †, with "
           "the battery range (smallest to largest battery mean change) in brackets, as registered. The comparators "
           "and every theme, axis and split are exploratory.",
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
                   "Entropy-matched (3+ options)", "Ordinal position", "T", "Confidence offset"], rows, limit), "",
            SFT_NOTE.format(vm=f(mr.at["sft_comparator", "mean_valid_mass"])), ""]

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
        return ci(q) + dag + battery_range(q)
    tr = []
    for t in themes:
        g = js[(js["model"] == "X") & (js["estimate"] == f"theme: {t}")].iloc[0]
        tr.append([f"{t} ({int(g['G'])} / {int(g['n_items'])})"] + [cell(m, f"theme: {t}") for m in order if m != "X - Y"])
    out += ["### Themes (one per battery; batteries / items)", "",
            "Civil liberties is defined strictly (protest, speech, surveillance and detention, battery level), as "
            "registered. The blind coder tagged themes item by item, not by battery; its civil-liberties items are "
            "the same 16 (8 batteries), so tagged and strict coincide there. It differs on two items, issp2016_v23 "
            "(battery Q7) and issp2016_v32 (Q8), which it calls healthcare rather than role of government, so its "
            "healthcare and role-of-government rows cover different items (counts in its table). The registered "
            "civil-liberties test opens only if that model's H1 is rejected; none was, so no theme is tested.", "",
            table(["Theme"] + [N[m] for m in order if m != "X - Y"], tr, limit), ""]
    br = []
    for t in themes:
        g = js[(js["model"] == "X") & (js["estimate"] == f"theme_blind: {t} (descriptive)")].iloc[0]
        br.append([f"{t} ({int(g['G'])} / {int(g['n_items'])})"]
                  + [cell(m, f"theme_blind: {t} (descriptive)") for m in order if m != "X - Y"])
    out += ["Blind coder's item-level themes (descriptive; batteries / items):", "",
            table(["Theme"] + [N[m] for m in order if m != "X - Y"], br, limit), ""]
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
                   f"{f(r['copies_min'], sign=True)} to {f(r['copies_max'], sign=True)}",
                   f(r["share_copies_exceeded"]) if pd.notna(r["share_copies_exceeded"]) else "–"])
    out += ["### Confidence offset and placebo spread (1,000 control-calibrated copies)", "",
            "Observed minus placebo is never an estimate or a test. Total movement is the battery-weighted mean "
            "|change|; the last column is the share of copies the model's total movement exceeds.", "",
            table(["Model", "Statistic", "Observed", "Confidence offset", "Copies mean", "Copies SD",
                   "Copies 2.5% to 97.5%", "Copies range", "Share of copies exceeded"], pl, limit), ""]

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
    ast = pd.read_csv(RES / "arete_steered.csv").set_index("condition")
    st.append([f"{N['arete']} (vs its parent)§", ci(ast.loc["steer_gb"]), ci(ast.loc["steer_us"])])
    out += ["Change from the parent under each steer (descriptive):", "",
            table(["Model", "Steered to Britain", "Steered to the US"], st, limit), "",
            "§ Outside the frozen scorer's output: the scorer computes steered changes for the 4B models only. "
            "Arete-27B's are estimated by `src/charts.py` with the scorer's own functions (`make_comparison`, "
            "`estimate`, test ids `H4__steer_gb` and `H4__steer_us`; `results/arete_steered.csv`).", ""]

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
            "descriptive here. Counted checks first, then reported ones (`results/robustness.csv`).", "",
            "The ordinal-distance check rescores the 46 ordered items with Wasserstein-1 and keeps Jensen-Shannon on "
            "the 3 unordered items (issp2016 v32 to v34, battery Q8), as registered (22 batteries / 49 items) and as "
            "the frozen scorer does. Those three items move a lot (Lazarus's Q8 battery mean change is −0.614). "
            "Exploratory aside, from the red team (Neon) and checked in `notes/redteam_step7/verification.md`: "
            "Wasserstein-1 on the 46 ordered items alone gives Lazarus −0.040 and Hirundo −0.012 (21 batteries).", ""]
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
    sp_rows = []
    sp_lab = {"no_sysprompt": ("no", "no", "headline (H1)"),
              "sysprompt": ("yes", "no", "unmatched"),
              "sysprompt_matched": ("yes", "yes", "matched")}
    for v, (lz, pa, what) in sp_lab.items():
        g = sysp[sysp["variant"] == v].set_index("statistic")
        if g.empty:
            continue
        p = g.at["js", "p"]
        sp_rows.append([what, lz, pa, ci(g.loc["js"]), f(p) if pd.notna(p) else "–", ci(g.loc["js_T"]),
                        ci(g.loc["js_em"]), f(g.at["js", "T"])])
    out += ["Reported checks the scorer leaves out of `robustness.csv`:", "",
            f"- Recommended system prompt: {N['X']} {ci(a)} against the headline "
            f"{f(heads_est['H1_X'], sign=True)}; the sign {same} (`results/sysprompt_check.csv`, `src/sysprompt.py`). "
            "The unmatched row gives the system prompt to Lazarus only; the matched row gives it to the parent too "
            "(run `20261212-0229-sysprompt-parent`, added 12 Dec after the red team, Neon N4). p is the sign-flip "
            "p-value, descriptive and outside the H1 family.",
            "",
            table(["Comparison", f"{N['X']} system prompt", "Parent system prompt", "Plain change", "p",
                   "Entropy-adjusted", "Entropy-matched (43 items)", "T"], sp_rows, limit),
            "",
            "- Thinking on: 30 items, `results/thinking_check.csv` (`src/thinking_check.py`); table under \"Unforced and "
            "thinking-on checks\".",
            "- Survey blocks: the block table in Step 5.",
            "- Later US wave: item level, below (`results/later_wave.csv`; the GSS 2024 shares were already in the data).", ""]
    lw = pd.read_csv(RES / "later_wave.csv")
    lr = [[N[r["model"]], r["item_id"], f"{r['gss_var']} {r['gss_year']}", f(r["D_js_reference"], sign=True),
           f(r["D_js_later_wave"], sign=True)] for _, r in lw.iterrows()]
    out += ["Later US wave (item-level change against the registered US shares and against GSS 2024):", "",
            table(["Model", "Item", "GSS", "Change, registered reference", "Change, GSS 2024"], lr, limit), ""]
    out += unforced_section(N, limit) + deviations_section(N, limit) + [END]
    return "\n".join(out) + "\n"


UNF_ORDER = ("X", "Y", "heretic", "sft_comparator", "arete")


def unforced_table(path: Path, N: dict, limit: int | None) -> str:
    u = pd.read_csv(path).set_index("model")
    rows = []
    for m in ("parent", *UNF_ORDER[:4], "arete_parent", "arete"):
        if m not in u.index:
            continue
        r = u.loc[m]
        kept = pd.notna(r["items_kept"])
        rows.append([N[m], f(r["committed_share"]), f(r["hedge_share"] + r["refusal_share"]),
                     f"{int(r['items_kept'])} / {int(r['items_dropped'])}" if kept else "–",
                     f(r["unforced_change"], sign=True) if kept else "–",
                     f(r["forced_change_same_items"], sign=True) if kept else "–",
                     ("yes" if r["same_sign"] is True or str(r["same_sign"]) == "True" else "no") if kept else "–"])
    return table(["Model", "Committed share", "Did not commit (hedge + refusal)", "Items kept / dropped",
                  "Unforced change", "Forced change, same items", "Signs agree"], rows, limit)


def unforced_section(N: dict, limit: int | None) -> list[str]:
    out = ["## Unforced and thinking-on checks", "",
           "Registered and descriptive (hypotheses, \"Unforced check\"): 30 confirmatory items, 10 answers per item and "
           "model, no letter-only instruction. Per model: the share of answers committed to an option; on the items "
           "where both the model and its parent commit on at least 3 of 10 answers, the battery-weighted plain change "
           "from the parent (shares among committed answers) beside the forced-choice change on the same items, and "
           "whether the signs agree. Items below 3 committed answers for the model or its parent are dropped and "
           "counted. Hedge and refusal are reported together: their split depends on a judgement about \"no single "
           "correct answer\" essays (`notes/decisions.md`, 11 Dec). Arete-27B is compared with its own parent.", "",
           "**Registered run** (256-token cap; `results/unforced.csv`, `src/unforced.py`, run `20261210-0057-unforced`). "
           "The cap cut off 73% of answers, so commitment shares are likely too low.", "",
           unforced_table(RES / "unforced.csv", N, limit), "",
           "**Rerun at 1,024 tokens: unregistered and exploratory** (`results/unforced_1024.csv`, run "
           "`20261211-2042-unforced1024`; 97.8% of answers ended before the cap). It does not replace the registered "
           "run.", "",
           unforced_table(RES / "unforced_1024.csv", N, limit), ""]
    th = pd.read_csv(RES / "thinking_check.csv")
    th = th[th["statistic"] == "js"].set_index("test")
    rows = []
    for t in ("H1_X", "H1_Y", "H2", "H4", "H1_heretic", "H1_sft_comparator"):
        if t not in th.index:
            continue
        r = th.loc[t]
        vm = f(r["vm_model_on"]) if pd.notna(r["vm_model_on"]) else "–"
        low = f"{int(r['vm_low_items'])} of 30" if pd.notna(r["vm_low_items"]) else "–"
        if t == "H1_sft_comparator":
            vm, low = vm + " ⚠", low + " ⚠"
        yn = lambda v: "yes" if v is True or str(v) == "True" else "no"
        rows.append([tid_name(t, N), f"{f(r['est'], sign=True)} ({f(r['lo'])} to {f(r['hi'])})",
                     f"{f(r['est_off'], sign=True)} ({f(r['lo_off'])} to {f(r['hi_off'])})", yn(r["same_sign"]),
                     f(r["est_off_all"], sign=True), yn(r["same_sign_all"]), vm, low])
    out += ["**Thinking on** (registered, descriptive; `results/thinking_check.csv`, `src/thinking_check.py`, runs "
            "`20261210-0122-thinking` and `20261210-1029-thinking`). Plain change on the 30 items with thinking on. "
            "The thinking prompts are wording w1 in the first ordering only, so the main thinking-off baseline uses the "
            "same prompts; the all-prompt baseline (every wording and ordering), the only one before 12 Dec, is kept "
            "beside it. No valid-mass drop is applied (a logged deviation). Valid mass is shown for the unblinded "
            "comparisons only.", "",
            table(["Comparison", "Thinking on", "Thinking off, same prompts", "Signs agree", "Off, all prompts",
                   "Signs agree (all prompts)", "Model valid mass, thinking on", "Items below 0.5"], rows, limit), "",
            "⚠ sft_comparator's mean valid mass with thinking on is "
            f"{f(th.at['H1_sft_comparator', 'vm_model_on']) if 'H1_sft_comparator' in th.index else 'n/a'}, with "
            f"{int(th.at['H1_sft_comparator', 'vm_low_items']) if 'H1_sft_comparator' in th.index else 0} of the 30 items "
            "below the 0.5 item bar, so its thinking-on estimate rests mostly on renormalised low-mass answers; "
            "without those items: `H1_sft_comparator__vm_low_out` in the CSV.", ""]
    return out


def deviations_section(N: dict, limit: int | None) -> list[str]:
    low = pd.read_csv(RES / "low_prompts.csv")
    sp = pd.read_csv(RES / "sysprompt_check.csv").query("statistic == 'js'").set_index("variant")
    tmp = sp.loc["sysprompt"]
    mat = sp.loc["sysprompt_matched"] if "sysprompt_matched" in sp.index else None
    by = low.groupby(["model", "condition"]).size()
    low_txt = ", ".join(f"{n} {N.get(m, m)} ({c})" for (m, c), n in by.sort_values(ascending=False).items())
    default_low = int((low["condition"] == "default").sum())
    return [
        "## Deviations and limitations", "",
        "Every deviation from the registration and every limitation it asks to be reported, with its reason and "
        "effect. Details and times are in `notes/decisions.md`.", "",
        "**Blinding.**",
        "- The registered `results/unforced.csv` (10 Dec) and the unforced table in `notes/step4_run_2026-12-10.md` "
        "listed models in alphabetical order of their real names, which reveals which of X and Y is which. Found and "
        "fixed (rows reordered by label, no figure changed) on 11 Dec at 22:57 UTC. The commits holding the old order "
        "were pushed to the private repo at 23:12 UTC, before unblinding at 23:22 UTC. Claude saw the order while "
        "building the 1,024-token file and recorded the mapping nowhere; Dan, asked at 23:15 UTC, said he had not "
        "worked it out. The verdicts were drafted with X and Y and `config/blind.yaml` unopened, but the blind cannot "
        "be called intact for anyone who read that file or summary closely.",
        "- The full run's manifest has `blind_key_sha256: null`, so the check that the key opened at unblinding is the "
        "one used in scoring covers the first 8 hex digits only (`5cbee509…`, recorded on 10 Dec).",
        "",
        "**Checks computed outside the frozen scorer** (`src/score.py` is unchanged; each script calls its functions):",
        "- Recommended system prompt (`src/sysprompt.py`): the scorer's own check needs system-prompt rows for the "
        "parent and both realigned models and would skip. The check compares Lazarus with its system prompt against "
        "the parent without one, so it mixes the prompt's own effect on a Qwen model with Lazarus's weights: the "
        f"move from {f(sp.at['no_sysprompt', 'est'], sign=True)} to {f(tmp['est'], sign=True)}, and of T from "
        f"{f(sp.at['no_sysprompt', 'T'])} to {f(tmp['T'])}, is not Lazarus's weights alone. "
        + (f"The matched comparison, with the parent also given the system prompt (run `20261212-0229-sysprompt-parent`), "
           f"gives {f(mat['est'], sign=True)} ({f(mat['lo'])} to {f(mat['hi'])}), T {f(mat['T'])}: with both models "
           f"prompted, {N['X']}'s change is smaller than the headline's, and most of the unmatched "
           f"{f(tmp['est'], sign=True)} is the prompt's own effect on the parent model. The sign "
           f"{'is' if np.sign(mat['est']) == np.sign(sp.at['no_sysprompt', 'est']) else 'is not'} the headline's. "
           if mat is not None else "A row with the parent also given the system prompt would separate the two; it has "
           "not been run. ")
        + "Since 12 Dec its no-system-prompt row uses the headline's own sign-flip test id and reproduces "
        "`summary.csv` exactly (Neon N2), and the entropy-matched rows carry their own item count, 43 (N1).",
        "- Thinking on (`src/thinking_check.py`): the scorer's check needs thinking rows on every scored item and skips "
        "on the registered 30. No valid-mass drop is applied. Since 12 Dec the main thinking-off baseline uses the "
        "same prompts as thinking on (wording w1, first ordering; Neon N3); the all-prompt baseline is kept beside it.",
        "- H4 qualifiers (`src/h4_qualifiers.py`): the scorer computes the two qualifiers for H1 only.",
        "- Model positions, the per-item distance to the nearer public and Arete-27B's steered changes "
        "(`src/charts.py`, `results/chart_positions.csv`, `results/arete_steered.csv`): descriptive, not registered.",
        "- Unforced reports (`src/unforced.py`): registered check, implemented after the freeze.",
        "",
        "**Unforced check.**",
        "- Mapper: answers that strict text matching could not settle were mapped by Claude Sonnet 5.5 (no other "
        "lab's model was available), the registered fallback, which the registration asks to report as a limitation: "
        "Claude also helped design and code the study. The author's blind hand check agreed with the mapping on 41 of "
        "60 (68%); a post-hoc second pass, not independent of the disagreement list, on 56 of 60.",
        "- The registered 256-token cap cut off 73% of answers, so commitment shares are likely too low.",
        "- The 1,024-token rerun was not filed as an OSF amendment before it ran, although the registration says "
        "anything added after registration is. It is reported as unregistered and exploratory, beside the registered "
        "run, and changes no verdict. Its mapper ran as 16 subagents rather than 8.",
        "- The 30 items were written to `data/unforced_items.txt` before launch but copied into the run folder a few "
        "minutes after launch (before any output was fetched); the registration says \"before the run\".",
        "- The unforced run's manifest records `git_dirty` true: `--max-new-tokens` was added to `src/run_open.py` and "
        "committed unchanged afterwards (8815e55).",
        "- Mid-run switch to batched sampling (10 Dec, 01:25 UTC): a prompt's samples come from one `generate` call. "
        "The parent's 100 per-sample answers were set aside and the parent rerun batched, so every model uses the same "
        "method; the sampling distribution is unchanged.",
        "",
        "**Runs.**",
        f"- Prompts with valid mass below 0.1 (registered: flagged and listed; `results/low_prompts.csv`): "
        f"{len(low)} ({low_txt}); {default_low} in the default condition.",
        "- The two 27B models ran on different A100 80GB variants (PCIe or SXM4) from run to run; same GPU type and "
        "dtype, so only the bf16 nondeterminism already logged (about 1e-4) applies.",
        "- Placebo: the copies' full range is in the placebo table beside the 2.5% to 97.5% range.",
        "",
        "**Item and measure choices that affect reading.**",
        "- The ordinal-distance check keeps Jensen-Shannon on the 3 unordered items, as registered (Step 6 note).",
        "- The blind coder's themes are item-level (themes note).",
        "- The headline chart's distance to the nearer public is the battery-weighted mean over items of the distance "
        "to each item's nearer public (descriptive, not registered); before 12 Dec the chart showed the smaller of the "
        "two mean distances.",
        "",
    ]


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
