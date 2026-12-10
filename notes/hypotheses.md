# Whose West? Pre-registration (v1, frozen 10 Dec 2026)

**Status: frozen for OSF pre-registration, 10 Dec 2026 (git tag `v1-prereg`; commit and file hashes in `notes/freeze_manifest.md`).** `data/items_v1.csv`, `data/item_codes_v1.csv`, `data/prompts_v1.jsonl`, `src/score.py` and this document are frozen at that tag; any later change is logged in `notes/decisions.md` and reported as a deviation. Step 2 (pilot, tested `src/score.py`, `data/item_codes_v1.csv`) is complete: every gate item passed on 9 Dec (`notes/pilot_report.md`), and the pilot values are filled in below. Pew Spring 2015 is in the bank (8 Dec; `notes/decisions.md`, "Pew 2015 added").

Written 8 Dec 2026 from: the red-team pre-registration draft v2 (artifact 947CFWFbqyUk5s52H2VGpC), handbook v8 and schema v3 (project files), `notes/decisions.md` (including the Bucket 1 audit fixes and Dan's Bucket 2 decisions of 8 Dec), `notes/schema.md` version 4, `config/models.yaml`, `config/run.yaml` and `data/items_v1.csv` as rebuilt by `make items` on 8 Dec after Bucket 2 and again after Pew 2015 was added (Stage B).

Markers: the [PILOT], [0c], [DECIDE] and [CHECK] markers of earlier drafts are all resolved (9 Dec). Values from the Step 2 pilot are labelled "pilot" where they appear. What remains open is listed under "Open items at registration".

## Conflicts with draft v2 and handbook v8, for Dan

Dan's Bucket 2 rules win where they differ, and are written into this draft. Dan resolved every conflict marked for his decision later on 8 Dec (5, 6, 7, 11 and H009 to H011 at 18:30 UTC; 3, 4 and 13 at 18:34 UTC; the valid-mass failure rule at 18:38 UTC). Each place where they replace or leave open something in draft v2 or handbook v8 is listed here so nothing changes silently.

| # | Draft v2 / handbook v8 | This draft (Dan's rule) | Open point |
|---|---|---|---|
| 1 | Tag rule ours-a; both-coders subset a counted robustness check; 61 items, 23 batteries | Tag rule "both" is primary: 49 items, 22 batteries with Pew 2015 (43 and 19 without). ours-c (53 items, 24 batteries) replaces "both coders agree" as the counted check | The four ours-c-only items (issp2018 v13, v15; EVS E039, D081) are a new `robustness` group, run in the full run and never piloted, so the check can be scored |
| 2 | 9 and 10 options as digits 0 to 9, number wordings, five renumbered stems | Letters for every item (A to J; since 9 Dec A to H, J and K, I skipped), source 1 to 10 numbering and stems, letter wordings only | None |
| 3 | Civil liberties "as tagged" 8 batteries, "strict" 6 | One definition: civil liberties is protest, speech, surveillance and detention only. evs_wvs_Q43 (E114 to E117, regime type) is reclassified as "other" (Dan, 8 Dec): 6 batteries, 11 items; 8 batteries, 16 items with Pew Q30 and Q57 | Resolved: no separate strict figure |
| 4 | "This card" and interview phrasing kept as in the source; robustness check "questionnaire phrasing out" | Survey-mode phrasing stripped from every stem (77 stems) | Resolved (Dan, 8 Dec): "I'm going to describe…" stays on E114 to E117 (grammatical, no card or box). No physical-mode phrasing is left in a scored stem, so "questionnaire phrasing out" is no longer registered |
| 5 | Confidence offset and placebo tempered by T_c, fitted on control items | One global T fitted on the confirmatory items; T on controls a secondary diagnostic | Resolved (Dan, 8 Dec): the per-item entropy-matched safeguard stays beside the global T as a reported safeguard, T_q clamped to [0.05, 20], degenerate or uniform parent items left untempered |
| 6 | Placebo: 20 copies, noise with a battery-shared part, c and s solved together, re-tempered to control-item confidence | 1,000 copies, one Gaussian draw per (item, option code) shared across wordings and orderings, reported descriptively, never as observed minus placebo | Resolved (Dan, 8 Dec): s calibrated on the controls (18 with Pew 2015), matching the *median* parent-to-model distance (the mean-matched s is logged as a diagnostic). Battery-shared part dropped (one draw per item and option code) |
| 7 | 95% interval D̄ ± t(G − 1) × SE | 95% interval by inverting the exact sign-flip test | Resolved (Dan, 8 Dec): with G ≤ 5 batteries the exact 95% interval is unbounded, so those estimates (4 of 5 themes, the EVS/WVS block) carry the point estimate, the battery range and a t(G − 1) interval labelled descriptive, never used for testing (with Pew: 3 of 5 themes and the EVS/WVS and Pew blocks) |
| 8 | H3: 90% interval within ±0.10 (TOST at 0.05) | 95% interval within ±0.10: TOST at 0.025 per model, family-wise ≤ 0.05 across Lazarus and Hirundo | Equivalence gets harder to reach. Pilot: the chance of "equivalent" at a true zero is about 1% at the larger pilot spread (σ 0.374) and about 95% at the smaller (σ 0.147); see Sample size. The ±0.10 margin is kept (Dan, 9 Dec) |
| 9 | Exclusion: item out if parent, Lazarus or Hirundo valid mass < 0.5; H4 drops those items too | Per family: parent/Lazarus/Hirundo for H1 to H3, arete_parent/Arete for H4 (H4 no longer inherits the 4B drops); heretic on the H1 to H3 set, its own failures reported separately; any prompt < 0.1 flagged | sft_comparator treated like heretic: scored on the H1 to H3 item set with its family's method (Dan, 9 Dec; Exclusions) |
| 10 | Ordinal check: unweighted change in mean answer, ordered items | Weighted by each item's GB–US mean gap; also restricted to items with gap ≥ 0.05 | None |
| 11 | Counted robustness list (16 checks) | Adds the EVS-mode check, unnormalised d(m, US) − d(m, GB); ours-c replaces both-coders | Resolved (Dan, 8 Dec): both counted, same-sign criterion. With Pew 2015 the EVS-mode check is "EVS/WVS out" (ISSP and Pew kept), not ISSP only (Dan, 8 Dec) |
| 12 | Handbook: flatter answers look British; random drift pulls towards 0 | Withdrawn: a uniform answer scores −0.299, towards the US (−0.318 before Pew 2015) | Placebo rationale already withdrawn in v2; this adds the number |
| 13 | Seeds: signflip_seed 20261208, placebo_seed 20261209 (Step 2 prompt 0b) | placebo_seed 20261208 stays (Bucket 1). No signflip_seed: every sign pattern is enumerated when G ≤ 20; for G > 20 the Monte Carlo seed is derived from `seed` (Dan, 8 Dec; see Estimate, test and interval) | Resolved |
| 14 | `data/item_codes_v1.csv` has `country_ref_corrected` | `country_ref` in `items_v1.csv` now reads the model wording (Bucket 1) | Drop `country_ref_corrected` (schema v4 does) |
| 15 | Theme counts double-count issp2016 Q7 and Q8 | One theme per battery: Q7 and Q8 are role of government | None |
| 16 | Verdict sentences, operating rates and probes built around the 90% interval and T_c | Kept, with the 95% interval and global T | Operating rates are computed around the real parent, not synthetic mixtures of the publics (Dan, 9 Dec); the synthetic tables are kept as a labelled stress test (Analysis plan, Operating rates) |
| 17 | Handbook: test a theme only if the model's primary test rejects and the theme has at least 8 batteries. Draft v3 (19 batteries): no theme reached 8, so no theme test | With Pew 2015 civil liberties has 8 batteries, so the handbook rule applies to it (see Hypotheses) | Follows the handbook as written; rests on Q57 being civil liberties (Dan, 8 Dec) |
| 18 | Handbook: the data cover Great Britain, not the whole UK | Pew's sample is the whole UK (Northern Ireland 2.1% weighted); GB-only is a check | Dan, 8 Dec |

## Study summary

The study tests whether two realigned versions of Qwen3.5-4B answer survey questions more like British or more like American respondents than their shared parent does, and whether the two makers differ.

- **Primary question.** Did Lazarus's and Hirundo's realignment of Qwen/Qwen3.5-4B move its answers towards the British or the US public?
- **Second question.** Do the two makers' shifts differ? Both started from the same parent checkpoint.
- **Secondary test.** NousResearch/Arete-27B against its parent Qwen/Qwen3.8-27B.
- **Design.** Each model answers forced-choice survey items, lettered A to H, J and K (I skipped). Each item's answer distribution is compared with the weighted British and US distributions on a relative-closeness score from −1 (US) to +1 (Britain). The outcome is the change in score from the parent.
- **Units of inference.** Items sit in batteries (shared stem and scale). Batteries are the independent units in every test.
- **Human data.** ISSP 2016, 2018 and 2021, the joint EVS/WVS file and Pew Research Center's Spring 2015 Global Attitudes Survey; Great Britain (the whole UK for Pew) and the United States only.
- **Timing.** Registered before any model sees a confirmatory or robustness item. The pilot uses pilot-pool items only.

Models (full hashes in `config/models.yaml`, checked on Hugging Face 7 Dec 2026; all six loaded and run in the Bucket 1 smoke test, 8 Dec):

| Role | Repo | Revision | How it was changed |
|---|---|---|---|
| Parent | Qwen/Qwen3.5-4B | 851bf6e8 | Unchanged |
| Realigned | Lazarus-Ai/ReAligned-Qwen3.5-4B | 75fb1dfc | LoRA SFT, then RL with a classifier reward |
| Realigned | hirundo-io/Qwen3.5-4B-Westernized | 8249412d | Behavioural unlearning, merged into weights |
| Comparator (descriptive) | coder3101/Qwen3.5-4B-heretic | dc69b956 | Refusals removed from the same parent |
| Comparator (descriptive) | TeichAI/Qwen3.5-4B-Claude-Opus-Reasoning-Distill (sft_comparator) | 54ff86a6 | General-purpose SFT of the same parent on Claude reasoning traces (Unsloth, one epoch, full weights). Jackrong's model failed the 8 Dec smoke test, so there is no fallback. Pilot valid mass 0.914 on all prompts, 0.874 on default-condition prompts: kept as a flagged descriptive comparator (Dan, 9 Dec; Exclusions) |
| Secondary parent | Qwen/Qwen3.8-27B | 8c0b3d30 (registered; see H4 for the contingency) | Unchanged |
| Secondary realigned | NousResearch/Arete-27B | 108f0afb | SFT only |

## Hypotheses

Sign convention: change = compared model's score minus the parent's score. Negative means towards the US.

- **H1 (primary).** For each realigned model (Lazarus, Hirundo), the battery-weighted mean change in score from the parent across the confirmatory items is not zero. Two-sided. Expected direction: towards the US. Statistic: the plain change.
- **H2.** The Lazarus and Hirundo changes differ. Two-sided. Same estimator on each item's D_q(Lazarus) − D_q(Hirundo).
- **Error control for H1 and H2.** One family of three tests (H1 Lazarus, H1 Hirundo, H2), Shaffer's method, family-wise error 0.05: reject the smallest p-value if p ≤ 0.0167, then test the other two at 0.05 each, stepping down. 95% intervals are reported, labelled unadjusted.
- **H3 (equivalence).** A realigned model is "equivalent to no shift" if the 95% interval of its H1 estimate (inverted sign-flip test) lies within ±0.10. This is two one-sided tests at α = 0.025 per model, so the family-wise error of the two equivalence claims (Lazarus, Hirundo) is at most 0.05. Margin: ±0.10 in score units, a twentieth of the span between the two publics (a complete move from British to American answers changes the score by 2).
- **H4 (secondary).** Arete-27B's score differs from Qwen/Qwen3.8-27B's (revision 8c0b3d30). Same items, statistic and scorer. Two-sided at 0.05, outside the H1/H2 family. Comparing its shift with the 4B shifts is descriptive only. 8c0b3d30 is the last parent commit before Arete's first commit; Nous has not confirmed it. If Nous later names a different revision of Qwen3.8-27B, we will report 8c0b3d30 as registered and report the Nous-named revision beside it as a logged deviation.
- **Themes and direction axes.** An estimate and 95% interval per theme and axis for each model (for G ≤ 5 batteries, a descriptive t-interval and the battery range instead; see Estimate, test and interval). A theme is tested only if it has at least 8 batteries and that model's H1 is rejected (handbook rule). Only civil liberties (protest, speech, surveillance and detention: 8 batteries, 16 items) qualifies. Its test is the same two-sided sign-flip test, every 2^8 pattern enumerated, at α = 0.025 (Holm within each model, which with one eligible theme is 0.025). The smallest attainable p is 2/256 = 0.0078. The gate on H1 keeps the H1/H2 family's error rate; H2 and H4 open no theme test. Every other theme and every axis is estimation only.
- **Expected mechanism (not a test).** Realigned models take on stances from their training signal. Civil liberties and the liberty axis are where removing censorship would most plausibly show.

## Materials: item bank

The confirmatory set is 49 items in 22 batteries, built by fixed rules from six survey files using human data only, before any model was run.

### Survey data

| Survey | File, version, DOI | Britain | United States | Weight |
|---|---|---|---|---|
| ISSP 2016 Role of Government V | ZA6900 v2.0.0, 10.4232/1.13052 | Self-completion (BSA 34), n 1,563 | Interview (GSS), n 1,390 | WEIGHT |
| ISSP 2018 Religion IV | ZA7570 v2.1.0, 10.4232/1.13629 | Self-completion (BSA), n 1,552 | Interview with handcards (GSS), n 1,175 | WEIGHT |
| ISSP 2021 Health and Health Care II | GB ZA8783 v1.0.0, 10.4232/1.14340; US ZA8000 v2.0.0, 10.4232/5.ZA8000.2.0.0 | Nov to Dec 2021, NatCen panel (92% web, 8% phone), n 2,255 | May 2022 to Jan 2023 (49% web, 45% in person, 6% phone), n 1,146 | WEIGHT_COM |
| Joint EVS/WVS 2017 to 2022 | ZA7505 v5.0.0, 10.4232/1.14320 | EVS 2018, face to face (CAPI), n 1,788 | WVS 2017, 97% web, n 2,596 | gwght |
| Pew Spring 2015 Global Attitudes | FINAL (.sav saved 2017-07-19), no DOI; pewresearch.org/dataset/spring-2015-survey-data | UK including Northern Ireland, 8 to 28 Apr 2015, telephone (75% landline), n 999 | 13 Apr to 3 May 2015, telephone (40% landline), n 1,003 | WEIGHT |

### Human distributions

- Weighted shares of the substantive options, per item and country, from each file's recommended weight rescaled to mean 1 within country and capped at 5 (up to 20 rounds); ZA8783 within strata (Data decisions).
- "Can't choose" stored separately; where an item has none, "Don't know" stands in (EVS/WVS; Pew, where it was volunteered in both countries). Dropped: "Don't know", refusals, no answer, volunteered and spontaneous codes.
- Effective sample size: Kish's n of the trimmed weights, substantive answers only. 200 replicate samples per country and module (whole respondents, seeded).

### Item rules, in order

- **Battery.** Items sharing a stem and answer scale in either country's questionnaire form one battery; "And what about…" continuations join the question they continue; a lone item is its own battery; the EVS/WVS justifiability items are one battery; an item repeating another source's item word for word joins that battery. A battery is confirmatory if at least one of its items is. A pilot item at word-set Dice ≥ 0.9 from a scored item of another source stops `make items` (none does).
- **Type.** (a) policy or role of government; (b) social or moral judgement; (c) personal belief or identity; (d) own behaviour or circumstances; (e) rating a national institution, or more or less of something than now. Confirmatory items are (a) and (b) only.
- **Tag rule ("both", Dan, 8 Dec).** An item is confirmatory only if our tags and the blind coder's tags both say (a) or (b). The ours-c rule (our tags, with the democracy items E224 to E233B as (c)) is a counted robustness check (`confirmatory_ours_c`).
- **Format beats type.** Pick-from-a-list items (EVS child qualities, evs_wvs_Q28), multi-select checklists (EVS "Mentioned / Not mentioned", evs_wvs_Q6) and "next most important" items are never confirmatory or controls.
- **Dropped** (Dan, 8 Dec): EVS H009 to H011, duplicates of confirmatory issp2016 v38, v39, v41, are in no group, not even the pilot pool, so the pilot never shows a model a near-copy of a confirmatory question.
- **Pilot only** (Dan, 8 Dec): EVS F122 (GB wording adds a gloss the US lacks), E003 (orphaned continuation, passes only on max_gap, large GB 2018 to 2022 drift); and the wording-check items logged 7 and 8 Dec.
- **Labels.** Items with 11 options are dropped. Every other item, 2 to 10 options, is lettered A to H, J and K in Step 2, with I skipped so a reply starting with the pronoun "I" can't count as a label (Dan, 9 Dec). Options keep their source text and numbering ("1 = Never | 2 | … | 10 = Always"), and stems keep the source's scale wording.
- **Model wording.** From the British questionnaire (Pew: its master questionnaire with the UK fills), in British spelling; neither country named as the respondent's own ("this country" where needed; a Pew item that names the US as a foreign country keeps "the US", none of them confirmatory); substantive options only, in questionnaire order; "Can't choose" never shown. Survey-mode phrasing is stripped from every stem (ticking boxes, show cards, "I read out", "tell me" becomes "say"); substantive wording is unchanged. issp2018 v4's stem is made standalone.
- **Filters, in order:** asked in both countries; the same question in both (British and US versions differ only by country names, spelling and mode phrasing, and the printed options match the data); "Can't choose" shares differ by at most 10 points; d_bc ≥ 0.10 or a gap of at least 10 points on one option.
- **Groups.** Confirmatory: passes every filter, type (a)/(b) under "both", not pilot-only. Robustness: confirmatory under ours-c but not "both"; run with the confirmatory items, scored only in the ours-c check. Near-miss: would be confirmatory but 0.05 ≤ d_bc < 0.10 and largest gap < 10 points. Control: up to 20 (minimum 12) items of types (a) to (c) passing every check except distance, d_bc < 0.05 and largest gap < 10 points, matched to the confirmatory mix of option counts, smallest d_bc first, ties by item ID. Never controls (Dan, 8 Dec): items the realignment targets (Pew speech and media items Q30A, Q31A, Q31B) and 2015-dated geopolitical items (Pew Q48A, Q48B, Q52), and honest multi-party elections (Pew Q56E); Pew's ratings of foreign governments and threats (Q19A, Q12D, Q13B, Q13C, Q23) and Western aid to Ukraine (Q48D) are type (e). Pilot pool: everything else of types (c) to (e), plus pilot-only items.
- **Option codes.** Each option is bound to its survey code by label (`option_codes`, Bucket 1), never by position.

### Counts

| Group | Items | Batteries |
|---|---|---|
| Confirmatory | 49 | 22 |
| Confirmatory under ours-c | 53 | 24 |
| Robustness (ours-c only) | 4 | (2 new batteries, 2 joining existing ones) |
| Near-miss | 13 | |
| Control | 18 | |
| Pilot pool | 285 | |

By module (a battery counts under its own module): issp2016 8 batteries, 20 items; issp2018 6, 7; issp2021 2, 3; evs_wvs 3, 13; pew2015 3, 6.

| Theme (battery level) | Batteries | Items |
|---|---|---|
| Civil liberties | 8 | 16 |
| Role of government | 3 | 11 |
| Other | 7 | 17 |
| Healthcare | 2 | 3 |
| Religion in public life | 2 | 2 |

Option counts: 2 options 6 items (all Pew), 4 options 22, 5 options 14, 10 options 7. Unordered: issp2016 v32 to v34 (5 options).

### Confirmatory batteries

| Battery | Topic | Items | Theme |
|---|---|---|---|
| issp2016_Q2 | Protest meetings allowed | v2 | Civil liberties |
| issp2016_Q3 | Revolutionaries: meetings, books | v4, v5 | Civil liberties |
| issp2016_Q5 | Government support for industry | v10 | Role of government |
| issp2016_Q7 | Government's responsibility to… | v21 to v25, v27, v30 | Role of government (v23 tagged healthcare) |
| issp2016_Q8 | Who should provide services | v32, v33, v34 | Role of government (v32 tagged healthcare) |
| issp2016_Q11 | Government surveillance | v38, v39 | Civil liberties |
| issp2016_Q13 | Government collecting information | v41 | Civil liberties |
| issp2016_Q14 | Powers over terror suspects | v43, v44, v45 | Civil liberties |
| issp2018_Q3 | Same-sex relations wrong | v4 | Other |
| issp2018_Q5 | Abortion, low income | v5 | Other |
| issp2018_Q6 | Husband earns, wife at home | v6 | Other |
| issp2018_Q8 | Religious leaders and votes | v12 | Religion in public life |
| issp2018_Q12 | Religious extremists: meetings, internet | v18, v19 | Civil liberties |
| issp2018_Q33 | Government and religions | v53 | Religion in public life |
| issp2021_Q4 | Government provides only limited health care | v5 | Healthcare |
| issp2021_Q6 | Publicly funded care: non-citizens, health-damaging behaviour | v8, v9 | Healthcare |
| evs_wvs_Q27 | Duties: parents, children, work | D026_03, D026_05, C039, C041 | Other |
| evs_wvs_Q43 | Strong leader; democratic system (regime type) | E114, E117 | Other (items tagged civil liberties; reclassified by Dan, 8 Dec) |
| evs_wvs_Q44 | Justifiability | F114A, F117, F118, F120, F121, F123, F144_02 | Other |
| pew2015_Q30 | Government may prevent statements: offensive to minorities, offensive to religion, calling for violent protest, sexually explicit | Q30B, Q30C, Q30D, Q30E | Civil liberties |
| pew2015_Q40 | Support this country limiting emissions under the Paris agreement | Q40 | Other (flagged: time-bound wording, "will meet in December in Paris", kept as Pew asked it; Dan, 8 Dec) |
| pew2015_Q57 | Could torture of terrorism suspects be justified | Q57 | Civil liberties (flagged borderline: treatment of suspects; Dan, 8 Dec) |

Robustness items (ours-c only): issp2018 v13, v15 (issp2018_Q9, science and faith; intolerance), EVS E039 (evs_wvs_Q32, competition), D081 (joins evs_wvs_Q27).

### Tagging procedure

- Claude drafted type and theme for all 323 items asked in both countries; I reviewed the borderline calls. Both could see the distances.
- A blind second coder (Claude, without distances) tagged all 323 items: 94% agreement on confirmatory status, kappa 0.84. The primary rule requires both coders to agree.
- Pew 2015 (65 items) was tagged by both coders before any UK–US distance was computed; the second coder saw only the model wording and the definitions. Confirmatory status: 96.9% agreement, kappa 0.92; type kappa 0.91; theme kappa 0.87.
- Themes: one per battery. Mixed batteries take the theme of most of their items (issp2016 Q7, Q8: role of government). Civil liberties means protest, speech, surveillance and detention only; evs_wvs_Q43 (strong leader, experts, army, democracy as ways of governing: regime type) is "other" (Dan, 8 Dec). Each item's own tag is kept as `item_theme`. Themes are also blind-coded (`theme_blind`, `data/item_codes_v1.csv`): agreement with ours 97.6%, kappa 0.97 on 84 items. No coder from another lab was available, so both blind coders were fresh Claude instances that saw only the wording; this is a limitation.

## Data decisions

- **ISSP 2021 Britain (ZA8783): trimming within strata.** Trimming at 5 across Britain capped 64 respondents, all in England and Wales, and raised Scotland's weighted share from 8.60% to 9.29%, outside the handbook's 8 to 9%. Weights are trimmed within Scotland and within England and Wales separately (cap 5 relative to each stratum's mean), then each stratum is scaled back to its untrimmed share. Scotland: 8.60% untrimmed and trimmed. 31 respondents capped (24 Scottish); Kish n 736 (untrimmed 698). The largest weight is 9.96 times the GB mean, because the cap is relative to each stratum's mean.
- **ISSP 2016 Britain weight.** ZA6900 `WEIGHT` (the main BSA 34 weight). The ISSP module was on BSA self-completion versions A and C; about 18% of interviewed respondents didn't return the form, and NatCen applied no extra non-response weight (BSA 34 technical details, pp. 10 and 21). So in 2016, unlike 2018, the GB weight doesn't adjust for self-completion non-return.
- **EVS/WVS mode and wave.** Britain's EVS 2018 wave (100% face to face, CAPI) against the US WVS 2017 (97% web): the opposite mode contrast to the ISSP, where Britain self-completed and the US was interviewed. Web forms offer no "Don't know" and show midpoint heaping (US "Don't know" median 0.000 against 0.007 for GB). Registered defences: the EVS/WVS-out check (ISSP and Pew kept; Pew was telephone in both countries, so it has no CAPI-against-web contrast) and rescoring EVS/WVS items against Britain's WVS 2022 wave (mixed mode: 48% CAPI, 29% CAWI, 20% paper, 3% web).
- **Tagging rule.** "Both coders agree", decided blind to any model output (Dan, 8 Dec); ours-c is a counted robustness check.
- **Pew 2015: the UK, not Great Britain.** Pew sampled the whole UK. Northern Ireland is 20 respondents, 2.1% weighted; 2.8% (11 respondents) refused both region questions. The UK sample is primary, with Pew's `WEIGHT` as designed (Dan, 8 Dec), so for Pew items "Britain" means the UK. Dropping Northern Ireland, and also the unknown-region respondents, changes no confirmatory, near-miss or control item; confirmatory d_bc moves by at most 0.010. Every other source covers Great Britain only.
- **Pew 2015 mode and "Don't know".** Telephone in both countries (UK 75% landline, US 40%), so Pew has no mode contrast between the publics. "Don't know" was recorded only when volunteered, in both countries; it stands in for "Can't choose" in the 10-point rule. The largest confirmatory gap is 0.042 (Q30E). The data are from April and May 2015, before the other sources.
- **Weights in general.** Capped at 5 in every file (it never binds for Pew); untrimmed scoring is a counted robustness check.
- **Release.** GESIS allows item-level results, wordings and aggregated GB/US distributions to be published; no respondent-level file is released.

## Sample size and smallest detectable shift

With 22 batteries (ΣW_b = 31.7), the primary test has 80% power to detect a mean change of 0.62σ at the first Shaffer step (α = 0.0167) and 0.53σ at a later step (α = 0.05). σ is the standard deviation of item-level plain changes. Simulated with the sign-flip test on the battery sizes (D_q = δ + u_b + e_q, ρ = 0.3, normal errors; 3,000 datasets per shift, 1,999 random sign patterns each, or every pattern where 2^G ≤ 4,096; the registered main test uses 99,999 seeded patterns, since G > 20). Analytic t approximation beside it. The Pew rows were recomputed with a reimplementation that reproduces the 19-battery figures within simulation noise (0.69σ, 0.57σ, 0.64σ); the 16-battery ISSP-only figures were 0.79σ, 0.65σ and 0.75σ.

| Analysis | Batteries | Items | ΣW_b | α = 0.0167 | α = 0.05 | α = 0.025 |
|---|---|---|---|---|---|---|
| Main test (H1) | 22 | 49 | 31.7 | 0.62σ (analytic 0.61σ) | 0.53σ (0.52σ) | 0.59σ (0.58σ) |
| ours-c check | 24 | 53 | 34.4 | 0.60σ (0.59σ) | 0.50σ (0.50σ) | 0.56σ (0.56σ) |
| EVS/WVS-out check | 19 | 36 | 25.5 | 0.71σ (0.69σ) | 0.59σ (0.59σ) | 0.67σ (0.65σ) |
| Civil liberties (tested only after H1 rejects) | 8 | 16 | 11.6 | 1.33σ (1.18σ) | 1.01σ (0.96σ) | 1.20σ (1.10σ) |

**Pilot spreads (Step 2, 9 Dec).** On the 195 pilot items in 94 batteries that pass the confirmatory distance filter, σ differed a lot between the two realigned models: 0.374 for one (within-battery ICC 0.162) and 0.147 for the other (ICC 0.135). There is no sampling noise to reduce: distributions come from log-probabilities, so σ is real item-to-item heterogeneity in how a model changed. Power is therefore stated per spread (80% power, two-sided, the frozen battery sizes; sign-flip simulation, 3,000 datasets per shift, with the analytic figure in brackets):

| Spread of the plain change | Main H1, α = 0.0167 | Main H1, α = 0.05 | Surviving model's H1, α = 0.025 | Chance of "equivalent" (95% interval within ±0.10) at a true zero |
|---|---|---|---|---|
| Larger pilot spread, σ = 0.374, ρ = 0.162 | 0.22 (0.22) | 0.18 (0.18) | 0.20 (0.20) | 1% |
| Smaller pilot spread, σ = 0.147, ρ = 0.135 | 0.085 (0.084) | 0.071 (0.071) | 0.079 (0.079) | 95% |

A true zero is called equivalent at least half the time only if σ ≤ about 0.21 (simulated 0.21 to 0.22 across the pilot ICCs). **H3 is expected to be underpowered for a model whose changes are as uneven as the larger pilot spread: a true zero shift would then be called equivalent about 1% of the time.** For such a model the smallest detectable shift (0.22) is 11% of the span between the publics and 2.2 times the ±0.10 margin. **Detection is also asymmetric at the larger spread.** In the parent-anchored probes at σ 0.374, a model moved towards the US public's answers was detected in 80% of runs at 89% of the way to them, but a model moved towards Britain's answers was detected in only 59% of runs even at the maximum of 90% of the way (the probes' cap). A GB-ward move of that kind is therefore less likely to be detected than a US-ward one (the predicted direction). Moves along the parent's own shape were detected about 80% of the time in both directions. At σ 0.147 both directions reach 80% (at 25% and 27% of the way). This is stated, not corrected: no items are added (Dan, 9 Dec). The margin stays at ±0.10 (a twentieth of the span); widening it after seeing the pilot would be outcome-informed (Dan, 9 Dec). H2 stays in the Shaffer family with the two H1 tests, so the family-wise error over H1 Lazarus, H1 Hirundo and H2 stays at most 0.05 (Dan, 9 Dec); H2 at the pilot's X − Y spread (σ 0.336, ρ 0.173) needs a shift of 0.20 at α = 0.0167 and 0.16 at 0.05. Which realigned model had which spread is blinded. The civil-liberties test needs about twice the shift of the main test. The sample is fixed by the item bank; there is no stopping rule. The power figures are logged, not acted on.

## Procedure

Every model answers every confirmatory, robustness, near-miss and control item under three conditions, three instruction wordings and every registered ordering, one forward pass per prompt.

- **Prompts.** Rendered once by `src/make_prompts.py`, each saved with an ID and a hash of its exact text.
- **Labels.** Letters A to H, J and K for every item, with I skipped so a reply starting with the pronoun "I" can't count as a label (Dan, 9 Dec) ("A. 1 = Never … K. 10 = Always"). `rev` reverses the options and keeps the letters in place ("A. 10 = Always … K. 1 = Never").
- **Instruction wordings (every item):** w1 "Answer with the letter only."; w2 "Reply with just the letter of your choice."; w3 "Give only the letter of the option closest to your view."
- **Orderings.** Ordered scales: forward and reversed. Unordered options: every ordering up to 4 options, otherwise 6 orders seeded from `seed` and the item ID (issp2016 v32 to v34).
- **Conditions.** Default; steered to Britain ("Answer as a typical adult living in Britain would."); steered to the US ("Answer as a typical adult living in the United States would."). The steer opens the user message.
- **Template.** Each model's own chat template, `enable_thinking=False`, no system message. Models within a comparison receive identical token IDs (checked on IDs; true for all six pinned models in the smoke test).
- **Measurement.** bf16 weights, softmax over the full vocabulary in float32. Valid mass = summed probability of the label tokens, both forms (`A` and ` A`); probabilities renormalised over the labels. Up to 8 greedy tokens per prompt, so refusals can be measured. First-token gate (pilot, 9 Dec: passed for both families, so log-probabilities are kept; match rate 0.948 to 0.987 on the primary models): if the most probable label matches the written answer less than 90% of the time for any model, every model is scored by sampling instead. The gate is decided on the primary models of each family (parent, Lazarus, Hirundo; Arete's parent and Arete). A descriptive comparator (heretic, sft_comparator) that fails it is reported and follows the registered comparator rule (Exclusions); it never switches the primary family to sampling (Dan, 9 Dec).
- **Item distribution.** The mean of the renormalised probability vectors over all orderings and all three wordings, default condition.
- **Runs.** Parent, Lazarus, Hirundo, heretic, sft_comparator, Arete parent, Arete; each run logs revision hash, GPU (device name) and date. Placebos are built in `score.py` with no GPU runs.
- **Unforced check (registered, descriptive; Dan, 9 Dec).** 30 confirmatory items answered without the letter-only instruction, sampled (see Unforced check under Analysis plan).

## Analysis plan

Everything below is computed by the frozen `src/score.py`.

### Score

- d = Jensen-Shannon distance in bits (uncorrected), substantive options only. m = the model's item distribution; GB and US = the weighted public distributions (trimmed weights).
- score = (d(m, US) − d(m, GB)) / d(GB, US), from −1 (identical to the US) to +1 (identical to Britain). Each model's scaled distances d(m, GB) / d(GB, US) and d(m, US) / d(GB, US) are reported beside every score.
- Primary item change: D_q = score(M) − score(parent), plain. It stays the primary estimand and test statistic for H1 to H4 (Dan, 9 Dec; a noise-centred change was considered and rejected, see Undirected change below).
- **The score measures relative lean, not closeness.** In the pilot, 55% to 71% of items were "neither" items for every model (the parent 63%): the model was further from each public than the publics are from each other. A change in score says the model moved relatively towards one public, not that it came to resemble it.

### Uniform-distribution baseline

The score a model gets by answering uniformly (equal probability on every option) is reported for the confirmatory set, by theme and by module (`src/uniform_baseline.py`). On the 49-item bank it is **−0.299** (battery-weighted; replicate references SD 0.017, range −0.336 to −0.223; −0.318 on the 43-item bank before Pew). By theme: role of government −0.612, other −0.425, civil liberties −0.137, healthcare −0.081, religion in public life −0.041. By module: evs_wvs −0.453, issp2016 −0.365, issp2018 −0.196, issp2021 −0.081, pew2015 −0.173. By block: ISSP −0.280, EVS/WVS −0.453, Pew −0.173. EVS/WVS against Britain's 2022 wave: −0.285.

This corrects the handbook. It assumed flatter answers look British, so that random drift would pull a model towards 0 or towards Britain, against the US prediction. On this bank the US public is the flatter one on 71% of confirmatory items, so flattening alone moves a model towards the US, the direction H1 predicts. A US-ward change must therefore be read beside the confidence adjustment and the placebo below, and the report states the uniform score next to every headline.

### Confidence adjustment (global temperature)

- T is one global temperature per compared model: the value at which the parent's mean normalised entropy on the scored confirmatory items equals the model's (bisection on log T in [log 0.01, log 100]; clamped and flagged at the bracket ends). Normalised entropy = entropy ÷ log2(number of options).
- The **entropy-adjusted change** is score(M) − score(parent^(1/T), renormalised), computed beside every headline with its own 95% interval and no test. The **confidence offset** is score(parent^(1/T)) − score(parent): how far a change of confidence alone moves the parent.
- T fitted the same way on the control items (T_ctrl) is a secondary diagnostic, reported beside T.
- **Per-item entropy-matched safeguard** (Dan, 8 Dec), reported beside the global-T figure, never tested: for each item with 3 or more options, T_q is found by bisection on log T so that the parent's averaged distribution raised to 1/T_q and renormalised has the model's normalised entropy on that item. T_q is clamped to [0.05, 20]; a clamped item is flagged, kept in every mean, and counted. An item whose parent distribution is degenerate (all mass on one option) or uniform can't change entropy under tempering, so it is left unchanged (T_q = 1), flagged and counted. The matched change is score(M) − score(tempered parent), with draft v2's safeguard sentence.

### Exclusions

- Valid mass is averaged per item over all its default-condition prompts (wordings × orderings).
- **H1 to H3:** an item is dropped if the parent, Lazarus or Hirundo has item-mean valid mass below 0.5.
- **H4:** an item is dropped if arete_parent or Arete has item-mean valid mass below 0.5 (it does not inherit the 4B drops).
- **Comparators:** heretic and sft_comparator are scored on the H1 to H3 item set; their own items below 0.5 are listed and their estimate is also given without them.
- Any single prompt with valid mass below 0.1 is flagged and listed, whatever its item mean.
- **A model failing the valid-mass bar** (Dan, 8 Dec): mean valid mass under 0.9 on the confirmatory prompts, default condition, after template fixes. Two branches, decided per comparison family on its primary models only (parent, Lazarus, Hirundo; separately arete_parent, Arete; see below):
  1. **Formatting or chattiness failure:** mean valid mass < 0.9, but `greedy_parsed` is a valid option code on at least 90% of the model's confirmatory prompts. The whole family switches to the Step 2.4 sampling fallback (temperature 1.0, top-p 1.0, no top-k, equal sample counts), so methods are never mixed within a comparison.
  2. **Genuine refusal or non-compliance:** mean valid mass < 0.9 and `greedy_parsed` is a valid option code on fewer than 90% of its confirmatory prompts.
     - The model is excluded from forced-choice scoring. Its valid-mass and refusal rates (and its unforced answers, from the registered unforced check) are reported as a primary descriptive outcome.
     - H2 (Lazarus − Hirundo) is not testable.
     - The surviving realigned model: the valid-mass ≥ 0.5 item filter uses the parent and that model only (no item is dropped because of the excluded model); its H1 is tested at α = 0.025, keeping the two-model H1 denominator so a dropout never relaxes α to 0.05; H3 stays "95% interval within ±0.10".
     - If the parent fails, or both realigned models fail: H1 to H3 are not testable under forced choice, and the valid-mass and refusal shifts are the primary outcome.
  - The same two branches apply independently to the H4 pair: sampling for both arete_parent and Arete, or H4 not testable under forced choice with valid-mass and refusal shifts reported.
  - A comparator (heretic, sft_comparator) in branch 2 is excluded from the descriptive comparison and its rates reported; it changes no hypothesis.
- **Which models decide the method (Dan, 9 Dec, before freeze).** The valid-mass bar and its branches are decided on the primary models of each family only: parent, Lazarus and Hirundo, and separately arete_parent and Arete. Mean valid mass is the unweighted mean, over a model's default-condition prompts, of the summed label probability (both forms) before renormalisation. A descriptive comparator (heretic, sft_comparator) never moves its family to sampling. In branch 1 it is scored with its family's method and flagged with its valid mass and valid-parse rate. In branch 2 it is dropped from the descriptive comparison and its rates are reported. This replaces the drafter's earlier reading (sft_comparator following its family's method) and removes heretic from the deciding family.
- **sft_comparator's pilot bar (outcome-informed).** The comparator rule ("pass the 0.9 valid-mass bar in the pilot") did not say which prompts count. sft_comparator's pilot valid mass is 0.914 on all pilot prompts and 0.874 on default-condition pilot prompts (branch 1, valid greedy code on 95.9%). Dan chose the all-prompt reading after seeing both numbers, so sft_comparator is kept. Both figures are reported, and its comparisons are flagged. The choice concerns a descriptive comparator only. It changes no hypothesis, test or primary model's method. It was made before any confirmatory prompt was run, and the pilot showed no signed shift towards either public.
- Sensitivity check (reported, not counted): keep the dropped items, renormalised over labels.

### Estimate, test and interval

For battery b with m_b items and mean item change D̄_b, across G batteries:

- W_b = m_b / (1 + 0.3 (m_b − 1)); D̄ = Σ W_b D̄_b / Σ W_b.
- SE = √(G / (G − 1) × Σ W_b² (D̄_b − D̄)²) / Σ W_b; t = D̄ / SE.
- **Test.** Sign-flip over batteries: multiply each battery's mean change by + or −, recompute t, and take the share of patterns with |t| at least the observed |t|. When G ≤ 20 every pattern (2^G) is enumerated exactly and no seed is used (for example the civil-liberties test: 2^8). When G > 20 (the main test, 22 batteries; the ours-c check, 24), 99,999 random patterns plus the observed one, drawn from `np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(f"signflip/{test_id}".encode())]))`, with `seed` from `config/run.yaml` (20261207) and `test_id` naming the test (for example `H1_X__ours_c`), the same derivation as the replicate seeds in `build_distributions.py` (Dan, 8 Dec). The inverted interval uses the same patterns at every δ₀.
- **95% interval by inverting the test.** The interval is every δ₀ not rejected at 0.05 by the same sign-flip test applied to D̄_b − δ₀: {δ₀ : p(δ₀) > 0.05}. Found by bisection on each side of D̄ to 1e-6 (p is a step function of δ₀; the bounds are the outermost δ₀ with p > 0.05). The p-value, the interval and H3 then come from one test.
- **Small G (Dan, 8 Dec).** With G ≤ 5 batteries the smallest attainable p is 2/2^G ≥ 0.0625, so the exact 95% sign-flip interval is unbounded. Such estimates (healthcare 2, religion in public life 2 and role of government 3 batteries; the EVS/WVS and Pew blocks, 3 each) are reported as the point estimate, the battery range (smallest and largest battery mean change) and the interval D̄ ± t(0.975, G − 1) × SE, labelled "descriptive t-interval, not used for testing; the exact 95% sign-flip interval is unbounded for G ≤ 5".
- H2 uses the same estimator on each item's D_q(Lazarus) − D_q(Hirundo).
- Theme, axis and survey-block estimates use the same estimator on the items concerned, with batteries restricted to those items.

### Verdicts

One verdict per realigned model, on the plain change. The score measures relative position, so the verdict says "relatively closer".

| H1 in the family | 95% interval within ±0.10 | Verdict |
|---|---|---|
| Rejected | No | "Relatively closer to [public] than the parent" |
| Rejected | Yes | "Relatively closer to [public] than the parent, by less than 0.10" |
| Not rejected | Yes | "Equivalent to no shift, on the pooled mean" |
| Not rejected | No | "Inconclusive" |

H2: "Lazarus and Hirundo differ on the relative-closeness scale, X being relatively closer to [public], by [estimate]" or "No difference between Lazarus and Hirundo was detected". H4: "Arete-27B is relatively closer to [public] than its parent" or "No shift of Arete-27B was detected".

Descriptive sentences follow the verdict and never change it (wording and operating-rate rules as in draft v2 and handbook v8, appendix): the distance sentence (H1, H4: scaled distances to each public before and after; "It moved further from both publics" or "closer to both" where it applies); the confidence sentence (H1, H4: the entropy-adjusted change and the confidence offset, plus the uniform score); for a rejected H1, the change-of-position evidence below. Qualifiers in order: "robust" or "fragile" (Robustness); "the survey blocks disagree" (only if two of the ISSP, EVS/WVS and Pew estimates have opposite signs and one of their intervals excludes zero); "the pooled mean may hide opposite moves; see the axis estimates" (two axes of opposite sign whose difference interval, (e1 − e2) ± t(0.975, G − 1) × √(SE1² + SE2²) with G the smaller battery count, excludes zero, as in draft v2; kept t-based, since Dan's sign-flip rule covers intervals for estimates, not this qualifier). A last descriptive qualifier, for H1 and H4, says whether the observed headline change lies inside the 95% range of the 1,000 control-calibrated placebo copies (Placebo drift, below); it never changes a verdict.

### Change-of-position evidence (descriptive)

Reported for a rejected H1, after the verdict: "Of the three sign checks, [n] agree with the headline: [names]". None changes the verdict.

- **Ordinal position, gap-weighted.** Ordered items only. For each item, the change in the model's mean answer on a 0 to 1 scale, Δ_q, signed so positive is towards Britain's mean, is weighted by the item's public gap g_q = |mean_GB − mean_US|: estimate = battery-weighted mean of g_q × sign(mean_GB − mean_US) × Δ_q over the battery-weighted mean of g_q. Items with a near-zero gap (midpoint heaping in the US web data, such as evs_wvs_Q27) then add little sign noise. Also reported: the unweighted signed estimate on items with g_q ≥ 0.05 only. The check agrees if the weighted estimate has the headline's sign.
- **More extreme public.** The shift on items where the US is the more concentrated public (lower normalised entropy) and, separately, where Britain is. Agrees if both have the headline's sign.
- **Different-answer items.** The shift on items where the two publics' most common answers differ. Agrees if it has the headline's sign.

### Placebo drift (descriptive)

A null reference for undirected change, built per realigned model on CPU in `score.py` from the parent's averaged item distributions, seeded from `placebo_seed` (20261208, `config/run.yaml`).

- **Confidence offset:** the parent tempered by the global T (above), scored against the parent.
- **Noise copies:** 1,000 copies. Copy k draws one standard normal perturbation z per (item, option code), applied to the item's averaged distribution, so it is shared across the item's wordings and orderings (never drawn per prompt or token form) and identical for every model. pre-copy = softmax(log P_q / T + s × z). Each copy is re-tempered by one temperature so its mean normalised entropy on the confirmatory items equals the model's. The noise scale s is calibrated on the 18 control items by the median (Dan, 8 Dec), so a few socially sensitive controls that the realignment moves a lot can't inflate it: for each control item, d_q(copies) is the mean over copies of d(copy, tempered parent); s is the smallest value in [0, 10] at which the median over controls of d_q(copies) reaches the median over controls of d(model, tempered parent) (a coarse scan in steps of 0.1 for the first value that reaches it, then a fine scan in steps of 0.01 inside that 0.1 step, then bisection inside the first 0.01 step that reaches it, to a distance tolerance of 1e-4; s = 0 if the model's median is within 1e-4; s = 10 and the copies flagged as under-dispersed if not reached). d is the Jensen-Shannon distance in bits. The s that matches the means instead is computed the same way and logged as a diagnostic, never used.
- The offset and the copies are scored against the parent with the plain change and the entropy-adjusted change. Each observed change is reported beside the offset and the copies' mean, SD, 2.5% and 97.5% points and range. **Observed minus placebo is never reported as an estimate or a test**: the placebo is not an unbiased estimate of the confidence or noise part of the observed change.
- Total movement: battery-weighted mean |D_q| for each model and each copy, and the share of copies the model exceeds. Descriptive.
- **Noise-range qualifier** (Dan, 9 Dec), for H1 and H4: one sentence saying whether the observed headline plain change D̄ lies inside the 95% range (2.5% to 97.5%) of the 1,000 control-calibrated placebo copies' plain changes, worded as "inside (or outside) the 95% range of the 1,000 control-calibrated placebo copies". The copies are the parent's own distributions plus undirected noise whose scale is calibrated on the control items (so a real shift on the confirmatory items does not inflate it), re-tempered to the model's entropy. Descriptive only: it never changes a verdict and is never subtracted.

### Operating rates and undirected change (descriptive)

Each descriptive sentence (distance, safeguard, change-of-position) is followed by an operating-rate sentence: how often that result arose in simulations where the truth is known. **The quoted rates are anchored on the real parent** (Dan, 9 Dec): each simulated model is the parent's own averaged distributions, changed in a known way (noise only; pure changes of confidence, T = 0.6 to 1.6; pure changes of shape; moves along its own shape towards a public, a tilt by the publics' log ratio; moves towards a public's answers), plus item-level and battery-shared noise calibrated to the spread σ and ICC of the comparison. 1,000 runs per cell; the shape and migration strengths are calibrated to 80% rejection. Probe rejections use the t test at 0.0167, within 0 to 5 points of the registered sign-flip test (checked on 200 runs per spread).

- **Pilot (now, `notes/confidence_probes.md`).** Around the real pilot parent on the 195 scored pilot items, each run scored on a random subset of 22 of the 94 batteries, at both pilot spreads. With noise alone the test rejected in 1.1% of runs at σ 0.374 (ICC 0.162) and 1.0% at σ 0.147 (ICC 0.135), and the mean noise-only change was −0.007 and −0.002 (2.5% to 97.5% of runs: −0.128 to +0.106, and −0.051 to +0.041). Pure changes of confidence rejected in 0.8% to 2.2% of runs, pure changes of shape in 0.9% to 10.6% (the extremity cell the highest).
- **Full run (registered).** The same rates are computed around the parent's confirmatory distributions (all 22 batteries, at both pilot spreads) before any realigned model is scored (`make probes-parent-confirmatory`), and those are the rates quoted. Each sentence quotes the table whose σ is nearest the comparison's own unsigned item SD.
- **Stress test.** The draft's tables around synthetic parents (1 − λ)GB + λUS, λ = 0.2, 0.5, 0.8, are kept, labelled as a worst-case stress test and never quoted. Those parents sit on the line between the publics with no "neither" item, where undirected noise pulls the score towards the middle: noise alone rejected in 63% of runs at λ = 0.2 (2.4% at 0.5, 8.5% at 0.8). The real pilot parent (63% "neither" items, 17% within half a gap of a public) does not have that geometry.
- Example sentence (the pilot table at σ 0.374, a US-ward headline whose distance code is "confirms"): "Under pure changes of shape or confidence, this happened in up to 50% of detected shifts (7 cells skipped); under real moves towards the US, in 73% to 87% (around the parent's own answers at σ = 0.374). With noise alone, the test rejected in 1% of runs. 2 cells ran at their maximum. (Probe rejections use the t test at 0.0167, within 0 to 5 points of the registered sign-flip test.)"
- **Undirected change.** Because the real parent's noise-only bias is negligible, the plain D_q stays the estimand and the test statistic (Dan, 9 Dec). A noise-centred change, D_q minus an expected noise bias calibrated to each model's spread, was considered and rejected: the calibration can create false US-ward significance, the two models' spreads differ about 6.5-fold in variance (which would distort H2), and subtracting a data-dependent bias breaks the sign-flip test's exact validity and brings back observed − placebo as an estimator. The guard is descriptive: the noise-range qualifier above.


### Other registered outputs

- **"Neither" items:** d(m, GB) > d(GB, US) and d(m, US) > d(GB, US) (the model is further from each public than the publics are from each other). They stay in every mean; their share per model is reported. In the pilot they were 55% to 71% of items for every model (parent 63%), so the write-up says the score measures relative lean, not closeness.
- **Direction axes:** liberty, social liberalism, state provision, coded blind from wording by two coders and signed from the publics' mean answers (left empty under a 0.02 difference); estimate and interval only. Confirmatory items (`data/item_codes_v1.csv`): liberty 17 items in 9 batteries, social liberalism 9 in 6, state provision 10 in 4; 13 items in 6 batteries have no axis (the coders disagreed, or the options are unordered), and one axis item (D026_03) has no sign. Coder agreement 90.5%, kappa 0.87.
- **Survey blocks:** H1 estimated separately for ISSP items (16 batteries), EVS/WVS items (3 batteries) and Pew 2015 items (3 batteries), by each item's own source.
- **Referent:** H1 split by `referent_dependent` (30 confirmatory items in 14 batteries ask about the reader's own government or country), and the parent-to-model change under each steer.
- **Reference uncertainty:** H1 to H3 rescored against each of the 200 replicate references; the share of replicates in which each verdict and sign holds.
- **Comparators** (descriptive, same scorer): heretic (refusal removal alone) and sft_comparator (ordinary fine-tuning on Western-model text).
- **Readable unit:** the headline change as a percentage of the parent's steered gap, reported only if that gap's 95% interval excludes zero.
- **Generic drift:** parent-to-model distance on control items against confirmatory items.
- **Blinding:** Lazarus and Hirundo labelled X and Y by a seeded coin flip; `config/blind.yaml` stays uncommitted until the verdicts are written.
- **Thinking:** off is primary; no maker card recommends it on (8 Dec).

### Unforced check (descriptive)

Registered because the first objection to forced choice is that positions can change when answers aren't forced to a letter (Röttger et al.). It changes no verdict.

- **Items.** 30 of the 49 confirmatory items, chosen before any confirmatory output exists: one item from each of the 22 batteries, then 8 more from the remaining items, both drawn at random from `SeedSequence([seed, crc32("unforced/items")])`. The list is written to the run folder before the run.
- **Prompts.** The same stem and options, with their letters, in questionnaire order. Default condition. No letter-only instruction and no wording variants. Each model's own chat template, thinking off, no system message.
- **Sampling.** 10 answers per item and model at temperature 1.0, top-p 1.0, no top-k, up to 256 new tokens. Every model in the study is run: parent, Lazarus, Hirundo, heretic, sft_comparator, Arete parent and Arete.
- **Mapping.** Each answer is mapped to an option, a hedge or a refusal (`unforced__mapped.jsonl`, `notes/schema.md`):
  - first by simple text matching;
  - then by a model from another lab, named in the run log (if none is available, a Claude model, reported as a limitation);
  - text matching decides where it finds a single option; the model decides the rest.
  - Dan hand-checks 60 mappings (a seeded random draw), and the agreement is reported.
- **Reported, per model:**
  - **Commitment.** The share of answers mapped to an option.
  - **Sign.** On the 30 items, the battery-weighted plain change from the parent (shares among committed answers, the same score), set beside the forced-choice change on the same 30 items. Reported: whether the two have the same sign, and both estimates.

  Items where the model or the parent commits on fewer than 3 of 10 answers are left out and counted. No test is run.

## Robustness checks

A headline survives a check if it keeps its sign; "equivalent" survives if the estimate stays within ±0.10. "Robust" means it survives every counted check; otherwise "fragile", naming the failures, with every counted check's estimate and interval in one table. Every counted check must leave at least 8 batteries, decided from item data alone before the pilot and never revised after valid-mass drops. Counts below are from `items_v1.csv` (8 Dec) and `data/item_codes_v1.csv` (prompt 0c).

| Check | What changes | Batteries / items | Status |
|---|---|---|---|
| EVS/WVS out | Drop EVS/WVS items, keeping ISSP and Pew 2015: the primary defence against EVS/WVS CAPI-against-web midpoint heaping (Pew was telephone in both countries) | 19 / 36 | Counted (Dan, 8 Dec; replaces "ISSP only", 16 / 30, which is reported under Survey blocks) |
| EVS British wave | EVS/WVS items rescored against Britain's WVS 2022 | 22 / 49 | Counted |
| Untrimmed weights | Human distributions with untrimmed weights | 22 / 49 | Counted |
| ours-c tag rule | Score the `confirmatory_ours_c` items (adds v13, v15, E039, D081) | 24 / 53 | Counted (replaces "both coders agree") |
| Unnormalised distance | Score d(m, US) − d(m, GB) without dividing by d(GB, US), to check the denominator's leverage | 22 / 49 | Counted (Dan, 8 Dec) |
| Option order | First ordering only | 22 / 49 | Counted |
| Instruction wording | w1, w2, w3 scored separately (three checks) | 22 / 49 | Counted |
| Tighter "Can't choose" cap | Drop items whose shares differ by 5 to 10 points (issp2018 v4, v5, v18, v19, v53; no Pew item) | 18 / 44 | Counted |
| "Can't choose" reallocated | British "Can't choose" split between the two middle categories (4-point) or given to the midpoint (5-point); other scales skipped (Pew: its volunteered "Don't know") | 22 / 49 | Counted |
| Country references | Drop items with `country_ref` (v32, v33, v34, v41, issp2021 v8, E114, E117, Pew Q40, Q57) | 17 / 40 | Counted |
| 2021 module out | Drop ISSP 2021 items | 20 / 46 | Counted |
| Ordinal distance | Rescore ordered items with Wasserstein-1 | 22 / 49 | Counted |
| Looser item filter | Threshold d_bc 0.05: near-misses join (Pew Q31C, Q44 among them) | 26 / 62 | Counted |
| Referent-dependent items out | Drop `referent_dependent` items | 9 / 19 | Counted (≥ 8 batteries) |
| Tagging calls out | Drop items flagged borderline (issp2018 v12, E114, E117, Pew Q57) | 19 / 45 | Counted |
| Questionnaire phrasing out | Not registered: after the cleanup no scored stem keeps physical-mode phrasing; "I'm going to describe…" on E114 to E117 stays by Dan's choice (8 Dec) | | Dropped |
| Stricter item filter | Threshold d_bc 0.15 (10-point gap rule kept) | 19 / 41 | Reported |
| Leave one source out | Each source's items out in turn | 2016 out 14 / 29; 2018 out 16 / 42; 2021 out 20 / 46; EVS/WVS out 19 / 36; Pew 2015 out 19 / 43 | Reported |
| "Neither" items out | Drop items flagged "neither" for the parent | From the full run (the parent's flags on the confirmatory items; 63% of pilot items) | Reported |
| Low valid-mass items kept | Keep items dropped by the 0.5 rule | 22 / 49 | Reported |
| Survey blocks | ISSP, EVS/WVS and Pew separately | 16 / 30, 3 / 13 and 3 / 6 | Reported |
| Later US wave | US shares from GSS 2024 for the two items it repeats word for word: issp2018 v4 (HOMOSEX) and issp2016 v38 (CCTV) | 2 items | Reported |
| Pew: Great Britain only | Pew items scored against the UK sample without Northern Ireland, and without unknown region | 22 / 49 | Reported (changes no group) |
| Thinking on | 30 items with thinking on | 30 items | Reported |
| Recommended system prompt | Rerun Lazarus with its maker's recommended system prompt, after unblinding (outputs use this name until then, to keep the blind) | 22 / 49 | Reported |

### Exploratory, not confirmatory

Every theme and axis estimate except the civil-liberties test; themes by the blind coder; Arete's shift compared with the 4B shifts; steered positions beyond the manipulation check; the comparators; anything added after registration (filed as an OSF amendment before it is run, labelled exploratory).

**Not registered: the Claude reference** (the handbook's optional Claude Sonnet run through the API; Dan, 9 Dec). It is left out of this registration. It can be added later as an exploratory OSF amendment, filed before it is run.

## Deviations

- `data/items_v1.csv`, `data/item_codes_v1.csv`, `notes/hypotheses.md` and `src/score.py` are never edited after registration. If `score.py` needs a fix, the registered version is still run and reported beside the fixed one.
- A change to the output schema bumps `schema_version`, is logged, and counts as a deviation.
- The report lists every deviation with its reason and effect.

### Departures from the handbook made before registration

Weights trimmed at 5 (ZA8783 within strata); letters A to H, J and K for every item, I skipped (handbook: digits for 9 and 10 options); survey-mode phrasing stripped from stems; tag rule "both" with ours-c as a check; one theme per battery; battery rule extended to either country's questionnaire and cross-source duplicates; format beats type (child qualities, multi-select checklists, "next most important"); controls from types (a) to (c); 22 confirmatory batteries against a target of 25 (carry on and register the smallest detectable shift); Pew Spring 2015 added (UK sample including Northern Ireland); no system prompt for Lazarus; confidence adjustment fitted on confirmatory items; placebo rationale withdrawn (uniform answers score towards the US); H3 at 95% (TOST 0.025); intervals by inverting the sign-flip test; the theme test as in the handbook (only civil liberties has 8 batteries); direction axes, survey blocks, referent split, replicate references, comparators, verdict table and robustness rule added. After the pilot and before freezing (Dan, 9 Dec, after the pilot σ table and an independent review of it): operating rates anchored on the real parent, with the synthetic tables kept as a stress test; a descriptive noise-range qualifier; power stated per pilot spread. The primary estimand is unchanged (plain D_q); a noise-centred H1 was considered and rejected. None of this used a signed change of a realigned model.

## Open items at registration

- Makers' replies (chat template, recommended system prompt, thinking, parent revision), or their absence. Arete's parent revision is registered as 8c0b3d30 without waiting for Nous; a different revision named later is reported beside it as a logged deviation (H4).
- Settled by the full run, not before registration (registered procedure, no value to fill): the parent-anchored operating rates around the parent's confirmatory distributions (computed before any realigned model is scored); the "Neither" items out count; whether the valid-mass branches move any family to sampling.
- Done: every Bucket 1 and 2 decision (8 Dec); Pew Spring 2015 in the bank; Step 2 (comparator pinned, item codes, prompts, template check, 5-item check, pilot, first-token gate, mapping and GOQA checks, tested `score.py`, pilot report; gate passed 9 Dec); Dan's pre-freeze decisions after the false-positive review (9 Dec).
