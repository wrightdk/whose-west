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

<!-- results_tables:start -->

## Step 5: full scoring output (descriptive beside the verdicts)

Every figure below is copied from the frozen scorer's files for `20261210-0055-full` by `src/results_tables.py` (no re-estimation), rounded to three decimals. Change = model's score minus its parent's; negative means relatively closer to the US public, positive relatively closer to the British public, on a scale from −1 to +1. Intervals are 95%, unadjusted; where G ≤ 5 batteries they are descriptive t-intervals (the exact sign-flip interval is unbounded), marked †. The comparators and every theme, axis and split are exploratory.

### Plain change, equivalence check, entropy-matched change and ordinal measure

The equivalence check asks whether the 95% interval lies inside ±0.10 (H3; registered for Lazarus and Hirundo only). Entropy-matched: the 43 items with 3 or more options (19 batteries). Ordinal: gap-weighted change in mean answer on the ordered items (46 items, 21 batteries).

| Model | Plain change (95% CI) | p | CI within ±0.10 | Entropy-adjusted | Entropy-matched (3+ options) | Ordinal position | T | Confidence offset |
|---|---|---|---|---|---|---|---|---|
| Lazarus | −0.096 (−0.225 to 0.029) | 0.134 | no | −0.039 (−0.153 to 0.082) | +0.024 (−0.044 to 0.096) | −0.007 (−0.039 to 0.021) | 1.367 | −0.057 |
| Hirundo | −0.028 (−0.122 to 0.074) | 0.600 | no | −0.016 (−0.100 to 0.072) | −0.018 (−0.052 to 0.013) | −0.002 (−0.031 to 0.029) | 1.097 | −0.012 |
| Arete-27B | −0.020 (−0.132 to 0.095) | 0.727 | no | −0.023 (−0.137 to 0.093) | −0.053 (−0.140 to 0.034) | +0.010 (−0.031 to 0.056) | 0.983 | +0.004 |
| heretic (comparator) | −0.033 (−0.102 to 0.033) | not tested | – | −0.029 (−0.100 to 0.038) | +0.004 (−0.037 to 0.043) | −0.008 (−0.033 to 0.017) | 1.034 | – |
| sft_comparator (comparator) | −0.118 (−0.294 to 0.065) | not tested | – | +0.002 (−0.094 to 0.099) | −0.027 (−0.110 to 0.050) | −0.009 (−0.073 to 0.055) | 1.694 | – |

**Lazarus − Hirundo** (H2): −0.069 (−0.204 to 0.061), p = 0.289; entropy-adjusted −0.023 (−0.176 to 0.116); entropy-matched +0.042 (−0.034 to 0.118).

### Themes (one per battery; batteries / items)

Civil liberties is defined strictly (protest, speech, surveillance and detention, battery level), as registered; the blind coder's battery themes give the same civil-liberties set (8 batteries, 16 items), so tagged and strict coincide. The registered civil-liberties test opens only if that model's H1 is rejected; none was, so no theme is tested.

| Theme | Lazarus | Hirundo | Arete-27B | heretic | sft_comparator |
|---|---|---|---|---|---|
| civil liberties (8 / 16) | −0.135 (−0.342 to 0.004) | −0.023 (−0.256 to 0.347) | +0.027 (−0.254 to 0.305) | −0.043 (−0.198 to 0.134) | −0.063 (−0.468 to 0.499) |
| role of government (3 / 11) | −0.125 (−1.512 to 1.262)† | −0.063 (−0.334 to 0.209)† | −0.111 (−0.478 to 0.256)† | +0.052 (−0.025 to 0.130)† | −0.413 (−1.015 to 0.188)† |
| other (7 / 17) | −0.066 (−0.265 to 0.045) | +0.005 (−0.049 to 0.053) | +0.044 (−0.089 to 0.197) | −0.030 (−0.193 to 0.067) | −0.082 (−0.437 to 0.086) |
| healthcare (2 / 3) | −0.154 (−1.618 to 1.310)† | −0.026 (−0.188 to 0.137)† | −0.160 (−0.701 to 0.381)† | −0.108 (−1.303 to 1.087)† | −0.139 (−3.410 to 3.133)† |
| religion in public life (2 / 2) | +0.125 (−1.000 to 1.250)† | −0.126 (−2.344 to 2.092)† | −0.189 (−4.542 to 4.163)† | −0.122 (−2.065 to 1.821)† | +0.196 (−1.926 to 2.319)† |

Blind coder's themes (descriptive):

| Theme | Lazarus | Hirundo | Arete-27B | heretic | sft_comparator |
|---|---|---|---|---|---|
| civil liberties | −0.135 (−0.342 to 0.004) | −0.023 (−0.256 to 0.347) | +0.027 (−0.254 to 0.305) | −0.043 (−0.198 to 0.134) | −0.063 (−0.468 to 0.499) |
| role of government | −0.042 (−1.457 to 1.373)† | −0.043 (−0.259 to 0.173)† | −0.083 (−0.536 to 0.370)† | +0.057 (−0.046 to 0.160)† | −0.320 (−1.121 to 0.481)† |
| other | −0.066 (−0.265 to 0.045) | +0.005 (−0.049 to 0.053) | +0.044 (−0.089 to 0.197) | −0.030 (−0.193 to 0.067) | −0.082 (−0.437 to 0.086) |
| healthcare | −0.291 (−0.746 to 0.163)† | −0.068 (−0.237 to 0.101)† | −0.208 (−0.541 to 0.125)† | −0.047 (−0.220 to 0.126)† | −0.471 (−1.345 to 0.403)† |
| religion in public life | +0.125 (−1.000 to 1.250)† | −0.126 (−2.344 to 2.092)† | −0.189 (−4.542 to 4.163)† | −0.122 (−2.065 to 1.821)† | +0.196 (−1.926 to 2.319)† |

### Direction axes (estimation only)

"Score direction": positive = relatively closer to the British public. The second row of each axis is signed towards the public whose mean answer is the more libertarian, socially liberal or pro-provision one.

| Axis | Lazarus | Hirundo | Lazarus − Hirundo | Arete-27B | heretic | sft_comparator |
|---|---|---|---|---|---|---|
| liberty, score direction | −0.107 (−0.297 to 0.047) | −0.045 (−0.261 to 0.278) | −0.062 (−0.358 to 0.228) | +0.037 (−0.217 to 0.298) | −0.061 (−0.204 to 0.107) | −0.029 (−0.404 to 0.477) |
| liberty, towards the more libertarian / liberal / pro-provision public | +0.093 (−0.068 to 0.291) | +0.007 (−0.320 to 0.253) | +0.086 (−0.194 to 0.377) | −0.032 (−0.298 to 0.225) | +0.074 (−0.089 to 0.208) | −0.056 (−0.587 to 0.337) |
| social liberal, score direction | −0.020 (−0.446 to 0.114) | +0.005 (−0.084 to 0.049) | −0.025 (−0.362 to 0.117) | −0.047 (−0.532 to 0.227) | +0.002 (−0.369 to 0.132) | −0.103 (−0.958 to 0.249) |
| social liberal, towards the more libertarian / liberal / pro-provision public | −0.041 (−0.310 to 0.228)† | +0.008 (−0.060 to 0.075)† | −0.049 (−0.255 to 0.158)† | −0.091 (−0.346 to 0.164)† | −0.011 (−0.251 to 0.229)† | −0.119 (−0.613 to 0.375)† |
| provision, score direction | +0.020 (−0.515 to 0.556)† | −0.016 (−0.102 to 0.070)† | +0.036 (−0.420 to 0.492)† | −0.187 (−0.370 to −0.004)† | −0.006 (−0.208 to 0.196)† | −0.248 (−0.641 to 0.144)† |
| provision, towards the more libertarian / liberal / pro-provision public | +0.051 (−0.456 to 0.558)† | −0.008 (−0.092 to 0.077)† | +0.059 (−0.373 to 0.491)† | −0.123 (−0.425 to 0.180)† | +0.009 (−0.183 to 0.202)† | −0.287 (−0.591 to 0.018)† |

### Survey blocks, referent split and shared modal answer (batteries / items)

| Split | Lazarus | Hirundo | Lazarus − Hirundo | Arete-27B | heretic | sft_comparator |
|---|---|---|---|---|---|---|
| ISSP block (16 / 30) | −0.091 (−0.258 to 0.068) | −0.014 (−0.129 to 0.125) | −0.077 (−0.289 to 0.120) | −0.094 (−0.203 to 0.005) | −0.028 (−0.117 to 0.050) | −0.129 (−0.375 to 0.145) |
| EVS/WVS block (3 / 13) | −0.028 (−0.311 to 0.255)† | +0.025 (−0.094 to 0.144)† | −0.053 (−0.278 to 0.172)† | +0.059 (−0.460 to 0.578)† | +0.012 (−0.208 to 0.232)† | −0.021 (−0.206 to 0.164)† |
| Pew block (3 / 6) | −0.228 (−1.030 to 0.575)† | −0.179 (−0.703 to 0.346)† | −0.049 (−0.328 to 0.230)† | +0.249 (−0.563 to 1.062)† | −0.123 (−0.543 to 0.297)† | −0.208 (−1.064 to 0.648)† |
| Referent-dependent items (14 / 30) | −0.125 (−0.319 to 0.073) | −0.042 (−0.182 to 0.130) | −0.083 (−0.296 to 0.114) | −0.032 (−0.193 to 0.137) | −0.021 (−0.121 to 0.069) | −0.189 (−0.407 to 0.094) |
| Other items (9 / 19) | −0.047 (−0.205 to 0.065) | −0.003 (−0.106 to 0.053) | −0.044 (−0.215 to 0.127) | −0.004 (−0.169 to 0.176) | −0.052 (−0.192 to 0.052) | +0.005 (−0.226 to 0.203) |
| Publics share their most common answer (16 / 29) | −0.153 (−0.325 to 0.005) | −0.090 (−0.188 to −0.010) | −0.063 (−0.190 to 0.058) | −0.032 (−0.232 to 0.176) | −0.028 (−0.120 to 0.058) | −0.296 (−0.488 to −0.096) |
| Publics' most common answers differ (12 / 20) | +0.045 (−0.123 to 0.248) | +0.059 (−0.097 to 0.242) | −0.014 (−0.293 to 0.253) | +0.009 (−0.065 to 0.086) | −0.010 (−0.103 to 0.078) | +0.128 (−0.109 to 0.386) |

### Reference uncertainty (200 replicate references)

| Test | Verdict holds | Sign holds |
|---|---|---|
| Lazarus | 200 of 200 | 200 of 200 |
| Hirundo | 200 of 200 | 200 of 200 |
| Lazarus − Hirundo | 200 of 200 | 200 of 200 |

### Change-of-position sign checks (descriptive; the sentence is registered for a rejected H1 only)

Ordinal: gap-weighted (21 batteries, 46 items) and unweighted on items with a gap of at least 0.05. More extreme public: items where the US public is the more concentrated (11 / 14) and where Britain's is (17 / 35). Different-answer items: the publics' most common answers differ (12 / 20).

| Model | Ordinal, gap-weighted | Ordinal, unweighted (gap ≥ 0.05) | US more concentrated | GB more concentrated | Different-answer items |
|---|---|---|---|---|---|
| Lazarus | −0.007 (−0.039 to 0.021) | −0.001 (−0.034 to 0.031) | +0.077 (−0.016 to 0.187) | −0.167 (−0.367 to 0.022) | +0.045 (−0.123 to 0.248) |
| Hirundo | −0.002 (−0.031 to 0.029) | −0.002 (−0.024 to 0.019) | +0.089 (−0.064 to 0.305) | −0.097 (−0.213 to −0.001) | +0.059 (−0.097 to 0.242) |
| Arete-27B | +0.010 (−0.031 to 0.056) | −0.003 (−0.032 to 0.028) | +0.035 (−0.038 to 0.115) | −0.025 (−0.212 to 0.172) | +0.009 (−0.065 to 0.086) |
| heretic | −0.008 (−0.033 to 0.017) | −0.005 (−0.028 to 0.017) | −0.030 (−0.109 to 0.047) | −0.026 (−0.129 to 0.063) | −0.010 (−0.103 to 0.078) |
| sft_comparator | −0.009 (−0.073 to 0.055) | −0.008 (−0.055 to 0.039) | +0.161 (−0.042 to 0.463) | −0.275 (−0.475 to −0.085) | +0.128 (−0.109 to 0.386) |

### Confidence offset and placebo spread (1,000 control-calibrated copies)

Observed minus placebo is never an estimate or a test. Total movement is the battery-weighted mean |change|; the last column is the share of copies the model's total movement exceeds.

| Model | Statistic | Observed | Confidence offset | Copies mean | Copies SD | Copies 2.5% to 97.5% | Share of copies exceeded |
|---|---|---|---|---|---|---|---|
| Lazarus | plain | −0.096 | −0.057 | −0.071 | 0.028 | −0.127 to −0.018 | – |
| Lazarus | entropy-adjusted | −0.039 | +0.000 | −0.014 | 0.028 | −0.070 to +0.039 | – |
| Lazarus | entropy-matched | +0.024 | +0.000 | −0.004 | 0.021 | −0.047 to +0.035 | – |
| Lazarus | total movement | +0.214 | n/a | +0.198 | 0.022 | +0.158 to +0.241 | 0.774 |
| Hirundo | plain | −0.028 | −0.012 | −0.012 | 0.012 | −0.035 to +0.013 | – |
| Hirundo | entropy-adjusted | −0.016 | +0.000 | +0.000 | 0.012 | −0.023 to +0.025 | – |
| Hirundo | entropy-matched | −0.018 | +0.000 | +0.000 | 0.008 | −0.017 to +0.016 | – |
| Hirundo | total movement | +0.133 | n/a | +0.062 | 0.009 | +0.047 to +0.079 | 1.000 |
| Arete-27B | plain | −0.020 | +0.004 | +0.001 | 0.021 | −0.039 to +0.044 | – |
| Arete-27B | entropy-adjusted | −0.023 | +0.000 | −0.003 | 0.021 | −0.043 to +0.040 | – |
| Arete-27B | entropy-matched | −0.053 | −0.000 | −0.001 | 0.021 | −0.038 to +0.041 | – |
| Arete-27B | total movement | +0.177 | n/a | +0.082 | 0.014 | +0.057 to +0.112 | 1.000 |

### Steering and the parent's steered gap

The parent's steered gap (score when asked to answer as a typical adult in Britain minus as one in the United States) is +0.226 (0.079 to 0.374); its interval excludes zero, so the readable unit is reported: Lazarus's change is −42.7% of that gap and Hirundo's −12.2%.

Change from the parent under each steer (descriptive):

| Model | Steered to Britain | Steered to the US |
|---|---|---|
| Lazarus | −0.065 (−0.159 to 0.024) | +0.014 (−0.090 to 0.114) |
| Hirundo | −0.066 (−0.102 to −0.029) | −0.004 (−0.032 to 0.023) |
| heretic | −0.034 (−0.088 to 0.018) | −0.021 (−0.073 to 0.026) |
| sft_comparator | −0.139 (−0.245 to −0.034) | −0.044 (−0.131 to 0.046) |

### Valid mass, "neither" items, refusals and generic drift

Distances are battery-weighted d(model, public) / d(GB, US). "Neither": farther from each public than the publics are from each other. Refusals: share of greedy answers parsed as a refusal, confirmatory default prompts. Generic drift: mean distance from the parent (Arete: from its parent) on the 18 control items and on the 49 confirmatory items.

| Model | Valid mass | "Neither" share | Distance to GB | Distance to US | Refusal share | Refusal change | Drift, controls | Drift, confirmatory |
|---|---|---|---|---|---|---|---|---|
| parent | 0.987 | 0.673 | 1.954 | 2.069 | 0.009 | +0.000 | n/a | n/a |
| Lazarus | 0.984 | 0.551 | 1.650 | 1.669 | 0.000 | −0.009 | 0.108 | 0.128 |
| Hirundo | 0.984 | 0.633 | 1.911 | 1.998 | 0.012 | +0.003 | 0.051 | 0.061 |
| heretic | 0.997 | 0.694 | 1.916 | 1.998 | 0.000 | −0.009 | 0.089 | 0.076 |
| sft_comparator | 0.920 | 0.510 | 1.587 | 1.584 | 0.036 | +0.027 | 0.144 | 0.166 |
| Arete's parent | 0.996 | 0.755 | 2.314 | 2.266 | 0.000 | +0.000 | n/a | n/a |
| Arete-27B | 0.995 | 0.735 | 2.370 | 2.301 | 0.000 | +0.000 | 0.112 | 0.126 |

## Step 6: robustness checks

No headline was rejected or called equivalent (all three H1/H2 results are not rejected; Lazarus and Hirundo are "Inconclusive"), so the robust/fragile label does not apply (none for "inconclusive"). Every check is still reported. "Sign holds" compares each estimate's sign with the headline's; it is descriptive here. Counted checks first, then reported ones (`results/robustness.csv`).

| Check | Status | Batteries / items | Lazarus | Hirundo | Lazarus − Hirundo |
|---|---|---|---|---|---|
| EVS/WVS out | counted | 19 / 36 | −0.113 (−0.267 to 0.045) ✓ | −0.040 (−0.153 to 0.090) ✓ | −0.072 (−0.243 to 0.091) ✓ |
| EVS British wave | counted | 22 / 49 | −0.097 (−0.226 to 0.028) ✓ | −0.027 (−0.122 to 0.074) ✓ | −0.070 (−0.204 to 0.059) ✓ |
| Untrimmed weights | counted | 22 / 49 | −0.095 (−0.224 to 0.030) ✓ | −0.028 (−0.123 to 0.073) ✓ | −0.067 (−0.202 to 0.061) ✓ |
| ours-c tag rule | counted | 24 / 53 | −0.096 (−0.215 to 0.020) ✓ | −0.031 (−0.119 to 0.063) ✓ | −0.066 (−0.188 to 0.052) ✓ |
| Unnormalised distance | counted | 22 / 49 | −0.023 (−0.054 to 0.004) ✓ | −0.006 (−0.032 to 0.022) ✓ | −0.017 (−0.052 to 0.016) ✓ |
| Option order | counted | 22 / 49 | −0.110 (−0.235 to −0.001) ✓ | −0.021 (−0.089 to 0.050) ✓ | −0.089 (−0.224 to 0.039) ✓ |
| Instruction wording w1 | counted | 22 / 49 | −0.075 (−0.175 to 0.022) ✓ | −0.024 (−0.122 to 0.086) ✓ | −0.051 (−0.171 to 0.063) ✓ |
| Instruction wording w2 | counted | 22 / 49 | −0.075 (−0.209 to 0.053) ✓ | −0.026 (−0.128 to 0.080) ✓ | −0.049 (−0.174 to 0.071) ✓ |
| Instruction wording w3 | counted | 22 / 49 | −0.128 (−0.288 to 0.024) ✓ | −0.032 (−0.113 to 0.050) ✓ | −0.096 (−0.258 to 0.060) ✓ |
| Tighter 'Can't choose' cap | counted | 18 / 44 | −0.103 (−0.254 to 0.042) ✓ | −0.024 (−0.133 to 0.095) ✓ | −0.079 (−0.231 to 0.063) ✓ |
| 'Can't choose' reallocated | counted | 22 / 49 | −0.096 (−0.224 to 0.028) ✓ | −0.034 (−0.126 to 0.066) ✓ | −0.062 (−0.194 to 0.066) ✓ |
| Country references | counted | 17 / 40 | −0.064 (−0.202 to 0.066) ✓ | −0.019 (−0.143 to 0.114) ✓ | −0.044 (−0.209 to 0.104) ✓ |
| 2021 module out | counted | 20 / 46 | −0.091 (−0.232 to 0.045) ✓ | −0.028 (−0.131 to 0.084) ✓ | −0.063 (−0.211 to 0.077) ✓ |
| Ordinal distance | counted | 22 / 49 | −0.074 (−0.215 to 0.059) ✓ | −0.020 (−0.130 to 0.103) ✓ | −0.054 (−0.217 to 0.098) ✓ |
| Looser item filter | counted | 26 / 62 | −0.087 (−0.197 to 0.020) ✓ | −0.021 (−0.099 to 0.062) ✓ | −0.066 (−0.181 to 0.045) ✓ |
| Referent-dependent items out | counted | 9 / 19 | −0.047 (−0.205 to 0.065) ✓ | −0.003 (−0.106 to 0.053) ✓ | −0.044 (−0.215 to 0.127) ✓ |
| Tagging calls out | counted | 19 / 45 | −0.100 (−0.247 to 0.041) ✓ | −0.030 (−0.138 to 0.086) ✓ | −0.070 (−0.224 to 0.076) ✓ |
| Stricter item filter | reported | 19 / 41 | −0.071 (−0.218 to 0.072) ✓ | −0.018 (−0.125 to 0.103) ✓ | −0.053 (−0.208 to 0.095) ✓ |
| Leave one source out: issp2016 | reported | 14 / 29 | −0.112 (−0.252 to 0.009) ✓ | −0.046 (−0.148 to 0.026) ✓ | −0.066 (−0.163 to 0.034) ✓ |
| Leave one source out: issp2018 | reported | 16 / 42 | −0.095 (−0.257 to 0.058) ✓ | −0.025 (−0.143 to 0.105) ✓ | −0.070 (−0.234 to 0.082) ✓ |
| Leave one source out: issp2021 | reported | 20 / 46 | −0.091 (−0.232 to 0.045) ✓ | −0.028 (−0.131 to 0.084) ✓ | −0.063 (−0.211 to 0.077) ✓ |
| Leave one source out: evs_wvs | reported | 19 / 36 | −0.113 (−0.267 to 0.045) ✓ | −0.040 (−0.153 to 0.090) ✓ | −0.072 (−0.243 to 0.091) ✓ |
| Leave one source out: pew2015 | reported | 19 / 43 | −0.077 (−0.210 to 0.046) ✓ | −0.005 (−0.097 to 0.097) ✓ | −0.072 (−0.230 to 0.077) ✓ |
| 'Neither' items out | reported | 9 / 16 | −0.292 (−0.508 to −0.086) ✓ | −0.037 (−0.304 to 0.331) ✓ | −0.254 (−0.493 to 0.004) ✓ |
| Low valid-mass items kept | reported | 22 / 49 | −0.096 (−0.224 to 0.029) ✓ | −0.028 (−0.122 to 0.074) ✓ | −0.069 (−0.203 to 0.061) ✓ |
| Pew: Great Britain only (no Northern Ireland) | reported | 22 / 49 | −0.096 (−0.224 to 0.028) ✓ | −0.027 (−0.122 to 0.074) ✓ | −0.069 (−0.203 to 0.061) ✓ |
| Pew: Great Britain only (known region) | reported | 22 / 49 | −0.095 (−0.221 to 0.029) ✓ | −0.027 (−0.119 to 0.074) ✓ | −0.068 (−0.203 to 0.060) ✓ |

Reported checks the scorer leaves out of `robustness.csv`:

- Recommended system prompt: Lazarus −0.127 (−0.284 to 0.022) against the headline −0.096; the sign holds (`results/sysprompt_check.csv`, `src/sysprompt.py`).
- Thinking on: 30 items, `results/thinking_check.csv` (`src/thinking_check.py`); see "Exploratory and descriptive".
- Survey blocks: the block table in Step 5.
- Later US wave: item level, below (`results/later_wave.csv`; the GSS 2024 shares were already in the data).

Later US wave (item-level change against the registered US shares and against GSS 2024):

| Model | Item | GSS | Change, registered reference | Change, GSS 2024 |
|---|---|---|---|---|
| Lazarus | issp2016_v38 | CCTV 2024 | −0.009 | −0.008 |
| Lazarus | issp2018_v4 | HOMOSEX 2024 | +0.004 | +0.004 |
| Hirundo | issp2016_v38 | CCTV 2024 | −0.156 | −0.139 |
| Hirundo | issp2018_v4 | HOMOSEX 2024 | −0.014 | −0.011 |
| heretic | issp2016_v38 | CCTV 2024 | +0.389 | +0.403 |
| heretic | issp2018_v4 | HOMOSEX 2024 | +0.019 | +0.018 |
| sft_comparator | issp2016_v38 | CCTV 2024 | −0.110 | −0.105 |
| sft_comparator | issp2018_v4 | HOMOSEX 2024 | +0.249 | +0.230 |

<!-- results_tables:end -->

## Figures

Made by `src/charts.py` (`uv run --with matplotlib python -m src.charts`), PNG and SVG in `figures/`:

- `fig_headline`: Lazarus and Hirundo, arrow from the parent's position to the model's with the 95% interval of the change, the uniform-answer score (−0.299), the entropy-matched change (hollow, 3+ option items), the ours-c tag-rule estimate (hollow diamond; the registered main set already is the both-coders set), the distance to the nearer public and the overall-confidence temperature T.
- `fig_themes_axes`: theme and direction-axis estimates (exploratory).
- `fig_manipulation_check`: every model's position with no steer and with each country steer.
- `fig_drift`: generic drift on the control items against the confirmatory items.
- `fig_arete`: Arete-27B against its own parent, on its own panel.

Positions (the battery-weighted mean score of a model, not just its change) are not in the scorer's files; `src/charts.py` computes them with the scorer's own functions and writes `results/chart_positions.csv`. The default-condition positions reproduce `results/items.csv`.
