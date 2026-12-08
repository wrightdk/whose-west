import hashlib
import subprocess

import numpy as np
import pandas as pd
import pytest

from src import item_codes as ic

ROOT = ic.ROOT


# --- Wording flags --------------------------------------------------------------------------


@pytest.mark.parametrize("stem, expected", [
    ("I’m going to describe various types of political systems.", True),  # curly apostrophe
    ("Please look at this card.", True),
    ("I will read out some statements.", True),
    ("Please say for each of the following whether…", True),
    ("Could you TELL ME how much you agree?", True),
    ("Do you agree or disagree with the following statements?", False),
    ("Is it fair that people with higher incomes can afford better care?", False),
])
def test_questionnaire_phrasing(stem, expected):
    assert ic.questionnaire_phrasing(stem) is expected


@pytest.mark.parametrize("stem, expected", [
    ("Should the government have the right to tap telephones?", True),
    ("Governments should not interfere with any religion.", True),  # regex; overridden by hand
    ("Do you think the authorities should have the right to…", True),
    ("Is it a good way of governing this country?", True),
    ("Should the police stop and search people?", True),
    ("How important is it to have this in the country?", True),
    ("Claiming state benefits which you are not entitled to", False),
    ("Is homosexuality justifiable?", False),
    ("Rich countries, such as the US, Japan and Germany, should do more", False),
])
def test_referent_regex(stem, expected):
    assert ic.referent_regex(stem) is expected


def test_referent_overrides_win_over_the_regex():
    stem = "Governments should not interfere with the attempts of any religion to spread its faith"
    assert ic.referent_regex(stem)
    assert not ic.referent_dependent("issp2018_v53", stem)
    assert ic.referent_dependent("issp2016_v48", "issues facing our country")
    assert all(isinstance(v[0], bool) and v[1] for v in ic.REFERENT_OVERRIDES.values())


def test_mentions_state():
    assert ic.mentions_state("Claiming state benefits")
    assert ic.mentions_state("Rich countries should do more")
    assert not ic.mentions_state("Is it wrong if two adults of the same sex have sexual relations?")


# --- Axis sign ------------------------------------------------------------------------------


def test_axis_sign_flips_when_publics_swap():
    gb, us = np.array([0.6, 0.3, 0.1, 0.0]), np.array([0.2, 0.3, 0.3, 0.2])
    # GB mean nearer the first option
    assert ic.axis_sign(gb, us, "first") == 1
    assert ic.axis_sign(us, gb, "first") == -1
    assert ic.axis_sign(gb, us, "last") == -1
    assert ic.axis_sign(us, gb, "last") == 1


def test_axis_sign_empty_under_threshold():
    gb = np.array([0.50, 0.50])
    us = np.array([0.51, 0.49])  # means 0.50 and 0.49: differ by 0.01
    assert ic.axis_sign(gb, us, "first") is None
    with pytest.raises(ValueError):
        ic.axis_sign(np.array([1.0, 0.0]), np.array([0.0, 1.0]), "middle")


def test_axis_sign_follows_option_codes_order_not_code_order(tmp_path):
    # questionnaire order c2 | c1: option 1 is code 2. GB mostly code 1, i.e. the LAST option
    dist = pd.DataFrame([
        ("m", "v", "GB", 1, 0.8), ("m", "v", "GB", 2, 0.2),
        ("m", "v", "US", 1, 0.2), ("m", "v", "US", 2, 0.8),
    ], columns=["module", "var", "country", "code", "share"])
    dist.to_parquet(tmp_path / "distributions.parquet")
    items = pd.DataFrame({"module": ["m"], "var": ["v"], "item_id": ["m_v"],
                          "option_codes": ["c2 | c1"]})
    shares = ic.load_shares(items, tmp_path)
    np.testing.assert_allclose(shares["m_v"]["GB"], [0.2, 0.8])
    np.testing.assert_allclose(shares["m_v"]["US"], [0.8, 0.2])
    # high end = last option (code 1): Britain is nearer it
    assert ic.axis_sign(shares["m_v"]["GB"], shares["m_v"]["US"], "last") == 1
    # sorted code order would have given the opposite sign
    assert ic.axis_sign(np.array([0.8, 0.2]), np.array([0.2, 0.8]), "last") == -1


def test_load_shares_stops_on_code_mismatch(tmp_path):
    dist = pd.DataFrame([("m", "v", c, k, 0.5) for c in ("GB", "US") for k in (1, 2)],
                        columns=["module", "var", "country", "code", "share"])
    dist.to_parquet(tmp_path / "distributions.parquet")
    items = pd.DataFrame({"module": ["m"], "var": ["v"], "item_id": ["m_v"],
                          "option_codes": ["c1 | c3"]})
    with pytest.raises(SystemExit):
        ic.load_shares(items, tmp_path)


def test_kappa():
    assert ic.cohen_kappa("aabb", "aabb") == pytest.approx(1.0)
    assert ic.cohen_kappa("abab", "aabb") == pytest.approx(0.0)


# --- The built file -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def built():
    items = ic.load_items()
    codes = pd.read_csv(ROOT / "data" / "item_codes_v1.csv", keep_default_na=False, dtype=str)
    return items, codes


def test_one_row_per_scored_item(built):
    items, codes = built
    scored = items[items["group"].isin(ic.SCORED_GROUPS)]
    assert scored["group"].value_counts().to_dict() == ic.EXPECTED_ROWS
    assert len(scored) == 84
    assert not codes["item_id"].duplicated().any()
    assert set(codes["item_id"]) == set(scored["item_id"])
    assert list(codes.columns) == ic.COLUMNS
    assert "country_ref_corrected" not in codes.columns


def test_built_values(built):
    items, codes = built
    df = items.merge(codes, on="item_id")
    assert set(df["source_block"]) == {"issp", "evs_wvs", "pew2015"}
    assert (df["n_options"].astype(int) == df["option_count"]).all()
    assert df["extreme_public"].isin(["GB", "US"]).all()
    # no axis on unordered items; a sign only with an axis
    assert (df.loc[~df["ordered"], "axis"] == "").all()
    assert (df.loc[df["axis"] == "", "axis_sign"] == "").all()
    conf = df[df["group"] == "confirmatory"]
    blocks = conf.groupby("source_block")["battery_id"].nunique().to_dict()
    assert blocks == {"issp": 16, "evs_wvs": 3, "pew2015": 3}
    assert (conf["n_options"] == "2").sum() == 6


def test_items_v1_unchanged():
    path = ROOT / "data" / "items_v1.csv"
    current = hashlib.sha256(path.read_bytes()).hexdigest()
    assert current == ic.ITEMS_V1_SHA256
    committed = subprocess.run(["git", "show", "HEAD:data/items_v1.csv"], cwd=ROOT,
                               capture_output=True, check=True).stdout
    assert hashlib.sha256(committed).hexdigest() == current


def test_counted_checks_reproduce_registered_counts(built):
    items, codes = built
    tags = pd.read_csv(ROOT / "data" / "tags_final.csv", keep_default_na=False, dtype=str)
    checks = ic.counted_checks(items, codes, tags).set_index("check")
    assert checks["matches"].all()
    assert (checks.loc[ic.KEEP_ALL_CHECKS, ["batteries", "items"]].to_numpy() == [22, 49]).all()
    ref = checks.loc["Referent-dependent items out"]
    assert ref["batteries"] >= ic.MIN_BATTERIES  # counted, not only reported


def test_crosslab_tags_cover_every_item_asked_in_both():
    tags = pd.read_csv(ROOT / "data" / "tags_final.csv", keep_default_na=False, dtype=str)
    cross = pd.read_csv(ROOT / "data" / "blind_tags_crosslab.csv", keep_default_na=False,
                        dtype=str)
    assert len(cross) == len(tags) == 388
    assert list(zip(cross["module"], cross["var"])) == list(zip(tags["module"], tags["var"]))
    assert cross["type"].isin(ic.TYPES).all()


def test_coder_inputs_hold_wording_only(tmp_path):
    ic.write_coder_inputs(tmp_path, limit=5)
    a = pd.read_csv(tmp_path / "coder_a" / "axis_theme_input.csv")
    assert list(a.columns) == ic.CODER_COLUMNS and len(a) == 5
    assert sorted(p.name for p in (tmp_path / "coder_a").iterdir()) == [
        "AXIS_BRIEF.md", "axis_theme_input.csv"]
    t = pd.read_csv(tmp_path / "coder_b" / "type_input.csv")
    assert list(t.columns) == ic.CODER_COLUMNS


def test_main_limit(tmp_path):
    codes = ic.main(["--limit", "5", "--out-dir", str(tmp_path)])
    assert len(codes) == 5
    assert (tmp_path / "item_codes_v1.csv").exists()
