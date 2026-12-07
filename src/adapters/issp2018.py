"""ISSP 2018 Religion IV (ZA7570), GB and US.

    uv run python -m src.adapters.issp2018 [--limit 5]

The file has no language-of-interview variable, so US respondents who answered the
Spanish questionnaire can't be identified (see notes/decisions.md, ZA7570 Q3).
"""

from src.adapters.common import ROOT, Source, run

SOURCE = Source(
    name="issp2018",
    module="issp2018",
    path=ROOT / "data" / "raw" / "ZA7570_v2-1-0.sav",
    weight_var="WEIGHT",
    country_var="c_alphan",
    country_codes={"GB-GBN": "GB", "US": "US"},
)


def main(argv=None):
    return run(SOURCE, argv)


if __name__ == "__main__":
    main()
