import importlib

import pandas as pd
import pytest

from src.adapters.common import CODE_CLASSES, ClassificationError, classify_label

ADAPTERS = ["issp2016", "issp2018", "issp2021", "issp2021_gb"]
EXPECTED_COUNTRIES = {
    "issp2016": {"GB", "US"},
    "issp2018": {"GB", "US"},
    "issp2021": {"US"},
    "issp2021_gb": {"GB"},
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
        "respondent_id", "module", "country", "var", "raw_code", "code_class", "weight"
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
    assert long["weight"].notna().all()
    assert (long["weight"] > 0).all()
    # one weight per respondent
    assert (long.groupby("respondent_id")["weight"].nunique() == 1).all()
