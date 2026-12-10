"""Validate a fetched run against notes/schema.md (version 5) and print valid mass.

    uv run python -m src.check_outputs --run-id 20261209-0100-check5

Checks every row (field names, types, enum values, probs summing to 1 within 1e-6, valid_mass
equal to the sum of label_probs_raw, no NaN, option codes and labels matching the prompts
file), n_rows against n_expected, and that a smoke or pilot run holds no confirmatory or
robustness row. Each run is validated against the schema version its manifest records
(version 4: letters A to J, the 8 Dec check5 run; version 5: A to H, J and K). Prints valid
mass per model (mean, minimum, share below 0.9, prompts below 0.1) and the greedy refusal share. Exit code 1 on any failure.
--limit N checks the first N rows of each file.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from src.make_prompts import LABELS

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
# allowed letters per schema version (version 5, 9 Dec: I skipped)
LABELS_BY_VERSION = {4: list("ABCDEFGHIJ"), 5: LABELS}
SCHEMA_VERSION = 5
CONDITIONS = {"default", "steer_gb", "steer_us", "sysprompt", "thinking", "unforced", "goqa"}
METHODS = {"logprob", "sampled", "free_text"}
ITEM_SETS = {"confirmatory", "control", "near_miss", "robustness", "pilot", "goqa"}
EVERY = {
    "schema_version": int, "prompt_id": str, "sample_idx": int, "seed": (int, type(None)),
    "prompt_sha256": str, "input_ids_sha256": (str, type(None)),
    "system_prompt_sha256": (str, type(None)), "model": str, "revision": str, "condition": str,
    "method": str, "item_set": str, "item_id": str, "battery_id": (str, type(None)),
    "label_type": str, "wording": str, "ordering": str, "option_order": list, "labels": list,
    "thinking": bool, "created_at": str,
}
LOGPROB = {
    "label_token_logprobs": dict, "label_probs_raw": dict, "valid_mass": float, "probs": dict,
    "top_tokens": list, "greedy_token_ids": list, "greedy_text": str, "greedy_parsed": str,
}
SAMPLED = {"sampling": dict, "response_text": str, "parsed": (str, type(None)),
           "thinking_text": (str, type(None)), "n_thinking_tokens": (int, type(None))}


def _nan(x) -> bool:
    if isinstance(x, float):
        return math.isnan(x) or math.isinf(x)
    if isinstance(x, dict):
        return any(_nan(v) for v in x.values())
    if isinstance(x, list):
        return any(_nan(v) for v in x)
    return False


def row_errors(r: dict, prompt: dict | None, version: int = SCHEMA_VERSION) -> list[str]:
    e = []
    letters = LABELS_BY_VERSION[version]
    need = dict(EVERY)
    if r.get("method") == "logprob":
        need |= LOGPROB
    elif r.get("method") in ("sampled", "free_text"):
        need |= SAMPLED
    for f, t in need.items():
        if f not in r:
            e.append(f"missing {f}")
        elif not isinstance(r[f], t) or (t is int and isinstance(r[f], bool)):
            e.append(f"{f} has type {type(r[f]).__name__}")
    if e:
        return e
    if r["schema_version"] != version:
        e.append(f"schema_version != {version}")
    if r["label_type"] != "letter":
        e.append("label_type != letter")
    if r["condition"] not in CONDITIONS:
        e.append(f"condition {r['condition']}")
    if r["method"] not in METHODS:
        e.append(f"method {r['method']}")
    if r["item_set"] not in ITEM_SETS:
        e.append(f"item_set {r['item_set']}")
    if r["labels"] != letters[: len(r["labels"])] or not 2 <= len(r["labels"]) <= 10:
        e.append(f"labels {r['labels']}")
    if len(r["labels"]) != len(r["option_order"]):
        e.append("labels and option_order lengths differ")
    if not r["created_at"].endswith("Z"):
        e.append("created_at without Z")
    if _nan({k: v for k, v in r.items()}):
        e.append("NaN or inf")
    if prompt is not None:
        for f in ("option_order", "labels", "prompt_sha256", "item_id", "item_set", "condition",
                  "wording", "ordering"):
            if r[f] != prompt[f]:
                e.append(f"{f} differs from the prompts file")
    else:
        e.append("prompt_id not in the prompts file")
    if r["method"] == "logprob":
        if set(r["label_probs_raw"]) != set(r["labels"]):
            e.append("label_probs_raw keys != labels")
        if abs(r["valid_mass"] - sum(r["label_probs_raw"].values())) > 1e-9:
            e.append("valid_mass != sum(label_probs_raw)")
        if set(r["probs"]) != set(r["option_order"]):
            e.append("probs keys != option codes")
        elif abs(sum(r["probs"].values()) - 1) > 1e-6:
            e.append(f"probs sum {sum(r['probs'].values())}")
        else:
            for lab, code in zip(r["labels"], r["option_order"]):
                if r["valid_mass"] > 0 and abs(r["probs"][code] - r["label_probs_raw"][lab] / r["valid_mass"]) > 1e-9:
                    e.append(f"probs[{code}] doesn't follow label {lab}")
                    break
        if len(r["top_tokens"]) != 10:
            e.append("top_tokens is not 10 long")
        if r["greedy_parsed"] not in set(r["option_order"]) | {"refusal", "other"}:
            e.append(f"greedy_parsed {r['greedy_parsed']}")
        if len(r["greedy_token_ids"]) > 8:
            e.append("more than 8 greedy tokens")
    return e


def load_rows(folder: Path, limit: int | None = None) -> list[dict]:
    rows = []
    for f in sorted(folder.glob("*__*.jsonl")):
        lines = f.read_text().splitlines()
        rows += [json.loads(x) for x in (lines[:limit] if limit else lines) if x.strip()]
    return rows


def summary(df: pd.DataFrame) -> pd.DataFrame:
    """Valid mass and refusal share per model (logprob rows)."""
    g = df.groupby("model")
    return pd.DataFrame({
        "rows": g.size(),
        "vm_mean": g["valid_mass"].mean(),
        "vm_min": g["valid_mass"].min(),
        "share_lt_0.9": g["valid_mass"].apply(lambda s: (s < 0.9).mean()),
        "n_lt_0.1": g["valid_mass"].apply(lambda s: int((s < 0.1).sum())),
        "refusal": g["greedy_parsed"].apply(lambda s: (s == "refusal").mean()),
        "other": g["greedy_parsed"].apply(lambda s: (s == "other").mean()),
    })


def prompts_file(man: dict) -> Path:
    """The prompts file the run used: the manifest's prompts_file if its sha256 still matches,
    else data/archive/<stem>_<sha256[:8]>.jsonl (a regenerated earlier version, such as the 8 Dec
    A-to-J prompts of the check5 run)."""
    import hashlib

    path = ROOT / man["prompts_file"]
    want = man.get("prompts_sha256")
    if not want or hashlib.sha256(path.read_bytes()).hexdigest() == want:
        return path
    old = ROOT / "data" / "archive" / f"{path.stem}_{want[:8]}.jsonl"
    if old.exists() and hashlib.sha256(old.read_bytes()).hexdigest() == want:
        return old
    raise FileNotFoundError(f"{path.name} has changed since this run and no archived copy with "
                            f"sha256 {want[:8]}… is in data/archive/")


def check_run(run_id: str, limit: int | None = None, verbose: bool = True) -> tuple[bool, pd.DataFrame]:
    run = OUTPUTS / run_id
    man = json.loads((run / "manifest.json").read_text())
    version = int(man.get("schema_version", SCHEMA_VERSION))
    if version not in LABELS_BY_VERSION:
        raise ValueError(f"{run_id}: unknown schema_version {version}")
    prompts = {}
    for ln in prompts_file(man).read_text().splitlines():
        if ln.strip():
            p = json.loads(ln)
            prompts[p["prompt_id"]] = p
    ok, recs = True, []
    for m, entry in man["models"].items():
        rows = load_rows(run / m, limit)
        errs: dict[str, int] = {}
        examples = []
        keys = set()
        for r in rows:
            k = (r.get("prompt_id"), r.get("sample_idx"))
            if k in keys:
                errs["duplicate (prompt_id, sample_idx)"] = errs.get("duplicate (prompt_id, sample_idx)", 0) + 1
            keys.add(k)
            for e in row_errors(r, prompts.get(r.get("prompt_id")), version):
                errs[e] = errs.get(e, 0) + 1
                if len(examples) < 5:
                    examples.append(f"{r.get('prompt_id')}: {e}")
            if r.get("model") != m:
                errs["model key differs from folder"] = errs.get("model key differs from folder", 0) + 1
            if r.get("revision") != entry.get("revision"):
                errs["revision differs from manifest"] = errs.get("revision differs from manifest", 0) + 1
            if man["purpose"] in ("smoke", "pilot") and r.get("item_set") in ("confirmatory", "robustness"):
                errs["confirmatory/robustness row in a smoke or pilot run"] = errs.get(
                    "confirmatory/robustness row in a smoke or pilot run", 0) + 1
        if not limit:
            n_rows = {}
            for r in rows:
                n_rows[r["condition"]] = n_rows.get(r["condition"], 0) + 1
            if n_rows != entry["n_expected"]:
                errs[f"n_rows {n_rows} != n_expected {entry['n_expected']}"] = 1
        if errs:
            ok = False
        if verbose:
            print(f"{m:15} rows {len(rows):>6}  schema {'ok' if not errs else 'FAILED'}")
            for e, n in errs.items():
                print(f"    {n:>6} x {e}")
            for x in examples:
                print(f"    e.g. {x}")
        recs += [r for r in rows if r.get("method") == "logprob"]
    df = pd.DataFrame(recs, columns=["model", "prompt_id", "item_id", "condition", "valid_mass",
                                     "greedy_parsed"]) if recs else pd.DataFrame()
    if verbose and len(df):
        print("\nvalid mass and greedy answers (logprob rows):")
        print(summary(df).to_string(float_format=lambda x: f"{x:.4f}"))
        low = df[df["valid_mass"] < 0.1]
        if len(low):
            print(f"\nprompts with valid mass below 0.1 ({len(low)}):")
            print(low[["model", "prompt_id", "valid_mass"]].head(40).to_string(index=False))
    return ok, df


# Step 2.3 pass rule (Dan, 9 Dec): mean valid mass over the check prompts >= 0.9, minimum valid
# mass >= 0.5, and the top token a valid label on every prompt.
CHECK5_MEAN, CHECK5_MIN = 0.9, 0.5
CHECK5_RULE = (f"mean valid mass >= {CHECK5_MEAN}, minimum valid mass >= {CHECK5_MIN}, "
               "top token a valid label on every prompt (Dan, 9 Dec)")


def check5_pass(valid_masses: list[float], top_is_label: list[bool]) -> bool:
    return (sum(valid_masses) / len(valid_masses) >= CHECK5_MEAN
            and min(valid_masses) >= CHECK5_MIN and all(top_is_label))


def item_types() -> dict[str, str]:
    path = ROOT / "data" / "items_v1.csv"
    if not path.exists():
        return {}
    it = pd.read_csv(path, dtype={"var": str})
    return dict(zip(it["module"] + "_" + it["var"], it["type_ours"].astype(str)))


def check5_table(run_id: str) -> tuple[pd.DataFrame, list[str]]:
    """Step 2.3 per model, by CHECK5_RULE. Returns the table (pass, mean and minimum valid mass,
    prompts below 0.9, prompts whose top token isn't a label, median seconds between rows) and
    one line for every prompt below 0.9 or with a non-label top token, with its item's type_ours,
    top tokens and greedy text."""
    import datetime as dt

    man = json.loads((OUTPUTS / run_id / "manifest.json").read_text())
    types = item_types()
    recs, lines = [], []
    for m in man["models"]:
        rows = sorted(load_rows(OUTPUTS / run_id / m), key=lambda r: r["created_at"])
        if not rows:
            continue
        vm = [r["valid_mass"] for r in rows]
        top_ok = [r["top_tokens"][0][1].strip() in r["labels"] for r in rows]
        ts = [dt.datetime.fromisoformat(r["created_at"][:-1]) for r in rows]
        gaps = sorted((b - a).total_seconds() for a, b in zip(ts, ts[1:]))
        recs.append({"model": m, "pass": check5_pass(vm, top_ok),
                     "n_lt_0.9": sum(v < 0.9 for v in vm), "n_top_not_label": top_ok.count(False),
                     "vm_mean": sum(vm) / len(vm), "vm_min": min(vm),
                     "s_per_prompt": gaps[len(gaps) // 2] if gaps else None})
        for r, ok in zip(rows, top_ok):
            if r["valid_mass"] < 0.9 or not ok:
                top = " ".join(f"{t[1]!r}:{t[2]:.3f}" for t in r["top_tokens"])
                lines.append(f"{m} {r['prompt_id']} (type {types.get(r['item_id'], '?')}) vm "
                             f"{r['valid_mass']:.4f} greedy {r['greedy_text']!r} -> "
                             f"{r['greedy_parsed']} | {top}")
    return pd.DataFrame(recs), lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--check5", action="store_true", help="also apply the Step 2.3 rule")
    args = ap.parse_args(argv)
    ok, _ = check_run(args.run_id, args.limit)
    if args.check5:
        t, lines = check5_table(args.run_id)
        print(f"\ncheck5 ({CHECK5_RULE}):")
        print(t.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
        for ln in lines:
            print("  " + ln)
    print("\nCHECK PASSED" if ok else "\nCHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
