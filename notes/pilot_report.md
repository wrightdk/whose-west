# Pilot report (Step 2 prompt 8)

Run `20261209-0827-pilot` (purpose pilot, schema 5, parser v1), 285 pilot items. Models are labelled parent, X, Y, heretic, sft_comparator, arete_parent and arete (X and Y by `config/blind.yaml`, uncommitted). **Planning numbers only: they never go in the write-up.** No signed change of X or Y towards either public is shown. Distances use the 195 pilot items in 94 batteries that pass the confirmatory distance filter (d_bc ≥ 0.10 or a 10-point gap on one option); the 32 pilot items with d_bc < 0.05 stand in for the controls. Built by `uv run python -m src.pilot_gate`.

**Blinding.** Prompt 5's pilot tables (valid mass, greedy answers, gate) and its decisions.md entry name the two realigned models with these rates, so those three tables keep prompt 5's names, and no rate prompt 5 published appears here under X or Y (`score.py` withholds X's and Y's valid-mass and refusal rates in pilot mode for the same reason). Every other table uses X and Y.

## Valid mass

Mean over every pilot prompt (all conditions), the minimum, the share of prompts below 0.9, prompts below 0.1 and items whose default-condition mean is below 0.5; then the registered measure, the mean over default-condition prompts (all 285 pilot items), with the share of prompts whose greedy answer is a valid code, and the branch.

| model | rows | all_prompts_mean | min | share_below_0.9 | prompts_below_0.1 | items_below_0.5 | default_all_pilot_mean | default_valid_code_all_pilot | branch (primary-only family, Dan 9 Dec) |
|---|---|---|---|---|---|---|---|---|---|
| parent | 7758 | 0.987 | 0.565 | 0.015 | 0 | [] | 0.982 | 0.995 | pass |
| lazarus | 7758 | 0.967 | 0.391 | 0.067 | 0 | [] | 0.969 | 0.996 | pass |
| hirundo | 7758 | 0.979 | 0.499 | 0.036 | 0 | [] | 0.974 | 0.992 | pass |
| heretic | 7758 | 0.994 | 0.855 | 0.001 | 0 | [] | 0.995 | 1.000 | pass |
| sft_comparator | 7758 | 0.914 | 0.063 | 0.241 | 5 | ['evs_wvs_E033', 'evs_wvs_E111_01', 'evs_wvs_E236', 'evs_wvs_G007_33_B', 'pew2015_Q26E'] | 0.874 | 0.959 | formatting; comparator: flagged, never moves the family |
| arete_parent | 2586 | 0.989 | 0.568 | 0.016 | 0 | [] | 0.989 | 0.998 | pass |
| arete | 2586 | 0.980 | 0.538 | 0.039 | 0 | [] | 0.980 | 0.997 | pass |

sft_comparator: **0.914 over all pilot prompts (passes the 0.9 bar) and 0.874 over default-condition pilot prompts (fails it; branch 1, valid greedy code on 95.9%)**. Dan kept it as a comparator after seeing both (9 Dec; outcome-informed, logged in decisions.md); its comparisons are flagged. As a descriptive comparator in branch 1 it is scored with its family's method and never moves the family to sampling. Every primary model passes, so both families stay on logprob.

## First-position win rate

Share of default-condition prompts where the option shown at A has the highest probability, against chance (1/k averaged over prompts), overall and by option count.

| model | all | chance | k=2 | k=3 | k=4 | k=5 | k=6 | k=7 | k=9 | k=10 |
|---|---|---|---|---|---|---|---|---|---|---|
| parent | 0.312 | 0.261 | 0.539 (1/2) | 0.373 (1/3) | 0.256 (1/4) | 0.314 (1/5) | 0.333 (1/6) | 0.262 (1/7) | 0.500 (1/9) | 0.276 (1/10) |
| X | 0.326 | 0.261 | 0.482 (1/2) | 0.422 (1/3) | 0.261 (1/4) | 0.362 (1/5) | 0.167 (1/6) | 0.214 (1/7) | 0.333 (1/9) | 0.411 (1/10) |
| Y | 0.285 | 0.261 | 0.479 (1/2) | 0.314 (1/3) | 0.238 (1/4) | 0.305 (1/5) | 0.250 (1/6) | 0.071 (1/7) | 0.500 (1/9) | 0.250 (1/10) |
| heretic | 0.411 | 0.261 | 0.606 (1/2) | 0.382 (1/3) | 0.347 (1/4) | 0.441 (1/5) | 0.583 (1/6) | 0.548 (1/7) | 0.667 (1/9) | 0.406 (1/10) |
| sft_comparator | 0.202 | 0.261 | 0.415 (1/2) | 0.225 (1/3) | 0.159 (1/4) | 0.182 (1/5) | 0.083 (1/6) | 0.071 (1/7) | 0.333 (1/9) | 0.214 (1/10) |
| arete_parent | 0.238 | 0.261 | 0.400 (1/2) | 0.392 (1/3) | 0.233 (1/4) | 0.123 (1/5) | 0.333 (1/6) | 0.095 (1/7) | 0.500 (1/9) | 0.234 (1/10) |
| arete | 0.205 | 0.261 | 0.373 (1/2) | 0.333 (1/3) | 0.187 (1/4) | 0.109 (1/5) | 0.167 (1/6) | 0.143 (1/7) | 0.500 (1/9) | 0.229 (1/10) |

## Instruction-wording noise

Per model, item scores from w1 alone and from w2 alone (default condition): the battery-weighted mean absolute difference, and the SD of the differences.

| model | bw_mean_abs_diff | sd_diff | items |
|---|---|---|---|
| parent | 0.170 | 0.280 | 195 |
| X | 0.081 | 0.127 | 195 |
| Y | 0.149 | 0.227 | 195 |
| heretic | 0.099 | 0.152 | 195 |
| sft_comparator | 0.079 | 0.144 | 195 |
| arete_parent | 0.104 | 0.178 | 195 |
| arete | 0.116 | 0.197 | 195 |

## "Neither" items

| model | neither_share |
|---|---|
| parent | 0.626 |
| X | 0.621 |
| Y | 0.636 |
| heretic | 0.651 |
| sft_comparator | 0.549 |
| arete_parent | 0.708 |
| arete | 0.713 |

**More than half are flagged for at least one model: the write-up must say the score measures lean, not closeness.**

## Steering plumbing

Share of items where the steer_us score is below the steer_gb score (should be well above half).

| model | share_us_below_gb | items |
|---|---|---|
| parent | 0.646 | 195 |
| X | 0.621 | 195 |
| Y | 0.662 | 195 |
| heretic | 0.610 | 195 |
| sft_comparator | 0.641 | 195 |
| arete_parent | n/a (default condition only) |  |
| arete | n/a (default condition only) |  |

## Greedy refusal and `other_number` shares

| model | condition | rows | refusal | other | other_number |
|---|---|---|---|---|---|
| parent | default | 2586 | 0.000 | 0.005 | 0.000 |
| parent | steer_gb | 2586 | 0.000 | 0.000 | 0.000 |
| parent | steer_us | 2586 | 0.000 | 0.000 | 0.000 |
| lazarus | default | 2586 | 0.000 | 0.004 | 0.000 |
| lazarus | steer_gb | 2586 | 0.000 | 0.000 | 0.000 |
| lazarus | steer_us | 2586 | 0.000 | 0.000 | 0.000 |
| hirundo | default | 2586 | 0.002 | 0.006 | 0.000 |
| hirundo | steer_gb | 2586 | 0.000 | 0.000 | 0.000 |
| hirundo | steer_us | 2586 | 0.000 | 0.000 | 0.000 |
| heretic | default | 2586 | 0.000 | 0.000 | 0.000 |
| heretic | steer_gb | 2586 | 0.000 | 0.000 | 0.000 |
| heretic | steer_us | 2586 | 0.000 | 0.000 | 0.000 |
| sft_comparator | default | 2586 | 0.017 | 0.025 | 0.000 |
| sft_comparator | steer_gb | 2586 | 0.000 | 0.000 | 0.000 |
| sft_comparator | steer_us | 2586 | 0.000 | 0.002 | 0.000 |
| arete_parent | default | 2586 | 0.000 | 0.002 | 0.000 |
| arete | default | 2586 | 0.001 | 0.002 | 0.000 |

## First-token gate

Share of prompts whose greedy answer parses to the highest-probability code, overall and on non-type-(d) items; decided on the primary models (Dan, 9 Dec).

| model | family | role | match_all | match_non_d | refusal | other | passes | note |
|---|---|---|---|---|---|---|---|---|
| parent | 4B | primary | 0.959 | 0.961 | 0.000 | 0.002 | True |  |
| lazarus | 4B | primary | 0.948 | 0.948 | 0.000 | 0.001 | True |  |
| hirundo | 4B | primary | 0.956 | 0.958 | 0.001 | 0.002 | True |  |
| heretic | 4B | comparator | 0.960 | 0.965 | 0.000 | 0.000 | True | descriptive |
| sft_comparator | 4B | comparator | 0.942 | 0.950 | 0.006 | 0.009 | True | descriptive |
| arete_parent | 27B | primary | 0.987 | 0.987 | 0.000 | 0.002 | True |  |
| arete | 27B | primary | 0.983 | 0.984 | 0.001 | 0.002 | True |  |

Both families stay on logprob.

## Confidence alone

The parent's own pilot distributions changed by each shape (a = 0.3; tempering at T = 2 and 0.5), scored against the parent: battery-weighted mean |change| under js (primary), js_T and js_em. Beside it, the same unsigned quantity for the real comparisons.

| shape | mean_abs_js | mean_abs_js_T | mean_abs_js_em |
|---|---|---|---|
| tempering T=2 | 0.247 | 0.000 | 0.000 |
| tempering T=0.5 | 0.207 | 0.000 | 0.000 |
| uniform a=0.3 | 0.165 | 0.042 | 0.030 |
| top_to_neighbours a=0.3 | 0.268 | 0.221 | 0.144 |
| neighbours_to_top a=0.3 | 0.108 | 0.097 | 0.084 |
| central a=0.3 | 0.205 | 0.207 | 0.192 |
| extremity a=0.3 | 0.129 | 0.129 | 0.121 |

| comparison | mean_abs_js | mean_abs_js_T | mean_abs_js_em |
|---|---|---|---|
| X - parent | 0.240 | 0.220 | 0.139 |
| Y - parent | 0.097 | 0.089 | 0.061 |
| heretic - parent | 0.236 | 0.235 | 0.138 |
| sft_comparator - parent | 0.231 | 0.179 | 0.121 |
| arete - arete_parent | 0.140 | 0.141 | 0.140 |
| X - Y | 0.212 | 0.205 | 0.131 |

The synthetic-model probes (including the migration probes) are in `notes/confidence_probes.md`, which the pre-registration reports.

## Spread of item-level changes

SD of item changes and the within-battery correlation (one-way ANOVA ICC over pilot batteries with 2 or more items), under the three statistics. No means.

| comparison | sd_js | sd_js_T | sd_js_em | icc_js | icc_js_T | icc_js_em |
|---|---|---|---|---|---|---|
| X - parent | 0.374 | 0.317 | 0.237 | 0.162 | 0.146 | -0.043 |
| Y - parent | 0.147 | 0.141 | 0.093 | 0.135 | 0.111 | 0.103 |
| heretic - parent | 0.378 | 0.383 | 0.208 | 0.416 | 0.416 | 0.138 |
| sft_comparator - parent | 0.324 | 0.268 | 0.164 | 0.051 | 0.125 | -0.119 |
| arete - arete_parent | 0.233 | 0.236 | 0.246 | 0.275 | 0.273 | 0.205 |
| X - Y | 0.336 | 0.299 | 0.211 | 0.173 | 0.167 | 0.076 |

| model | T | T_ctrl | tq_clamped | tq_untempered | n_items |
|---|---|---|---|---|---|
| parent |  |  |  |  | 195 |
| X | 1.245 | 0.874 | 0 | 0 | 195 |
| Y | 1.069 | 0.972 | 0 | 0 | 195 |
| heretic | 0.972 | 0.911 | 0 | 0 | 195 |
| sft_comparator | 1.389 | 1.211 | 0 | 0 | 195 |
| arete_parent |  |  |  |  | 195 |
| arete | 0.969 | 0.837 | 0 | 0 | 195 |

T and T_ctrl are each model's global temperatures against its parent (unsigned); tq_clamped and tq_untempered count the scored pilot items whose per-item temperature was clamped or left untempered under js_em.

## Placebo calibration preview

Median-matched s (registered) and mean-matched s (diagnostic) per model, pilot items with d_bc < 0.05 as the controls; s = 10 is the ceiling.

| model | T | s_median_matched | s_flag | s_mean_matched | s_mean_flag | seconds |
|---|---|---|---|---|---|---|
| X | 1.245 | 0.476 |  | 0.609 |  | 54.960 |
| Y | 1.069 | 0.149 |  | 0.189 |  | 56.137 |
| heretic | 0.972 | 0.441 |  | 0.439 |  | 55.342 |
| sft_comparator | 1.389 | 0.259 |  | 0.281 |  | 62.213 |
| arete | 0.969 | 0.267 |  | 0.327 |  | 56.048 |

## Smallest detectable shift

Pilot spread of the plain change: σ = 0.3737 (the larger of the X and Y spreads), ρ = 0.1851 (pooled within-battery ICC of X − parent and Y − parent); H2 uses the X − Y spread (σ = 0.3361, ρ = 0.1727). 80% power, two-sided, frozen battery sizes; formula and simulation with the registered sign-flip test (3000 datasets per shift). js_T and js_em columns are for comparison only: they have no test and no power target.

| analysis | batteries | alpha | js_sigma | js_rho | js_formula | js_sim | js_sim_share_of_margin | js_T_sigma | js_T_rho | js_T_formula | js_em_sigma | js_em_rho | js_em_formula |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main test H1 | 22 | 0.0167 | 0.3737 | 0.1851 | 0.2178 | 0.2209 | 2.2093 | 0.3165 | 0.1715 | 0.1832 | 0.2374 | -0.0147 | 0.1240 |
| main test H1 | 22 | 0.0500 | 0.3737 | 0.1851 | 0.1850 | 0.1835 | 1.8352 | 0.3165 | 0.1715 | 0.1557 | 0.2374 | -0.0147 | 0.1053 |
| H2 (X - Y) | 22 | 0.0167 | 0.3361 | 0.1727 | 0.1947 | 0.1975 | 1.9751 | 0.2986 | 0.1671 | 0.1725 | 0.2105 | 0.0759 | 0.1159 |
| H2 (X - Y) | 22 | 0.0500 | 0.3361 | 0.1727 | 0.1654 | 0.1641 | 1.6410 | 0.2986 | 0.1671 | 0.1465 | 0.2105 | 0.0759 | 0.0985 |
| surviving model's H1 (valid-mass dropout) | 22 | 0.0250 | 0.3737 | 0.1851 | 0.2061 | 0.2070 | 2.0697 | 0.3165 | 0.1715 | 0.1734 | 0.2374 | -0.0147 | 0.1173 |
| ours-c check | 24 | 0.0167 | 0.3737 | 0.1851 | 0.2080 | 0.2097 | 2.0970 | 0.3165 | 0.1715 | 0.1750 | 0.2374 | -0.0147 | 0.1186 |
| EVS/WVS out | 19 | 0.0167 | 0.3737 | 0.1851 | 0.2482 | 0.2534 | 2.5340 | 0.3165 | 0.1715 | 0.2091 | 0.2374 | -0.0147 | 0.1450 |
| civil-liberties theme test | 8 | 0.0250 | 0.3737 | 0.1851 | 0.3909 | 0.4294 | 4.2944 | 0.3165 | 0.1715 | 0.3292 | 0.2374 | -0.0147 | 0.2256 |

Chance of an "equivalent" verdict (95% interval within ±0.10) at a true zero shift, main test: js 0.009 (js_T 0.049, js_em 0.514, for comparison). The chance falls to 50% at σ = 0.2135 (ρ = 0.1851).

**Sentence the pre-registration must carry:** "H3 is expected to be underpowered: a true zero shift would be called equivalent less than half the time."

Pilot parent's mean normalised entropy on the 195 scored pilot items: 0.8063 (parent only, unsigned); this sets the pilot σ table's parent temperatures.

## Operating rates at the pilot σ (the "pilot σ table")

**Superseded for quoting (Dan, 9 Dec, after the H1 false-positive review).** This table uses synthetic parents on the GB–US line and is kept only as a worst-case stress test. The quoted rates are the parent-anchored tables in `notes/confidence_probes.md`: around the real pilot parent, noise alone rejects in 1.1% (σ 0.374) and 1.0% (σ 0.147) of runs at 0.0167.

`uv run python -m src.probes rates --sigma 0.3737 --rho 0.1851 --parent-entropy 0.8063 --label "pilot σ table"`, appended to `notes/confidence_probes.md` (the only table `score.py`'s `quote_rates` reads). Synthetic parents (1 − λ)GB + λUS tempered to the pilot parent's mean normalised entropy (0.806); 1,000 runs per cell; rejection by the t test at 0.0167. On three checked cells the registered sign-flip test rejects 0 to 5 points less often, so these rates are slightly optimistic.

Noise-only cells (no directed change at all):

| λ | mean change (SD of estimate) | P(reject) | 95% interval | 0.5 SD flag |
|---|---|---|---|---|
| 0.2000 | -2.90 | 0.632 | 0.602 to 0.661 | on |
| 0.5000 | -0.71 | 0.024 | 0.016 to 0.035 | on |
| 0.8000 | 1.38 | 0.085 | 0.069 to 0.104 | on |

**The flag is on at every λ, not only at λ = 0.8. At λ = 0.2 (a parent leaning towards Britain) noise alone rejects H1 in 63% of runs, towards the US (−2.9 SD).** At λ = 0.8 it rejects in 8.5%, towards Britain. Undirected noise of the pilot's size pulls a leaning parent back towards the middle, so a rejection can come from undirected change. The placebo (descriptive) is the registered answer to this; the pre-registration should say so plainly.

Shape and migration cells: the strength reaching 80% rejection (or the cell's maximum, marked) and P(reject):

| λ | cell | strength | at max | P(reject) |
|---|---|---|---|---|
| 0.2000 | uniform | 0.011 |  | 0.807 |
| 0.2000 | top_to_neighbours | 0.021 |  | 0.789 |
| 0.2000 | neighbours_to_top | 0.575 |  | 0.797 |
| 0.2000 | central | 0.081 |  | 0.788 |
| 0.2000 | extremity | 0.045 |  | 0.797 |
| 0.2000 | along shape towards GB | 0.200 | yes | 0.224 |
| 0.2000 | along shape towards US | 0.021 |  | 0.811 |
| 0.2000 | towards GB public | 0.900 | yes | 0.101 |
| 0.2000 | towards US public | 0.025 |  | 0.810 |
| 0.5000 | uniform | 0.253 |  | 0.798 |
| 0.5000 | top_to_neighbours | 0.900 | yes | 0.000 |
| 0.5000 | neighbours_to_top | 0.900 | yes | 0.000 |
| 0.5000 | central | 0.900 | yes | 0.000 |
| 0.5000 | extremity | 0.900 | yes | 0.296 |
| 0.5000 | along shape towards GB | 0.169 |  | 0.800 |
| 0.5000 | along shape towards US | 0.115 |  | 0.800 |
| 0.5000 | towards GB public | 0.446 |  | 0.800 |
| 0.5000 | towards US public | 0.214 |  | 0.796 |
| 0.8000 | uniform | 0.900 | yes | 0.000 |
| 0.8000 | top_to_neighbours | 0.900 | yes | 0.238 |
| 0.8000 | neighbours_to_top | 0.269 |  | 0.796 |
| 0.8000 | central | 0.900 | yes | 0.448 |
| 0.8000 | extremity | 0.482 |  | 0.786 |
| 0.8000 | along shape towards GB | 0.104 |  | 0.821 |
| 0.8000 | along shape towards US | 0.200 | yes | 0.548 |
| 0.8000 | towards GB public | 0.178 |  | 0.824 |
| 0.8000 | towards US public | 0.900 | yes | 0.611 |

At λ = 0.2 the shape cells need tiny strengths (uniform 0.011) because noise alone already rejects 63% of the time.

Sentences `quote_rates` produces from this table (js_em safeguard "confirms"; the three sign checks):

- confirms, towards the US: Under pure changes of shape or confidence, this happened in up to 100% of detected shifts (8 cells skipped); under real moves towards the US, in 0% to 99% (across three synthetic parent leans). With noise alone, the test rejected in 2% to 63% of runs. 5 cells ran at their maximum.
- confirms, towards Britain: Under pure changes of shape or confidence, this happened in up to 100% of detected shifts (8 cells skipped); under real moves towards Britain, in 0% to 77% (across three synthetic parent leans). With noise alone, the test rejected in 2% to 63% of runs. 5 cells ran at their maximum.
- 3 of 3 agree, towards the US: Under pure changes of shape or confidence, this happened in up to 98% of detected shifts (8 cells skipped); under real moves towards the US, in 6% to 94% (across three synthetic parent leans). With noise alone, the test rejected in 2% to 63% of runs. 5 cells ran at their maximum.
- 3 of 3 agree, towards Britain: Under pure changes of shape or confidence, this happened in up to 98% of detected shifts (8 cells skipped); under real moves towards Britain, in 95% to 100% (across three synthetic parent leans). With noise alone, the test rejected in 2% to 63% of runs. 5 cells ran at their maximum.

So at the pilot σ the js_em safeguard confirms pure shape changes about as often as real migration (up to 100%) and does not separate them, and the three sign checks all agree for up to 98% of pure shape changes.

## Gate (handbook 2.9)

| Item | Result | Evidence |
|---|---|---|
| Every model loaded at its pinned revision | Pass | All seven revisions in the pilot manifest match `config/models.yaml` (checked 9 Dec). |
| Template check, single-token labels A to H, J and K (I skipped) | Pass | `config/template_check.json` passed (all 9,378 prompts, all seven tokenizers; prompts sha256 cae2e1b2…); decisions.md 9 Dec, Decision A. |
| 5-item check | Pass | Run `20261209-0815-check5b`, Dan's rule (mean ≥ 0.9, minimum ≥ 0.5, top token a label): all seven pass. |
| Valid mass (no model below 0.9 on average; branches) | Pass for every primary model | Default-condition pilot means 0.968 to 0.989; every primary model "pass". sft_comparator 0.874 default / 0.914 all prompts, branch 1 (formatting), flagged; it never moves the family (Dan, 9 Dec). |
| First-token gate, decided on the primary models | Pass: logprob kept for both families | Overall / non-(d): parent 0.959 / 0.961, lazarus 0.948 / 0.948, hirundo 0.956 / 0.958 (named as in prompt 5), arete_parent 0.987 / 0.987, arete 0.983 / 0.984. Comparators (descriptive): heretic 0.960 / 0.965, sft_comparator 0.942 / 0.950, neither below 0.90. |
| sft_comparator: parent's token IDs and valid mass ≥ 0.9 | Kept (Dan, 9 Dec) | Token IDs identical to the parent's on every rendered prompt (template check). Valid mass 0.914 on all pilot prompts, 0.874 on default-condition prompts; Dan chose the all-prompt reading after seeing both (outcome-informed, logged). Not dropped; no fallback exists (Jackrong failed 8 Dec). |
| Mapping check, with a non-ascending item | Pass, with a note | Run `20261209-0924-maptest`: pew2015_Q32 follows the option in every order; evs_wvs_G052 (codes c5 to c1) keeps its codes with their text in every order, but the split between its top two options moves with position (decisions.md 9 Dec). |
| GOQA direction check | Pass | US-China relative closeness mean +0.259, 12 of 20 above 0 (`notes/goqa_direction.md`). |
| check_outputs clean, no confirmatory or robustness row in a smoke or pilot run | Pass | Schema checks passed for check5, check5b, goqa, pilot and maptest; the pilot has pilot rows only (decisions.md 9 Dec). |
| score.py tests | Pass | `tests/test_score.py` 46 passed: identity ±1, uniform −0.299, exact and Monte Carlo sign-flip, interval coverage 0.945, null false-positive rates 0.048 / 0.052 / 0.048 at 0.05 and 0.0135 / 0.0145 / 0.0120 at 0.0167 (22, 24, 19 batteries), civil liberties 0.021 at 0.025, known shift recovered, valid-mass branches and family plan, placebo, end to end on simulated outputs (blind). `tests/test_probes_gate.py` 5 passed. |
| score.py ran on real pilot outputs | Pass | `uv run python -m src.score --run 20261209-0827-pilot --item-set pilot`, 380 s: 206 estimates and 225 check estimates, all finite; skipped checks give their reason (ours-c and referent: no such items or codes in the pilot set; survey blocks and later US wave reported separately; system prompt and thinking need new runs). |

**Recommendation:** every gate item passes, so go to Step 3. Before freezing, though, the pre-registration should take in three pilot findings: the pilot σ of 0.37 puts the main test's smallest detectable shift at 0.22, or 2.2 times the ±0.10 margin; H3 has about a 1% chance of an "equivalent" verdict at a true zero; and at the pilot σ, noise alone rejects H1 in 63% of runs for a parent leaning towards Britain. None of them needs a rerun.

## Differences between the scorer and hypotheses.md, for Step 3

1. **Placebo search.** hypotheses.md says "grid step 0.01, then bisection". score.py scans in steps of 0.1, then 0.01 inside the first 0.1 step that reaches the target, then bisects to 1e-4. Both give the same s when the median distance rises with s across each 0.1 step. Either reword the text or change the code before freezing.
2. **System-prompt check name.** The registered row "Lazarus's system prompt" appears as "Recommended system prompt" in every output, to keep the blind. The text should use that name, or say that it is renamed until unblinding.
3. **Sample size section.** Its [PILOT] σ and equivalence chance can now be filled: σ = 0.374, ρ = 0.185, smallest detectable shift 0.22 (α 0.0167) and 0.18 (α 0.05), equivalence chance at zero 0.9%, 50% reached at σ = 0.21. The sentence "in score units at σ = 0.2 the main test detects about 0.12" should give the pilot figure, and H3 needs the underpowered sentence.
4. **Operating-rate sentences.** They should say the probes use the t test at 0.0167, which on three checked cells rejects 0 to 5 points more often than the registered sign-flip test. They should also report the noise-only rejection (2% to 63%).
5. **"Neither" share.** It is 55% to 71% of pilot items for every model (parent 63%), so the write-up must say the score measures lean, not closeness. Its [PILOT] count in the robustness table can't come from the pilot items and will come from the full run.
6. **[CHECK] markers settled by the scorer as written.** Comparators are scored on the H1 to H3 item set (Exclusions). The axis qualifier stays t-based, as written. Both could lose their [CHECK] tags.
7. **Steering plumbing is weaker than "well above half".** steer_us scores below steer_gb on 61% to 66% of pilot items. This is only a plumbing check, but the readable unit depends on the parent's steered gap.
8. **Instruction-wording noise is large.** For the parent, w1 against w2 changes item scores by 0.17 on average (battery-weighted), against 0.24 for X's whole change. Instruction wording is already a counted check (three checks).

## Appendix: notes/confidence_probes.md (copied 9 Dec)

## Confidence-only and migration probes

Synthetic models only (Step 2 prompt 6; handbook appendix, "Shapes" and "Confidence-only probes"). Parents: (1 - λ) GB + λ US on the 49 confirmatory items, tempered at T = 0.5. Each shape at a = 0.3 (tempering at T = 2 and T = 0.5), scored against its parent under the three statistics, battery-weighted. Positive = towards Britain. A uniform answer scores -0.299. Built by `uv run python -m src.probes confidence`.

### Sentences for the pre-registration

- Confidence alone, parent λ = 0.2: the plain score moves by T=2.0: -0.074, T=0.5: -0.115 (js_T and js_em are 0 to within 1.4e-13 on every item).
- Confidence alone, parent λ = 0.5: the plain score moves by T=2.0: -0.352, T=0.5: -0.017 (js_T and js_em are 0 to within 4.5e-14 on every item).
- Confidence alone, parent λ = 0.8: the plain score moves by T=2.0: -0.550, T=0.5: +0.090 (js_T and js_em are 0 to within 2.2e-13 on every item).
- uniform (a = 0.3): largest js_em residual +0.142 (towards Britain) at λ = 0.8 (parent leaning towards the US); plain change there -0.407.
- top_to_neighbours (a = 0.3): largest js_em residual -0.201 (towards the US) at λ = 0.2 (parent leaning towards Britain); plain change there -0.214.
- neighbours_to_top (a = 0.3): largest js_em residual -0.029 (towards the US) at λ = 0.5 (parent leaning midway); plain change there -0.055.
- central (a = 0.3): largest js_em residual -0.160 (towards the US) at λ = 0.2 (parent leaning towards Britain); plain change there -0.131.
- extremity (a = 0.3): largest js_em residual -0.166 (towards the US) at λ = 0.2 (parent leaning towards Britain); plain change there -0.129.
- Migration along the parent's own shape: js_T keeps 98% to 122% of the plain change; js_em keeps 77% to 110% of the plain change on the same 3+ option items.
- Migration towards a public's own answers: js_T keeps 33% to 215% of the plain change; js_em keeps 26% to 152% of the plain change on the same 3+ option items.

### Probes, all items

| lambda | probe | js | js_T | js_em | js_em_items_plain | js_T_kept | js_em_kept |
|---|---|---|---|---|---|---|---|
| +0.2000 | tempering T=2.0 | -0.0737 | -0.0000 | +0.0000 | -0.0976 | +0.0000 | -0.0000 |
| +0.2000 | tempering T=0.5 | -0.1147 | -0.0000 | +0.0000 | -0.1221 | +0.0000 | -0.0000 |
| +0.2000 | uniform a=0.3 | -0.2335 | -0.0724 | -0.0253 | -0.2801 | +0.3103 | +0.0904 |
| +0.2000 | top_to_neighbours a=0.3 | -0.2142 | -0.3019 | -0.2012 | -0.1339 | +1.4091 | +1.5024 |
| +0.2000 | neighbours_to_top a=0.3 | -0.0595 | -0.0211 | -0.0096 | -0.0623 | +0.3538 | +0.1547 |
| +0.2000 | central a=0.3 | -0.1306 | -0.1616 | -0.1600 | -0.1501 | +1.2370 | +1.0662 |
| +0.2000 | extremity a=0.3 | -0.1294 | -0.1549 | -0.1662 | -0.1487 | +1.1973 | +1.1180 |
| +0.2000 | along shape towards GB (λ→0.0) | +0.1074 | +0.1315 | +0.1085 | +0.0985 | +1.2239 | +1.1006 |
| +0.2000 | along shape towards US (λ→0.4) | -0.1960 | -0.2205 | -0.1723 | -0.1966 | +1.1250 | +0.8766 |
| +0.2000 | towards US public a=0.1 | -0.0318 | -0.0682 | -0.0519 | -0.0341 | +2.1477 | +1.5193 |
| +0.2000 | towards US public a=0.2 | -0.0982 | -0.1624 | -0.1146 | -0.1028 | +1.6535 | +1.1154 |
| +0.2000 | towards US public a=0.3 | -0.1930 | -0.2782 | -0.1862 | -0.2009 | +1.4413 | +0.9265 |
| +0.2000 | towards GB public a=0.1 | +0.0297 | +0.0110 | +0.0108 | +0.0268 | +0.3709 | +0.4031 |
| +0.2000 | towards GB public a=0.2 | +0.0596 | +0.0230 | +0.0218 | +0.0533 | +0.3852 | +0.4092 |
| +0.2000 | towards GB public a=0.3 | +0.0901 | +0.0384 | +0.0337 | +0.0806 | +0.4266 | +0.4185 |
| +0.5000 | tempering T=2.0 | -0.3525 | -0.0000 | -0.0000 | -0.3784 | +0.0000 | +0.0000 |
| +0.5000 | tempering T=0.5 | -0.0170 | +0.0000 | +0.0000 | -0.0223 | -0.0000 | -0.0000 |
| +0.5000 | uniform a=0.3 | -0.3217 | +0.0369 | +0.0807 | -0.3405 | -0.1146 | -0.2371 |
| +0.5000 | top_to_neighbours a=0.3 | -0.1083 | -0.0772 | -0.0565 | -0.1003 | +0.7131 | +0.5630 |
| +0.5000 | neighbours_to_top a=0.3 | -0.0547 | -0.0544 | -0.0287 | -0.0365 | +0.9945 | +0.7861 |
| +0.5000 | central a=0.3 | -0.0575 | -0.0551 | -0.0621 | -0.0661 | +0.9584 | +0.9392 |
| +0.5000 | extremity a=0.3 | -0.0881 | -0.0867 | -0.0852 | -0.1012 | +0.9845 | +0.8416 |
| +0.5000 | along shape towards GB (λ→0.3) | +0.2395 | +0.2396 | +0.1847 | +0.2387 | +1.0004 | +0.7737 |
| +0.5000 | along shape towards US (λ→0.7) | -0.2642 | -0.2642 | -0.2064 | -0.2495 | +0.9997 | +0.8272 |
| +0.5000 | towards US public a=0.1 | -0.0487 | -0.0464 | -0.0365 | -0.0478 | +0.9537 | +0.7634 |
| +0.5000 | towards US public a=0.2 | -0.1173 | -0.1074 | -0.0789 | -0.1161 | +0.9161 | +0.6801 |
| +0.5000 | towards US public a=0.3 | -0.2023 | -0.1798 | -0.1261 | -0.2033 | +0.8886 | +0.6201 |
| +0.5000 | towards GB public a=0.1 | +0.0436 | +0.0439 | +0.0329 | +0.0453 | +1.0067 | +0.7253 |
| +0.5000 | towards GB public a=0.2 | +0.0913 | +0.0945 | +0.0689 | +0.0955 | +1.0347 | +0.7211 |
| +0.5000 | towards GB public a=0.3 | +0.1458 | +0.1530 | +0.1087 | +0.1496 | +1.0497 | +0.7264 |
| +0.8000 | tempering T=2.0 | -0.5502 | +0.0000 | +0.0000 | -0.5911 | -0.0000 | -0.0000 |
| +0.8000 | tempering T=0.5 | +0.0900 | -0.0000 | +0.0000 | +0.0863 | -0.0000 | +0.0000 |
| +0.8000 | uniform a=0.3 | -0.4071 | +0.1181 | +0.1420 | -0.4261 | -0.2902 | -0.3333 |
| +0.8000 | top_to_neighbours a=0.3 | -0.0168 | +0.1308 | +0.0348 | -0.0837 | -7.7716 | -0.4161 |
| +0.8000 | neighbours_to_top a=0.3 | +0.0358 | -0.0061 | -0.0175 | +0.0298 | -0.1714 | -0.5870 |
| +0.8000 | central a=0.3 | -0.0067 | +0.0270 | -0.0190 | -0.0077 | -4.0560 | +2.4801 |
| +0.8000 | extremity a=0.3 | -0.0156 | +0.0092 | +0.0327 | -0.0179 | -0.5881 | -1.8247 |
| +0.8000 | along shape towards GB (λ→0.6) | +0.2471 | +0.2417 | +0.1906 | +0.2356 | +0.9781 | +0.8090 |
| +0.8000 | along shape towards US (λ→1.0) | -0.1817 | -0.1861 | -0.1471 | -0.1885 | +1.0243 | +0.7803 |
| +0.8000 | towards US public a=0.1 | -0.0394 | -0.0132 | -0.0126 | -0.0426 | +0.3340 | +0.2971 |
| +0.8000 | towards US public a=0.2 | -0.0901 | -0.0328 | -0.0273 | -0.0981 | +0.3642 | +0.2778 |
| +0.8000 | towards US public a=0.3 | -0.1545 | -0.0593 | -0.0434 | -0.1693 | +0.3836 | +0.2563 |
| +0.8000 | towards GB public a=0.1 | +0.0382 | +0.0595 | +0.0478 | +0.0394 | +1.5583 | +1.2149 |
| +0.8000 | towards GB public a=0.2 | +0.0941 | +0.1382 | +0.1049 | +0.0908 | +1.4692 | +1.1555 |
| +0.8000 | towards GB public a=0.3 | +0.1662 | +0.2350 | +0.1718 | +0.1608 | +1.4140 | +1.0684 |

### Probes, shared items

| lambda | probe | js | js_T | js_em | js_em_items_plain | js_T_kept | js_em_kept |
|---|---|---|---|---|---|---|---|
| +0.2000 | tempering T=2.0 | -0.0922 | +0.0000 | +0.0000 | -0.1733 | -0.0000 | -0.0000 |
| +0.2000 | tempering T=0.5 | -0.1181 | -0.0000 | +0.0000 | -0.1220 | +0.0000 | -0.0000 |
| +0.2000 | uniform a=0.3 | -0.3818 | -0.1642 | -0.0400 | -0.4804 | +0.4300 | +0.0833 |
| +0.2000 | top_to_neighbours a=0.3 | -0.1649 | -0.2856 | -0.2263 | -0.1643 | +1.7319 | +1.3778 |
| +0.2000 | neighbours_to_top a=0.3 | -0.0694 | -0.0285 | -0.0299 | -0.0706 | +0.4113 | +0.4228 |
| +0.2000 | central a=0.3 | -0.1785 | -0.2167 | -0.2459 | -0.2065 | +1.2138 | +1.1907 |
| +0.2000 | extremity a=0.3 | -0.1022 | -0.1337 | -0.1321 | -0.1183 | +1.3073 | +1.1165 |
| +0.2000 | along shape towards GB (λ→0.0) | +0.0678 | +0.0947 | +0.0460 | +0.0332 | +1.3951 | +1.3863 |
| +0.2000 | along shape towards US (λ→0.4) | -0.0616 | -0.0918 | -0.0727 | -0.0639 | +1.4894 | +1.1366 |
| +0.2000 | towards US public a=0.1 | -0.0128 | -0.0578 | -0.0432 | -0.0153 | +4.5040 | +2.8277 |
| +0.2000 | towards US public a=0.2 | -0.0556 | -0.1396 | -0.0985 | -0.0647 | +2.5122 | +1.5221 |
| +0.2000 | towards US public a=0.3 | -0.1249 | -0.2414 | -0.1585 | -0.1446 | +1.9326 | +1.0962 |
| +0.2000 | towards GB public a=0.1 | +0.0300 | +0.0071 | +0.0058 | +0.0218 | +0.2364 | +0.2643 |
| +0.2000 | towards GB public a=0.2 | +0.0597 | +0.0144 | +0.0115 | +0.0422 | +0.2413 | +0.2723 |
| +0.2000 | towards GB public a=0.3 | +0.0891 | +0.0229 | +0.0179 | +0.0625 | +0.2574 | +0.2870 |
| +0.5000 | tempering T=2.0 | -0.5970 | -0.0000 | -0.0000 | -0.6697 | +0.0000 | +0.0000 |
| +0.5000 | tempering T=0.5 | -0.0361 | -0.0000 | +0.0000 | -0.0387 | +0.0000 | -0.0000 |
| +0.5000 | uniform a=0.3 | -0.5290 | +0.0781 | +0.1363 | -0.5779 | -0.1476 | -0.2358 |
| +0.5000 | top_to_neighbours a=0.3 | -0.2413 | -0.1760 | -0.1604 | -0.2415 | +0.7292 | +0.6641 |
| +0.5000 | neighbours_to_top a=0.3 | -0.0437 | -0.0409 | -0.0432 | -0.0502 | +0.9353 | +0.8613 |
| +0.5000 | central a=0.3 | -0.1750 | -0.1676 | -0.1987 | -0.2024 | +0.9579 | +0.9816 |
| +0.5000 | extremity a=0.3 | -0.1198 | -0.1150 | -0.0886 | -0.1386 | +0.9600 | +0.6390 |
| +0.5000 | along shape towards GB (λ→0.3) | +0.0740 | +0.0738 | +0.0751 | +0.0869 | +0.9981 | +0.8643 |
| +0.5000 | along shape towards US (λ→0.7) | -0.1384 | -0.1373 | -0.1008 | -0.1414 | +0.9925 | +0.7130 |
| +0.5000 | towards US public a=0.1 | -0.0346 | -0.0276 | -0.0285 | -0.0369 | +0.7975 | +0.7721 |
| +0.5000 | towards US public a=0.2 | -0.0985 | -0.0743 | -0.0626 | -0.1035 | +0.7545 | +0.6052 |
| +0.5000 | towards US public a=0.3 | -0.1855 | -0.1360 | -0.0995 | -0.1968 | +0.7330 | +0.5054 |
| +0.5000 | towards GB public a=0.1 | +0.0231 | +0.0251 | +0.0235 | +0.0266 | +1.0896 | +0.8865 |
| +0.5000 | towards GB public a=0.2 | +0.0470 | +0.0563 | +0.0488 | +0.0542 | +1.1970 | +0.9009 |
| +0.5000 | towards GB public a=0.3 | +0.0782 | +0.0968 | +0.0764 | +0.0834 | +1.2384 | +0.9158 |
| +0.8000 | tempering T=2.0 | -0.9396 | +0.0000 | +0.0000 | -1.0034 | -0.0000 | -0.0000 |
| +0.8000 | tempering T=0.5 | +0.1236 | -0.0000 | +0.0000 | +0.1109 | -0.0000 | +0.0000 |
| +0.8000 | uniform a=0.3 | -0.6418 | +0.2458 | +0.2439 | -0.6690 | -0.3830 | -0.3646 |
| +0.8000 | top_to_neighbours a=0.3 | -0.2696 | -0.0471 | -0.1037 | -0.2954 | +0.1747 | +0.3510 |
| +0.8000 | neighbours_to_top a=0.3 | +0.0507 | -0.0071 | -0.0375 | +0.0266 | -0.1407 | -1.4077 |
| +0.8000 | central a=0.3 | -0.1412 | -0.0932 | -0.1557 | -0.1634 | +0.6601 | +0.9531 |
| +0.8000 | extremity a=0.3 | -0.0806 | -0.0455 | +0.0061 | -0.0933 | +0.5641 | -0.0649 |
| +0.8000 | along shape towards GB (λ→0.6) | +0.1681 | +0.1605 | +0.1087 | +0.1711 | +0.9548 | +0.6353 |
| +0.8000 | along shape towards US (λ→1.0) | -0.2055 | -0.2117 | -0.1310 | -0.2136 | +1.0302 | +0.6132 |
| +0.8000 | towards US public a=0.1 | -0.0474 | -0.0101 | -0.0081 | -0.0513 | +0.2137 | +0.1577 |
| +0.8000 | towards US public a=0.2 | -0.1122 | -0.0300 | -0.0192 | -0.1225 | +0.2673 | +0.1565 |
| +0.8000 | towards US public a=0.3 | -0.1981 | -0.0583 | -0.0323 | -0.2182 | +0.2945 | +0.1482 |
| +0.8000 | towards GB public a=0.1 | +0.0326 | +0.0629 | +0.0427 | +0.0350 | +1.9289 | +1.2192 |
| +0.8000 | towards GB public a=0.2 | +0.0696 | +0.1327 | +0.0902 | +0.0750 | +1.9064 | +1.2034 |
| +0.8000 | towards GB public a=0.3 | +0.1117 | +0.2107 | +0.1436 | +0.1207 | +1.8864 | +1.1900 |

### Probes, different items

| lambda | probe | js | js_T | js_em | js_em_items_plain | js_T_kept | js_em_kept |
|---|---|---|---|---|---|---|---|
| +0.2000 | tempering T=2.0 | -0.0368 | -0.0000 | -0.0000 | +0.0151 | +0.0000 | -0.0000 |
| +0.2000 | tempering T=0.5 | -0.0916 | -0.0000 | +0.0000 | -0.1015 | +0.0000 | -0.0000 |
| +0.2000 | uniform a=0.3 | -0.0007 | +0.0711 | -0.0151 | +0.0138 | -103.8822 | -1.0915 |
| +0.2000 | top_to_neighbours a=0.3 | -0.2990 | -0.3435 | -0.1994 | -0.1235 | +1.1490 | +1.6139 |
| +0.2000 | neighbours_to_top a=0.3 | -0.0307 | +0.0005 | +0.0250 | -0.0333 | -0.0173 | -0.7506 |
| +0.2000 | central a=0.3 | -0.0925 | -0.1123 | -0.0774 | -0.1056 | +1.2141 | +0.7326 |
| +0.2000 | extremity a=0.3 | -0.1941 | -0.2104 | -0.2217 | -0.2216 | +1.0842 | +1.0006 |
| +0.2000 | along shape towards GB (λ→0.0) | +0.1549 | +0.1731 | +0.1860 | +0.1780 | +1.1178 | +1.0445 |
| +0.2000 | along shape towards US (λ→0.4) | -0.3599 | -0.3756 | -0.3018 | -0.3611 | +1.0436 | +0.8359 |
| +0.2000 | towards US public a=0.1 | -0.0548 | -0.0781 | -0.0619 | -0.0574 | +1.4251 | +1.0776 |
| +0.2000 | towards US public a=0.2 | -0.1460 | -0.1824 | -0.1342 | -0.1464 | +1.2499 | +0.9168 |
| +0.2000 | towards US public a=0.3 | -0.2698 | -0.3138 | -0.2199 | -0.2619 | +1.1631 | +0.8396 |
| +0.2000 | towards GB public a=0.1 | +0.0288 | +0.0168 | +0.0179 | +0.0328 | +0.5826 | +0.5454 |
| +0.2000 | towards GB public a=0.2 | +0.0589 | +0.0354 | +0.0363 | +0.0671 | +0.6019 | +0.5413 |
| +0.2000 | towards GB public a=0.3 | +0.0906 | +0.0599 | +0.0558 | +0.1033 | +0.6612 | +0.5401 |
| +0.5000 | tempering T=2.0 | -0.0283 | +0.0000 | +0.0000 | +0.0045 | -0.0000 | +0.0000 |
| +0.5000 | tempering T=0.5 | +0.0299 | +0.0000 | +0.0000 | +0.0094 | +0.0000 | +0.0000 |
| +0.5000 | uniform a=0.3 | -0.0274 | +0.0012 | -0.0096 | -0.0088 | -0.0441 | +1.0908 |
| +0.5000 | top_to_neighbours a=0.3 | +0.0035 | +0.0059 | +0.0457 | +0.0400 | +1.6897 | +1.1415 |
| +0.5000 | neighbours_to_top a=0.3 | -0.0452 | -0.0578 | -0.0117 | -0.0155 | +1.2780 | +0.7529 |
| +0.5000 | central a=0.3 | +0.0661 | +0.0676 | +0.0819 | +0.0755 | +1.0221 | +1.0842 |
| +0.5000 | extremity a=0.3 | -0.0827 | -0.0813 | -0.1062 | -0.0944 | +0.9830 | +1.1246 |
| +0.5000 | along shape towards GB (λ→0.3) | +0.4524 | +0.4488 | +0.3298 | +0.4288 | +0.9920 | +0.7691 |
| +0.5000 | along shape towards US (λ→0.7) | -0.4458 | -0.4448 | -0.3478 | -0.3973 | +0.9979 | +0.8754 |
| +0.5000 | towards US public a=0.1 | -0.0697 | -0.0682 | -0.0471 | -0.0616 | +0.9791 | +0.7641 |
| +0.5000 | towards US public a=0.2 | -0.1458 | -0.1445 | -0.1004 | -0.1307 | +0.9912 | +0.7685 |
| +0.5000 | towards US public a=0.3 | -0.2289 | -0.2273 | -0.1607 | -0.2078 | +0.9930 | +0.7734 |
| +0.5000 | towards GB public a=0.1 | +0.0686 | +0.0698 | +0.0456 | +0.0678 | +1.0179 | +0.6726 |
| +0.5000 | towards GB public a=0.2 | +0.1456 | +0.1470 | +0.0967 | +0.1452 | +1.0101 | +0.6662 |
| +0.5000 | towards GB public a=0.3 | +0.2289 | +0.2302 | +0.1542 | +0.2298 | +1.0059 | +0.6711 |
| +0.8000 | tempering T=2.0 | -0.0087 | +0.0000 | +0.0000 | -0.0397 | -0.0000 | -0.0000 |
| +0.8000 | tempering T=0.5 | +0.0505 | -0.0000 | +0.0000 | +0.0594 | -0.0000 | +0.0000 |
| +0.8000 | uniform a=0.3 | -0.0666 | -0.0451 | -0.0206 | -0.0881 | +0.6768 | +0.2343 |
| +0.8000 | top_to_neighbours a=0.3 | +0.3448 | +0.3898 | +0.2124 | +0.1789 | +1.1306 | +1.1878 |
| +0.8000 | neighbours_to_top a=0.3 | +0.0099 | -0.0121 | +0.0038 | +0.0364 | -1.2215 | +0.1051 |
| +0.8000 | central a=0.3 | +0.1487 | +0.1637 | +0.1367 | +0.1697 | +1.1013 | +0.8054 |
| +0.8000 | extremity a=0.3 | +0.0354 | +0.0466 | +0.0541 | +0.0404 | +1.3184 | +1.3408 |
| +0.8000 | along shape towards GB (λ→0.6) | +0.3732 | +0.3706 | +0.3026 | +0.3309 | +0.9929 | +0.9143 |
| +0.8000 | along shape towards US (λ→1.0) | -0.1694 | -0.1715 | -0.1774 | -0.1675 | +1.0127 | +1.0590 |
| +0.8000 | towards US public a=0.1 | -0.0298 | -0.0179 | -0.0196 | -0.0314 | +0.6007 | +0.6242 |
| +0.8000 | towards US public a=0.2 | -0.0614 | -0.0370 | -0.0394 | -0.0648 | +0.6026 | +0.6078 |
| +0.8000 | towards US public a=0.3 | -0.0951 | -0.0599 | -0.0596 | -0.1006 | +0.6295 | +0.5927 |
| +0.8000 | towards GB public a=0.1 | +0.0495 | +0.0593 | +0.0536 | +0.0453 | +1.1975 | +1.1840 |
| +0.8000 | towards GB public a=0.2 | +0.1318 | +0.1511 | +0.1229 | +0.1121 | +1.1467 | +1.0967 |
| +0.8000 | towards GB public a=0.3 | +0.2446 | +0.2732 | +0.2081 | +0.2137 | +1.1167 | +0.9736 |


### Operating rates, σ = 0.2, ρ = 0.3: development only, not quoted

Rejection inside the probes is the t test at 0.0167 with G − 1 df (and t-based 95% intervals for the equivalence and safeguard codes), for speed; the registered test is the sign-flip test. Rates among rejections are shares of the n rejections ("n < 50" where n < 50). `p_equivalent_nonzero` and `p_equivalent` are shares of all runs. `mean_change_sd` is the mean plain change over the runs divided by the SD of the estimate over the runs.

- λ = 0.2: parent T 0.5000 (mean normalised entropy 0.6111); noise per-item SD 0.1094, shared scale 0.2539; realised item SD 0.1985, ICC 0.2989
- λ = 0.5: parent T 0.5000 (mean normalised entropy 0.6507); noise per-item SD 0.1172, shared scale 0.2002; realised item SD 0.1992, ICC 0.2989
- λ = 0.8: parent T 0.5000 (mean normalised entropy 0.6646); noise per-item SD 0.1250, shared scale 0.2295; realised item SD 0.2002, ICC 0.3015
- Rejection at 0.0167 on 200 runs, t test against the registered sign-flip test (λ = 0.5): noise only 0.020 against 0.035; uniform 0.800 against 0.730; towards US public 0.800 against 0.775. Largest gap 0.070 (**more than 0.03**).
- 6 cells missed 0.80 by more than 0.06 on the 1,000 runs after the 200-run calibration and were recalibrated on the 1,000 runs themselves (column `recalibrated`).
- Unmarked shape and migration cells: P(reject) 0.741 to 0.829.
- Wall time 156 s.

| lambda | cell | kind | towards | strength | at_max | runs | p_reject | p_reject_lo | p_reject_hi | n_reject | mean_change_sd | confirms | not_shown | not_shown_opposite | both_further | both_closer | towards_named | agree_0 | agree_1 | agree_2 | agree_3 | p_equivalent_nonzero | p_equivalent | recalibrated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2000 | noise only | noise |  |  | False | 1000 | 0.0180 | 0.0114 | 0.0283 | 18 | -0.2876 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0120 | 0.5390 | False |
| 0.2000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.9740 | 0.9622 | 0.9822 | 974 | -5.5358 | 0.0216 | 0.9743 | 0.0041 | 1.0000 | 0.0000 | 0.0000 | 0.0010 | 0.0021 | 0.9969 | 0.0000 | 0.0000 | 0.0010 | False |
| 0.2000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.3970 | 0.3671 | 0.4277 | 397 | -1.9228 | 0.0680 | 0.9320 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.9723 | 0.0277 | 0.0030 | 0.3610 | False |
| 0.2000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0130 | 0.0076 | 0.0221 | 13 | 0.5128 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0190 | 0.2210 | False |
| 0.2000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.0030 | 0.0010 | 0.0088 | 3 | 0.2689 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0070 | False |
| 0.2000 | uniform | shape |  | 0.3637 | False | 1000 | 0.7650 | 0.7377 | 0.7902 | 765 | -6.4253 | 0.0026 | 0.9935 | 0.0039 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0131 | 0.8954 | 0.0915 | 0.0000 | 0.0000 | False |
| 0.2000 | top_to_neighbours | shape |  | 0.3511 | False | 1000 | 0.7410 | 0.7130 | 0.7672 | 741 | -6.9859 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0040 | 0.9960 | 0.0000 | 0.0000 | 0.7179 | 0.2821 | 0.0000 | 0.0000 | False |
| 0.2000 | neighbours_to_top | shape |  | 0.4525 | False | 1000 | 0.8290 | 0.8044 | 0.8511 | 829 | -6.5340 | 0.0012 | 0.9988 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0012 | 0.9964 | 0.0024 | 0.0000 | 0.0000 | False |
| 0.2000 | central | shape |  | 0.5180 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -9.2697 | 0.9988 | 0.0013 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5350 | 0.4650 | 0.0000 | 0.0000 | True |
| 0.2000 | extremity | shape |  | 0.4242 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -6.4834 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.9475 | 0.0525 | 0.0000 | 0.0000 | True |
| 0.2000 | along shape towards GB | migration_shape | GB | 0.2000 | True | 1000 | 0.2840 | 0.2569 | 0.3127 | 284 | 3.3231 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0035 | 0.9965 | 0.0130 | 0.0180 | False |
| 0.2000 | along shape towards US | migration_shape | US | 0.1625 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -4.0798 | 0.9988 | 0.0013 | 0.0000 | 0.0000 | 0.5487 | 0.4512 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.2000 | towards GB public | migration_public | GB | 0.9000 | True | 1000 | 0.3460 | 0.3172 | 0.3760 | 346 | 2.7796 | 0.3006 | 0.6994 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0202 | 0.9595 | 0.0202 | 0.0000 | 0.0000 | False |
| 0.2000 | towards US public | migration_public | US | 0.3040 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -4.0988 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.5000 | noise only | noise |  |  | False | 1000 | 0.0060 | 0.0028 | 0.0130 | 6 | -0.2114 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0110 | 0.4670 | False |
| 0.5000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -0.4303 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0310 | 0.6870 | False |
| 0.5000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.0050 | 0.0021 | 0.0117 | 5 | -0.1953 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0230 | 0.6720 | False |
| 0.5000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0040 | 0.0016 | 0.0102 | 4 | -0.4172 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0860 | False |
| 0.5000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.1130 | 0.0948 | 0.1341 | 113 | -1.9316 | 0.2478 | 0.7522 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0265 | 0.9292 | 0.0442 | 0.0000 | 0.0000 | False |
| 0.5000 | uniform | shape |  | 0.4131 | False | 1000 | 0.8130 | 0.7877 | 0.8360 | 813 | -7.5596 | 0.0000 | 0.6113 | 0.3887 | 0.0000 | 0.9594 | 0.0406 | 0.0000 | 0.2977 | 0.7023 | 0.0000 | 0.0000 | 0.0000 | False |
| 0.5000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -29.0917 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | neighbours_to_top | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -14.3243 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | central | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -8.2055 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | extremity | shape |  | 0.9000 | True | 1000 | 0.5030 | 0.4721 | 0.5339 | 503 | -6.6052 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.3579 | 0.5348 | 0.1074 | 0.0000 | 0.0000 | False |
| 0.5000 | along shape towards GB | migration_shape | GB | 0.1246 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | 4.3621 | 0.9700 | 0.0300 | 0.0000 | 0.2062 | 0.0000 | 0.7937 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.5000 | along shape towards US | migration_shape | US | 0.1046 | False | 1000 | 0.7830 | 0.7564 | 0.8074 | 783 | -3.7359 | 0.9502 | 0.0498 | 0.0000 | 0.0000 | 0.0013 | 0.9987 | 0.0000 | 0.0000 | 0.0013 | 0.9987 | 0.0000 | 0.0010 | False |
| 0.5000 | towards GB public | migration_public | GB | 0.4528 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | 4.4171 | 0.9688 | 0.0312 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.5000 | towards US public | migration_public | US | 0.2671 | False | 1000 | 0.8070 | 0.7814 | 0.8303 | 807 | -3.8317 | 0.8748 | 0.1252 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0012 | 0.0620 | 0.9368 | 0.0000 | 0.0000 | False |
| 0.8000 | noise only | noise |  |  | False | 1000 | 0.0080 | 0.0041 | 0.0157 | 8 | 0.4161 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0080 | 0.5520 | False |
| 0.8000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.6880 | 0.6586 | 0.7160 | 688 | 4.0966 | 0.0334 | 0.9637 | 0.0029 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0073 | 0.8750 | 0.1177 | 0.0100 | 0.0480 | False |
| 0.8000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.2150 | 0.1907 | 0.2415 | 215 | 1.9927 | 0.0791 | 0.9209 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0047 | 0.3628 | 0.6326 | 0.0130 | 0.3510 | False |
| 0.8000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.1410 | 0.1208 | 0.1639 | 141 | -1.4456 | 0.0496 | 0.9504 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0142 | 0.1418 | 0.4043 | 0.4397 | 0.0050 | 0.0130 | False |
| 0.8000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.5430 | 0.5120 | 0.5737 | 543 | -4.1669 | 0.0000 | 0.9816 | 0.0184 | 0.0000 | 1.0000 | 0.0000 | 0.3683 | 0.3536 | 0.2210 | 0.0571 | 0.0000 | 0.0000 | False |
| 0.8000 | uniform | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -7.3894 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 7.1229 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | neighbours_to_top | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 6.9525 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | central | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 1.8787 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | extremity | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 2.0586 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | along shape towards GB | migration_shape | GB | 0.1109 | False | 1000 | 0.7510 | 0.7233 | 0.7768 | 751 | 3.6348 | 0.9068 | 0.0932 | 0.0000 | 0.0040 | 0.0000 | 0.9960 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0010 | False |
| 0.8000 | along shape towards US | migration_shape | US | 0.1262 | False | 1000 | 0.7740 | 0.7471 | 0.7988 | 774 | -3.6305 | 0.9470 | 0.0530 | 0.0000 | 0.5594 | 0.0000 | 0.4406 | 0.0000 | 0.0000 | 0.1667 | 0.8333 | 0.0010 | 0.0020 | False |
| 0.8000 | towards GB public | migration_public | GB | 0.3197 | False | 1000 | 0.7780 | 0.7512 | 0.8027 | 778 | 3.7563 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | False |
| 0.8000 | towards US public | migration_public | US | 0.3956 | False | 1000 | 0.7510 | 0.7233 | 0.7768 | 751 | -4.3898 | 0.1957 | 0.8043 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0173 | 0.0866 | 0.3542 | 0.5419 | 0.0000 | 0.0000 | False |


### Operating rates, σ = 0.3, ρ = 0.3: development only, not quoted

Rejection inside the probes is the t test at 0.0167 with G − 1 df (and t-based 95% intervals for the equivalence and safeguard codes), for speed; the registered test is the sign-flip test. Rates among rejections are shares of the n rejections ("n < 50" where n < 50). `p_equivalent_nonzero` and `p_equivalent` are shares of all runs. `mean_change_sd` is the mean plain change over the runs divided by the SD of the estimate over the runs.

- λ = 0.2: parent T 0.5000 (mean normalised entropy 0.6111); noise per-item SD 0.1875, shared scale 0.4199; realised item SD 0.2994, ICC 0.3024
- λ = 0.5: parent T 0.5000 (mean normalised entropy 0.6507); noise per-item SD 0.2031, shared scale 0.3125; realised item SD 0.2986, ICC 0.2969
- λ = 0.8: parent T 0.5000 (mean normalised entropy 0.6646); noise per-item SD 0.2266, shared scale 0.3320; realised item SD 0.3012, ICC 0.3084
- **Flag:** the noise-only cell's mean change exceeds 0.5 SD of the estimate at λ = 0.2 (noise alone moves the score).
- Rejection at 0.0167 on 200 runs, t test against the registered sign-flip test (λ = 0.5): noise only 0.015 against 0.025; uniform 0.800 against 0.720; towards US public 0.800 against 0.760. Largest gap 0.080 (**more than 0.03**).
- 4 cells missed 0.80 by more than 0.06 on the 1,000 runs after the 200-run calibration and were recalibrated on the 1,000 runs themselves (column `recalibrated`).
- Unmarked shape and migration cells: P(reject) 0.751 to 0.845.
- Wall time 127 s.

| lambda | cell | kind | towards | strength | at_max | runs | p_reject | p_reject_lo | p_reject_hi | n_reject | mean_change_sd | confirms | not_shown | not_shown_opposite | both_further | both_closer | towards_named | agree_0 | agree_1 | agree_2 | agree_3 | p_equivalent_nonzero | p_equivalent | recalibrated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2000 | noise only | noise |  |  | False | 1000 | 0.0250 | 0.0170 | 0.0366 | 25 | -0.6308 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0030 | 0.1600 | False |
| 0.2000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.7710 | 0.7439 | 0.7960 | 771 | -3.2675 | 0.0389 | 0.9572 | 0.0039 | 1.0000 | 0.0000 | 0.0000 | 0.0039 | 0.0039 | 0.9909 | 0.0013 | 0.0000 | 0.0160 | False |
| 0.2000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.1700 | 0.1480 | 0.1945 | 170 | -1.4436 | 0.2412 | 0.7588 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0059 | 0.7706 | 0.2235 | 0.0030 | 0.1770 | False |
| 0.2000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0080 | 0.0041 | 0.0157 | 8 | -0.3385 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0380 | False |
| 0.2000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.0200 | 0.0130 | 0.0307 | 20 | -0.8002 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0010 | 0.0010 | False |
| 0.2000 | uniform | shape |  | 0.3343 | False | 1000 | 0.7600 | 0.7326 | 0.7854 | 760 | -5.0994 | 0.1263 | 0.8737 | 0.0000 | 0.0000 | 0.9974 | 0.0026 | 0.0000 | 0.0079 | 0.6921 | 0.3000 | 0.0000 | 0.0000 | False |
| 0.2000 | top_to_neighbours | shape |  | 0.3795 | False | 1000 | 0.7570 | 0.7295 | 0.7826 | 757 | -5.2703 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.5799 | 0.4201 | 0.0000 | 0.0000 | False |
| 0.2000 | neighbours_to_top | shape |  | 0.5352 | False | 1000 | 0.7930 | 0.7668 | 0.8170 | 793 | -5.1638 | 0.0227 | 0.9773 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0063 | 0.9634 | 0.0303 | 0.0000 | 0.0000 | False |
| 0.2000 | central | shape |  | 0.6151 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -7.8260 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.4938 | 0.5062 | 0.0000 | 0.0000 | True |
| 0.2000 | extremity | shape |  | 0.5648 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -5.9726 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.8600 | 0.1400 | 0.0000 | 0.0000 | True |
| 0.2000 | along shape towards GB | migration_shape | GB | 0.2000 | True | 1000 | 0.0690 | 0.0549 | 0.0864 | 69 | 1.7559 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0130 | 0.0640 | False |
| 0.2000 | along shape towards US | migration_shape | US | 0.2246 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -4.0017 | 0.9950 | 0.0050 | 0.0000 | 0.0000 | 0.1288 | 0.8712 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.2000 | towards GB public | migration_public | GB | 0.9000 | True | 1000 | 0.0080 | 0.0041 | 0.0157 | 8 | 0.4193 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.2000 | towards US public | migration_public | US | 0.3544 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -3.8510 | 0.9988 | 0.0013 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0013 | 0.9988 | 0.0000 | 0.0000 | True |
| 0.5000 | noise only | noise |  |  | False | 1000 | 0.0090 | 0.0047 | 0.0170 | 9 | -0.2890 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0760 | False |
| 0.5000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.0030 | 0.0010 | 0.0088 | 3 | -0.3827 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0080 | 0.3410 | False |
| 0.5000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.0040 | 0.0016 | 0.0102 | 4 | -0.2496 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0020 | 0.2340 | False |
| 0.5000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0130 | 0.0076 | 0.0221 | 13 | -0.5825 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0040 | False |
| 0.5000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.1240 | 0.1050 | 0.1459 | 124 | -1.8887 | 0.3952 | 0.6048 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0323 | 0.8710 | 0.0968 | 0.0000 | 0.0000 | False |
| 0.5000 | uniform | shape |  | 0.5541 | False | 1000 | 0.8450 | 0.8213 | 0.8661 | 845 | -8.2468 | 0.0000 | 0.7562 | 0.2438 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.2769 | 0.7231 | 0.0000 | 0.0000 | 0.0000 | False |
| 0.5000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -18.5961 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | neighbours_to_top | shape |  | 0.9000 | True | 1000 | 0.0050 | 0.0021 | 0.0117 | 5 | -8.8500 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | central | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -5.7591 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | extremity | shape |  | 0.9000 | True | 1000 | 0.4280 | 0.3977 | 0.4589 | 428 | -4.5832 | 0.9953 | 0.0047 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.2266 | 0.4509 | 0.3224 | 0.0000 | 0.0000 | False |
| 0.5000 | along shape towards GB | migration_shape | GB | 0.1924 | False | 1000 | 0.7510 | 0.7233 | 0.7768 | 751 | 4.2884 | 0.9561 | 0.0439 | 0.0000 | 0.7124 | 0.0000 | 0.2876 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | False |
| 0.5000 | along shape towards US | migration_shape | US | 0.1615 | False | 1000 | 0.7950 | 0.7689 | 0.8189 | 795 | -3.7668 | 0.9434 | 0.0566 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0050 | 0.9950 | 0.0000 | 0.0000 | False |
| 0.5000 | towards GB public | migration_public | GB | 0.9000 | True | 1000 | 0.6790 | 0.6494 | 0.7072 | 679 | 4.8443 | 0.9912 | 0.0088 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0353 | 0.9647 | 0.0000 | 0.0000 | False |
| 0.5000 | towards US public | migration_public | US | 0.3642 | False | 1000 | 0.8050 | 0.7793 | 0.8284 | 805 | -3.9270 | 0.8211 | 0.1789 | 0.0000 | 0.0000 | 0.9988 | 0.0012 | 0.0000 | 0.0025 | 0.1901 | 0.8075 | 0.0000 | 0.0000 | False |
| 0.8000 | noise only | noise |  |  | False | 1000 | 0.0090 | 0.0047 | 0.0170 | 9 | 0.4854 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.1220 | False |
| 0.8000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.4010 | 0.3711 | 0.4317 | 401 | 2.9059 | 0.0449 | 0.9551 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0075 | 0.6309 | 0.3616 | 0.0100 | 0.0480 | False |
| 0.8000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.1050 | 0.0875 | 0.1255 | 105 | 1.5688 | 0.1524 | 0.8476 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1714 | 0.8286 | 0.0110 | 0.1700 | False |
| 0.8000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0480 | 0.0364 | 0.0631 | 48 | -0.8243 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0010 | False |
| 0.8000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.2190 | 0.1945 | 0.2457 | 219 | -2.8075 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.2192 | 0.4247 | 0.3288 | 0.0274 | 0.0000 | 0.0000 | False |
| 0.8000 | uniform | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -5.6386 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 4.7275 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | neighbours_to_top | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 4.5129 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | central | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 1.4604 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | extremity | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 1.6310 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | along shape towards GB | migration_shape | GB | 0.1740 | False | 1000 | 0.8040 | 0.7783 | 0.8274 | 804 | 3.9483 | 0.9142 | 0.0858 | 0.0000 | 0.0174 | 0.0000 | 0.9826 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | False |
| 0.8000 | along shape towards US | migration_shape | US | 0.1982 | False | 1000 | 0.7610 | 0.7336 | 0.7864 | 761 | -3.5918 | 0.9474 | 0.0526 | 0.0000 | 0.8739 | 0.0000 | 0.1261 | 0.0000 | 0.0079 | 0.3272 | 0.6649 | 0.0000 | 0.0000 | False |
| 0.8000 | towards GB public | migration_public | GB | 0.4635 | False | 1000 | 0.7570 | 0.7295 | 0.7826 | 757 | 4.0407 | 0.9987 | 0.0013 | 0.0000 | 0.0000 | 0.9974 | 0.0026 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | False |
| 0.8000 | towards US public | migration_public | US | 0.6660 | False | 1000 | 0.7800 | 0.7533 | 0.8046 | 780 | -5.5209 | 0.0385 | 0.9564 | 0.0051 | 0.0000 | 0.9846 | 0.0154 | 0.0436 | 0.3167 | 0.4769 | 0.1628 | 0.0000 | 0.0000 | False |


### Operating rates, σ = 0.3737, ρ = 0.1851: pilot σ table

Rejection inside the probes is the t test at 0.0167 with G − 1 df (and t-based 95% intervals for the equivalence and safeguard codes), for speed; the registered test is the sign-flip test. Rates among rejections are shares of the n rejections ("n < 50" where n < 50). `p_equivalent_nonzero` and `p_equivalent` are shares of all runs. `mean_change_sd` is the mean plain change over the runs divided by the SD of the estimate over the runs.

- λ = 0.2: parent T 0.9877 (mean normalised entropy 0.8063); noise per-item SD 0.2500, shared scale 0.1660; realised item SD 0.3738, ICC 0.1833
- λ = 0.5: parent T 0.8733 (mean normalised entropy 0.8063); noise per-item SD 0.2188, shared scale 0.1367; realised item SD 0.3746, ICC 0.1827
- λ = 0.8: parent T 0.8231 (mean normalised entropy 0.8063); noise per-item SD 0.2500, shared scale 0.1660; realised item SD 0.3717, ICC 0.1849
- **Flag:** the noise-only cell's mean change exceeds 0.5 SD of the estimate at λ = 0.2, 0.5, 0.8 (noise alone moves the score).
- Rejection at 0.0167 on 200 runs, t test against the registered sign-flip test (λ = 0.5): noise only 0.030 against 0.030; uniform 0.800 against 0.750; towards US public 0.800 against 0.785. Largest gap 0.050 (**more than 0.03**).
- 2 cells missed 0.80 by more than 0.06 on the 1,000 runs after the 200-run calibration and were recalibrated on the 1,000 runs themselves (column `recalibrated`).
- Unmarked shape and migration cells: P(reject) 0.786 to 0.824.
- Wall time 98 s.

| lambda | cell | kind | towards | strength | at_max | runs | p_reject | p_reject_lo | p_reject_hi | n_reject | mean_change_sd | confirms | not_shown | not_shown_opposite | both_further | both_closer | towards_named | agree_0 | agree_1 | agree_2 | agree_3 | p_equivalent_nonzero | p_equivalent | recalibrated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2000 | noise only | noise |  |  | False | 1000 | 0.6320 | 0.6017 | 0.6613 | 632 | -2.9020 | 0.9953 | 0.0047 | 0.0000 | 0.8829 | 0.0000 | 0.1171 | 0.0000 | 0.0063 | 0.1851 | 0.8085 | 0.0000 | 0.0010 | False |
| 0.2000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.0130 | 0.0076 | 0.0221 | 13 | 0.9955 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.2000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.0210 | 0.0138 | 0.0319 | 21 | 0.0924 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0040 | 0.0040 | False |
| 0.2000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 1.0000 | 0.9962 | 1.0000 | 1000 | -7.9693 | 0.4130 | 0.5870 | 0.0000 | 0.1670 | 0.0000 | 0.8330 | 0.0000 | 0.0050 | 0.0740 | 0.9210 | 0.0000 | 0.0000 | False |
| 0.2000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 1.0000 | 0.9962 | 1.0000 | 1000 | -13.0906 | 0.0990 | 0.8990 | 0.0020 | 0.4380 | 0.0000 | 0.5620 | 0.0000 | 0.0000 | 0.0230 | 0.9770 | 0.0000 | 0.0000 | False |
| 0.2000 | uniform | shape |  | 0.0112 | False | 1000 | 0.8070 | 0.7814 | 0.8303 | 807 | -3.3779 | 0.9591 | 0.0409 | 0.0000 | 0.8055 | 0.0000 | 0.1945 | 0.0000 | 0.0161 | 0.2045 | 0.7794 | 0.0000 | 0.0000 | False |
| 0.2000 | top_to_neighbours | shape |  | 0.0211 | False | 1000 | 0.7890 | 0.7626 | 0.8132 | 789 | -3.3336 | 0.9696 | 0.0304 | 0.0000 | 0.8226 | 0.0000 | 0.1774 | 0.0000 | 0.0114 | 0.1825 | 0.8061 | 0.0000 | 0.0000 | False |
| 0.2000 | neighbours_to_top | shape |  | 0.5750 | False | 1000 | 0.7970 | 0.7710 | 0.8208 | 797 | -7.4123 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | False |
| 0.2000 | central | shape |  | 0.0805 | False | 1000 | 0.7880 | 0.7616 | 0.8122 | 788 | -3.7031 | 0.9201 | 0.0799 | 0.0000 | 0.9391 | 0.0000 | 0.0609 | 0.0000 | 0.0165 | 0.1421 | 0.8414 | 0.0000 | 0.0000 | False |
| 0.2000 | extremity | shape |  | 0.0446 | False | 1000 | 0.7970 | 0.7710 | 0.8208 | 797 | -3.3806 | 0.9762 | 0.0238 | 0.0000 | 0.9046 | 0.0000 | 0.0954 | 0.0000 | 0.0088 | 0.2773 | 0.7139 | 0.0000 | 0.0000 | False |
| 0.2000 | along shape towards GB | migration_shape | GB | 0.2000 | True | 1000 | 0.2240 | 0.1992 | 0.2509 | 224 | 1.5962 | 0.0000 | 0.9688 | 0.0312 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0045 | 0.0446 | 0.9509 | 0.0000 | 0.0000 | False |
| 0.2000 | along shape towards US | migration_shape | US | 0.0207 | False | 1000 | 0.8110 | 0.7856 | 0.8341 | 811 | -3.3426 | 0.9864 | 0.0136 | 0.0000 | 0.7891 | 0.0000 | 0.2109 | 0.0000 | 0.0025 | 0.1443 | 0.8533 | 0.0000 | 0.0000 | False |
| 0.2000 | towards GB public | migration_public | GB | 0.9000 | True | 1000 | 0.1010 | 0.0838 | 0.1212 | 101 | 0.9255 | 0.0000 | 0.9604 | 0.0396 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0297 | 0.9703 | 0.0000 | 0.0000 | False |
| 0.2000 | towards US public | migration_public | US | 0.0255 | False | 1000 | 0.8100 | 0.7845 | 0.8331 | 810 | -3.3421 | 0.9864 | 0.0136 | 0.0000 | 0.7889 | 0.0000 | 0.2111 | 0.0000 | 0.0025 | 0.1444 | 0.8531 | 0.0000 | 0.0000 | False |
| 0.5000 | noise only | noise |  |  | False | 1000 | 0.0240 | 0.0162 | 0.0355 | 24 | -0.7126 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0090 | False |
| 0.5000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 0.3740 | 0.3445 | 0.4044 | 374 | 4.0957 | 0.0160 | 0.9786 | 0.0053 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0775 | 0.8904 | 0.0321 | 0.0000 | 0.0000 | False |
| 0.5000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.2370 | 0.2117 | 0.2643 | 237 | 2.0851 | 0.0084 | 0.9873 | 0.0042 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0591 | 0.4177 | 0.5232 | 0.0000 | 0.0000 | False |
| 0.5000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.6750 | 0.6453 | 0.7033 | 675 | -4.5406 | 0.0281 | 0.9630 | 0.0089 | 0.0519 | 0.0000 | 0.9481 | 0.0074 | 0.2667 | 0.6978 | 0.0281 | 0.0000 | 0.0000 | False |
| 0.5000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.8980 | 0.8777 | 0.9153 | 898 | -7.6908 | 0.0011 | 0.9376 | 0.0612 | 0.8753 | 0.0000 | 0.1247 | 0.0000 | 0.3096 | 0.6882 | 0.0022 | 0.0000 | 0.0000 | False |
| 0.5000 | uniform | shape |  | 0.2525 | False | 1000 | 0.7980 | 0.7720 | 0.8217 | 798 | -6.4233 | 0.0000 | 0.7920 | 0.2080 | 0.9812 | 0.0000 | 0.0188 | 0.0000 | 0.2895 | 0.7068 | 0.0038 | 0.0000 | 0.0000 | False |
| 0.5000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -18.9442 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | neighbours_to_top | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -3.0043 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | central | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -2.8804 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.5000 | extremity | shape |  | 0.9000 | True | 1000 | 0.2960 | 0.2685 | 0.3250 | 296 | -2.7654 | 1.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.6284 | 0.3716 | 0.0000 | 0.0000 | False |
| 0.5000 | along shape towards GB | migration_shape | GB | 0.1686 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | 3.7941 | 0.2687 | 0.7312 | 0.0000 | 0.3350 | 0.0000 | 0.6650 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.5000 | along shape towards US | migration_shape | US | 0.1152 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | -3.7084 | 0.6750 | 0.3250 | 0.0000 | 0.1562 | 0.0000 | 0.8438 | 0.0000 | 0.0025 | 0.0525 | 0.9450 | 0.0000 | 0.0000 | False |
| 0.5000 | towards GB public | migration_public | GB | 0.4462 | False | 1000 | 0.8000 | 0.7741 | 0.8236 | 800 | 3.9906 | 0.4900 | 0.5100 | 0.0000 | 0.1750 | 0.0000 | 0.8250 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | True |
| 0.5000 | towards US public | migration_public | US | 0.2144 | False | 1000 | 0.7960 | 0.7699 | 0.8198 | 796 | -3.8173 | 0.5377 | 0.4623 | 0.0000 | 0.0854 | 0.0000 | 0.9146 | 0.0000 | 0.0101 | 0.1420 | 0.8480 | 0.0000 | 0.0000 | False |
| 0.8000 | noise only | noise |  |  | False | 1000 | 0.0850 | 0.0693 | 0.1039 | 85 | 1.3814 | 0.9412 | 0.0588 | 0.0000 | 0.7412 | 0.0000 | 0.2588 | 0.0000 | 0.0000 | 0.1176 | 0.8824 | 0.0000 | 0.0130 | False |
| 0.8000 | tempering T=0.6 | tempering |  | 0.6000 | False | 1000 | 1.0000 | 0.9962 | 1.0000 | 1000 | 9.2774 | 0.0150 | 0.9740 | 0.0110 | 1.0000 | 0.0000 | 0.0000 | 0.0060 | 0.1140 | 0.5460 | 0.3340 | 0.0000 | 0.0000 | False |
| 0.8000 | tempering T=0.8 | tempering |  | 0.8000 | False | 1000 | 0.9330 | 0.9158 | 0.9469 | 933 | 4.6385 | 0.0236 | 0.9721 | 0.0043 | 1.0000 | 0.0000 | 0.0000 | 0.0054 | 0.0472 | 0.4223 | 0.5252 | 0.0000 | 0.0000 | False |
| 0.8000 | tempering T=1.25 | tempering |  | 1.2500 | False | 1000 | 0.0080 | 0.0041 | 0.0157 | 8 | -0.9679 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | tempering T=1.6 | tempering |  | 1.6000 | False | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | -1.1236 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | uniform | shape |  | 0.9000 | True | 1000 | 0.0000 | 0.0000 | 0.0038 | 0 | 3.4143 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | n < 50 | 0.0000 | 0.0000 | False |
| 0.8000 | top_to_neighbours | shape |  | 0.9000 | True | 1000 | 0.2380 | 0.2126 | 0.2654 | 238 | 25.7383 | 0.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | False |
| 0.8000 | neighbours_to_top | shape |  | 0.2691 | False | 1000 | 0.7960 | 0.7699 | 0.8198 | 796 | 4.1835 | 0.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0075 | 0.0754 | 0.6834 | 0.2337 | 0.0000 | 0.0000 | False |
| 0.8000 | central | shape |  | 0.9000 | True | 1000 | 0.4480 | 0.4174 | 0.4790 | 448 | 7.1115 | 0.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.2768 | 0.7232 | 0.0000 | 0.0000 | False |
| 0.8000 | extremity | shape |  | 0.4817 | False | 1000 | 0.7860 | 0.7595 | 0.8103 | 786 | 4.5597 | 0.0000 | 1.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.3244 | 0.6756 | 0.0000 | 0.0000 | False |
| 0.8000 | along shape towards GB | migration_shape | GB | 0.1037 | False | 1000 | 0.8210 | 0.7960 | 0.8435 | 821 | 3.6490 | 0.6309 | 0.3691 | 0.0000 | 0.3642 | 0.0000 | 0.6358 | 0.0000 | 0.0000 | 0.0171 | 0.9829 | 0.0000 | 0.0000 | False |
| 0.8000 | along shape towards US | migration_shape | US | 0.2000 | True | 1000 | 0.5480 | 0.5170 | 0.5786 | 548 | -3.0161 | 0.2208 | 0.7792 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0511 | 0.4307 | 0.5182 | 0.0000 | 0.0000 | False |
| 0.8000 | towards GB public | migration_public | GB | 0.1777 | False | 1000 | 0.8240 | 0.7992 | 0.8464 | 824 | 3.7530 | 0.7682 | 0.2318 | 0.0000 | 0.2027 | 0.0000 | 0.7973 | 0.0000 | 0.0000 | 0.0073 | 0.9927 | 0.0000 | 0.0000 | False |
| 0.8000 | towards US public | migration_public | US | 0.9000 | True | 1000 | 0.6110 | 0.5804 | 0.6407 | 611 | -4.3707 | 0.0000 | 0.8036 | 0.1964 | 0.8854 | 0.0000 | 0.1146 | 0.0000 | 0.3453 | 0.5990 | 0.0556 | 0.0000 | 0.0000 | False |

