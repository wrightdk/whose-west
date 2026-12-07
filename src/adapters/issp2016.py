"""ISSP 2016 Role of Government V (ZA6900), GB and US.

    uv run python -m src.adapters.issp2016 [--limit 5]
"""

from src.adapters.common import ROOT, Source, run

SOURCE = Source(
    name="issp2016",
    module="issp2016",
    path=ROOT / "data" / "raw" / "ZA6900_v2-0-0.sav",
    weight_var="WEIGHT",
    country_var="c_alphan",
    country_codes={"GB-GBN": "GB", "US": "US"},
)


def main(argv=None):
    return run(SOURCE, argv)


if __name__ == "__main__":
    main()
