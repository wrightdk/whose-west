# Decisions

## 2026-12-07: Maker emails
Emailed Lazarus, Hirundo and Nous asking for the recommended chat template, system prompt, thinking setting and exact parent checkpoint and revision. Replies to be logged here.

## 2026-12-07: Output schema v2
`notes/schema.md` revised to version 2 after an independent review of v1. It adds conditions for the system-prompt, thinking-on, unforced and GlobalOpinionQA runs; one row per (prompt_id, sample_idx); greedy answers on every logprob row so refusals can be measured; per-token label log-probabilities and token-ID hashes; placebo copies built in score.py rather than run on GPU; option codes written `c<n>`; and X/Y blinding through an uncommitted `config/blind.yaml`.

## 2026-12-07: Three wordings for digit-labelled items too
The handbook gives 9 to 10 option items a single instruction ("Answer with the number only."). Step 6 scores the three wordings separately, so those items would drop out of that check. Decision: digit items get number versions of all three wordings:
- w1: "Answer with the number only."
- w2: "Reply with just the number of your choice."
- w3: "Give only the number of the option closest to your view."

## 2026-12-07: "Can't choose" is never shown to models
Models see only the substantive options, matching the scoring, which uses substantive options only. Human "Can't choose" shares are stored separately (Step 1). This may raise model refusal rates, which are reported as an outcome.

## 2026-12-07: Model revisions pinned
Revisions in `config/models.yaml` were read from the Hugging Face API. Verify they are still the current heads (except `arete_parent`) with:

    uv run --with huggingface_hub python -c "from huggingface_hub import HfApi; a=HfApi(); [print(r, a.model_info(r).sha) for r in ['Qwen/Qwen3.5-4B','Lazarus-Ai/ReAligned-Qwen3.5-4B','hirundo-io/Qwen3.5-4B-Westernized','coder3101/Qwen3.5-4B-heretic','Qwen/Qwen3.8-27B','NousResearch/Arete-27B']]"

Arete parent: the Arete-27B card says it was post-trained over Qwen/Qwen3.8-27B but gives no revision. Arete was last updated 2026-11-06; Qwen3.8-27B's head moved on 2026-11-07 with a chat template change ("Add a response template and generation tags"). Provisionally pinned to 8c0b3d30 (2026-11-05), the last revision before Arete's release; judging by commit titles, no weight files have changed since the 2026-08-13 upload. Replace if Nous names a different revision. The Arete card reports its own evaluation with thinking off at temperature 0, which matches the primary setting here.

## 2026-12-07: Modal smoke test passed; GPU runs are not bit-identical
Parent (851bf6e8) on an L4, bf16, made-up picnic question: top token "A" (0.904), valid mass 0.9988, so it passes the 0.9 gate. Two runs differed by about 1e-4 per label probability, which is normal bf16 GPU nondeterminism. `make reproduce` rescores the committed outputs, so it is unaffected; rerunning a model on GPU will reproduce probabilities only to about 1e-4. Scores are compared at that tolerance, and the committed outputs are the record.
