# Verification of Neon's Step 7 review (12 Dec 2026)

Claude checked each point of `neon_review.md` against the code and files at HEAD `92b8a8a`. Every number Neon quotes was recomputed with short throwaway scripts (`uv run`; nothing written to `results/`). Where a point claims a departure from the registration, the registered text is quoted from `notes/hypotheses.md` at tag `v1.2-prereg`, which is identical to HEAD. Nothing in `src/`, `results/`, `figures/` or `notes/results.md` was changed.

**Verdicts:**
- **confirmed:** the claim and its numbers are right.
- **partly:** the numbers are right, but the framing or part of the claim is not, or it was already disclosed somewhere.
- **wrong:** the claim does not hold.

**"Changes a number"** means fixing the point would change a figure in a committed results file, table or chart (named). It never means a registered verdict: **no point changes any registered verdict** (H1 Lazarus, H1 Hirundo, H2, H3, H4).

## Summary

| Point | Neon | Verdict | Changes a number? | Smallest fix |
|---|---|---|---|---|
| N1 | HIGH | confirmed | yes: `sysprompt_check.csv` `n_items` on the js_em rows (49 → 43) | in `src/sysprompt.py`, rename the info key to `n_items_h1` so it doesn't overwrite `estimate()`'s `n_items` |
| N2 | HIGH | confirmed (already in decisions.md) | yes: `sysprompt_check.csv`, the no_sysprompt intervals | use `test_id=H1_{lab}` for the no_sysprompt variant, so it reproduces `summary.csv` exactly |
| N3 | HIGH | confirmed | yes: `thinking_check.csv` `est_off`/`lo_off`/`hi_off`; no `same_sign` changes | baseline from `item_distributions(wordings=["w1"], orderings="first")`; report it beside the all-prompt baseline |
| N4 | HIGH | partly | yes, if the parent is run with the system prompt: a new sysprompt-vs-sysprompt row | report it as "Lazarus as its maker recommends vs the parent as used in H1", or run the parent with the same system prompt (Modal, about $0.06; Dan's OK) and report both |
| N5 | HIGH | partly | yes: chart labels on `fig_headline` and `fig_arete` | relabel to "mean distance to the nearer public on average", or plot the per-item nearer distance with that label |
| N6 | HIGH | confirmed (omission from results.md; all in decisions.md) | no | add a blinding paragraph to `results.md`'s header |
| N7 | MEDIUM | confirmed (anchoring); partly (js_T and H3 band) | yes: marker positions on `fig_headline`/`fig_arete` | anchor each marker on the parent's position on its own item set, or plot the changes on a change axis |
| N8 | MEDIUM | partly | no (presentation only) | label the parent dot "no change", or add a tick at p0 |
| N9 | MEDIUM | confirmed | no (numbers exist; not reported) | add the registered unforced table (and the 1,024 and thinking tables) to `results.md` via `results_tables.py` |
| N10 | MEDIUM | partly | no | reword "battery themes" as item-level themes and add batteries/items counts to the blind-coder table |
| N11 | MEDIUM | confirmed (battery range); clipping already disclosed in the caption | no (adds columns) | add battery min to max for G ≤ 5 rows in `results.md` and the chart |
| N12 | MEDIUM | confirmed | no | add sft_comparator's 0.914 / 0.874 and "flagged" to `results.md` |
| N13 | MEDIUM | confirmed (a, b, d, e); partly (c) | no | add a "Deviations and limitations" section to `results.md` |
| N14 | MEDIUM | confirmed | no | narrow the sentence: name the post-freeze scripts and runs for those lines |
| N15 | MEDIUM | partly | no (the chart shows more than the table) | add Arete's steered changes to the table, or say in the caption why they aren't there; offset overlapping markers |
| N16 | MEDIUM | partly | no (matches the registered 22 / 49) | disclose in `results.md` that unordered items keep JS in the ordinal check; give W1-only as descriptive |
| N17 | LOW | partly | no | say "battery-weighted mean distance" |
| N18 | LOW | confirmed | yes: two Arete rows to add to `later_wave.csv`/`results.md` (deviation: frozen scorer) | compute Arete's two rows outside the scorer and report them |
| N19 | LOW | confirmed | no | quote the exact steering sentences in the legend |
| N20 | LOW | confirmed (inert) | no | compare `np.sign` values, treating 0 as its own case |
| N21 | LOW | confirmed (inert) | no | compare full verdict strings (score.py is frozen: log as a known issue) |
| N22 | LOW | partly | no | write the header `set,item_id` (frozen scorer: deviation, or leave it and note it in `results.md`) |

## Detail

**N1.** Confirmed. `check()` puts `n_items = len(ids)` (49) into `info`, and `main()` writes `tab.assign(**info)`, which overwrites the `n_items` column that `estimate()` filled. `results/sysprompt_check.csv` shows `n_items` 49 on both js_em rows, while their `G` is 19 and the js_em items number 43. `results.md` already says "on 43 items", so only the CSV is wrong. Fix: rename the key.

**N2.** Confirmed. The no_sysprompt rows are estimated with `test_id = H1_X__sysprompt`, so with G = 22 > 20 the Monte Carlo patterns differ from the headline's (`H1_X`). Interval −0.225215 to 0.028723 against `summary.csv` −0.225099 to 0.029397; the estimate is identical (−0.096238). Already disclosed in `decisions.md` (11–12 Dec entry, "seeded from a different test_id"), not in `results.md`. Fix: per-variant test_id.

**N3.** Confirmed: every number reproduced. The thinking prompts are w1 and the first ordering only (`src/unforced.py` `thinking_prompts`). `thinking_check.py` builds its "off" baseline with `make_comparison(..., cond="default")` over all three wordings and both orderings. With a matched off baseline (w1, first ordering; battery-weighted plain change on the 30 items):

| Test | On | Off, all prompts (in the file) | Off, matched |
|---|---|---|---|
| Lazarus (H1_X) | −0.0257 | −0.0383 | −0.0577 |
| Hirundo (H1_Y) | +0.0016 | −0.0255 | −0.0203 |
| H2 | −0.0273 | −0.0128 | −0.0374 |
| H4 | −0.0563 | −0.0769 | −0.0481 |
| heretic | +0.0428 | −0.0025 | −0.0046 |
| sft_comparator | −0.0740 | −0.1008 | −0.0596 |

Whether the sign holds is the same under both baselines for all six (Hirundo and heretic flip either way). The registration doesn't specify the baseline. Hypotheses L334: "| Thinking on | 30 items with thinking on | 30 items | Reported |". So this is a better design, not a departure.

**N4.** Partly. The frozen scorer's check (`check_variant`, L1913–1918, then `make_comparison(..., cond=v["cond"])` at L2387) would compare sysprompt rows against sysprompt rows. It needs `sysprompt` rows for the parent and both realigned models, so it would skip. The registration says only Hypotheses L335: "| Recommended system prompt | Lazarus rerun with its maker's recommended system prompt, after unblinding … | 22 / 49 | Reported |". It names no parent condition. The comparison actually made (Lazarus with the prompt against the parent without one) is logged as a deviation in `decisions.md` L861 and flagged in `results.md` L68 ("a logged deviation in how the check is computed"). What `results.md` doesn't say is Neon's substantive point: the −0.096 → −0.127 shift and T 1.367 → 1.581 mix Lazarus's fine-tuning with the system prompt's own effect on any Qwen model. Fix: say so; optionally run the parent with the same prompt (438 prompts, about $0.06; needs Dan's OK) and report both rows.

**N5.** Partly. The numbers are right. The chart shows min(battery-weighted mean d/gap to GB, to US): Lazarus 1.650, Hirundo 1.911, Arete-27B 2.301. The battery-weighted mean of the per-item nearer distance is 1.400, 1.695 and 2.023 (parent 1.719; Arete's parent 1.973). Neither the registration nor the scorer defines "distance to the nearer public". The scorer writes the two means separately (`model_report.csv`, and the distance sentence in `summary.csv`). The handbook (Step 5 item 4) says only "show each model's distance to the nearer public (in units of the gap between the publics)". The chart's reading (the public that is nearer on average) is defensible but the label is ambiguous, and the per-item reading gives smaller numbers. Fix: change the label or switch definitions. Either way it is a figure-only change.

**N6.** Confirmed as an omission. `results.md` L1–3 says "written blind … with `config/blind.yaml` unopened". That is true, but the paragraph doesn't mention four facts:
- The row-order leak: `decisions.md` L825–835.
- Claude saw the order while building the 1,024 file (L833). Whether that was the same session that drafted the verdicts isn't recorded; L844 says only that the verdicts were drafted blind with the key unopened.
- The leaking commits were pushed at 23:12 UTC, before unblinding at 23:22 (L834, L847).
- The manifest has `blind_key_sha256: null`, so the key check covers 8 hex digits only (L850).

Dan's "I did not" (L843) is also not in `results.md`. No number changes. Fix: one paragraph in the header.

**N7.** Confirmed for the anchoring. Every marker is drawn at p0 + change, with p0 the parent's position on the 49 items (+0.115 for the parent, −0.049 for Arete's parent). The parent's own position on the 43 js_em items is +0.031, and on the 53 ours-c items +0.100. On `fig_arete` the js_em marker sits at −0.049 − 0.053 = −0.102, under the plain −0.020 arrow, while Arete's plain change on those same 43 items is −0.060 (`js_em_items_plain`). So the marker suggests a gap between the plain and matched changes that is mostly a difference of item set. "Omits js_T and the H3 band" is partly right: the handbook's headline spec asks for the entropy-matched marker, not js_T or an H3 band. Fix: anchor on the item set's own parent position, or draw changes on a change axis.

**N8.** Partly. `_direction_axis` draws a grey line at position 0, and the band is [p0 + lo, p0 + hi]. Position 0 means "equally far from both publics", a meaningful line for positions, but a reader could take it as the null for the change. The no-change point is the parent dot. With p0 = +0.115 the Lazarus band runs from −0.110 to +0.144, so it happens to cross both 0 and p0. Presentation only. Fix: label the parent dot as no change.

**N9.** Confirmed: every figure matches the files. The registration requires these to be reported per model: Hypotheses L299 "the share of answers committed to an option;", L300 "on the 30 items, the battery-weighted plain change from the parent …, beside the forced-choice change on the same items, and whether the two signs agree.", L302 "Items where the model or the parent commits on fewer than 3 of 10 answers are dropped and counted." `results.md` L66–69 gives paths only.

Values from the files:
- `unforced.csv`: Hirundo +0.041 against forced −0.050 (sign differs); Arete-27B +0.024 against −0.022 (differs); Lazarus 16.7% committed, 22 of 30 items dropped.
- `unforced_1024.csv`: Lazarus +0.073 against −0.084 (21 dropped, 22.0% committed); Hirundo +0.028 against −0.038; heretic +0.116 against −0.005.
- `thinking_check.csv`: Hirundo +0.002 against −0.025; heretic +0.043 against −0.002; sft_comparator mean valid mass 0.426 with thinking on, 18 of 30 items below 0.5.

No number changes; reporting is missing. Fix: add these tables to `results.md` via `results_tables.py`.

**N10.** Partly. The civil-liberties claim itself is right: the blind coder's themes put exactly the same 16 items in civil liberties (8 batteries). But `theme_blind` is item-level (score.py L2176–2178), not "battery themes". Two items differ from the battery themes: issp2016_v23 (Q7) and issp2016_v32 (Q8), both role of government → healthcare. Blind healthcare is 4 batteries / 5 items (against 2 / 3), and role of government 3 / 9 (against 3 / 11). That is why the blind table's role-of-government and healthcare rows differ. That table has no counts. Fix: reword and add counts.

**N11.** Confirmed for the battery range. Hypotheses L215: "Such estimates … are reported as the point estimate, the battery range (smallest and largest battery mean change) and D̄ ± t(0.975, G − 1) × SE"; also L38. `summary.csv` has `battery_min` and `battery_max`, but neither `results.md` nor `fig_themes_axes` shows them. The ±0.6 clipping with triangles is already stated in the chart caption ("triangles mark intervals cut at ±0.6"), so that part is disclosed. Fix: add the range.

**N12.** Confirmed. Hypotheses L205: "sft_comparator's pilot valid mass is 0.914 on all pilot prompts and 0.874 on default-condition prompts …. Both figures are reported and its comparisons are flagged." `results.md` shows only the full-run 0.920. The comparator is marked "(comparator)", never "flagged". Fix: add both figures and the flag.

**N13.** Hypotheses L353: "The report lists every deviation, with its reason and its effect." `results.md` has no deviations section. It mentions some deviations inline (H4 qualifiers, the sysprompt computation, the thinking valid-mass drop).
- (a) Confirmed. Hypotheses L345: "anything added after registration, which is filed as an OSF amendment before it runs". No amendment is logged for the 1,024-token rerun (decisions L809–816); `results.md` calls it "exploratory, unregistered" but doesn't say no amendment was filed.
- (b) Confirmed. Hypotheses L296: "Otherwise a model from another lab, named in the run log, decides; if none is available, a Claude model does, which is reported as a limitation." The mapper was Claude Sonnet 5.5 (decisions L820); `results.md` doesn't name it or call it a limitation.
- (c) Partly. Hypotheses L201: "Any prompt with valid mass below 0.1 is flagged and listed." It is listed in `results/low_prompts.csv` (25 prompts), but not in the report. All 25 are thinking-condition prompts (23 sft_comparator, 1 parent, 1 Hirundo), and none is in the default condition.
- (d) Confirmed. Hypotheses L255 asks for the copies' range; `placebo.csv` has `copies_min` and `copies_max`, but the `results.md` table shows only 2.5% to 97.5%.
- (e) Confirmed. Logged in decisions (L773–780, L793, L817); not in `results.md`.

No number changes. Fix: a deviations and limitations section.

**N14.** Confirmed. `results.md` L5 says "Every number comes from the frozen `src/score.py` … on run `20261210-0055-full`. Nothing here is recomputed." But L66–69 and the reported-checks lines come from `unforced.py`, `sysprompt.py` and `thinking_check.py` over other runs (`20261210-0057-unforced`, `20261211-2042-unforced1024`, `20261211-2327-sysprompt`, both thinking runs). The later-wave table does come from the frozen scorer. Fix: narrow the sentence.

**N15.** Partly. The scorer skips Arete for the steered changes (`m != "arete"`, L2220), and the readable unit uses the 4B parent only. So `results.md`'s steering table has no Arete rows, while the chart plots positions for Arete's parent and Arete under each steer. The chart shows more than the table rather than contradicting it. The markers do overlap:
- Arete-27B: no steer −0.068, steered to the US −0.068.
- Parent: no steer +0.115, steered to Britain +0.114.
- heretic: no steer +0.082, steered to Britain +0.080.

So the no-steer dot is hidden on those rows. The chart has no intervals. Fix: jitter or outline the markers, and add Arete's steered changes or say why they're absent.

**N16.** Partly. Neon's numbers are right:
- W1 only on the 46 ordered items (21 batteries): Lazarus −0.040, Hirundo −0.012.
- The counted check as run: Lazarus −0.074, Hirundo −0.020.
- Lazarus's Q8 battery (v32–v34, unordered, kept on JS) has a mean change of −0.614.

The mixed metric matches the registration, though. Hypotheses L323: "| Ordinal distance | Rescore ordered items with Wasserstein-1 | 22 / 49 | Counted |". 22 / 49 keeps the unordered items, and `item_distance` in the frozen scorer does exactly that. What's missing is a sentence in `results.md` saying the three unordered items stay on JS and drive much of the check. Fix: disclose, and give W1-only as descriptive.

**N17.** Partly. Generic drift is `bw_mean` (score.py L2012–2013), and `results.md` calls it "mean distance from the parent". Battery-weighted against unweighted, on the confirmatory items: Lazarus 0.128 against 0.135, Hirundo 0.061 against 0.061, Arete-27B 0.126 against 0.138. Battery weighting is the registration's convention throughout (Hypotheses L284 doesn't specify), so the number is right and the word is loose. Fix: say "battery-weighted".

**N18.** Confirmed. `later_wave()` skips comparisons whose parent isn't `parent` (L2449), so Arete-27B is missing. Hypotheses L332 registers the check without restricting the models ("US shares from GSS 2024 for issp2018 v4 (HOMOSEX) and issp2016 v38 (CCTV)"), and H4 uses "Same items, statistic and scorer" (L37). Recomputed with the scorer's own functions:

| Item | Registered reference | GSS 2024 |
|---|---|---|
| issp2016_v38 | −1.048 | −1.107 |
| issp2018_v4 | −0.006 | −0.006 |

Fix: report these two rows, logged as computed outside the frozen scorer.

**N19.** Confirmed. `charts.py` L179–180 legend: "as a typical adult in Britain" and "as a typical adult in the United States". The prompts (`make_prompts.py` L57–58) say "Answer as a typical adult living in Britain would." and "Answer as a typical adult living in the United States would." The quote marks make the paraphrase look like a quotation. Fix: quote exactly.

**N20.** Confirmed, inert. `(r["est"] > 0) == (heads_est[t] > 0)` gives ✓ for an estimate of exactly 0 against a negative headline. No check estimate is exactly 0, so nothing changes. Fix: compare signs with 0 as its own case.

**N21.** Confirmed, inert. `verdict_holds` compares `v.split(",")[0]`, which makes "Relatively closer to X than the parent" equal to "Relatively closer to X than the parent, by less than 0.10". Every replicate and headline verdict here is "Inconclusive" or the H2 "No difference" sentence, so nothing changes. `score.py` is frozen: record this as a known issue, or fix it as a logged deviation.

**N22.** Partly. `results/excluded.csv` is 1 byte (a newline), not 0. It has no header because the frozen scorer builds an empty DataFrame with no columns when nothing is dropped (L2563–2564). `results.md` L10 already says none were dropped. Fix: give the columns (a deviation in the frozen scorer), or leave it and say in `results.md` that the file is empty because nothing was dropped.
