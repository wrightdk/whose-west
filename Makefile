.PHONY: items codes prompts templates run fetch check score probes probes-pilot probes-parent-pilot probes-parent-confirmatory report rescore reproduce

ADAPTERS = issp2016 issp2018 issp2021 issp2021_gb evs_wvs pew2015

# Step 1: survey files -> data/interim/ -> distributions and data/items_draft.csv
items:
	@for a in $(ADAPTERS); do uv run python -m src.adapters.$$a || exit 1; done
	uv run python -m src.build_distributions
	uv run python -m src.extract_wording
	uv run python -m src.filter_items

# Step 2 prompt 0c: item codes for every scored item (frozen with items_v1.csv at Step 3)
codes:
	uv run python -m src.item_codes

# Step 2 prompt 1: render every prompt once (data/prompts_v1.jsonl and its sha256)
prompts:
	uv run python -m src.make_prompts

# Step 2 prompt 2: token-ID and template check (writes config/template_check.json)
templates:
	uv run python -m src.check_templates

# Step 2 prompt 3: run the open models on Modal, detached. Pass the run options in ARGS, e.g.
#   make run ARGS="--run-label pilot --purpose pilot --models all --item-set pilot"
run:
	uv run modal run --detach src/run_open.py $(ARGS)

fetch:
	uv run python -m src.fetch_outputs --run-id $(RUN)

check:
	uv run python -m src.check_outputs --run-id $(RUN)

# Step 3 onwards: the frozen scorer. Pass the run ids in RUNS, e.g. make score RUNS="--run <full_run_id>";
# the pilot: make score RUNS="--run 20261209-0827-pilot --item-set pilot"
score:
	uv run python -m src.score $(RUNS)

# Step 2 prompts 6 and 8: confidence-only probes and operating rates (notes/confidence_probes.md).
# Development tables at sigma 0.2 and 0.3; the pilot sigma table is run by prompt 8 with
#   make probes-pilot PROBE_ARGS="--sigma S --rho R --parent-entropy H --label 'pilot σ table'"
probes:
	uv run python -m src.probes confidence
	uv run python -m src.probes rates --sigma 0.2 --rho 0.3
	uv run python -m src.probes rates --sigma 0.3 --rho 0.3

probes-pilot:
	uv run python -m src.probes rates $(PROBE_ARGS)

# Parent-anchored operating rates (Dan, 9 Dec): the quoted rates.
#   pilot: around the pilot parent on the 195 scored pilot items, random 22-battery subsets, at both pilot spreads
#   confirmatory (registered): around the parent's confirmatory distributions (all 22 batteries), at the same two
#   pilot spreads, before any realigned model is scored: make probes-parent-confirmatory RUN=<run_id>
PILOT_RUN ?= 20261209-0827-pilot
probes-parent-pilot:
	uv run python -m src.probes rates --parent-run $(PILOT_RUN) --item-set pilot --sigma 0.374 --rho 0.162
	uv run python -m src.probes rates --parent-run $(PILOT_RUN) --item-set pilot --sigma 0.147 --rho 0.135

probes-parent-confirmatory:
	uv run python -m src.probes rates --parent-run $(RUN) --item-set confirmatory --sigma 0.374 --rho 0.162
	uv run python -m src.probes rates --parent-run $(RUN) --item-set confirmatory --sigma 0.147 --rho 0.135

report:
	@echo "not yet implemented"

# Step 7: clean rerun. `make reproduce` clones the repo fresh (from GitHub by default) into a temporary
# folder, reruns every deterministic step that writes results/, notes/results.md and figures/ from the
# committed outputs (no Modal, no model calls), then fails unless the clone's working tree is unchanged:
# every regenerated file must be byte-for-byte what is committed. `make rescore` is the same steps in
# the current checkout. The clone is left in REPRO_DIR (default /tmp/whose-west-reproduce) for inspection.
FULL_RUN     = 20261210-0055-full
THINK_RUNS   = --run 20261210-0122-thinking --run 20261210-1029-thinking
SYSP_RUN     = 20261211-2327-sysprompt
SYSP_PARENT_RUN = 20261212-0229-sysprompt-parent
UNF_RUN      = 20261210-0057-unforced
UNF1024_RUN  = 20261211-2042-unforced1024
MAP_MODEL    = claude-sonnet-5-5
MPL          = matplotlib==3.11.2
REPRO_REPO  ?= https://github.com/wrightdk/whose-west.git
REPRO_REF   ?= main
REPRO_DIR   ?= /tmp/whose-west-reproduce

rescore:
	uv sync --frozen
	uv run --frozen python -m src.score --run $(FULL_RUN) $(THINK_RUNS)
	uv run --frozen python -m src.thinking_check --run $(FULL_RUN) $(THINK_RUNS)
	uv run --frozen python -m src.sysprompt score --run $(FULL_RUN) --run $(SYSP_RUN) --run $(SYSP_PARENT_RUN)
	uv run --frozen python -m src.unforced report --run-id $(UNF_RUN) --llm-model $(MAP_MODEL)
	uv run --frozen python -m src.unforced report --run-id $(UNF1024_RUN) --llm-model $(MAP_MODEL) \
		--report-out results/unforced_1024.csv --hand-n 30 --hand-tag unforced1024/hand_check
	uv run --frozen python -m src.h4_qualifiers
	uv run --frozen python -m src.results_tables
	uv run --frozen --with $(MPL) python -m src.charts --run $(FULL_RUN)

reproduce:
	@test ! -e $(REPRO_DIR) || { echo "$(REPRO_DIR) already exists: remove it or set REPRO_DIR"; exit 1; }
	git clone --quiet --branch $(REPRO_REF) $(REPRO_REPO) $(REPRO_DIR)
	cd $(REPRO_DIR) && git log -1 --format='clean clone at %h (%s)'
	$(MAKE) -C $(REPRO_DIR) -f $(abspath $(firstword $(MAKEFILE_LIST))) rescore
	@cd $(REPRO_DIR) && if [ -z "$$(git status --porcelain)" ]; then \
		echo "REPRODUCED: every regenerated file is identical to the committed one ($(REPRO_DIR))"; \
	else git status --porcelain; git diff --stat; echo "NOT REPRODUCED: files above differ"; exit 1; fi

