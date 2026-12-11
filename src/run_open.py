"""Run the open models on Modal (Step 2 and Step 4).

    uv run modal run --detach src/run_open.py --run-label check5 --purpose smoke \\
        --models parent --items-file data/check5_items.txt --conditions default --wordings w1

Selects prompts from --prompts (default data/prompts_v1.jsonl), refuses to start unless the
matching config/template_check*.json passed for that exact file, refuses confirmatory and
robustness prompts when --purpose is smoke or pilot, writes outputs/{run_id}/manifest.json and
spawns one `run_model` per model so they run in parallel. Works with `modal run --detach`.
--run-id adds models to (or resumes) an existing run. --dry-run prints the plan and cost
estimate and spawns nothing. --system-prompt-file PATH sends that file's text as the system
message (only with a prompts file whose condition is `sysprompt`). --part-size N saves rows in parts of about N (default 100), so a
long run shows its progress in the outputs Volume and keeps finished prompts if it is stopped. Fetch with src/fetch_outputs.py, check with src/check_outputs.py.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path

import yaml

from src.check_templates import template_check_path
from src.parse_answer import PARSER_VERSION
from src.runner_core import SCHEMA_VERSION

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "data" / "prompts_v1.jsonl"
ITEMS = ROOT / "data" / "items_v1.csv"
OUTPUTS = ROOT / "outputs"
PURPOSES = ("smoke", "pilot", "full", "robustness")
BLOCKED_IN_PILOT = ("confirmatory", "robustness")
# modal.com/pricing, read 8 Dec 2026 ($ per GPU hour)
PRICE = {"L4": 0.74, "A100-80GB": 2.69}
# planning figures from check5 (20261208-2352-check5): median seconds between rows was 0.31 to
# 0.40 on L4 and 0.34 to 0.48 on A100-80GB, rounded up; load plus first-prompt warm-up was
# 75 to 125 s (weights cached in the Volume)
GUESS_SPP = {"L4": 0.40, "A100-80GB": 0.50}
GUESS_LOAD = {"L4": 180, "A100-80GB": 180}


class RunError(RuntimeError):
    pass


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_prompts(path: Path) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def check_template_guard(prompts_path: Path, models: list[str]) -> dict:
    tc = template_check_path(prompts_path)
    if not tc.exists():
        raise RunError(f"{tc.name} is missing: run src/check_templates.py --prompts {prompts_path}")
    rec = json.loads(tc.read_text())
    if not rec.get("passed"):
        raise RunError(f"{tc.name} failed")
    if rec.get("limit"):
        raise RunError(f"{tc.name} was a --limit check, not a full one")
    if rec.get("prompts_sha256") != file_sha256(prompts_path):
        raise RunError(f"{tc.name} was made for a different prompts file")
    missing = [m for m in models if m not in rec.get("models", {})]
    if missing:
        raise RunError(f"{tc.name} has no record for {missing}")
    return rec


def csv_set(s: str | None) -> set[str] | None:
    return {x.strip() for x in s.split(",") if x.strip()} if s else None


def select(prompts: list[dict], item_set=None, items=None, conditions=None, wordings=None,
           orderings=None, limit: int = 0) -> list[dict]:
    out = [p for p in prompts
           if (not item_set or p["item_set"] in item_set)
           and (not items or p["item_id"] in items)
           and (not conditions or p["condition"] in conditions)
           and (not wordings or p["wording"] in wordings)
           and (not orderings or p["ordering"] in orderings)]
    return out[:limit] if limit else out


def guard_purpose(prompts: list[dict], purpose: str) -> None:
    if purpose not in PURPOSES:
        raise RunError(f"purpose must be one of {PURPOSES}")
    if purpose in ("smoke", "pilot"):
        bad = [p["prompt_id"] for p in prompts if p["item_set"] in BLOCKED_IN_PILOT]
        if bad:
            raise RunError(f"{len(bad)} confirmatory/robustness prompts in a {purpose} run, "
                           f"e.g. {bad[:3]}")


def parse_model_conditions(s: str | None) -> dict[str, set[str]]:
    """'arete_parent:default,arete:default' -> {model: {conditions}}."""
    out: dict[str, set[str]] = {}
    for part in (s or "").split(","):
        if part.strip():
            m, c = part.split(":")
            out.setdefault(m.strip(), set()).add(c.strip())
    return out


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def new_run_id(label: str) -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y%m%d-%H%M") + f"-{label}"


def n_expected(prompts: list[dict], n_samples: int) -> dict[str, int]:
    out: dict[str, int] = {}
    for p in prompts:
        out[p["condition"]] = out.get(p["condition"], 0) + n_samples
    return out


def plan_table(per_model: dict[str, list[dict]], cfg: dict, n_samples: int,
               spp: dict[str, float] | None = None) -> tuple[str, float]:
    lines = [f"{'model':15} {'gpu':10} {'prompts':>8} {'rows':>8} {'s/prompt':>8} {'GPU h':>6} {'est $':>6}"]
    total = 0.0
    for m, ps in per_model.items():
        gpu = cfg[m]["gpu"]
        s = (spp or {}).get(m) or GUESS_SPP[gpu]
        hours = (len(ps) * n_samples * s + GUESS_LOAD[gpu]) / 3600
        cost = hours * PRICE[gpu]
        total += cost
        lines.append(f"{m:15} {gpu:10} {len(ps):>8} {len(ps) * n_samples:>8} {s:>8.2f} "
                     f"{hours:>6.2f} {cost:>6.2f}")
    lines.append(f"{'total':>53} {total:>6.2f}")
    return "\n".join(lines), total


def model_options(mcfg: dict, seed: int, n_samples: int, thinking: bool = False,
                  batch_samples: bool = False, max_new_tokens: int = 0, part_size: int = 0,
                  system_prompt: str | None = None) -> dict:
    """The options one `run_model` call gets. `part_size` (0 = the runner's default of 100) only sets
    how many rows go into each saved part, so a long run can be watched and stopped without losing
    finished prompts; it never changes a row."""
    return {"repo": mcfg["repo"], "revision": mcfg["revision"], "run_seed": seed,
            "system_prompt": system_prompt, "n_samples": n_samples,
            "thinking": thinking, "batch_samples": batch_samples,
            **({"max_new_tokens": max_new_tokens} if max_new_tokens else {}),
            **({"part_size": part_size} if part_size else {})}


def write_manifest(run_id: str, purpose: str, prompts_path: Path, method: str,
                   per_model: dict[str, list[dict]], cfg: dict, n_samples: int, seed: int,
                   tc: dict, extra: dict | None = None, thinking: bool = False,
                   system_prompt: str | None = None) -> Path:
    path = OUTPUTS / run_id / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    man = json.loads(path.read_text()) if path.exists() else {
        "run_id": run_id,
        "schema_version": SCHEMA_VERSION,
        "purpose": purpose,
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
        "uv_lock_sha256": file_sha256(ROOT / "uv.lock"),
        "items_sha256": file_sha256(ITEMS),
        "prompts_file": str(prompts_path.resolve().relative_to(ROOT)),
        "prompts_sha256": file_sha256(prompts_path),
        "seed": seed,
        "modal_image_id": None,
        "parser_version": PARSER_VERSION,
        "goqa_revision": None,
        "blind_key_sha256": None,
        "gate_result": None,
        "started_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "finished_at": None,
        "models": {},
    }
    if man["purpose"] != purpose or man["prompts_sha256"] != file_sha256(prompts_path):
        raise RunError(f"{run_id} exists with a different purpose or prompts file")
    man.update(extra or {})
    for m, ps in per_model.items():
        tm = tc["models"][m]
        entry = man["models"].get(m, {})
        entry.update({
            "repo": cfg[m]["repo"], "revision": cfg[m]["revision"], "gpu": cfg[m]["gpu"],
            "dtype": "bfloat16", "tokenizer_sha256": tm["tokenizer_sha256"],
            "chat_template_sha256": tm["chat_template_sha256"], "enable_thinking": thinking,
            "system_prompt": system_prompt, "label_token_ids": tm["label_token_ids"], "method": method,
            "n_expected": n_expected(ps, n_samples), "n_rows": entry.get("n_rows", {}),
        })
        man["models"][m] = entry
    path.write_text(json.dumps(man, indent=1) + "\n")
    return path


# ---------------------------------------------------------------------------------------
# Modal entrypoint (imported lazily so the helpers above can be tested without Modal)
# ---------------------------------------------------------------------------------------

try:
    from src.modal_app import app, run_model
except Exception:  # pragma: no cover - tests import the helpers only
    app = run_model = None

if app is not None:

    @app.local_entrypoint()
    def run_open(run_label: str = "", purpose: str = "", models: str = "parent",
             prompts: str = str(PROMPTS), item_set: str = "", items_file: str = "",
             conditions: str = "", wordings: str = "", orderings: str = "",
             model_conditions: str = "", method: str = "logprob", n_samples: int = 1,
             limit: int = 0, run_id: str = "", dry_run: bool = False, extra_json: str = "",
             spp_json: str = "", max_new_tokens: int = 0, thinking: bool = False,
             batch_samples: bool = False, part_size: int = 0, system_prompt_file: str = ""):
        cfg = yaml.safe_load((ROOT / "config" / "models.yaml").read_text())["models"]
        seed = int(yaml.safe_load((ROOT / "config" / "run.yaml").read_text())["seed"])
        keys = list(cfg) if models == "all" else [m.strip() for m in models.split(",")]
        if not purpose or not (run_label or run_id):
            raise RunError("--purpose and --run-label (or --run-id) are required")
        if method == "sampled" and n_samples < 1:
            raise RunError("--n-samples must be at least 1")
        if method == "logprob" and not thinking:
            n_samples = 1
        ppath = Path(prompts).resolve()
        system_prompt = Path(system_prompt_file).read_text() if system_prompt_file else None
        if system_prompt is not None:
            if not system_prompt.strip():
                raise RunError(f"{system_prompt_file} is empty")
            if not all(p["condition"] == "sysprompt" for p in load_prompts(ppath)):
                raise RunError("--system-prompt-file needs a prompts file whose condition is sysprompt")
        tc = check_template_guard(ppath, keys)
        allp = load_prompts(ppath)
        items = set(Path(items_file).read_text().split()) if items_file else None
        mc = parse_model_conditions(model_conditions)
        per_model = {}
        for m in keys:
            ps = select(allp, csv_set(item_set), items, mc.get(m) or csv_set(conditions),
                        csv_set(wordings), csv_set(orderings), limit)
            guard_purpose(ps, purpose)
            if not ps:
                raise RunError(f"no prompts selected for {m}")
            per_model[m] = ps
        table, total = plan_table(per_model, cfg, n_samples, json.loads(spp_json) if spp_json else None)
        print(table)
        if dry_run:
            print("dry run: nothing launched")
            return
        rid = run_id or new_run_id(run_label)
        mpath = write_manifest(rid, purpose, ppath, method, per_model, cfg, n_samples, seed, tc,
                               json.loads(extra_json) if extra_json else None, thinking=thinking,
                               system_prompt=system_prompt)
        print(f"run_id {rid}; manifest {mpath.relative_to(ROOT)}")
        print(f"fetch: uv run python -m src.fetch_outputs --run-id {rid}")
        print(f"check: uv run python -m src.check_outputs --run-id {rid}")
        calls = {}
        for m, ps in per_model.items():
            fn = run_model if cfg[m]["gpu"] == "L4" else run_model.with_options(gpu=cfg[m]["gpu"])
            calls[m] = fn.spawn(m, rid, method, ps, model_options(
                cfg[m], seed, n_samples, thinking, batch_samples, max_new_tokens, part_size, system_prompt))
        for m, c in calls.items():
            try:
                print(m, json.dumps(c.get()))
            except Exception as e:
                print(f"{m} FAILED: {type(e).__name__}: {str(e)[:300]}")
