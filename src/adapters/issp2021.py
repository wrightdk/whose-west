"""ISSP 2021 Health and Health Care II (ZA8000), US only (Britain is in ZA8783).

    uv run python -m src.adapters.issp2021 [--limit 5]

v53 and v54 (height in cm, weight in kg) are measurements with no value labels for their
values, so they are left out.
"""

from src.adapters.common import ROOT, Source, distribution_report, run

SOURCE = Source(
    name="issp2021",
    module="issp2021",
    path=ROOT / "data" / "raw" / "ZA8000_v2-0-0.sav",
    weight_var="WEIGHT_COM",
    country_var="c_alphan",
    country_codes={"US": "US"},
    exclude_vars=frozenset({"v53", "v54"}),
    extra_vars=("INTLANG",),
)


def language_report(df, meta):
    return distribution_report(df, meta, "INTLANG")


def main(argv=None):
    return run(SOURCE, argv, extra_report=language_report)


if __name__ == "__main__":
    main()
