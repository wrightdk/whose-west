"""The thinking-on check on its registered 30 items (robustness table: "30 items with thinking on").

    uv run python -m src.thinking_check --run 20261210-0055-full --run 20261210-0122-thinking \
        --run 20261210-1029-thinking [--limit N]

The frozen scorer's "Thinking on" check asks for thinking rows on every scored item and skips
when they cover only the registered 30, so this script scores the check with the scorer's own
functions (build_ctx, make_comparison, estimate) and changes nothing in src/score.py. For each
comparison whose two models both have thinking rows (X and Y against the parent, H2 = X - Y,
H4 = Arete-27B against its Qwen parent, and the comparators heretic and sft_comparator against
the parent, named as the scorer names them): the battery-weighted plain change on the 30 items
under thinking on, beside the same change with thinking off (default condition, the same 30
items), and whether the sign holds. Descriptive ("Reported"); no test. Writes
results/thinking_check.csv; every written string passes the scorer's blinding assertion.

Thinking-off baselines (Neon N3, 12 Dec). The thinking prompts are wording w1 in the first
ordering only, so the main thinking-off baseline uses the same prompts (`est_off`, `lo_off`,
`hi_off`, `same_sign`). The all-prompt baseline (all three wordings, both orderings), the only one
before 12 Dec, is kept beside it (`est_off_all`, `lo_off_all`, `hi_off_all`, `same_sign_all`).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src import score as sc

ROOT = Path(__file__).resolve().parents[1]
ITEMS_TXT = ROOT / "data" / "unforced_items.txt"


# (test name, model, parent), in the scorer's names and order
COMPARISONS = [("H1_X", "X", "parent"), ("H1_Y", "Y", "parent"), ("H4", "arete", "arete_parent"),
               ("H1_heretic", "heretic", "parent"), ("H1_sft_comparator", "sft_comparator", "parent")]


def comparisons(have: set[str]) -> list[tuple[str, str, str]]:
    """The comparisons whose model and parent both have thinking rows."""
    return [c for c in COMPARISONS if {c[1], c[2]} <= set(have)]


# Valid-mass figures are given only for these: printed under X and Y they could be matched to
# check_outputs' named report and reveal the mapping.
UNBLINDED = ("H4", "H1_heretic", "H1_sft_comparator")


def thinking_vm(ctx, ids: list[str]) -> pd.DataFrame:
    """Item-mean valid mass with thinking on (item x model), over the 30 items."""
    t = ctx.table[(ctx.table["condition"] == "thinking") & (ctx.table["method"] == "logprob")
                  & ctx.table["item_id"].isin(ids)]
    return t.groupby(["item_id", "model"])["valid_mass"].mean().unstack("model")


def low_vm_items(vm: pd.DataFrame, ids: list[str], models: tuple[str, ...]) -> list[str]:
    """Items whose thinking item-mean valid mass is below the scorer's item bar (0.5) for any of models."""
    return [i for i in ids if any(i in vm.index and vm.at[i, m] < sc.VM_ITEM_MIN for m in models)]


def matched_dists(ctx) -> dict:
    """Default-condition item distributions from the same wordings and orderings as the thinking prompts."""
    t = ctx.table[ctx.table["condition"] == "thinking"]
    wordings = sorted(set(t["wording"]))
    if not set(t["ordering"]) <= {"fwd", "perm_0"}:
        raise ValueError(f"thinking prompts use orderings {sorted(set(t['ordering']))}, not the first ordering only")
    return sc.item_distributions(ctx.table, ctx.V, wordings=wordings, orderings="first")


def thinking_rows(ctx, ids: list[str], comps_wanted: list[tuple[str, str, str]]) -> pd.DataFrame:
    """Per comparison, the estimate on the 30 items with thinking on and off. For the unblinded
    comparisons (H4 and the comparators) it also gives the model's mean valid mass with thinking on,
    the number of items below the scorer's 0.5 item bar (model or parent), and, where there are any,
    the same estimate with those items left out (`<test>__vm_low_out`, descriptive)."""
    rows = []
    comps = {}
    matched = matched_dists(ctx)
    for cond in ("thinking", "default", "default_matched"):
        for test, m, parent in comps_wanted:
            if cond == "default_matched":
                comps[(test, cond)] = sc.make_comparison(ctx, m, parent, ids, controls=[], cond="default",
                                                         dists=matched)
            else:
                comps[(test, cond)] = sc.make_comparison(ctx, m, parent, ids, controls=[], cond=cond)
    tests = [c[0] for c in comps_wanted]
    vm = thinking_vm(ctx, ids)
    extra, subsets = {}, {}
    for test, m, parent in comps_wanted:
        if test in UNBLINDED:
            low = low_vm_items(vm, ids, (m, parent))
            info = {"vm_model_on": float(vm[m].mean()), "vm_low_items": len(low)}
            extra[test] = info
            if low and len(low) < len(ids):
                subsets[f"{test}__vm_low_out"] = (test, [i for i in ids if i not in low])
                extra[f"{test}__vm_low_out"] = info
    for cond in ("thinking", "default", "default_matched"):
        frames = {}
        for test in tests:
            frames[test] = (comps[(test, cond)].items, None)
            if test == "H1_Y" and "H1_X" in tests:
                frames["H2"] = (sc.diff_items(comps[("H1_X", cond)], comps[("H1_Y", cond)]), None)
        for name, (base, keep) in subsets.items():
            frames[name] = (comps[(base, cond)].items, keep)
        for test, (df, keep) in frames.items():
            sub = sc.scored_rows(df, keep)
            for s in sc.STATISTICS:
                e = sc.estimate(sub[sc.STAT_COL[s]].to_numpy(), sub["battery_id"].to_numpy(),
                                test_id=sc.tid(f"{test}__thinking30_{cond}", s), seed=ctx.seed, test=False)
                rows.append({"test": test, "condition": cond, "statistic": s, **e})
    out = pd.DataFrame(rows)
    on = out[out["condition"] == "thinking"].set_index(["test", "statistic"])
    off = out[out["condition"] == "default_matched"].set_index(["test", "statistic"])
    off_all = out[out["condition"] == "default"].set_index(["test", "statistic"])
    tab = on[["est", "lo", "hi", "G", "n_items"]].join(off[["est", "lo", "hi"]].add_suffix("_off"))
    tab["same_sign"] = (tab["est"] * tab["est_off"]) > 0
    tab = tab.join(off_all[["est", "lo", "hi"]].add_suffix("_off_all"))
    tab["same_sign_all"] = (tab["est"] * tab["est_off_all"]) > 0
    tab = tab.reset_index()
    for col in ("vm_model_on", "vm_low_items"):
        tab[col] = [extra.get(t, {}).get(col, float("nan")) for t in tab["test"]]
    return tab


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
    have = {m for (m, cond, method) in ctx.dists if cond == "thinking" and method == "logprob"}
    tab = thinking_rows(ctx, ids, comparisons(have))
    text = tab.to_csv(index=False, float_format="%.17g")
    sc.assert_blind(text, sc.blind_tokens())
    print(tab[tab["statistic"] == "js"].to_string(index=False))
    if not args.limit:
        args.out.write_text(text)
        print(f"wrote {args.out}")
    return tab


if __name__ == "__main__":
    main()
