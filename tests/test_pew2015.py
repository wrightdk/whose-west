"""Tests for the Pew Spring 2015 adapter, wording sheet and Stage A report.

Kept apart from tests/test_adapters.py during Stage A (another session was editing that file);
Stage B moves the adapter tests there.
"""

import pandas as pd
import pyreadstat
import pytest

from src.adapters import pew2015
from src.adapters.common import classify_label, looks_missing
from src.pew2015_stage_a import gb_only
from src.pew2015_wording import Para, bind_codes, fill, model_wording, parse_questions

needs_sav = pytest.mark.skipif(not pew2015.SAV.exists(), reason="Pew .sav not in data/raw/")


# --- Missing codes declared by label -------------------------------------------------------


@pytest.mark.parametrize(
    "label, expected",
    [("Don’t know", True), ("Don't know", True), ("Refused", True), ("Very favorable", False),
     ("Same (Volunteered)", False), ("Climate change does not exist (Volunteered)", False)],
)
def test_looks_missing(label, expected):
    assert looks_missing(label) is expected


@pytest.mark.parametrize(
    "label, cls",
    [("Don’t know", "dont_know"), ("Refused", "refused"), ("Depends (Volunteered)", "volunteered"),
     ("None / There is no leading economic power (Volunteered)", "volunteered"), ("Support", "substantive")],
)
def test_pew_labels_classify(label, cls):
    # as code_table classifies them with missing_from_labels=True
    assert classify_label(label, looks_missing(label)) == cls


# --- UK regions -----------------------------------------------------------------------------


def test_uk_region():
    stratum = pd.Series([1, 11, 12, 98, 99, 99, 12])
    region = pd.Series([9, 2, 14, 5, 99, 14, 99])
    assert pew2015.uk_region(stratum, region).tolist() == ["GB", "GB", "NI", "GB", "unknown", "NI", "NI"]


# --- Wording --------------------------------------------------------------------------------


def test_fill_and_model_wording():
    q57 = ("If the (survey country) government used torture against people suspected of terrorism "
           "to try to gain information about possible attacks in our country, do you think this could "
           "be justified or could not be justified?")
    assert fill(q57, "GB").startswith("If the British government")
    assert fill(q57, "US").startswith("If the U.S. government")
    m = model_wording(q57)
    assert m.startswith("If the government used torture") and "attacks in this country" in m
    # the US named as a country in its own right stays named (foreign for British respondents)
    assert model_wording("Do you support or oppose the U.S. military actions against ISIS?") == \
        "Do you support or oppose the US military actions against ISIS?"
    assert "petrol" in model_wording("burning coal or [gas/petrol].") and "gas" in fill("[gas/petrol]", "US")
    assert model_wording("the media can report the news without <state or government> censorship") == \
        "the media can report the news without government censorship"
    assert model_wording("Japan OR") == "Japan"
    assert model_wording("Statements that criticize the government’s policies") == \
        "Statements that criticise the government’s policies"


def test_parse_questions_items_and_options():
    paras = [
        Para("Q30\tFor each of the following, do you think ...", False),
        Para("[INTERVIEWER INSTRUCTION: READ]", False),
        Para("a.\tStatements that criticize the government’s policies", False),
        Para("b.\tStatements that are offensive to minority groups", False),
        Para("People should be able to say these things publicly", True),
        Para("Government should be able to prevent people from saying these things", True),
        Para("8\tDon’t know (DO NOT READ)", False),
        Para("ASK ALL", False),
        Para("Q56\tHow important is it to have this in our country? [INSERT ITEM].", False),
        Para("people can practice their religion freely", True),
        Para("1\tVery important", False),
        Para("2\tSomewhat important", False),
    ]
    qs = parse_questions(paras)
    assert [i for i, _ in qs["30"].items] == ["a", "b"]
    assert [c for c, _ in qs["30"].options] == [None, None, 8]
    assert qs["56"].items == [("a", "people can practice their religion freely")]
    assert [c for c, _ in qs["56"].options] == [1, 2]


def test_bind_codes():
    labels = {1: "People should be able to say these things publically",
              2: "Government should be able to prevent people from saying these things",
              8: "Don't know", 9: "Refused"}
    opts = [(None, "People should be able to say these things publicly"),
            (None, "Government should be able to prevent people from saying these things")]
    assert bind_codes("Q30A", opts, labels) == [1, 2]
    with pytest.raises(ValueError):
        bind_codes("Q30A", list(reversed(opts)), labels)  # text must match its code's label


# --- Stage A --------------------------------------------------------------------------------


def test_gb_only_drops_regions():
    long = pd.DataFrame({"respondent_id": ["a", "b", "c", "d"], "var": "Q1"})
    region = pd.DataFrame({"respondent_id": ["a", "b", "c"], "uk_region": ["GB", "NI", "unknown"]})
    assert gb_only(long, region, {"NI"})["respondent_id"].tolist() == ["a", "c", "d"]
    assert gb_only(long, region, {"NI", "unknown"})["respondent_id"].tolist() == ["a", "d"]


# --- With the raw file ----------------------------------------------------------------------


@needs_sav
def test_pew2015_questions_asked_of_all():
    df, _ = pyreadstat.read_sav(pew2015.SAV, usecols=["COUNTRY", *pew2015.QUESTIONS], user_missing=True)
    sub = df[df["COUNTRY"].isin([pew2015.UK_CODE, pew2015.US_CODE])]
    assert not sub[list(pew2015.QUESTIONS)].isna().any().any()


@needs_sav
def test_pew2015_adapter_limit(tmp_path):
    long = pew2015.main(["--limit", "5", "--out-dir", str(tmp_path), "--mapping-dir", str(tmp_path)])
    assert set(long["country"]) == {"GB", "US"}
    assert long["var"].nunique() == 5
    assert long.groupby("country")["respondent_id"].nunique().to_dict() == {"GB": 999, "US": 1003}
    assert (tmp_path / "mapping_pew2015.csv").exists()
    # the region table goes beside the test run's tables, never over the real file
    assert (tmp_path / "regions" / "pew2015.parquet").exists()


def test_region_path():
    assert pew2015.region_path([]) == pew2015.REGION_FILE
    assert pew2015.region_path(["--limit", "5"]).parent.parent.name == "limit5"


@needs_sav
def test_pew2015_wording_limit(tmp_path):
    from src.pew2015_wording import main

    df = main(["--limit", "5", "--out", str(tmp_path / "w.csv")])
    assert len(df) == 5 and df["option_codes"].str.match(r"^c\d+( \| c\d+)*$").all()
