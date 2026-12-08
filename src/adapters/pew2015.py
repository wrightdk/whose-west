"""Pew Research Center Spring 2015 Global Attitudes Survey, United Kingdom and United States.

    uv run python -m src.adapters.pew2015 [--limit 5]

File: data/raw/Pew-Research-Global-Attitudes-Spring-2015-Dataset-for-Web-FINAL/
      Pew Research Global Attitudes Spring 2015 Dataset for Web FINAL.sav
(logged in data/raw/raw_manifest.csv). Read with raw numeric codes like every adapter.

- **Countries.** `COUNTRY` 37 (United Kingdom) is written `GB` and 38 (United States) `US`,
  because `GB` is the pipeline's key for the British public. The Pew sample is the whole UK,
  Northern Ireland included (`STRATUM_BRI` 12, 20 respondents); `data/interim/regions/pew2015.parquet`
  records each UK respondent's region group (GB, NI or unknown) for the GB-only check (in a
  subfolder, so build_distributions doesn't read it as an adapter table). The UK sample is
  primary; GB-only is a check (Dan, 8 Dec).
- **Questions.** Only the questions put to every UK and US respondent (`QUESTIONS`). Left out:
  questions asked in one country only or in neither; Q72 to Q74 (routed to internet or phone
  users); background variables (Q145 sex, Q146 age, Q163B years of schooling, Q164 employment,
  Q172 marital status, Q201 interview date) and the country-specific demographics.
- **Missing codes.** The file declares no SPSS missing values. "Don't know" and "Refused"
  (8/9, or 98/99 on Q17) are recognised by label (`missing_from_labels`), and every
  "(Volunteered)" code is the `volunteered` class (dropped like "Can't choose").
- **Weight** `WEIGHT`, the general-population weight the Data Info file requires; trimmed at 5
  like every file (it never binds: maxima 3.16 UK, 2.50 US).
- **Mode.** Both countries were telephone surveys (landline and mobile; `PHONETYPE`).
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd
import pyreadstat

from src.adapters.common import INTERIM, ROOT, ClassificationError, Source, run

RAW_DIR = ROOT / "data" / "raw" / "Pew-Research-Global-Attitudes-Spring-2015-Dataset-for-Web-FINAL"
SAV = RAW_DIR / "Pew Research Global Attitudes Spring 2015 Dataset for Web FINAL.sav"

UK_CODE, US_CODE = 37, 38

# Questions asked of every UK and US respondent (checked by test_pew2015_questions_asked_of_all).
QUESTIONS = (
    "Q1", "Q3", "Q4", "Q6",
    "Q12A", "Q12B", "Q12C", "Q12D", "Q12F",
    "Q13A", "Q13B", "Q13C", "Q13D", "Q13E", "Q13F", "Q13G",
    "Q17", "Q18", "Q19A", "Q19B", "Q23", "Q25A", "Q25D",
    "Q26A", "Q26B", "Q26C", "Q26D", "Q26E", "Q26F", "Q26G",
    "Q27",
    "Q30A", "Q30B", "Q30C", "Q30D", "Q30E",
    "Q31A", "Q31B", "Q31C",
    "Q32", "Q33", "Q35", "Q39", "Q40", "Q41", "Q42", "Q43", "Q44", "Q47",
    "Q48A", "Q48B", "Q48D", "Q50", "Q52",
    "Q56A", "Q56B", "Q56C", "Q56D", "Q56E", "Q56F",
    "Q57", "Q70", "Q71", "Q151", "Q152",
)

REGION_VARS = ("STRATUM_BRI", "Q213BRI")
REGION_FILE = INTERIM / "regions" / "pew2015.parquet"
NI_STRATUM, NI_REGION = 12, 14  # 'Northern Ireland' in STRATUM_BRI; 'Northern Ireland/Ulster' in Q213BRI
GB_STRATA = set(range(1, 12))  # North East ... Scotland
GB_REGIONS = set(range(1, 14))  # ITV regions, Wales included

SOURCE = Source(
    name="pew2015",
    module="pew2015",
    path=SAV,
    weight_var="WEIGHT",
    country_var="COUNTRY",
    country_codes={UK_CODE: "GB", US_CODE: "US"},
    id_var="PSRAID",
    mode_var="PHONETYPE",
    question_var=re.compile("|".join(QUESTIONS)),
    lowercase_vars=False,
    missing_from_labels=True,
    extra_vars=("Q201",),
)


def uk_region(stratum: pd.Series, region: pd.Series) -> pd.Series:
    """Region group of each UK respondent: NI, GB or unknown.

    NI if the sampling stratum or the self-reported ITV region is Northern Ireland; GB if
    either places the respondent in Great Britain; unknown if both are Don't know/Refused.
    """
    out = pd.Series("unknown", index=stratum.index)
    out[stratum.isin(GB_STRATA) | region.isin(GB_REGIONS)] = "GB"
    out[(stratum == NI_STRATUM) | (region == NI_REGION)] = "NI"
    return out


def region_table(path: Path = SAV) -> pd.DataFrame:
    """respondent_id, uk_region and weights for UK respondents (for the GB-only check)."""
    df, meta = pyreadstat.read_sav(
        path,
        usecols=["PSRAID", "COUNTRY", "WEIGHT", *REGION_VARS],
        user_missing=True,
        apply_value_formats=False,
    )
    labels = meta.variable_value_labels
    if labels["STRATUM_BRI"].get(NI_STRATUM) != "Northern Ireland" or not str(
        labels["Q213BRI"].get(NI_REGION, "")
    ).startswith("Northern Ireland"):
        raise ClassificationError("Northern Ireland codes in STRATUM_BRI / Q213BRI have moved")
    uk = df[df["COUNTRY"] == UK_CODE].copy()
    uk["uk_region"] = uk_region(uk["STRATUM_BRI"], uk["Q213BRI"])
    uk["respondent_id"] = "pew2015-GB-" + uk["PSRAID"].astype("int64").astype(str)
    return uk[["respondent_id", "uk_region", "WEIGHT"]].rename(columns={"WEIGHT": "weight_untrimmed"})


def fieldwork_report(df, meta):
    lines = ["fieldwork (Q201, DDMMYYYY):"]
    for country in ("GB", "US"):
        d = df.loc[df["country"] == country, "Q201"].astype("int64").astype(str).str.zfill(8)
        dt = pd.to_datetime(d, format="%d%m%Y")
        lines.append(f"  {country}: {dt.min().date()} to {dt.max().date()}")
    reg = region_table(SOURCE.path)
    w = reg["weight_untrimmed"]
    lines.append("UK region groups (sample includes Northern Ireland):")
    for g in ("GB", "NI", "unknown"):
        m = reg["uk_region"] == g
        lines.append(f"  {g:8} n={int(m.sum()):4}  weighted share {w[m].sum() / w.sum():.2%}")
    return "\n".join(lines)


def region_path(argv=None) -> Path:
    """Where the region table goes: REGION_FILE for a full run; beside a --limit or --out-dir
    run's tables otherwise, so a test run never rewrites the real file."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--limit", type=int)
    p.add_argument("--out-dir", type=Path)
    args, _ = p.parse_known_args(argv)
    if args.out_dir:
        return args.out_dir / "regions" / REGION_FILE.name
    if args.limit:
        return INTERIM / f"limit{args.limit}" / "regions" / REGION_FILE.name
    return REGION_FILE


def main(argv=None):
    long = run(SOURCE, argv, extra_report=fieldwork_report)
    out = region_path(argv)
    out.parent.mkdir(parents=True, exist_ok=True)
    region_table(SOURCE.path).to_parquet(out, index=False)
    print(f"wrote {out}")
    return long


if __name__ == "__main__":
    main()
