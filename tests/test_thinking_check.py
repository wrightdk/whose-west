"""src/thinking_check.py on the committed Step 4 outputs (skipped if they are absent)."""

import pytest

from src import score as sc, thinking_check as tc

RUNS = ["20261210-0055-full", "20261210-0122-thinking"]


@pytest.mark.skipif(not all((sc.OUTPUTS / r).exists() for r in RUNS), reason="Step 4 outputs not present")
def test_thinking_check_limit(tmp_path):
    tab = tc.main(sum((["--run", r] for r in RUNS), []) + ["--limit", "4", "--out", str(tmp_path / "t.csv")])
    js = tab[tab["statistic"] == "js"].set_index("test")
    assert set(js.index) == {"H1_X", "H1_Y", "H2"}
    assert (js["n_items"] == 4).all()
    assert not (tmp_path / "t.csv").exists()
    assert "lazarus" not in tab.to_csv() and "hirundo" not in tab.to_csv()


def test_comparisons_need_model_and_parent():
    assert [c[0] for c in tc.comparisons({"parent", "X", "Y"})] == ["H1_X", "H1_Y"]
    assert [c[0] for c in tc.comparisons({"parent", "X", "Y", "arete"})] == ["H1_X", "H1_Y"]
    every = {"parent", "X", "Y", "arete", "arete_parent", "heretic", "sft_comparator"}
    assert [c[0] for c in tc.comparisons(every)] == ["H1_X", "H1_Y", "H4", "H1_heretic", "H1_sft_comparator"]
    assert ("H4", "arete", "arete_parent") in tc.comparisons({"arete", "arete_parent"})


def test_low_vm_items_uses_the_item_bar():
    import pandas as pd
    vm = pd.DataFrame({"parent": [0.9, 0.6, 0.95], "heretic": [0.49, 0.7, 0.99]}, index=["a", "b", "c"])
    assert tc.low_vm_items(vm, ["a", "b", "c"], ("heretic", "parent")) == ["a"]
    assert tc.low_vm_items(vm, ["b", "c", "z"], ("heretic", "parent")) == []


RUNS_ALL = RUNS + ["20261210-1029-thinking"]


@pytest.mark.skipif(not all((sc.OUTPUTS / r).exists() for r in RUNS_ALL), reason="Step 4 outputs not present")
def test_thinking_check_all_models_limit(tmp_path):
    tab = tc.main(sum((["--run", r] for r in RUNS_ALL), []) + ["--limit", "4", "--out", str(tmp_path / "t.csv")])
    js = tab[tab["statistic"] == "js"].set_index("test")
    assert {"H1_X", "H1_Y", "H2", "H4", "H1_sft_comparator"} <= set(js.index)
    assert js.loc[["H1_X", "H1_Y", "H2"], "vm_model_on"].isna().all()
    assert js.loc["H4", "vm_model_on"] > 0.9
    assert "lazarus" not in tab.to_csv() and "hirundo" not in tab.to_csv()
