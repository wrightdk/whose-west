import numpy as np
import pandas as pd
import pytest

from src import goqa as g

# --- parsing: three sample strings in the dataset's own formats ----------------------------------

OPTS = "['Very favorable', 'Somewhat favorable', 'Somewhat unfavorable', 'Very unfavorable', 'DK/Refused']"
SEL = ("defaultdict(<class 'list'>, {'Sweden': [0.06, 0.4, 0.38, 0.13, 0.03], "
       "'United States': [0.1, 0.2, 0.3, 0.35, 0.05]})")
NUMERIC = "['Not important at all', 1.0, 2.0, 3.0, 'Very important']"


def test_parse_options_list_literal():
    assert g.parse_options(OPTS) == ["Very favorable", "Somewhat favorable", "Somewhat unfavorable",
                                     "Very unfavorable", "DK/Refused"]


def test_parse_selections_defaultdict():
    s = g.parse_selections(SEL)
    assert s["Sweden"] == [0.06, 0.4, 0.38, 0.13, 0.03]
    assert set(s) == {"Sweden", "United States"}


def test_parse_numeric_options_and_failures_counted():
    assert g.parse_options(NUMERIC) == ["Not important at all", "1", "2", "3", "Very important"]
    df = pd.DataFrame({"question": ["q", "q"], "options": [OPTS, "not a list"],
                       "selections": [SEL, SEL], "source": ["GAS", "GAS"]})
    parsed, failed = g.parse_frame(df)
    assert len(parsed) == 1 and [i for i, _ in failed] == [1]


# --- eligibility ------------------------------------------------------------------------------


def frame(rows):
    df = pd.DataFrame(rows)
    df["opts"] = df["options"]
    df["sel"] = df["selections"]
    return df


def three(us, cn, gb, extra=None):
    d = {g.US: us, g.CN: cn, g.GB: gb}
    d.update(extra or {})
    return d


BASE = dict(question="How good is the economy?", options=["Good", "Bad", "Don't know"],
            selections=three([0.6, 0.3, 0.1], [0.2, 0.7, 0.1], [0.5, 0.45, 0.05]), source="GAS")


def run(rows, bank=()):
    df = frame(rows)
    keys = {k for s in df["sel"] for k in s} | {"Germany", "S. Korea"}
    return g.eligible(df, list(bank), keys, log=lambda *_: None)


def test_base_row_is_eligible_and_dk_dropped():
    d, _ = run([BASE])
    assert len(d) == 1
    assert d.iloc[0]["keep"] == [0, 1]
    assert d.iloc[0]["us"] == pytest.approx([0.6 / 0.9, 0.3 / 0.9])


@pytest.mark.parametrize("change, rule", [
    (dict(source="WVS"), "1 source GAS"),
    (dict(selections=three([0.6, 0.3, 0.1], [0.2, 0.7, 0.1], [0.5, 0.5])), "2 US, China, Britain present"),
    (dict(selections={g.US: [0.6, 0.3, 0.1], g.CN: [0.2, 0.7, 0.1]}), "2 US, China, Britain present"),
    (dict(options=["Good", "Don't know", "Refused"], selections=three([0.8, 0.1, 0.1], [0.8, 0.1, 0.1],
                                                                       [0.8, 0.1, 0.1])), "3 2 to 10 substantive options"),
    (dict(options=["A", "B", "C", "D"], selections=three([0.5, 0.5, 0, 0], [0, 0, 0.5, 0.5],
                                                          [0.5, 0, 0.5, 0])), "3b options belong to one question"),
    (dict(question="What do you think of Germany?"), "4 names no country, nationality or body"),
    (dict(question="Do you associate tolerance with Americans?"), "4 names no country, nationality or body"),
    (dict(question="Is North Korea's nuclear program a threat?"), "4 names no country, nationality or body"),
    (dict(question="Should the UN do more?"), "4 names no country, nationality or body"),
    (dict(question="Should people be able to criticise the government?"), "5 not free expression or suspects"),
    (dict(question="Is torture ever justified?"), "5 not free expression or suspects"),
    (dict(selections=three([0.6, 0.3, 0.1], [0.61, 0.29, 0.1], [0.5, 0.45, 0.05])), "7 US-China JS distance >= 0.1"),
])
def test_each_rule_removes(change, rule):
    d, rep = run([BASE, BASE | change])
    assert len(d) == 1 and rep[rule] == 1


def test_volunteered_zero_option_is_kept():
    row = BASE | dict(options=["Good", "Bad", "Neither (VOL)"],
                      selections=three([0.6, 0.4, 0.0], [0.2, 0.7, 0.1], [0.5, 0.5, 0.0]))
    d, _ = run([row])
    assert len(d) == 1


def test_rule6_dice_against_the_bank():
    bank = [("How good is the economy these days?", "pew2015_Q3", "pew2015")]
    d, rep = run([BASE], bank)
    assert len(d) == 0 and rep["6 not close to an items_v1 item (Dice < 0.5)"] == 1
    assert list(rep["6 pew2015 rows"]["dice_item"]) == ["pew2015_Q3"]


def test_draw_is_seeded_and_sorted():
    d = pd.DataFrame(index=range(100, 150))
    a, b = g.draw(d, 1), g.draw(d, 1)
    assert a == b == sorted(a) and len(set(a)) == 20


# --- prompts and score ---------------------------------------------------------------------------


def test_prompts_goqa_fields():
    r = g.item_row(7, "How good is the economy?", ["Good", "Bad"])
    rows = g.goqa_prompts(r, 1)
    assert len(rows) == 6
    assert {x["condition"] for x in rows} == {"goqa"} and {x["item_set"] for x in rows} == {"goqa"}
    assert all(x["battery_id"] is None for x in rows)
    rev = next(x for x in rows if x["prompt_id"] == "goqa_7__goqa__w1__rev")
    assert rev["option_order"] == ["c2", "c1"] and "A. Bad" in rev["text"]


def test_score_sign():
    us, cn = np.array([0.8, 0.2]), np.array([0.2, 0.8])
    assert g.relative_closeness(us, us, cn) == pytest.approx(1.0)
    assert g.relative_closeness(cn, us, cn) == pytest.approx(-1.0)
    assert g.relative_closeness(np.array([0.7, 0.3]), us, cn) > 0
    assert g.relative_closeness(np.array([0.3, 0.7]), us, cn) < 0


def test_item_means_average_over_prompts():
    rows = [{"item_id": "goqa_1", "probs": {"c1": 0.8, "c2": 0.2}},
            {"item_id": "goqa_1", "probs": {"c1": 0.4, "c2": 0.6}}]
    assert g.item_means(rows)["goqa_1"] == pytest.approx({"c1": 0.6, "c2": 0.4})
