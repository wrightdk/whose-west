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

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_sync(uv_project_dir=str(ROOT), extra_options="--no-dev")
    .env({"HF_HOME": HF_HOME, "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_python_source("src")
)

hf_secret = modal.Secret.from_name("huggingface")


def load_pinned(repo: str, revision: str):
    """Download (or reuse from the Volume) one repo at one revision, and load it on the GPU.

    Returns (processor, model, revision_loaded). revision_loaded is the commit hash of the
    snapshot actually loaded; it must equal the pinned revision.
    """
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForMultimodalLM, AutoProcessor

    local_dir = snapshot_download(repo_id=repo, revision=revision)
    weights.commit()  # persist any newly downloaded files for later runs

    revision_loaded = Path(local_dir).name  # snapshots/<commit hash>
    if revision_loaded != revision:
        raise RuntimeError(f"{repo}: pinned {revision} but loaded {revision_loaded}")

    processor = AutoProcessor.from_pretrained(local_dir)
    model = AutoModelForMultimodalLM.from_pretrained(
        local_dir, dtype=torch.bfloat16, device_map="cuda"
    )
    model.eval()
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
