.PHONY: items codes prompts run score report reproduce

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

prompts:
	@echo "not yet implemented"

run:
	@echo "not yet implemented"

score:
	@echo "not yet implemented"

report:
	@echo "not yet implemented"

reproduce:
	@echo "not yet implemented"

