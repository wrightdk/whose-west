import importlib
import math

import numpy as np
import pandas as pd
import pytest

from src import build_distributions as bd

# --- Distances ------------------------------------------------------------------------------


def test_jsd_identical_and_disjoint():
    p = np.array([0.2, 0.3, 0.5])
    assert bd.jsd_bits(p, p) == pytest.approx(0.0, abs=1e-12)
    assert bd.jsd_bits(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == pytest.approx(1.0)


def test_corrected_distance_matches_appendix_formula():
    p, q = np.array([0.6, 0.3, 0.1]), np.array([0.4, 0.4, 0.2])
    k, n_gb, n_us = 3, 900.0, 400.0
    jsd = bd.jsd_bits(p, q)
    expected = math.sqrt(max(0.0, jsd - (k - 1) / (8 * math.log(2)) * (1 / n_gb + 1 / n_us)))
    assert bd.corrected_distance(p, q, k, n_gb, n_us) == pytest.approx(expected)
    assert bd.corrected_distance(p, q, k, n_gb, n_us) < math.sqrt(jsd)


def test_corrected_distance_floors_at_zero_for_small_samples():
    p, q = np.array([0.50, 0.50]), np.array([0.52, 0.48])
    assert bd.corrected_distance(p, q, 2, 20, 20) == 0.0


def test_compare_tvd_and_max_gap():
    m = bd.compare(np.array([0.5, 0.3, 0.2]), np.array([0.3, 0.3, 0.4]), 3, 1000, 1000)
    assert m["tvd"] == pytest.approx(0.2)
    assert m["max_gap"] == pytest.approx(0.2)


# --- Shares, can't choose, n_eff on a small synthetic module --------------------------------


def _synthetic():
    """Two countries, two items. q1 has Can't choose; q2 has Don't know in its place."""
    rows = []
    gb = [("q1", 1, 1.0), ("q1", 2, 1.0), ("q1", 2, 2.0), ("q1", 8, 1.0), ("q1", 9, 1.0)]
    us = [("q1", 1, 1.0), ("q1", 1, 1.0), ("q1", 2, 1.0), ("q1", 9, 1.0), ("q1", 8, 1.0)]
    for country, answers in (("GB", gb), ("US", us)):
        for i, (var, code, w) in enumerate(answers):
            rid = f"m-{country}-{i}"
            cls = {1: "substantive", 2: "substantive", 8: "cant_choose", 9: "no_answer"}[code]
            rows.append((rid, country, var, code, cls, w, w * 3))
            q2_code = [1, 2, 8, 1, 2][i]
            q2_cls = "dont_know" if q2_code == 8 else "substantive"
            rows.append((rid, country, "q2", q2_code, q2_cls, w, w * 3))
    long = pd.DataFrame(
        rows, columns=["respondent_id", "country", "var", "raw_code", "code_class", "weight", "weight_untrimmed"]
    )
    long["module"] = "m"
    codes = []
    for country in ("GB", "US"):
        for order, (var, table) in enumerate(
            [
                ("q1", {1: "substantive", 2: "substantive", 8: "cant_choose", 9: "no_answer"}),
                ("q2", {1: "substantive", 2: "substantive", 8: "dont_know"}),
            ]
        ):
            for code, cls in table.items():
                codes.append(("m", country, var, order, f"{var} label", code, f"opt{code}", cls))
    codes = pd.DataFrame(
        codes, columns=["module", "country", "var", "var_order", "var_label", "code", "value_label", "code_class"]
    )
    return long, codes


def test_shares_cant_choose_and_dk_flag():
    long, codes = _synthetic()
    d = bd.distributions(long, codes).set_index(["var", "country", "code"])

    # GB q1: substantive weights code1 = 1, code2 = 1 + 2 = 3; Can't choose 1; no answer dropped
    assert d.loc[("q1", "GB", 1), "share"] == pytest.approx(0.25)
    assert d.loc[("q1", "GB", 2), "share"] == pytest.approx(0.75)
    assert d.loc[("q1", "GB", 1), "cc_share"] == pytest.approx(1 / 5)
    assert d.loc[("q1", "GB", 1), "dk_as_cc"] == 0
    # untrimmed weights are a constant multiple here, so the shares match
    assert d.loc[("q1", "GB", 2), "share_untrimmed"] == pytest.approx(0.75)
    # Kish n_eff over the three substantive GB answers, weights 1, 1, 2
    assert d.loc[("q1", "GB", 1), "n_eff"] == pytest.approx(16 / 6)
    assert d.loc[("q1", "GB", 1), "n_subst"] == 3

    # q2: Don't know stands in for Can't choose
    assert d.loc[("q2", "GB", 1), "dk_as_cc"] == 1
    assert d.loc[("q2", "GB", 1), "cc_share"] == pytest.approx(2 / 6)  # respondent 2 has weight 2


def test_items_table_compares_gb_and_us():
    long, codes = _synthetic()
    dist = bd.distributions(long, codes)
    items = bd.items_table(dist, codes).set_index("var")
    assert items.loc["q1", "option_count"] == 2
    assert items.loc["q1", "asked_both"]
    # GB q1 = (0.25, 0.75); US q1 = (2/3, 1/3)
    assert items.loc["q1", "tvd"] == pytest.approx(abs(0.25 - 2 / 3))
    assert items.loc["q1", "max_gap"] == pytest.approx(abs(0.25 - 2 / 3))


def test_replicates_are_seeded_and_centred():
    long, codes = _synthetic()
    options = bd.item_options(codes)
    a = bd.replicates(long, options, seed=1, n_rep=50)
    b = bd.replicates(long, options, seed=1, n_rep=50)
    c = bd.replicates(long, options, seed=2, n_rep=50)
    pd.testing.assert_frame_equal(a, b)
    assert not a["share"].equals(c["share"])
    # with 5 respondents a draw can hold nobody who answered; its shares are left NaN
    valid = a.dropna(subset=["share"])
    sums = valid.groupby(["country", "var", "rep"], observed=True)["share"].sum()
    assert len(sums) > 0.9 * a.groupby(["country", "var", "rep"], observed=True).ngroups
    assert sums.to_numpy() == pytest.approx(1.0, abs=1e-6)


# --- End to end on the real files, first 5 items --------------------------------------------

ADAPTERS = ["issp2016", "issp2018", "issp2021", "issp2021_gb", "evs_wvs"]


@pytest.fixture(scope="module")
def limited_build(tmp_path_factory):
    out = tmp_path_factory.mktemp("build")
    for name in ADAPTERS:
        module = importlib.import_module(f"src.adapters.{name}")
        if not module.SOURCE.path.exists():
            pytest.skip(f"{module.SOURCE.path.name} not in data/raw")
        module.main(["--limit", "5", "--out-dir", str(out), "--mapping-dir", str(out)])
    dist, items, reps = bd.main(["--limit", "5", "--interim-dir", str(out), "--out-dir", str(out)])
    return out, dist, items, reps


def test_build_limit_5_outputs(limited_build):
    out, dist, items, reps = limited_build
    assert (out / "distributions.parquet").exists()
    assert (out / "replicates.parquet").exists()
    assert (out / "items_draft.csv").exists()
    assert set(items["module"]) == {"issp2016", "issp2018", "issp2021", "evs_wvs"}
    assert (items.groupby("module").size() <= 5).all()


def test_build_shares_sum_to_one(limited_build):
    out, dist, items, reps = limited_build
    sums = dist.groupby(["module", "var", "country"])[["share", "share_untrimmed"]].sum()
    assert sums.to_numpy() == pytest.approx(1.0)
    assert dist["share"].between(0, 1).all()


def test_build_replicates_complete(limited_build):
    out, dist, items, reps = limited_build
    assert reps["rep"].nunique() == bd.N_REPLICATES
    assert len(reps) == len(dist) * bd.N_REPLICATES
    assert reps["share"].notna().all()


def test_build_items_draft_columns(limited_build):
    out, dist, items, reps = limited_build
    for col in [
        "module", "var", "question_label", "option_count",
        "n_eff_gb", "n_eff_us", "cc_share_gb", "cc_share_us",
        "tvd", "max_gap", "d_bc",
    ]:
        assert col in items.columns
    both = items[items["asked_both"]]
    assert (both["d_bc"] <= both["d_js"] + 1e-12).all()
