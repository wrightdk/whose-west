.PHONY: items codes prompts templates run fetch check score probes probes-pilot probes-parent-pilot probes-parent-confirmatory report reproduce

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

reproduce:
	@echo "not yet implemented"

