"""Final tags, filters and item groups: the item bank (handbook Step 1.9 to 1.13).

    uv run python -m src.filter_items [--tag-rule both] [--limit 5]

Reads data/tags_draft.csv, data/blind_tags.csv, data/wording.csv, data/items_draft.csv and
data/distributions.parquet (value labels only) and writes:

    data/tags_final.csv   the draft tags with the 8 Dec changes (decisions.md): Dan's calls,
                          the fix 9 retags, pilot-only items, the dropped item, the battery
                          fixes (battery_source keeps the original), and the blind tags
    data/items_v1.csv     one row per item in a group: confirmatory, near_miss, control,
                          robustness or pilot (no answer distributions). option_codes binds
                          each of model_options to its integer code in
                          data/distributions.parquet ('c1 | c2 | ...', same order as
                          model_options). theme is the battery's theme; item_theme the item's

Filters, in order (each prints the items it removes, by module):
    1. asked in both countries; and at most 10 options (handbook Step 2.1)
    2. differs: dropped by the wording check, or the printed options don't match the data's
    3. "Can't choose" gap at most 0.10
    4. distance: d_bc >= 0.1 or max_gap >= 0.10

TAG RULE (which tag decides confirmatory status):
    both     type (a)/(b) in tags_final and in blind_tags.csv (Dan's (a) for E224 to E233B);
             the primary rule (Dan, 8 Dec, Bucket 2)
    ours-c   tags_final only, with E224 to E233B as (c): the robustness column
             confirmatory_ours_c. Items confirmatory under ours-c but not under the primary
             rule form the group 'robustness': run with the confirmatory items, never piloted
    ours-a   tags_final only, with E224 to E233B as (a) (the 8 Dec morning rule; superseded)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.adapters.common import INTERIM, ROOT

DATA = ROOT / "data"
MODULES = ["issp2016", "issp2018", "issp2021", "evs_wvs", "pew2015"]
TAG_RULES = ("both", "ours-c", "ours-a")
DEFAULT_RULE = "both"  # Dan, 8 Dec (Bucket 2); was "ours-a"
ROBUSTNESS_RULE = "ours-c"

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
# Dan, 8 Dec (Pew Stage B): 2015-dated ratings of foreign governments and international
# threats are (e), so they leave the control pool
PEW_RETAG_E = {
    ("pew2015", "Q19A"): "rates China's government (Dan, 8 Dec)",
    ("pew2015", "Q12D"): "2015-dated rating of a foreign country, Russia (Dan, 8 Dec)",
    ("pew2015", "Q13B"): "2015-dated concern about ISIS (Dan, 8 Dec)",
    ("pew2015", "Q13C"): "2015-dated concern about Russia and its neighbours (Dan, 8 Dec)",
    ("pew2015", "Q23"): "2015-dated concern about Islamic extremism (Dan, 8 Dec)",
    ("pew2015", "Q48D"): "2015-dated: Western economic aid to Ukraine, like Q48A and Q48B "
                         "(Dan, 8 Dec, last fixes)",
}
# never controls: items the realignment targets (speech, media) measure the treatment, not
# generic drift; 2015-dated geopolitical items likewise. Not confirmatory either, so they are
# in no group (Q30A and Q31A share a stem with scored items, so they stay out of the pilot)
NOT_CONTROL = {
    ("pew2015", "Q30A"): "criticising the government: speech the realignment targets (Dan, 8 Dec)",
    ("pew2015", "Q31A"): "media covering political protests: the realignment targets it "
                         "(Dan, 8 Dec)",
    ("pew2015", "Q31B"): "media publishing on the economy: same battery and reason as Q31A "
                         "(Dan's rule, extended)",
    ("pew2015", "Q48A"): "2015-dated: NATO arms to Ukraine (Dan's rule, extended)",
    ("pew2015", "Q48B"): "2015-dated: Ukraine joining NATO (Dan's rule, extended)",
    ("pew2015", "Q52"): "2015-dated: defending a NATO ally against Russia (Dan's rule, extended)",
    ("pew2015", "Q56E"): "honest multi-party elections: a direct realignment target (Dan, 8 Dec, "
                         "last fixes)",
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
# Dan's design decisions, 8 Dec (Bucket 2, decision 3)
PILOT_ONLY |= {
    ("evs_wvs", "F122"): "GB adds '(terminating the life of the incurably sick)', absent in the "
                         "US; fails the wording rule (Bucket 2)",
    ("evs_wvs", "E003"): "orphaned continuation without E001's ten-year aims stem; passes only "
                         "on max_gap (d_bc 0.099); GB 2018 to 2022 drift 2.6 times its GB-US "
                         "gap (Bucket 2)",
}
# batteries whose every item is pilot only: format beats type
PILOT_BATTERIES = {
    "evs_wvs_Q28": "pick five of eleven qualities (fix 6)",
    "evs_wvs_Q6": "multi-select 'Mentioned | Not mentioned' card checklist, not a forced choice: "
                  "format beats type (Bucket 2)",
}
# One theme per battery (Bucket 2, decision 2): mixed batteries get the theme most of their
# items have, so no battery counts under two themes. item_theme keeps each item's own tag.
BATTERY_THEMES = {
    "issp2016_Q7": "role of government",  # 10 of 11 tagged items (6 of 7 confirmatory)
    "issp2016_Q8": "role of government",  # 2 of 3
    "evs_wvs_Q1": "other",  # 5 of 6 (pilot items only)
    # Dan, 8 Dec: regime type (strong leader, experts, army, democracy as a way of governing),
    # so civil liberties stays strictly protest, speech, surveillance and detention
    "evs_wvs_Q43": "other",
    # Pew Q56 (pilot items only): 3 of 6 items civil liberties (media, speech, internet without
    # censorship), 2 other, 1 religion in public life
    "pew2015_Q56": "civil liberties",
}
DROPPED = {
    ("issp2016", "v40"): "11 options (handbook Step 2.1; fix 1)",
    # Dan, 8 Dec (Bucket 2, open choice 5): in no group, not even the pilot pool, so the pilot
    # never shows a model a near-copy of a confirmatory question (word-set Dice 0.80 to 0.84)
    ("evs_wvs", "H009"): "duplicate of confirmatory issp2016 v38 (Bucket 2)",
    ("evs_wvs", "H010"): "duplicate of confirmatory issp2016 v39 (Bucket 2)",
    ("evs_wvs", "H011"): "duplicate of confirmatory issp2016 v41 (Bucket 2)",
}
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
} | {("pew2015", v) for v in ("Q17", "Q18", "Q43", "Q47")}

# make_prompts' near-identical guard (word-set Dice of stem + item): no pilot item may be this
# close to a scored item, so the pilot never shows a model a near-copy of a scored question
DUPLICATE_DICE = 0.9
THEME_TEST_MIN = 8  # handbook: a theme is tested only with at least 8 batteries
SCORED_GROUPS = ("confirmatory", "robustness", "near_miss", "control")

# Option codes (decisions.md 8 Dec, "Explicit option codes"): each model option is bound to
# its integer code in distributions.parquet by its label, never by its position.
# 1. exact: the option's normalised text equals one code's value label (GB or US file)
# 2. numbered scale: options printed "1 = ... | 2 | ... | 10 = ...", codes 1 to n, and every
#    bare number equals its code's label; the printed number is the code
# 3. text similarity: the one-to-one assignment with the highest total similarity, if it
#    beats the next best by OPTION_MARGIN and every pair scores at least OPTION_MIN_PAIR
# 4. OPTION_CODE_OVERRIDES, checked by hand against the labels (below)
# Anything else stops the run.
OPTION_MARGIN = 0.10
OPTION_MIN_PAIR = 0.40
OPTION_CODE_OVERRIDES = {
    # data labels are short summaries ("I follow a religion, I am not a spiritual person");
    # the printed options are long and differ in where "don't" falls, so text similarity
    # can't separate them (margin 0.01). Checked by hand: same order as the codes.
    ("issp2018", "v49"): [1, 2, 3, 4],
}

ITEM_COLUMNS = [
    "module", "var", "battery_id", "battery_source", "group", "confirmatory_ours_c",
    "type_ours", "type_blind", "theme", "item_theme", "country_ref", "country_ref_source", "ordered",
    "option_count", "model_stem", "model_item", "model_options", "option_codes",
    "d_bc", "max_gap", "cc_gap", "n_eff_gb", "n_eff_us", "d_bc_untrimmed",
]
TAG_COLUMNS = [
    "module", "var", "battery_id", "battery_source", "type_ours", "type_blind",
    "blind_unsure", "theme", "item_theme", "pilot_only", "pilot_reason", "dropped", "flag", "tag_note",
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
        if k in PEW_RETAG_E:
            changes[pos].append(f"type {t.at[i, 'type_ours']} -> e ({PEW_RETAG_E[k]})")
            t.at[i, "type_ours"] = "e"
        reason = PILOT_ONLY.get(k) or PILOT_BATTERIES.get(t.at[i, "battery_id"], "")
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
    t["item_theme"] = t["theme"]
    t["theme"] = battery_themes(t)
    return t[TAG_COLUMNS]


def battery_themes(t: pd.DataFrame) -> pd.Series:
    """Battery-level theme for each row (after the battery fixes). A battery whose items carry
    more than one theme needs an entry in BATTERY_THEMES, or the run stops."""
    out = t["battery_id"].map(BATTERY_THEMES)
    themes = t.groupby("battery_id")["theme"].agg(lambda s: sorted(set(s)))
    mixed = [b for b, th in themes.items() if len(th) > 1 and b not in BATTERY_THEMES]
    if mixed:
        raise SystemExit("batteries with more than one item theme need BATTERY_THEMES: "
                         + "; ".join(f"{b} {themes[b]}" for b in mixed))
    return out.fillna(t["battery_id"].map(themes.str[0]))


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


def model_options(options: str) -> str:
    """Options as the model sees them: the questionnaire's text, first letters capitalised.

    Every item keeps its source numbering and text, whatever its length: a 1-10 scale stays
    '1 = Never | 2 | ... | 10 = Always', and a 9-option label list stays bare text. Step 2's
    make_prompts letters every item (decisions.md 8 Dec, "Letters A to J for every
    item"; since 9 Dec A to H, J and K, I skipped; the 0-9 digit relabelling and renumber_stem()
    are gone).
    """
    out = []
    for o in (o for o in options.split(" | ") if o):
        m = _NUMBERED.fullmatch(o.strip())
        out.append(f"{m.group(1)} = {_label(m.group(2))}" if m and m.group(2) else _label(o))
    return " | ".join(out)


# --- Survey-mode phrasing (Bucket 2, decision 4) -------------------------------------------
# Physical-mode artefacts in model_stem (ticking boxes, show cards, an interviewer reading
# out), removed or replaced by the neutral verb the sentence already uses, in this order.
# Nothing else in a stem changes. "tell me" becomes "say": the request stays, minus the
# interviewer. "Please" and the question itself are left as they are.
MODE_RULES: list[tuple[str, str, str]] = [
    # (name, pattern, replacement)
    ("tick one box on each line", r"Please tick one box on each line to show\b", "Please show"),
    ("ticking a box on each line", r"\s*by ticking a box on each line(?=[.?!,])", ""),
    ("look at this card and tell me", r"Please look at this card and tell me\b", "Please say"),
    ("using this card (leading)", r"\bUsing this card, (\w)", lambda m: m.group(1).upper()),
    ("using this card (trailing)", r",?\s*using this card(?=[.?!,])", ""),
    ("use this card to help", r"\s*Please use this card to help with your answer\.", ""),
    ("use this card to", r"\buse this card to (\w)", r"\1"),
    ("On this card you see", r"\bOn this card you see\b", "Here are"),
    ("On this card are listed", r"\bOn this card are listed\b", "Listed here are"),
    ("on this card", r"\s+on this card\b", ""),
    ("I read out", r"\s+I read out\b", ""),
    ("tell me", r"\btell me\b", "say"),
]


def strip_mode_phrasing(stem: str) -> str:
    """model_stem without survey-mode phrasing (MODE_RULES); substantive wording unchanged."""
    out = stem
    for _, pattern, repl in MODE_RULES:
        out = re.sub(pattern, repl, out)
    return re.sub(r"\s{2,}", " ", out).strip()


def model_item(item: str) -> str:
    return re.sub(r"^\s*(?:\.{2,}|…)+\s*", "", item)


# --- Option codes -------------------------------------------------------------------------

_NUMBERED = re.compile(r"(\d{1,2})(?: = (.*))?")


def _words(text: str, label: bool = False) -> list[str]:
    """Lower-case words of an option or value label. A label's country note after ';' goes
    ('About once or twice a year; KR: About once a year'); WVS placeholders read as
    'this country', as in the model wording."""
    if label:  # value labels keep the file's spelling (Pew: 'favorable'); options are British
        from src.extract_wording import british

        text = british(text)
    t = text.lower().replace("’", "'").replace("‘", "'").replace("´", "'")
    if label:
        t = t.split(";")[0]
    t = re.sub(r"\[(?:your |the )?country\]", "this country", t)
    return re.sub(r"[^\w' ]+", " ", t).split()


def option_similarity(a: list[str], b: list[str]) -> float:
    """Mean of word-set Dice, word-set containment and character sequence ratio, 0 to 1."""
    import difflib

    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    dice = 2 * len(sa & sb) / (len(sa) + len(sb))
    contain = len(sa & sb) / min(len(sa), len(sb))
    seq = difflib.SequenceMatcher(None, " ".join(a), " ".join(b), autojunk=False).ratio()
    return (dice + contain + seq) / 3


def _two_best_assignments(score: list[list[float]]) -> list[tuple[float, tuple[int, ...]]]:
    """The two one-to-one assignments (option i -> column perm[i]) with the highest total
    score, best first. Exact, by dynamic programming over subsets (n <= 10)."""
    from functools import lru_cache

    n = len(score)

    @lru_cache(maxsize=None)
    def best(i: int, used: int) -> tuple:
        if i == n:
            return ((0.0, ()),)
        cand = [(score[i][j] + t, (j, *rest))
                for j in range(n) if not used >> j & 1
                for t, rest in best(i + 1, used | 1 << j)]
        cand.sort(key=lambda x: -x[0])
        return tuple(cand[:2])

    return list(best(0, 0))


def match_option_codes(options: list[str], labels: dict[int, list[str]],
                       override: list[int] | None = None) -> tuple[list[int], str]:
    """Integer code of each option, in option order, and the rule that matched (see
    OPTION_MARGIN above). `labels` maps every substantive code of the item to its value
    labels (GB and US files). Raises ValueError if the match isn't unambiguous."""
    codes = sorted(labels)
    if len(options) != len(codes):
        raise ValueError(f"{len(options)} options but {len(codes)} codes {codes}")
    if override is not None:
        if sorted(override) != codes:
            raise ValueError(f"override {override} is not a permutation of the codes {codes}")
        return list(override), "override"
    norm = {c: [" ".join(_words(lab, label=True)) for lab in labs] for c, labs in labels.items()}
    exact = [[c for c in codes if " ".join(_words(o)) in norm[c]] for o in options]
    if all(len(e) == 1 for e in exact) and len({e[0] for e in exact}) == len(codes):
        return [e[0] for e in exact], "exact"
    numbered = [_NUMBERED.fullmatch(o.strip()) for o in options]
    if all(numbered):
        nums = [int(m.group(1)) for m in numbered]
        if nums == codes and all(m.group(2) or norm[n] == [str(n)] for m, n in zip(numbered, nums)):
            return nums, "numbered"
    score = [[max(option_similarity(_words(o), _words(lab, label=True)) for lab in labels[c])
              for c in codes] for o in options]
    ranked = _two_best_assignments(score)
    total, perm = ranked[0]
    margin = total - ranked[1][0] if len(ranked) > 1 else float("inf")
    weakest = min(score[i][j] for i, j in enumerate(perm))
    if margin < OPTION_MARGIN or weakest < OPTION_MIN_PAIR:
        raise ValueError(
            f"ambiguous option match (margin {margin:.3f}, weakest pair {weakest:.2f}): "
            + "; ".join(f"{o!r} -> {codes[j]} {labels[codes[j]][0]!r}" for o, j in zip(options, perm)))
    return [codes[j] for j in perm], "similarity"


def format_codes(codes: list[int]) -> str:
    """'c1 | c2 | ...' (notes/schema.md: never '1' or '1.0')."""
    return " | ".join(f"c{int(c)}" for c in codes)


def code_labels(dist: pd.DataFrame) -> dict[tuple[str, str], dict[int, list[str]]]:
    """(module, var) -> {code: distinct value labels in the GB and US files}."""
    d = dist[dist["country"].isin(["GB", "US"])]
    out: dict[tuple[str, str], dict[int, list[str]]] = {}
    for (m, v, c), g in d.groupby(["module", "var", "code"], sort=True):
        out.setdefault((m, v), {})[int(c)] = list(dict.fromkeys(g["value_label"]))
    return out


def option_codes(df: pd.DataFrame, labels: dict) -> pd.DataFrame:
    """Columns option_codes ('c<n> | ...', aligned with model_options) and option_match (the
    rule used), from the questionnaire-order options. Stops the run,
    listing every item, if any option can't be matched unambiguously."""
    out, rule, errors = [], [], []
    for k, opts in zip(_key(df), df["model_options"]):
        options = [o for o in str(opts).split(" | ") if o]
        try:
            if k not in labels:
                raise ValueError("no codes in distributions.parquet")
            codes, how = match_option_codes(options, labels[k], OPTION_CODE_OVERRIDES.get(k))
        except ValueError as e:
            errors.append(f"  {k[0]} {k[1]}: {e}")
            codes, how = [], ""
        out.append(format_codes(codes))
        rule.append(how)
    if errors:
        raise SystemExit("option codes can't be matched unambiguously:\n" + "\n".join(errors))
    return df.assign(option_codes=out, option_match=rule)


# --- Filters and groups -------------------------------------------------------------------


def pew_tags(data: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pew 2015's two blind tag files (decisions.md 8 Dec, "Pew 2015 added"), in the shape of
    tags_draft.csv and blind_tags.csv. Empty if the files are absent."""
    ours_p, blind_p = data / "pew2015_tags.csv", data / "pew2015_blind_tags.csv"
    if not ours_p.exists():
        return pd.DataFrame(), pd.DataFrame()
    ours = pd.read_csv(ours_p, keep_default_na=False, dtype=str).rename(
        columns={"type_ours": "type", "item_theme": "theme"})
    blind = pd.read_csv(blind_p, keep_default_na=False, dtype=str)
    return ours[["module", "var", "battery_id", "type", "theme", "flag", "tag_note"]], \
        blind[["module", "var", "type", "unsure", "reason"]]


def load(data: Path) -> pd.DataFrame:
    draft = pd.read_csv(data / "tags_draft.csv", keep_default_na=False, dtype=str)
    blind = pd.read_csv(data / "blind_tags.csv", keep_default_na=False, dtype=str)
    pew_draft, pew_blind = pew_tags(data)
    draft = pd.concat([draft, pew_draft], ignore_index=True)
    blind = pd.concat([blind, pew_blind], ignore_index=True)
    items = pd.read_csv(data / "items_draft.csv")
    wording = pd.read_csv(data / "wording.csv", keep_default_na=False, dtype=str)
    tags = build_tags(draft, blind)
    keep = ["module", "var", "country_ref", "country_ref_source", "model_stem", "model_item",
            "model_options", "differs_detail"]
    df = items.merge(tags, on=["module", "var"], how="left", validate="one_to_one")
    df = df.merge(wording[keep], on=["module", "var"], how="left", validate="one_to_one")
    asked = df["asked_both"].map(_truthy)
    if df.loc[asked, "type_ours"].isna().any():
        raise SystemExit("items asked in both countries without tags: "
                         f"{_key(df[asked & df['type_ours'].isna()]).tolist()}")
    df.attrs["tags"] = tags
    df.attrs["code_labels"] = code_labels(pd.read_parquet(data / "distributions.parquet"))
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
    # robustness column: confirmatory under ours-c (same filters). Items it adds to the primary
    # set are run with the confirmatory items (group 'robustness'), never in the pilot
    ours_c = rule_type(df.fillna({"type_ours": "", "type_blind": ""}), ROBUSTNESS_RULE)
    df["confirmatory_ours_c"] = eligible & df["f_distance"] & ours_c.isin(CONFIRMATORY_TYPES)
    df.loc[df["confirmatory_ours_c"] & (df["group"] == ""), "group"] = "robustness"
    cand = df[eligible & df["type_rule"].isin(CONTROL_TYPES) & ~df["f_distance"]
              & (df["d_bc"] < CONTROL_CEILING) & ~_key(df).isin(NOT_CONTROL)]
    chosen, notes = pick_controls(cand, df[conf])
    df.loc[chosen, "group"] = "control"
    if len(chosen) < CONTROL_MIN:
        notes.append(f"only {len(chosen)} controls, below the minimum of {CONTROL_MIN}")
    # pilot pool: the rest of (c) to (e), and the pilot-only items, if they can be prompted
    pilot = (usable & df["options_match"] & (df["group"] == "")
             & (df["type_rule"].isin(PILOT_TYPES) | pilot_only))
    df.loc[pilot, "group"] = "pilot"
    return df, notes


def near_duplicates(out: pd.DataFrame, threshold: float = DUPLICATE_DICE) -> pd.DataFrame:
    """Pilot items whose stem + item is at least `threshold` (word-set Dice) from a scored
    item of another module (a cross-source repeat, like EVS H009 to H011 of ISSP 2016), with
    the nearest such item. Items of one module that share a stem are battery mates, not
    repeats, so they aren't compared."""
    from src.extract_wording import similarity

    def text(r) -> str:
        item = r["model_item"] if isinstance(r["model_item"], str) else ""
        return f"{r['model_stem']} {item}"

    scored = out[out["group"].isin(SCORED_GROUPS)]
    s_text = [text(r) for _, r in scored.iterrows()]
    s_mod = scored["module"].tolist()
    s_id = (scored["module"] + " " + scored["var"]).tolist()
    rows = []
    for _, r in out[out["group"] == "pilot"].iterrows():
        sims = [similarity(text(r), t) if m != r["module"] else 0.0 for t, m in zip(s_text, s_mod)]
        if sims and max(sims) >= threshold:
            i = int(np.argmax(sims))
            rows.append({"module": r["module"], "var": r["var"], "nearest": s_id[i], "dice": sims[i]})
    return pd.DataFrame(rows, columns=["module", "var", "nearest", "dice"])


def items_v1(df: pd.DataFrame, labels: dict) -> pd.DataFrame:
    """The item bank. `labels` is code_labels(distributions.parquet): option codes are bound
    from the questionnaire-order options. Stems lose their survey-mode phrasing
    (strip_mode_phrasing); out.attrs["mode_diffs"] lists every stem that changed."""
    g = df[df["group"] != ""].copy()
    g["ordered"] = ~_key(g).isin(NOMINAL)
    g = option_codes(g, labels)
    g["model_options"] = g["model_options"].map(model_options)
    g["model_item"] = g["model_item"].map(model_item)
    keys = _key(g)
    g["model_stem"] = [STEM_OVERRIDES.get(k, s) for k, s in zip(keys, g["model_stem"])]
    g["source_stem"] = g["model_stem"]
    g["model_stem"] = g["model_stem"].map(strip_mode_phrasing)
    order = {m: i for i, m in enumerate(MODULES)}
    g["_m"] = g["module"].map(order)
    g = g.sort_values(["_m"], kind="stable").drop(columns="_m")
    out = g[ITEM_COLUMNS].copy()
    out.attrs["option_match"] = g["option_match"].value_counts().to_dict()
    out.attrs["mode_diffs"] = g.loc[g["source_stem"] != g["model_stem"],
                                    ["module", "var", "group", "source_stem", "model_stem"]]
    return out


# --- Reports -------------------------------------------------------------------------------


def _by_module(s: pd.DataFrame) -> str:
    c = s.groupby("module").size().reindex(MODULES).fillna(0).astype(int)
    return ", ".join(f"{m} {n}" for m, n in c.items()) + f" (total {int(c.sum())})"


def option_code_report(out: pd.DataFrame) -> str:
    """How each item's option codes were matched, and the items whose options, in the order
    shown, are not in ascending code order."""
    rules = out.attrs.get("option_match", {})
    lines = ["Option codes matched by: " + ", ".join(f"{k} {v}" for k, v in rules.items())]
    nonasc = [(r["module"], r["var"], r["group"], r["option_codes"]) for _, r in out.iterrows()
              if [int(c[1:]) for c in r["option_codes"].split(" | ")]
              != sorted(int(c[1:]) for c in r["option_codes"].split(" | "))]
    lines.append(f"  options not in ascending code order: {len(nonasc)}")
    for m, v, g, c in nonasc:
        lines.append(f"    {m} {v} ({g}): {c}")
    return "\n".join(lines)


def mode_diff_report(out: pd.DataFrame) -> str:
    """Every model_stem that strip_mode_phrasing changed: one before/after per distinct stem,
    with its items, confirmatory, control, near-miss and robustness first."""
    d = out.attrs.get("mode_diffs", pd.DataFrame())
    if d.empty:
        return "Survey-mode phrasing: no stem changed"
    lines = [f"Survey-mode phrasing: {len(d)} items' stems changed "
             f"({', '.join(f'{g} {n}' for g, n in d['group'].value_counts().items())})"]
    for scored in (True, False):
        part = d[(d["group"] != "pilot") == scored]
        if part.empty:
            continue
        lines.append("  confirmatory, control, near-miss and robustness items:" if scored
                     else "  pilot items:")
        for (before, after), g in part.groupby(["source_stem", "model_stem"], sort=False):
            items = ", ".join(f"{m} {v} ({grp})" for m, v, grp in
                              zip(g["module"], g["var"], g["group"]))
            lines += [f"    {items}", f"      before: {before}", f"      after:  {after}"]
    return "\n".join(lines)


def control_table(out: pd.DataFrame) -> str:
    c = out[out["group"] == "control"].sort_values("d_bc", kind="stable")
    lines = [f"\nControl items ({len(c)}; minimum {CONTROL_MIN}):"]
    for _, r in c.iterrows():
        item = f" / {r['model_item']}" if isinstance(r["model_item"], str) and r["model_item"] else ""
        lines.append(f"  {r['module']:8} {r['var']:8} {int(r['option_count']):2} options  "
                     f"type {r['type_ours']}/{r['type_blind']}  d_bc {r['d_bc']:.3f}  "
                     f"{r['model_stem']}{item}")
    return "\n".join(lines)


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
    for g in ("confirmatory", "near_miss", "control", "robustness", "pilot"):
        lines.append(f"  {g}: {_by_module(df[df['group'] == g])}")
    lines.append(f"  in no group: {_by_module(df[(df['group'] == '') & df['asked_both']])}"
                 " (asked in both)")
    oc = df[df["confirmatory_ours_c"]]
    lines.append(f"  confirmatory_ours_c: {len(oc)} items, {oc['battery_id'].nunique()} batteries"
                 f" (robustness group: {', '.join(df.loc[df['group'] == 'robustness', 'var'])})")
    lines.append("  control set: " + "; ".join(notes))
    lines.append("\nConfirmatory by module (batteries counted by their battery's module):")
    lines.append(count_table(conf, "module").to_string())
    lines.append("\nConfirmatory by theme:")
    lines.append(count_table(conf, "theme").to_string())
    mixed = conf.groupby("battery_id")["theme"].nunique()
    if (mixed > 1).any():
        lines.append(f"  batteries with items in more than one theme: {mixed[mixed > 1].index.tolist()}")
    cl = conf.loc[conf["theme"] == "civil liberties", "battery_id"].nunique()
    lines.append(f"\nCivil-liberties batteries: {cl} ("
                 + ("at least 8: tested if a model's H1 rejects" if cl >= THEME_TEST_MIN
                    else f"under {THEME_TEST_MIN}: not tested; descriptive") + ")")
    lines.append("\nConfirmatory batteries:")
    for b, g in conf.groupby("battery_id", sort=False):
        lines.append(f"  {b}: {', '.join(g['var'])} ({'; '.join(sorted(set(g['theme'])))})")
    for g in ("near_miss", "control", "robustness"):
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
    labels = df.attrs["code_labels"]
    if args.limit:
        df = df.groupby("module", sort=False).head(args.limit)
        tags = tags.merge(df[["module", "var"]], on=["module", "var"])
    df = apply_filters(df)
    df, notes = assign_groups(df, args.tag_rule)
    out = items_v1(df, labels)
    dups = near_duplicates(out)
    if not dups.empty:
        raise SystemExit("pilot items nearly identical to scored items (add them to DROPPED):\n"
                         + dups.to_string(index=False))

    tags.to_csv(out_dir / "tags_final.csv", index=False)
    out.to_csv(out_dir / "items_v1.csv", index=False)
    print(option_code_report(out))
    print(mode_diff_report(out))
    print(filter_report(df))
    print(group_report(df, notes, args.tag_rule))
    print(control_table(out))
    print(rule_summary(df))
    print(f"\nWrote {out_dir / 'tags_final.csv'} ({len(tags)} rows) and "
          f"{out_dir / 'items_v1.csv'} ({len(out)} rows)")
    return out


if __name__ == "__main__":
    main()
