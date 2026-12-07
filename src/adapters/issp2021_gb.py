"""ISSP 2021 Health and Health Care II, Great Britain (ZA8783, NatCen panel), all GB.

    uv run python -m src.adapters.issp2021_gb [--limit 5]

v53 (spelled V53 in the file) and v54 are height and weight, left out as in issp2021.
Also reports the Scottish share (GB_REG), unweighted and with WEIGHT_COM (Step 1.5).
"""

from src.adapters.common import ROOT, Source, run

SOURCE = Source(
    name="issp2021_gb",
    module="issp2021",
    path=ROOT / "data" / "raw" / "ZA8783_v1-0-0.data" / "SPSS" / "ZA8783_v1-0-0.sav",
    weight_var="WEIGHT_COM",
    country_var=None,
    country_codes={},
    fixed_country="GB",
    exclude_vars=frozenset({"v53", "v54"}),
    extra_vars=("GB_REG", "ScottishBoost"),
)

REGION_VAR = "GB_REG"


def scottish_share(df, meta):
    labels = meta.variable_value_labels[REGION_VAR]
    scotland = [code for code, label in labels.items() if label.lower().startswith("scotland")]
    if len(scotland) != 1:
        raise ValueError(f"expected one Scotland code in {REGION_VAR}, found {scotland}")
    code = scotland[0]
    is_scot = df[REGION_VAR] == code
    w = df[SOURCE.weight_var]
    boost = df["ScottishBoost"] == 1
    return "\n".join(
        [
            f"Scottish share ({REGION_VAR} == {code:g}, {labels[code]!r}):",
            f"  unweighted: {is_scot.sum()} / {len(df)} = {is_scot.mean():.1%}",
            f"  {SOURCE.weight_var}-weighted: {w[is_scot].sum() / w.sum():.1%}",
            f"  Scottish boost cases (ScottishBoost == 1): {boost.sum()}",
        ]
    )


def main(argv=None):
    return run(SOURCE, argv, extra_report=scottish_share)


if __name__ == "__main__":
    main()
