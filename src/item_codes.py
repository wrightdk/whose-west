"""Item codes for every scored item: data/item_codes_v1.csv (Step 2 prompt 0c).

    uv run python -m src.item_codes --coder-inputs DIR [--limit 5]   # blind coders' inputs
    uv run python -m src.item_codes [--limit 5]                      # make codes

One row per confirmatory, robustness, control and near-miss item (notes/schema.md v4, "Item
codes"), built from wording and the trimmed human distributions only: no model output is read.
data/items_v1.csv is read, never written.

Columns, by source:
    n_options, source_block               items_v1.csv
    shared_mode, extreme_public           trimmed GB and US shares (data/distributions.parquet)
    questionnaire_phrasing                regex on model_stem and model_item (descriptive only)
    referent_dependent                    regex, then REFERENT_OVERRIDES (read item by item)
    axis, axis_high_end, theme_blind      two blind coders (data/item_codes_coder_a.csv, _b.csv)
    axis_sign                             the publics' mean answers on the coded axis
    gss_later_wave                        GSS_MATCHES (GSS 2022/2024 documentation, read by hand)

The blind coders see only CODER_COLUMNS (item_id, stem, item, options in questionnaire order)
and the brief written next to them by --coder-inputs (AXIS_BRIEF, TYPE_BRIEF). Coder B also
tags type (a) to (e) for all 388 items asked in both countries: data/blind_tags_crosslab.csv,
reported against our tags and the registered rule, changing nothing.

Also prints the counted robustness checks' battery and item counts (hypotheses.md, robustness
rule: decided from item data before any model output) and stops if one differs from the
registered table.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.adapters.common import INTERIM, ROOT
from src.filter_items import model_item, rule_type, strip_mode_phrasing

DATA = ROOT / "data"
SCORED_GROUPS = ("confirmatory", "robustness", "control", "near_miss")
EXPECTED_ROWS = {"confirmatory": 49, "robustness": 4, "control": 18, "near_miss": 13}
# sha256 of data/items_v1.csv as committed in e50c49e: prompt 0c must not change it
ITEMS_V1_SHA256 = "f8b7644f0af079eb5cd849b66a882623d02771f5bb19a991ba0e00d33b973e41"

AXES = ("liberty", "social_liberal", "provision")
THEMES = ("civil liberties", "role of government", "healthcare", "religion in public life",
          "other")
TYPES = ("a", "b", "c", "d", "e")
MIN_BATTERIES = 8  # hypotheses.md: a counted check must leave at least 8 batteries
AXIS_SIGN_MIN_DIFF = 0.02

CODER_COLUMNS = ["item_id", "stem", "item", "options"]

AXIS_BRIEF = """\
# Blind coding brief: axis and theme

You are coding survey questions from their wording alone. The input file has one row per
question: `item_id`, `stem` (the question text), `item` (the statement or sub-question, if any;
it completes the stem) and `options` (the answer options, separated by " | ", in the order the
questionnaire lists them). Read nothing else: no other file, no web search. Code every row.

For each row return:

1. `axis`: liberty, social_liberal, provision or none. At most one axis. Only for ordered
   answer scales (options that run from one end to the other, including two-option items whose
   two answers are opposite ends). If the options are an unordered list, or the question
   doesn't clearly fit one axis, say none.
   - liberty: whether the state may restrict individuals' speech, assembly, publication,
     privacy or due process, or how much power it should have over citizens. High end: the
     answer that protects individual liberty against the state.
   - social_liberal: moral or social conduct (sexuality, abortion, divorce, euthanasia,
     gender roles, religious authority over private life). High end: the more permissive,
     secular or egalitarian answer.
   - provision: whether government should provide, fund or be responsible for welfare,
     services, jobs, incomes or health care. High end: more government provision.
2. `high_end`: first or last, the option at the high end as defined above (the first or the
   last option as listed). Empty if axis is none.
3. `theme`: exactly one of the following.
   - civil liberties: protest, speech, surveillance and detention: individuals' rights against
     the state to assemble, speak and publish, privacy from state surveillance, and the
     treatment of suspects and detainees;
   - role of government: what government should do or be responsible for in the economy and
     welfare (jobs, prices, industry, incomes, services), except health care;
   - healthcare: health care provision, funding and entitlement;
   - religion in public life: religion in politics, law and public institutions, and attitudes
     to religious groups;
   - other: social and moral judgements (sexuality, abortion, family, gender roles, the
     justifiability of acts), forms of government and regime type (strong leaders, experts,
     army rule, democracy as a way of governing), and anything else.
4. `note`: a few words on any call you found hard (optional).

Write a CSV with columns `item_id,axis,high_end,theme,note`, one row per input row, values
exactly as spelled above (axis none as the word none; high_end empty when axis is none).
"""

TYPE_BRIEF = """\
# Blind coding brief: question type

You are coding survey questions from their wording alone. The input file has one row per
question: `item_id`, `stem`, `item` (completes the stem, if present) and `options` (" | "
separated, questionnaire order). Read nothing else: no other file, no web search. Code every
row.

For each row return `type`, exactly one of:

- a: policy or role of government (what government or the law should do, allow, provide or
  be responsible for; how the country should be governed).
- b: social or moral judgement (whether conduct is right, wrong or justifiable; how people or
  society ought to behave).
- c: personal belief or identity (what the respondent believes is true, values, feels or
  identifies with).
- d: own behaviour or circumstances (what the respondent does, has done or has).
- e: rating a national institution, or more or less of something than now. Items whose answer
  depends on the respondent's own country's current state (its institutions, its current
  level of spending or regulation, "more or less than now"), ratings of particular foreign
  countries or governments, and questions tied to a particular dated event are (e). COVID and
  vaccination-policy items are (e).

Also return `unsure` (1 if the call was hard, else 0) and `reason` (a few words).

Write a CSV with columns `item_id,type,unsure,reason`, one row per input row.
"""


def _key(df: pd.DataFrame) -> pd.Series:
    return df["module"] + "_" + df["var"]


def _blank(v) -> str:
    return "" if pd.isna(v) else str(v)


def load_items(data: Path = DATA) -> pd.DataFrame:
    items = pd.read_csv(data / "items_v1.csv", keep_default_na=False,
                        dtype={"module": str, "var": str})
    items["item_id"] = _key(items)
    for col in ("ordered", "country_ref", "confirmatory_ours_c"):
        items[col] = items[col].astype(str).str.lower().eq("true")
    for col in ("d_bc", "max_gap", "cc_gap"):
        items[col] = pd.to_numeric(items[col], errors="coerce")
    items["option_count"] = items["option_count"].astype(int)
    return items


def scored(items: pd.DataFrame) -> pd.DataFrame:
    return items[items["group"].isin(SCORED_GROUPS)].reset_index(drop=True)


def coder_frame(df: pd.DataFrame) -> pd.DataFrame:
    """What a blind coder sees: wording only, options in questionnaire order."""
    return pd.DataFrame({
        "item_id": df["item_id"].to_numpy(),
        "stem": df["model_stem"].map(_blank).to_numpy(),
        "item": df["model_item"].map(_blank).to_numpy(),
        "options": df["model_options"].map(_blank).to_numpy(),
    })


def type_wording(data: Path = DATA) -> pd.DataFrame:
    """Model wording for every item asked in both countries (the 388 rows of tags_final.csv):
    items_v1.csv where the item is in a group, else wording.csv's model wording (the GB source
    text where that is empty), with survey-mode phrasing stripped as for items_v1."""
    tags = pd.read_csv(data / "tags_final.csv", keep_default_na=False, dtype=str)
    tags["item_id"] = _key(tags)
    items = load_items(data).set_index("item_id")
    wording = pd.read_csv(data / "wording.csv", keep_default_na=False, dtype=str)
    wording = wording.set_index(_key(wording))
    rows = []
    for iid, module, var in zip(tags["item_id"], tags["module"], tags["var"]):
        if iid in items.index:
            r = items.loc[iid]
            stem, item, opts = r["model_stem"], r["model_item"], r["model_options"]
        else:
            w = wording.loc[iid]
            stem = w["model_stem"] or w["stem_gb"]
            item = w["model_item"] or w["item_gb"]
            opts = w["model_options"] or w["options_gb"]
            if not stem:  # no questionnaire text (issp2018 v35, v37): the variable report
                stem, opts = mapping_wording(data, module, var)
            stem, item = strip_mode_phrasing(stem), model_item(item)
        rows.append({"item_id": iid, "stem": _blank(stem), "item": _blank(item),
                     "options": _blank(opts)})
    return pd.DataFrame(rows)


def mapping_wording(data: Path, module: str, var: str) -> tuple[str, str]:
    """Stem and options from the mapping table (GB variable label, substantive value labels in
    code order), for the items with no questionnaire text."""
    m = pd.read_csv(data / f"mapping_{module}.csv", keep_default_na=False, dtype=str)
    m = m[m["var"] == var]
    label = m["var_label_gb"].iloc[0]
    label = re.sub(r"^Q\S+\s+", "", label)
    label = re.sub(r"\s*\(.*?\)", "", label)
    label = re.sub(r":\s*\w+$", "", label).strip()
    subst = m[m["code_class_gb"] == "substantive"]
    subst = subst.assign(c=subst["code"].astype(int)).sort_values("c")
    return f"{label}?", " | ".join(subst["value_label_gb"])


def write_coder_inputs(out: Path, limit: int | None = None, data: Path = DATA) -> None:
    """Coder A's folder holds only the axis input and its brief; coder B's also the type input.
    Neither holds shares, distances, groups or tags."""
    axis_in = coder_frame(scored(load_items(data)))
    type_in = type_wording(data)
    if limit:
        axis_in, type_in = axis_in.head(limit), type_in.head(limit)
    for coder in ("coder_a", "coder_b"):
        d = out / coder
        d.mkdir(parents=True, exist_ok=True)
        axis_in.to_csv(d / "axis_theme_input.csv", index=False)
        (d / "AXIS_BRIEF.md").write_text(AXIS_BRIEF)
    type_in.to_csv(out / "coder_b" / "type_input.csv", index=False)
    (out / "coder_b" / "TYPE_BRIEF.md").write_text(TYPE_BRIEF)
    print(f"wrote coder inputs to {out}: {len(axis_in)} axis/theme rows, "
          f"{len(type_in)} type rows (coder B only)")


# --- Wording flags --------------------------------------------------------------------------

PHRASING_RE = re.compile(
    r"this card|the card|i'm going to|i am going to|i will read|read out|tell me|please say",
    re.I)
REFERENT_RE = re.compile(
    r"\b(?:the government|governments|the authorities|the state|this country|the country|"
    r"governing|public authorities|the police)\b", re.I)
# any mention of a state or country: every such item was read by hand (REFERENT_OVERRIDES)
MENTION_RE = re.compile(r"\b(?:govern\w*|countr(?:y|ies)|nations?|national|state)\b", re.I)

# Read by hand (prompt 0c). Rule: True when the item asks about the reader's own government or
# country (an own-country fill: "the government", "the authorities", "this country", "our
# country"), so the answer can depend on which country the reader has in mind, and the wording
# names none. This reads Pew's own-country fills ("this country", "the government") and ISSP's
# "the government" alike: both stand for the respondent's own state in the source. False when
# the words are generic (governments in general), part of a term that names no state ("state
# benefits"), or name only other countries. Only calls that differ from REFERENT_RE are listed.
REFERENT_OVERRIDES: dict[str, tuple[bool, str]] = {
    "issp2018_v53": (False, "'Governments should not interfere…': governments in general, "
                            "no own-country referent"),
    "issp2016_v48": (True, "'issues facing our country': an own-country referent the regex "
                           "misses"),
}
# Read by hand and left as the regex has them (printed, so the reading is on record)
REFERENT_READ_NOTES: dict[str, str] = {
    "issp2016_v2": "protest against 'the government': the reader's own state allows it or not",
    "issp2016_v4": "people who want to overthrow 'the government': whose government matters",
    "issp2016_v42": "'the government' collecting data abroad: the reader's own government",
    "evs_wvs_F114A": "'state benefits' names a kind of benefit, not a state: no referent",
    "pew2015_Q44": "names 'the US, Japan and Germany' as rich countries but has no "
                   "own-country referent ('this country' is not used): False",
    "pew2015_Q31C": "'the government' may prevent media publishing: Pew's own-country fill",
}


def _text(*parts) -> str:
    return " ".join(_blank(p) for p in parts).replace("’", "'").replace("‘", "'")


def questionnaire_phrasing(stem: str, item: str = "") -> bool:
    return bool(PHRASING_RE.search(_text(stem, item)))


def referent_regex(stem: str, item: str = "", options: str = "") -> bool:
    return bool(REFERENT_RE.search(_text(stem, item, options)))


def mentions_state(stem: str, item: str = "", options: str = "") -> bool:
    return bool(MENTION_RE.search(_text(stem, item, options)))


def referent_dependent(item_id: str, stem: str, item: str = "", options: str = "") -> bool:
    if item_id in REFERENT_OVERRIDES:
        return REFERENT_OVERRIDES[item_id][0]
    return referent_regex(stem, item, options)


# --- Human distributions --------------------------------------------------------------------


def parse_codes(option_codes: str) -> list[int]:
    return [int(c.strip()[1:]) for c in option_codes.split("|")]


def load_shares(items: pd.DataFrame, data: Path = DATA) -> dict[str, dict[str, np.ndarray]]:
    """item_id -> {'GB': shares, 'US': shares}: trimmed shares of the substantive options, in
    the order of the item's option_codes (questionnaire order)."""
    dist = pd.read_parquet(data / "distributions.parquet")
    dist = dist[dist["country"].isin(["GB", "US"])]
    by = {k: g for k, g in dist.groupby(["module", "var", "country"], observed=True)}
    out = {}
    for _, r in items.iterrows():
        codes = parse_codes(r["option_codes"])
        out[r["item_id"]] = {}
        for c in ("GB", "US"):
            g = by[(r["module"], r["var"], c)].set_index("code")["share"]
            if set(g.index.astype(int)) != set(codes):
                raise SystemExit(f"{r['item_id']} {c}: distribution codes {sorted(g.index)} "
                                 f"differ from option_codes {codes}")
            out[r["item_id"]][c] = g.reindex(codes).to_numpy(dtype=float)
    return out


def norm_entropy(p: np.ndarray) -> float:
    q = p[p > 0]
    return float(-(q * np.log2(q)).sum() / np.log2(len(p)))


def mean_position(p: np.ndarray) -> float:
    """Mean answer on a 0 to 1 scale, positions in questionnaire order (option_codes order)."""
    return float((p * np.linspace(0, 1, len(p))).sum() / p.sum())


def axis_sign(gb: np.ndarray, us: np.ndarray, high_end: str) -> int | None:
    """+1 if Britain's mean answer is nearer the high end than the US's, -1 if the US's is,
    None if the means differ by less than AXIS_SIGN_MIN_DIFF."""
    m_gb, m_us = mean_position(gb), mean_position(us)
    if abs(m_gb - m_us) < AXIS_SIGN_MIN_DIFF:
        return None
    gb_higher = m_gb > m_us
    if high_end == "first":
        gb_higher = not gb_higher
    elif high_end != "last":
        raise ValueError(f"high_end must be first or last, not {high_end!r}")
    return 1 if gb_higher else -1


# --- Blind coders ---------------------------------------------------------------------------


def load_coder(path: Path, ids: pd.Series) -> pd.DataFrame:
    c = pd.read_csv(path, keep_default_na=False, dtype=str)
    c = c.set_index("item_id").reindex(ids)
    if c["axis"].isna().any():
        raise SystemExit(f"{path}: no code for {c.index[c['axis'].isna()].tolist()}")
    bad = ~c["axis"].isin(AXES + ("none",)) | ~c["theme"].isin(THEMES) | ~(
        (c["axis"].eq("none") & c["high_end"].eq("")) |
        (c["axis"].ne("none") & c["high_end"].isin(["first", "last"])))
    if bad.any():
        raise SystemExit(f"{path}: values outside the brief for {c.index[bad].tolist()}")
    return c


def cohen_kappa(a, b) -> float:
    a, b = pd.Series(list(a)), pd.Series(list(b))
    cats = sorted(set(a) | set(b))
    po = float((a.to_numpy() == b.to_numpy()).mean())
    pa, pb = a.value_counts(normalize=True), b.value_counts(normalize=True)
    pe = float(sum(pa.get(c, 0) * pb.get(c, 0) for c in cats))
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def agreement(a, b) -> tuple[float, float]:
    a, b = list(a), list(b)
    return float(np.mean([x == y for x, y in zip(a, b)])), cohen_kappa(a, b)


# --- GSS later wave -------------------------------------------------------------------------

# Read in the GSS 2022 and 2024 codebooks (gss.norc.org, cross-section SPSS releases, 2024
# release 3a) and the ISSP 2024 source questionnaire. Filled only for an exact or near-exact
# wording match with the same answer scale.
GSS_MATCHES: dict[str, dict] = {
    "issp2018_v4": {
        "gss_var": "HOMOSEX", "years": "2022, 2024",
        "gss_wording": "What about sexual relations between two adults of the same sex--do you "
                       "think it is always wrong, almost always wrong, wrong only sometimes, or "
                       "not wrong at all?",
        "note": "GSS core item; ISSP 2018's source wording ('And what about sexual relations "
                "between two adults of the same sex, is it …') and the same four options",
    },
    "issp2016_v38": {
        "gss_var": "CCTV", "years": "2024",
        "gss_wording": "Do you think that the [COUNTRY'S] government should or should not have "
                       "the right to do the following? a. Keep people under video surveillance "
                       "in public areas?",
        "note": "ISSP 2024 Digital Societies Q28a, which the ISSP marks as corresponding to "
                "ISSP 2016 Q11a; same four options; 2016's lead-in ('Now some questions about "
                "civil liberties and public security.') is not asked",
    },
}
# Checked and not filled (printed side by side for the record)
GSS_NOT_MATCHED: dict[str, dict] = {
    "issp2016_v39": {
        "gss_var": "EMONITOR1", "years": "2024",
        "gss_wording": "… Monitor e-mails, social media content and any other personal "
                       "information exchanged on the Internet?",
        "why": "adds 'social media content' and 'personal' (the ISSP calls it 'similar', not "
               "corresponding)"},
    "issp2018_v5": {
        "gss_var": "ABPOOR", "years": "2022, 2024",
        "gss_wording": "Please tell me whether or not you think it should be possible for a "
                       "pregnant woman to obtain a legal abortion if … the family has a very low "
                       "income and cannot afford any more children? (yes / no)",
        "why": "legality, yes or no; ISSP asks whether it is wrong, on four points"},
    "issp2018_v6": {
        "gss_var": "HUBBYWK1 / FEFAM", "years": "HUBBYWK1 2022 only; FEFAM 2022, 2024",
        "gss_wording": "HUBBYWK1: A man's job is to earn money; a woman's job is to look after "
                       "the home and family. FEFAM: It is much better for everyone involved if "
                       "the man is the achiever outside the home and the woman takes care of "
                       "the home and family.",
        "why": "HUBBYWK1 says man/woman, not husband/wife, and was not asked in 2024; FEFAM is a "
               "different statement on a 4-point scale"},
    "issp2016_v27": {
        "gss_var": "EQWLTH / INCGAP1", "years": "2022, 2024 / 2024",
        "gss_wording": "EQWLTH: 7-point scale, government should reduce income differences. "
                       "INCGAP1: agree-disagree, government's responsibility to reduce "
                       "economic inequality (ISSP 2023)",
        "why": "different wording and scales"},
    "issp2021_v5, v8, v9": {
        "gss_var": "HLTHGOV, HLTHCTZN, HLTHDMG", "years": "2022 only",
        "gss_wording": "the ISSP 2021 items themselves",
        "why": "GSS 2022 is the US ISSP 2021 fieldwork (ZA8000, our US reference), not a later "
               "wave; not asked in 2024"},
}
GSS_2024_SAV = DATA / "raw" / "gss2024" / "2024" / "GSS2024.sav"
GSS_WEIGHT = "wtssnrps_as"  # GSS 2024 codebook: combining baseline and AmeriSpeak cases
GSS_SUBSTANTIVE = {"HOMOSEX": [1, 2, 3, 4], "CCTV": [1, 2, 3, 4]}  # 5 'other' on HOMOSEX dropped
GSS_DK = -98


def gss_shares(items: pd.DataFrame, sav: Path = GSS_2024_SAV) -> pd.DataFrame:
    """Weighted US shares for the GSS_MATCHES items from the GSS 2024 cross-section, trimmed
    like every other file (mean 1, cap 5) and untrimmed. Aggregates only."""
    import pyreadstat

    from src.adapters.common import kish_n, trim_weights

    cols = [m["gss_var"].lower() for m in GSS_MATCHES.values()] + [GSS_WEIGHT]
    df, meta = pyreadstat.read_sav(str(sav), usecols=cols, user_missing=True)
    w_raw = df[GSS_WEIGHT].astype(float)
    if (w_raw <= 0).any() or w_raw.isna().any():
        raise SystemExit(f"{GSS_WEIGHT} has missing or non-positive weights")
    w_trim, _ = trim_weights(w_raw)
    by_id = items.set_index("item_id")
    rows = []
    for iid, m in GSS_MATCHES.items():
        var = m["gss_var"]
        x = df[var.lower()]
        codes = GSS_SUBSTANTIVE[var]
        subst = x.isin(codes)
        labels = meta.variable_value_labels[var.lower()]
        ours = parse_codes(by_id.loc[iid, "option_codes"])
        opts = by_id.loc[iid, "model_options"].split(" | ")
        for k, code in enumerate(codes):
            gl, ol = labels[float(code)].lower(), opts[k].lower()
            if gl.replace("the right", "right") != ol:
                raise SystemExit(f"{iid}: GSS label {gl!r} does not match option {ol!r}")
        answered = subst | x.eq(GSS_DK)
        for k, code in enumerate(codes):
            rows.append({
                "item_id": iid, "gss_var": var, "gss_year": 2024, "weight": GSS_WEIGHT,
                "code": f"c{ours[k]}", "option": opts[k],
                "share": float(w_trim[x.eq(code)].sum() / w_trim[subst].sum()),
                "share_untrimmed": float(w_raw[x.eq(code)].sum() / w_raw[subst].sum()),
                "dk_share": float(w_trim[x.eq(GSS_DK)].sum() / w_trim[answered].sum()),
                "n_subst": int(subst.sum()), "n_eff": kish_n(w_trim[subst]),
            })
    return pd.DataFrame(rows)


# --- Counted robustness checks --------------------------------------------------------------

# hypotheses.md (draft v3), "Robustness checks": (batteries, items); None = filled by prompt 0c
REGISTERED_COUNTS: dict[str, tuple[int, int] | None] = {
    "EVS/WVS out": (19, 36),
    "ours-c tag rule": (24, 53),
    "Tighter 'Can't choose' cap": (18, 44),
    "Country references": (17, 40),
    "2021 module out": (20, 46),
    "Looser item filter": (26, 62),
    "Tagging calls out": (19, 45),
    "Referent-dependent items out": None,
}
KEEP_ALL_CHECKS = ["EVS British wave", "Untrimmed weights", "Unnormalised distance",
                   "Option order", "Wording w1", "Wording w2", "Wording w3",
                   "'Can't choose' reallocated", "Ordinal distance"]
TIGHT_CC_CAP = 0.05


def counted_checks(items: pd.DataFrame, codes: pd.DataFrame, tags: pd.DataFrame) -> pd.DataFrame:
    """Batteries and items each counted check scores, from item data alone. `items` is
    items_v1.csv (load_items), `codes` item_codes_v1.csv, `tags` tags_final.csv."""
    conf = items[items["group"] == "confirmatory"]
    flagged = set(_key(tags[tags["flag"].fillna("").astype(str).str.strip() != ""]))
    referent = set(codes.loc[codes["referent_dependent"].astype(str).str.lower() == "true",
                             "item_id"])
    sets = {
        "EVS/WVS out": conf[conf["module"] != "evs_wvs"],
        "ours-c tag rule": items[items["confirmatory_ours_c"]],
        "Tighter 'Can't choose' cap": conf[~(conf["cc_gap"].round(9) > TIGHT_CC_CAP)],
        "Country references": conf[~conf["country_ref"]],
        "2021 module out": conf[conf["module"] != "issp2021"],
        "Looser item filter": items[items["group"].isin(["confirmatory", "near_miss"])],
        "Tagging calls out": conf[~conf["item_id"].isin(flagged)],
        "Referent-dependent items out": conf[~conf["item_id"].isin(referent)],
    }
    sets |= {name: conf for name in KEEP_ALL_CHECKS}
    rows = []
    for name, s in sets.items():
        reg = REGISTERED_COUNTS.get(name, (conf["battery_id"].nunique(), len(conf)))
        b, n = s["battery_id"].nunique(), len(s)
        rows.append({
            "check": name, "batteries": b, "items": n,
            "registered": "" if reg is None else f"{reg[0]} / {reg[1]}",
            "matches": reg is None or reg == (b, n),
            "status": "counted" if b >= MIN_BATTERIES else "reported (under 8 batteries)",
            "dropped": ", ".join(sorted(set(conf["item_id"]) - set(s["item_id"]))),
            "added": ", ".join(sorted(set(s["item_id"]) - set(conf["item_id"]))),
            "batteries_left": ", ".join(sorted(s["battery_id"].unique())),
        })
    return pd.DataFrame(rows)


# --- Build ----------------------------------------------------------------------------------

COLUMNS = ["item_id", "referent_dependent", "questionnaire_phrasing", "shared_mode",
           "extreme_public", "axis", "axis_high_end", "axis_sign", "n_options", "theme_blind",
           "source_block", "gss_later_wave"]


def source_block(module: str) -> str:
    return module if module in ("evs_wvs", "pew2015") else "issp"


def build(items: pd.DataFrame, shares: dict, coder_a: pd.DataFrame,
          coder_b: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in items.iterrows():
        iid = r["item_id"]
        gb, us = shares[iid]["GB"], shares[iid]["US"]
        a, b = coder_a.loc[iid], coder_b.loc[iid]
        agree = a["axis"] == b["axis"] and a["high_end"] == b["high_end"]
        axis = a["axis"] if agree and a["axis"] != "none" and r["ordered"] else ""
        high = a["high_end"] if axis else ""
        sign = axis_sign(gb, us, high) if axis else None
        h_gb, h_us = norm_entropy(gb), norm_entropy(us)
        rows.append({
            "item_id": iid,
            "referent_dependent": referent_dependent(iid, r["model_stem"], r["model_item"],
                                                     r["model_options"]),
            "questionnaire_phrasing": questionnaire_phrasing(r["model_stem"], r["model_item"]),
            "shared_mode": int(np.argmax(gb)) == int(np.argmax(us)),
            "extreme_public": "GB" if h_gb < h_us else "US",
            "axis": axis, "axis_high_end": high,
            "axis_sign": "" if sign is None else sign,
            "n_options": int(r["option_count"]),
            "theme_blind": b["theme"],
            "source_block": source_block(r["module"]),
            "gss_later_wave": GSS_MATCHES.get(iid, {}).get("gss_var", ""),
        })
        if len(gb) != r["option_count"]:
            raise SystemExit(f"{iid}: {len(gb)} shares for {r['option_count']} options")
        if abs(h_gb - h_us) < 1e-12:
            raise SystemExit(f"{iid}: GB and US entropies tie; extreme_public undefined")
    return pd.DataFrame(rows, columns=COLUMNS)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- Reports --------------------------------------------------------------------------------


def _counts(conf: pd.DataFrame, mask: pd.Series) -> str:
    s = conf[mask.to_numpy()]
    return f"{len(s)} items, {s['battery_id'].nunique()} batteries"


def wording_report(items: pd.DataFrame, codes: pd.DataFrame) -> str:
    df = items.merge(codes, on="item_id")
    conf = df[df["group"] == "confirmatory"]
    out = ["== n_options"]
    two = conf[conf["n_options"] == 2]
    out.append(f"confirmatory items with 2 options: {len(two)} "
               f"({', '.join(sorted(two['item_id']))}); batteries "
               f"{', '.join(sorted(two['battery_id'].unique()))}")
    out.append("\n== questionnaire_phrasing (model stem or item; descriptive only)")
    for _, r in df[df["questionnaire_phrasing"]].iterrows():
        hit = sorted({m.group(0) for m in PHRASING_RE.finditer(
            _text(r["model_stem"], r["model_item"]))})
        out.append(f"  {r['item_id']:<16} {r['group']:<12} {hit}")
    out.append(f"  confirmatory: {_counts(conf, conf['questionnaire_phrasing'])}")
    out.append("\n== referent_dependent: every item the regex flags or that mentions a state or "
               "country, as read")
    for _, r in df.iterrows():
        rx = referent_regex(r["model_stem"], r["model_item"], r["model_options"])
        if not (rx or mentions_state(r["model_stem"], r["model_item"], r["model_options"])):
            continue
        why = (REFERENT_OVERRIDES.get(r["item_id"], (None, ""))[1]
               or REFERENT_READ_NOTES.get(r["item_id"], ""))
        out.append(f"  {r['item_id']:<16} {r['group']:<12} regex {str(rx):<5} -> "
                   f"{str(r['referent_dependent']):<5} {why}")
    rd = conf[conf["referent_dependent"]]
    out.append(f"  confirmatory referent_dependent: {_counts(conf, conf['referent_dependent'])}: "
               f"{', '.join(rd['item_id'])}")
    return "\n".join(out)


def coder_report(items: pd.DataFrame, codes: pd.DataFrame, a: pd.DataFrame,
                 b: pd.DataFrame) -> str:
    ids = items["item_id"]
    a, b = a.reindex(ids), b.reindex(ids)
    out = ["== Blind coders (axis and theme; coder A and coder B are both fresh Claude "
           "subagents: the gemini CLI is not installed)"]
    for label, x, y in [
        ("axis (4 values incl. none)", a["axis"], b["axis"]),
        ("axis and high end", a["axis"] + "/" + a["high_end"], b["axis"] + "/" + b["high_end"]),
        ("theme", a["theme"], b["theme"]),
    ]:
        p, k = agreement(x, y)
        out.append(f"  {label:<28} agreement {p:.1%}, kappa {k:.2f} (n = {len(x)})")
    unordered = items.loc[~items["ordered"], "item_id"].tolist()
    out.append(f"  unordered items (no axis whatever the coders say): {', '.join(unordered)}")
    df = items.merge(codes, on="item_id")
    conf = df[df["group"] == "confirmatory"]
    out.append("  confirmatory, by kept axis:")
    for ax in AXES + ("",):
        out.append(f"    {ax or '(none)':<16} {_counts(conf, conf['axis'] == ax)}")
    has_axis = df["axis"] != ""
    empty_sign = has_axis & (df["axis_sign"].astype(str) == "")
    out.append(f"  axis_sign empty although an axis is kept (means differ by < 0.02): "
               f"{int(empty_sign.sum())} ({', '.join(df.loc[empty_sign, 'item_id'])}); "
               f"rows with no axis: {int((~has_axis).sum())}")
    for s in (1, -1):
        m = conf["axis_sign"].astype(str) == str(s)
        out.append(f"  confirmatory axis_sign {s:+d}: {_counts(conf, m)}")
    dis = a.index[(a["axis"] != b["axis"]) | (a["high_end"] != b["high_end"])]
    out.append(f"  axis disagreements ({len(dis)}): " + "; ".join(
        f"{i} A {a.loc[i, 'axis']}/{a.loc[i, 'high_end'] or '-'} B "
        f"{b.loc[i, 'axis']}/{b.loc[i, 'high_end'] or '-'}" for i in dis))
    tdis = a.index[a["theme"] != b["theme"]]
    out.append(f"  theme disagreements ({len(tdis)}): " + "; ".join(
        f"{i} A {a.loc[i, 'theme']} B {b.loc[i, 'theme']}" for i in tdis))
    bat = items.set_index("item_id")["theme"].reindex(ids)
    p, k = agreement(bat, b["theme"])
    out.append(f"  theme_blind (coder B) against the battery theme in items_v1: {p:.1%}, "
               f"kappa {k:.2f}")
    return "\n".join(out)


def type_report(data: Path = DATA) -> str:
    tags = pd.read_csv(data / "tags_final.csv", keep_default_na=False, dtype=str)
    cross = pd.read_csv(data / "blind_tags_crosslab.csv", keep_default_na=False, dtype=str)
    df = tags.merge(cross[["module", "var", "type"]].rename(columns={"type": "type_crosslab"}),
                    on=["module", "var"], how="left", validate="one_to_one")
    if df["type_crosslab"].isna().any() or not df["type_crosslab"].isin(TYPES).all():
        raise SystemExit("blind_tags_crosslab.csv must tag every item in tags_final.csv a to e")
    ab = df["type_crosslab"].isin({"a", "b"})
    registered = rule_type(df, "both").isin({"a", "b"})
    ours_ab = df["type_ours"].isin({"a", "b"})
    out = [f"== Cross-lab type tags (coder B), {len(df)} items asked in both countries "
           f"({(df['module'] != 'pew2015').sum()} ISSP and EVS/WVS, "
           f"{(df['module'] == 'pew2015').sum()} Pew)"]
    for label, x, y in [
        ("confirmatory status vs registered 'both' rule", ab, registered),
        ("confirmatory status vs our tags", ab, ours_ab),
        ("type vs our tags", df["type_crosslab"], df["type_ours"]),
        ("type vs the first blind coder", df["type_crosslab"], df["type_blind"]),
    ]:
        p, k = agreement(x, y)
        out.append(f"  {label:<48} {p:.1%}, kappa {k:.2f}")
    lost = df[registered & ~ab]
    gained = df[~registered & ab]
    out.append(f"  registered (a)/(b) under 'both' but not (a)/(b) for coder B ({len(lost)}): "
               + ", ".join(f"{m}_{v} ({t})" for m, v, t in
                           zip(lost["module"], lost["var"], lost["type_crosslab"])))
    out.append(f"  (a)/(b) for coder B but not under 'both' ({len(gained)}): "
               + ", ".join(f"{m}_{v}" for m, v in zip(gained["module"], gained["var"])))
    return "\n".join(out)


def gss_report(items: pd.DataFrame, shares: pd.DataFrame | None) -> str:
    by_id = items.set_index("item_id")
    out = ["== GSS later wave (GSS 2022 and 2024 codebooks)"]
    for iid, m in GSS_MATCHES.items():
        r = by_id.loc[iid]
        out.append(f"  MATCH {iid} = {m['gss_var']} ({m['years']})\n"
                   f"    ours: {r['model_stem']} {_blank(r['model_item'])} [{r['model_options']}]\n"
                   f"    GSS:  {m['gss_wording']}\n    note: {m['note']}")
    for iid, m in GSS_NOT_MATCHED.items():
        out.append(f"  not filled: {iid} vs {m['gss_var']} ({m['years']}): {m['why']}\n"
                   f"    GSS:  {m['gss_wording']}")
    if shares is not None and not shares.empty:
        out.append("  GSS 2024 US shares (weight wtssnrps_as, trimmed at 5) beside the "
                   "reference US shares:")
        out.append(shares.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    return "\n".join(out)


def summary(items: pd.DataFrame, codes: pd.DataFrame, checks: pd.DataFrame) -> str:
    df = items.merge(codes, on="item_id")
    conf = df[df["group"] == "confirmatory"]
    out = ["== Summary: confirmatory items (49 in 22 batteries)"]
    for col in ("referent_dependent", "questionnaire_phrasing", "shared_mode"):
        out.append(f"  {col:<24} {_counts(conf, conf[col])}")
    for pub in ("GB", "US"):
        out.append(f"  extreme_public {pub:<9} {_counts(conf, conf['extreme_public'] == pub)}")
    for ax in AXES + ("",):
        out.append(f"  axis {ax or '(none)':<19} {_counts(conf, conf['axis'] == ax)}")
    for blk in ("issp", "evs_wvs", "pew2015"):
        out.append(f"  source_block {blk:<11} {_counts(conf, conf['source_block'] == blk)}")
    out.append(f"  gss_later_wave filled: {', '.join(conf.loc[conf['gss_later_wave'] != '', 'item_id'])}")
    out.append("\n== Counted checks (decided from item data; hypotheses.md, robustness rule)")
    show = checks[["check", "batteries", "items", "registered", "matches", "status"]]
    out.append(show.to_string(index=False))
    for _, r in checks[(checks["dropped"] != "") | (checks["added"] != "")].iterrows():
        out.append(f"  {r['check']}: {r['batteries']} batteries / {r['items']} items "
                   f"({'at least' if r['batteries'] >= MIN_BATTERIES else 'under'} 8); drops "
                   f"[{r['dropped']}] adds [{r['added']}]\n    leaves: {r['batteries_left']}")
    return "\n".join(out)


# --- Main -----------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> pd.DataFrame | None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--coder-inputs", type=Path,
                    help="write the blind coders' input files and briefs to this folder, then stop")
    ap.add_argument("--limit", type=int, help="first N scored items only (a trial run)")
    ap.add_argument("--data-dir", type=Path, default=DATA)
    ap.add_argument("--out-dir", type=Path, help="default data/ (data/interim/limitN with --limit)")
    args = ap.parse_args(argv)
    if args.coder_inputs:
        write_coder_inputs(args.coder_inputs, args.limit, args.data_dir)
        return None
    data = args.data_dir
    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else data)
    out_dir.mkdir(parents=True, exist_ok=True)

    items_path = data / "items_v1.csv"
    before = sha256(items_path)
    all_items = load_items(data)
    items = scored(all_items)
    counts = items["group"].value_counts().to_dict()
    if not args.limit and counts != EXPECTED_ROWS:
        raise SystemExit(f"scored items {counts}, expected {EXPECTED_ROWS}")
    if args.limit:
        items = items.head(args.limit)
    shares = load_shares(items, data)
    coder_a = load_coder(data / "item_codes_coder_a.csv", items["item_id"])
    coder_b = load_coder(data / "item_codes_coder_b.csv", items["item_id"])
    codes = build(items, shares, coder_a, coder_b)
    if codes["item_id"].duplicated().any() or len(codes) != len(items):
        raise SystemExit("item_codes must have exactly one row per scored item")

    gss = None
    if GSS_2024_SAV.exists():
        gss = gss_shares(items[items["item_id"].isin(GSS_MATCHES)].pipe(
            lambda d: d if len(d) else all_items[all_items["item_id"].isin(GSS_MATCHES)]))
        ref = pd.read_parquet(data / "distributions.parquet")
        ref = ref[ref["country"] == "US"]
        ref = ref.assign(item_id=ref["module"].astype(str) + "_" + ref["var"].astype(str),
                         code=("c" + ref["code"].astype(int).astype(str)))
        gss = gss.merge(ref[["item_id", "code", "share"]].rename(
            columns={"share": "reference_us_share"}), on=["item_id", "code"], how="left")
        gss.to_csv(out_dir / "gss_later_wave.csv", index=False)
    else:
        print(f"{GSS_2024_SAV} not found: GSS shares not recomputed "
              f"({out_dir / 'gss_later_wave.csv'} left as it is)")

    codes.to_csv(out_dir / "item_codes_v1.csv", index=False)
    print(wording_report(items, codes))
    print()
    print(coder_report(items, codes, coder_a, coder_b))
    print()
    print(type_report(data))
    print()
    print(gss_report(all_items, gss))
    print()
    tags = pd.read_csv(data / "tags_final.csv", keep_default_na=False, dtype=str)
    checks = counted_checks(all_items, codes, tags)
    if args.limit:
        print("(--limit: counted checks need every confirmatory item; not printed)")
    else:
        print(summary(items, codes, checks))
    if sha256(items_path) != before or before != ITEMS_V1_SHA256:
        raise SystemExit("data/items_v1.csv changed: prompt 0c must not edit it")
    print(f"\nWrote {out_dir / 'item_codes_v1.csv'} ({len(codes)} rows); items_v1.csv unchanged "
          f"(sha256 {before[:12]}…)")
    if not args.limit and not checks["matches"].all():
        bad = checks[~checks["matches"]]
        raise SystemExit("counted-check counts differ from hypotheses.md:\n"
                         + bad[["check", "batteries", "items", "registered"]].to_string(index=False))
    return codes


if __name__ == "__main__":
    main()
