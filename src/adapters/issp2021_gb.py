"""ISSP 2021 Health and Health Care II, Great Britain (ZA8783, NatCen panel), all GB.

    uv run python -m src.adapters.issp2021_gb [--limit 5]

v53 (spelled V53 in the file) and v54 are height and weight, left out as in issp2021.

Weights are trimmed within two strata, Scotland and England and Wales (GB_REG), and each
stratum keeps its untrimmed WEIGHT_COM share of the total (decisions.md 8 Dec). Trimming
across Britain as a whole capped only English and Welsh respondents (all 64 capped cases),
which pushed the Scottish share from 8.6% to 9.3%, outside the 8 to 9% of Step 1.5.
Also reports the Scottish share (GB_REG), unweighted, with WEIGHT_COM and with the trimmed
weight (Step 1.5).
"""

import pandas as pd

from src.adapters.common import ROOT, ClassificationError, Source, run, trimmed_by_country

REGION_VAR = "GB_REG"
SCOTLAND_CODE = 1  # 'Scotland (GB)'; checked against the value labels in scottish_share
REGION_CODES = {1, 2, 3, 4, 5, 6}  # Scotland, four English region groups, Wales


def scotland_vs_rest(df: pd.DataFrame) -> pd.Series:
    """Trimming stratum per respondent: 'Scotland' or 'England and Wales'."""
    region = df[REGION_VAR]
    if not region.isin(REGION_CODES).all():
        bad = sorted(set(region[~region.isin(REGION_CODES)]))
        raise ClassificationError(f"{REGION_VAR} outside {sorted(REGION_CODES)}: {bad}")
    return region.eq(SCOTLAND_CODE).map({True: "Scotland", False: "England and Wales"})


SOURCE = Source(
    name="issp2021_gb",
    module="issp2021",
    path=ROOT / "data" / "raw" / "ZA8783_v1-0-0.data" / "SPSS" / "ZA8783_v1-0-0.sav",
    weight_var="WEIGHT_COM",
    country_var=None,
    country_codes={},
    fixed_country="GB",
    exclude_vars=frozenset({"v53", "v54"}),
    extra_vars=(REGION_VAR, "ScottishBoost"),
    trim_strata=scotland_vs_rest,
)


def scottish_shares(df: pd.DataFrame) -> tuple[float, float]:
    """Scottish share of the total weight: (WEIGHT_COM untrimmed, trimmed `weight`)."""
    is_scot = df[REGION_VAR] == SCOTLAND_CODE
    w = df[SOURCE.weight_var]
    trimmed, _, _ = trimmed_by_country(df, SOURCE.weight_var, SOURCE.trim_strata)
    return w[is_scot].sum() / w.sum(), trimmed[is_scot].sum() / trimmed.sum()


def scottish_share(df, meta):
    labels = meta.variable_value_labels[REGION_VAR]
    scotland = [code for code, label in labels.items() if label.lower().startswith("scotland")]
    if scotland != [SCOTLAND_CODE]:
        raise ValueError(f"expected Scotland at code {SCOTLAND_CODE} in {REGION_VAR}, found {scotland}")
    is_scot = df[REGION_VAR] == SCOTLAND_CODE
    boost = df["ScottishBoost"] == 1
    untrimmed, trimmed = scottish_shares(df)
    return "\n".join(
        [
            f"Scottish share ({REGION_VAR} == {SCOTLAND_CODE}, {labels[SCOTLAND_CODE]!r}):",
            f"  unweighted: {is_scot.sum()} / {len(df)} = {is_scot.mean():.1%}",
            f"  {SOURCE.weight_var}-weighted (untrimmed): {untrimmed:.4%}",
            f"  trimmed weight (within strata): {trimmed:.4%}",
            f"  Scottish boost cases (ScottishBoost == 1): {boost.sum()}",
        ]
    )


def main(argv=None):
    return run(SOURCE, argv, extra_report=scottish_share)


if __name__ == "__main__":
    main()
