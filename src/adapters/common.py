"""Shared code for the ISSP adapters (handbook Step 1.4).

Each adapter reads one SPSS file with raw numeric codes (pyreadstat, user_missing=True,
apply_value_formats=False), keeps GB and US respondents and the substantive question
variables (plain v1, v2, ...), and writes:

    data/interim/{name}.parquet         long table: respondent_id, module, country, var,
                                        raw_code, code_class, weight
    data/interim/{name}.codes.parquet   per-file code table, used to build the mapping
    data/mapping_{module}.csv           one row per (var, code), for checking against the
                                        variable reports

Every code gets a code_class from its value label, never from its number, because missing
codes differ between files (8/9 and 98/99 in 2016 and 2018; negative codes in 2021). The
class must also agree with the file's own SPSS missing-value declaration. Anything that
can't be classified, or that disagrees, stops the run.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[2]
INTERIM = ROOT / "data" / "interim"
MAPPING_DIR = ROOT / "data"

COUNTRIES = ("GB", "US")
CODE_CLASSES = (
    "substantive",
    "cant_choose",
    "dont_know",
    "refused",
    "no_answer",
    "not_applicable",
)
QUESTION_VAR = re.compile(r"[vV]\d+")  # v1, v2, ... (ZA8783 spells one of them V53)


class ClassificationError(ValueError):
    """A label or code that can't be classified safely. Never caught inside the adapters."""


# --- Classifying value labels -------------------------------------------------------------

# Matched (as a full match, case-insensitive) against the main part of a label: the text
# before any ";" (ISSP appends country notes after it) and after any country prefix.
MISSING_LABELS: list[tuple[str, re.Pattern]] = [
    (cls, re.compile(pattern, re.I))
    for cls, pattern in [
        ("cant_choose", r"can't choose"),
        ("dont_know", r"(i )?don't know"),
        ("refused", r"refused"),
        ("no_answer", r"no answer(,.*)?"),  # incl. "No answer, no second most influence"
        ("no_answer", r"missing answer"),  # ZA8783 (NatCen web panel), code -11
        ("not_applicable", r"not applicable"),
        ("not_applicable", r"nap\b.*"),  # "NAP (HU: ...)", "NAP, no mother, ..."
        ("not_applicable", r"nav\b.*"),  # not asked in the listed countries
        ("not_available", r"not available\b.*"),
    ]
]

# Labels that only count as missing when the file declares the code as SPSS user-missing.
# (ZA7570 has "This does not apply to me" as a real answer option, at a non-missing code.)
NONSTANDARD_MISSING: dict[str, str] = {
    "does not apply": "not_applicable",
    "did not need medical treatment": "not_applicable",
    "i do not have access to the internet": "not_applicable",
    "can't say/ can't remember": "dont_know",
}

COUNTRY_PREFIX = re.compile(r"^([A-Z]{2}(?:\s*,\s*[A-Z]{2})*)\s*:\s*(.*)$")


def _normalise(label: str) -> str:
    return re.sub(r"\s+", " ", label.replace("’", "'").replace("‘", "'")).strip()


def split_label(label: str) -> tuple[list[str] | None, str]:
    """(countries the label is restricted to, or None; main text).

    "No answer; GE: Refused" -> (None, "No answer")
    "AT, CZ, US: Not available" -> (["AT", "CZ", "US"], "Not available")
    """
    main = _normalise(label).split(";", 1)[0].strip()
    m = COUNTRY_PREFIX.match(main)
    if m:
        return [c.strip() for c in m.group(1).split(",")], m.group(2).strip()
    return None, main


def classify_label(label: str, user_missing: bool) -> str:
    """Code class of one value label. Raises ClassificationError if it can't be classified.

    user_missing: whether the file declares this code as SPSS user-missing.
    """
    countries, text = split_label(label)
    foreign_only = countries is not None and not set(countries) & set(COUNTRIES)

    cls = None
    for name, pattern in MISSING_LABELS:
        if pattern.fullmatch(text):
            cls = "not_applicable" if name == "not_available" else name
            break
    if cls is None and user_missing:
        cls = NONSTANDARD_MISSING.get(text.lower())
        if cls is None and foreign_only:
            # A code only another country uses ("HU: Not religious"). The adapter checks
            # that no GB or US respondent has it.
            cls = "not_applicable"
    if cls is None:
        if user_missing:
            raise ClassificationError(f"user-missing code with an unrecognised label: {label!r}")
        return "substantive"
    if not user_missing:
        raise ClassificationError(
            f"label {label!r} looks like {cls} but the code is not declared missing"
        )
    return cls


# --- Reading one file ---------------------------------------------------------------------


@dataclass(frozen=True)
class Source:
    name: str  # adapter name, also the output file stem: issp2016, issp2021_gb, ...
    module: str  # issp2016, issp2018, issp2021
    path: Path
    weight_var: str
    country_var: str | None  # c_alphan in the integrated files; None if single-country
    country_codes: dict[str, str]  # value of country_var -> GB / US
    fixed_country: str | None = None  # for single-country files
    exclude_vars: frozenset[str] = field(default_factory=frozenset)  # by lower-case name
    extra_vars: tuple[str, ...] = ()  # read for the adapter's own report


def _is_user_missing(meta, var: str, code: float) -> bool:
    return any(r["lo"] <= code <= r["hi"] for r in meta.missing_ranges.get(var, []))


def question_vars(meta, exclude: frozenset[str]) -> list[str]:
    """Plain vN variables (original spelling), in file order, minus the excluded ones."""
    return [
        v
        for v in meta.column_names
        if QUESTION_VAR.fullmatch(v) and v.lower() not in exclude
    ]


def read_source(src: Source, limit: int | None = None):
    """Read the file. Returns (wide GB/US dataframe, metadata, question vars in file order)."""
    _, meta = pyreadstat.read_sav(src.path, metadataonly=True, user_missing=True)
    qvars = question_vars(meta, src.exclude_vars)
    if limit is not None:
        qvars = qvars[:limit]
    id_vars = ["CASEID", src.weight_var, *([src.country_var] if src.country_var else [])]
    usecols = list(dict.fromkeys([*id_vars, "MODE", *src.extra_vars, *qvars]))
    df, meta = pyreadstat.read_sav(
        src.path, usecols=usecols, user_missing=True, apply_value_formats=False
    )

    if src.country_var:
        df = df[df[src.country_var].isin(src.country_codes)].copy()
        df["country"] = df[src.country_var].map(src.country_codes)
    else:
        df["country"] = src.fixed_country
    expected = set(src.country_codes.values()) if src.country_var else {src.fixed_country}
    missing = expected - set(df["country"])
    if missing:
        raise ClassificationError(f"{src.name}: no respondents for {sorted(missing)}")
    return df, meta, qvars


def respondent_ids(df: pd.DataFrame, module: str) -> pd.Series:
    caseid = df["CASEID"]
    if caseid.dtype.kind == "f":
        if not (caseid == caseid.round()).all():
            raise ClassificationError("CASEID has non-integer values")
        caseid = caseid.astype("int64")
    ids = module + "-" + df["country"] + "-" + caseid.astype(str)
    if ids.duplicated().any():
        raise ClassificationError(f"duplicate respondent ids: {ids[ids.duplicated()].head().tolist()}")
    return ids


def code_table(src: Source, df: pd.DataFrame, meta, qvars: Sequence[str]) -> pd.DataFrame:
    """One row per (var, code, country): labelled codes plus any code seen in GB/US data."""
    rows = []
    for var in qvars:
        labels = meta.variable_value_labels.get(var, {})
        counts = {c: df.loc[df["country"] == c, var].value_counts() for c in COUNTRIES}
        observed = set().union(*(s.index for s in counts.values()))
        if df[var].isna().any():
            raise ClassificationError(f"{src.name} {var}: system-missing values")
        for code in sorted(set(labels) | observed):
            if code != int(code):
                raise ClassificationError(f"{src.name} {var}: non-integer code {code}")
            if code not in labels:
                raise ClassificationError(f"{src.name} {var}: code {code:g} has no value label")
            label = labels[code]
            try:
                cls = classify_label(label, _is_user_missing(meta, var, code))
            except ClassificationError as e:
                raise ClassificationError(f"{src.name} {var} code {code:g}: {e}") from None
            countries, _ = split_label(label)
            foreign_only = countries is not None and not set(countries) & set(COUNTRIES)
            for country in COUNTRIES:
                n = int(counts[country].get(code, 0))
                if n and foreign_only:
                    raise ClassificationError(
                        f"{src.name} {var} code {code:g} ({label!r}) is for {countries} "
                        f"but {n} {country} respondents have it"
                    )
                if country not in set(df["country"]):
                    continue
                rows.append(
                    {
                        "module": src.module,
                        "source": src.name,
                        "country": country,
                        "var": var.lower(),
                        "var_label": meta.column_names_to_labels.get(var) or "",
                        "code": int(code),
                        "value_label": label,
                        "code_class": cls,
                        "spss_missing": _is_user_missing(meta, var, code),
                        "n": n,
                    }
                )
    return pd.DataFrame(rows)


def long_table(src: Source, df: pd.DataFrame, qvars: Sequence[str], codes: pd.DataFrame) -> pd.DataFrame:
    weights = df[src.weight_var]
    if weights.isna().any() or (weights <= 0).any():
        raise ClassificationError(f"{src.name}: missing or non-positive {src.weight_var}")
    base = pd.DataFrame(
        {
            "respondent_id": respondent_ids(df, src.module),
            "module": src.module,
            "country": df["country"],
            "weight": weights.astype("float64"),
        }
    )
    long = (
        pd.concat([base, df[list(qvars)].rename(columns=str.lower)], axis=1)
        .melt(id_vars=list(base.columns), var_name="var", value_name="raw_code")
    )
    long["raw_code"] = long["raw_code"].astype("int64")
    classes = codes[["country", "var", "code", "code_class"]].rename(columns={"code": "raw_code"})
    long = long.merge(classes, on=["country", "var", "raw_code"], how="left", validate="many_to_one")
    if long["code_class"].isna().any():
        raise ClassificationError(f"{src.name}: rows without a code class")
    cols = ["respondent_id", "module", "country", "var", "raw_code", "code_class", "weight"]
    return long[cols].sort_values(["var", "respondent_id"], kind="stable").reset_index(drop=True)


def write_mapping(module: str, interim_dir: Path, mapping_dir: Path) -> Path:
    """data/mapping_{module}.csv from every code table of that module found in interim_dir.

    GB and US columns are separate because in 2021 they come from different files, whose
    labels (and so possibly classes) can differ.
    """
    parts = [pd.read_parquet(p) for p in sorted(interim_dir.glob("*.codes.parquet"))]
    codes = pd.concat(parts)
    codes = codes[codes["module"] == module]
    wide = codes.pivot_table(
        index=["var", "code"],
        columns="country",
        values=["var_label", "value_label", "code_class", "n"],
        aggfunc="first",
    )
    wide.columns = [f"{field}_{country.lower()}" for field, country in wide.columns]
    for c in COUNTRIES:
        for field in ("var_label", "value_label", "code_class", "n"):
            if f"{field}_{c.lower()}" not in wide.columns:
                wide[f"{field}_{c.lower()}"] = pd.NA
    wide = wide.reset_index()
    wide["_order"] = wide["var"].str[1:].astype(int)
    wide = wide.sort_values(["_order", "code"]).drop(columns="_order")
    wide["n_gb"] = wide["n_gb"].fillna(0).astype(int)
    wide["n_us"] = wide["n_us"].fillna(0).astype(int)
    out = wide[
        [
            "var", "code",
            "value_label_gb", "value_label_us",
            "code_class_gb", "code_class_us",
            "n_gb", "n_us",
            "var_label_gb", "var_label_us",
        ]
    ]
    path = mapping_dir / f"mapping_{module}.csv"
    out.to_csv(path, index=False)
    return path


# --- Weights and mode report --------------------------------------------------------------


def kish_n(w: pd.Series) -> float:
    return float(w.sum() ** 2 / (w**2).sum())


def weight_report(src: Source, df: pd.DataFrame) -> str:
    lines = [f"weights ({src.weight_var}):"]
    lines.append(f"  {'country':7} {'n':>6} {'min':>8} {'max':>8} {'mean':>8} {'Kish n':>9}")
    for country, w in df.groupby("country")[src.weight_var]:
        lines.append(
            f"  {country:7} {len(w):>6} {w.min():>8.4f} {w.max():>8.4f} {w.mean():>8.4f} {kish_n(w):>9.1f}"
        )
    return "\n".join(lines)


def distribution_report(df: pd.DataFrame, meta, var: str) -> str:
    labels = meta.variable_value_labels.get(var, {})
    lines = [f"{var} ({meta.column_names_to_labels.get(var)}):"]
    for country, sub in df.groupby("country"):
        counts = sub[var].value_counts().sort_index()
        lines.append(f"  {country} (n={len(sub)})")
        for code, n in counts.items():
            share = n / len(sub)
            lines.append(f"    {code:>5g}  {n:>5}  {share:6.1%}  {labels.get(code, '(no label)')}")
    return "\n".join(lines)


# --- Command line -------------------------------------------------------------------------


def run(src: Source, argv: Sequence[str] | None = None, extra_report=None) -> pd.DataFrame:
    parser = argparse.ArgumentParser(description=f"ISSP adapter: {src.name} ({src.path.name})")
    parser.add_argument("--limit", type=int, help="only the first N question variables")
    parser.add_argument("--out-dir", type=Path, help="default data/interim (data/interim/limitN with --limit)")
    parser.add_argument("--mapping-dir", type=Path, help="default data/ (the out dir with --limit)")
    args = parser.parse_args(argv)

    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else INTERIM)
    mapping_dir = args.mapping_dir or (out_dir if args.limit else MAPPING_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    mapping_dir.mkdir(parents=True, exist_ok=True)

    df, meta, qvars = read_source(src, args.limit)
    codes = code_table(src, df, meta, qvars)
    long = long_table(src, df, qvars, codes)

    long.to_parquet(out_dir / f"{src.name}.parquet", index=False)
    codes.to_parquet(out_dir / f"{src.name}.codes.parquet", index=False)
    mapping = write_mapping(src.module, out_dir, mapping_dir)

    print(f"== {src.name}: {src.path.relative_to(ROOT) if src.path.is_relative_to(ROOT) else src.path}")
    print(f"question vars: {len(qvars)} ({qvars[0]} to {qvars[-1]}); rows: {len(long)}")
    print("code classes:", long["code_class"].value_counts().to_dict())
    print(weight_report(src, df))
    print(distribution_report(df, meta, "MODE"))
    if extra_report:
        print(extra_report(df, meta))
    print(f"wrote {out_dir / (src.name + '.parquet')} and {mapping}")
    return long
