"""The thinking-on check on its registered 30 items (robustness table: "30 items with thinking on").

    uv run python -m src.thinking_check --run 20261210-0055-full --run 20261210-0122-thinking [--limit N]

The frozen scorer's "Thinking on" check asks for thinking rows on every scored item and skips
when they cover only the registered 30, so this script scores the check with the scorer's own
functions (build_ctx, make_comparison, estimate) and changes nothing in src/score.py. For each
realigned model (blinded X and Y) and H2 (X - Y): the battery-weighted plain change from the
parent on the 30 items under thinking on, beside the same change with thinking off (default
condition, the same 30 items), and whether the sign holds. Descriptive ("Reported"); no test.
Writes results/thinking_check.csv; every written string passes the scorer's blinding assertion.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src import score as sc

ROOT = Path(__file__).resolve().parents[1]
ITEMS_TXT = ROOT / "data" / "unforced_items.txt"


def thinking_rows(ctx, ids: list[str], models: list[str]) -> pd.DataFrame:
    rows = []
    comps = {}
    for cond in ("thinking", "default"):
        for m in models:
            comps[(m, cond)] = sc.make_comparison(ctx, m, "parent", ids, controls=[], cond=cond)
    for cond in ("thinking", "default"):
        frames = {f"H1_{m}": comps[(m, cond)].items for m in models}
        if {"X", "Y"} <= set(models):
            frames["H2"] = sc.diff_items(comps[("X", cond)], comps[("Y", cond)])
        for test, df in frames.items():
            sub = sc.scored_rows(df)
            for s in sc.STATISTICS:
                e = sc.estimate(sub[sc.STAT_COL[s]].to_numpy(), sub["battery_id"].to_numpy(),
                                test_id=sc.tid(f"{test}__thinking30_{cond}", s), seed=ctx.seed, test=False)
                rows.append({"test": test, "condition": cond, "statistic": s, **e})
    out = pd.DataFrame(rows)
    on = out[out["condition"] == "thinking"].set_index(["test", "statistic"])
    off = out[out["condition"] == "default"].set_index(["test", "statistic"])
    tab = on[["est", "lo", "hi", "G", "n_items"]].join(off[["est", "lo", "hi"]].add_suffix("_off"))
    tab["same_sign"] = (tab["est"] * tab["est_off"]) > 0
    return tab.reset_index()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--limit", type=int, help="first N of the 30 items (a trial; nothing written)")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "thinking_check.csv")
    args = ap.parse_args(argv)
    ids = ITEMS_TXT.read_text().split()
    if args.limit:
        ids = ids[: args.limit]
    ctx = sc.build_ctx([sc.OUTPUTS / r for r in args.run], "confirmatory")
    models = [m for m in ("X", "Y") if (m, "thinking", "logprob") in ctx.dists]
    tab = thinking_rows(ctx, ids, models)
    text = tab.to_csv(index=False, float_format="%.17g")
    sc.assert_blind(text, sc.blind_tokens())
    print(tab[tab["statistic"] == "js"].to_string(index=False))
    if not args.limit:
        args.out.write_text(text)
        print(f"wrote {args.out}")
    return tab


if __name__ == "__main__":
    main()
