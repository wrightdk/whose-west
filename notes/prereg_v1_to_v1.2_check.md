# Pre-registration v1 → v1.1 → v1.2: what was kept, cut and added

v1 is the version at tag `v1-prereg`, 10,387 words. v1.1 is at tag `v1.1-prereg`, about 6,600 words. v1.1 shortens the document and changes no rule. I checked it twice:

- **Token check.** A script listed every number, item code, variable, file name and quoted phrase that appears in v1 but not in v1.1. I reviewed all 112 by hand. Each one is either restored in v1.1 or listed under "Cut" below.
- **Rule check.** The table below goes through v1's sections one at a time.

## Rule-by-rule

| v1 section | Rule or number | In v1.1 |
|---|---|---|
| Study summary | Questions, design, battery units, human data, timing before any confirmatory item | Yes |
| Models | Seven repos with revisions; sft_comparator pilot valid mass 0.914 / 0.874 | Yes |
| H1 | Battery-weighted mean change, two-sided, expected US, plain change | Yes |
| H2 | Difference of item changes, same estimator | Yes |
| H1/H2 family | Shaffer: 0.0167, then 0.05, family-wise 0.05; intervals labelled unadjusted | Yes |
| H3 | 95% interval within ±0.10, TOST 0.025 per model, margin = 1/20 of span | Yes ("entirely within") |
| H4 | Two-sided 0.05, outside family; 8c0b3d30 and the Nous contingency | Yes, verbatim |
| Theme test | ≥ 8 batteries and H1 rejected; civil liberties only (8 batteries, 16 items); 2^8 exact; α 0.025 (Holm); smallest p 0.0078; H2/H4 open none | Yes |
| Survey data table | All five sources: files, versions, DOIs, modes, n, weights | Yes, unchanged |
| Human distributions | Cap 5, mean 1, 20 rounds; ZA8783 within strata; CC/DK rules; Kish n; 200 replicates | Yes |
| Data decisions | Pew = UK (NI 2.1%, unknown region 2.8%, d_bc moves ≤ 0.010); EVS/WVS mode contrast and defences; Pew telephone; publication limits; ISSP 2016 weight | Yes (see Cut for the detail removed) |
| Item rules | Battery, Dice 0.9, types (a)–(e), "both" with ours-c check, format beats type, H009–H011 out, pilot-only items, 11 options dropped, letters with I skipped, model wording, stripping (E114–E117 exception), four filters, groups and control rules, never-controls list, option codes by label | Yes |
| Counts | 49/22, 53/24, 4, 13, 18, 285; by module; themes; option counts; unordered items | Yes |
| Confirmatory batteries | All 22 rows | Yes; history notes cut from the theme column |
| Tagging | 323 items; κ 0.84; Pew 96.9%, κ 0.92; theme 97.6%, κ 0.97; axis 90.5%, κ 0.87; all-Claude limitation | Yes |
| Power | ΣW 31.7; the four-row σ table; simulation settings | Yes |
| Pilot power | Per spread: 0.22 / 0.18 / 0.20, 1%; 0.085 / 0.071 / 0.079, 95%; σ ≤ 0.21 for 50%; H3 underpowered | Yes |
| Power asymmetry | 80% vs 59% at σ 0.374; 25% / 27% at σ 0.147; no items added | Yes |
| H2 power and civil-liberties power | 0.20 / 0.16; civil liberties needs about twice the shift | Yes |
| Procedure | Conditions, steer texts, w1–w3, orderings and seeds, template, measurement, valid mass, 8 greedy tokens, gate (90%, primary models, comparator rule, pilot result), item distribution, runs | Yes |
| Score | JS in bits; score formula; scaled distances; plain D_q primary; relative lean | Yes |
| Uniform baseline | −0.299 with replicate SD and range; values by theme, module and block; the 2022-wave value; US flatter on 71% | Yes |
| Confidence | Global T bracket; T_ctrl; entropy-adjusted change; offset; safeguard ([0.05, 20], degenerate or uniform items) | Yes |
| Exclusions | 0.5 item rule per family; comparators; 0.1 prompt flag; the 0.9 bar; branches 1 and 2 (sampling settings, α 0.025 survivor, not-testable cases, H4 pair); comparator handling; mean valid mass defined; sensitivity check | Yes |
| Estimate and test | W_b, D̄, SE, t; sign-flip with exact / Monte Carlo split; seed expression and 20261207; inverted interval to 1e-6; small-G rule and label | Yes |
| Verdicts | Four-row table; H2 and H4 sentences; distance and confidence sentences; four qualifiers in order, including the placebo-range wording | Yes |
| Change of position | Three sign checks with their definitions and agreement rules | Yes |
| Placebo | Seed 20261208; 1,000 copies; draw structure; re-tempering; s search on 18 controls by median; flags; mean-matched s as diagnostic; what is reported; never observed − placebo; total movement | Yes |
| Operating rates | Real-parent anchoring; cells; 80% calibration; t-test note; registered confirmatory rates before scoring; nearest-σ choice; pilot 1.1% / 1.0%; stress test never quoted; noise-centred H1 rejected, with reasons | Yes |
| Other outputs | Neither items; axes (17/9, 9/6, 10/4, 13 without an axis, D026_03); survey blocks; referent (30/14); 200 replicates; comparators; readable unit; generic drift; blinding; thinking | Yes |
| Unforced check | Seeded 22 + 8 items; prompts; 10 samples at T 1.0, top-p 1.0, 256 tokens, all models; mapping order and fallback; 60 hand checks; commitment, sign, < 3 of 10 rule; no test | Yes |
| Robustness | Survival rule; robust/fragile; ≥ 8 batteries fixed before the pilot; all 24 check rows with counts and Counted/Reported status | Yes (the "questionnaire phrasing out" row was already marked dropped, so it is cut) |
| Exploratory | Exploratory list; Claude reference not registered, amendment route | Yes |
| Deviations | Frozen files; schema bump; deviation report | Yes |
| Open items | Makers' replies; Arete contingency; three items settled by the full run | Yes |

## Cut (history or derivation, no rule)

- **Earlier drafts.** The 18-row conflicts table, the sources the draft was written from, the marker legend and the "Departures from the handbook" paragraph. All of these are in `notes/decisions.md`.
- **Attributions.** "(Dan, date)" notes and decision timestamps.
- **Superseded figures.** The −0.318 uniform score from before Pew was added, and the earlier power figures for the 19-battery and 16-battery versions.
- **Data detail.**
  - Scotland trimming: 64 and 31 respondents capped, Kish n 736 / 698, maximum weight 9.96.
  - The "Don't know" medians 0.000 / 0.007 and the largest Pew "Don't know" gap of 0.042.
- **Probe detail.** The pilot noise-only 2.5% to 97.5% ranges, the λ = 0.5 and 0.8 stress rates (2.4%, 8.5%), the 17% within half a gap, and the example operating-rate sentence. All are in `notes/confidence_probes.md`.
- **Derived numbers.** The smallest detectable shift as 11% of the span and 2.2 × the margin.
- **Item examples.** Q31C and Q44 as example near-misses, the "Mentioned / Not mentioned" label, and the "will meet in December in Paris" quote.
- **Smoke-test notes.** "Checked on Hugging Face 7 Dec" and the token-ID check of the smoke test.

## Added (wording only, no new rule)

- **Status line.** Points to the v1.1 tag and to `notes/decisions.md`.
- **Stopping rule.** "Collection stops when every model has answered every prompt once." This restates v1's "no stopping rule".
- **Two-sided tests.** "All tests are two-sided", gathered in one place.
- **H3 wording.** "lies entirely within ±0.10".

## v1.2: what the second reviewer found

An independent reviewer compared v1 with v1.1. It read only those two documents. It found 18 points, and v1.2 resolves all of them. The reviewer then checked v1.2 and confirmed this.

**Restored in v1.2:**
- **Sentence wording.** The pointer to draft v2 and handbook v8 (appendix) for the wording of the descriptive, safeguard and operating-rate sentences. It now gives draft v2's location and says that this document wins where the two differ.
- **Step 2.4.** The Step 2.4 fallback reference.
- **First-token gate.** v1's wording: the gate is decided per family, and a comparator follows the Exclusions rule.
- **Noise-range qualifier.** Says again that it compares plain changes.
- **Interval bounds.** The interval is the outermost δ₀ with p > 0.05.
- **Small-G label.** The full label, with the battery range defined.
- **Wording rules.** Pew's "the US" exception; issp2018 v4 made standalone.
- **ZA8783 cap.** Capped per stratum.
- **Stress test.** The λ grid for the stress test.
- **Blinding.** The blinding note for the system-prompt rerun.
- **Unforced mapping.** The mapping model is named in the run log; the hand check is done by the author.
- **Logging.** Requirements to log every change.
- **Outcome-informed disclosures.** The sft_comparator bar reading, and the post-pilot decisions.
- **H2 question.** The separate H2 question.
- **Makers' replies.** "Or their absence".

**Removed.**
- "Collection stops…", which clashed with the sampling fallback and the unforced check.
- "All tests are two-sided".

**Added.** A GlobalOpinionQA qualifier on Timing. The check showed models 20 items. All were below word-set Dice 0.5 against the bank, though some overlap in topic.

**Kept as in v1.1.** The ordinal Δ_q is the raw change in mean answer, which matches `score.py`.
