"""Pew 2015 shares for Great Britain only, for the "Pew: Great Britain only" check (reported).

    uv run python -m src.pew_gb_only [--limit 5]

Reads the Step 1 Pew adapter's tables (data/interim/pew2015.parquet and .codes.parquet) and its
region table (data/interim/regions/pew2015.parquet), keeps the UK respondents of each variant,
and builds the shares with build_distributions.distributions(), exactly as for the primary table.
Writes aggregated shares only to data/pew2015_gb_only.parquet (no respondent-level output):

- `no_ni`: the UK sample without Northern Ireland (unknown region kept);
- `known`: without Northern Ireland and without the unknown-region respondents.

The trimmed weights are the adapter's (trimmed on the whole UK sample; the cap never binds for
Pew, decisions.md "Pew 2015 added"). The US rows are unchanged and not written.
"""

from __future__ import annotations

import argparse

import pandas as pd

from src.adapters.common import INTERIM, ROOT
from src.build_distributions import distributions

OUT = ROOT / "data" / "pew2015_gb_only.parquet"
VARIANTS = {"no_ni": {"GB", "unknown"}, "known": {"GB"}}


def gb_only(long: pd.DataFrame, codes: pd.DataFrame, regions: pd.DataFrame) -> pd.DataFrame:
    reg = dict(zip(regions["respondent_id"], regions["uk_region"]))
    out = []
    for name, keep in VARIANTS.items():
        gb = long[long["country"] == "GB"]
        gb = gb[gb["respondent_id"].map(reg).isin(keep)]
        d = distributions(gb, codes[codes["country"] == "GB"])
        d.insert(0, "variant", name)
        out.append(d)
    return pd.concat(out, ignore_index=True)


def main(argv=None) -> pd.DataFrame:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, help="first N questions only (a trial run; nothing written)")
    args = ap.parse_args(argv)
    long = pd.read_parquet(INTERIM / "pew2015.parquet")
    codes = pd.read_parquet(INTERIM / "pew2015.codes.parquet")
    regions = pd.read_parquet(INTERIM / "regions" / "pew2015.parquet")
    if args.limit:
        keep = list(dict.fromkeys(long["var"]))[: args.limit]
        long, codes = long[long["var"].isin(keep)], codes[codes["var"].isin(keep)]
    d = gb_only(long, codes, regions)
    for name in VARIANTS:
        n = d[d["variant"] == name].drop_duplicates("var")["n_subst"]
        print(f"{name}: {d[d['variant'] == name]['var'].nunique()} questions, median n {n.median():.0f}")
    if not args.limit:
        d.to_parquet(OUT, index=False)
        print(f"wrote {OUT.relative_to(ROOT)}")
    return d


if __name__ == "__main__":
    main()
