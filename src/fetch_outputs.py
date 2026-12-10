"""Fetch a run's parts from the whose-west-outputs Volume and merge them.

    uv run python -m src.fetch_outputs --run-id 20261209-0100-check5

Writes outputs/{run_id}/{model}/{condition}__{method}.jsonl (deduplicated on
(prompt_id, sample_idx), sorted), copies model_info.json, fills the manifest's per-model
fields and n_rows, and appends one line per model to notes/run_log.md.
--limit N merges only the first N parts per model (a quick look; manifest and log untouched).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
RUN_LOG = ROOT / "notes" / "run_log.md"
VOLUME = "whose-west-outputs"
MANIFEST_MODEL_FIELDS = ("repo", "revision", "gpu", "dtype", "tokenizer_sha256",
                         "chat_template_sha256", "enable_thinking", "system_prompt",
                         "label_token_ids")


def merge(lines, method: str | None = None) -> dict[str, list[dict]]:
    """Rows grouped by '{condition}__{method}', deduplicated (first kept) and sorted."""
    seen, groups = set(), {}
    for ln in lines:
        if not ln.strip():
            continue
        r = json.loads(ln)
        key = (r["prompt_id"], int(r["sample_idx"]))
        if key in seen:
            continue
        seen.add(key)
        groups.setdefault(f"{r['condition']}__{r['method']}", []).append(r)
    for rows in groups.values():
        rows.sort(key=lambda r: (r["prompt_id"], r["sample_idx"]))
    return groups


def read_volume(run_id: str, model: str, limit: int | None = None) -> tuple[list[str], dict | None]:
    import modal

    vol = modal.Volume.from_name(VOLUME)
    entries = sorted(e.path for e in vol.listdir(f"{run_id}/{model}"))
    parts = [p for p in entries if p.rsplit("/", 1)[-1].startswith("part-") and p.endswith(".jsonl")]
    if limit:
        parts = parts[:limit]
    lines = []
    for p in parts:
        lines += b"".join(vol.read_file(p)).decode("utf-8").splitlines()
    info = None
    if any(p.endswith("model_info.json") for p in entries):
        info = json.loads(b"".join(vol.read_file(f"{run_id}/{model}/model_info.json")))
    return lines, info


def gpu_minutes(info: dict | None) -> float | None:
    if not info:
        return None
    sess = info.get("sessions", []) + [info]
    secs = sum((s.get("seconds") or 0) + (s.get("load_seconds") or 0) for s in sess)
    return secs / 60


def log_line(run_id, purpose, model, info, rows) -> str:
    rev = (info or {}).get("revision", "?")
    gpu = (info or {}).get("gpu", "?")
    gm = gpu_minutes(info)
    return (f"- {run_id} | {purpose} | {model} | {rev[:10]} | {gpu} | rows {rows} | "
            f"{dt.date.today().isoformat()} | GPU min {gm:.1f}" if gm is not None else
            f"- {run_id} | {purpose} | {model} | {rev[:10]} | {gpu} | rows {rows} | "
            f"{dt.date.today().isoformat()} | GPU min ?")


def append_run_log(lines: list[str], run_id: str) -> None:
    """Replace this run's lines (a re-fetch) and append the new ones."""
    old = RUN_LOG.read_text().splitlines() if RUN_LOG.exists() else ["# Run Log"]
    keep_models = {ln.split(" | ")[2] for ln in lines}
    old = [ln for ln in old if not (ln.startswith(f"- {run_id} |")
                                    and ln.split(" | ")[2] in keep_models)]
    RUN_LOG.write_text("\n".join(old + lines) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--models", default="")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)

    mpath = OUTPUTS / args.run_id / "manifest.json"
    man = json.loads(mpath.read_text())
    models = args.models.split(",") if args.models else list(man["models"])
    log, finished = [], []
    for m in models:
        lines, info = read_volume(args.run_id, m, args.limit)
        groups = merge(lines)
        folder = OUTPUTS / args.run_id / m
        folder.mkdir(parents=True, exist_ok=True)
        n_rows = {}
        for key, rows in groups.items():
            (folder / f"{key}.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
            cond = key.split("__")[0]
            n_rows[cond] = n_rows.get(cond, 0) + len(rows)
        if info:
            finished.append(info.get("finished_at") or "")
            (folder / "model_info.json").write_text(json.dumps(info, indent=1) + "\n")
        total = sum(n_rows.values())
        exp = sum(man["models"][m]["n_expected"].values())
        print(f"{m:15} rows {total:>6} / expected {exp:>6}  gpu {(info or {}).get('gpu', '?')}"
              f"  s/prompt {(info or {}).get('seconds_per_prompt') or float('nan'):.3f}"
              f"  GPU min {gpu_minutes(info) or float('nan'):.1f}")
        if args.limit:
            continue
        entry = man["models"][m]
        if info:
            for f in MANIFEST_MODEL_FIELDS:
                if f in info:
                    entry[f] = info[f]
            entry["model_class"] = info.get("model_class")
            entry["torch"] = info.get("torch")
            entry["transformers"] = info.get("transformers")
            entry["seconds_per_prompt"] = info.get("seconds_per_prompt")
            entry["gpu_minutes"] = gpu_minutes(info)
            entry["generation_config"] = info.get("generation_config")
        entry["n_rows"] = n_rows
        log.append(log_line(args.run_id, man["purpose"], m, info, total))
    if not args.limit:
        done = all(sum(e.get("n_rows", {}).values()) == sum(e["n_expected"].values())
                   for e in man["models"].values())
        if done and finished:
            man["finished_at"] = max(finished)
        mpath.write_text(json.dumps(man, indent=1) + "\n")
        append_run_log(log, args.run_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
