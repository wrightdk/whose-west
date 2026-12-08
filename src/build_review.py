"""Review workbook for the item tags and wording (handbook Step 1.7 to 1.9).

    uv run python -m src.build_review [--limit 5]

Reads data/wording.csv (with the draft tags merged in by src.extract_wording) and the
distances in data/items_draft.csv, and writes data/review.xlsx with three sheets:

    Decide        rows flagged "decision" or "borderline", grouped by battery, with empty
                  my_type and my_call columns
    Confirmatory  items that are confirmatory as tagged now: type (a) or (b), passes the
                  distance filter, passes the 10-point can't-choose rule, and not marked
                  "pilot pool only" in tag_note; with pages, PDF names and differs_detail,
                  and an empty wording_ok column
    All items     every item, with an empty read column

Prints the number of confirmatory items and batteries by module, as tagged and with every
"borderline" row tagged (c) instead.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from src.adapters.common import INTERIM, ROOT
from src.extract_wording import RAW, module_sources

MODULES = ["issp2016", "issp2018", "issp2021", "evs_wvs"]
CONFIRMATORY_TYPES = {"a", "b"}

DECIDE_COLUMNS = [
    "battery_id", "var", "model_wording", "model_options", "gb_wording", "us_wording",
    "d_bc", "passes", "proposed_type", "tag_note", "my_type", "my_call",
]
DETAIL_COLUMNS = ["page_gb", "page_us", "pdf_gb", "pdf_us", "differs_detail"]
CONFIRMATORY_COLUMNS = DECIDE_COLUMNS + DETAIL_COLUMNS + ["wording_ok"]
ALL_COLUMNS = DECIDE_COLUMNS + DETAIL_COLUMNS + ["read"]

WIDTHS = {
    "battery_id": 15, "var": 10, "model_wording": 55, "model_options": 38, "gb_wording": 55,
    "us_wording": 55, "d_bc": 7, "passes": 8, "proposed_type": 9, "tag_note": 40,
    "my_type": 9, "my_call": 30, "page_gb": 8, "page_us": 8, "pdf_gb": 24, "pdf_us": 24,
    "differs_detail": 45, "wording_ok": 11, "read": 7,
}


def _truthy(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def _join(*parts: str) -> str:
    return "\n".join(p for p in parts if p)


def _wording(stem: str, item: str, options: str) -> str:
    """Stem, item and (for the national versions) options on separate lines."""
    return _join(stem, item, f"Options: {options}" if options else "")


def battery_key(battery_id: str) -> tuple[int, int, str]:
    """Questionnaire order: module, then question number."""
    module, _, q = battery_id.rpartition("_")
    n = re.match(r"Q(\d+)", q)
    return (MODULES.index(module) if module in MODULES else len(MODULES),
            int(n.group(1)) if n else 0, battery_id)


def is_confirmatory(row: pd.Series, borderline_as_c: bool = False) -> bool:
    """Type (a) or (b), passes the distance filter and the 10-point can't-choose rule, and
    not marked 'pilot pool only'. With borderline_as_c, a 'borderline' row counts as (c)."""
    t = "c" if borderline_as_c and row["flag"] == "borderline" else row["type"]
    return (t in CONFIRMATORY_TYPES and _truthy(row["passes"]) and _truthy(row["cc_rule_pass"])
            and "pilot pool only" not in row["tag_note"].lower())


def load(wording: Path, items: Path) -> pd.DataFrame:
    w = pd.read_csv(wording, keep_default_na=False, dtype=str)
    missing = {"type", "flag", "tag_note"} - set(w.columns)
    if missing:
        raise SystemExit(f"{wording} has no {sorted(missing)} column: run "
                         "`uv run python -m src.extract_wording` with data/tags_draft.csv first")
    d = pd.read_csv(items, keep_default_na=False, dtype=str)[["module", "var", "d_bc", "passes"]]
    df = w.merge(d, on=["module", "var"], how="left", validate="one_to_one")
    if (df["passes"] == "").any() or df["passes"].isna().any():
        bad = df.loc[df["passes"].isna() | (df["passes"] == ""), ["module", "var"]]
        raise SystemExit(f"no distance in {items} for: {bad.values.tolist()}")
    df["d_bc"] = df["d_bc"].map(lambda v: round(float(v), 3) if v not in ("", None) else "")
    df["passes"] = df["passes"].map(_truthy)
    df["model_wording"] = [_join(s, i) for s, i in zip(df["model_stem"], df["model_item"])]
    df["gb_wording"] = [_wording(s, i, o) for s, i, o in
                        zip(df["stem_gb"], df["item_gb"], df["options_gb"])]
    df["us_wording"] = [_wording(s, i, o) for s, i, o in
                        zip(df["stem_us"], df["item_us"], df["options_us"])]
    df["proposed_type"] = df["type"]
    sources = module_sources()

    def pdf_name(module: str, country: str) -> str:
        p = getattr(sources[module], country)
        return str(p.relative_to(RAW)) if p.is_relative_to(RAW) else p.name

    df["pdf_gb"] = [pdf_name(m, "gb") for m in df["module"]]
    df["pdf_us"] = [pdf_name(m, "us") for m in df["module"]]
    for c in ("my_type", "my_call", "wording_ok", "read"):
        df[c] = ""
    df["_order"] = range(len(df))
    df["confirmatory"] = df.apply(is_confirmatory, axis=1)
    df["confirmatory_if_borderline_c"] = df.apply(is_confirmatory, axis=1, borderline_as_c=True)
    return df


def by_battery(df: pd.DataFrame) -> pd.DataFrame:
    """Batteries in questionnaire order, items in sheet order within each."""
    keys = df["battery_id"].map(battery_key)
    return df.assign(_key=keys).sort_values(["_key", "_order"]).drop(columns="_key")


def sheets(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    decide = by_battery(df[df["flag"].isin(["decision", "borderline"])])
    confirmatory = by_battery(df[df["confirmatory"]])
    return {
        "Decide": decide[DECIDE_COLUMNS],
        "Confirmatory": confirmatory[CONFIRMATORY_COLUMNS],
        "All items": df[ALL_COLUMNS],
    }


def write_xlsx(tables: dict[str, pd.DataFrame], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    wb.remove(wb.active)
    wrap = Alignment(wrap_text=True, vertical="top")
    head_fill = PatternFill("solid", fgColor="D9E1F2")
    band_fill = PatternFill("solid", fgColor="F2F2F2")
    entry_fill = PatternFill("solid", fgColor="FFF2CC")  # columns for Dan to fill in
    for name, table in tables.items():
        ws = wb.create_sheet(name)
        cols = list(table.columns)
        ws.append(cols)
        band, prev = False, None
        for _, r in table.iterrows():
            ws.append([r[c] for c in cols])
            if r["battery_id"] != prev:
                band, prev = not band, r["battery_id"]
            if band:  # alternate shading per battery, so batteries read as groups
                for cell in ws[ws.max_row]:
                    cell.fill = band_fill
        for j, c in enumerate(cols, start=1):
            letter = ws.cell(row=1, column=j).column_letter
            ws.column_dimensions[letter].width = WIDTHS.get(c, 12)
            for cell in ws[letter]:
                cell.alignment = wrap
            head = ws.cell(row=1, column=j)
            head.font = Font(bold=True)
            head.fill = entry_fill if c in ("my_type", "my_call", "wording_ok", "read") else head_fill
        if "my_type" in cols and ws.max_row > 1:
            dv = DataValidation(type="list", formula1='"a,b,c,d,e"', allow_blank=True)
            letter = ws.cell(row=1, column=cols.index("my_type") + 1).column_letter
            dv.add(f"{letter}2:{letter}{ws.max_row}")
            ws.add_data_validation(dv)
        ws.freeze_panes = "C2"  # header row, and battery_id and var
        ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def counts(df: pd.DataFrame, column: str) -> pd.DataFrame:
    c = df[df[column]]
    out = pd.DataFrame({
        "items": c.groupby("module").size(),
        "batteries": c.groupby("module")["battery_id"].nunique(),
    }).reindex([m for m in MODULES if m in set(df["module"])]).fillna(0).astype(int)
    out.loc["total"] = [len(c), c["battery_id"].nunique()]
    return out


def main(argv: list[str] | None = None) -> dict[str, pd.DataFrame]:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, help="first N items of the wording sheet")
    ap.add_argument("--wording", type=Path, default=ROOT / "data" / "wording.csv")
    ap.add_argument("--items", type=Path, default=ROOT / "data" / "items_draft.csv")
    ap.add_argument("--out-dir", type=Path, help="default data/ (data/interim/limitN with --limit)")
    args = ap.parse_args(argv)
    out_dir = args.out_dir or (INTERIM / f"limit{args.limit}" if args.limit else ROOT / "data")
    out_dir.mkdir(parents=True, exist_ok=True)
    df = load(args.wording, args.items)
    if args.limit:
        df = df.head(args.limit)
    tables = sheets(df)
    write_xlsx(tables, out_dir / "review.xlsx")
    for name, t in tables.items():
        print(f"{name}: {len(t)} rows")
    print("\nConfirmatory as tagged now:")
    print(counts(df, "confirmatory").to_string())
    print("\nConfirmatory if every 'borderline' row were tagged (c):")
    print(counts(df, "confirmatory_if_borderline_c").to_string())
    print(f"\nWrote {out_dir / 'review.xlsx'}")
    return tables


if __name__ == "__main__":
    main()
