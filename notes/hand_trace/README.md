# Hand trace of 3 items (Step 7, item 1)

`hand_trace.xlsx` is blank: the yellow cells are for Dan. Open it in Numbers, read the "How to" tab, and look at "Answers (look after)" only once you have your own numbers. Built 12 Dec 2026 from run `20261210-0055-full` (condition `default`, method `logprob`), comparison Lazarus ReAligned (blind label X) minus the parent.

## The 3 items

| Item | Question | Options (codes 1 to k) | Change, Lazarus − parent (`D_js`, results/items.csv) |
|---|---|---|---|
| `issp2016_v43` | Terror suspects: may the authorities detain people as long as they want without trial? (ZA6900 Q14a) | Definitely should have right / Probably should / Probably should not / Definitely should not | +0.302 (parent −0.849, Lazarus −0.547) |
| `issp2018_v18` | Religious extremists: should they be allowed to hold public meetings? (ZA7570 Q12a) | Definitely / Probably / Probably not / Definitely not | −0.399 (parent −0.393, Lazarus −0.792) |
| `issp2021_v5` | The government should provide only limited health care services (ZA8000 Q4b; GB from ZA8783) | Strongly agree / Agree / Neither / Disagree / Strongly disagree | −0.300 (parent +0.293, Lazarus −0.007) |

Why these: each is confirmatory (`group == confirmatory`, the registered "both" tag rule), scored in the full run, ordered with 4 or 5 options, has only the standard missing codes (Can't choose and No answer; nothing reallocated, no don't-know standing in for can't-choose), and has a change of about 0.3 to 0.4 in size. Two are civil-liberties items (the theme test's theme) and one is healthcare; the changes go both ways. The 2016 item exercises the trimming lightly (one British respondent capped); the 2018 item not at all (no weight above 5 in either country, so it is the quick one); the 2021 item fully (US 98 capped over 20 rounds, GB trimmed within Scotland and England and Wales). Every 2021 item has the same weights, so no 2021 item avoids that. `issp2016_v21` (change +1.478, the largest) would be the alternative for 2016 if you'd rather trace the item that moves the mean most.

## PSPP

Not installable via Homebrew: `brew info pspp` finds no formula ("Did you mean pspg?") and no cask; MacPorts isn't installed either. Nothing was installed. The How-to's main route is therefore a one-line pyreadstat CSV export per country (no logic beyond selecting four columns and the country), then trimming and `SUMIF` in Numbers. The tab also has PSPP syntax for each file, untested because PSPP wasn't available. Excel is installed and would work for the same steps.

`data/raw/ZA8783_v1-0-0.data` is not a file: it is the folder of the GESIS download, holding `SPSS/ZA8783_v1-0-0.sav`, a Stata `.dta` and the PDFs. The `.sav` reads normally (2,255 respondents), and PSPP would read it too.

## Formula check

The builder filled a scratch copy with the pipeline's own inputs (the weighted totals that the How-to steps produce, and every prompt's `label_probs_raw`) and evaluated all 502 formula cells with pycel: every one matches the pipeline to within 6e-15 (requirement 1e-9). That covers shares, per-prompt valid mass, renormalised and code-mapped probabilities, pooled distributions, the five distances, both scores and the change, against `data/distributions.parquet`, the files' `probs` field and `results/items.csv`. Separately, the How-to procedure was replayed on the exported CSVs (round 1 rescale, rounds 2 to 20 cap and rescale with the `SUMIF`/`COUNTIF` mean, ZA8783 strata times their untrimmed mean weight), and it reproduces the pipeline's shares within 6e-17 for all six country distributions. The blank copy differs from the filled one only in its 52 yellow cells.

Formulas use SUM, IF, LN, SQRT and ROUND only. The How-to's own Numbers steps (which go in Dan's export tables, not in this workbook) also use MIN, SUMIF and COUNTIF.

## What makes the trace awkward

- **Trimming is iterative and covers the whole country,** not just the people who answered the item. The 2021 US weights need all 20 rounds to settle to 6 dp (after 5 rounds a share is still off by 0.001). So 2021 means about 20 formula columns per table, over 1,000 to 1,200 rows.
- **ZA8783 is trimmed within two strata,** then each stratum is scaled by its untrimmed mean weight. That means two British tables for 2021.
- **12 prompts per item** (2 models × 3 wordings × forward and reverse), pooled as the mean of forward and reverse within each wording, then the mean of the three wordings. Copying 4 or 5 long floats from 12 JSON lines per item is tedious and error-prone, so Dan copies two rows per item (the parent's w1 forward and Lazarus's w2 reverse, so one is a reversed prompt) and the other ten are pre-filled in grey with their file line numbers.
- **Reversed prompts:** in a `rev` prompt, letter A is the last answer code. The sheet maps letters back to codes with `IF(ordering = "rev", ...)`.
- The scorer reads the runner's already-renormalised `probs` field. The sheet renormalises `label_probs_raw` itself, which agrees to about 1e-16.

Expected time: 2018 v18 about 45 minutes, 2016 v43 about 1 hour, 2021 v5 about 1.5 to 2 hours (three tables, 20 rounds). About 3.5 to 4 hours in all.

The builder script (`build_hand_trace.py`) is a one-off and is not committed, since it isn't part of the pipeline and has no test.
