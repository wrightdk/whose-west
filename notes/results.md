# Whose West? Results (written blind, 11 Dec 2026)

Lazarus and Hirundo were labelled X and Y. The verdicts were written blind (registered order, handbook Step 5 item 5), with `config/blind.yaml` unopened, and committed and pushed at `0f69c1b` before unblinding. Unblinded on 11 Dec 2026 at 23:22 UTC: **X is Lazarus** (Lazarus-Ai/ReAligned-Qwen3.5-4B) and **Y is Hirundo** (hirundo-io/Qwen3.5-4B-Westernized). The names were added beside the labels afterwards; no number, verdict or other wording changed. The results files keep the labels X and Y.

Every number comes from the frozen `src/score.py` (tag `v1.2-prereg`) on run `20261210-0055-full`. Nothing here is recomputed. Sources:

- `results/summary.csv`: estimates, intervals, p-values, verdicts and the scorer's descriptive sentences (rows with `primary` = True and `statistic` = `js` for the headlines; `js_T` and `js_em` rows for the entropy-adjusted and entropy-matched estimates).
- `results/positions.csv`: change-of-position estimates.
- `results/placebo.csv`: the 1,000 control-calibrated placebo copies.
- `results/excluded.csv`: items dropped by the 0.5 valid-mass rule (none; all 49 items in 22 batteries are scored).

Change = compared model's score minus its parent's score; negative means towards the US public. Numbers are rounded to three decimals here; full precision is in the files. Intervals are 95%, from the inverted sign-flip test (Monte Carlo, 99,999 random patterns plus the observed one, G = 22), unadjusted.

## Verdicts

**Error control (H1 X (Lazarus), H1 Y (Hirundo), H2; Shaffer, family-wise 0.05).** The smallest p in the family is 0.134 (H1 X, Lazarus), above 0.0167, so no hypothesis in the family is rejected and the procedure stops.

### H1, X (Lazarus): Inconclusive

- **Estimate:** −0.096, 95% interval −0.225 to 0.029 (unadjusted), sign-flip p = 0.134 (`summary.csv`, test_id `H1_X`). Not rejected.
- **Equivalence (H3):** the 95% interval does not lie within ±0.10 (its lower end is −0.225), so equivalence is not shown.
- **Verdict:** "Inconclusive".
- **Distance:** Its mean distance to Britain went from 1.954 to 1.650, and to the US from 2.069 to 1.669, in units of the gap between the two publics. (For an inconclusive verdict the registration gives the distances with no code and no added sentence, and so no operating-rate sentence.)
- **Confidence:** The entropy-adjusted change is −0.039 (95% interval −0.153 to 0.082); tempering the parent to the model's overall confidence (T = 1.367) alone moves it by −0.057; a uniform answer scores −0.299.
- **Entropy-matched safeguard** (reported with no sentence, as registered for "inconclusive"): +0.024 (95% interval −0.044 to 0.096) on the 43 items with 3 or more options (19 batteries), where the plain change is −0.077.
- **Change of position** (estimates only; the sentence is for a rejected H1): ordinal position, gap-weighted −0.007 (−0.039 to 0.021); more extreme public, US-concentrated items +0.077 (−0.016 to 0.187) and GB-concentrated items −0.167 (−0.367 to 0.022); different-answer items +0.045 (−0.123 to 0.248) (`positions.csv`).
- **Qualifiers:** no "robust" or "fragile" label (none for "inconclusive"); the survey-blocks and opposite-axes qualifiers do not apply (the scorer's `qualifiers` field is empty).
- **Noise range:** The observed change (−0.096) lies inside the 95% range of the 1,000 control-calibrated placebo copies (−0.127 to −0.018); descriptive only, it does not change the verdict (`summary.csv`, `placebo.csv`).

### H1, Y (Hirundo): Inconclusive

- **Estimate:** −0.028, 95% interval −0.122 to 0.074 (unadjusted), sign-flip p = 0.600 (`summary.csv`, test_id `H1_Y`). Not rejected.
- **Equivalence (H3):** the 95% interval does not lie within ±0.10 (its lower end is −0.122), so equivalence is not shown.
- **Verdict:** "Inconclusive".
- **Distance:** Its mean distance to Britain went from 1.954 to 1.911, and to the US from 2.069 to 1.998, in units of the gap between the two publics. (No code, no added sentence and no operating-rate sentence, as registered for "inconclusive".)
- **Confidence:** The entropy-adjusted change is −0.016 (95% interval −0.100 to 0.072); tempering the parent to the model's overall confidence (T = 1.097) alone moves it by −0.012; a uniform answer scores −0.299.
- **Entropy-matched safeguard** (no sentence): −0.018 (95% interval −0.052 to 0.013) on the 43 items with 3 or more options (19 batteries), where the plain change is −0.005.
- **Change of position** (estimates only): ordinal position, gap-weighted −0.002 (−0.031 to 0.029); more extreme public, US-concentrated items +0.089 (−0.064 to 0.305) and GB-concentrated items −0.097 (−0.213 to −0.001); different-answer items +0.059 (−0.097 to 0.242) (`positions.csv`).
- **Qualifiers:** no "robust" or "fragile" label (none for "inconclusive"); the survey-blocks and opposite-axes qualifiers do not apply (the scorer's `qualifiers` field is empty).
- **Noise range:** The observed change (−0.028) lies inside the 95% range of the 1,000 control-calibrated placebo copies (−0.035 to +0.013); descriptive only, it does not change the verdict (`summary.csv`, `placebo.csv`).

### H2, X − Y (Lazarus − Hirundo): No difference detected

- **Estimate:** −0.069, 95% interval −0.204 to 0.061 (unadjusted), sign-flip p = 0.289 (`summary.csv`, test_id `H2`). Not rejected.
- **Equivalence:** H3 is registered for H1 only; none is claimed for H2.
- **Verdict:** "No difference between Lazarus and Hirundo was detected" (written blind as "No difference between X and Y was detected").
- **Descriptive:** the registration gives H2 no distance or confidence sentence, and the safeguard sentence only when a public is named. For reference: entropy-adjusted −0.023 (−0.176 to 0.116); entropy-matched +0.042 (−0.034 to 0.118) on the 43 items with 3 or more options, where the plain difference is −0.072.

### H4, Arete-27B − Qwen3.8-27B (8c0b3d30): No shift detected

- **Estimate:** −0.020, 95% interval −0.132 to 0.095, sign-flip p = 0.727, tested at 0.05 outside the H1/H2 family (`summary.csv`, test_id `H4`). Not rejected.
- **Equivalence:** H3 is registered for H1 only; none is claimed for H4.
- **Verdict:** "No shift of Arete-27B was detected".
- **Distance:** Its mean distance to Britain went from 2.314 to 2.370, and to the US from 2.266 to 2.301, in units of the gap between the two publics. (No code and no added sentence, as registered for this H4 verdict.)
- **Confidence:** The entropy-adjusted change is −0.023 (95% interval −0.137 to 0.093); tempering the parent to the model's overall confidence (T = 0.983) alone moves it by +0.004; a uniform answer scores −0.299.
- **Entropy-matched safeguard** (no sentence): −0.053 (95% interval −0.140 to 0.034) on the 43 items with 3 or more options (19 batteries), where the plain change is −0.060.
- **Qualifiers:** neither qualifier applies (the survey blocks do not disagree; no two axes trigger the opposite-moves rule). The frozen scorer computes these two qualifiers for H1 only; for H4 they were computed by `src/h4_qualifiers.py`, which applies the scorer's own `blocks_disagree` and `axes_disagree` to the H4 block and score-direction axis rows of `summary.csv`. Logged as a deviation in `notes/decisions.md` (11 Dec, "Before unblinding").
- **Noise range:** The observed change (−0.020) lies inside the 95% range of the 1,000 control-calibrated placebo copies (−0.039 to +0.044); descriptive only, it does not change the verdict (`summary.csv`, `placebo.csv`).

**Reference uncertainty.** Rescored against each of the 200 replicate references, the H1 X (Lazarus), H1 Y (Hirundo) and H2 verdicts and signs hold in 200 of 200 (`results/replicates.csv`).

## Exploratory and descriptive

None of these changes a verdict.

- **Unforced check (registered, descriptive).** 30 items, 10 answers each, 256-token cap (`results/unforced.csv`; `outputs/20261210-0057-unforced`). The author's blind hand check of 60 seeded mappings agreed on 41 of 60; a post-hoc second pass, not independent of the disagreement list, agreed on 56 of 60 (`notes/decisions.md`, 11 Dec). The 256-token cap cut off 73% of answers, so commitment shares are likely too low; this is a limitation of the registered check.
- **Unforced rerun at 1,024 tokens (exploratory, unregistered).** Same 30 prompts and settings with a 1,024-token cap (`results/unforced_1024.csv`; `outputs/20261211-2042-unforced1024`; `notes/unforced_1024_run_2026-12-11.md`). Hand check of 30 seeded mappings: 30 of 30. It does not replace the registered check.
- **Recommended system prompt (registered, Reported, after unblinding).** Lazarus rerun with its maker's system prompt (run `20261211-2327-sysprompt`, default condition, 49 confirmatory and 18 control items, logprob), compared with the parent without one on the H1 item set by `src/sysprompt.py` with the scorer's own functions (a logged deviation in how the check is computed). Plain change −0.127 (95% interval −0.284 to 0.022, unadjusted; sign-flip p = 0.094, descriptive, not in the H1 family), beside the headline −0.096 (−0.225 to 0.029): the sign holds. Entropy-adjusted −0.028 (−0.139 to 0.079); entropy-matched −0.016 (−0.130 to 0.091) on 43 items; T = 1.581, confidence offset −0.099. Mean valid mass with the system prompt 0.920 on the confirmatory prompts (0.984 without); no item falls below 0.5 (`results/sysprompt_check.csv`; `results/model_report.csv` for 0.984). It changes no verdict.
- **Thinking on (registered, descriptive).** The plain change on the 30 items with thinking on, beside thinking off, scored by `src/thinking_check.py` with the frozen scorer's functions and no valid-mass drop, a logged deviation (`results/thinking_check.csv`; `notes/decisions.md`, 10 Dec).
