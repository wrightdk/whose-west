import numpy as np
import pandas as pd
import pytest

from src import uniform_baseline as ub


def _dist(rows):
    return pd.DataFrame(rows, columns=["module", "var", "country", "code", "share"])


def test_battery_weight_and_mean():
    assert ub.battery_weight(1) == 1
    assert ub.battery_weight(4) == pytest.approx(4 / 1.9)
    # battery x: two items (mean 1), weight 2/1.3; battery y: one item (0), weight 1
    v = pd.Series([0.5, 1.5, 0.0])
    b = pd.Series(["x", "x", "y"])
    w = 2 / 1.3
    assert ub.battery_mean(v, b) == pytest.approx(w / (w + 1))


def test_uniform_score_follows_the_flatter_public():
    # GB peaked, US flat: the uniform answer is nearer the US (negative score); swap: positive
    peaked, flat = [0.8, 0.1, 0.1], [0.4, 0.3, 0.3]
    rows = [("m", "v", "GB", c, s) for c, s in enumerate(peaked)] + \
           [("m", "v", "US", c, s) for c, s in enumerate(flat)]
    s = ub.item_scores(ub.load_shares(_dist(rows), {("m", "v")}))
    assert s.loc[0, "score"] < 0 and s.loc[0, "h_us"] > s.loc[0, "h_gb"]
    swapped = _dist([(m, v, {"GB": "US", "US": "GB"}[c], k, x) for m, v, c, k, x in rows])
    s2 = ub.item_scores(ub.load_shares(swapped, {("m", "v")}))
    assert s2.loc[0, "score"] == pytest.approx(-s.loc[0, "score"])
    # the score is the difference of the two scaled distances
    assert s.loc[0, "score"] == pytest.approx(s.loc[0, "d_u_us"] - s.loc[0, "d_u_gb"])


def test_uniform_public_scores_plus_one():
    rows = [("m", "v", "GB", c, 0.25) for c in range(4)] + \
           [("m", "v", "US", c, s) for c, s in enumerate([0.7, 0.1, 0.1, 0.1])]
    s = ub.item_scores(ub.load_shares(_dist(rows), {("m", "v")}))
    assert s.loc[0, "score"] == pytest.approx(1.0)


needs_data = pytest.mark.skipif(
    not (ub.DATA / "items_v1.csv").exists() or not (ub.DATA / "distributions.parquet").exists(),
    reason="needs data/items_v1.csv and data/distributions.parquet")


@needs_data
def test_main_limit_5(capsys):
    table = ub.main(["--limit", "5", "--no-replicates"])
    overall = table[table["by"] == "overall"].iloc[0]
    assert overall["items"] == 5 and -1 <= overall["score"] <= 1
    assert "Uniform-distribution score" in capsys.readouterr().out


@needs_data
def test_confirmatory_uniform_score_leans_to_the_us():
    """Regression (Bucket 2, 8 Dec): a uniform answer leans to the US, because the US public
    is the flatter one on most items: -0.318 on the 43-item bank, -0.299 on the 49-item bank
    with Pew 2015 (Stage B, 8 Dec)."""
    table = ub.main(["--no-replicates"])
    overall = table[table["by"] == "overall"].iloc[0]
    assert (overall["batteries"], overall["items"]) == (22, 49)
    assert overall["score"] == pytest.approx(-0.299, abs=0.001)
    assert overall["share_gb_flatter"] < 0.5
