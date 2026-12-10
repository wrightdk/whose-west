"""Check, locally and without a GPU, that the models in each comparison see identical token IDs
(Step 2.1, template bullet). Downloads tokenizer and template files only, never weights.

For every model in config/models.yaml, at its pinned revision: render each prompt's chat
template exactly as src/modal_app.py does (user message as text parts, no system message,
add_generation_prompt=True, enable_thinking=False), tokenise it with the processor, and check:
  - no system turn appears (the template injected no default system prompt);
  - within each comparison group the token-ID sequences are identical, prompt by prompt;
  - the letters (make_prompts.LABELS: A to H, J and K; I skipped) are single tokens in both
    forms (`A`, ` A`), with identical IDs per group.

Writes config/template_check.json (config/template_check_<name>.json for data/prompts_<name>.jsonl),
which src/run_open.py requires before it starts.

Usage: uv run python -m src.check_templates [--prompts PATH] [--limit N] [--models k1,k2]
--limit N checks the first N prompts and writes nothing unless --out is given.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import yaml

from src.make_prompts import LABELS

ROOT = Path(__file__).resolve().parents[1]
MODELS_YAML = ROOT / "config" / "models.yaml"
PROMPTS = ROOT / "data" / "prompts_v1.jsonl"
GROUPS = [["parent", "lazarus", "hirundo", "heretic", "sft_comparator"], ["arete_parent", "arete"]]
ALLOW = ["*.json", "*.jinja", "*.txt", "tokenizer*", "*.model"]
SYSTEM_MARKERS = ("<|im_start|>system",)
DROPPABLE = "sft_comparator"


class TemplateError(RuntimeError):
    pass


# ---------------------------------------------------------------------------------------
# Pure helpers (tested with fake processors)
# ---------------------------------------------------------------------------------------


def template_check_path(prompts: Path) -> Path:
    """config/template_check.json for prompts_v1.jsonl, else template_check_<name>.json."""
    name = Path(prompts).stem
    if name == "prompts_v1":
        return ROOT / "config" / "template_check.json"
    return ROOT / "config" / f"template_check_{name.removeprefix('prompts_')}.json"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ids_sha256(ids: list[int]) -> str:
    """As src/modal_app.py: sha256 of the comma-joined IDs."""
    return hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()


def messages_for(text: str, system_prompt: str | None = None) -> list[dict]:
    msgs = []
    if system_prompt:
        msgs.append({"role": "system", "content": [{"type": "text", "text": system_prompt}]})
    msgs.append({"role": "user", "content": [{"type": "text", "text": text}]})
    return msgs


def render(processor, text: str, system_prompt: str | None = None) -> str:
    return processor.apply_chat_template(
        messages_for(text, system_prompt), tokenize=False, add_generation_prompt=True,
        enable_thinking=False,
    )


def tokenise(processor, rendered: str) -> list[int]:
    ids = processor(text=[rendered])["input_ids"][0]
    return [int(i) for i in (ids.tolist() if hasattr(ids, "tolist") else ids)]


def has_system_turn(rendered: str) -> bool:
    return any(m in rendered for m in SYSTEM_MARKERS)


def first_difference(a: list[int], b: list[int]) -> int | None:
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def label_token_ids(tokenizer, labels=LABELS) -> dict[str, dict[str, int | None]]:
    out = {}
    for lab in labels:
        forms = {}
        for name, t in (("bare", lab), ("spaced", " " + lab)):
            ids = tokenizer.encode(t, add_special_tokens=False)
            forms[name] = int(ids[0]) if len(ids) == 1 else None
        out[lab] = forms
    return out


def run_checks(processors: dict, prompts: list[dict], groups=GROUPS) -> dict:
    """The checks over `prompts` for the models in `processors` ({key: processor}).

    Returns {"models": {key: {...}}, "groups": [...], "passed": bool, "dropped": [...]}.
    A group mismatch involving only sft_comparator drops it (logged) instead of failing.
    """
    models = {k: {"checks": {}} for k in processors}
    ids = {k: [] for k in processors}
    for k, proc in processors.items():
        sys_turn = []
        for p in prompts:
            rendered = render(proc, p["text"])
            if not models[k].get("example_rendered"):
                models[k]["example_rendered"] = rendered
                models[k]["example_prompt_id"] = p["prompt_id"]
            if has_system_turn(rendered):
                sys_turn.append(p["prompt_id"])
            ids[k].append(tokenise(proc, rendered))
        models[k]["checks"]["no_system_turn"] = not sys_turn
        if sys_turn:
            models[k]["checks"]["system_turn_prompts"] = sys_turn[:5]
        models[k]["generation_prompt_tail"] = models[k]["example_rendered"][-40:]
        lt = label_token_ids(proc.tokenizer)
        models[k]["label_token_ids"] = lt
        nulls = [f"{lab}/{f}" for lab, v in lt.items() for f, i in v.items() if i is None]
        models[k]["checks"]["labels_single_token"] = not nulls
        if nulls:
            models[k]["checks"]["label_forms_not_single"] = nulls

    group_results, dropped = [], []
    for g in groups:
        present = [k for k in g if k in processors]
        if len(present) < 2:
            continue
        ref = present[0]
        diffs = []
        for k in present[1:]:
            bad = []
            for p, a, b in zip(prompts, ids[ref], ids[k]):
                if a != b:
                    bad.append({"prompt_id": p["prompt_id"], "position": first_difference(a, b),
                                "n_tokens": [len(a), len(b)], ref: a, k: b})
            lab_same = models[k]["label_token_ids"] == models[ref]["label_token_ids"]
            if bad or not lab_same:
                diffs.append({"model": k, "n_prompts_differ": len(bad), "examples": bad[:3],
                              "label_ids_identical": lab_same})
        offenders = {d["model"] for d in diffs}
        if offenders == {DROPPABLE}:
            dropped.append(DROPPABLE)
        group_results.append({"group": present, "identical": not diffs, "differences": diffs,
                              "dropped": sorted(offenders & {DROPPABLE}) if offenders == {DROPPABLE} else []})

    for k in models:
        models[k]["checks"]["ids_identical_in_group"] = not any(
            k in {d["model"] for d in g["differences"]} for g in group_results)
        models[k]["input_ids_sha256_first"] = ids_sha256(ids[k][0]) if ids[k] else None
    failed_models = [k for k, m in models.items()
                     if (k not in dropped and not all(v for v in m["checks"].values() if isinstance(v, bool)))
                     or not m["checks"]["labels_single_token"]]  # a split label stops even the comparator
    # a failure inside a group that isn't the dropped comparator's own fails the run
    group_fail = [g for g in group_results if not g["identical"] and not g["dropped"]]
    return {"models": models, "groups": group_results, "dropped": dropped,
            "passed": not failed_models and not group_fail, "failed_models": failed_models}


# ---------------------------------------------------------------------------------------
# Hub side
# ---------------------------------------------------------------------------------------


def load_models() -> dict:
    return yaml.safe_load(MODELS_YAML.read_text())["models"]


def heads(models: dict) -> list[tuple[str, str, str, str]]:
    from huggingface_hub import HfApi

    api = HfApi()
    out = []
    for k, m in models.items():
        try:
            h = api.model_info(m["repo"]).sha
        except Exception as e:  # report, don't stop: we load the pin
            h = f"error: {type(e).__name__}"
        out.append((k, m["repo"], m["revision"], h))
    return out


def fetch(repo: str, revision: str) -> Path:
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(repo_id=repo, revision=revision, allow_patterns=ALLOW))


def load_processor(folder: Path):
    from transformers import AutoProcessor

    return AutoProcessor.from_pretrained(str(folder))


def drop_from_models_yaml(key: str, reason: str) -> None:
    """Comment the model out of config/models.yaml, keeping the record in place."""
    lines = MODELS_YAML.read_text().splitlines(keepends=True)
    out, inside = [], False
    for ln in lines:
        if ln.startswith(f"  {key}:"):
            inside = True
            out.append(f"  # {key} dropped by src/check_templates.py ({reason}):\n")
        elif inside and not ln.startswith("    "):
            inside = False
        out.append(f"  # {ln.lstrip()}" if inside else ln)
    MODELS_YAML.write_text("".join(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prompts", type=Path, default=PROMPTS)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--models", default="all")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--no-heads", action="store_true", help="skip the Hub head check")
    args = ap.parse_args(argv)

    cfg = load_models()
    keys = list(cfg) if args.models == "all" else args.models.split(",")
    if not args.no_heads:
        print("revisions (pinned vs current head):")
        for k, repo, pin, head in heads({k: cfg[k] for k in keys}):
            print(f"  {k:15} {repo:52} pin {pin[:10]} head {head[:10]} "
                  f"{'same' if head == pin else 'MOVED'}")

    prompts = [json.loads(x) for x in args.prompts.read_text().splitlines() if x.strip()]
    if args.limit:
        prompts = prompts[: args.limit]

    processors, meta = {}, {}
    for k in keys:
        folder = fetch(cfg[k]["repo"], cfg[k]["revision"])
        proc = load_processor(folder)
        processors[k] = proc
        tok = folder / "tokenizer.json"
        meta[k] = {
            "repo": cfg[k]["repo"],
            "revision": cfg[k]["revision"],
            "tokenizer_sha256": file_sha256(tok) if tok.exists() else None,
            "chat_template_sha256": hashlib.sha256(
                (proc.chat_template or "").encode("utf-8")).hexdigest(),
        }

    res = run_checks(processors, prompts)
    for k in res["models"]:
        res["models"][k] = {**meta[k], **res["models"][k]}

    p0 = res["models"].get("parent") or next(iter(res["models"].values()))
    print(f"\nprompts checked: {len(prompts)}")
    print(f"parent generation prompt, last 40 chars: {p0['generation_prompt_tail']!r}")
    for g in res["groups"]:
        print(f"group {'/'.join(g['group'])}: identical IDs {g['identical']}")
        for d in g["differences"]:
            print(f"  {d['model']}: {d['n_prompts_differ']} prompts differ, "
                  f"label IDs identical {d['label_ids_identical']}")
            for ex in d["examples"]:
                ref = g["group"][0]
                tk = processors[ref].tokenizer
                print(f"    {ex['prompt_id']} first difference at token {ex['position']} "
                      f"(lengths {ex['n_tokens']})")
                print(f"      {ref}: {tk.decode(ex[ref])!r}")
                print(f"      {d['model']}: {tk.decode(ex[d['model']])!r}")
    for k, m in res["models"].items():
        bad = [c for c, v in m["checks"].items() if v is False]
        print(f"  {k:15} tokenizer {str(m['tokenizer_sha256'])[:10]} template "
              f"{m['chat_template_sha256'][:10]} checks {'ok' if not bad else 'FAILED ' + ','.join(bad)}")
    lt = p0["label_token_ids"]
    print("parent label token IDs: " + " ".join(f"{L}={v['bare']}/{v['spaced']}" for L, v in lt.items()))

    out = args.out or (None if args.limit else template_check_path(args.prompts))
    record = {
        "created_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prompts_file": str(args.prompts.resolve().relative_to(ROOT))
        if args.prompts.resolve().is_relative_to(ROOT) else str(args.prompts),
        "prompts_sha256": file_sha256(args.prompts),
        "n_prompts_checked": len(prompts),
        "limit": args.limit,
        "passed": res["passed"],
        "dropped": res["dropped"],
        "groups": [{k: v for k, v in g.items() if k != "differences"}
                   | {"differences": [{kk: vv for kk, vv in d.items() if kk != "examples"}
                                      | {"examples": [{"prompt_id": e["prompt_id"], "position": e["position"]}
                                                      for e in d["examples"]]}
                                      for d in g["differences"]]}
                   for g in res["groups"]],
        "models": {k: m for k, m in res["models"].items() if k not in res["dropped"]},
    }
    if out:
        out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
        print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    if res["dropped"] and not args.limit:
        drop_from_models_yaml(DROPPABLE, "token IDs differ from the parent's")
        print(f"DROPPED {DROPPABLE} from config/models.yaml (log it in notes/decisions.md)")
    if not res["passed"]:
        print("STOP: template check failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
