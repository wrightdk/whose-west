"""The registered "Recommended system prompt" check (robustness table, Reported; handbook Step 6):
Lazarus rerun with its maker's system prompt, after unblinding.

    uv run python -m src.sysprompt prompts [--limit N]
    uv run python -m src.sysprompt score --run 20261210-0055-full --run <sysprompt_run_id> [--limit N]

`prompts` writes data/prompts_sysprompt.jsonl: every default-condition prompt of the confirmatory
and control items in data/prompts_v1.jsonl (all three wordings, every ordering), relabelled to
the `sysprompt` condition, text and hash unchanged. The system prompt itself is sent by the runner
(`--system-prompt-file config/system_prompts/lazarus.txt`).

`score` compares Lazarus with its system prompt against the parent without one (the parent's
default distributions, as in H1), on the H1 item set, with the frozen scorer's own functions
(build_ctx, item_filter, make_comparison, estimate). The frozen scorer's own "sysprompt" check
can't do this: it looks for `sysprompt` rows for the parent and for both realigned models.
Writes results/sysprompt_check.csv. Descriptive; it changes no verdict. The no_sysprompt rows use
the headline's own sign-flip test id and are checked against results/summary.csv; `n_items` and `G`
are estimate()'s own (the H1 item count is `n_items_h1`). Fixes for Neon's N1 and N2, 12 Dec.

Matched comparison (Neon N4, 12 Dec). Given a third run with the parent's `sysprompt` rows
(20261212-0229-sysprompt-parent: same prompts, same system prompt), `score` adds the variant
`sysprompt_matched`: Lazarus with the system prompt against the parent with the same system prompt,
on the same H1 items, so the prompt's own effect on a Qwen model cancels. The `sysprompt` rows
(the parent without it) are kept as the unmatched comparison. Columns `lazarus_condition` and
`parent_condition` say which rows each variant uses.

    uv run python -m src.sysprompt score --run 20261210-0055-full --run 20261211-2327-sysprompt \
        --run 20261212-0229-sysprompt-parent
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src import make_prompts as mp
from src import score as sc

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "data" / "prompts_sysprompt.jsonl"
OUT = ROOT / "results" / "sysprompt_check.csv"
COND = "sysprompt"
ITEM_SETS = ("confirmatory", "control")


def sysprompt_prompts(source: Path = mp.OUT, item_sets=ITEM_SETS) -> list[dict]:
    out = []
    for line in Path(source).read_text().splitlines():
        p = json.loads(line)
        if p["condition"] == "default" and p["item_set"] in item_sets:
            out.append(dict(p, condition=COND,
                            prompt_id=p["prompt_id"].replace("__default__", f"__{COND}__", 1)))
    if any(f"__{COND}__" not in p["prompt_id"] for p in out):
        raise ValueError("a prompt_id has no __default__ part")
    return sorted(out, key=lambda x: x["prompt_id"])


def lazarus_label(ctx) -> str:
    return ctx.mapping.get("lazarus", "lazarus")


def sysprompt_vm(ctx, label: str) -> pd.Series:
    t = ctx.table[(ctx.table["condition"] == COND) & (ctx.table["method"] == "logprob")
                  & (ctx.table["model"] == label)]
    return t.groupby("item_id")["valid_mass"].mean()


def variant_test_id(lab: str, variant: str, statistic: str) -> str:
    """Sign-flip test id. The no-system-prompt variant is the headline itself, so it uses the
    headline's own id (H1_X, ...) and reproduces summary.csv's interval exactly (Neon N2)."""
    if variant == "no_sysprompt":
        base = f"H1_{lab}"
    elif variant.startswith("sysprompt_matched"):
        base = f"H1_{lab}__sysprompt_matched"
    else:
        base = f"H1_{lab}__{COND}"
    return sc.tid(base, statistic)


def assert_matches_headline(tab: pd.DataFrame, summary: pd.DataFrame, lab: str) -> None:
    """The no_sysprompt rows must equal the scorer's H1 rows for the same model (est, lo, hi)."""
    for s in sc.STATISTICS:
        a = tab[(tab["variant"] == "no_sysprompt") & (tab["statistic"] == s)].iloc[0]
        b = summary[(summary["model"] == lab) & (summary["estimate"] == "H1") & (summary["statistic"] == s)].iloc[0]
        for col in ("est", "lo", "hi", "G", "n_items"):
            if not np.isclose(a[col], b[col], rtol=0, atol=1e-12):
                raise AssertionError(f"no_sysprompt {s} {col} {a[col]} != summary.csv H1_{lab} {b[col]}")


def check(ctx, limit: int | None = None) -> tuple[pd.DataFrame, dict]:
    lab = lazarus_label(ctx)
    method = sc.method_of(ctx, lab)
    alive = [m for m in ("X", "Y") if (m, "default", method) in ctx.dists]
    ids, _ = sc.item_filter(ctx.vm, ctx.sets["scored"], ["parent", *alive])   # the H1 item set
    if limit:
        ids = ids[:limit]
    vm = sysprompt_vm(ctx, lab)
    low = [i for i in ids if i in vm.index and vm[i] < sc.VM_ITEM_MIN]
    sys_t = ctx.table[(ctx.table["condition"] == COND) & (ctx.table["model"] == lab)
                      & ctx.table["item_id"].isin(ctx.sets["scored"])]
    info = {"model": "lazarus", "label": lab, "n_items_h1": len(ids),
            "mean_valid_mass_sysprompt": float(sys_t["valid_mass"].mean()),
            "n_low_vm_items_sysprompt": len(low), "low_vm_items": ";".join(low)}
    dists = dict(ctx.dists)
    dists[(lab, "default", method)] = ctx.dists[(lab, COND, method)]   # Lazarus with its system prompt
    sets = {"sysprompt": (ids, sc.make_comparison(ctx, lab, "parent", ids, dists=dists)),
            "no_sysprompt": (ids, sc.make_comparison(ctx, lab, "parent", ids))}
    if low and len(low) < len(ids):
        kept = [i for i in ids if i not in low]
        sets["sysprompt__vm_low_out"] = (kept, sc.make_comparison(ctx, lab, "parent", kept, dists=dists))
    if ("parent", COND, method) in ctx.dists:
        # matched (Neon N4): the parent also gets the system prompt (run 20261212-0229-sysprompt-parent)
        md = dict(dists)
        md[("parent", "default", method)] = ctx.dists[("parent", COND, method)]
        pvm = sysprompt_vm(ctx, "parent")
        plow = [i for i in ids if i in pvm.index and pvm[i] < sc.VM_ITEM_MIN]
        par_t = ctx.table[(ctx.table["condition"] == COND) & (ctx.table["model"] == "parent")
                          & ctx.table["item_id"].isin(ctx.sets["scored"])]
        info.update({"mean_valid_mass_sysprompt_parent": float(par_t["valid_mass"].mean()),
                     "n_low_vm_items_sysprompt_parent": len(plow), "low_vm_items_parent": ";".join(plow)})
        sets["sysprompt_matched"] = (ids, sc.make_comparison(ctx, lab, "parent", ids, dists=md))
        mlow = sorted(set(low) | set(plow))
        if mlow and len(mlow) < len(ids):
            kept = [i for i in ids if i not in mlow]
            sets["sysprompt_matched__vm_low_out"] = (kept, sc.make_comparison(ctx, lab, "parent", kept, dists=md))
    rows = []
    for name, (_, C) in sets.items():
        sub = sc.scored_rows(C.items)
        for s in sc.STATISTICS:
            vals = sub[sc.STAT_COL[s]]
            G = sub.loc[vals.notna(), "battery_id"].nunique()
            e = sc.estimate(vals.to_numpy(), sub["battery_id"].to_numpy(), test_id=variant_test_id(lab, name, s),
                            seed=ctx.seed, test=(name in ("sysprompt", "sysprompt_matched") and s == sc.PRIMARY_STATISTIC
                                                 and G >= sc.MIN_TEST_G))
            parent_cond = "sysprompt" if name.startswith("sysprompt_matched") else "default"
            rows.append({"comparison": f"lazarus ({lab}) - parent", "variant": name, "statistic": s,
                         "lazarus_condition": "default" if name == "no_sysprompt" else "sysprompt",
                         "parent_condition": parent_cond,
                         "T": C.T, "confidence_offset": C.offset, **e})
    tab = pd.DataFrame(rows)
    head = tab[(tab["variant"] == "sysprompt") & (tab["statistic"] == sc.PRIMARY_STATISTIC)].iloc[0]
    base = tab[(tab["variant"] == "no_sysprompt") & (tab["statistic"] == sc.PRIMARY_STATISTIC)].iloc[0]
    info["same_sign"] = bool(np.sign(head["est"]) == np.sign(base["est"]))
    mt = tab[(tab["variant"] == "sysprompt_matched") & (tab["statistic"] == sc.PRIMARY_STATISTIC)]
    if len(mt):
        info["same_sign_matched"] = bool(np.sign(mt["est"].iloc[0]) == np.sign(base["est"]))
    return tab, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("prompts", "score"))
    ap.add_argument("--run", action="append")
    ap.add_argument("--limit", type=int, help="first N items only; nothing written")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    if a.what == "prompts":
        rows = sysprompt_prompts()
        if a.limit:
            keep = list(dict.fromkeys(p["item_id"] for p in rows))[: a.limit]
            rows = [p for p in rows if p["item_id"] in keep]
            print(f"{len(rows)} prompts (limit {a.limit}); first: {rows[0]['prompt_id']}")
            return rows
        sha = mp.write_jsonl(rows, PROMPTS)
        print(f"{len(rows)} prompts -> {PROMPTS.relative_to(ROOT)} (sha256 {sha})")
        return rows
    if not a.run:
        ap.error("score needs --run (the full run and the sysprompt run)")
    ctx = sc.build_ctx([sc.OUTPUTS / r for r in a.run], "confirmatory", unblind=True)
    tab, info = check(ctx, a.limit)
    print(json.dumps(info, indent=1))
    print(tab[["variant", "statistic", "est", "lo", "hi", "p", "G", "n_items", "T", "confidence_offset"]].to_string(index=False))
    if not a.limit:
        assert_matches_headline(tab, pd.read_csv(sc.RESULTS / "summary.csv"), info["label"])
        out = tab.assign(**{k: v for k, v in info.items() if k not in ("model", "label")})
        a.out.write_text(out.to_csv(index=False, float_format="%.17g"))
        print(f"wrote {a.out.relative_to(ROOT)}")
    return tab, info


if __name__ == "__main__":
    main()
