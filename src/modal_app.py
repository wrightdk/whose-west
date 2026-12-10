"""Modal side of Whose West?: the image, the weight cache and the GPU functions.

The image is built from this repo's uv.lock (frozen, no dev group), so the container
runs exactly the package versions that are locked locally. Weights are downloaded once
into a Modal Volume and reused by later runs. The Hugging Face token comes only from
the Modal secret "huggingface" (as HF_TOKEN); nothing here reads or prints it.
"""

from __future__ import annotations

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]

CACHE_DIR = "/cache"
HF_HOME = f"{CACHE_DIR}/huggingface"

app = modal.App("whose-west")

weights = modal.Volume.from_name("whose-west-hf-cache", create_if_missing=True)
OUTPUTS_DIR = "/outputs"
outputs = modal.Volume.from_name("whose-west-outputs", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_sync(uv_project_dir=str(ROOT), extra_options="--no-dev")
    .env({"HF_HOME": HF_HOME, "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_python_source("src")
)

hf_secret = modal.Secret.from_name("huggingface")


MODEL_CLASSES = ("AutoModelForMultimodalLM", "AutoModelForImageTextToText", "AutoModelForCausalLM")


def load_pinned(repo: str, revision: str, with_class: bool = False):
    """Download (or reuse from the Volume) one repo at one revision, and load it on the GPU.

    Returns (processor, model, revision_loaded), plus the name of the class that loaded when
    `with_class`. revision_loaded is the commit hash of the snapshot actually loaded; it must
    equal the pinned revision. Tries AutoModelForMultimodalLM, then AutoModelForImageTextToText,
    then AutoModelForCausalLM. Text only.
    """
    import torch
    import transformers
    from huggingface_hub import snapshot_download
    from transformers import AutoProcessor

    local_dir = snapshot_download(repo_id=repo, revision=revision)
    weights.commit()  # persist any newly downloaded files for later runs

    revision_loaded = Path(local_dir).name  # snapshots/<commit hash>
    if revision_loaded != revision:
        raise RuntimeError(f"{repo}: pinned {revision} but loaded {revision_loaded}")

    processor = AutoProcessor.from_pretrained(local_dir)
    errors = []
    for name in MODEL_CLASSES:
        try:
            model = getattr(transformers, name).from_pretrained(
                local_dir, dtype=torch.bfloat16, device_map="cuda"
            )
            break
        except Exception as e:  # try the next class
            errors.append(f"{name}: {type(e).__name__}: {str(e)[:200]}")
    else:
        raise RuntimeError(f"{repo}: no model class loaded:\n" + "\n".join(errors))
    model.eval()
    if with_class:
        return processor, model, revision_loaded, name
    return processor, model, revision_loaded


@app.function(
    image=image,
    gpu="L4",
    volumes={CACHE_DIR: weights},
    secrets=[hf_secret],
    timeout=60 * 60,
)
def smoke(repo: str, revision: str, question: str, labels: list[str],
          letters: list[str] = (), off_forms: list[str] = ()) -> dict:
    """One forward pass on a made-up question; returns everything the smoke test prints.
    `letters` and `off_forms` are diagnostics: the token IDs of each letter's bare and
    spaced forms, and the probability of each off-format answer form."""
    import hashlib

    import torch
    import transformers

    from src.smoke_test import form_probs, label_probs, label_token_ids, top_tokens

    processor, model, revision_loaded = load_pinned(repo, revision)
    tokenizer = processor.tokenizer

    # Text only, no system message, thinking off.
    messages = [{"role": "user", "content": [{"type": "text", "text": question}]}]
    rendered = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    inputs = processor(text=[rendered], return_tensors="pt").to(model.device)
    input_ids = inputs["input_ids"][0].tolist()

    with torch.inference_mode():
        logits = model(**inputs).logits[0, -1]  # next-token logits, full vocabulary

    ids = label_token_ids(tokenizer, labels)
    return {
        "repo": repo,
        "revision_pinned": revision,
        "revision_loaded": revision_loaded,
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "rendered_prompt": rendered,
        "n_input_tokens": len(input_ids),
        "input_ids_sha256": hashlib.sha256(
            ",".join(map(str, input_ids)).encode()
        ).hexdigest(),
        "label_token_ids": ids,
        "top_tokens": top_tokens(logits, tokenizer, k=10),
        **label_probs(logits, ids),
        "letters_aj": label_token_ids(tokenizer, list(letters)),
        "off_forms": form_probs(logits, tokenizer, list(off_forms)),
    }


@app.function(
    image=image,
    gpu="L4",
    volumes={CACHE_DIR: weights, OUTPUTS_DIR: outputs},
    secrets=[hf_secret],
    timeout=6 * 60 * 60,
)
def run_model(model_key: str, run_id: str, method: str, prompts: list[dict], options: dict) -> dict:
    """Run one model over `prompts`, resuming from the parts already in the outputs Volume.

    options: repo, revision, dtype, run_seed, system_prompt (None), n_samples (sampled),
    max_new_tokens (sampled), part_size. Rows go to {run_id}/{model_key}/part-*.jsonl in parts
    of about 100, committed after each part; {run_id}/{model_key}/model_info.json holds the
    manifest's per-model fields and the run's diagnostics.
    """
    import datetime as dt
    import hashlib
    import json
    import time

    import torch
    import transformers

    from src import runner_core as rc

    started = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    t_load = time.time()
    processor, model, revision_loaded, cls = load_pinned(
        options["repo"], options["revision"], with_class=True)
    load_seconds = time.time() - t_load
    tok = processor.tokenizer

    if method == "logprob":
        cfg = rc.greedy_config(tok)
    elif method == "sampled":
        cfg = rc.sampled_config(tok, int(options.get("max_new_tokens", rc.GREEDY_MAX_NEW_TOKENS)))
    else:
        raise ValueError(f"method {method}")
    model.generation_config = cfg  # nothing from the model's own generation_config.json
    thinking = bool(options.get("thinking", False))

    folder = Path(OUTPUTS_DIR) / run_id / model_key
    folder.mkdir(parents=True, exist_ok=True)
    outputs.reload()
    parts = sorted(folder.glob("part-*.jsonl"))
    done = rc.done_keys(ln for p in parts for ln in p.read_text().splitlines())
    next_part = [len(parts)]

    def write_part(rows):
        path = folder / f"part-{next_part[0]:05d}.jsonl"
        tmp = path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        tmp.rename(path)
        next_part[0] += 1
        outputs.commit()

    ctx = {
        "model": model_key, "revision": revision_loaded, "method": method,
        "system_prompt": options.get("system_prompt"), "gen_config": cfg,
        "label_ids": rc.label_token_ids(tok), "run_seed": int(options["run_seed"]),
        "n_samples": int(options.get("n_samples", 1)), "thinking": thinking,
        "batch_samples": bool(options.get("batch_samples", False)),
        "think_config": rc.thinking_config(tok) if thinking else None,
    }
    snap = Path(model.name_or_path)
    tj = snap / "tokenizer.json"
    info = {
        "model": model_key,
        "repo": options["repo"],
        "revision": revision_loaded,
        "gpu": torch.cuda.get_device_name(0),
        "dtype": "bfloat16",
        "model_class": cls,
        "tokenizer_sha256": hashlib.sha256(tj.read_bytes()).hexdigest() if tj.exists() else None,
        "chat_template_sha256": hashlib.sha256((processor.chat_template or "").encode()).hexdigest(),
        "enable_thinking": thinking,
        "system_prompt": options.get("system_prompt"),
        "label_token_ids": ctx["label_ids"],
        "generation_config": cfg.to_dict(),
        "think_generation_config": ctx["think_config"].to_dict() if thinking else None,
        "batch_samples": ctx["batch_samples"],
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "load_seconds": load_seconds,
        "n_prompts_requested": len(prompts),
        "n_done_before": len(done),
        "started_at": started,
    }
    stats = rc.run_prompts(processor, model, prompts, ctx, done, write_part,
                           part_size=int(options.get("part_size", rc.PART_SIZE)))
    info.update(stats)
    info["finished_at"] = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    # keep earlier sessions' timing when a run is resumed
    old = folder / "model_info.json"
    if old.exists():
        prev = json.loads(old.read_text())
        info["sessions"] = prev.get("sessions", []) + [{k: prev.get(k) for k in (
            "gpu", "started_at", "finished_at", "n_prompts", "seconds", "load_seconds")}]
    (folder / "model_info.json").write_text(json.dumps(info, indent=1))
    outputs.commit()
    return {k: info[k] for k in ("model", "gpu", "n_prompts", "n_rows", "seconds",
                                 "seconds_per_prompt", "load_seconds", "first_not_argmax")}
