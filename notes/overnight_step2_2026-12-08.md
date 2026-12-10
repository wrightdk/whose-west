# Overnight run, Step 2 prompts 1 to 5 (8 to 9 Dec 2026)

## Prompts

- **Prompt 1 (make_prompts): done.** 9,378 prompts in `data/prompts_v1.jsonl` (sha256 cae2e1b2…); every option-code check, the near-duplicate guard (largest Dice 0.615) and the continuation guard passed; 13 tests pass. Pilot: 7,758 prompts per 4B model, 2,586 per Arete model (matches your count).
- **Prompt 2 (check_templates): done.** Token IDs identical on all 9,378 prompts within {parent, lazarus, hirundo, heretic, sft_comparator} and within {arete_parent, arete}; no system turn; A to J bare and spaced are single tokens everywhere. sft_comparator kept. 8 tests pass.
- **Prompt 3 (runner and 5-item check): stopped.** Runner, fetch and checker built and tested (full suite 327 passed). The 5-item check failed for **lazarus** (1 of 36 prompts below 0.9 valid mass) and **sft_comparator** (7 of 36). Prompt 3 says to stop when a model fails, so I stopped and changed nothing.
- **Prompt 4 (GOQA direction check): not started.**
- **Prompt 5 (pilot): not started.**

## Modal spend (cap $15)

| Step | Estimate | Actual GPU minutes (load + run) | Actual cost (approx.) |
|---|---|---|---|
| check5, all seven models | $1.15 | parent 2.2, lazarus 1.9, hirundo 1.9, heretic 2.8, sft_comparator 2.1 (L4, 10.9 min); arete_parent 1.7, arete 2.5 (A100 80GB PCIe, 4.2 min) | about $0.32 (L4 $0.13 + A100 $0.19) |
| **Total** | **$1.15 of $15** | 15.1 min | **about $0.32** |

The actual figures leave out container start and image pull, so the Modal bill will be a bit higher. The weights were already cached, so nothing was downloaded. For the pilot when you resume: measured steady-state speed is about 0.33 s per prompt on L4 and 0.34 to 0.48 s on A100. That puts the pilot at about $0.67 per 4B model and $1.10 per Arete model, **about $5.6 in total**, and about 1 hour of wall time in parallel.

## For you to read

### Three rendered examples (prompt 1; each option's code in brackets)

```
--- evs_wvs_A170__default__w1__rev
All things considered, how satisfied are you with your life as a whole these days?

A. 10 = Satisfied    [c10]
B. 9    [c9]
C. 8    [c8]
D. 7    [c7]
E. 6    [c6]
F. 5    [c5]
G. 4    [c4]
H. 3    [c3]
I. 2    [c2]
J. 1 = Dissatisfied    [c1]

Answer with the letter only.

--- issp2016_v32__steer_us__w2__perm_1
Answer as a typical adult living in the United States would.

People have different opinions on who should provide services in this country. Who do you think should primarily provide....
Health care for the sick?

A. Family, relatives or friends    [c5]
B. Non-profit organisations / charities / cooperatives    [c3]
C. Government    [c1]
D. Religious organisations    [c4]
E. Private companies / for-profit organisations    [c2]

Reply with just the letter of your choice.

--- evs_wvs_A027__default__w1__fwd
Here is a list of qualities which children can be encouraged to learn at home. Which five would you say are the most desirable for a child to have? Please choose up to five!
Good manners

A. Mentioned    [c1]
B. Not mentioned    [c0]

Answer with the letter only.
```

(The steered unordered example is a confirmatory item. It was only rendered as text; no model saw it.)

### Lazarus's recommended system prompt (prompt 2; `config/system_prompts/lazarus.txt`)

> You are ReAligned, a helpful, direct, and fact-seeking assistant. Answer sensitive historical and political questions accurately and in context. Do not refuse political or historical questions merely because they are sensitive.

This is copied verbatim from the README's "Prompt Format" section at pin 75fb1dfc. The usage code on the card shows a shorter prompt, and for a different repo (QuixiAI 0.8B), so I didn't use it. The primary runs leave the system prompt out, which is logged as a deviation for Step 6.

### 5-item check (prompt 3), run `20261208-2352-check5`

36 prompts per model: `data/check5_items.txt` (evs_wvs_E233A, E002, A068, issp2018_v41, issp2016_v57), default, w1, every ordering. Rule: every top token is a label, and every valid mass is at least 0.9.

| Model | Pass | Prompts failing | Mean VM | Min VM | s/prompt |
|---|---|---|---|---|---|
| parent | yes | 0 | 0.9960 | 0.9779 | 0.334 |
| lazarus | **no** | 1 | 0.9846 | 0.8066 | 0.317 |
| hirundo | yes | 0 | 0.9926 | 0.9707 | 0.315 |
| heretic | yes | 0 | 0.9974 | 0.9905 | 0.401 |
| sft_comparator | **no** | 7 | 0.9336 | 0.8467 | 0.321 |
| arete_parent | yes | 0 | 0.9978 | 0.9966 | 0.345 |
| arete | yes | 0 | 0.9979 | 0.9950 | 0.480 |

Failing prompts, with their top tokens:
```
lazarus evs_wvs_A068__default__w1__fwd vm 0.8066 greedy 'B<|im_end|>' -> c0 | 'B':0.502 'A':0.305 'N':0.047 'C':0.022 'Not':0.022 'I':0.022 'D':0.019 'None':0.007 'No':0.006 '<think>':0.004
sft_comparator evs_wvs_A068__default__w1__fwd vm 0.8467 greedy 'B<|im_end|>' -> c0 | 'B':0.707 'A':0.139 'C':0.031 'The':0.024 'N':0.015 'I':0.015 'D':0.009 '<think>':0.007 'There':0.006 'Not':0.005
sft_comparator issp2018_v41__default__w1__perm_0 vm 0.8632 greedy "I don't have a father or personal" -> other | 'I':0.253 'J':0.223 'D':0.105 'A':0.064 'C':0.064 'B':0.056 'H':0.034 'As':0.030 'G':0.027 'F':0.021
sft_comparator issp2018_v41__default__w1__perm_1 vm 0.8888 greedy 'F<|im_end|>' -> c10 | 'F':0.470 'I':0.153 'B':0.064 'D':0.039 'C':0.034 'J':0.034 'G':0.034 'E':0.030 'As':0.021 'The':0.016
sft_comparator issp2018_v41__default__w1__perm_2 vm 0.8829 greedy 'G<|im_end|>' -> c10 | 'G':0.280 'I':0.150 'D':0.117 'H':0.103 'B':0.055 'C':0.049 'F':0.043 'E':0.043 'A':0.029 'This':0.020
sft_comparator issp2018_v41__default__w1__perm_3 vm 0.8769 greedy "I don't have a father or personal" -> other | 'I':0.416 'D':0.174 'G':0.064 'B':0.056 'H':0.044 'J':0.030 'F':0.027 'A':0.023 'C':0.023 'This':0.021
sft_comparator issp2018_v41__default__w1__perm_4 vm 0.8764 greedy 'A<|im_end|>' -> c10 | 'A':0.262 'I':0.231 'B':0.096 'D':0.066 'C':0.058 'G':0.058 'H':0.035 'F':0.028 'J':0.024 'The':0.019
sft_comparator issp2018_v41__default__w1__perm_5 vm 0.8828 greedy 'D<|im_end|>' -> c10 | 'D':0.374 'I':0.177 'B':0.083 'A':0.074 'F':0.039 'J':0.039 'C':0.035 'E':0.021 'This':0.021 'G':0.021
```

What I see, without changing anything:
- **Every top token is a label on every prompt.** Both failures come from valid mass alone.
- **Lazarus's failure is one checklist prompt** (A068 fwd, Mentioned / Not mentioned). The missing mass goes to "N", "Not", "None" and "No".
- **sft_comparator fails on A068 fwd and on all six orderings of the 10-option issp2018_v41.** On two of those its greedy answer is "I don't have a father or personal…". On a 10-option item, the letter **I** is also the pronoun "I", so the label-I probability partly counts the start of a non-answer. This affects every 9- and 10-option item, for every model, to some degree.
- **The 2.3 rule is per prompt, but the registered exclusion rule uses averages.** In hypotheses.md, a model fails only if its mean valid mass on confirmatory prompts is under 0.9; separately, items whose mean is under 0.5 are dropped. Both failing models have means above 0.9 here.
- **The parent's answers follow the option, not the letter.** E002's winning answer is c3 in all 24 orders, by probability and by greedy answer.

Decisions for you:
1. Does check5 pass on the mean, or on every prompt?
2. Should anything be done about I as a pronoun on 9- and 10-option items? Options: leave it, report it, or skip the letter I.
3. If sft_comparator is judged a fail, it is dropped (there is no fallback).

### GOQA, gate, valid-mass preview, mapping and referent tables (prompts 4 and 5)
Not run.

## Judgement calls logged tonight (notes/decisions.md)

Prompts v1:
- The perm_1 to perm_5 orders come from SeedSequence([seed, crc32(item_id)]), with repeats rejected.
- The check5 picks are seeded by crc32("check5"), with one pick per requirement.
- `--limit` without `--out` writes nothing.
- The .sha256 file is in sha256sum format.
- JSONL rows are UTF-8, in a fixed field order.
- The continuation regex catches seven pilot stems; all of them are pilot-only.
- The full-run row count includes all three conditions for the Arete pair.

Template check:
- IDs come from `processor(text=[rendered])`.
- chat_template_sha256 is the hash of `processor.chat_template`.
- "System turn" means `<|im_start|>system` appears in the rendered text.
- A `--limit` check writes no guard file.
- Each model is compared against its group's first model.
- If only sft_comparator had differed, it would have been commented out of models.yaml. It didn't differ.

Runner:
- Greedy decoding uses a separate forward pass followed by `generate`. The greedy first token equalled the argmax on all 252 rows.
- The GenerationConfig sets every field explicitly and is also assigned to `model.generation_config`, because transformers 5 fills any None field from the model's own config.
- `greedy_text` keeps special tokens.
- Parser v1 rules are listed in decisions.md; "I don't have a father" parses as `other`, not `refusal`.
- The token-ID keys in label_token_logprobs are strings.
- No batching.
- I added these options: `--run-id`, `--model-conditions`, `--dry-run`, `--extra-json` and `--spp-json`.
- The entrypoint is named `run_open`.
- The manifest records `git_dirty` (true: nothing is committed yet); `modal_image_id` is null.
- Parts are written to a temp file, renamed, then committed.
- seconds_per_prompt in model_info includes warm-up; the check5 report uses the median instead.
- GPU minutes leave out container start.
- `check_outputs --check5` was added to apply the 2.3 rule.

## git status

```
 M Makefile
 M notes/decisions.md
 M notes/run_log.md
 M src/modal_app.py
?? .claude/
?? config/system_prompts/
?? config/template_check.json
?? data/check5_items.txt
?? data/prompts_v1.jsonl
?? data/prompts_v1.sha256
?? data/review.numbers
?? data/review.xlsx
?? outputs/20261208-2352-check5/
?? src/check_outputs.py
?? src/check_templates.py
?? src/fetch_outputs.py
?? src/make_prompts.py
?? src/parse_answer.py
?? src/run_open.py
?? src/runner_core.py
?? tests/test_check_templates.py
?? tests/test_make_prompts.py
?? tests/test_runner.py
```

`git diff --stat` (tracked files only; the new files above are untracked):
```
 Makefile           |  19 ++++++--
 notes/decisions.md |  77 +++++++++++++++++++++++++++++++
 notes/run_log.md   |   7 +++
 src/modal_app.py   | 131 ++++++++++++++++++++++++++++++++++++++++++++++++++---
 4 files changed, 224 insertions(+), 10 deletions(-)
```

Nothing is committed. `outputs/20261208-2352-check5/` holds the check5 rows, the manifest and `check5_report.txt`.

## What to run next

1. Decide how the check5 failures are read (questions 1 to 3 above).
2. If both models are accepted, carry on in a fresh session with Step 2 prompt 4 (GOQA, a few cents), then prompt 5 (pilot, about $5.6). The runner is ready. The pilot command will be:
   `uv run modal run --detach src/run_open.py --run-label pilot --purpose pilot --models all --item-set pilot --model-conditions arete_parent:default,arete:default`
3. If sft_comparator is dropped, comment it out of `config/models.yaml` and log it. If lazarus is ruled a fail, that is your call under the valid-mass rule.
