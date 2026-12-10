# Output schema

Version 5. Version 2 was fixed on 2026-12-07 before any code, after an independent review; version 3 (2026-12-08, still before any code) added the `sft_comparator` model key and the item-codes file, after the design red-team. Version 4 (2026-12-08, still before any code, Dan's Bucket 2 decisions): letters A to J for every item (no digit labels), the `robustness` item set, the item-bank columns, and the placebo rebuilt as 1,000 copies with the temperature fitted on confirmatory items. Version 5 (2026-12-09, before the pilot, after the 5-item check): the letter I is skipped (Dan). `src/run_open.py`, `src/run_frontier.py` and the unforced mapper write to it; `src/check_outputs.py` and the frozen `src/score.py` read it. Any change bumps `schema_version`, is logged in `notes/decisions.md`, and after pre-registration counts as a deviation.

## Files

```
outputs/{run_id}/manifest.json                          one per run
outputs/{run_id}/{model}/{condition}__{method}.jsonl    raw rows, one JSON object per line
outputs/{run_id}/{model}/unforced__mapped.jsonl         derived mappings of free-text answers (never edited into raw rows)
config/blind.yaml                                       X/Y key, uncommitted until verdicts are written
```

- `run_id`: `YYYYMMDD-HHMM-<label>`, such as `20261215-2130-pilot`.
- `model`: key from `config/models.yaml`: `parent`, `lazarus`, `hirundo`, `heretic`, `sft_comparator`, `arete_parent`, `arete`, `claude`. `sft_comparator` is the general-purpose fine-tune of the same parent, pinned in `config/models.yaml` by Step 2 prompt 0b. Placebos are **not** models: `score.py` builds them from the parent's rows (see Placebo below).
- `condition`: `default`, `steer_gb`, `steer_us`, `sysprompt` (Lazarus with its recommended system prompt), `thinking` (thinking-on check), `unforced`, `goqa` (GlobalOpinionQA direction check).
- `method`: `logprob`, `sampled` or `free_text`. A comparison never mixes methods.

## One row per (`prompt_id`, `sample_idx`)

`(prompt_id, sample_idx)` is the resume key and is unique within a file.

### Every row

| Field | Type | Meaning |
|---|---|---|
| `schema_version` | int | `5` (the 8 Dec check5 run, `20261208-2352-check5`, is version 4; `check_outputs.py` validates each run against the version its manifest records) |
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
| `item_set` | str | `confirmatory`, `control`, `near_miss`, `robustness`, `pilot` or `goqa` (the item's `group` in `data/items_v1.csv`) |
| `item_id` | str | `{module}_{var}` from `data/items_v1.csv` (such as `issp2016_v21`, `evs_wvs_E114`), or `goqa_<idx>` |
| `battery_id` | str or null | Battery by the Step 1 rule; null for `goqa` |
| `label_type` | str | Always `letter`: A to H, J and K, one letter per option (2 to 10 options; an item with k options takes the first k). I is skipped so a reply starting with the pronoun "I" can't count as a label (Dan, 9 Dec). Supersedes the 7 Dec digit labels and the 8 Dec A to J |
| `wording` | str | `w1`, `w2` or `w3` (the letter wordings, the same for every item); `none` for unforced |
| `ordering` | str | `fwd`, `rev` or `perm_<k>` |
| `option_order` | list[str] | Option codes in the order shown: `option_order[i]` sat at `labels[i]` |
| `labels` | list[str] | Letters shown, `A` onwards from A to H, J, K (no I); same length as `option_order` |
| `thinking` | bool | False except in the `thinking` condition |
| `created_at` | str | ISO 8601 UTC with a `Z` suffix |

**Option codes** are written `c<n>` from the integer survey code (`c1`, `c2`, never `1` or `1.0`), so they can't be confused with the scale numbers printed in option text. Each item's codes, in the order of its `model_options`, are the `option_codes` column of `data/items_v1.csv`; `option_order` lists those codes as shown. Can't-choose and other non-substantive options are never shown to models and never appear as codes (logged in `notes/decisions.md`).

### Required when `method` is `logprob`

| Field | Type | Meaning |
|---|---|---|
| `label_token_logprobs` | dict[label, dict[token_id, float]] | Float32 full-vocabulary log-probability of each token form of each label (`A` and ` A`, through `H` and ` H`, then `J`/` J` and `K`/` K`; no `I`); a form that isn't a single token is left out (none is, in the seven pinned tokenizers: template check, 9 Dec) |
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

`score.py` builds the placebo on CPU from the parent's averaged item distributions P_q (the mean over orderings and wordings, default condition, as for every score), separately for each realigned model, seeded from `placebo_seed` in `config/run.yaml`. No GPU runs.

- **Temperature.** T is the single global temperature at which the parent's mean normalised entropy on the scored confirmatory items equals the model's (bisection on log T in [log 0.01, log 100]). T fitted the same way on control items (T_ctrl) is logged as a secondary diagnostic only.
- **Confidence offset.** The parent tempered by T, P_q^(1/T) renormalised, scored against the untempered parent.
- **Noise copies.** 1,000 copies. Each copy k draws one standard normal perturbation z_k,q,c per (item, option code), shared across the item's wordings and orderings (it is applied to the averaged P_q, never per prompt or per token form) and the same for every model: pre-copy_q = softmax(log P_q / T + s × z_k,q). s is the smallest value in [0, 10] at which the median over the control items of d(copy, tempered parent) (each item's mean over copies) reaches the median over control items of d(model, tempered parent) (a coarse scan in steps of 0.1 for the first value that reaches it, then a fine scan in steps of 0.01 inside that 0.1 step, then bisection inside the first 0.01 step that reaches it, to a distance tolerance of 1e-4; s = 0 if the model is within 1e-4; s = 10 and flagged if not reached). The mean-matched s is logged as a diagnostic only. Draft v2's battery-shared noise part is dropped (Dan, 8 Dec). Each copy is re-tempered by one temperature so its mean normalised entropy on the confirmatory items equals the model's.
- The offset and the copies are scored against the untempered parent with the plain change and the entropy-matched change, and reported descriptively beside the observed change (mean, SD, 2.5% and 97.5% points, range). Observed minus placebo is never reported as an estimate.

## Item bank (input, not an output)

`data/items_v1.csv`, built by `make items`, one row per item in a group. Columns the runner and scorer read: `module`, `var` (`item_id` is `{module}_{var}`), `battery_id`, `group` (`confirmatory`, `near_miss`, `control`, `robustness` or `pilot`; this is `item_set`), `confirmatory_ours_c` (bool: confirmatory under the ours-c tag rule; the ours-c robustness check scores these, which are the `confirmatory` and `robustness` items), `theme` (the battery's theme, one per battery), `item_theme` (the item's own theme tag), `ordered`, `option_count`, `model_stem` (survey-mode phrasing stripped), `model_item`, `model_options` (source text and numbering, ` | `-separated, questionnaire order), `option_codes` (`c<n> | …`, the code of each `model_options` entry, same order), `country_ref` (bool: the model wording refers to a country), `d_bc`, `max_gap`.

## Item codes (input, not an output)

`data/item_codes_v1.csv`, one row per confirmatory, robustness, control and near-miss item (the robustness items are scored in the ours-c check), built before registration from wording and human data only, and frozen with `data/items_v1.csv`. It never edits `items_v1.csv`.

| Column | Meaning |
|---|---|
| `item_id` | `{module}_{var}`, as in the prompts |
| `referent_dependent` | bool: the model wording refers to "the government", "the authorities", "the state", "this country" or similar without naming a country |
| `country_ref_corrected` | Dropped in version 4: `country_ref` in `items_v1.csv` now reads the model wording (audit fix, 8 Dec), which already flags the `evs_wvs_Q43` items |
| `questionnaire_phrasing` | bool: the model stem, after `strip_mode_phrasing()`, still has interviewer phrasing ("I'm going to", "I will read out", "look at this card") |
| `shared_mode` | bool: the British and US most common answers are the same option (trimmed weights) |
| `extreme_public` | `GB` or `US`: lower normalised entropy |
| `axis` | `liberty`, `social_liberal`, `provision` or empty; empty where the two blind coders disagree, and for unordered items |
| `axis_high_end` | `first` or `last`: which end of the scale, in questionnaire order, is the more libertarian, liberal or pro-provision answer |
| `axis_sign` | +1 if Britain's mean answer is nearer that end, -1 if the US's is, empty if no axis or the two means (0 to 1 scale) differ by less than 0.02 |
| `n_options` | int: number of substantive options (2-option items are left out of the entropy-matched change) |
| `theme_blind` | theme from the blind cross-lab coder, using the written theme definitions |
| `source_block` | `issp`, `evs_wvs` or `pew2015`, from the item's own module |
| `gss_later_wave` | GSS variable name if the GSS 2022 or 2024 asked the exact wording, else empty |

## Blinding

Raw files keep the real model keys. `config/blind.yaml` maps `lazarus` and `hirundo` to `X` and `Y` by a seeded coin flip and stays uncommitted until the verdicts are written; the manifest records its `blind_key_sha256`. Until unblinding, `score.py` output and charts never print the raw keys, repos or revisions of those two models.

## manifest.json

Run level: `run_id`, `schema_version`, `purpose` (`smoke`, `pilot`, `full` or `robustness`), `git_commit`, `uv_lock_sha256`, `items_sha256`, `prompts_sha256`, `seed`, `modal_image_id`, `parser_version`, `goqa_revision`, `blind_key_sha256`, `gate_result` (match rate per model and the chosen method), `started_at`, `finished_at`.

Per model: `repo`, `revision`, `gpu`, `dtype` (`bfloat16`), `tokenizer_sha256`, `chat_template_sha256`, `enable_thinking`, `system_prompt`, `label_token_ids` ({label: {"bare": int or null, "spaced": int or null}}), and per condition `n_rows` with `n_expected`.

`check_outputs.py` fails if a run with `purpose` of `smoke` or `pilot` contains any `confirmatory` or `robustness` row, or if `n_rows` differs from `n_expected`.

## Formats

Floats at full precision, never rounded, never NaN. Keys and enum values are exactly as written here.
