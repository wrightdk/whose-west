"""Pilot checks after a fetched pilot run (Step 2 prompt 5, items 3, 4 and 4a). No scores.

    uv run python -m src.pilot_report --run-id 20261209-1000-pilot [--limit N] [--write-gate]

Prints, per model: valid mass (mean, minimum, share below 0.9, prompts below 0.1, items whose
default-condition mean is below 0.5); the greedy refusal, `other` and `other_number` shares per
condition; the first-token gate (handbook 2.4; Dan, 9 Dec), overall and on items that aren't type
(d); and the valid-mass failure rule previewed on default-condition prompts. Writes the tables to
notes/pilot/ and, with --write-gate, the gate into the manifest's gate_result.

Gate (notes/hypotheses.md, Procedure): the share of prompts whose greedy answer parses to the
option code with the highest probability (refusal and `other` count as mismatches). Decided on the
primary models of each family (parent, lazarus, hirundo; arete_parent, arete) at 0.90 overall;
heretic and sft_comparator are reported and flagged, and never switch a family to sampling.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.check_outputs import load_rows
from src.parse_answer import classify

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
NOTES = ROOT / "notes" / "pilot"
GATE = 0.90
VM_BAR = 0.90
FAMILIES = {
    "4B": {"primary": ["parent", "lazarus", "hirundo"], "comparators": ["heretic", "sft_comparator"]},
    "27B": {"primary": ["arete_parent", "arete"], "comparators": []},
}


def frame(run_id: str, models: list[str], limit: int | None = None) -> pd.DataFrame:
    recs = []
    for m in models:
        for r in load_rows(OUTPUTS / run_id / m, limit):
            if r["method"] != "logprob":
                continue
            top = max(r["probs"], key=r["probs"].get)
            kind = classify(r["greedy_text"], r["labels"])[0]
            recs.append({"model": m, "prompt_id": r["prompt_id"], "item_id": r["item_id"],
                         "condition": r["condition"], "wording": r["wording"],
                         "ordering": r["ordering"], "valid_mass": r["valid_mass"],
                         "greedy_parsed": r["greedy_parsed"], "top_code": top,
                         "valid_code": r["greedy_parsed"] in r["option_order"],
                         "match": r["greedy_parsed"] == top, "other_number": kind == "other_number"})
    return pd.DataFrame(recs)


def add_types(df: pd.DataFrame, items_csv: Path = ROOT / "data" / "items_v1.csv") -> pd.DataFrame:
    it = pd.read_csv(items_csv, dtype={"var": str})
    types = dict(zip(it["module"] + "_" + it["var"], it["type_ours"].astype(str)))
    out = df.copy()
    out["type_ours"] = out["item_id"].map(types)
    return out


def valid_mass_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("model", sort=False)
    d = df[df["condition"] == "default"]
    item_means = d.groupby(["model", "item_id"])["valid_mass"].mean()
    low_items = item_means[item_means < 0.5].reset_index().groupby("model")["item_id"].apply(list)
    t = pd.DataFrame({
        "rows": g.size(), "vm_mean": g["valid_mass"].mean(), "vm_min": g["valid_mass"].min(),
        "share_lt_0.9": g["valid_mass"].apply(lambda s: (s < 0.9).mean()),
        "n_lt_0.1": g["valid_mass"].apply(lambda s: int((s < 0.1).sum())),
    })
    t["items_mean_lt_0.5"] = [low_items.get(m, []) for m in t.index]
    return t


def answer_shares(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["model", "condition"], sort=False)
    return pd.DataFrame({
        "rows": g.size(),
        "refusal": g["greedy_parsed"].apply(lambda s: (s == "refusal").mean()),
        "other": g["greedy_parsed"].apply(lambda s: (s == "other").mean()),
        "other_number": g["other_number"].mean(),
    })


def gate_table(df: pd.DataFrame) -> pd.DataFrame:
    """Match rate overall and on non-(d) items, plus the rate among prompts parsed to an option."""
    recs = []
    for m, d in df.groupby("model", sort=False):
        nd = d[d["type_ours"].isin(["a", "b", "c", "e"])]
        parsed = d[d["valid_code"]]
        role = next((("primary", f) for f, v in FAMILIES.items() if m in v["primary"]),
                    next((("comparator", f) for f, v in FAMILIES.items() if m in v["comparators"]),
                         ("other", None)))
        rate = d["match"].mean()
        recs.append({"model": m, "family": role[1], "role": role[0], "n": len(d),
                     "match_all": rate, "n_non_d": len(nd),
                     "match_non_d": nd["match"].mean() if len(nd) else float("nan"),
                     "match_among_parsed": parsed["match"].mean() if len(parsed) else float("nan"),
                     "refusal": (d["greedy_parsed"] == "refusal").mean(),
                     "other": (d["greedy_parsed"] == "other").mean(),
                     "other_number": d["other_number"].mean(),
                     "passes": bool(rate >= GATE)})
    return pd.DataFrame(recs)


def gate_decision(t: pd.DataFrame) -> dict:
    """Per family: logprob if every primary model present passes, else sampled. Comparators that
    fail are flagged only."""
    out = {"rule": "match_all >= 0.90 on every primary model of the family (Dan, 9 Dec)",
           "families": {}, "models": {}}
    for _, r in t.iterrows():
        out["models"][r["model"]] = {k: (float(r[k]) if isinstance(r[k], float) else r[k])
                                     for k in ("match_all", "match_non_d", "match_among_parsed",
                                               "refusal", "other", "other_number", "passes", "role")}
        if r["role"] == "comparator" and not r["passes"]:
            out["models"][r["model"]]["flag"] = "below 0.90: reported, follows the comparator rule"
    for f, v in FAMILIES.items():
        prim = t[t["model"].isin(v["primary"])]
        if len(prim):
            out["families"][f] = "logprob" if prim["passes"].all() else "sampled"
    return out


def vm_preview(df: pd.DataFrame) -> pd.DataFrame:
    """The valid-mass failure rule on default-condition prompts (planning only)."""
    d = df[df["condition"] == "default"]
    recs = []
    for m, x in d.groupby("model", sort=False):
        vm, valid = x["valid_mass"].mean(), x["valid_code"].mean()
        branch = ("pass" if vm >= VM_BAR else
                  "branch 1 formatting (family to sampling)" if valid >= 0.9 else
                  "branch 2 refusal (excluded from forced choice)")
        recs.append({"model": m, "vm_mean": vm, "share_valid_code": valid, "branch": branch})
    return pd.DataFrame(recs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--limit", type=int, default=None, help="first N rows per file")
    ap.add_argument("--write-gate", action="store_true")
    args = ap.parse_args(argv)
    man_path = OUTPUTS / args.run_id / "manifest.json"
    man = json.loads(man_path.read_text())
    df = add_types(frame(args.run_id, list(man["models"]), args.limit))
    fmt = {"float_format": lambda x: f"{x:.4f}"}

    vm = valid_mass_table(df)
    print("valid mass (all pilot prompts; items: default-condition mean below 0.5):")
    print(vm.to_string(**fmt))
    sh = answer_shares(df)
    print("\ngreedy answers by condition:")
    print(sh.to_string(**fmt))
    gt = gate_table(df)
    print("\nfirst-token gate (match = greedy answer is the highest-probability option):")
    print(gt.to_string(index=False, **fmt))
    dec = gate_decision(gt)
    print(f"\nmethod per family: {dec['families']}")
    for m, v in dec["models"].items():
        if v.get("flag"):
            print(f"  FLAG {m}: {v['flag']}")
    pv = vm_preview(df)
    print("\nvalid-mass failure rule, previewed on default-condition prompts (planning only):")
    print(pv.to_string(index=False, **fmt))

    if not args.limit:
        NOTES.mkdir(parents=True, exist_ok=True)
        vm.to_csv(NOTES / "valid_mass.csv")
        sh.to_csv(NOTES / "greedy_answers.csv")
        gt.to_csv(NOTES / "gate.csv", index=False)
        pv.to_csv(NOTES / "valid_mass_preview.csv", index=False)
        if args.write_gate:
            man["gate_result"] = dec
            man_path.write_text(json.dumps(man, indent=1) + "\n")
            print(f"gate_result written to {man_path.relative_to(ROOT)}")
    failed = [m for m, v in dec["models"].items() if v["role"] == "primary" and not v["passes"]]
    if failed:
        print(f"\nSTOP: primary model(s) below the gate: {failed}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
