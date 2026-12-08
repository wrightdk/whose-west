import importlib

import pandas as pd
import pytest

from src.adapters.common import (
    CODE_CLASSES,
    WEIGHT_CAP,
    ClassificationError,
    classify_label,
    trim_weights,
)

ADAPTERS = ["issp2016", "issp2018", "issp2021", "issp2021_gb", "evs_wvs"]
EXPECTED_COUNTRIES = {
    "issp2016": {"GB", "US"},
    "issp2018": {"GB", "US"},
    "issp2021": {"US"},
    "issp2021_gb": {"GB"},
    "evs_wvs": {"GB", "US", "GB2022"},
}


# --- Label classification (no data needed) ------------------------------------------------


@pytest.mark.parametrize(
    "label, missing, expected",
    [
        ("Can't choose", True, "cant_choose"),
        ("Can’t choose", True, "cant_choose"),  # curly apostrophe
        ("Can't choose; PL: Don't use the internet + Don't know", True, "cant_choose"),
        ("No answer; GE: Refused", True, "no_answer"),
        ("No answer, no second most influence", True, "no_answer"),
        ("Missing answer", True, "no_answer"),
        ("Refused", True, "refused"),
        ("Don't know", True, "dont_know"),
        ("I don't know", True, "dont_know"),
        ("IS: Don't know", True, "dont_know"),
        ("Not applicable", True, "not_applicable"),
        ("NAP (HU: Question differs from ISSP standard)", True, "not_applicable"),
        ("NAV (BE,CL,DE,ES,HU,IL,NO,SI,SK,US,ZA)", True, "not_applicable"),
        ("AT, CZ, FR, IL, MX, SI, US: Not available", True, "not_applicable"),
        ("Does not apply", True, "not_applicable"),
        ("Can't say/ Can't remember", True, "dont_know"),
        ("HU: Not religious", True, "not_applicable"),  # another country's code
        ("Strongly agree", False, "substantive"),
        ("Don't know whether there is a God and no way to find out", False, "substantive"),
        ("This does not apply to me", False, "substantive"),
        ("You usually can't be too careful in dealing with people", False, "substantive"),
        ("Once a day; KR,US: Not used", False, "substantive"),
        # EVS/WVS
        ("Don\u00b4t know", True, "dont_know"),  # acute accent, as in ZA7505
        ("Not asked in survey", True, "not_applicable"),
        ("Missing: Other", True, "not_applicable"),
        ("Can\u00b4t be too careful", False, "substantive"),
        # volunteered answers are dropped (decisions.md, 8 Dec, fix 6), declared missing or not
        ("It is against democracy (spontaneous)", False, "volunteered"),
        ("Other answer (if volunteered only)", False, "volunteered"),
        ("Civic and voluntary organisations", False, "substantive"),
    ],
)
def test_classify_label(label, missing, expected):
    assert classify_label(label, missing) == expected


@pytest.mark.parametrize(
    "label, missing",
    [
        ("Strongly agree", True),  # substantive-looking label on a declared missing code
        ("Something new", True),
        ("Can't choose", False),  # missing-looking label on a non-missing code
        ("No answer", False),
        ("US: Something", True),  # GB/US-specific label that isn't recognised
    ],
)
def test_classify_label_fails_loudly(label, missing):
    with pytest.raises(ClassificationError):
        classify_label(label, missing)


# --- Each adapter on the real files, first 5 question variables ----------------------------


@pytest.fixture(scope="module", params=ADAPTERS)
def limited_run(request, tmp_path_factory):
    module = importlib.import_module(f"src.adapters.{request.param}")
    if not module.SOURCE.path.exists():
        pytest.skip(f"{module.SOURCE.path.name} not in data/raw (raw data is never committed)")
    out = tmp_path_factory.mktemp(request.param)
    long = module.main(["--limit", "5", "--out-dir", str(out), "--mapping-dir", str(out)])
    return request.param, module.SOURCE, long, out


def test_runs_with_limit_5(limited_run):
    name, src, long, out = limited_run
    assert long["var"].nunique() == 5
    written = pd.read_parquet(out / f"{name}.parquet")
    assert list(written.columns) == [
        "respondent_id", "module", "country", "var", "raw_code", "code_class",
        "weight", "weight_untrimmed",
    ]
    assert len(written) == len(long)
    assert set(written["country"]) == EXPECTED_COUNTRIES[name]
    assert (written["module"] == src.module).all()
    # one row per respondent and variable
    assert not written.duplicated(["respondent_id", "var"]).any()
    assert (out / f"mapping_{src.module}.csv").exists()


def test_every_code_gets_a_class(limited_run):
    name, src, long, out = limited_run
    assert long["code_class"].notna().all()
    assert set(long["code_class"]) <= set(CODE_CLASSES)
    mapping = pd.read_csv(out / f"mapping_{src.module}.csv")
    for country in EXPECTED_COUNTRIES[name]:
        classes = mapping[f"code_class_{country.lower()}"].dropna()
        assert len(classes) and set(classes) <= set(CODE_CLASSES)


def test_weights_are_positive(limited_run):
    name, src, long, out = limited_run
    for col in ("weight", "weight_untrimmed"):
        assert long[col].notna().all()
        assert (long[col] > 0).all()
        # one weight per respondent
        assert (long.groupby("respondent_id")[col].nunique() == 1).all()


def test_trimmed_weights_mean_one_and_capped(limited_run):
    name, src, long, out = limited_run
    per_person = long.drop_duplicates("respondent_id")
    for country, w in per_person.groupby("country")["weight"]:
        assert w.mean() == pytest.approx(1.0)
        assert w.max() <= WEIGHT_CAP + 1e-6


# --- Weight trimming ------------------------------------------------------------------------


def test_trim_leaves_small_weights_alone_apart_from_rescaling():
    w = pd.Series([0.5, 1.0, 2.0, 4.0])
    trimmed, rounds = trim_weights(w)
    assert rounds == 1
    assert trimmed.tolist() == pytest.approx((w / w.mean()).tolist())


def test_trim_caps_and_rescales_until_max_is_at_cap():
    w = pd.Series([1.0] * 98 + [30.0, 60.0])
    trimmed, rounds = trim_weights(w)
    assert trimmed.mean() == pytest.approx(1.0)
    assert trimmed.max() <= WEIGHT_CAP
    assert 1 < rounds < 20
    # order is kept: the heaviest respondents stay the heaviest
    assert trimmed.iloc[-1] >= trimmed.iloc[-2] >= trimmed.iloc[0]


def test_trim_stops_after_20_rounds():
    w = pd.Series([1.0] * 900 + [12.0] * 100)  # needs 56 rounds to land exactly on 5
    trimmed, rounds = trim_weights(w, max_rounds=20)
    assert rounds == 20
    assert trimmed.mean() == pytest.approx(1.0)
    assert WEIGHT_CAP < trimmed.max() < WEIGHT_CAP + 1e-4


def test_trim_rejects_non_positive_weights():
    with pytest.raises(ClassificationError):
        trim_weights(pd.Series([1.0, 0.0, 2.0]))
