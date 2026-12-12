import pandas as pd
import pytest

from src import charts


def test_check_positions_accepts_committed_and_rejects_wrong():
    pos = pd.read_csv(charts.POS_CSV)
    charts.check_positions(pos)
    bad = pos.copy()
    bad.loc[(bad["model"] == "parent") & (bad["condition"] == "default"), "position"] += 0.01
    with pytest.raises(SystemExit):
        charts.check_positions(bad)


def test_positions_cover_every_model_and_condition():
    pos = pd.read_csv(charts.POS_CSV)
    assert set(pos["condition"]) == {"default", "steer_gb", "steer_us"}
    assert {"parent", "X", "Y", "arete", "arete_parent"} <= set(pos["model"])


def test_positions_on_own_item_sets():
    pos = pd.read_csv(charts.POS_CSV)
    q = pos[(pos["model"] == "parent") & (pos["condition"] == "default")].set_index("item_set")
    assert q.at["confirmatory", "n_items"] == 49 and q.at["js_em", "n_items"] == 43 and q.at["ours_c", "n_items"] == 53
    assert abs(q.at["js_em", "position"] - 0.031) < 5e-4


def test_nearer_distance_per_item():
    assert abs(charts.nearer_distance("X - parent") - 1.400) < 5e-4
    assert abs(charts.nearer_distance("X - parent", side="P") - 1.719) < 5e-4


def test_small_g_note_lists_range_and_clipped_ends():
    js = pd.DataFrame([
        {"model": "X", "estimate": "a", "G": 3, "battery_min": -0.2, "battery_max": 0.1, "lo": -1.5, "hi": 1.2},
        {"model": "Y", "estimate": "a", "G": 9, "battery_min": -0.1, "battery_max": 0.1, "lo": -0.1, "hi": 0.1}])
    note = charts.small_g_note(js, [("a", "Theme (3)†")], {"X": "Lazarus", "Y": "Hirundo"})
    assert "Lazarus, Theme (3) −0.200 to +0.100" in note and "−1.500 to 1.200" in note and "Hirundo" not in note


def test_arete_steered_committed():
    a = pd.read_csv(charts.ARETE_STEER_CSV).set_index("condition")
    assert set(a.index) == {"steer_gb", "steer_us"} and (a["G"] == 22).all()
