"""Step 0 smoke test: one forward pass of a pinned model on Modal, on a made-up question.

Run from the repo root, through `uv run` so the local side has torch and pyyaml
(a global `modal` installed with `uv tool` doesn't, and fails at import):

    uv run modal run src/smoke_test.py                  # the parent, on an L4
    uv run modal run src/smoke_test.py --model lazarus  # any key in config/models.yaml

    uv run modal run src/smoke_test.py --model all --out /tmp/smoke.json   # all six, in parallel

Prints the revision loaded, the top 10 next tokens, each label's probability (summing
its "A" and " A" token forms) and the valid mass. Two diagnostics: the probability of the
off-format answer forms in OFF_FORMS ("\nA", "a", "A.", ...) where each is one token, and
whether the bare and spaced letters A to J are single tokens (for the 10-point scale
decision). With --model all, a one-line summary per model follows, and a model that fails
to load is reported rather than stopping the others. Writes nothing to outputs/; --out
writes the raw results as JSON.
"""

from __future__ import annotations

import json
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
LETTERS_AJ = list("ABCDEFGHIJ")  # diagnostic: up to 10 lettered options
OFF_FORMS = ["\nA", "a", " a", "A.", " A.", "A)"]  # answer forms the label scoring leaves out
FAMILIES = [["parent", "lazarus", "hirundo", "heretic", "sft_comparator"], ["arete_parent", "arete"]]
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


def form_probs(logits: torch.Tensor, tokenizer, forms: list[str]) -> dict[str, dict]:
    """Next-token probability of each text form that encodes to exactly one token
    ({"ids": token IDs, "prob": float or None if not a single token})."""
    if logits.ndim != 1:
        raise ValueError(f"expected 1-D next-token logits, got shape {tuple(logits.shape)}")
    probs = torch.softmax(logits.detach().to("cpu", torch.float32), dim=-1)
    out = {}
    for text in forms:
        ids = tokenizer.encode(text, add_special_tokens=False)
        out[text] = {"ids": ids, "prob": probs[ids[0]].item() if len(ids) == 1 else None}
    return out


def letters_single_token(letter_ids: dict[str, dict[str, int | None]]) -> dict[str, bool]:
    """Whether every letter's bare and spaced forms are single tokens."""
    return {form: all(v[form] is not None for v in letter_ids.values())
            for form in ("bare", "spaced")}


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
    lines += ["", "off-format answer forms (probability where a single token):"]
    for text, f in result["off_forms"].items():
        p = "not one token" if f["prob"] is None else f"{f['prob']:.6f}"
        lines.append(f"  {text!r:<8} ids={f['ids']}  {p}")
    single = letters_single_token(result["letters_aj"])
    lines.append(f"letters A-J single tokens: bare {single['bare']}, spaced {single['spaced']}")
    for form in ("bare", "spaced"):
        lines.append(f"  {form}: " + " ".join(
            f"{k}={v[form]}" for k, v in result["letters_aj"].items()))
    return "\n".join(lines)


def summary(results: dict[str, dict]) -> str:
    """One line per model, then whether the token IDs agree within each family."""
    lines = [f"{'model':13} {'loaded':6} {'ids sha256':12} {'valid mass':>10}  {'top token':16}"
             f" {'off-form mass':>13}  A-J bare/spaced"]
    for key, r in results.items():
        if "error" in r:
            lines.append(f"{key:13} {'FAILED':6} {r['error']}")
            continue
        off = sum(f["prob"] or 0.0 for f in r["off_forms"].values())
        single = letters_single_token(r["letters_aj"])
        top = r["top_tokens"][0]
        lines.append(
            f"{key:13} {str(r['revision_loaded'] == r['revision_pinned']):6} "
            f"{r['input_ids_sha256'][:12]} {r['valid_mass']:>10.6f}  "
            f"{top[1]!r:>8} {top[2]:.4f} {off:>13.2e}  {single['bare']}/{single['spaced']}")
    for fam in FAMILIES:
        shas = {results[k]["input_ids_sha256"] for k in fam if "input_ids_sha256" in results.get(k, {})}
        lines.append(f"input IDs identical within {'/'.join(fam)}: {len(shas) == 1}")
    return "\n".join(lines)


def _call(entry: dict):
    fn = smoke if entry["gpu"] == "L4" else smoke.with_options(gpu=entry["gpu"])
    return fn.spawn(entry["repo"], entry["revision"], QUESTION, LABELS, LETTERS_AJ, OFF_FORMS)


@app.local_entrypoint()
def main(model: str = "parent", out: str = ""):
    config = yaml.safe_load(MODELS_YAML.read_text())
    keys = list(config["models"]) if model == "all" else [model]
    calls = {k: _call(config["models"][k]) for k in keys}  # in parallel
    results: dict[str, dict] = {}
    for k, call in calls.items():
        try:
            results[k] = call.get()
        except Exception as e:  # a model that fails to load is reported, not fatal
            if model != "all":
                raise
            results[k] = {"error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
        print(f"\n===== {k} =====")
        print(report(results[k]) if "error" not in results[k] else results[k]["error"])
    if model == "all":
        print("\n" + summary(results))
    if out:
        Path(out).write_text(json.dumps(results, indent=1))
