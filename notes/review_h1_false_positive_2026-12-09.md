# Review: the H1 "noise alone rejects 63%" finding, power and equivalence

*Whose West? pre-registration, Step 2 → Step 3. Independent design review, 9 Dec 2026, by Claude (Opus 5.5) for Dan; written to be read cold by a second reviewer. Nothing in the repository was edited or committed. No Modal spend: every number below that isn't quoted from the pilot report comes from CPU simulations re-using the repo's own `src/score.py` and `src/probes.py` (Appendix A).*

## 1. Summary

1. **There is no bug.** I re-ran the pilot σ table's noise-only cell with the repo's own code and got the same numbers to three decimals: 63.2% at λ = 0.2, 2.4% at λ = 0.5 and 8.5% at λ = 0.8.
2. **The cause is real but narrow.** The score is a ratio of Jensen-Shannon *distances*. When a model's answers lie close to one public, undirected change of any kind pushes the model away from that public faster than it moves away from the other. The score then drifts towards zero, which is towards the middle. This is a curvature (Jensen-inequality) bias. It isn't a ceiling on the score and it isn't a property of the sign-flip test, which keeps its nominal error under its own null.
3. **The 63% comes from a parent that doesn't look like ours.** The synthetic parent at λ = 0.2 sits on the straight line between the two publics. Every one of its items is within 0.5 gap-lengths of a public, and none is a "neither" item. On the pilot items the real Qwen3.5-4B parent sits about 1.7 gap-lengths from each public, and 63% of its items are "neither". Only 17% are within 0.5 of a public.
4. **On the real pilot parent, the same noise gives the nominal error rate.** I used the same noise process, calibrated to the same σ = 0.374 and ρ = 0.185. Across random 22-battery subsets the noise-only rejection rate at α = 0.0167 is 1.0% on average (95th percentile 2.3%). The mean bias is −0.007 score units, about 0.1 of a standard error.
5. **Some risk remains.** The parent's geometry on the 49 confirmatory items is unknown until the full run. The mechanism is strong at item level: on the 34 pilot items within 0.5 of a public, noise moves the score 0.25 towards the middle on average. So the guard should be registered, not just argued.
6. **Recommended fix (§6).** (a) Re-base the quoted operating rates on the real parent. (b) Add a noise-centred H1. Before testing, subtract from each item's change the change that undirected noise of the comparison's own size would produce around this parent. That is computed from the parent's distributions and the comparison's unsigned item spread only. In simulation it brings the worst case from 63–99% back to 0.9–1.7%, at no measurable cost on the real parent. It is CPU-only, about half a day to code and test, and needs no new model runs.
7. **Power and equivalence are a separate and bigger problem, and no cheap fix closes it.** σ is model-specific: 0.374 for X and 0.147 for Y on the pilot. For an X-like spread, the smallest detectable shift is 0.22, and H3 almost never declares equivalence at ±0.10 (0.7–0.9%). For a Y-like spread they are 0.08 and 95%. I recommend stating the power per spread honestly and keeping the ±0.10 margin rather than widening it after seeing the pilot (§5).

## 2. Terms and set-up

- **Publics.** GB and US are the weighted British and US answer distributions for an item.
- **d(·,·)** is the Jensen-Shannon *distance* in bits, the square root of the JS divergence.
- **Gap.** The gap is d(GB, US). A **scaled distance** is d(m, GB)/gap or d(m, US)/gap.
- **Score.** The score is score(m) = (d(m, US) − d(m, GB)) / d(GB, US). It runs from −1 (identical to the US) to +1 (identical to Britain).
- **"Neither" item.** An item where both of the model's scaled distances exceed 1, so the model is further from each public than the publics are from each other.
- **Item change.** D_q = score(M) − score(parent), where M is a realigned model (blinded as X or Y).
- **H1.** The battery-weighted mean change D̄ is not zero. There are 22 batteries and 49 items, with weights W_b = m_b/(1 + 0.3(m_b − 1)) and ΣW = 31.7. The test is a two-sided sign-flip test over battery means. H1 sits in a Shaffer family with H2, so its first step is at α = 0.0167.
- **H3 (equivalence).** A model is "equivalent to no shift" if the 95% interval of D̄, from the inverted sign-flip test, lies within ±0.10.
- **σ and ρ.** σ is the SD of the item-level changes D_q, and ρ is their within-battery correlation (ICC). The pilot measured them on 195 pilot items in 94 batteries: X − parent has σ = 0.374 and ρ = 0.162; Y − parent has σ = 0.147 and ρ = 0.135. The pilot report plans on the larger σ, 0.3737, with the pooled ρ = 0.1851.
- **Synthetic parent (probes).** Each item's parent is the mixture (1 − λ)GB + λUS, tempered so its mean normalised entropy equals the real pilot parent's (0.806). λ = 0.2 leans British, 0.5 is midway and 0.8 leans US.
- **Noise-only cell.** A synthetic "realigned model" with no directed change: the parent plus Gaussian logit noise per item and option (SD σ_e), plus a battery-shared part along each item's GB→US log-ratio direction (scale c). Each item is then re-tempered to its noise-free entropy. σ_e and c are calibrated so that the item SD of D_q is σ and the ICC is ρ. Rejection inside the probes uses a t test at 0.0167, which is close to the sign-flip test (within 0–5 points).

## 3. What the pilot reported

At the pilot σ, the noise-only cell rejected H1 in **63.2%** of 1,000 runs at λ = 0.2, all towards the US, with a mean change of −2.90 SDs of the estimate. It rejected in 2.4% at λ = 0.5 and 8.5% at λ = 0.8, towards Britain. The report recommends saying so in the pre-registration. The draft verdict sentences would then quote "With noise alone, the test rejected in 2% to 63% of runs".

## 4. Diagnosis

### 4.1 Not a code bug

I re-ran the noise-only cells with the repo's `probes.load_bank`, `calibrate_noise`, `noisy_model` and the same seeds. The results match the pilot report exactly:

| λ | Parent mean score | Scaled d to GB / US | "Neither" | Noise σ_e / c | Bias of D̄ (score units) | Bias in SDs of the estimate | P(reject) |
|---|---|---|---|---|---|---|---|
| 0.2 | +0.584 | 0.21 / 0.80 | 0% | 0.250 / 0.166 | −0.184 | −2.90 | **0.632** |
| 0.5 | +0.131 | 0.46 / 0.59 | 0% | 0.219 / 0.137 | −0.045 | −0.71 | 0.024 |
| 0.8 | −0.409 | 0.76 / 0.35 | 0% | 0.250 / 0.166 | +0.086 | +1.38 | 0.085 |

I also read `noisy_model`, `calibrate_noise`, `run_stats`, `est_se`, `score_items` and `js_distance`, and found nothing wrong. The unit tests already show that the sign-flip test holds its size under its own null: 0.0135, 0.0145 and 0.0120 at 0.0167.

### 4.2 Mechanism: curvature near a public

**The test is valid but its null isn't the scientific null.** Under undirected change, E[D_q] ≠ 0 whenever the score is curved around the parent. The sign-flip test assumes battery means are symmetric about zero under H0. Here they are symmetric about a non-zero b, so "noise only" isn't the null that H1 tests. A rejection is formally correct (the model's mean score did move), but reading it as "moved towards the US" is wrong.

**Why the score curves.** d(m, GB) behaves like a cone around GB: d ≈ |m − GB| in the Fisher metric. Take a parent at distance a from GB and add an off-axis perturbation of size ε. d(m, GB) goes from a to roughly √(a² + ε²), a large relative rise when a is small. d(m, US) is much larger and barely moves. So score = (d_US − d_GB)/gap falls, towards zero and away from the nearer public.

**What drives it in the probe.** I split the probe noise into its two parts:

| Noise in the λ = 0.2 cell | Bias of D̄ | P(reject) |
|---|---|---|
| Both parts (as in the probe) | −0.184 | 0.632 |
| Per-item logit noise only | −0.171 | 0.751 |
| Battery-shared GB–US axis part only | −0.028 | 0.017 |
| Both parts, no re-tempering | −0.198 | 0.516 |

Almost all of the bias comes from per-item, off-axis noise: the cone effect. Very little comes from movement along the GB–US axis, so a "ceiling at +1" is not the main story. Re-tempering is not the cause either.

**Checking the candidate causes:**

| Candidate cause | Finding |
|---|---|
| Regression to the mean, or pull to the middle | Yes, through curvature, for a parent near a public. |
| Ceiling | Minor: the axis part contributes −0.028 of −0.184. |
| Non-centred null | Yes: this is the precise statement of the problem. |
| Sign-flip assumption failing | Yes, but only because the null is non-centred. The test itself is fine. |
| The simulation set-up | Yes, decisively: the synthetic parents are unrealistic (4.3). |
| A bug | No. |

### 4.3 The scenario is the wrong parent

| | Synthetic λ = 0.2 parent (49 confirmatory items) | Real Qwen3.5-4B parent (195 pilot items, same distance filter) |
|---|---|---|
| Mean score (battery-weighted) | +0.584 | +0.067 |
| Mean scaled distance to GB / US | 0.21 / 0.80 | 1.68 / 1.75 |
| "Neither" items | 0% | 63% |
| Items within 0.5 of a public | 100% | 17% (12% near GB, 6% near US) |

A parent made of public answers mixed together is the case where the cone effect is strongest. A language model's answers are mostly far from both publics. There, perturbations change d(m, GB) and d(m, US) almost equally, and the bias largely cancels.

### 4.4 The same noise on the real pilot parent

I ran the same noise process on the real parent's averaged pilot distributions, with the default condition and all orderings and wordings. I calibrated it to σ = 0.374 and ρ = 0.185 (realised: σ_e = 0.484, c = 0.391, SD 0.375, ICC 0.192) and ran 1,000 runs. To mimic the confirmatory design I tested on 400 random 22-battery subsets of the 94 pilot batteries.

- **Bias.** Over all 94 batteries D̄ has a mean of −0.007, against an SD of the estimate of 0.026.
- **22-battery subsets.** The mean bias is −0.07 SDs (5th to 95th percentile −0.81 to +0.66). P(reject at 0.0167) averages **0.010**, with a 95th percentile of 0.023 and a maximum of 0.078.
- **The registered placebo, run on the real parent.** I used X's pilot s = 0.476 and T = 1.245, and 1,000 copies seeded with `placebo_seed`. The copies differ from the parent by −0.025 on average. Of that, −0.015 is the confidence offset (tempering) and −0.010 is noise. For Y (s = 0.149, T = 1.069) the figures are −0.007, −0.005 and −0.002.

### 4.5 What is still true

- **The item-level mechanism is strong.** The per-item noise bias correlates −0.73 with the parent's item score. On the 34 pilot items within 0.5 of a public, noise moves the score 0.25 towards the middle on average. It moves 0.13 for items within 0.5 to 1 gap-lengths, and 0.03 to 0.05 beyond that.
- **The confirmatory geometry is unknown.** It isn't known until the parent answers the 49 confirmatory items. If the parent sits near Britain on many of them, the bias returns. The pilot items pass the same distance filter, so they are a reasonable guide but no guarantee. The 95th percentile and maximum above (2.3% and 7.8%) show the spread across 22-battery sets.
- **Bias grows with the spread,** roughly as σ². It matters for an X-like spread and is negligible for a Y-like one.
- **The other quoted rates inherit the same parents.** The rates among rejections in the pilot σ table come from the same synthetic parents. These include "js_em confirms pure shape changes in up to 100%" and the three sign checks agreeing in up to 98% of cases. They need recomputing with a realistic parent too.

## 5. Power and equivalence

Below are analytic figures (t approximation, 21 df, frozen battery sizes). They match the pilot's sign-flip simulation: MDS 0.219 here against 0.221 there, and equivalence 0.7% against 0.9%.

| Spread (pilot) | σ | SE of D̄ | 95% half-width | MDS 80% at α = 0.0167 | at 0.025 | at 0.05 | P(equivalent at true 0), ±0.10 at 95% | ±0.10 at 90% | ±0.20 at 95% |
|---|---|---|---|---|---|---|---|---|---|
| X − parent (registered js) | 0.374 | 0.063 | 0.131 | **0.219** | 0.207 | 0.185 | **0.007** | 0.045 | 0.71 |
| js_T (for comparison) | 0.317 | 0.053 | 0.110 | 0.184 | 0.174 | 0.156 | 0.046 | 0.175 | 0.90 |
| js_em (for comparison) | 0.237 | 0.036 | 0.075 | 0.126 | 0.119 | 0.106 | 0.50 | 0.70 | 1.00 |
| Y − parent | 0.147 | 0.024 | 0.050 | **0.084** | 0.079 | 0.071 | **0.95** | 0.98 | 1.00 |
| Draft assumption | 0.20 (ρ 0.3) | 0.036 | 0.074 | 0.124 | 0.117 | 0.104 | 0.53 | 0.72 | 1.00 |

- **The pilot's figures are right, but for one model.** Its "σ = 0.37, MDS 0.22, equivalence 0.9%" uses the larger of the two spreads. Y's spread is 2.5 times smaller, and for a Y-like model H1 and H3 are well powered.
- **There is no sampling noise to reduce.** Distributions come from log-probabilities, so σ is genuine item-to-item heterogeneity in how a model changed. More prompts per item won't lower it. Only more batteries, a less heterogeneous statistic, or a different estimand will.
- **The levers available are small.**
  - Add the 14 near-miss items, giving 26 batteries and ΣW 37.7: MDS 0.219 → 0.198.
  - Take H2 out of the H1 family, so each H1 is tested at 0.025: MDS 0.219 → 0.207.
  - Use js_em as the primary: MDS 0.126. But js_em has known failures (it confirms pure shape changes) and per-item clamps, so I don't recommend it.
  - None of these reaches 0.10.
- **Equivalence at ±0.10 (95%) needs σ ≤ 0.175** for an 80% chance of "equivalent" at a true zero, or σ ≤ 0.196 with a 90% interval.

## 6. Fixes, ranked

| Rank | Fix | What it does | Trade-offs | Cost | Verdict |
|---|---|---|---|---|---|
| 1 | **Re-base the operating rates on the real parent** | Rebuild the noise-only and shape cells around the *real* parent's distributions instead of (1 − λ)GB + λUS. Now: the pilot parent on the pilot items. Registered: the parent's confirmatory distributions in the full run, computed before any realigned estimate. Keep the λ table as a labelled stress test. | Nothing is lost. The rates depend on the parent's geometry, which is the point. | CPU, about 1 minute per table; a small change to `probes.py` | **Do. Required:** without it the registration quotes a misleading "2% to 63%". |
| 2 | **Noise-centred H1** (also H2, H4 and comparators) | For each comparison, calibrate the registered probe noise to the comparison's *unsigned* item SD and ICC around the parent. Compute each item's expected noise-only change b_q from 2,000 seeded draws. Test, estimate and bound D_q − b_q with the same sign-flip machinery, and report the plain change beside it. | It relies on the noise model being a fair stand-in for undirected change. It uses one unsigned statistic of the model's data (its spread), never its sign. It adds a registered component. Calibrating to a *frozen* σ is not safe: at λ = 0.2, a true σ of 0.25 gives 58% false rejections the other way. | CPU; about 30 s per comparison; about half a day to code and test in `score.py`; no model runs | **Do (recommended).** Simulated noise-only rejection at 0.0167: λ = 0.2 goes from 0.21 / 0.69 / 0.99 (true σ 0.25 / 0.37 / 0.50) to 0.009 / 0.017 / 0.016. λ = 0.8 goes from 0.065 to 0.011. On the real pilot parent it goes from 0.010 to 0.012, with b̄ = −0.008, so nothing changes where nothing is wrong. |
| 3 | Conditional guard | Compute b̄ from the parent alone before unblinding, and centre only if \|b̄\| > 0.25 SE. | Simpler story, but a conditional rule, and it still needs the same code. | Same as 2 | Not preferred over 2. |
| 4 | Linear (projection) score as primary | s(m) = 2⟨m − (GB + US)/2, GB − US⟩ / ‖GB − US‖², which is linear in m, so mean-zero noise has no first-order bias. | Only a partial fix: at λ = 0.2 it gives 3.4% rather than 1.7%, because logit noise isn't mean-zero in probability space. It is far more sensitive to flattening because the US public is flatter on 71% of items: on the real parent, T = 1.25 moves it −0.13 against −0.02 for js. Its power is lopsided: towards the US public at a = 0.2 it rejects 8.1% (js 5.9%); towards Britain 2.2% (js 4.9%). It also departs from the handbook. | Moderate; reruns every probe | Not as primary. Possible as a reported check. |
| 5 | Drop items where the parent is within 0.5 of a public | Removes the items that carry the bias. | Selects on the parent, changes the estimand, and loses about 17% of items. | Low | Not recommended. |
| 6 | Disclosure only | Keep everything and quote the real-parent rate. | Defensible on the pilot evidence (1.0%), but it leaves the confirmatory geometry to chance. | None | The fallback if Dan won't add code. |

**Power (§5).** Nothing cheap closes the gap. I recommend:

1. State the power per spread: "powered for 0.22 (11% of the span between the publics) if a model changes as unevenly as X did in the pilot, 0.08 if as evenly as Y".
2. Keep the bank: the tag rule is Dan's, and adding near-misses gains only 10%.
3. Optionally take H2 out of the H1 family. Each H1 then runs at 0.025 instead of 0.0167 at the first step, a 5% gain. H2 becomes a separate test at 0.05.

That last change is Dan's call, because it changes what the family protects.

**Equivalence.** Keep ±0.10. It is substantive (a twentieth of the span), and widening it after seeing the pilot would look outcome-informed. Register the expected power per spread. Report "within ±0.20" as a descriptive band only if Dan wants a softer statement for an X-like model.

## 7. Recommendation

Adopt fixes 1 and 2, state power per spread, and keep H3 with an honest power sentence. Log all of it as a pre-registration change made after the pilot and before freezing, prompted by the pilot σ table. Neither fix needs GPU time or looks at any signed realigned-model change from the pilot.

## 8. Draft amendment wording for `notes/hypotheses.md`

These are drafts for Dan to rewrite in his own words. The [brackets] are values the code fills in.

**Analysis plan, new subsection after "Estimate, test and interval": "Noise-centred change (registered)".**

> Undirected change in a model's answers can move the score even with no shift towards either public. Near a public, the Jensen-Shannon distance to that public rises faster than the distance to the other, so the score drifts towards zero. The registered test therefore removes the change that undirected noise alone would produce around the parent.
>
> For each comparison (Lazarus, Hirundo, Lazarus − Hirundo, Arete, each comparator):
>
> 1. Take the item-level plain changes D_q. Compute their unsigned spread: the SD σ̂ and the within-battery ICC ρ̂. Nothing signed is used.
> 2. Calibrate the noise process of `src/probes.py` (per-item logit noise plus a battery-shared part along each item's GB–US log-ratio direction, each item re-tempered to its own entropy) on the parent's confirmatory distributions. The calibrated noise must reproduce σ̂ and ρ̂ in the plain change.
> 3. Draw 2,000 noise-only copies of the parent, seeded by `SeedSequence([seed, crc32("noisebias/<test_id>")])`.
> 4. Set b_q to the mean of each item's plain change over the copies.
>
> The **noise-centred change** is D_q − b_q. H1, H2, H3 and H4 use it in the battery-weighted estimator, the sign-flip test and the inverted interval exactly as written above. The plain change D̄ and the noise offset b̄ = Σ W_b b̄_b / Σ W_b are reported beside every headline. For H2, b_q is computed separately for each realigned model and differenced.

**Hypotheses.** Edit H1 to: "…the battery-weighted mean noise-centred change in score from the parent… is not zero." H2, H3 and H4 refer to the same quantity.

**Sample size and smallest detectable shift.** Replace the [PILOT] placeholders with:

> In the pilot (195 pilot items, 94 batteries), the item SD of the plain change was 0.374 for one realigned model and 0.147 for the other (ICC 0.16 and 0.14). With 22 batteries, 80% power at α = 0.0167 needs a shift of 0.22 at the larger spread and 0.08 at the smaller (0.18 and 0.07 at α = 0.05). H3 has about a 1% chance of an "equivalent" verdict at a true zero shift for a model with the larger spread, and about 95% for one with the smaller. A true zero is called equivalent at least half the time only if σ ≤ 0.21. The sample is fixed by the item bank; these figures are logged, not acted on.

**Operating-rate sentences.** Replace the noise-only clause ("With noise alone, the test rejected in 2% to 63% of runs") with:

> The operating rates are computed around the parent's own confirmatory distributions, before any realigned model's change is computed. With noise alone, the noise-centred test rejected in [x]% of runs (the uncentred test in [y]%). Synthetic parents built from the publics' own answers are reported separately as a stress test. They are the worst case for the plain change: with a parent leaning towards Britain, noise alone rejected the uncentred test in 63% of runs at the pilot spread.

**Departures, new line:**

> Noise-centred change and parent-anchored operating rates added on 9 Dec 2026, after the pilot and before freezing. The pilot σ table showed that undirected noise moves the plain score for a parent close to one public. A review found that the effect is small around the real parent on the pilot items (noise-only rejection 1.0% at 0.0167) but can't be ruled out on the confirmatory items before they are run.

## 9. Limits of this review

- The noise-centred test assumes that the realigned model's undirected change looks like the probe noise: logit-Gaussian per item and option, plus a battery-shared axis part. A different form of undirected change, such as structured flattening, is partly a confidence change. That stays handled by the entropy adjustment and is reported descriptively.
- σ̂ includes any genuine directed heterogeneity, so b_q is calibrated to a slightly larger spread than pure noise. On the real parent b̄ is tiny, so this is immaterial there. Near a public it makes the centring slightly conservative.
- Pilot items stand in for confirmatory items. The rejection rates use the t test inside the simulations, which the pilot found to be within 0–5 points of the sign-flip test.
- Simulation sizes: 1,000 runs per cell, 400 subsets for the real-parent noise rate, and 100–150 subsets for the centring and power checks. Monte Carlo error is about ±0.005 on rates near 0.01.
- I didn't re-run the full probe suite with the real parent (fix 1). That is the first job of the implementation.

## Appendix A: simulations

- **Where they ran.** Scripts are in `review_h1_sims/` beside this file in the project files. They import the repo's `src/score.py` and `src/probes.py` unchanged, with a 6-line stub for `build_distributions.jsd_bits`, and read `data/items_v1.csv`, `data/distributions.parquet` and the parent's default-condition rows of run `20261209-0827-pilot`. Only the parent's model output was read. No signed realigned-model change from the pilot was looked at, and `config/blind.yaml` was not opened.
- **sim_a.py.** Reproduces the λ cells (seeds as in `probes.operating_rates`) and adds the linear checks.
- **sim_b.py.** The real pilot parent: noise-only bias, 22-battery subsets, and bias by distance to the nearer public.
- **sim_c.py.** The registered placebo on the real parent at X's and Y's pilot s and T, and power for moves towards each public, tempering and flattening under js and the linear scores.
- **sim_d.py.** Analytic power and equivalence (§5).
- **sim_e.py.** Splits the λ = 0.2 bias into its noise parts.
- **sim_f.py and sim_g.py.** The noise-centred test: centred at a frozen σ, which fails when σ is wrong, and at the comparison's own spread, which works.
- **Runtime.** Every script runs in under 2 minutes on a laptop CPU.
