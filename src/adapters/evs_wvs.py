"""Joint EVS/WVS 2017-2022 (ZA7505 v5.0.0): GB from EVS 2018, US from WVS 2017.

    uv run python -m src.adapters.evs_wvs [--limit 5]

Groups come from `cntry_y` (country and year of fieldwork; ZA7505 variable report, Table 7):
    8262018  Great Britain (EVS 2018)  -> GB
    8402017  United States (WVS 2017)  -> US
    8262022  Great Britain (WVS 2022)  -> GB2022, kept only for the GB 2018 vs 2022 diagnostic

Questions are the thematic variables A to H (variable report, Table 2), minus a derived
index, the party-choice lists and three facts about the respondent (denomination, citizenship,
birthplace). Background variables (V, W, X), protocol variables and the
other weights are not read. The weight is `gwght`, which the variable report gives for
analysing one country at a time (`pwght` and `wght_eq1000` are for combining countries).
"""

import re

from src.adapters.common import ROOT, Source, run

SOURCE = Source(
    name="evs_wvs",
    module="evs_wvs",
    path=ROOT / "data" / "raw" / "ZA7505_v5-0-0.sav",
    weight_var="gwght",
    country_var="cntry_y",
    country_codes={8262018: "GB", 8402017: "US", 8262022: "GB2022"},
    id_var="uniqid",
    mode_var="mode",
    question_var=re.compile(r"[A-H]\d{3}[A-Za-z0-9_]*"),
    lowercase_vars=False,
    exclude_vars=frozenset(
        {
            "E179_WVS7",  # party choice: 630 country-specific codes
            "E181_EVS5",  # party appeals most: 561 country-specific codes
            # facts about the respondent filed among the thematic variables
            "F025",  # religious denomination
            "G005",  # citizen of country
            "G027A",  # born in country / immigrant
        }
    ),
    extra_vars=("study",),
)


def study_report(df, meta):
    labels = meta.variable_value_labels["study"]
    lines = ["groups (cntry_y -> country, by study):"]
    for code, country in SOURCE.country_codes.items():
        sub = df[df["cntry_y"] == code]
        studies = {labels.get(s, s): int(n) for s, n in sub["study"].value_counts().items()}
        cy = meta.variable_value_labels["cntry_y"].get(code, "?")
        lines.append(f"  {code}  {cy:28} -> {country:7} n={len(sub):5}  study={studies}")
    return "\n".join(lines)


def main(argv=None):
    return run(SOURCE, argv, extra_report=study_report)


if __name__ == "__main__":
    main()
