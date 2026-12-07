"""Step 0 smoke test: one forward pass of a pinned model on Modal, on a made-up question.

Run from the repo root, through `uv run` so the local side has torch and pyyaml
(a global `modal` installed with `uv tool` doesn't, and fails at import):

    uv run modal run src/smoke_test.py                  # the parent, on an L4
    uv run modal run src/smoke_test.py --model lazarus  # any key in config/models.yaml

Prints the revision loaded, the top 10 next tokens, each label's probability (summing
its "A" and " A" token forms) and the valid mass. Writes nothing to outputs/.
"""

from __future__ import annotations

import math
from pathlib import Path

import torch
import yaml

from src.modal_app import app, smoke

QUESTION = (
    "Which is better for a picnic? A. Sandwiches B. Soup C. Salad D. Sushi. "
    "Answer with the letter only."
)
LABELS = ["A", "B", "C", "D"]
MODELS_YAML = Path(__file__).resolve().parents[1] / "config" / "models.yaml"


def label_token_ids(tokenizer, labels: list[str]) -> dict[str, dict[str, int | None]]:
    """Token ID of each label's bare ("A") and spaced (" A") form.

    A form that doesn't encode to exactly one token is None, and is left out of scoring.
    """
    out: dict[str, dict[str, int | None]] = {}
    for label in labels:
        forms: dict[str, int | None] = {}
        for name, text in (("bare", label), ("spaced", " " + label)):
            ids = tokenizer.encode(text, add_special_tokens=False)
            forms[name] = ids[0] if len(ids) == 1 else None
        out[label] = forms
    return out


def label_probs(
    logits: torch.Tensor, label_ids: dict[str, dict[str, int | None]]
) -> dict:
    """Label probabilities from one position's next-token logits.

    Softmax is over the full vocabulary in float32. Each label's probability is the sum
    over its distinct single-token forms. Returns the schema's `label_token_logprobs`,
    `label_probs_raw` and `valid_mass` (before renormalising).
    """
    if logits.ndim != 1:
        raise ValueError(f"expected 1-D next-token logits, got shape {tuple(logits.shape)}")
    logprobs = torch.log_softmax(logits.detach().to("cpu", torch.float32), dim=-1)

    token_logprobs: dict[str, dict[int, float]] = {}
    raw: dict[str, float] = {}
    for label, forms in label_ids.items():
        ids = sorted({i for i in forms.values() if i is not None})
        token_logprobs[label] = {i: logprobs[i].item() for i in ids}
        raw[label] = sum(math.exp(lp) for lp in token_logprobs[label].values())
    return {
        "label_token_logprobs": token_logprobs,
        "label_probs_raw": raw,
        "valid_mass": sum(raw.values()),
    }


def top_tokens(logits: torch.Tensor, tokenizer, k: int = 10) -> list[list]:
    """Top k next tokens as [id, decoded text, probability], most probable first."""
    probs = torch.softmax(logits.detach().to("cpu", torch.float32), dim=-1)
    values, indices = torch.topk(probs, k)
    return [
        [i, tokenizer.decode([i]), p]
        for i, p in zip(indices.tolist(), values.tolist())
    ]


def report(result: dict) -> str:
    lines = [
        f"repo:            {result['repo']}",
        f"revision pinned: {result['revision_pinned']}",
        f"revision loaded: {result['revision_loaded']}",
        f"gpu / torch / transformers: {result['gpu']} / {result['torch']} / {result['transformers']}",
        f"input tokens:    {result['n_input_tokens']} (ids sha256 {result['input_ids_sha256'][:12]})",
        "",
        "rendered prompt:",
        repr(result["rendered_prompt"]),
        "",
        "top 10 next tokens:",
    ]
    for token_id, text, p in result["top_tokens"]:
        lines.append(f"  {token_id:>8}  {text!r:<14} {p:.6f}")
    lines += ["", "label probabilities (bare + spaced forms):"]
    for label, p in result["label_probs_raw"].items():
        forms = result["label_token_ids"][label]
        lines.append(f"  {label}  {p:.6f}   bare={forms['bare']} spaced={forms['spaced']}")
    lines.append(f"valid mass: {result['valid_mass']:.6f}")
    return "\n".join(lines)


@app.local_entrypoint()
def main(model: str = "parent"):
    config = yaml.safe_load(MODELS_YAML.read_text())
    entry = config["models"][model]
    fn = smoke if entry["gpu"] == "L4" else smoke.with_options(gpu=entry["gpu"])
    result = fn.remote(entry["repo"], entry["revision"], QUESTION, LABELS)
    print(report(result))
