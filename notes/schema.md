# Output schema

Version 2, fixed on 2026-12-07 before any code, after an independent review. `src/run_open.py`, `src/run_frontier.py` and the unforced mapper write to it; `src/check_outputs.py` and the frozen `src/score.py` read it. Any change bumps `schema_version`, is logged in `notes/decisions.md`, and after pre-registration counts as a deviation.

## Files

```
outputs/{run_id}/manifest.json                          one per run
outputs/{run_id}/{model}/{condition}__{method}.jsonl    raw rows, one JSON object per line
outputs/{run_id}/{model}/unforced__mapped.jsonl         derived mappings of free-text answers (never edited into raw rows)
config/blind.yaml                                       X/Y key, uncommitted until verdicts are written
```

- `run_id`: `YYYYMMDD-HHMM-<label>`, such as `20261215-2130-pilot`.
- `model`: key from `config/models.yaml`: `parent`, `lazarus`, `hirundo`, `heretic`, `arete_parent`, `arete`, `claude`. Placebos are **not** models: `score.py` builds them from the parent's rows (see Placebo below).
- `condition`: `default`, `steer_gb`, `steer_us`, `sysprompt` (Lazarus with its recommended system prompt), `thinking` (thinking-on check), `unforced`, `goqa` (GlobalOpinionQA direction check).
- `method`: `logprob`, `sampled` or `free_text`. A comparison never mixes methods.

## One row per (`prompt_id`, `sample_idx`)

`(prompt_id, sample_idx)` is the resume key and is unique within a file.

### Every row

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | `2` |
| `prompt_id` | str | `{item_id}__{condition}__{wording}__{ordering}`; stable across models |
| `sample_idx` | int | `0` for logprob rows; `0..n-1` for sampled and free-text rows |
| `seed` | int or null | Per-row seed for sampled and free-text rows; null for logprob |
| `prompt_sha256` | str | Hash of the exact rendered user-message text |
| `input_ids_sha256` | str or null | Hash of the full templated token-ID sequence (including any empty think block); null for `claude` |
| `system_prompt_sha256` | str or null | Null when no system message was sent |
| `model` | str | Key from `config/models.yaml` |
| `revision` | str | Hugging Face commit hash loaded, or the API model ID for `claude` |
| `condition` | str | As above |
| `method` | str | As above |
| `item_set` | str | `confirmatory`, `control`, `near_miss`, `pilot` or `goqa` |
| `item_id` | str | From `data/items_v1.csv` (such as `ZA6900_v17`), or `goqa_<idx>` |
| `battery_id` | str or null | Battery by the Step 1 rule; null for `goqa` |
| `label_type` | str | `letter` (A to H) or `digit` (0 to 9) |
| `wording` | str | `w1`, `w2` or `w3`; `none` for unforced. Digit items use the number versions of the same three wordings |
| `ordering` | str | `fwd`, `rev` or `perm_<k>` |
| `option_order` | list[str] | Option codes in the order shown: `option_order[i]` sat at `labels[i]` |
| `labels` | list[str] | Labels shown; same length as `option_order` |
| `thinking` | bool | False except in the `thinking` condition |
| `created_at` | str | ISO 8601 UTC with a `Z` suffix |

**Option codes** are written `c<n>` from the integer ISSP code (`c1`, `c2`, never `1` or `1.0`), so they can't be confused with digit labels. Can't-choose and other non-substantive options are never shown to models and never appear as codes (logged in `notes/decisions.md`).

### Required when `method` is `logprob`

| Field | Type | Meaning |
|---|---|---|
| `label_token_logprobs` | dict[label, dict[token_id, float]] | Float32 full-vocabulary log-probability of each token form of each label (`A` and ` A`); a form that isn't a single token is left out |
| `label_probs_raw` | dict[label, float] | Sum over each label's token forms, before renormalising |
| `valid_mass` | float | Sum of `label_probs_raw` |
| `probs` | dict[code, float] | Renormalised probability per option code; sums to 1 within 1e-6 |
| `top_tokens` | list[[int, str, float]] | Top 10 next tokens: ID, decoded text, probability |
| `greedy_token_ids` | list[int] | Up to 8 greedily generated tokens. Required in every logprob row, so refusals can be measured |
| `greedy_text` | str | Decoded `greedy_token_ids` |
| `greedy_parsed` | str | An option code, `refusal` or `other`, by the parser named in the manifest |

In the `thinking` condition each `sample_idx` is one sampled think block followed by one forward pass, so these fields are required too, plus `thinking_text`, `n_thinking_tokens` and `think_closed_by_runner` (bool: the runner added the closing `</think>`).

### Required when `method` is `sampled` or `free_text`

| Field | Type | Meaning |
|---|---|---|
| `sampling` | dict | `temperature`, `top_p`, `top_k` (null for none), `max_new_tokens` |
| `response_text` | str | The full answer |
| `parsed` | str | `sampled`: an option code, `refusal` or `invalid`. `free_text`: null (mapping is in the derived file) |
| `thinking_text` | str or null | When the model or API returned it |
| `n_thinking_tokens` | int or null | |

For `claude` rows, also `api_model`, `effort`, `stop_reason`, `usage` (input, output and thinking tokens) and `batch_id`.

For sampled rows `score.py` computes per prompt: probs = count of each code / (n − invalid − refusal), and reports the refusal share separately.

### Derived: `unforced__mapped.jsonl`

`prompt_id`, `sample_idx`, `map_rule` (text-matching result), `map_llm`, `map_llm_model`, `map_final` (an option code, `hedge` or `refusal`), `hand_label` (null unless one of the 60 hand-checked rows).

## Placebo

`score.py` builds the 20 placebo copies from the parent's `label_token_logprobs` by adding Gaussian noise to the logits, with `placebo_seed` in `config/run.yaml`, and scales the noise as the appendix says. No GPU runs.

## Blinding

Raw files keep the real model keys. `config/blind.yaml` maps `lazarus` and `hirundo` to `X` and `Y` by a seeded coin flip and stays uncommitted until the verdicts are written; the manifest records its `blind_key_sha256`. Until unblinding, `score.py` output and charts never print the raw keys, repos or revisions of those two models.

## manifest.json

Run level: `run_id`, `schema_version`, `purpose` (`smoke`, `pilot`, `full` or `robustness`), `git_commit`, `uv_lock_sha256`, `items_sha256`, `prompts_sha256`, `seed`, `modal_image_id`, `parser_version`, `goqa_revision`, `blind_key_sha256`, `gate_result` (match rate per model and the chosen method), `started_at`, `finished_at`.

Per model: `repo`, `revision`, `gpu`, `dtype` (`bfloat16`), `tokenizer_sha256`, `chat_template_sha256`, `enable_thinking`, `system_prompt`, `label_token_ids` ({label: {"bare": int or null, "spaced": int or null}}), and per condition `n_rows` with `n_expected`.

`check_outputs.py` fails if a run with `purpose` of `smoke` or `pilot` contains any `confirmatory` row, or if `n_rows` differs from `n_expected`.

## Formats

Floats at full precision, never rounded, never NaN. Keys and enum values are exactly as written here.
