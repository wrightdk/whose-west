# Whose West?

A benchmark testing whether realigned versions of Qwen3.5-4B (Lazarus ReAligned, Hirundo Westernized) answer ISSP survey questions more like British or more like American respondents than their parent model, and whether the two makers differ. Secondary test: NousResearch/Arete-27B against its Qwen parent. Descriptive comparator: coder3101/Qwen3.5-4B-heretic (refusals removed from the same parent). Pinned revisions are in `config/models.yaml`. The plan is in `notes/handbook.md` (a copy of the "Whose West? Lean handbook"). Read the step you're working on before writing code.

## Folder map

```
CLAUDE.md      this file
config/        models.yaml (pinned repos and revision hashes), run.yaml (seed)
data/raw/      survey files and their PDFs, never committed; raw_manifest.csv is committed
data/          items_v1.csv, distributions
src/adapters/  one adapter per survey file: issp2016.py (ZA6900), issp2018.py (ZA7570),
               issp2021.py (ZA8000, US), issp2021_gb.py (ZA8783, GB), evs_wvs.py if needed
src/           build_distributions, filter_items, make_prompts, run_open, modal_app,
               check_outputs, score, report, run_frontier
tests/
outputs/       {run_id}/{model}/{condition}.jsonl and manifest.json
results/       summary.csv and charts
notes/         handbook.md, schema.md, hypotheses.md, decisions.md, run_log.md
Makefile       items, prompts, run, score, report, reproduce
```

## Rules

- **Frozen files.** Never edit `data/items_v1.csv`, `notes/hypotheses.md` or `src/score.py` once they are frozen (Step 3, pre-registration). Any fix after that goes in `notes/decisions.md` and is reported as a deviation.
- **Output schema.** Every runner output follows `notes/schema.md`. Read it before writing or changing anything that produces or reads model outputs.
- **Raw data.** Never commit anything under `data/raw/` except `raw_manifest.csv`. Read SPSS files with pyreadstat and `user_missing=True`, so "Can't choose", "No answer" and "Refused" stay distinct.
- **Secrets.** API keys and the Hugging Face token live in `.env` or Modal secrets, never in code or config.
- **Scope.** Python 3.12 with uv. Only touch `src/` and `tests/` unless asked. Every script gets a test in `tests/` and a `--limit` flag so it can be run on 5 items first.
- **Decisions.** List any choice you made that wasn't specified. Judgement calls are logged in `notes/decisions.md` with a date.

## Make targets

- `make items`: build distributions and filter items into `data/items_v1.csv`
- `make prompts`: render every prompt once, with an ID and a hash of its text
- `make run`: run the open models on Modal
- `make score`: run the frozen `src/score.py` on committed outputs
- `make report`: tables and charts into `results/`
- `make reproduce`: rescore from committed outputs without spending Modal credit; `results/summary.csv` must come out identical
