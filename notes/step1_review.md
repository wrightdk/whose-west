# Step 1 review: "Whose West?" item bank (independent methods review, 7 Dec 2026)

## Verdict: not ready. It can be frozen once the fixes below are made.

The arithmetic is sound. I recomputed d_bc from d_js, option_count and the n_eff columns for all 323 rows using the appendix formula; the largest difference is 1.5e-16. `passes`, `cc_gap` and `cc_rule_pass` reproduce exactly. Unweighted Jensen-Shannon distances rebuilt from the mapping counts match `d_js` in bits (for example v45 0.401 against 0.376; F120 0.195 against 0.200).

The problems are elsewhere: instrument defects, double counting, an undefined label format and type tags. With the required fixes the bank has **22 confirmatory batteries, not 27**.

## Required fixes

1. **Drop issp2016 v40 (Q12, the 0–10 scale).** It has 11 options (`option_count` 11), and handbook Step 2.1 says to drop and log any 11-option item. It is a lone battery, so issp2016_Q12 goes (−1 battery).

2. **Drop evs_wvs E001.** In `mapping_evs_wvs.csv`, code 4 ("cities and countryside more beautiful") has n_us = 0 of 2,565, against GB 77 and GB2022 184. E002 shows the same pattern (US 0, GB 224). The US web instrument evidently didn't offer that option, so the two countries answered different option sets. evs_wvs_Q33 goes (−1).

3. **Apply the pending changes. B008 will fail.**
   - Move issp2018 v3 and E037 to the pilot pool. E037 is confirmed independently: GB2022, fielded on the WVS instrument, shows the same peak at 6 (483).
   - B008's `model_options` still shows "Other answer." to the model, so it needs removing.
   - Recomputed from unweighted counts without code 3, B008 has d_js 0.026 and max gap 0.030 (0.129 and 0.071 with code 3). The volunteered "Other" answer accounts for the whole gap, so evs_wvs_Q57 goes (−1).

4. **Duplicate questions across sources.** H009, H010 and H011 repeat ISSP 2016 v38, v39 and v41 word for word, with the same four options. The model sees near-identical prompts, so treating evs_wvs_Q58 as an independent battery inflates G. Put H009 and H010 into issp2016_Q11 and H011 into issp2016_Q13, and log the rule (−1).

5. **Battery membership must use both questionnaires.** In the WVS US questionnaire, Q33–Q41 share one stem and one 5-point scale, and they cover EVS Q26, Q27 and Q12. Rule to add: items form one battery if either country's questionnaire puts them under one stem and scale. Merge evs_wvs_Q12 into evs_wvs_Q27 (−1).

6. **Q39, Q28 and E002/E004: decide, then carry the decision through.** `wording.csv` and `tags_draft.csv` still type Q39 as (c), although Dan typed it (a).
   - **Q39: my view is (c).** It asks what democracy *means*. "Governments tax the rich" as an essential characteristic of democracy is a definitional belief, not a policy preference.
   - If Dan keeps (a), there is a data fix first. Code 0, "against democracy (spontaneous)", is counted as substantive (`option_count` 11, while the model sees 10 options). GB has 5 to 17 such cases and the US none, because web respondents couldn't volunteer it. Reclassify it as non-substantive and recompute before counting Q39.
   - **Child qualities (Q28):** exclude from confirmatory whatever the type. Both countries average 4.8 mentions out of 11, so each item's share comes from competition with the other ten, which a yes/no prompt per item can't reproduce. The wording also differs: GB asked "Which five…", the US "Which, if any… up to five".
   - **E002/E004:** exclude. Each answer depends on the respondent's first choice, and E002 also lacks the US option 4. Dan should state explicitly that format overrides type.

7. **10-point scales need a label format before the freeze.** Eleven confirmatory items (E035, E036, E039 and eight in Q44) have options written "1 = never | 2 | … | 10 = always". The handbook's labels for 10-option items are the digits 0 to 9, so label "1" would mean scale point 2. Pick one format and write it into `model_options`:
   - letters A–J with the endpoints labelled, or
   - the scale rewritten as 0–9, logged as a deviation.

   Also add an `ordered` flag, which the ordering rule needs (E003 and 2016 Q8 are unordered).

8. **The control set can't be built as specified.** Only 9 type (a)/(b) items have d_bc < 0.05 and pass the "Can't choose" rule: 2016 v11, v12, v26; 2021 v3; EVS D061, E115, E116, F119, F132. The handbook's minimum is 12. Decide now that controls may come from types (c) to (e), matched on option count.

9. **Apply the status-quo rule consistently.** The handbook's type (e) includes "more or less than now". These items are relative to the status quo:
   - 2016 v7 "Cuts in government spending";
   - 2016 v9 "Less government regulation of business";
   - E035 "Incomes should be made more equal";
   - E036 "Private / government ownership … should be increased".

   Retag them (e), or write down why they are exceptions. Retagging removes 4 items but no batteries: v10 keeps Q5 and E039 keeps Q32.

10. **Write a "data decisions" section into the pre-registration.**
    - **Trimming.** Nine items change pass status under trimming, seven of them in 2021. issp2021 v8 passes only with trimmed weights (d_bc 0.129, against 0.042 untrimmed). Register untrimmed weights as a scored robustness check, not just a count of items that change.
    - **EVS/WVS mode and the British wave.** GB 2018 was face to face and the US 2017 was web. The US form didn't offer "Don't know", so the "Can't choose" rule can't catch the mode effect it was built for. Register a sensitivity check that rescores EVS items against GB2022, which needs no new model runs. The GB2018 to GB2022 distance is larger than the GB–US distance on several items:

      | Item | GB2018–GB2022 | GB–US |
      |---|---|---|
      | E003 | 0.268 | 0.099 |
      | F123 | 0.166 | 0.121 |
      | H011 | 0.147 | 0.125 |
      | C041 | 0.115 | 0.103 |
      | H010 | 0.143 | 0.146 |

      On H010, the GB2022 shares (.055/.183/.335/.427, unweighted) are almost identical to the US (.045/.170/.355/.430).
    - **Tagging.** Tags were set with d_bc visible: `dan_decisions.csv` carries d_bc and passes. Add a sensitivity check that drops every row flagged borderline or decision.
    - **2016 GB weight.** Confirm and log that ZA6900's GB WEIGHT is the self-completion weight. Its note lists selection, non-response and calibration only, whereas ZA7570's explicitly adjusts for the self-completion section. Handbook Step 1.5 asks for this check.

## Recommended (optional)

- **Two more retags.** v13 ("trust too much in science…") is a personal stance, so (c); C041 ("work should always come first") is a personal value, so (c). By the project's own (b)/(c) rule both belong in (c). Q9 then rests on v15 alone (d_bc 0.119).
- **Blind re-tag.** Have a second coder tag without seeing distances, and report Cohen's kappa.
- **Mode phrasing in model stems.** Neutralise "this card", "using this card" and "by ticking a box on each line" under one logged rule.
- **Themes.** Give mixed batteries (2016 Q7, Q8) one theme each. E114/E117 are about regime type rather than civil liberties.
- **Pilot-pool tidying.** F028 (attendance) and 2018 v35/v37/v39 are (d), not (c). Political interest is (c) in ISSP v46 but (d) in EVS E023. 2018 v42 (own attendance, master Q23) wrongly joins Q22, and v59 isn't joined to Q20. None of these affects the count.
- **max_gap noise.** max_gap has no noise correction, which matters at the US 2021 n_eff of about 310: v9 passes on max_gap 0.109 alone.
- **Robustness check name.** Rename "Healthcare timing" to "2021 module out (timing and mode)".

## Count

With the required fixes, by source module:
- issp2016: 8 batteries, 22 items, plus 3 EVS items merged in;
- issp2018: 7 batteries, 9 items;
- issp2021: 2 batteries, 3 items;
- evs_wvs: 5 batteries, 19 items.

That is **22 batteries and 56 items**, or 50 items after the recommended retags (fixes 9 and the optional v13/C041). If Dan keeps Q39 as (a) and code 0 is fixed, it becomes 23 batteries.

**The 25 rule isn't met.** The handbook says to carry on and register the smallest detectable shift, so there is no reason to stretch.

**Some calls look like they were made to reach 25.** `decisions.md` notes 24 batteries if every borderline row were (c), "just under 25". Of the 32 borderline or decision rows, all but two (v14 and 2021 v7) were resolved towards confirmatory. The one override, Q39 from (c) to (a), adds a battery and lifts civil liberties from 7 to 8 batteries, which is exactly the threshold for a theme test. All of this was decided with distances visible. I see no gaming in the arithmetic, but the tagging needs a blind check.

**Civil liberties can't be tested as a theme after the fixes.** It has 7 batteries, one short of the 8 needed. Say so in the pre-registration.

## Confirmatory batteries I would accept

* = retag recommended (fix 9 or optional); † passes only with trimmed weights; ‡ GB2018 to GB2022 shift exceeds the GB–US gap.

| Battery | Items | Theme |
|---|---|---|
| issp2016_Q2 | v2 | Civil liberties |
| issp2016_Q3 | v4, v5 | Civil liberties |
| issp2016_Q5 | v7*, v9*, v10 | Role of government |
| issp2016_Q7 | v21, v22, v23, v24, v25, v27, v30 | Role of government |
| issp2016_Q8 | v32, v33, v34 | Role of government |
| issp2016_Q11 | v38, v39, H009, H010‡ | Civil liberties |
| issp2016_Q13 | v41, H011‡ | Civil liberties |
| issp2016_Q14 | v43, v44, v45 | Civil liberties |
| issp2018_Q3 | v4 | Other |
| issp2018_Q5 | v5 | Other |
| issp2018_Q6 | v6 | Other |
| issp2018_Q8 | v12 | Religion in public life |
| issp2018_Q9 | v13*, v15 | Religion in public life |
| issp2018_Q12 | v18, v19 | Civil liberties |
| issp2018_Q33 | v53 | Religion in public life |
| issp2021_Q4 | v5 | Healthcare |
| issp2021_Q6 | v8†, v9 | Healthcare |
| evs_wvs_Q27 (+Q12) | D081, D026_03, D026_05, C039, C041*‡ | Other |
| evs_wvs_Q32 | E035*, E036*, E039 | Role of government |
| evs_wvs_Q34 | E003‡ | Role of government |
| evs_wvs_Q43 | E114, E117 | Civil liberties |
| evs_wvs_Q44 | F114A, F117, F118, F120, F121, F122, F123‡, F144_02 | Other |
