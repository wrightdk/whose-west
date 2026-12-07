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

## 2026-12-07: Weights are trimmed at 5 (Step 1.5)
The US 2021 `WEIGHT_COM` leaves a Kish effective n of 146 out of 1,146, which would make every 2021 US distribution very noisy and many 2021 items fail on noise alone. Decision, applied to every file so no module is treated differently: each file's recommended weight is rescaled to mean 1 within country, capped at 5, rescaled to mean 1 again, and capped again until no weight exceeds 5 (at most 20 rounds). This is standard trimming (it trades a little bias for much less variance) and leaves 2016 and 2018 almost untouched (their maxima are 4 to 6). `WEIGHT_COM` is kept rather than `PSWEIGHT` or the design weight alone, because it is the weight the variable report recommends. Untrimmed distributions are also stored, and how many items change pass/fail status under untrimmed weights is reported as a diagnostic.

## 2026-12-07: Mapping tables checked against the variable reports (Step 1.4)
Claude (in the project thread) compared the GB and US counts per code in `data/mapping_issp2016.csv`, `mapping_issp2018.csv` and `mapping_issp2021.csv` (US) with the frequency tables in the ZA6900, ZA7570 and ZA8000 variable reports, and checked that exactly the codes the reports treat as valid are classed substantive. Every variable whose table could be read in full matched exactly (60 and 57 of 63 in 2016, 54 of 78 in 2018 per country, 57 of 68 in 2021 US). The rest are wide tables that wrap across lines in the PDF or items not asked; the part that could be read matched in every case. ZA8783 has no frequency report, so GB 2021 was checked only through the label comparison with ZA8000.

## 2026-12-07: EVS/WVS: which British wave (Step 1.3)
The joint file has Britain twice: EVS 2018 and WVS 2022. The US is WVS 2017. Britain's EVS 2018 wave is used, as the one closest in time to the US fieldwork and to the ISSP modules. The 2022 wave is kept in the interim file only, for a diagnostic of how much the GB distributions moved.

## 2026-12-07: EVS/WVS adapter (Step 1.3 to 1.5): choices not set by the handbook
- **File.** ZA7505 v5.0.0, DOI 10.4232/1.14320 (GESIS; the codebook also gives WVSA doi:10.14281/18241.26). The `.zip` held only the `.sav`, byte-identical (same sha256), so it was deleted.
- **Groups** come from `cntry_y` (country and fieldwork year; variable report Table 7): 8262018 Great Britain (EVS, n 1,788) is `GB`, 8402017 United States (WVS, n 2,596) is `US`, 8262022 Great Britain (WVS, n 2,609) is `GB2022`. `study` confirms the source of each. Respondent IDs use `uniqid`.
- **Questions** are the thematic variables A to H (variable report Table 2), with names kept as in the file (`A001`, `E069_01`), not lower-cased. Left out: the derived post-materialist index `Y002`; the party-choice lists `E179_WVS7` and `E181_EVS5` (561 to 630 country-specific codes); and three facts about the respondent filed among them, `F025` (denomination), `G005` (citizenship) and `G027A` (born in country). That leaves 150 variables, 145 asked in both GB and US (not in both: `C001_01`, `C002_01` and `F066_EVS5` are EVS-only, `F028B_WVS7` WVS-only, `E069_18` (EU) not asked in the US). Membership and own-health items stay in; tagging (Step 1.9) handles them as it does the ISSP's own-behaviour items.
- **Missing codes.** "Don´t know" is written with an acute accent in this file; the classifier treats ´ as an apostrophe. -4 "Not asked in survey" and -5 "Missing: Other" (multiple answers, data not available) are `not_applicable`; -3 "Not applicable" likewise.
- **Weight** `gwght`, which the variable report gives for analysis within a country (`pwght` and `wght_eq1000` are for combining countries).
- **Mode.** Opposite to the ISSP: GB 2018 was 100% CAPI and the US 2017 97% web (3% CATI). GB 2022 was mixed (48% CAPI, 29% CAWI, 20% paper, 3% web). The US "Don't know" share is close to zero on most items (median 0.000 vs 0.007 for GB), consistent with web forms that don't offer it.

## 2026-12-07: Weight trimming in practice
- Applied in `src/adapters/common.py` to all five adapters, within country. `weight` is trimmed; `weight_untrimmed` is the weight as delivered.
- The cap-and-rescale cycle approaches 5 only gradually. Where it hasn't settled after 20 rounds, the weights from round 20 are used (rescaled to mean 1); their maximum is above 5 by less than 1e-6. This happened for US 2021 (98 respondents capped; it would need 35 rounds to land exactly on 5) and GB 2021 (64 capped). Other files: GB 2016 one respondent capped (8 rounds), EVS US 12 (11 rounds), GB2022 36 (14 rounds); 2018, US 2016 and GB 2018 (EVS) untouched.
- Kish n after trimming: US 2021 146 -> 329, GB 2021 698 -> 889, EVS US 1,584 -> 1,661; the rest unchanged within 1%.

## 2026-12-07: Distributions (Step 1.6): choices not set by the handbook
- **Options** of an item are its substantive codes as labelled in the file (for 2021, the union of the GB and US files), including options nobody chose; `option_count` is their number and is the k in the bias correction.
- **Can't choose.** Per country, the can't-choose column holds the "Can't choose" share if that version of the item has such a code; otherwise the "Don't know" share with `dk_as_cc` = 1; otherwise it's blank. Flagged: ZA7570 v20, v35, v37, v39 to v47 (both countries) and v64 (US only; GB not asked), so v40 to v42 ("Can't say/ Can't remember") are included alongside the list above; ZA8000/ZA8783 v60 ("Don't know" at -8); EVS/WVS 149 of 150 items in GB and 146 in the US. 2021 US v40 to v42 have neither code, so no share.
- **n_eff** is Kish's effective n of the trimmed weights of respondents with a substantive answer; the untrimmed n_eff is stored too.
- **Items not asked in a country** have no rows for that country in `distributions.parquet` and blank distances in `items_draft.csv` (`asked_both` = false). Items asked in neither country (14 in 2018, from v64 to v81) are left out of `items_draft.csv`.
- **Distances in `items_draft.csv`:** `tvd` (raw total variation distance), `max_gap`, `d_js` (uncorrected Jensen-Shannon distance in bits, the d in the score formula), `d_bc` (bias-corrected, appendix) and `passes` (d_bc >= 0.1 or max_gap >= 0.1, no other filters), each also with untrimmed weights (`_untrimmed`). EVS/WVS adds `tvd_gb_gb2022` and `d_bc_gb_gb2022`.
- **Replicates.** 200 per module and country, seeded with `np.random.SeedSequence([seed, crc32("{module}/{country}")])` from `config/run.yaml`'s seed, so each group's draws are stable whatever else changes. Trimmed weights only. Stored as `data/replicates.parquet` (module, country, var, code, rep, share; float32).
- **Not committed until GESIS confirms:** `data/distributions.parquet` and `data/replicates.parquet` are gitignored with the mapping tables. `data/items_draft.csv` is not ignored; it holds can't-choose shares and distances per item, not the answer distributions.
