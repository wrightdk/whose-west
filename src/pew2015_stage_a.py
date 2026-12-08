"""Stage A report for adding Pew 2015: UK-US distances, filters and battery counts.

    uv run python -m src.pew2015_stage_a [--limit 5]

Run only after the blind tags are saved (data/pew2015_tags.csv, data/pew2015_blind_tags.csv):
Dan's rule is that no UK-US distance is looked at before every Pew item is tagged.

Inputs: data/interim/pew2015.parquet and .codes.parquet, data/interim/regions/pew2015.parquet (src.adapters.pew2015),
data/pew2015_wording.csv (src.pew2015_wording), the two tag files, and data/items_v1.csv for the
current bank. Writes data/interim/pew2015_stage_a.csv (one row per Pew item) and prints the
report. Nothing in data/ outside data/interim/ is changed; items_v1.csv is read only.

Filters, as in src/filter_items.py: asked in both countries, at most 10 options, wording rule,
"Can't choose" gap <= 0.10 (Pew has no "Can't choose": its volunteered "Don't know" stands in,
dk_as_cc, as for EVS/WVS), and d_bc >= 0.10 or max_gap >= 0.10. Tag rule "both": confirmatory
needs both coders' (a)/(b).
"""

from __future__ import annotations

import argparse
import re

import numpy as np
import pandas as pd

from src.adapters.common import INTERIM, ROOT
from src.adapters.pew2015 import REGION_FILE
from src.build_distributions import distributions, items_table
from src.extract_wording import similarity

DATA = ROOT / "data"
CONF = {"a", "b"}


def load(limit: int | None = None):
    long = pd.read_parquet(INTERIM / "pew2015.parquet")
    codes = pd.read_parquet(INTERIM / "pew2015.codes.parquet")
    region = pd.read_parquet(REGION_FILE)
    if limit:
        keep = list(dict.fromkeys(long["var"]))[:limit]
        long, codes = long[long["var"].isin(keep)], codes[codes["var"].isin(keep)]
    return long, codes, region


def distances(long: pd.DataFrame, codes: pd.DataFrame) -> pd.DataFrame:
    items = items_table(distributions(long, codes), codes)
    items["cc_gap"] = (items["cc_share_gb"] - items["cc_share_us"]).abs()
    return items


def gb_only(long: pd.DataFrame, region: pd.DataFrame, drop: set[str]) -> pd.DataFrame:
    """The long table without UK respondents in the `drop` region groups."""
    out = set(region.loc[region["uk_region"].isin(drop), "respondent_id"])
    return long[~long["respondent_id"].isin(out)]


def nearest_existing(wording: pd.DataFrame, bank: pd.DataFrame) -> pd.DataFrame:
    """Each Pew item's most similar item in the current bank (word-set Dice of stem + item)."""
    bank_text = (bank["model_stem"].fillna("") + " " + bank["model_item"].fillna("")).tolist()
    ids = (bank["module"] + "_" + bank["var"]).tolist()
    rows = []
    for _, r in wording.iterrows():
        t = f"{r['model_stem']} {'' if pd.isna(r['model_item']) else r['model_item']}"
        s = [similarity(t, b) for b in bank_text]
        i = int(np.argmax(s))
        rows.append({"var": r["var"], "nearest_item": ids[i], "nearest_dice": s[i],
                     "nearest_group": bank["group"].iloc[i]})
    return pd.DataFrame(rows)


def build(limit: int | None = None) -> tuple[pd.DataFrame, dict]:
    long, codes, region = load(limit)
    wording = pd.read_csv(DATA / "pew2015_wording.csv")
    ours = pd.read_csv(DATA / "pew2015_tags.csv")
    blind = pd.read_csv(DATA / "pew2015_blind_tags.csv").rename(
        columns={"type": "type_blind", "theme": "theme_blind", "unsure": "blind_unsure", "reason": "blind_reason"})

    d = distances(long, codes)
    cols = ["var", "option_count", "n_eff_gb", "n_eff_us", "cc_share_gb", "cc_share_us", "cc_gap",
            "tvd", "max_gap", "d_js", "d_bc", "passes", "d_bc_untrimmed"]
    df = wording.merge(d[cols].rename(columns={"option_count": "data_option_count"}), on="var", how="inner")
    df = df.merge(ours, on=["module", "var", "battery_id"]).merge(blind[["var", "type_blind", "theme_blind", "blind_unsure", "blind_reason"]], on="var")

    checks = {}
    for label, drop in [("gb_excl_ni", {"NI"}), ("gb_known", {"NI", "unknown"})]:
        g = distances(gb_only(long, region, drop), codes)[["var", "d_bc", "max_gap", "cc_gap"]]
        df = df.merge(g.rename(columns={c: f"{c}_{label}" for c in ("d_bc", "max_gap", "cc_gap")}), on="var")
        checks[label] = int((~region["uk_region"].isin(drop)).sum())

    df["ours_ab"] = df["type_ours"].isin(CONF)
    df["blind_ab"] = df["type_blind"].isin(CONF)
    df["both_ab"] = df["ours_ab"] & df["blind_ab"]
    df["options_ok"] = df["option_count"].between(2, 10) & (df["option_count"] == df["data_option_count"])
    # wording rule: Pew's one master text differs between countries only in the country's name
    # and the fuel ('petrol' / 'gas'), which is vocabulary like spelling
    df["wording_ok"] = ~df["differs_detail"].fillna("").str.contains(r"^(?!GB 'petrol' / US 'gas'$).+", regex=True)
    df["cc_ok"] = df["cc_gap"].fillna(0) <= 0.10
    df["cc_ok_5"] = df["cc_gap"].fillna(0) <= 0.05
    df["filters_ok"] = df["options_ok"] & df["wording_ok"] & df["cc_ok"]
    df["confirmatory"] = df["filters_ok"] & df["passes"] & df["both_ab"]
    df["near_miss"] = df["filters_ok"] & df["both_ab"] & ~df["passes"] & (df["d_bc"] >= 0.05)
    df["control_candidate"] = df["filters_ok"] & ~df["passes"] & (df["d_bc"] < 0.05) & \
        df["type_ours"].isin({"a", "b", "c"}) & df["type_blind"].isin({"a", "b", "c"})
    for label in ("gb_excl_ni", "gb_known"):
        df[f"confirmatory_{label}"] = df["options_ok"] & df["wording_ok"] & \
            (df[f"cc_gap_{label}"].fillna(0) <= 0.10) & df["both_ab"] & \
            ((df[f"d_bc_{label}"] >= 0.10) | (df[f"max_gap_{label}"] >= 0.10))

    bank = pd.read_csv(DATA / "items_v1.csv")
    df = df.merge(nearest_existing(wording, bank), on="var", how="left")
    return df, checks


def battery_theme(g: pd.DataFrame) -> str:
    counts = g["item_theme"].value_counts()
    return counts.index[0]


def report(df: pd.DataFrame, checks: dict) -> str:
    lines = []
    conf = df[df["confirmatory"]]
    lines.append(f"Pew items asked of all UK and US respondents: {len(df)}; batteries {df['battery_id'].nunique()}")
    lines.append(f"tagged (a)/(b) by both coders: {int(df['both_ab'].sum())} items")
    lines.append(f"confirmatory (all filters, tag rule both): {len(conf)} items in {conf['battery_id'].nunique()} batteries")
    lines.append(f"near-miss: {int(df['near_miss'].sum())}; control candidates (a-c, d_bc < 0.05): {int(df['control_candidate'].sum())}")
    lines.append("")
    keep = ["var", "battery_id", "type_ours", "type_blind", "item_theme", "d_bc", "max_gap", "cc_gap",
            "passes", "cc_ok", "confirmatory", "d_bc_gb_excl_ni", "confirmatory_gb_excl_ni", "nearest_item", "nearest_dice"]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        lines.append(df.loc[df["both_ab"] | df["ours_ab"] | df["blind_ab"], keep].to_string(index=False))
    lines.append("")
    lines.append(f"GB-only checks: {checks}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int)
    args = ap.parse_args(argv)
    df, checks = build(args.limit)
    out = INTERIM / (f"limit{args.limit}/pew2015_stage_a.csv" if args.limit else "pew2015_stage_a.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(report(df, checks))
    print(f"wrote {out}")
    return df


if __name__ == "__main__":
    main()
