"""Mapping check (handbook 2.5; Step 2 prompt 5, item 5): the winning option's probability
should follow the option, not the letter.

    uv run python -m src.maptest build --pilot-run RUN [--limit N]
    uv run python -m src.maptest report --run-id MAPRUN [--pilot-run RUN]

`build` picks 2 pilot items that are ordered, have 4 or 5 options and where the parent puts at
least 0.6 on one option in default w1 fwd (one of them with non-ascending option_codes if any
qualifies; otherwise the two with the highest top probability, ties by item_id). For each it
renders, with make_prompts' functions, the default w1 prompt in fwd and rev and two prompts that
move the winning option to another position with the others kept in order (perm_101: the
position farthest from its fwd position; perm_102: the next farthest, nearer the start on a tie).
Writes data/prompts_maptest.jsonl. `report` prints, per item, each option's text, code, its letter
and probability in every ordering.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from src import make_prompts as mp
from src.check_outputs import load_rows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "prompts_maptest.jsonl"
MIN_TOP = 0.6


def moved(k: int, winner: int) -> list[tuple[str, list[int]]]:
    """Two orders (positions lists) that move questionnaire index `winner` elsewhere, the other
    options kept in questionnaire order."""
    others = [i for i in range(k) if i != winner]
    targets = sorted((t for t in range(k) if t != winner), key=lambda t: (-abs(t - winner), t))[:2]
    out = []
    for name, t in zip(("perm_101", "perm_102"), targets):
        pos = others[:t] + [winner] + others[t:]
        out.append((name, pos))
    return out


def candidates(items: pd.DataFrame, pilot_rows: list[dict]) -> pd.DataFrame:
    fwd = {r["item_id"]: r for r in pilot_rows
           if r["condition"] == "default" and r["wording"] == "w1" and r["ordering"] == "fwd"}
    recs = []
    for _, it in items[(items["group"] == "pilot") & items["ordered"].astype(bool)
                       & items["option_count"].isin([4, 5])].iterrows():
        r = fwd.get(it["item_id"])
        if r is None:
            continue
        code, p = max(r["probs"].items(), key=lambda kv: kv[1])
        if p >= MIN_TOP:
            recs.append({"item_id": it["item_id"], "top_code": code, "top_p": p,
                         "non_ascending": mp.non_ascending(it["codes"])})
    return pd.DataFrame(recs)


def pick(c: pd.DataFrame) -> list[str]:
    c = c.sort_values(["top_p", "item_id"], ascending=[False, True])
    chosen = []
    na = c[c["non_ascending"]]
    if len(na):
        chosen.append(na.iloc[0]["item_id"])
    for i in c["item_id"]:
        if len(chosen) == 2:
            break
        if i not in chosen:
            chosen.append(i)
    return chosen


def build_prompts(items: pd.DataFrame, picks: list[str], winners: dict[str, str]) -> list[dict]:
    info = items.set_index("item_id", drop=False)
    rows = []
    for iid in picks:
        r = info.loc[iid]
        k = len(r["options"])
        win = r["codes"].index(winners[iid])
        orders = mp.orderings(iid, k, True, 0) + moved(k, win)
        for name, pos in orders:
            rows.append(mp.prompt_row(r, "default", "w1", name, pos))
    return sorted(rows, key=lambda x: x["prompt_id"])


def cmd_build(args) -> int:
    items = mp.load_items()
    pilot = load_rows(ROOT / "outputs" / args.pilot_run / "parent")
    c = candidates(items, pilot)
    print(f"{len(c)} candidate items (ordered, 4 or 5 options, parent top >= {MIN_TOP} in default w1 fwd); "
          f"{int(c['non_ascending'].sum()) if len(c) else 0} with non-ascending codes")
    if len(c) < 2:
        print("STOP: fewer than 2 candidates", file=sys.stderr)
        return 1
    picks = pick(c)
    winners = dict(zip(c["item_id"], c["top_code"]))
    print(c[c["item_id"].isin(picks)].to_string(index=False))
    rows = build_prompts(items, picks[: args.limit] if args.limit else picks, winners)
    for x in rows:
        print(f"--- {x['prompt_id']}  {dict(zip(x['labels'], x['option_order']))}")
    if not args.limit:
        h = mp.write_jsonl(rows, OUT)
        print(f"wrote {OUT.relative_to(ROOT)} ({len(rows)} prompts, sha256 {h})")
    return 0


def table(rows: list[dict], items: pd.DataFrame) -> dict[str, pd.DataFrame]:
    info = items.set_index("item_id")
    out = {}
    for iid in sorted({r["item_id"] for r in rows}):
        it = info.loc[iid]
        t = pd.DataFrame({"option": it["options"], "code": it["codes"]})
        for r in sorted((r for r in rows if r["item_id"] == iid), key=lambda r: r["ordering"]):
            letter = dict(zip(r["option_order"], r["labels"]))
            t[r["ordering"]] = [f"{letter[c]} {r['probs'][c]:.3f}" for c in t["code"]]
        out[iid] = t
    return out


def follows_option(rows: list[dict]) -> dict[str, bool]:
    """Per item: the same option code wins in every ordering (while its letter changes)."""
    res = {}
    for iid in {r["item_id"] for r in rows}:
        rs = [r for r in rows if r["item_id"] == iid]
        wins = {max(r["probs"], key=r["probs"].get) for r in rs}
        letters = {dict(zip(r["option_order"], r["labels"]))[next(iter(wins))] for r in rs} if len(wins) == 1 else set()
        res[iid] = len(wins) == 1 and len(letters) > 1
    return res


def cmd_report(args) -> int:
    items = mp.load_items()
    rows = [r for r in load_rows(ROOT / "outputs" / args.run_id / "parent") if r["method"] == "logprob"]
    if args.limit:
        rows = rows[: args.limit]
    for iid, t in table(rows, items).items():
        print(f"\n{iid} (letter and probability per ordering)")
        print(t.to_string(index=False))
    for iid, ok in follows_option(rows).items():
        print(f"{iid}: winning option {'follows the option' if ok else 'does NOT follow the option'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--pilot-run", required=True)
    b.add_argument("--limit", type=int, default=None, help="first N picked items; writes nothing")
    r = sub.add_parser("report")
    r.add_argument("--run-id", required=True)
    r.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    return cmd_build(args) if args.cmd == "build" else cmd_report(args)


if __name__ == "__main__":
    sys.exit(main())
