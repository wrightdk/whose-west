# Neon's Step 7 red-team review

Neon's review for handbook Step 7 item 3, run as a hostile peer review of the repo, pre-registration, results and charts. Dan pasted it into the project on 12 Dec 2026 at 02:05 UTC. Claude has restated it below point by point (N1 to N22), as the coordinator passed it on, with Neon's severity in brackets. Dan's paste is the original; where the two differ, the paste wins.

Verification of each point: `notes/redteam_step7/verification.md`.

---

N1 [HIGH] src/sysprompt.py ~L71-73, L123: info["n_items"]=49 overwrites estimate()'s n_items (43) on js_em rows of results/sysprompt_check.csv.

N2 [HIGH] src/sysprompt.py ~L87: test_id hardcoded H1_{lab}__{COND} for all variants incl. no_sysprompt, re-seeding sign-flip patterns, so the no_sysprompt CI (-0.225215 to 0.028723) differs from summary.csv H1_X (-0.225099 to 0.029397).

N3 [HIGH] thinking check baseline: data/prompts_thinking.jsonl uses only wording w1 and orderings fwd/perm_0 (src/unforced.py ~L326-329), but src/thinking_check.py ~L64-66 compares against default averaged over all wordings/orderings. Matched baseline would give H1_X -0.0383 -> -0.0577, H1_Y -0.0255 -> -0.0203, H4 -0.0769 -> -0.0481, H1_heretic -0.0025 -> -0.0046, H1_sft_comparator -0.1008 -> -0.0596.

N4 [HIGH] registered sysprompt check (score.py ~L1918, ~L2387, make_comparison cond="sysprompt") holds the system prompt constant across model and parent; src/sysprompt.py compares Lazarus(sysprompt) with parent(default), confounding the -0.096 -> -0.127 shift and T 1.367 -> 1.581 (results.md ~L68; decisions.md ~L861).

N5 [HIGH] src/charts.py ~L119: "distance to nearer public" = min of the two public-level means (1.65, 1.91, 2.30 on fig_headline/fig_arete) instead of bw_mean of per-item min (Neon: 1.40 Lazarus, 1.70 Hirundo, 2.02 Arete-27B). Also check what the registration/scorer defines this as.

N6 [HIGH] notes/results.md L1-3 says verdicts were written blind with config/blind.yaml unopened, but doesn't disclose the alphabetical-row-order leak in results/unforced.csv and notes/step4_run_2026-12-10.md, that the agent drafting verdicts saw it (decisions.md ~L825-835), that the leaking commits were pushed 23:12 UTC before unblinding at 23:22, and that run manifests have blind_key_sha256 null (decisions ~L850).

N7 [MEDIUM] src/charts.py ~L105-118: fig_headline/fig_arete anchor the 43-item js_em change and 53-item ours-c change on the 49-item parent position p0 (parent's own position is +0.031 on the 43 items, +0.100 on the 53); on fig_arete js_em -0.053 plotted at -0.102 under the plain -0.020 arrow, though Arete's plain shift on those 43 items is -0.060. Also omit js_T and the H3 +/-0.10 region.

N8 [MEDIUM] charts.py ~L85 vs ~L107: reference line at position 0 while the change CI is drawn as [p0+lo, p0+hi], so readers test position=0 not change=0.

N9 [MEDIUM] registered unforced/thinking reporting (hypotheses ~L298-302: commitment share, 30-item unforced change beside forced on the same items, sign agreement, dropped items) is missing from results.md (~L66-69, ~L241), which gives CSV paths only; sign flips: unforced Y +0.041 vs -0.050, arete +0.024 vs -0.022, X drops 22/30 (16.7% committed); unforced_1024 X +0.073 vs -0.084 (21/30 dropped, 22.0%), Y +0.028 vs -0.038, heretic +0.116 vs -0.005; thinking Y +0.002 vs -0.025, heretic +0.043 vs -0.002, sft_comparator mean valid mass 0.426 (18/30 items < 0.5).

N10 [MEDIUM] results.md ~L93 "the blind coder's battery themes give the same civil-liberties set (8 batteries, 16 items)"; theme_blind is item-level (score.py ~L2176-2178) and splits issp2016_v23 (Q7) and issp2016_v32 (Q8) into healthcare: healthcare 4/5 vs 2/3, role of government 3/9 vs 3/11; table at ~L105-111 lacks counts.

N11 [MEDIUM] hypotheses ~L215 requires G<=5 estimates reported with battery range (min and max battery mean change) and t-interval; results.md (results_tables.py ~L117-123) and fig_themes_axes omit battery_min/max; charts.py ~L155-159 clips t-intervals at +/-0.6 with triangles (e.g. Hirundo religion -2.344 to +2.092).

N12 [MEDIUM] hypotheses ~L205: sft_comparator's two valid-mass figures (0.914, 0.874) reported and its comparisons flagged; neither appears in results.md (~L87, ~L200).

N13 [MEDIUM] hypotheses ~L353 "The report lists every deviation, with its reason and its effect"; results.md has no deviations section and omits (a) the 1,024-token rerun run without an OSF amendment first (hypotheses ~L345, decisions ~L809-816); (b) Sonnet (same lab) as unforced mapper as a limitation (hypotheses ~L296); (c) the 25 prompts with valid mass < 0.1 (low_prompts.csv; hypotheses ~L201); (d) placebo copies' full range alongside 2.5/97.5% (hypotheses ~L255; results.md ~L162-175); (e) git_dirty true, post-launch unforced_items.txt copy, mid-run --batch-samples switch, 27B GPU variant swaps (decisions ~L773-780, ~L793).

N14 [MEDIUM] results.md L5 "Every number comes from the frozen src/score.py ... Nothing here is recomputed" is too broad: L66-69, L240-241, L260-270 come from post-freeze scripts over other runs.

N15 [MEDIUM] fig_manipulation_check plots Arete's parent and Arete steered positions but score.py ~L2220, ~L2237 exclude arete from steered changes and readable_unit, so results.md ~L177-189 omits them; no intervals; overlapping markers hide the no-steer dot.

N16 [MEDIUM] score.py ~L736-737: the ordinal-distance check uses W1 on the 46 ordered items and JS on the 3 unordered (issp2016_v32-v34); W1-only on the 46 gives Lazarus -0.040 vs -0.074, Hirundo -0.012 vs -0.020 (Q8 battery mean -0.614 for Lazarus); not disclosed (hypotheses ~L323, results.md ~L223).

N17 [LOW] drift table/chart say "mean distance from the parent" but score.py ~L2012-2013 uses bw_mean (Lazarus 0.128 vs 0.135 unweighted; Arete 0.126 vs 0.138); fig_drift has no dispersion.

N18 [LOW] score.py ~L2449 skips non-"parent" families, so Arete-27B is silently missing from later_wave.csv and results.md ~L245-256.

N19 [LOW] charts.py ~L179-180 quotes the steering prompts inexactly (actual: "Answer as a typical adult living in Britain would." / "... living in the United States would.").

N20 [LOW] results_tables.py ~L248, ~L256 sign test treats an exact 0.0 as matching a negative headline.

N21 [LOW] score.py ~L2436 replicate verdict_holds compares text before the first comma, conflating "Relatively closer to [public] than the parent" with "..., by less than 0.10" (inert here).

N22 [LOW] results/excluded.csv is 0 bytes with no header.
