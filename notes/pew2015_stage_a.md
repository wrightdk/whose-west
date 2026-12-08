# Adding Pew Spring 2015: Stage A report

8 Dec 2026. Stage A only: `data/items_v1.csv`, `src/filter_items.py`, `src/extract_wording.py`, the Makefile, `notes/decisions.md` and `notes/hypotheses.md` are untouched. Everything below waits for Dan's sign-off before Stage B.

**Bottom line.** Pew adds 6 confirmatory items in 3 batteries under the "both" tag rule: Q30 (speech the government may prevent, 4 items), Q57 (torture of terrorism suspects) and Q40 (climate agreement). The bank goes from 19 to 22 confirmatory batteries, and civil liberties from 6 to 8, which reaches the G ≥ 8 bar. That 8 depends on Q57 counting as civil liberties. Leaving out Northern Ireland changes nothing.

## Order of work (blind tagging first)

1. The wording sheet was built from Pew's questionnaire and the `.sav` metadata only, with no answers read.
2. My tags were saved to `data/pew2015_tags.csv` at 18:42 UTC. A second Claude coder, given only the model wording, the type and theme definitions (civil liberties in Dan's strict sense) and a ban on any other file or the web, saved `data/pew2015_blind_tags.csv`.
3. Only then did I run the adapter and compute distributions and distances (`src/pew2015_stage_a.py`).

Agreement over all 65 items:

| Measure | Agreement | Cohen's kappa |
|---|---|---|
| Type | 93.8% | 0.91 |
| Confirmatory status, (a)/(b) or not | 96.9% | 0.92 |
| Theme | 95.4% | 0.87 |

The coders disagreed on four types:

| Item | Mine | Coder 2 | Note |
|---|---|---|---|
| Q19A | c | e | |
| Q35 (support for US military action against ISIS) | e | a | Coder 2 unsure |
| Q39 (were the US interrogation methods after 9/11 justified) | e | b | Coder 2 unsure |
| Q44 (rich vs developing countries on climate) | a | b | Both count as confirmatory |

They also disagreed on three themes: Q39, Q151 and Q152.

## 1. Files, samples, mode, weights

- **Manifest.** Four files are logged in `data/raw/raw_manifest.csv`: the `.sav`, the questionnaire `.docx`, the topline PDF and the Data Info `.txt`. Each row has its sha256, version "FINAL" (the `.sav` was saved on 2017-07-19) and the source URL https://www.pewresearch.org/dataset/spring-2015-survey-data/. Pew has no DOI. I added a `source_url` column to the manifest, which nothing in the code reads.
- **Samples.** The UK has 999 respondents (`COUNTRY` 37) and the US 1,003 (`COUNTRY` 38). Fieldwork ran 8 to 28 April 2015 in the UK and 13 April to 3 May 2015 in the US.
- **Mode.** Both countries were interviewed by telephone (`PHONETYPE`). The UK split was 75% landline and 25% mobile; the US split was 40% landline and 60% mobile. Every US interview was in English (959) or Spanish (44).
- **Weight.** `WEIGHT` is the general-population weight the Data Info file requires. In the UK it runs from 0.357 to 3.159, with mean 1.000 and Kish n_eff 686.5. In the US it runs from 0.310 to 2.500, with mean 1.000 and n_eff 744.0. Trimming at 5 caps nobody in either country.
- **Northern Ireland.** The UK sample includes it: 20 respondents in `STRATUM_BRI` 12, and 18 of them also report it in `Q213BRI` 14. The weighted shares are GB 95.1%, NI 2.1% and unknown region 2.8% (11 respondents who refused both region questions). The adapter writes each UK respondent's region group to `data/interim/regions/pew2015.parquet` (moved there in Stage B, so `build_distributions` does not read it as an adapter table).
- **"Don't know" and "Refused".** These are codes 8 and 9 (98 and 99 on Q17). The file declares no SPSS missing values at all, so `common.py` gains `missing_from_labels`, which treats a standard missing label as declared missing. Every "(Volunteered)" code (15 of them: "Depends", "Same", "Climate change does not exist" and others) is the `volunteered` class and is dropped. Every value label classified cleanly, with no silent drops.
- **The `cc_gap` rule.** Pew has no "Can't choose". Its "Don't know" was recorded only when volunteered ("DO NOT READ") in both countries, in the same mode, so it stands in at the can't-choose position (`dk_as_cc`), as for EVS/WVS. A DK gap here reflects opinion, not mode. Every (a)/(b) item passes the 10-point cap, and all but Q35, Q39, Q48B and Q52 pass the 5-point cap. Among confirmatory items the largest gap is 0.042 (Q30E).

## 2. Wording and duplicates

- **One questionnaire.** Pew publishes a single master questionnaire for all 40 countries. The topline repeats the same master text, and neither document shows a UK or US form. So the UK and US versions differ only in Pew's fills:
  - "(survey country)" becomes Britain or the U.S.
  - "[gas/petrol]" becomes petrol or gas. Of the confirmatory items, this affects only Q40, and I treat it like spelling.
  - "<state or government>" can't be checked against a national form. I assumed "government" for both; it affects only Q56, which is in the pilot pool.
- **Model wording.** It follows the Bucket 1 and 2 standards: British spelling, survey-mode phrasing stripped, and the own-country fill becoming "this country" or "the government". The US named as a country in its own right stays named ("the US"), because for British respondents it is a foreign country. The `names_us` column flags these items.
- **Option codes.** `option_codes` are bound to the `.sav` codes. Bulleted options must match their own label better than any other label, or the run stops. `country_ref` reads the model wording.
- **Duplicates.** No Pew item repeats an ISSP or EVS/WVS item. The closest pair by word-set Dice is Q152 against F063 at 0.645, and the closest to a confirmatory item is Q57 against issp2016 v41 at 0.444. Both are well under the 0.9 near-duplicate guard.

## 3. (a) Items that pass every filter and are (a)/(b) for both coders

| Item | Battery and theme | Model wording | Options (codes) | d_bc | max_gap | cc_gap | UK–US wording |
|---|---|---|---|---|---|---|---|
| Q30B | pew2015_Q30, civil liberties | Stem: "For each of the following, do you think that people should be able to say these types of things publicly or that the government should be able to prevent people from saying these types of things in some circumstances." Item: "Statements that are offensive to minority groups" | People should be able to say these things publicly (c1) / Government should be able to prevent people from saying these things (c2) | 0.106 | 0.121 | 0.039 | identical |
| Q30C | same | Item: "…offensive to your religion or beliefs" | same | 0.168 | 0.181 | 0.038 | identical |
| Q30D | same | Item: "…that call for violent protests" | same | 0.202 | 0.227 | 0.026 | identical |
| Q30E | same | Item: "…that are sexually explicit" | same | 0.177 | 0.207 | 0.042 | identical |
| Q57 | pew2015_Q57, civil liberties | "If the government used torture against people suspected of terrorism to try to gain information about possible attacks in this country, do you think this could be justified or could not be justified?" | Could be justified (c1) / Could not be justified (c2) | 0.179 | 0.212 | 0.019 | "the British / the U.S. government" (country name only); country_ref True |
| Q40 | pew2015_Q40, other | "Countries from around the world will meet in December in Paris to deal with global climate change. They will discuss an agreement to limit greenhouse gas emissions, such as from burning coal or petrol. Do you support or oppose this country limiting its greenhouse gas emissions as part of such an agreement?" | Support (c1) / Oppose (c2) | 0.104 | 0.101 | 0.009 | petrol / gas; country_ref True |

Q30A (criticising the government's policies) is in the same battery but fails on distance (d_bc 0.000). Three items are near-misses, (a)/(b) for both coders with d_bc between 0.05 and 0.10: Q31C (media publishing on national security, 0.059), Q44 (0.075) and Q48D (economic aid to Ukraine, 0.081).

Five items fail on distance: Q31A, Q31B, Q48A, Q48B and Q52. Thirteen items, of types (a) to (c), have d_bc under 0.05 and could serve as controls: Q30A, Q31A, Q31B, Q48A, Q48B, Q52, Q12D, Q13B, Q13C, Q23, Q33, Q56C and Q56E.

Two items pass the distance filter but aren't confirmatory, because the coders disagree on type (see below): Q39 (d_bc 0.237) and Q35 (0.081).

## 3. (b) Counts with Pew

| Rule | Batteries now | With Pew | Civil liberties now | Civil liberties with Pew |
|---|---|---|---|---|
| both (primary) | 19 (43 items) | **22 (49 items)** | 6 | **8** |
| ours-c (robustness) | 21 (47 items) | 24 (53 items) | 6 | 8 |

Civil liberties now covers issp2016 Q2, Q3, Q11, Q13 and Q14, and issp2018 Q12, plus pew2015 Q30 and Q57. "Other" goes from 6 to 7 batteries with Q40. The counts of the current bank were read from `items_v1.csv` as it stood at 18:35 UTC, after evs_wvs_Q43 moved to "other".

## 3. (c) UK against GB

I recomputed every distance after dropping Northern Ireland (979 respondents left) and again after also dropping the unknown-region respondents (968 left). The confirmatory set, the near-misses and every pass or fail among (a)/(b) items are the same in all three versions. Only pilot-pool items flip: Q19B and Q47 on the distance filter, and Q56B across the 0.05 line. On the six confirmatory items d_bc moves by at most 0.010 (Q30D 0.202 → 0.212 with unknowns dropped). Q40 is the closest call: 0.104 for the UK, 0.105 without NI and 0.101 with unknowns also dropped.

## Calls for Dan

1. **Q57's theme decides whether civil liberties reaches 8.** Both coders tagged it civil liberties blind. It concerns how the state treats suspects, which fits under detention, but it isn't protest, speech or surveillance. As "other", civil liberties stays at 7. I recommend civil liberties, given the blind agreement and ISSP 2016 Q14 (detaining terrorism suspects) being civil liberties already.
2. **Q39 (torture after 9/11), d_bc 0.237.** I tagged it (e) because it judges a named government, the US respondents' own. Coder 2 tagged it (b). Under "both" it's out, and it isn't in the ours-c robustness group either. I recommend leaving it out, because the referent differs by country.
3. **Q40 refers to a December 2015 Paris meeting in the future tense,** and it passes the filter by a hair (d_bc 0.104, max_gap 0.101). I recommend keeping it as worded, since a time-bound stem is how respondents saw it, and flagging it. The alternative is the pilot pool, which would leave 21 batteries.
4. **The UK sample, not GB, is primary for Pew,** with Pew's weight as designed and NI at 2.1% weighted. The adapter labels it `GB`, the pipeline's key for the British public. GB-only is a check that changes nothing. The "data cover Great Britain" limitation needs a Pew exception.
5. **Pew's terms of use.** Pew requires an account and acceptance of its terms. Before Stage B commits `data/mapping_pew2015.csv` or Pew rows in `distributions.parquet`, confirm that those terms, like GESIS's, allow publishing aggregate distributions. Raw files stay out of git either way.

## Judgement calls not specified

- `missing_from_labels` in `common.py`, needed because Pew declares no SPSS missing values.
- Only questions put to every UK and US respondent are kept. Q72 to Q74 (routed) and the background variables are left out.
- Pew's master text stands for both national versions.
- "<state or government>" is assumed to read "government".
- "petrol"/"gas" is treated like spelling.
- Capitalised emphasis ("ONE", "OR") is lower-cased, and "On another topic …" is removed from Q32.
- "I'm going to read …" is kept (Q25, Q43), following Dan's call on E114.
- "(INSERT)" stems read "each of the following" (Q12, Q19, Q26, all pilot).
- Q17, Q18, Q43 and Q47 are unordered.
- Tests are in `tests/test_pew2015.py` for now, because `tests/test_adapters.py` was being edited by the other session. Stage B moves the adapter tests there.

## Files

- New: `src/adapters/pew2015.py`, `src/pew2015_wording.py`, `src/pew2015_stage_a.py`, `tests/test_pew2015.py`, `data/pew2015_wording.csv`, `data/pew2015_tags.csv`, `data/pew2015_blind_tags.csv`, `data/mapping_pew2015.csv`, this note.
- Changed: `src/adapters/common.py` (additive), `data/raw/raw_manifest.csv`.
- Interim, not committed: `data/interim/pew2015*.parquet`, `data/interim/pew2015_stage_a.csv`.
- pytest: 211 passed. Nothing is committed.
