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

## 2026-12-07: Battery rule (Step 1.1)
Fixed before any distance is computed. A battery is a set of items that share a question stem and an answer scale.
- Lettered sub-items of one question (Q7a, Q7b, ...) with the same scale are one battery.
- An "And what about..." continuation joins the battery of the question it continues (ZA7570 Q3 and Q4 are one battery).
- A separately numbered question with its own stem is its own battery, even if its scale matches a neighbour's (ZA7570 Q5 is not part of Q3/Q4).
- A lone item is its own battery.
- The EVS/WVS justifiability items ("can always be justified ... never be justified") are one battery.
- Battery IDs are `{module}_{question number}`, e.g. `issp2016_Q7`. Membership comes from the questionnaire only.
- A battery counts as confirmatory if at least one of its items survives every filter and is type (a) or (b).

## 2026-12-07: Rough battery count (Step 1.2): add EVS/WVS now
From the GB and US frequency tables in the variable reports (unweighted, uncorrected distance, so only a guide), the ISSP looks likely to give 15 to 19 confirmatory batteries: about 7 from 2016, 6 to 9 from 2018 and 2 to 3 from 2021. That is under 25, so ZA7505 (joint EVS/WVS) is added now rather than after Step 12. Details in `notes/rough_count.md`.

## 2026-12-07: Notes from the variable reports
- ZA8783 (GB 2021) was fielded on the NatCen online panel in November 2021, not as a paper self-completion questionnaire. Its only weight is `WEIGHT_COM`, which already scales the Scottish boost down. The Scottish-share check (Step 1.5) still runs on it.
- ZA6900 Q12 (the 0 to 10 information-versus-security scale) was not asked in Britain, so it drops out.
- ZA7570 Q3: the US Spanish-language questionnaire asked about sex before marriage instead of extramarital sex. US Spanish-language respondents are dropped from that item, or the item is dropped if they can't be identified (Step 1.7 decides).

## 2026-12-07: ISSP adapters (Step 1.4): choices not set by the handbook
Code in `src/adapters/`; mapping tables in `data/mapping_{module}.csv` for checking against the variable reports.
- **Question variables** are the plain `vN` variables between `c_alphan` and the background block, matched case-insensitively and written in lower case (ZA8783 spells one `V53`). Country-prefixed variants are left out, since they are one country's version and their codes aren't comparable: ZA6900 `HU_v41`, `HU_v42`, `NZ_v46`; ZA7570 `{CC}_v34`, `{CC}_v36`, `{CC}_v38` (parents' religion, incl. `GB_` and `US_`) and `KR_v68`; ZA8000 `SR_v42`, `TW_v68a`, `TW_v68b`. ZA7570 therefore has 78 question variables (v1 to v81 without v34, v36, v38).
- **Height and weight (2021 v53, v54)** are measurements whose values have no labels, so they can't be classified from labels; both 2021 adapters leave them out. They are type (d) and could never be items.
- **Classifying a label.** The class comes from the label's main text: before the first `;` (ISSP country notes follow it) and after any country prefix (`AT, CZ, US: Not available`). It must agree with the file's SPSS missing-value declaration: a missing-looking label on a non-missing code, or an unrecognised label on a missing code, stops the run. Labels outside the six classes:
  - `NAV (...)`, `Not available` and `... : Not available` (not asked in the listed countries) and `NAP ...` are `not_applicable`.
  - `Missing answer` (ZA8783, code -11, NatCen web panel) is `no_answer`. `raw_code` keeps it apart from `No answer` (-9).
  - `Can't say/ Can't remember` (ZA7570 v40 to v42, code 98) is `dont_know`.
  - Routing codes flagged missing in 2021 (`Does not apply`, `Did not need medical treatment`, `I do not have access to the internet`, all -4) are `not_applicable`. The same words at a non-missing code stay substantive (ZA7570 "This does not apply to me", code 4).
  - Codes labelled for other countries only (`HU: Not religious`) are `not_applicable`; the adapter stops if any GB or US respondent has one (none do).
- **"Don't know" in place of "Can't choose".** Some ZA7570 items offer "Don't know" at the can't-choose position (v20, v45 to v47, v64, v66 at code 8; v35, v37, v39, v43, v44 at 98). These are `dont_know`, so under Step 1.6 they are dropped rather than stored as a can't-choose share. Step 1.8 needs to decide how to treat them if any become items.
- **Countries.** `c_alphan` `GB-GBN` is written `GB`. ZA8783 has no `c_alphan` and is all GB.
- **Respondents.** All are kept, including partial interviews (`PARTIALS`). `respondent_id` is `{module}-{country}-{CASEID}`, checked unique.
- **2021 mapping.** GB and US come from different files, so `mapping_{module}.csv` has GB and US columns for the value label, class, n and variable label in every module. The 2021 variable numbers match between ZA8000 and ZA8783: substantive labels differ only in wording on v22 (a Poland note) and v43 ("…get" vs "…get it").
- **Language.** ZA7570 has no language-of-interview variable (`US_ETHN1` code 38, "Other Spanish", is ethnicity), so US Spanish-questionnaire respondents can't be identified there. ZA8000 does have `INTLANG`: 29 of 1,146 US respondents (2.5%) answered in Spanish.
- **Tooling.** `pyarrow` added for parquet. `data/interim/` is gitignored. `--limit N` keeps the first N question variables and writes to `data/interim/limitN/` unless `--out-dir` is given. The adapter tests skip if the raw file is absent.

## 2026-12-07: Weight checks (Step 1.5)
| File | Country | Weight | n | min | max | mean | Kish n |
|---|---|---|---|---|---|---|---|
| ZA6900 | GB | WEIGHT | 1563 | 0.306 | 5.959 | 1.000 | 1219 |
| ZA6900 | US | WEIGHT | 1390 | 0.395 | 4.338 | 1.000 | 1110 |
| ZA7570 | GB | WEIGHT | 1552 | 0.276 | 3.935 | 1.000 | 1118 |
| ZA7570 | US | WEIGHT | 1175 | 0.477 | 4.775 | 1.000 | 871 |
| ZA8000 | US | WEIGHT_COM | 1146 | 0.031 | 33.307 | 1.000 | 146 |
| ZA8783 | GB | WEIGHT_COM | 2255 | 0.014 | 14.839 | 1.000 | 698 |

- Britain was self-completion in 2016 and 2018 (all GB respondents MODE 30 or 32). In 2021 GB was 92% web, 8% telephone; the US 2021 sample was 49% web, 45% CAPI, 6% telephone.
- ZA8783 Scottish share (`GB_REG` = 1): 54.1% unweighted (1,152 boost cases), 8.6% with `WEIGHT_COM`. Within the 8 to 9% target, so 2021 stays.
- Open: the US 2021 `WEIGHT_COM` leaves an effective n of 146 (the top 5% of respondents carry half the weight). In ZA8000's US sample, the design weight alone (`DWEIGHT_COM`) gives 592 and the post-stratification weight alone (`PSWEIGHT`) 432. Decide before Step 1.6 whether to keep `WEIGHT_COM`.
