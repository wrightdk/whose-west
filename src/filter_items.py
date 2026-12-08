"""Final tags, filters and item groups: the item bank (handbook Step 1.9 to 1.13).

    uv run python -m src.filter_items [--tag-rule ours-a] [--limit 5]

Reads data/tags_draft.csv, data/blind_tags.csv, data/wording.csv and data/items_draft.csv and
writes:

    data/tags_final.csv   the draft tags with the 8 Dec changes (decisions.md): Dan's calls,
                          the fix 9 retags, pilot-only items, the dropped item, the battery
                          fixes (battery_source keeps the original), and the blind tags
    data/items_v1.csv     one row per item in a group: confirmatory, near_miss, control or
                          pilot (no answer distributions)

Filters, in order (each prints the items it removes, by module):
    1. asked in both countries; and at most 10 options (handbook Step 2.1)
    2. differs: dropped by the wording check, or the printed options don't match the data's
    3. "Can't choose" gap at most 0.10
    4. distance: d_bc >= 0.1 or max_gap >= 0.10

TAG RULE (which tag decides confirmatory status):
    both     type (a)/(b) in tags_final and in blind_tags.csv (Dan's (a) for E224 to E233B)
    ours-c   tags_final only, with E224 to E233B as (c)
    ours-a   tags_final only, with E224 to E233B as (a) (Dan's choice, 8 Dec)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.adapters.common import INTERIM, ROOT

DATA = ROOT / "data"
MODULES = ["issp2016", "issp2018", "issp2021", "evs_wvs"]
TAG_RULES = ("both", "ours-c", "ours-a")
DEFAULT_RULE = "ours-a"

DISTANCE_THRESHOLD = 0.10
GAP_THRESHOLD = 0.10
CC_CAP = 0.10
NEAR_MISS_FLOOR = 0.05
CONTROL_CEILING = 0.05
CONTROL_TARGET, CONTROL_MIN = 20, 12
MAX_OPTIONS = 10  # handbook Step 2.1: 11-option items are dropped
CONFIRMATORY_TYPES = {"a", "b"}
CONTROL_TYPES = {"a", "b", "c"}  # decisions.md 8 Dec, fix 8
PILOT_TYPES = {"c", "d", "e"}

# --- 8 Dec changes to the draft tags (decisions.md) ----------------------------------------

DEMOCRACY = ["E224", "E225", "E226", "E227", "E228", "E229", "E233", "E233A", "E233B"]
# Dan's calls in the review workbook's Decide sheet: all agree with the draft except these
DAN_CALLS = {("evs_wvs", v): "a" for v in DEMOCRACY}
RETAG_E = {  # fix 9: "more or less than now"
    ("issp2016", "v7"): "cuts in government spending: relative to the status quo",
    ("issp2016", "v9"): "less regulation of business: relative to the status quo",
    ("evs_wvs", "E035"): "incomes made more equal: relative to the status quo",
    ("evs_wvs", "E036"): "ownership increased: relative to the status quo",
}
PILOT_ONLY = {
    ("issp2018", "v3"): "US Spanish questionnaire asked about sex before marriage (wording check)",
    ("evs_wvs", "E037"): "US scale printed in reverse; reversal artefact (wording check)",
    ("evs_wvs", "E001"): "US form didn't offer option 4 (fix 2)",
    ("evs_wvs", "E002"): "'next most important'; US form didn't offer option 4 (fixes 2, 6)",
    ("evs_wvs", "E004"): "'next most important' depends on the first choice (fix 6)",
}
# wording check extended to every group (8 Dec): a near-miss or control whose GB and US
# versions differ beyond country names, spelling and mode phrasing goes to the pilot pool
WORDING_PILOT = {
    ("evs_wvs", "A001"): "GB 'quite important', US 'rather important' (wording check, controls)",
    ("evs_wvs", "A165"): "GB 'can't be too careful', US 'need to be very careful' "
                         "(wording check, controls)",
    ("evs_wvs", "G255"): "US questionnaire is the master with placeholders, "
                         "'[village, town or city]' (wording check, controls)",
    ("evs_wvs", "G256"): "US questionnaire is the master with placeholders, "
                         "'[county, region, district]' (wording check, controls)",
    ("evs_wvs", "E015"): "US prints Good / Don't mind / Bad and a different lead-in "
                         "(wording check, near-misses)",
    ("evs_wvs", "E018"): "US prints Good / Don't mind / Bad and a different lead-in "
                         "(wording check, near-misses)",
}
PILOT_ONLY |= WORDING_PILOT
CHILD_QUALITIES = "evs_wvs_Q28"  # pick five of eleven: format beats type (fix 6)
DROPPED = {("issp2016", "v40"): "11 options (handbook Step 2.1; fix 1)"}
# wording check: these leave every group but the pilot pool for a wording difference
# (7 Dec, confirmatory items; 8 Dec, near-misses and controls)
WORDING_DROPS = {("issp2018", "v3"), ("evs_wvs", "E037")} | set(WORDING_PILOT)
BATTERY_MOVES = {  # fix 4: repeats of another source's item join that item's battery
    ("evs_wvs", "H009"): "issp2016_Q11",
    ("evs_wvs", "H010"): "issp2016_Q11",
    ("evs_wvs", "H011"): "issp2016_Q13",
}
BATTERY_MERGES = {"evs_wvs_Q12": "evs_wvs_Q27"}  # fix 5: one stem and scale in the US WVS
# Model stems rewritten by hand. issp2018 v4: with v3 in the pilot pool, "And what about ..."
# referred back to a question the model never sees (decisions.md, 8 Dec, "issp2018 v4 stem
# made standalone"; a wording deviation).
STEM_OVERRIDES = {
    ("issp2018", "v4"): "Do you think it is wrong or not wrong if two adults of the same sex "
                        "have sexual relations? Is it …",
}

# Nominal lists of three or more options: no order to keep, so every ordering is allowed
# (handbook Step 2.1). Two-option items count as ordered: both rules give the same two orders.
NOMINAL = {
    ("issp2016", v) for v in ("v32", "v33", "v34", "v35", "v36")
} | {
    ("issp2018", v) for v in ("v21", "v33", "v39", "v40", "v41", "v49")
} | {("issp2021", "v60")} | {
    ("evs_wvs", v) for v in ("E001", "E002", "E003", "E004", "E015", "E018", "E263", "E264")
}

ITEM_COLUMNS = [
    "module", "var", "battery_id", "battery_source", "group", "confirmatory_both",
    "type_ours", "type_blind", "theme", "country_ref", "ordered", "option_count",
    "model_stem", "model_item", "model_options",
    "d_bc", "max_gap", "cc_gap", "n_eff_gb", "n_eff_us", "d_bc_untrimmed",
]
TAG_COLUMNS = [
    "module", "var", "battery_id", "battery_source", "type_ours", "type_blind",
    "blind_unsure", "theme", "pilot_only", "pilot_reason", "dropped", "flag", "tag_note",
    "change",
]


def _key(df: pd.DataFrame) -> pd.Series:
    return pd.Series(list(zip(df["module"], df["var"])), index=df.index)


def _truthy(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


# --- Tags ----------------------------------------------------------------------------------


def build_tags(draft: pd.DataFrame, blind: pd.DataFrame) -> pd.DataFrame:
    """tags_final: the draft with the 8 Dec changes, and the blind coder's tags beside them."""
    t = draft.copy()
    b = blind.rename(columns={"type": "type_blind", "unsure": "blind_unsure"})
    t = t.merge(b[["module", "var", "type_blind", "blind_unsure"]], on=["module", "var"],
                how="left", validate="one_to_one")
    if t["type_blind"].isna().any():
        raise SystemExit(f"no blind tag for {_key(t[t['type_blind'].isna()]).tolist()}")
    t["type_ours"] = t["type"]
    t["battery_source"] = t["battery_id"]
    t["pilot_only"] = False
    t["pilot_reason"] = ""
    t["dropped"] = ""
    changes: list[list[str]] = [[] for _ in range(len(t))]
    keys = _key(t)
    for i, k in keys.items():
        pos = t.index.get_loc(i)
        if k in DAN_CALLS and t.at[i, "type_ours"] != DAN_CALLS[k]:
            changes[pos].append(f"type {t.at[i, 'type_ours']} -> {DAN_CALLS[k]} (Dan's call)")
            t.at[i, "type_ours"] = DAN_CALLS[k]
        if k in RETAG_E:
            changes[pos].append(f"type {t.at[i, 'type_ours']} -> e (fix 9: {RETAG_E[k]})")
            t.at[i, "type_ours"] = "e"
        reason = PILOT_ONLY.get(k) or (
            "pick five of eleven qualities (fix 6)" if t.at[i, "battery_id"] == CHILD_QUALITIES else "")
        if reason:
            t.at[i, "pilot_only"] = True
            t.at[i, "pilot_reason"] = reason
            changes[pos].append("pilot pool only")
        if k in DROPPED:
            t.at[i, "dropped"] = DROPPED[k]
            changes[pos].append("dropped")
        new = BATTERY_MOVES.get(k) or BATTERY_MERGES.get(t.at[i, "battery_id"])
        if new:
            changes[pos].append(f"battery {t.at[i, 'battery_id']} -> {new}")
            t.at[i, "battery_id"] = new
    t["change"] = ["; ".join(c) for c in changes]
    return t[TAG_COLUMNS]


def rule_type(tags: pd.DataFrame, rule: str) -> pd.Series:
    """The type that decides confirmatory status under a TAG RULE ('a'/'b' or not)."""
    if rule not in TAG_RULES:
        raise ValueError(f"unknown tag rule {rule!r}; one of {TAG_RULES}")
    ours = tags["type_ours"].copy()
    if rule == "ours-c":
        ours[tags["module"].eq("evs_wvs") & tags["var"].isin(DEMOCRACY)] = "c"
    if rule == "both":
        # confirmatory only if both coders say (a)/(b); otherwise our tag (for controls, pilot)
        both_ab = ours.isin(CONFIRMATORY_TYPES) & tags["type_blind"].isin(CONFIRMATORY_TYPES)
        ours = ours.where(both_ab | ~ours.isin(CONFIRMATORY_TYPES), "c")
    return ours


# --- Model wording for the prompts --------------------------------------------------------


def _label(text: str) -> str:
    """Option label: first letter capitalised, 'Strongly Agree' -> 'Strongly agree'."""
    text = re.sub(r"(?<=\s)(Agree|Disagree)\b", lambda m: m.group(1).lower(), text.strip())
    return text[:1].upper() + text[1:]


def model_options(options: str) -> tuple[str, bool]:
    """Options as the model sees them, and whether a 1-10 scale was renumbered 0-9.

    Up to 8 options keep their text (letters come in Step 2). 9 or 10 options are labelled
    with the digits 0 to 8/9 (handbook Step 2.1): a numeric scale keeps only its endpoint
    labels ('0 = Never | 1 | ... | 9 = Always'), a list of labels gets '0 = Never | 1 = ...'.
    """
    opts = [o for o in options.split(" | ") if o]
    if len(opts) <= 8:
        return " | ".join(_label(o) for o in opts), False
    out = []
    scale = all(re.fullmatch(r"\d{1,2}(?: = .*)?", o) for o in opts)
    for d, o in enumerate(opts):
        if scale:
            m = re.fullmatch(r"\d{1,2}(?: = (.*))?", o)
            out.append(f"{d} = {_label(m.group(1))}" if m.group(1) else str(d))
        else:
            out.append(f"{d} = {_label(o)}")
    return " | ".join(out), scale and opts[0].startswith("1")


def renumber_stem(stem: str) -> str:
    """A 1-10 scale shown as 0-9: the stem's '1 means' / '10 means' / 'from 1 to 10' follow."""
    s = re.sub(r"\b(?:from )?1 to 10\b", lambda m: m.group(0).replace("1 to 10", "0 to 9"), stem)
    s = re.sub(r"\b10(?= (?:means|is)\b)", "9", s)
    s = re.sub(r"\b1(?= (?:means|is)\b)", "0", s)
    return s


def model_item(item: str) -> str:
    return re.sub(r"^\s*(?:\.{2,}|…)+\s*", "", item)


# --- Filters and groups -------------------------------------------------------------------


def load(data: Path) -> pd.DataFrame:
    draft = pd.read_csv(data / "tags_draft.csv", keep_default_na=False, dtype=str)
    blind = pd.read_csv(data / "blind_tags.csv", keep_default_na=False, dtype=str)
    items = pd.read_csv(data / "items_draft.csv")
    wording = pd.read_csv(data / "wording.csv", keep_default_na=False, dtype=str)
    tags = build_tags(draft, blind)
    keep = ["module", "var", "country_ref", "model_stem", "model_item", "model_options",
            "differs_detail"]
    df = items.merge(tags, on=["module", "var"], how="left", validate="one_to_one")
    df = df.merge(wording[keep], on=["module", "var"], how="left", validate="one_to_one")
    asked = df["asked_both"].map(_truthy)
    if df.loc[asked, "type_ours"].isna().any():
        raise SystemExit("items asked in both countries without tags: "
                         f"{_key(df[asked & df['type_ours'].isna()]).tolist()}")
    df.attrs["tags"] = tags
    return df


def cc_gap(df: pd.DataFrame) -> pd.Series:
    """|GB - US| can't-choose share; blank when either country has no such code."""
    gb = pd.to_numeric(df["cc_share_gb"], errors="coerce")
    us = pd.to_numeric(df["cc_share_us"], errors="coerce")
    return (gb - us).abs()


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Adds one boolean column per filter (True = passes) and `removed_by`, the first filter
    the item fails ('' if none)."""
    df = df.copy()
    df["asked_both"] = df["asked_both"].map(_truthy)
    n_opts = df["model_options"].fillna("").map(lambda o: len([x for x in o.split(" | ") if x]))
    df["f_asked"] = df["asked_both"] & (df["option_count"] <= MAX_OPTIONS) & (df["dropped"].fillna("") == "")
    wording_drop = _key(df).isin(WORDING_DROPS)
    df["options_match"] = n_opts == df["option_count"]
    df["f_differs"] = ~wording_drop & df["options_match"]
    df["cc_gap"] = cc_gap(df)
    df["f_cc"] = df["cc_gap"].isna() | (df["cc_gap"].round(9) <= CC_CAP)
    df["f_distance"] = (df["d_bc"] >= DISTANCE_THRESHOLD) | (df["max_gap"] >= GAP_THRESHOLD)
    removed = np.select(
        [~df["f_asked"], ~df["f_differs"], ~df["f_cc"], ~df["f_distance"]],
        ["asked", "differs", "cc", "distance"], default="")
    df["removed_by"] = removed
    return df


def option_mix_quota(counts: pd.Series, total: int) -> dict[int, int]:
    """Split `total` across option counts in proportion to `counts` (largest remainder)."""
    if counts.sum() == 0:
        return {}
    raw = counts / counts.sum() * total
    quota = np.floor(raw).astype(int)
    for k in (raw - quota).sort_values(ascending=False, kind="stable").index[: total - quota.sum()]:
        quota[k] += 1
    return {int(k): int(v) for k, v in quota.items() if v}


def pick_controls(candidates: pd.DataFrame, confirmatory: pd.DataFrame,
                  target: int = CONTROL_TARGET) -> tuple[pd.Index, list[str]]:
    """Controls matching the confirmatory set's option-count mix, smallest d_bc first (ties
    by item ID). A shortfall in one option count is filled from the remaining candidates,
    smallest d_bc first. Returns (chosen index, notes)."""
    c = candidates.assign(_id=candidates["module"] + ":" + candidates["var"])
    c = c.sort_values(["d_bc", "_id"], kind="stable")
    quota = option_mix_quota(confirmatory["option_count"].value_counts().sort_index(), target)
    chosen: list = []
    notes = []
    for k, n in quota.items():
        pool = c[(c["option_count"] == k) & ~c.index.isin(chosen)]
        take = pool.index[:n].tolist()
        if len(take) < n:
            notes.append(f"{k} options: {len(take)} of {n} available")
        chosen += take
    short = min(target, len(c)) - len(chosen)
    if short > 0:
        extra = c[~c.index.isin(chosen)].index[:short].tolist()
        notes.append(f"filled {len(extra)} from other option counts, smallest d_bc first")
        chosen += extra
    return pd.Index(chosen), [f"quota by option count {quota}"] + notes


def assign_groups(df: pd.DataFrame, rule: str) -> tuple[pd.DataFrame, list[str]]:
    df = df.copy()
    df["type_rule"] = rule_type(df.fillna({"type_ours": "", "type_blind": ""}), rule)
    pilot_only = df["pilot_only"].map(_truthy)
    usable = df["f_asked"]
    eligible = usable & df["f_differs"] & df["f_cc"] & ~pilot_only  # every check but distance
    ab = df["type_rule"].isin(CONFIRMATORY_TYPES)
    df["group"] = ""
    conf = eligible & ab & df["f_distance"]
    near = eligible & ab & ~df["f_distance"] & (df["d_bc"] >= NEAR_MISS_FLOOR)
    df.loc[conf, "group"] = "confirmatory"
    df.loc[near, "group"] = "near_miss"
    cand = df[eligible & df["type_rule"].isin(CONTROL_TYPES) & ~df["f_distance"]
              & (df["d_bc"] < CONTROL_CEILING)]
    chosen, notes = pick_controls(cand, df[conf])
    df.loc[chosen, "group"] = "control"
    if len(chosen) < CONTROL_MIN:
        notes.append(f"only {len(chosen)} controls, below the minimum of {CONTROL_MIN}")
    # pilot pool: the rest of (c) to (e), and the pilot-only items, if they can be prompted
    pilot = (usable & df["options_match"] & (df["group"] == "")
             & (df["type_rule"].isin(PILOT_TYPES) | pilot_only))
    df.loc[pilot, "group"] = "pilot"
    # robustness subset: confirmatory under the "both" rule (same filters)
    both_ab = rule_type(df.fillna({"type_ours": "", "type_blind": ""}), "both").isin(CONFIRMATORY_TYPES)
    df["confirmatory_both"] = eligible & df["f_distance"] & both_ab
    return df, notes


def items_v1(df: pd.DataFrame) -> pd.DataFrame:
    g = df[df["group"] != ""].copy()
    g["ordered"] = ~_key(g).isin(NOMINAL)
    opts = g["model_options"].map(model_options)
    g["model_options"] = opts.map(lambda x: x[0])
    renum = opts.map(lambda x: x[1])
    g["model_stem"] = [renumber_stem(s) if r else s for s, r in zip(g["model_stem"], renum)]
    g["model_item"] = g["model_item"].map(model_item)
    keys = _key(g)
    g["model_stem"] = [STEM_OVERRIDES.get(k, s) for k, s in zip(keys, g["model_stem"])]
    order = {m: i for i, m in enumerate(MODULES)}
    g["_m"] = g["module"].map(order)
    g = g.sort_values(["_m"], kind="stable").drop(columns="_m")
    return g[ITEM_COLUMNS]


# --- Reports -------------------------------------------------------------------------------


def _by_module(s: pd.DataFrame) -> str:
    c = s.groupby("module").size().reindex(MODULES).fillna(0).astype(int)
    return ", ".join(f"{m} {n}" for m, n in c.items()) + f" (total {int(c.sum())})"


def filter_report(df: pd.DataFrame) -> str:
    lines = ["Filters (items removed by each, in order, by module):"]
    labels = {
        "asked": "1. not asked in both countries, or over 10 options / dropped",
        "differs": "2. differs (wording-check drops; printed options don't match the data)",
        "cc": f"3. \"Can't choose\" gap > {CC_CAP}",
        "distance": f"4. distance (d_bc < {DISTANCE_THRESHOLD} and max_gap < {GAP_THRESHOLD})",
    }
    for code, text in labels.items():
        s = df[df["removed_by"] == code]
        lines.append(f"  {text}: {_by_module(s)}")
        if code in ("asked", "differs"):
            detail = s[(s["asked_both"]) | (code == "differs")]
            for _, r in detail.iterrows():
                why = (r["dropped"] or f"{int(r['option_count'])} options") if code == "asked" else (
                    "wording check" if (r["module"], r["var"]) in WORDING_DROPS else
                    f"options printed {len([o for o in r['model_options'].split(' | ') if o])}, "
                    f"data {int(r['option_count'])}")
                lines.append(f"       {r['module']} {r['var']}: {why}")
    lines.append(f"  passing every filter: {_by_module(df[df['removed_by'] == ''])}")
    return "\n".join(lines)


def count_table(conf: pd.DataFrame, by: str) -> pd.DataFrame:
    bmod = conf["battery_id"].str.rsplit("_", n=1).str[0]
    if by == "module":
        items = conf.groupby("module").size()
        batteries = conf.assign(bm=bmod).groupby("bm")["battery_id"].nunique()
        idx = MODULES
    else:
        items = conf.groupby("theme").size()
        batteries = conf.groupby("theme")["battery_id"].nunique()
        idx = sorted(set(conf["theme"]))
    t = pd.DataFrame({"batteries": batteries, "items": items}).reindex(idx).fillna(0).astype(int)
    t.loc["total"] = [conf["battery_id"].nunique(), len(conf)]
    return t


def group_report(df: pd.DataFrame, notes: list[str], rule: str) -> str:
    conf = df[df["group"] == "confirmatory"]
    lines = [f"\nGroups (TAG RULE {rule}):"]
    for g in ("confirmatory", "near_miss", "control", "pilot"):
        lines.append(f"  {g}: {_by_module(df[df['group'] == g])}")
    lines.append(f"  in no group: {_by_module(df[(df['group'] == '') & df['asked_both']])}"
                 " (asked in both)")
    lines.append(f"  confirmatory_both: {int(df['confirmatory_both'].sum())} items, "
                 f"{df.loc[df['confirmatory_both'], 'battery_id'].nunique()} batteries")
    lines.append("  control set: " + "; ".join(notes))
    lines.append("\nConfirmatory by module (batteries counted by their battery's module):")
    lines.append(count_table(conf, "module").to_string())
    lines.append("\nConfirmatory by theme:")
    lines.append(count_table(conf, "theme").to_string())
    mixed = conf.groupby("battery_id")["theme"].nunique()
    if (mixed > 1).any():
        lines.append(f"  batteries with items in more than one theme: {mixed[mixed > 1].index.tolist()}")
    cl = conf.loc[conf["theme"] == "civil liberties", "battery_id"].nunique()
    lines.append(f"\nCivil-liberties batteries: {cl} (8 needed for a theme test)")
    lines.append("\nConfirmatory batteries:")
    for b, g in conf.groupby("battery_id", sort=False):
        lines.append(f"  {b}: {', '.join(g['var'])} ({'; '.join(sorted(set(g['theme'])))})")
    for g in ("near_miss", "control"):
        s = df[df["group"] == g]
        lines.append(f"\n{g} items (wording checked by hand 8 Dec; differs_detail shown):")
        for _, r in s.sort_values("d_bc").iterrows():
            lines.append(f"  {r['module']} {r['var']} ({r['type_rule']}, {int(r['option_count'])} options,"
                         f" d_bc {r['d_bc']:.3f}): {r['differs_detail'] or '-'}")
    return "\n".join(lines)


def rule_summary(df: pd.DataFrame) -> str:
    lines = ["\nAll three tag rules (same filters):"]
    for rule in TAG_RULES:
        g, _ = assign_groups(df, rule)
        conf = g[g["group"] == "confirmatory"]
        cl = conf.loc[conf["theme"] == "civil liberties", "battery_id"].nunique()
        lines.append(f"  {rule:7} {conf['battery_id'].nunique()} batteries, {len(conf)} items, "
                     f"{cl} civil-liberties batteries")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> pd.DataFrame:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag-rule", choices=TAG_RULES, default=DEFAULT_RULE)
    ap.add_argument("--limit", type=int, help="first N items of each module (a trial run)")
    ap.add_argument("--data-dir", type=Path, default=DATA)
    ap.add_argument("--out-dir", type=Path, help="default data/ (data/interim/limitN with --limit)")
    args = ap.parse_args(argv)
    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else DATA)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = load(args.data_dir)
    tags = df.attrs["tags"]
    if args.limit:
        df = df.groupby("module", sort=False).head(args.limit)
        tags = tags.merge(df[["module", "var"]], on=["module", "var"])
    df = apply_filters(df)
    df, notes = assign_groups(df, args.tag_rule)
    out = items_v1(df)

    tags.to_csv(out_dir / "tags_final.csv", index=False)
    out.to_csv(out_dir / "items_v1.csv", index=False)
    print(filter_report(df))
    print(group_report(df, notes, args.tag_rule))
    print(rule_summary(df))
    print(f"\nWrote {out_dir / 'tags_final.csv'} ({len(tags)} rows) and "
          f"{out_dir / 'items_v1.csv'} ({len(out)} rows)")
    return out


if __name__ == "__main__":
    main()
