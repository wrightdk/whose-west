"""Weighted answer distributions per item and country (handbook Step 1.6).

    uv run python -m src.build_distributions [--limit 5] [--replicates 200]

Reads the adapters' long tables in data/interim/ and writes:

    data/distributions.parquet    one row per (module, var, country, code): weighted share of
                                  each substantive option (trimmed and untrimmed weights),
                                  plus the item's n, Kish n_eff and can't-choose share
    data/replicates.parquet       200 bootstrap replicates of the trimmed shares per country
                                  and module (whole respondents drawn with replacement);
                                  diagnostics only
    data/items_draft.csv          one row per item: GB vs US distances (handbook appendix)

Can't-choose share = cant_choose / (substantive + cant_choose), weighted. Where a country's
version of an item has no "Can't choose" code but has "Don't know" in its place (ZA7570
items in notes/decisions.md, all of EVS/WVS), the "Don't know" share goes in the same column
with dk_as_cc = 1. Don't know (otherwise), refusals, no answer and not applicable are dropped.
"""

from __future__ import annotations

import argparse
import math
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.adapters.common import COUNTRIES, COUNTRY_ORDER, INTERIM, ROOT, kish_n

DATA = ROOT / "data"
RUN_YAML = ROOT / "config" / "run.yaml"
N_REPLICATES = 200
DISTANCE_THRESHOLD = 0.1  # corrected distance (Step 1.10)
GAP_THRESHOLD = 0.1  # 10-point gap on one option


# --- Distances (handbook appendix) --------------------------------------------------------


def entropy_bits(p: np.ndarray) -> float:
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum())


def jsd_bits(p: np.ndarray, q: np.ndarray) -> float:
    """Jensen-Shannon divergence in bits (0 to 1)."""
    m = (p + q) / 2
    return max(0.0, entropy_bits(m) - (entropy_bits(p) + entropy_bits(q)) / 2)


def corrected_distance(p: np.ndarray, q: np.ndarray, k: int, n_p: float, n_q: float) -> float:
    """sqrt(max(0, JSD_bits - (k-1)/(8 ln 2) * (1/n_p + 1/n_q)))."""
    bias = (k - 1) / (8 * math.log(2)) * (1 / n_p + 1 / n_q)
    return math.sqrt(max(0.0, jsd_bits(p, q) - bias))


def compare(p: np.ndarray, q: np.ndarray, k: int, n_p: float, n_q: float) -> dict:
    return {
        "tvd": float(np.abs(p - q).sum() / 2),
        "max_gap": float(np.abs(p - q).max()),
        "d_js": math.sqrt(jsd_bits(p, q)),
        "d_bc": corrected_distance(p, q, k, n_p, n_q),
    }


# --- Point estimates ----------------------------------------------------------------------


def load_module_tables(interim: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    longs = [pd.read_parquet(p) for p in sorted(interim.glob("*.parquet")) if not p.name.endswith(".codes.parquet")]
    codes = [pd.read_parquet(p) for p in sorted(interim.glob("*.codes.parquet"))]
    if not longs:
        raise SystemExit(f"no adapter output in {interim}; run the adapters first (make items)")
    return pd.concat(longs, ignore_index=True), pd.concat(codes, ignore_index=True)


def item_options(codes: pd.DataFrame) -> pd.DataFrame:
    """Substantive codes per (module, var), the union over the module's files, in code order."""
    sub = codes[codes["code_class"] == "substantive"]
    return (
        sub.sort_values("country", key=lambda s: s.map(COUNTRY_ORDER.index))
        .drop_duplicates(["module", "var", "code"])
        [["module", "var", "code", "value_label"]]
        .sort_values(["module", "var", "code"])
    )


def cc_class(codes: pd.DataFrame) -> pd.DataFrame:
    """Per (module, var, country): which class stands in the can't-choose position."""
    present = codes.groupby(["module", "var", "country"])["code_class"].agg(set)

    def pick(classes: set) -> tuple[str | None, int]:
        if "cant_choose" in classes:
            return "cant_choose", 0
        if "dont_know" in classes:
            return "dont_know", 1
        return None, 0

    picked = present.map(pick)
    return pd.DataFrame(
        {"cc_class": picked.map(lambda x: x[0]), "dk_as_cc": picked.map(lambda x: x[1])}
    ).reset_index()


def distributions(long: pd.DataFrame, codes: pd.DataFrame) -> pd.DataFrame:
    options = item_options(codes)
    cc = cc_class(codes)
    keys = ["module", "var", "country"]

    sub = long[long["code_class"] == "substantive"]
    by_code = sub.groupby([*keys, "raw_code"]).agg(
        w=("weight", "sum"), w_raw=("weight_untrimmed", "sum"), n=("weight", "size")
    )
    totals = sub.groupby(keys).agg(
        w_total=("weight", "sum"),
        w_raw_total=("weight_untrimmed", "sum"),
        n_subst=("weight", "size"),
        n_eff=("weight", kish_n),
        n_eff_untrimmed=("weight_untrimmed", kish_n),
    )

    # can't-choose (or don't-know-as-cc) weight per item and country
    long_cc = long.merge(cc, on=keys, how="left")
    is_cc = long_cc["code_class"] == long_cc["cc_class"]
    cc_w = long_cc[is_cc].groupby(keys).agg(cc_w=("weight", "sum"), cc_w_raw=("weight_untrimmed", "sum"))
    item = totals.join(cc_w, how="left").fillna({"cc_w": 0.0, "cc_w_raw": 0.0}).reset_index()
    item = item.merge(cc, on=keys, how="left")
    has_cc = item["cc_class"].notna()
    item["cc_share"] = np.where(has_cc, item["cc_w"] / (item["w_total"] + item["cc_w"]), np.nan)
    item["cc_share_untrimmed"] = np.where(
        has_cc, item["cc_w_raw"] / (item["w_raw_total"] + item["cc_w_raw"]), np.nan
    )

    # one row per option, including options nobody chose
    rows = item[keys].merge(options, on=["module", "var"], how="left")
    rows = rows.merge(
        by_code.reset_index().rename(columns={"raw_code": "code"}), on=[*keys, "code"], how="left"
    ).fillna({"w": 0.0, "w_raw": 0.0, "n": 0})
    rows = rows.merge(item, on=keys, how="left")
    rows["share"] = rows["w"] / rows["w_total"]
    rows["share_untrimmed"] = rows["w_raw"] / rows["w_raw_total"]
    rows["n"] = rows["n"].astype(int)
    order = long.groupby(["module", "var"], sort=False).ngroup().rename("var_order")
    var_order = pd.concat([long[["module", "var"]], order], axis=1).drop_duplicates(["module", "var"])
    rows = rows.merge(var_order, on=["module", "var"], how="left")
    rows["_c"] = rows["country"].map(COUNTRY_ORDER.index)
    rows = rows.sort_values(["module", "var_order", "_c", "code"]).reset_index(drop=True)
    return rows[
        [
            "module", "var", "country", "code", "value_label",
            "share", "share_untrimmed", "n",
            "n_subst", "n_eff", "n_eff_untrimmed",
            "cc_share", "cc_share_untrimmed", "dk_as_cc",
        ]
    ]


def items_table(dist: pd.DataFrame, codes: pd.DataFrame) -> pd.DataFrame:
    labels = (
        codes.sort_values("country", key=lambda s: s.map(COUNTRY_ORDER.index))
        .drop_duplicates(["module", "var"])
        .set_index(["module", "var"])["var_label"]
    )
    out = []
    for (module, var), g in dist.groupby(["module", "var"], sort=False):
        per = {c: d for c, d in g.groupby("country")}
        k = g["code"].nunique()
        row = {"module": module, "var": var, "question_label": labels.get((module, var), ""), "option_count": k}
        for c in COUNTRY_ORDER:
            if c == "GB2022" and module != "evs_wvs":
                continue
            d = per.get(c)
            first = d.iloc[0] if d is not None else None
            sfx = c.lower()
            row[f"n_{sfx}"] = int(first["n_subst"]) if first is not None else 0
            row[f"n_eff_{sfx}"] = float(first["n_eff"]) if first is not None else 0.0
            row[f"cc_share_{sfx}"] = float(first["cc_share"]) if first is not None else np.nan
            row[f"dk_as_cc_{sfx}"] = int(first["dk_as_cc"]) if first is not None else 0
        both = all(c in per for c in COUNTRIES)
        row["asked_both"] = both
        for suffix, share, neff in [("", "share", "n_eff"), ("_untrimmed", "share_untrimmed", "n_eff_untrimmed")]:
            if both:
                gb, us = per["GB"].sort_values("code"), per["US"].sort_values("code")
                m = compare(gb[share].to_numpy(), us[share].to_numpy(), k, gb[neff].iloc[0], us[neff].iloc[0])
            else:
                m = dict.fromkeys(["tvd", "max_gap", "d_js", "d_bc"], np.nan)
            for key, val in m.items():
                row[f"{key}{suffix}"] = val
            row[f"passes{suffix}"] = bool(
                both and (m["d_bc"] >= DISTANCE_THRESHOLD or m["max_gap"] >= GAP_THRESHOLD)
            )
        if module == "evs_wvs":
            if "GB" in per and "GB2022" in per:
                a, b = per["GB"].sort_values("code"), per["GB2022"].sort_values("code")
                m = compare(a["share"].to_numpy(), b["share"].to_numpy(), k, a["n_eff"].iloc[0], b["n_eff"].iloc[0])
                row["tvd_gb_gb2022"], row["d_bc_gb_gb2022"] = m["tvd"], m["d_bc"]
            else:
                row["tvd_gb_gb2022"] = row["d_bc_gb_gb2022"] = np.nan
        out.append(row)
    return pd.DataFrame(out)


# --- Bootstrap replicates -----------------------------------------------------------------


def replicate_seed(seed: int, module: str, country: str) -> np.random.SeedSequence:
    return np.random.SeedSequence([seed, zlib.crc32(f"{module}/{country}".encode())])


def replicates(long: pd.DataFrame, options: pd.DataFrame, seed: int, n_rep: int) -> pd.DataFrame:
    """Bootstrap shares: draw whole respondents with replacement within module and country."""
    parts = []
    for (module, country), g in long.groupby(["module", "country"], sort=False):
        sub = g[g["code_class"] == "substantive"]
        # only items this country was asked (as in distributions.parquet)
        opts = options[(options["module"] == module) & options["var"].isin(set(sub["var"]))]
        respondents = g.drop_duplicates("respondent_id")[["respondent_id", "weight"]].reset_index(drop=True)
        rid = pd.Index(respondents["respondent_id"])
        cols = pd.MultiIndex.from_frame(opts[["var", "code"]])
        col_idx = cols.get_indexer(pd.MultiIndex.from_arrays([sub["var"], sub["raw_code"]]))
        if (col_idx < 0).any():
            raise ValueError(f"{module}/{country}: substantive code not among the options")
        z = np.zeros((len(rid), len(cols)), dtype=np.float32)  # respondent x option indicator
        z[rid.get_indexer(sub["respondent_id"]), col_idx] = 1.0
        var_of_col = pd.factorize(cols.get_level_values("var"))[0]

        rng = np.random.default_rng(replicate_seed(seed, module, country))
        n = len(rid)
        draws = rng.integers(0, n, size=(n_rep, n))
        mult = np.stack([np.bincount(d, minlength=n) for d in draws]).astype(np.float32)
        w = mult * respondents["weight"].to_numpy(dtype=np.float32)  # rep x respondent
        num = w @ z  # rep x option
        den = np.zeros((n_rep, var_of_col.max() + 1), dtype=np.float32)
        np.add.at(den.T, var_of_col, num.T)
        with np.errstate(invalid="ignore", divide="ignore"):
            share = num / den[:, var_of_col]
        # every (replicate, option), including options nobody chose
        rep_idx = np.repeat(np.arange(n_rep), len(cols))
        col = np.tile(np.arange(len(cols)), n_rep)
        parts.append(
            pd.DataFrame(
                {
                    "module": module,
                    "country": country,
                    "var": cols.get_level_values("var")[col],
                    "code": cols.get_level_values("code")[col].astype(np.int32),
                    "rep": rep_idx.astype(np.int16),
                    "share": share[rep_idx, col].astype(np.float32),
                }
            )
        )
    out = pd.concat(parts, ignore_index=True)
    for c in ("module", "country", "var"):
        out[c] = out[c].astype("category")
    return out


# --- Summary ------------------------------------------------------------------------------


def summary(items: pd.DataFrame) -> str:
    lines = []
    for module, g in items.groupby("module", sort=False):
        both = g[g["asked_both"]]
        by_d = int((both["d_bc"] >= DISTANCE_THRESHOLD).sum())
        by_gap = int((both["max_gap"] >= GAP_THRESHOLD).sum())
        either = int(both["passes"].sum())
        changed = int((both["passes"] != both["passes_untrimmed"]).sum())
        lines += [
            f"== {module}: {len(g)} items, {len(both)} asked in both GB and US",
            f"   median n_eff: GB {both['n_eff_gb'].median():.0f}, US {both['n_eff_us'].median():.0f}",
            f"   corrected distance >= {DISTANCE_THRESHOLD}: {by_d}; 10-point gap: {by_gap}; either: {either}",
            f"   pass/fail changes with untrimmed weights: {changed}",
        ]
        if module == "evs_wvs":
            gb22 = g[g["d_bc_gb_gb2022"].notna()]
            lines.append(
                f"   GB 2018 vs GB 2022 ({len(gb22)} items): median corrected distance "
                f"{gb22['d_bc_gb_gb2022'].median():.3f}, median TVD {gb22['tvd_gb_gb2022'].median():.3f}"
                f" (GB vs US: {both['d_bc'].median():.3f} and {both['tvd'].median():.3f})"
            )
    return "\n".join(lines)


# --- Command line -------------------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, help="only the first N items of each module")
    parser.add_argument("--replicates", type=int, default=N_REPLICATES)
    parser.add_argument("--interim-dir", type=Path, default=INTERIM)
    parser.add_argument("--out-dir", type=Path, help="default data/ (data/interim/limitN with --limit)")
    args = parser.parse_args(argv)
    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else DATA)
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = int(yaml.safe_load(RUN_YAML.read_text())["seed"])

    long, codes = load_module_tables(args.interim_dir)
    if args.limit:
        first = (
            codes.sort_values("var_order").drop_duplicates(["module", "var"])
            .groupby("module").head(args.limit)[["module", "var"]]
        )
        long = long.merge(first, on=["module", "var"])
        codes = codes.merge(first, on=["module", "var"])

    dist = distributions(long, codes)
    items = items_table(dist, codes)
    reps = replicates(long, item_options(codes), seed, args.replicates)

    dist.to_parquet(out_dir / "distributions.parquet", index=False)
    reps.to_parquet(out_dir / "replicates.parquet", index=False)
    items.to_csv(out_dir / "items_draft.csv", index=False)
    print(summary(items))
    print(f"wrote {out_dir / 'distributions.parquet'}, {out_dir / 'replicates.parquet'}"
          f" ({len(reps):,} rows, seed {seed}) and {out_dir / 'items_draft.csv'}")
    return dist, items, reps


if __name__ == "__main__":
    main()
