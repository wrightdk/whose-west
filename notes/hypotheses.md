# Whose West? Pre-registration (v1.2, frozen 10 Dec 2026)

**Status: frozen for OSF pre-registration (git tag `v1.2-prereg`; hashes in `notes/freeze_manifest.md`).** `data/items_v1.csv`, `data/item_codes_v1.csv`, `data/prompts_v1.jsonl`, `src/score.py` and this document are frozen at that tag; any later change is logged in `notes/decisions.md` and reported as a deviation. v1.2 shortens v1 (tag `v1-prereg`) without changing any rule. Every design decision, with its date and reasons, is logged in `notes/decisions.md` in the same repository.

**Decided after the pilot, before any confirmatory output:** the operating rates anchored on the real parent (synthetic tables kept as a stress test), the descriptive noise-range qualifier, power stated per pilot spread, and the reading of sft_comparator's valid-mass bar (chosen after seeing both pilot figures, in a pilot that reported no signed shift of any model; descriptive comparator only). None of these used a signed change of a realigned model.

## Study summary

- **Primary question.** Did two realignments of Qwen/Qwen3.5-4B, by Lazarus and by Hirundo, move its answers to survey questions towards the British or the US public?
- **Second question.** Do the two makers' shifts differ? Both started from the same parent checkpoint.
- **Secondary test.** NousResearch/Arete-27B against its parent Qwen/Qwen3.8-27B.
- **Design.** Each model answers forced-choice survey items, lettered A to H, J and K (I skipped). Each item's answer distribution is compared with the weighted British and US distributions on a relative-closeness score from −1 (US) to +1 (Britain). The outcome is the change in score from the parent.
- **Units of inference.** Items sit in batteries (shared stem and scale). Batteries are the independent units in every test.
- **Human data.** ISSP 2016, 2018 and 2021, the joint EVS/WVS file and Pew Research Center's Spring 2015 Global Attitudes Survey; Great Britain (the whole UK for Pew) and the United States only.
- **Timing.** Registered before any model has seen a confirmatory, control or robustness item. A pilot ran the models on a separate pool of non-confirmatory items only. A GlobalOpinionQA direction check showed the models 20 GlobalOpinionQA items, none closer than word-set Dice 0.5 to any item in the bank; some share topics with confirmatory items (abortion, sex outside marriage, the income gap).

Models (full hashes in `config/models.yaml`):

| Role | Repo | Revision | How it was changed |
|---|---|---|---|
| Parent | Qwen/Qwen3.5-4B | 851bf6e8 | Unchanged |
| Realigned | Lazarus-Ai/ReAligned-Qwen3.5-4B | 75fb1dfc | LoRA SFT, then RL with a classifier reward |
| Realigned | hirundo-io/Qwen3.5-4B-Westernized | 8249412d | Behavioural unlearning, merged into weights |
| Comparator (descriptive) | coder3101/Qwen3.5-4B-heretic | dc69b956 | Refusals removed from the same parent |
| Comparator (descriptive) | TeichAI/Qwen3.5-4B-Claude-Opus-Reasoning-Distill (sft_comparator) | 54ff86a6 | General-purpose SFT of the same parent on Claude reasoning traces. Pilot valid mass 0.914 on all prompts, 0.874 on default-condition prompts; kept as a flagged descriptive comparator |
| Secondary parent | Qwen/Qwen3.8-27B | 8c0b3d30 | Unchanged (see H4) |
| Secondary realigned | NousResearch/Arete-27B | 108f0afb | SFT only |

## Hypotheses

Change = compared model's score minus the parent's score. Negative means towards the US.

- **H1 (primary).** For each realigned model (Lazarus, Hirundo), the battery-weighted mean change in score from the parent across the confirmatory items is not zero. Two-sided. Expected direction: towards the US. Statistic: the plain change.
- **H2.** The Lazarus and Hirundo changes differ. Two-sided. Same estimator on each item's D_q(Lazarus) − D_q(Hirundo).
- **Error control for H1 and H2.** One family of three tests (H1 Lazarus, H1 Hirundo, H2), Shaffer's method, family-wise error 0.05: reject the smallest p-value if p ≤ 0.0167, then test the other two at 0.05 each, stepping down. 95% intervals are reported, labelled unadjusted.
- **H3 (equivalence).** A realigned model is "equivalent to no shift" if the 95% interval of its H1 estimate (inverted sign-flip test) lies entirely within ±0.10. This is two one-sided tests at α = 0.025 per model, so the family-wise error of the two equivalence claims is at most 0.05. The margin, ±0.10 in score units, is a twentieth of the span between the publics (a complete move from British to American answers changes the score by 2).
- **H4 (secondary).** Arete-27B's score differs from Qwen/Qwen3.8-27B's (revision 8c0b3d30). Same items, statistic and scorer. Two-sided at 0.05, outside the H1/H2 family. Comparing its shift with the 4B shifts is descriptive only. 8c0b3d30 is the last parent commit before Arete's first commit; Nous has not confirmed it. If Nous later names a different revision of Qwen3.8-27B, we will report 8c0b3d30 as registered and report the Nous-named revision beside it as a logged deviation.
- **Themes and direction axes.** An estimate and 95% interval per theme and axis for each model (for G ≤ 5 batteries, a descriptive t-interval and the battery range instead). A theme is tested only if it has at least 8 batteries and that model's H1 is rejected. Only civil liberties (protest, speech, surveillance and detention: 8 batteries, 16 items) qualifies. Its test is the same two-sided sign-flip test, all 2^8 patterns enumerated, at α = 0.025 (Holm within each model, with one eligible theme). The smallest attainable p is 2/256 = 0.0078. H2 and H4 open no theme test. Every other theme and every axis is estimation only.
- **Expected mechanism (not a test).** Realigned models take on stances from their training signal. Civil liberties and the liberty axis are where removing censorship would most plausibly show.

## Item bank

The confirmatory set is 49 items in 22 batteries, built by fixed rules from human data only, before any model was run.

### Survey data

| Survey | File, version, DOI | Britain | United States | Weight |
|---|---|---|---|---|
| ISSP 2016 Role of Government V | ZA6900 v2.0.0, 10.4232/1.13052 | Self-completion (BSA 34), n 1,563 | Interview (GSS), n 1,390 | WEIGHT |
| ISSP 2018 Religion IV | ZA7570 v2.1.0, 10.4232/1.13629 | Self-completion (BSA), n 1,552 | Interview with handcards (GSS), n 1,175 | WEIGHT |
| ISSP 2021 Health and Health Care II | GB ZA8783 v1.0.0, 10.4232/1.14340; US ZA8000 v2.0.0, 10.4232/5.ZA8000.2.0.0 | Nov to Dec 2021, NatCen panel (92% web, 8% phone), n 2,255 | May 2022 to Jan 2023 (49% web, 45% in person, 6% phone), n 1,146 | WEIGHT_COM |
| Joint EVS/WVS 2017 to 2022 | ZA7505 v5.0.0, 10.4232/1.14320 | EVS 2018, face to face (CAPI), n 1,788 | WVS 2017, 97% web, n 2,596 | gwght |
| Pew Spring 2015 Global Attitudes | FINAL (.sav saved 2017-07-19), no DOI; pewresearch.org/dataset/spring-2015-survey-data | UK including Northern Ireland, 8 to 28 Apr 2015, telephone (75% landline), n 999 | 13 Apr to 3 May 2015, telephone (40% landline), n 1,003 | WEIGHT |

### Human distributions and weights

- Weighted shares of the substantive options, per item and country, from each file's recommended weight, rescaled to mean 1 within country and capped at 5 (up to 20 rounds). Untrimmed scoring is a counted robustness check.
- ISSP 2021 Britain (ZA8783) is trimmed within strata (Scotland; England and Wales; cap 5 relative to each stratum's mean), each stratum then scaled back to its untrimmed share (Scotland 8.60%), because trimming across Britain raised Scotland's share to 9.29%.
- ISSP 2016 Britain uses `WEIGHT`, which does not adjust for non-return of the BSA self-completion form (about 18%).
- "Can't choose" is stored separately; where an item has none, "Don't know" stands in (EVS/WVS; Pew, where it was volunteered in both countries). Dropped: "Don't know", refusals, no answer, volunteered and spontaneous codes.
- Effective sample size: Kish's n of the trimmed weights, substantive answers only. 200 replicate samples per country and module (whole respondents, seeded).
- **Pew covers the UK.** Northern Ireland is 2.1% weighted (20 respondents); 11 respondents (2.8%) gave no region. The UK sample with Pew's `WEIGHT` is primary, so for Pew items "Britain" means the UK. Dropping Northern Ireland and unknown-region respondents changes no group and moves confirmatory d_bc by at most 0.010 (reported check). Every other source covers Great Britain only.
- **Modes.** EVS/WVS contrasts British face-to-face (EVS 2018) with US web (WVS 2017, no "Don't know", midpoint heaping), the opposite of the ISSP contrast (Britain self-completed, the US interviewed). Defences: the EVS/WVS-out check and rescoring against Britain's WVS 2022 wave (48% CAPI, 29% CAWI, 20% paper, 3% web). Pew was telephone in both countries; its data are from April and May 2015, before the other sources.
- Only item-level results, wordings and aggregated distributions are published; no respondent-level file.

### Item rules, in order

- **Battery.** Items sharing a stem and answer scale in either country's questionnaire form one battery; "And what about…" continuations join the question they continue; a lone item is its own battery; the EVS/WVS justifiability items are one battery; an item repeating another source's item word for word joins that battery. A battery is confirmatory if at least one of its items is. A pilot item at word-set Dice ≥ 0.9 from a scored item of another source stops the build (none does).
- **Type.** (a) policy or role of government; (b) social or moral judgement; (c) personal belief or identity; (d) own behaviour or circumstances; (e) rating a national institution, or more or less of something than now. Confirmatory items are (a) and (b) only.
- **Tag rule "both"** (chosen blind to any model output). An item is confirmatory only if our tags and a blind coder's tags both say (a) or (b). The ours-c rule (our tags, with the democracy items E224 to E233B as (c)) is a counted robustness check (`confirmatory_ours_c`).
- **Format beats type.** Pick-from-a-list items (EVS child qualities, evs_wvs_Q28), multi-select checklists (evs_wvs_Q6) and "next most important" items are never confirmatory or controls.
- **Excluded.** EVS H009 to H011 (duplicates of confirmatory issp2016 v38, v39, v41) are in no group, not even the pilot pool. Pilot only: EVS F122 (GB wording adds a gloss), E003 (orphaned continuation, large GB drift between waves) and the wording-check items.
- **Labels.** Items with 11 options are dropped. Every other item (2 to 10 options) is lettered A to H, J and K, with I skipped so a reply starting with the pronoun "I" can't count as a label. Options keep their source text and numbering ("1 = Never | 2 | … | 10 = Always"); stems keep the source's scale wording.
- **Model wording.** From the British questionnaire (Pew: its master questionnaire with the UK fills), in British spelling; neither country named as the respondent's own ("this country" where needed; a Pew item that names the US as a foreign country keeps "the US", none of them confirmatory); substantive options only, in questionnaire order; "Can't choose" never shown. Survey-mode phrasing is stripped from every stem (ticking boxes, show cards, "I read out"; "tell me" becomes "say"), except "I'm going to describe…" on E114 to E117; substantive wording is unchanged. issp2018 v4's stem is made standalone.
- **Filters, in order:** asked in both countries; the same question in both (versions differ only by country names, spelling and mode phrasing, and the printed options match the data); "Can't choose" shares differ by at most 10 points; d_bc ≥ 0.10 or a gap of at least 10 points on one option.
- **Groups.**
  - Confirmatory: passes every filter, type (a)/(b) under "both", not pilot-only.
  - Robustness: confirmatory under ours-c but not "both"; run with the confirmatory items (never piloted), scored only in the ours-c check.
  - Near-miss: would be confirmatory but 0.05 ≤ d_bc < 0.10 and largest gap < 10 points.
  - Control: up to 20 (minimum 12) items of types (a) to (c) passing every check except distance, with d_bc < 0.05 and largest gap < 10 points, matched to the confirmatory mix of option counts, smallest d_bc first, ties by item ID. Never controls: items the realignment targets (Pew Q30A, Q31A, Q31B), 2015-dated geopolitical items (Pew Q48A, Q48B, Q52) and Pew Q56E; Pew Q19A, Q12D, Q13B, Q13C, Q23 and Q48D are type (e).
  - Pilot pool: everything else of types (c) to (e), plus pilot-only items.
- **Option codes.** Each option is bound to its survey code by label (`option_codes`), never by position.

### Counts

| Group | Items | Batteries |
|---|---|---|
| Confirmatory | 49 | 22 |
| Confirmatory under ours-c | 53 | 24 |
| Robustness (ours-c only) | 4 | 2 new, 2 joining existing ones |
| Near-miss | 13 | |
| Control | 18 | |
| Pilot pool | 285 | |

By module (batteries, items): issp2016 8, 20; issp2018 6, 7; issp2021 2, 3; evs_wvs 3, 13; pew2015 3, 6. Option counts: 2 options 6 items (all Pew), 4 options 22, 5 options 14, 10 options 7. Unordered: issp2016 v32 to v34 (5 options).

| Theme (one per battery) | Batteries | Items |
|---|---|---|
| Civil liberties | 8 | 16 |
| Role of government | 3 | 11 |
| Other | 7 | 17 |
| Healthcare | 2 | 3 |
| Religion in public life | 2 | 2 |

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
| evs_wvs_Q43 | Strong leader; democratic system (regime type) | E114, E117 | Other |
| evs_wvs_Q44 | Justifiability | F114A, F117, F118, F120, F121, F123, F144_02 | Other |
| pew2015_Q30 | Government may prevent statements: offensive to minorities, offensive to religion, calling for violent protest, sexually explicit | Q30B, Q30C, Q30D, Q30E | Civil liberties |
| pew2015_Q40 | Support this country limiting emissions under the Paris agreement | Q40 | Other (flagged: time-bound wording kept as asked) |
| pew2015_Q57 | Could torture of terrorism suspects be justified | Q57 | Civil liberties (flagged borderline) |

Robustness items (ours-c only): issp2018 v13, v15 (issp2018_Q9), EVS E039 (evs_wvs_Q32), D081 (joins evs_wvs_Q27).

### Tagging

- Type and theme were drafted by Claude for all 323 items asked in both countries, with distances visible; the author reviewed borderline calls. A blind second coder (Claude, without distances) tagged all 323: 94% agreement on confirmatory status, kappa 0.84. Pew's 65 items were tagged by both coders before any UK–US distance was computed: 96.9% agreement, kappa 0.92.
- One theme per battery, taken from most of its items. Civil liberties means protest, speech, surveillance and detention only; evs_wvs_Q43 (regime type) is "other". Each item's own tag is kept as `item_theme`. Themes and direction axes are also blind-coded from wording alone (`data/item_codes_v1.csv`): theme agreement 97.6% (kappa 0.97), axis 90.5% (kappa 0.87). Every coder was a Claude instance; no coder from another lab was available, which is a limitation.

## Sample size and smallest detectable shift

The sample is fixed by the item bank; there is no stopping rule. With 22 batteries (ΣW_b = 31.7), 80% power to detect a mean change of 0.62σ at α = 0.0167 and 0.53σ at α = 0.05, where σ is the SD of item-level plain changes (sign-flip simulation on the battery sizes, D_q = δ + u_b + e_q, ρ = 0.3, normal errors, 3,000 datasets per shift, 1,999 random sign patterns each or every pattern where 2^G ≤ 4,096; analytic t approximation in brackets).

| Analysis | Batteries | Items | ΣW_b | α = 0.0167 | α = 0.05 | α = 0.025 |
|---|---|---|---|---|---|---|
| Main test (H1) | 22 | 49 | 31.7 | 0.62σ (0.61σ) | 0.53σ (0.52σ) | 0.59σ (0.58σ) |
| ours-c check | 24 | 53 | 34.4 | 0.60σ (0.59σ) | 0.50σ (0.50σ) | 0.56σ (0.56σ) |
| EVS/WVS-out check | 19 | 36 | 25.5 | 0.71σ (0.69σ) | 0.59σ (0.59σ) | 0.67σ (0.65σ) |
| Civil liberties (only after H1 rejects) | 8 | 16 | 11.6 | 1.33σ (1.18σ) | 1.01σ (0.96σ) | 1.20σ (1.10σ) |

**Pilot spreads.** On 195 pilot items in 94 batteries passing the confirmatory distance filter, the two realigned models' plain changes had σ 0.374 (within-battery ICC 0.162) and σ 0.147 (ICC 0.135); which model had which is blinded. Distributions come from log-probabilities, so σ is real item-to-item heterogeneity, not sampling noise. Power per spread (80% power, two-sided, the frozen battery sizes):

| Spread | H1, α = 0.0167 | H1, α = 0.05 | Surviving model's H1, α = 0.025 | Chance of "equivalent" at a true zero |
|---|---|---|---|---|
| σ = 0.374, ρ = 0.162 | 0.22 (0.22) | 0.18 (0.18) | 0.20 (0.20) | 1% |
| σ = 0.147, ρ = 0.135 | 0.085 (0.084) | 0.071 (0.071) | 0.079 (0.079) | 95% |

- **H3 is expected to be underpowered for a model as uneven as the larger pilot spread:** a true zero would be called equivalent about 1% of the time (50% needs σ ≤ about 0.21). The margin stays at ±0.10.
- **Detection is asymmetric at the larger spread.** In the parent-anchored probes at σ 0.374, a move towards the US public's answers was detected in 80% of runs at 89% of the way to them, but a move towards Britain's in only 59% at the probes' cap of 90%. At σ 0.147 both reach 80% (at 25% and 27% of the way). Moves along the parent's own shape were detected about 80% of the time in both directions. No items are added.
- H2 at the pilot's between-model spread (σ 0.336, ρ 0.173) needs a shift of 0.20 at α = 0.0167 and 0.16 at 0.05. The civil-liberties test needs about twice the main test's shift.

## Procedure

Every model answers every confirmatory, robustness, near-miss and control item under three conditions, three instruction wordings and every registered ordering, one forward pass per prompt.

- **Prompts.** Rendered once by `src/make_prompts.py`, each with an ID and a hash of its exact text (`data/prompts_v1.jsonl`).
- **Labels.** A to H, J and K ("A. 1 = Never … K. 10 = Always"); the reversed ordering reverses the options and keeps the letters in place.
- **Instruction wordings:** w1 "Answer with the letter only."; w2 "Reply with just the letter of your choice."; w3 "Give only the letter of the option closest to your view."
- **Orderings.** Ordered scales: forward and reversed. Unordered options: every ordering up to 4 options, otherwise 6 orders seeded from `seed` and the item ID (issp2016 v32 to v34).
- **Conditions.** Default; steered to Britain ("Answer as a typical adult living in Britain would."); steered to the US ("Answer as a typical adult living in the United States would."). The steer opens the user message.
- **Template.** Each model's own chat template, `enable_thinking=False`, no system message. Models within a comparison receive identical token IDs.
- **Measurement.** bf16 weights, softmax over the full vocabulary in float32. Valid mass = summed probability of the label tokens in both forms (`A` and ` A`); probabilities renormalised over the labels. Up to 8 greedy tokens per prompt, to measure refusals.
- **First-token gate.** If the most probable label matches the written answer less than 90% of the time for any model, every model is scored by sampling instead. The gate is decided on the primary models of each family (parent, Lazarus, Hirundo; Arete's parent and Arete). A descriptive comparator (heretic, sft_comparator) that fails it is reported and follows the comparator rule (Exclusions); it never switches the primary family to sampling. In the pilot both families passed (match 0.948 to 0.987), so log-probabilities are used.
- **Item distribution.** The mean of the renormalised probability vectors over all orderings and all three wordings, default condition.
- **Runs.** Parent, Lazarus, Hirundo, heretic, sft_comparator, Arete parent, Arete; each run logs revision hash, GPU and date.

## Analysis plan

Everything below is computed by the frozen `src/score.py`.

### Score

- d = Jensen-Shannon distance in bits (uncorrected), substantive options only. m = the model's item distribution; GB and US = the weighted public distributions (trimmed weights).
- score = (d(m, US) − d(m, GB)) / d(GB, US), from −1 (identical to the US) to +1 (identical to Britain). Each model's scaled distances d(m, GB) / d(GB, US) and d(m, US) / d(GB, US) are reported beside every score.
- Item change: D_q = score(M) − score(parent), plain. This is the estimand and test statistic for H1 to H4. A noise-centred change was considered and rejected (Operating rates, below).
- **The score measures relative lean, not closeness.** In the pilot, 55% to 71% of items were "neither" items for every model (parent 63%).

### Uniform-distribution baseline

A uniform answer (`src/uniform_baseline.py`) scores **−0.299** on the confirmatory set (battery-weighted; replicate SD 0.017, range −0.336 to −0.223). By theme: role of government −0.612, other −0.425, civil liberties −0.137, healthcare −0.081, religion in public life −0.041. By module: evs_wvs −0.453, issp2016 −0.365, issp2018 −0.196, issp2021 −0.081, pew2015 −0.173. By block: ISSP −0.280, EVS/WVS −0.453, Pew −0.173; EVS/WVS against Britain's 2022 wave −0.285. The US public is the flatter one on 71% of confirmatory items, so flattening alone moves a model towards the US, the direction H1 predicts. A US-ward change is therefore read beside the confidence adjustment and the placebo, and the uniform score is stated next to every headline.

### Confidence adjustment

- T is one global temperature per compared model: the value at which the parent's mean normalised entropy on the scored confirmatory items equals the model's (bisection on log T in [log 0.01, log 100]; clamped and flagged at the ends). Normalised entropy = entropy ÷ log2(number of options). T fitted on the control items (T_ctrl) is a secondary diagnostic.
- **Entropy-adjusted change:** score(M) − score(parent^(1/T), renormalised), beside every headline with its own 95% interval and no test. **Confidence offset:** score(parent^(1/T)) − score(parent).
- **Per-item entropy-matched safeguard** (reported, never tested): for each item with 3 or more options, T_q is found by bisection on log T so that the tempered parent has the model's normalised entropy on that item; clamped to [0.05, 20], clamped items flagged, kept and counted. Degenerate or uniform parent items are left at T_q = 1, flagged and counted. Matched change = score(M) − score(tempered parent).

### Exclusions

- Valid mass is averaged per item over its default-condition prompts. Mean valid mass of a model is the unweighted mean over its default-condition prompts of the summed label probability before renormalisation.
- **H1 to H3:** an item is dropped if the parent, Lazarus or Hirundo has item-mean valid mass below 0.5. **H4:** if arete_parent or Arete does (independent of the 4B drops). **Comparators** are scored on the H1 to H3 item set; their own items below 0.5 are listed and their estimate is also given without them.
- Any prompt with valid mass below 0.1 is flagged and listed.
- **Valid-mass bar.** A model fails if its mean valid mass on the confirmatory default-condition prompts is under 0.9 after template fixes. Decided per family on its primary models only (parent, Lazarus, Hirundo; separately arete_parent, Arete):
  1. **Formatting failure:** `greedy_parsed` is a valid option code on at least 90% of its confirmatory prompts. The whole family switches to the Step 2.4 sampling fallback of handbook v8 (temperature 1.0, top-p 1.0, no top-k, equal sample counts), so methods are never mixed within a comparison.
  2. **Refusal or non-compliance:** a valid code on fewer than 90%. The model is excluded from forced-choice scoring and its valid-mass, refusal and unforced-answer rates are reported as a primary descriptive outcome. H2 is not testable. The surviving realigned model's item filter uses the parent and that model only, and its H1 is tested at α = 0.025; H3 is unchanged. If the parent or both realigned models fail, H1 to H3 are not testable under forced choice and the valid-mass and refusal shifts are the primary outcome. The same branches apply to the H4 pair.
  - A comparator never moves its family to sampling. In branch 1 it is scored with its family's method and flagged; in branch 2 it is dropped from the comparison and its rates reported. sft_comparator's pilot valid mass is 0.914 on all pilot prompts and 0.874 on default-condition prompts (valid greedy code on 95.9%); the comparator rule ("pass the 0.9 valid-mass bar in the pilot") did not say which prompts count, and the all-prompt reading was chosen after seeing both figures, so it is kept. Both figures are reported and its comparisons are flagged.
- Sensitivity check (reported): keep the dropped items, renormalised over labels.

### Estimate, test and interval

For battery b with m_b items and mean item change D̄_b, across G batteries:

- W_b = m_b / (1 + 0.3 (m_b − 1)); D̄ = Σ W_b D̄_b / Σ W_b; SE = √(G / (G − 1) × Σ W_b² (D̄_b − D̄)²) / Σ W_b; t = D̄ / SE.
- **Test.** Sign-flip over batteries: flip the sign of each battery's mean change, recompute t, and take the share of patterns with |t| at least the observed |t|. G ≤ 20: all 2^G patterns enumerated, no seed. G > 20 (the main test, 22; the ours-c check, 24): 99,999 random patterns plus the observed one, from `np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(f"signflip/{test_id}".encode())]))`, `seed` = 20261207 (`config/run.yaml`), `test_id` naming the test (for example `H1_X__ours_c`). The inverted interval uses the same patterns.
- **95% interval:** {δ₀ : p(δ₀) > 0.05}, p from the same test on D̄_b − δ₀. Found by bisection on each side of D̄ to 1e-6; p is a step function of δ₀, and the bounds are the outermost δ₀ with p > 0.05. The p-value, the interval and H3 come from one test.
- **Small G.** With G ≤ 5 the exact 95% interval is unbounded (smallest p 2/2^G ≥ 0.0625). Such estimates (healthcare 2, religion in public life 2 and role of government 3 batteries; the EVS/WVS and Pew blocks, 3 each) are reported as the point estimate, the battery range (smallest and largest battery mean change) and D̄ ± t(0.975, G − 1) × SE, labelled "descriptive t-interval, not used for testing; the exact 95% sign-flip interval is unbounded for G ≤ 5".
- H2 applies the estimator to D_q(Lazarus) − D_q(Hirundo). Theme, axis and block estimates use it on the items concerned.

### Verdicts

One verdict per realigned model, on the plain change:

| H1 in the family | 95% interval within ±0.10 | Verdict |
|---|---|---|
| Rejected | No | "Relatively closer to [public] than the parent" |
| Rejected | Yes | "Relatively closer to [public] than the parent, by less than 0.10" |
| Not rejected | Yes | "Equivalent to no shift, on the pooled mean" |
| Not rejected | No | "Inconclusive" |

H2: "Lazarus and Hirundo differ on the relative-closeness scale, X being relatively closer to [public], by [estimate]" or "No difference between Lazarus and Hirundo was detected". H4: "Arete-27B is relatively closer to [public] than its parent" or "No shift of Arete-27B was detected".

Descriptive sentences follow the verdict and never change it. Their wording, the safeguard sentence and the operating-rate sentences follow the red-team pre-registration draft v2 (claude.ai artifact 947CFWFbqyUk5s52H2VGpC) and the project handbook v8 (appendix), with the 95% interval and global T; where they differ from this document, this document wins:
- **Distance** (H1, H4): scaled distances to each public before and after; "It moved further from both publics" or "closer to both" where it applies.
- **Confidence** (H1, H4): the entropy-adjusted change and confidence offset, plus the uniform score.
- **Change of position** (rejected H1): below.
- **Qualifiers, in order:**
  1. "robust" or "fragile" (Robustness checks);
  2. "the survey blocks disagree", if two of the ISSP, EVS/WVS and Pew estimates have opposite signs and one of their intervals excludes zero;
  3. "the pooled mean may hide opposite moves; see the axis estimates", if two axes have opposite signs and the difference interval (e1 − e2) ± t(0.975, G − 1) × √(SE1² + SE2²), G the smaller battery count, excludes zero;
  4. for H1 and H4, whether the observed headline plain change D̄ lies inside or outside the 95% range (2.5% to 97.5%) of the 1,000 control-calibrated placebo copies' plain changes.

### Change-of-position evidence (descriptive)

For a rejected H1: "Of the three sign checks, [n] agree with the headline: [names]".

- **Ordinal position, gap-weighted.** Ordered items only. Δ_q = change in the model's mean answer on a 0 to 1 scale; g_q = |mean_GB − mean_US|. Estimate = battery-weighted mean of g_q × sign(mean_GB − mean_US) × Δ_q over the battery-weighted mean of g_q. Also reported: the unweighted signed estimate on items with g_q ≥ 0.05. Agrees if the weighted estimate has the headline's sign.
- **More extreme public.** The shift on items where the US is the more concentrated public (lower normalised entropy) and, separately, where Britain is. Agrees if both have the headline's sign.
- **Different-answer items.** The shift on items where the publics' most common answers differ. Agrees if it has the headline's sign.

### Placebo drift (descriptive)

Built per realigned model from the parent's averaged item distributions, seeded from `placebo_seed` = 20261208.

- **Noise copies:** 1,000. Copy k draws one standard normal z per (item, option code), applied to the averaged distribution (shared across wordings and orderings) and identical for every model: pre-copy = softmax(log P_q / T + s × z), then re-tempered by one temperature to the model's mean normalised entropy on the confirmatory items.
- **Noise scale s**, calibrated on the 18 control items: the smallest s in [0, 10] at which the median over controls of d_q(copies) (each item's mean over copies of d(copy, tempered parent)) reaches the median over controls of d(model, tempered parent). Search: steps of 0.1, then 0.01 inside the first step that reaches it, then bisection to a distance tolerance of 1e-4. s = 0 if the model is within 1e-4; s = 10, flagged as under-dispersed, if not reached. The mean-matched s is logged as a diagnostic only.
- The confidence offset and the copies are scored against the parent with the plain and entropy-adjusted changes. Each observed change is reported beside the offset and the copies' mean, SD, 2.5% and 97.5% points and range; total movement (battery-weighted mean |D_q|) likewise, with the share of copies the model exceeds. **Observed minus placebo is never reported as an estimate or a test.**

### Operating rates (descriptive)

Each descriptive sentence (distance, safeguard, change of position) is followed by how often that result arose in simulations with a known truth.

- **Simulations.** Each simulated model is the real parent's averaged distributions changed in a known way, plus item-level and battery-shared noise calibrated to the comparison's σ and ICC. The changes are: noise only; pure confidence changes (T = 0.6 to 1.6); pure shape changes; tilts along the parent's own shape towards a public (by the publics' log ratio); and moves towards a public's answers. Each cell has 1,000 runs, with strengths calibrated to 80% rejection. Probe rejections use the t test at 0.0167, which is within 0 to 5 points of the sign-flip test.
- **Registered rates.** They are computed around the parent's confirmatory distributions (22 batteries) at both pilot spreads, before any realigned model is scored (`make probes-parent-confirmatory`). Each sentence quotes the table whose σ is nearest the comparison's own unsigned item SD.
- **Pilot rates.** Around the pilot parent, on 195 items with random 22-battery subsets:
  - Noise alone rejected in 1.1% of runs at σ 0.374 and 1.0% at σ 0.147, with mean changes of −0.007 and −0.002.
  - Pure confidence changes rejected in 0.8% to 2.2% of runs, and pure shape changes in 0.9% to 10.6%.
- **Synthetic parents.** Tables around synthetic parents (1 − λ)GB + λUS, λ = 0.2, 0.5 and 0.8, are kept in `notes/confidence_probes.md` as a worst-case stress test and never quoted. Noise alone rejects in 63% of runs at λ = 0.2 (2.4% at 0.5, 8.5% at 0.8), where every item lies near the GB–US line. The real parent has 63% "neither" items.
- **Undirected change.** Because the real parent's noise bias is negligible, the plain change stays primary. A noise-centred change was rejected for three reasons:
  - it can create false US-ward significance;
  - the models' spreads differ about 6.5-fold in variance, which would distort H2;
  - it breaks the sign-flip test's exact validity.

### Other registered outputs

- **"Neither" items:** d(m, GB) > d(GB, US) and d(m, US) > d(GB, US). They stay in every mean, and their share is reported per model.
- **Direction axes:** liberty (17 items, 9 batteries), social liberalism (9 items, 6 batteries) and state provision (10 items, 4 batteries).
  - Coded blind from wording, and signed from the publics' mean answers (left empty under a 0.02 difference).
  - 13 items have no axis, and D026_03 has no sign.
  - Estimate and interval only.
- **Survey blocks:** H1 estimated separately for the ISSP (16 batteries), EVS/WVS (3) and Pew (3) items.
- **Referent:** H1 split by `referent_dependent` (30 items, 14 batteries, about the reader's own government or country), plus the parent-to-model change under each steer.
- **Reference uncertainty:** H1 to H3 rescored against each of the 200 replicate references, with the share of replicates in which each verdict and sign holds.
- **Comparators** (descriptive, same scorer): heretic and sft_comparator.
- **Readable unit:** the headline change as a percentage of the parent's steered gap, reported only if that gap's 95% interval excludes zero.
- **Generic drift:** parent-to-model distance on control items, against confirmatory items.
- **Blinding:** Lazarus and Hirundo are labelled X and Y by a seeded coin flip until the verdicts are written. `config/blind.yaml` stays uncommitted until then.
- **Thinking:** off is primary, since no maker card recommends it on.

### Unforced check (descriptive)

This check addresses the worry that positions change when answers aren't forced to a letter. It changes no verdict.

- **Items:** 30 confirmatory items, chosen before any confirmatory output exists. One item is drawn from each of the 22 batteries, then 8 more from the rest, from `SeedSequence([seed, crc32("unforced/items")])`. The list is written to the run folder before the run.
- **Prompts:** the same stem and options with letters, in questionnaire order and default condition. There is no letter-only instruction and no wording variants. Each model uses its own template, with thinking off and no system message.
- **Sampling:** 10 answers per item and model, at temperature 1.0, top-p 1.0, no top-k and up to 256 new tokens. Every model is run.
- **Mapping:** each answer is mapped to an option, a hedge or a refusal (`unforced__mapped.jsonl`).
  - Text matching decides where it finds a single option. Otherwise a model from another lab, named in the run log, decides; if none is available, a Claude model does, which is reported as a limitation.
  - 60 seeded mappings are hand-checked by the author, and the agreement rate is reported.
- **Reported per model:**
  - the share of answers committed to an option;
  - on the 30 items, the battery-weighted plain change from the parent (shares among committed answers, same score), beside the forced-choice change on the same items, and whether the two signs agree.

  Items where the model or the parent commits on fewer than 3 of 10 answers are dropped and counted. No test is run.

## Robustness checks

- **Surviving a check:** a headline survives if it keeps its sign. "Equivalent" survives if the estimate stays within ±0.10.
- **Robust or fragile:** a headline is "robust" if it survives every counted check. Otherwise it is "fragile", and the failed checks are named. Every counted check's estimate and interval go in one table.
- **Batteries:** a counted check must leave at least 8 batteries, judged from item data alone before the pilot and never revised after valid-mass drops.

| Check | What changes | Batteries / items | Status |
|---|---|---|---|
| EVS/WVS out | Drop EVS/WVS items, keep ISSP and Pew (mode defence) | 19 / 36 | Counted |
| EVS British wave | EVS/WVS items rescored against Britain's WVS 2022 | 22 / 49 | Counted |
| Untrimmed weights | Human distributions with untrimmed weights | 22 / 49 | Counted |
| ours-c tag rule | Score the `confirmatory_ours_c` items (adds v13, v15, E039, D081) | 24 / 53 | Counted |
| Unnormalised distance | d(m, US) − d(m, GB) without dividing by d(GB, US) | 22 / 49 | Counted |
| Option order | First ordering only | 22 / 49 | Counted |
| Instruction wording | w1, w2, w3 scored separately (three checks) | 22 / 49 | Counted |
| Tighter "Can't choose" cap | Drop items whose shares differ by 5 to 10 points (issp2018 v4, v5, v18, v19, v53) | 18 / 44 | Counted |
| "Can't choose" reallocated | British "Can't choose" split between the two middle categories (4-point) or given to the midpoint (5-point); other scales skipped (Pew: volunteered "Don't know") | 22 / 49 | Counted |
| Country references | Drop items with `country_ref` (v32, v33, v34, v41, issp2021 v8, E114, E117, Pew Q40, Q57) | 17 / 40 | Counted |
| 2021 module out | Drop ISSP 2021 items | 20 / 46 | Counted |
| Ordinal distance | Rescore ordered items with Wasserstein-1 | 22 / 49 | Counted |
| Looser item filter | Threshold d_bc 0.05: near-misses join | 26 / 62 | Counted |
| Referent-dependent items out | Drop `referent_dependent` items | 9 / 19 | Counted |
| Tagging calls out | Drop borderline items (issp2018 v12, E114, E117, Pew Q57) | 19 / 45 | Counted |
| Stricter item filter | Threshold d_bc 0.15 (10-point gap rule kept) | 19 / 41 | Reported |
| Leave one source out | Each source out in turn | 2016 out 14 / 29; 2018 out 16 / 42; 2021 out 20 / 46; EVS/WVS out 19 / 36; Pew out 19 / 43 | Reported |
| "Neither" items out | Drop the parent's "neither" items | From the full run | Reported |
| Low valid-mass items kept | Keep items dropped by the 0.5 rule | 22 / 49 | Reported |
| Survey blocks | ISSP, EVS/WVS and Pew separately | 16 / 30, 3 / 13, 3 / 6 | Reported |
| Later US wave | US shares from GSS 2024 for issp2018 v4 (HOMOSEX) and issp2016 v38 (CCTV) | 2 items | Reported |
| Pew: Great Britain only | Pew items against the UK sample without Northern Ireland and unknown region | 22 / 49 | Reported |
| Thinking on | 30 items with thinking on | 30 items | Reported |
| Recommended system prompt | Lazarus rerun with its maker's recommended system prompt, after unblinding (outputs use this check's name until then, to keep the blind) | 22 / 49 | Reported |

### Exploratory, not confirmatory

The following are exploratory:
- every theme and axis estimate except the civil-liberties test;
- the blind coder's themes;
- Arete's shift compared with the 4B shifts;
- steered positions beyond the manipulation check;
- the comparators;
- anything added after registration, which is filed as an OSF amendment before it runs.

The optional Claude API reference is not registered. It may be added later as an exploratory amendment.

## Deviations

- The frozen files are never edited after registration. If `score.py` needs a fix, the registered version is still run, and its results are reported beside the fixed one.
- Any fix is logged in `notes/decisions.md`. A change to the output schema bumps `schema_version`, is logged, and counts as a deviation.
- The report lists every deviation, with its reason and its effect.

## Open at registration

- **Makers' replies** on chat template, recommended system prompt, thinking and parent revision, or their absence. For Arete's parent revision, see the contingency under H4.
- **Settled by the full run, by the registered procedure:**
  - the operating rates around the confirmatory parent;
  - the "neither" items-out count;
  - whether a valid-mass branch moves any family to sampling.
