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
