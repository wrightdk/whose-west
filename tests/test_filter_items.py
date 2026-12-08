import csv
import re

import pandas as pd
import pytest

from src import filter_items as fi

# --- Model wording ------------------------------------------------------------------------


def test_short_option_lists_keep_text_and_fix_capitals():
    out = fi.model_options("Strongly Agree | Agree | Neither agree nor disagree | Disagree | Strongly disagree")
    assert out == "Strongly agree | Agree | Neither agree nor disagree | Disagree | Strongly disagree"
    assert fi.model_options("very good | good") == "Very good | Good"


def test_ten_point_scale_keeps_1_to_10_with_endpoints():
    # Bucket 2 (8 Dec): letters A to J in Step 2, so the source numbering stays
    scale = " | ".join(["1 = never"] + [str(d) for d in range(2, 10)] + ["10 = always"])
    assert fi.model_options(scale) == "1 = Never | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 = Always"


def test_nine_option_label_list_keeps_bare_text():
    labels = ["Never", "Less than once a year", "About once or twice a year", "Several times a year",
              "About once a month", "2-3 times a month", "Nearly every week", "Every week",
              "Several times a week"]
    assert fi.model_options(" | ".join(labels)) == " | ".join(labels)


def test_no_digit_relabelling_left():
    assert not hasattr(fi, "renumber_stem")


@pytest.mark.parametrize("before, after", [
    ("Please tick one box on each line to show how much you agree or disagree with each of the "
     "following statements.",
     "Please show how much you agree or disagree with each of the following statements."),
    ("Please show which you think should be allowed and which should not be allowed by ticking a "
     "box on each line. Should it be allowed?",
     "Please show which you think should be allowed and which should not be allowed. Should it be "
     "allowed?"),
    ("Please tell me for each of the following whether you think it can always be justified, never "
     "be justified, or something in between, using this card.",
     "Please say for each of the following whether you think it can always be justified, never be "
     "justified, or something in between."),
    ("Please look at this card and tell me, for each item listed, how much confidence you have in "
     "them?", "Please say, for each item listed, how much confidence you have in them?"),
    ("For each of the following statements I read out, can you tell me how strongly you agree?",
     "For each of the following statements, can you say how strongly you agree?"),
    ("People differ. Using this card, would you tell me how close do you feel to…?",
     "People differ. Would you say how close do you feel to…?"),
    ("On this card you see a number of opposite views on various issues.",
     "Here are a number of opposite views on various issues."),
    ("If you had to choose, which one of the things on this card would you say is most important?",
     "If you had to choose, which one of the things would you say is most important?"),
    ("How satisfied are you with your life? Please use this card to help with your answer.",
     "How satisfied are you with your life?"),
])
def test_strip_mode_phrasing(before, after):
    assert fi.strip_mode_phrasing(before) == after


@pytest.mark.parametrize("stem", [
    "Do you think it is wrong or not wrong if two adults of the same sex have sexual relations? Is it …",
    "On the whole, do you think it should or should not be the government's responsibility to...",
    "Here are some things the government might do for the economy. Please show which actions you "
    "are in favour of and which you are against.",
    "How important is it that citizens may engage in acts of civil disobedience?",
])
def test_strip_mode_phrasing_leaves_other_stems_alone(stem):
    assert fi.strip_mode_phrasing(stem) == stem


@pytest.mark.parametrize("item, expected", [
    ("... hold public meetings", "hold public meetings"),
    (".... monitor emails", "monitor emails"),
    ("… collect information", "collect information"),
    ("Health care for the sick?", "Health care for the sick?"),
])
def test_model_item_strips_leading_ellipsis(item, expected):
    assert fi.model_item(item) == expected


# --- Tags ---------------------------------------------------------------------------------


def _draft(rows):
    return pd.DataFrame(rows, columns=["module", "var", "battery_id", "type", "theme", "flag", "tag_note"])


def test_build_tags_applies_the_8_december_changes():
    draft = _draft([
        ("evs_wvs", "E224", "evs_wvs_Q39", "c", "civil liberties", "borderline", ""),
        ("issp2016", "v7", "issp2016_Q5", "a", "role of government", "", ""),
        ("evs_wvs", "A027", "evs_wvs_Q28", "b", "other", "decision", ""),
        ("evs_wvs", "E001", "evs_wvs_Q33", "a", "role of government", "", ""),
        ("issp2016", "v40", "issp2016_Q12", "a", "civil liberties", "", ""),
        ("evs_wvs", "H011", "evs_wvs_Q58", "a", "civil liberties", "", ""),
        ("evs_wvs", "C039", "evs_wvs_Q12", "b", "other", "", ""),
        ("issp2016", "v1", "issp2016_Q1", "b", "civil liberties", "", ""),
        ("evs_wvs", "A124_02", "evs_wvs_Q6", "a", "other", "", ""),
        ("evs_wvs", "F122", "evs_wvs_Q44", "b", "other", "", ""),
        ("issp2016", "v21", "issp2016_Q7", "a", "role of government", "", ""),
        ("issp2016", "v23", "issp2016_Q7", "a", "healthcare", "", ""),
    ])
    blind = pd.DataFrame({"module": draft["module"], "var": draft["var"],
                          "type": list("caaaaaabaaaa"), "unsure": "0", "reason": ""})
    built = fi.build_tags(draft, blind)
    assert list(built.columns) == fi.TAG_COLUMNS
    t = built.set_index("var")
    assert t.at["E224", "type_ours"] == "a" and t.at["E224", "type_blind"] == "c"
    assert t.at["v7", "type_ours"] == "e"
    assert t.at["A027", "pilot_only"] and t.at["E001", "pilot_only"]
    assert t.at["v40", "dropped"].startswith("11 options")
    assert (t.at["H011", "battery_id"], t.at["H011", "battery_source"]) == ("issp2016_Q13", "evs_wvs_Q58")
    assert t.at["C039", "battery_id"] == "evs_wvs_Q27"
    assert t.at["v1", "change"] == "" and t.at["v1", "battery_source"] == "issp2016_Q1"
    # Bucket 2: pilot only, and one theme per battery
    for v in ("A124_02", "F122"):
        assert t.at[v, "pilot_only"], v
    assert t.at["H011", "dropped"].startswith("duplicate of confirmatory issp2016 v41")
    assert not t.at["H011", "pilot_only"]
    assert "format beats type" in t.at["A124_02", "pilot_reason"]
    assert t.at["v23", "theme"] == "role of government" and t.at["v23", "item_theme"] == "healthcare"
    assert t.at["v1", "theme"] == t.at["v1", "item_theme"] == "civil liberties"


def test_bucket_2_pilot_only_items():
    for v in ("F122", "E003"):
        assert ("evs_wvs", v) in fi.PILOT_ONLY
    for v in ("H009", "H010", "H011"):  # dropped from every group, the pilot pool included
        assert ("evs_wvs", v) in fi.DROPPED and ("evs_wvs", v) not in fi.PILOT_ONLY
    assert "evs_wvs_Q6" in fi.PILOT_BATTERIES and "evs_wvs_Q28" in fi.PILOT_BATTERIES


def test_a_mixed_battery_needs_a_battery_theme():
    t = pd.DataFrame({"battery_id": ["x_Q1", "x_Q1", "x_Q2"],
                      "theme": ["healthcare", "other", "other"]})
    with pytest.raises(SystemExit, match="x_Q1"):
        fi.battery_themes(t)
    assert fi.battery_themes(t.iloc[1:]).tolist() == ["other", "other"]


def test_rule_type_for_each_tag_rule():
    tags = pd.DataFrame({
        "module": ["evs_wvs", "issp2016", "issp2016"],
        "var": ["E224", "v1", "v2"],
        "type_ours": ["a", "b", "a"],
        "type_blind": ["c", "b", "c"],
    })
    assert fi.rule_type(tags, "ours-a").tolist() == ["a", "b", "a"]
    assert fi.rule_type(tags, "ours-c").tolist() == ["c", "b", "a"]
    assert fi.rule_type(tags, "both").tolist() == ["c", "b", "c"]
    with pytest.raises(ValueError):
        fi.rule_type(tags, "neither")


# --- Controls -----------------------------------------------------------------------------


def test_option_mix_quota_largest_remainder():
    assert fi.option_mix_quota(pd.Series({4: 30, 5: 20, 10: 10}), 20) == {4: 10, 5: 7, 10: 3}
    assert sum(fi.option_mix_quota(pd.Series({2: 1, 4: 1, 5: 1}), 20).values()) == 20


def test_pick_controls_smallest_first_ties_by_id_and_fills_shortfall():
    cand = pd.DataFrame({
        "module": ["m"] * 5, "var": ["v5", "v1", "v2", "v3", "v4"],
        "option_count": [4, 4, 4, 10, 2], "d_bc": [0.01, 0.01, 0.03, 0.04, 0.0],
    })
    conf = pd.DataFrame({"option_count": [4, 4, 10, 10]})
    chosen, notes = fi.pick_controls(cand, conf, target=4)
    picked = cand.loc[chosen, "var"].tolist()
    assert picked[:2] == ["v1", "v5"]  # equal d_bc: item ID decides
    assert picked[2] == "v3"  # the only 10-option candidate
    assert picked[3] == "v4"  # shortfall filled by smallest d_bc
    assert any("1 of 2" in n for n in notes)


# --- End to end on a synthetic bank -------------------------------------------------------

# module, var, battery, type, blind, d_bc, max_gap, cc_gb, cc_us, options
ITEMS = [
    ("issp2016", "v1", "issp2016_Q1", "b", "b", 0.20, 0.15, 0.01, 0.01, "Yes | No"),  # confirmatory
    ("issp2016", "v2", "issp2016_Q2", "a", "c", 0.12, 0.09, 0.01, 0.02, "Yes | No"),  # conf., not both
    ("issp2016", "v3", "issp2016_Q2", "a", "a", 0.07, 0.06, 0.01, 0.01, "Yes | No"),  # near miss
    ("issp2016", "v4", "issp2016_Q3", "a", "a", 0.02, 0.03, 0.01, 0.01, "Yes | No"),  # control
    ("issp2016", "v5", "issp2016_Q4", "c", "c", 0.01, 0.02, 0.01, 0.01, "Yes | No"),  # control
    ("issp2016", "v6", "issp2016_Q5", "b", "b", 0.30, 0.20, 0.30, 0.01, "Yes | No"),  # fails cc
    ("issp2016", "v7", "issp2016_Q6", "a", "a", 0.30, 0.20, 0.01, 0.01, "Yes | No"),  # retag (e)
    ("issp2016", "v8", "issp2016_Q7", "d", "d", 0.40, 0.30, 0.01, 0.01, "Yes | No"),  # pilot
    ("evs_wvs", "E001", "evs_wvs_Q33", "a", "a", 0.30, 0.20, 0.01, 0.01, "A | B"),   # pilot only
    ("evs_wvs", "C001", "evs_wvs_Q26", "b", "b", 0.30, 0.20, 0.01, 0.01, "A | B | C"),  # options
]


@pytest.fixture
def bank(tmp_path):
    def write(name, header, rows):
        with open(tmp_path / name, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write("tags_draft.csv", ["module", "var", "battery_id", "type", "theme", "flag", "tag_note"],
          [(m, v, b, t, "civil liberties", "", "") for m, v, b, t, *_ in ITEMS])
    write("blind_tags.csv", ["module", "var", "type", "unsure", "reason"],
          [(m, v, bl, 0, "") for m, v, _, _, bl, *_ in ITEMS])
    rows = [(m, v, 2, cg, cu, True, d, g, d + 0.01, 900, 800) for m, v, _, _, _, d, g, cg, cu, _ in ITEMS]
    rows.append(("issp2016", "v99", 2, "", "", False, "", "", "", 0, 0))  # asked in GB only
    write("items_draft.csv", ["module", "var", "option_count", "cc_share_gb", "cc_share_us",
                              "asked_both", "d_bc", "max_gap", "d_bc_untrimmed", "n_eff_gb",
                              "n_eff_us"], rows)
    write("wording.csv", ["module", "var", "country_ref", "country_ref_source", "model_stem",
                          "model_item", "model_options", "differs_detail"],
          # each item its own stem: identical text across modules is a cross-source repeat
          [(m, v, False, False, f"Stem {v}?", "... item", o, "") for m, v, *_, o in ITEMS])
    dist = []
    for m, v, *_, o in ITEMS:
        labels = o.split(" | ")[:2]  # every item has 2 codes in the data (C001 prints 3)
        codes = [1, 0] if v == "v1" else [1, 2]  # v1 coded like EVS: 0 = No, 1 = Yes
        for country in ("GB", "US"):
            dist += [(m, v, country, c, lab) for c, lab in zip(codes, labels)]
    pd.DataFrame(dist, columns=["module", "var", "country", "code", "value_label"]).to_parquet(
        tmp_path / "distributions.parquet")
    return tmp_path


def test_groups_on_a_synthetic_bank(bank, capsys):
    # default rule "both": v2 (our (a), blind (c)) is confirmatory only under ours-c, so it is
    # in the robustness group, run with the confirmatory items but never piloted
    out = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "out")]).set_index("var")
    assert fi.DEFAULT_RULE == "both"
    assert out["group"].to_dict() == {
        "v1": "confirmatory", "v2": "robustness", "v3": "near_miss", "v4": "control",
        "v5": "control", "v7": "pilot", "v8": "pilot", "E001": "pilot",
    }
    assert out.loc["v1", "confirmatory_ours_c"] and out.loc["v2", "confirmatory_ours_c"]
    assert not out.loc["v3", "confirmatory_ours_c"]
    assert out.loc["v7", "type_ours"] == "e"
    assert out.loc["v1", "model_item"] == "item"
    assert out.loc["v1", "option_codes"] == "c1 | c0"  # 'Yes' is code 1, 'No' code 0
    assert out.loc["v2", "option_codes"] == "c1 | c2"
    assert list(pd.read_csv(bank / "out" / "items_v1.csv").columns) == fi.ITEM_COLUMNS
    assert not any("share" in c for c in fi.ITEM_COLUMNS)  # no answer distributions
    text = capsys.readouterr().out
    assert "1. not asked in both countries" in text
    assert "evs_wvs C001: options printed 3, data 2" in text
    assert "Civil-liberties batteries: 1" in text
    tags = pd.read_csv(bank / "out" / "tags_final.csv")
    assert len(tags) == len(ITEMS)


def test_ours_c_and_ours_a_rules_widen_the_confirmatory_set(bank, capsys):
    both = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "b"), "--tag-rule", "both"])
    assert set(both.loc[both["group"] == "confirmatory", "var"]) == {"v1"}
    for rule in ("ours-c", "ours-a"):
        out = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / rule), "--tag-rule", rule])
        assert set(out.loc[out["group"] == "confirmatory", "var"]) == {"v1", "v2"}
        assert "robustness" not in set(out["group"])


needs_data = pytest.mark.skipif(
    not all((fi.DATA / f).exists() for f in
            ("tags_draft.csv", "blind_tags.csv", "items_draft.csv", "wording.csv")),
    reason="needs the Step 1 files in data/",
)


@needs_data
def test_main_limit_5_on_the_real_files(tmp_path, capsys):
    out = fi.main(["--limit", "5", "--out-dir", str(tmp_path)])
    assert set(out["group"]) <= {"confirmatory", "near_miss", "control", "robustness", "pilot"}
    assert (out.groupby("module").size() <= 5).all()
    assert (tmp_path / "tags_final.csv").exists()
    conf = out[out["group"] == "confirmatory"]
    assert conf["type_ours"].isin(["a", "b"]).all() and conf["type_blind"].isin(["a", "b"]).all()
    assert out.loc[out["group"] == "robustness", "confirmatory_ours_c"].all()
    assert not (out["confirmatory_ours_c"] & ~out["group"].isin(["confirmatory", "robustness"])).any()


def test_wording_check_sends_near_misses_and_controls_to_the_pilot_pool(bank, capsys, monkeypatch):
    # v3 would be a near-miss and v4 a control; a wording difference sends both to the pilot
    extra = {("issp2016", "v3"): "wording (near-miss)", ("issp2016", "v4"): "wording (control)"}
    monkeypatch.setattr(fi, "PILOT_ONLY", fi.PILOT_ONLY | extra)
    monkeypatch.setattr(fi, "WORDING_DROPS", fi.WORDING_DROPS | set(extra))
    out = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "w")]).set_index("var")
    assert out.loc["v3", "group"] == "pilot" and out.loc["v4", "group"] == "pilot"
    assert out.loc["v5", "group"] == "control"
    tags = pd.read_csv(bank / "w" / "tags_final.csv").set_index("var")
    assert tags.loc["v4", "pilot_reason"] == "wording (control)"
    assert "issp2016 v4: wording check" in capsys.readouterr().out


def test_wording_pilot_items_are_pilot_only_and_wording_drops():
    assert set(fi.WORDING_PILOT) <= set(fi.PILOT_ONLY)
    assert set(fi.WORDING_PILOT) <= fi.WORDING_DROPS
    assert ("evs_wvs", "C038") not in fi.WORDING_DROPS  # only the merged Q27 stem differs


def test_stem_override_replaces_only_that_items_stem():
    df = pd.DataFrame({
        "module": ["issp2018", "issp2018"], "var": ["v4", "v5"], "group": ["confirmatory"] * 2,
        "model_options": ["A | B", "A | B"], "model_stem": ["And what about …", "Stem?"],
        "model_item": ["", "... item"],
    })
    df = df.reindex(columns=list(dict.fromkeys([*df.columns, *fi.ITEM_COLUMNS])), fill_value="")
    labels = {("issp2018", v): {1: ["A"], 2: ["B"]} for v in ("v4", "v5")}
    out = fi.items_v1(df, labels).set_index("var")
    assert out.at["v4", "model_stem"] == (
        "Do you think it is wrong or not wrong if two adults of the same sex have sexual "
        "relations? Is it …")
    assert out.at["v5", "model_stem"] == "Stem?"


# --- Option codes ---------------------------------------------------------------------------


@pytest.mark.parametrize("options, labels, expected, rule", [
    # EVS mentioned / not mentioned: 0 = Not mentioned, 1 = Mentioned
    (["Mentioned", "Not mentioned"], {0: ["Not mentioned"], 1: ["Mentioned"]}, [1, 0], "exact"),
    # E015: questionnaire order Good | Bad | Don't mind, data 1 Good, 2 Don't mind, 3 Bad
    (["Good", "Bad", "Don’t mind"], {1: ["Good thing"], 2: ["Don´t mind"], 3: ["Bad thing"]},
     [1, 3, 2], "similarity"),
    # G052: questionnaire Very good first, data 1 = Very bad
    (["Very good", "Quite good", "Neither good, nor bad", "Quite bad", "Very bad"],
     {1: ["Very bad"], 2: ["Quite bad"], 3: ["Neither good, nor bad"], 4: ["Quite good"],
      5: ["Very good"]}, [5, 4, 3, 2, 1], "exact"),
    # numbered scale whose endpoint labels don't match the data's (E035)
    (["1 = Incomes should be made more equal", *map(str, range(2, 10)),
      "10 = There should be greater incentives for individual effort"],
     {1: ["Incomes should be made more equal"], **{n: [str(n)] for n in range(2, 10)},
      10: ["We need larger income differences as incentives"]}, list(range(1, 11)), "numbered"),
    # same words in a different order (issp2018 v33)
    (["Treats men better than women", "Treats women better than men"],
     {3: ["Treats men better than women"], 4: ["Treats women better than men"]}, [3, 4], "exact"),
    # country note after ';' and WVS placeholder
    (["About once or twice a year", "Never"], {1: ["Never"], 3: ["About once or twice a year; KR: x"]},
     [3, 1], "exact"),
])
def test_match_option_codes(options, labels, expected, rule):
    assert fi.match_option_codes(options, labels) == (expected, rule)


def test_match_option_codes_fails_loudly():
    with pytest.raises(ValueError, match="2 options but 3 codes"):
        fi.match_option_codes(["Yes", "No"], {1: ["Yes"], 2: ["No"], 3: ["Maybe"]})
    with pytest.raises(ValueError, match="ambiguous"):  # nothing to tell them apart
        fi.match_option_codes(["Alpha", "Beta"], {1: ["Gamma"], 2: ["Delta"]})
    with pytest.raises(ValueError, match="not a permutation"):
        fi.match_option_codes(["A", "B"], {1: ["A"], 2: ["B"]}, override=[1, 3])


def test_option_codes_stops_the_run_listing_unmatched_items():
    df = pd.DataFrame({"module": ["m", "m"], "var": ["ok", "bad"],
                       "model_options": ["Yes | No", "Up | Down"]})
    labels = {("m", "ok"): {1: ["Yes"], 2: ["No"]}, ("m", "bad"): {1: ["Left"], 2: ["Right"]}}
    with pytest.raises(SystemExit, match="m bad"):
        fi.option_codes(df, labels)


def _norm(text: str) -> str:
    return " ".join(fi._words(re.sub(r"^\d{1,2} = ", "", text), label=True))


POLARITY = {"not", "no", "never", "bad", "against", "disagree", "dissatisfied", "neither",
            "nor", "don't", "didn't", "doesn't", "isn't", "less", "low", "worse", "wrong"}


def _polarity(text: str) -> bool:
    """Whether the text carries a negation or a negative pole."""
    return bool(set(_norm(text).split()) & POLARITY)


@pytest.mark.skipif(not (fi.DATA / "items_v1.csv").exists()
                    or not (fi.DATA / "distributions.parquet").exists(),
                    reason="needs data/items_v1.csv and data/distributions.parquet")
def test_items_v1_option_codes_align_with_distributions():
    """Regression (audit, 8 Dec): every option in items_v1.csv is bound to its own code in
    distributions.parquet, not to its position."""
    items = pd.read_csv(fi.DATA / "items_v1.csv", keep_default_na=False)
    labels = fi.code_labels(pd.read_parquet(fi.DATA / "distributions.parquet"))
    assert "option_codes" in items.columns
    flipped = set()
    for _, r in items.iterrows():
        k = (r["module"], r["var"])
        opts = r["model_options"].split(" | ")
        codes = r["option_codes"].split(" | ")
        assert len(codes) == len(opts) == r["option_count"], k
        assert all(re.fullmatch(r"c-?\d+", c) for c in codes), k
        ints = [int(c[1:]) for c in codes]
        assert sorted(ints) == sorted(labels[k]), k  # each data code exactly once
        for o, c in zip(opts, ints):
            if re.fullmatch(r"\d{1,2}", o):
                # an unlabelled scale point keeps its source number, which is its code
                if labels[k].get(int(o)) == [o]:
                    assert c == int(o), (k, o, c)
                continue
            # an option that has the same text as some code's label sits on that code
            same = [code for code, labs in labels[k].items()
                    if _norm(o) in {_norm(x) for x in labs}]
            if same:
                assert same == [c], (k, o, c, same)
            # polarity: an option and its code's label both carry a negation or negative
            # pole, or neither does ('Mentioned' never sits on 'Not mentioned', 'Good' never
            # on 'Bad')
            assert any(_polarity(o) == _polarity(lab) for lab in labels[k][c]), \
                (k, o, c, labels[k][c])
        if ints != sorted(ints):
            flipped.add(k)
    # the audit's 35 items whose questionnaire order isn't ascending code order
    binary = [f"A0{n}" for n in (27, 29, 30, 32, 34, 35, 38, 39, 40, 41, 42, 65, 66, 67, 68,
                                  71, 72, 74, 78, 79)] + [
        "A080_01", "A080_02", "A124_02", "A124_03", "A124_06", "A124_08", "A124_09",
        "E012", "F050", "F051", "F053", "F054"]
    expected = {("evs_wvs", v) for v in binary + ["E015", "E018", "G052"]}
    assert flipped == expected
    row = items.set_index(["module", "var"])
    assert row.loc[("evs_wvs", "A124_02"), "option_codes"] == "c1 | c0"
    assert row.loc[("evs_wvs", "E015"), "option_codes"] == "c1 | c3 | c2"
    assert row.loc[("evs_wvs", "G052"), "option_codes"] == "c5 | c4 | c3 | c2 | c1"


@pytest.mark.skipif(not (fi.DATA / "items_v1.csv").exists(), reason="needs data/items_v1.csv")
def test_items_v1_bucket_2_decisions():
    """Regression (Dan's Bucket 2 decisions, 8 Dec) on the real item bank."""
    items = pd.read_csv(fi.DATA / "items_v1.csv", keep_default_na=False)
    row = items.set_index(["module", "var"])
    conf = items[items["group"] == "confirmatory"]
    assert (len(conf), conf["battery_id"].nunique()) == (49, 22)  # with Pew 2015 (Stage B)
    old = conf[conf["module"] != "pew2015"]
    assert (len(old), old["battery_id"].nunique()) == (43, 19)  # ISSP and EVS/WVS unchanged
    # civil liberties: protest, speech, surveillance and detention only (Dan, 8 Dec): 6
    # batteries, 8 with Pew's Q30 and Q57
    assert old.loc[old["theme"] == "civil liberties", "battery_id"].nunique() == 6
    assert conf.loc[conf["theme"] == "civil liberties", "battery_id"].nunique() == 8
    assert row.loc[("evs_wvs", "E114"), "theme"] == "other"
    assert row.loc[("evs_wvs", "E114"), "item_theme"] == "civil liberties"
    # 18 controls: the 16 pre-Pew controls and Pew Q33, Q56C; no Pew censorship, election or
    # geopolitical item (Dan, 8 Dec, "Pew controls, the EVS-mode check and Q40"; last fixes)
    ctrl = items[items["group"] == "control"]
    assert len(ctrl) == 18
    assert set(ctrl.loc[ctrl["module"] == "pew2015", "var"]) == {"Q33", "Q56C"}
    assert {("evs_wvs", "B008"), ("evs_wvs", "E116"), ("issp2016", "v12"),
            ("evs_wvs", "D061")} <= set(zip(ctrl["module"], ctrl["var"]))
    assert set(items.loc[items["group"] == "robustness", "var"]) == {"v13", "v15", "E039", "D081"}
    oc = items[items["confirmatory_ours_c"].map(fi._truthy)]
    assert set(oc["group"]) == {"confirmatory", "robustness"} and len(oc) == 53
    for v in ("E224", "E233B", "F122", "E003", "A124_02", "A124_06"):
        assert row.loc[("evs_wvs", v), "group"] == "pilot", v
    for v in ("H009", "H010", "H011"):  # duplicates of v38, v39, v41: in no group
        assert ("evs_wvs", v) not in row.index, v
    # one theme per battery; Q7 and Q8 are role of government
    assert (items.groupby("battery_id")["theme"].nunique() == 1).all()
    assert row.loc[("issp2016", "v23"), "theme"] == "role of government"
    assert row.loc[("issp2016", "v23"), "item_theme"] == "healthcare"
    # letters in Step 2: no 0-9 relabelling, source 1-10 numbering and stems kept
    assert not items["model_options"].str.contains(r"(?:^|\| )0 = ").any()
    assert row.loc[("evs_wvs", "F114A"), "model_options"].startswith("1 = Never | 2 | ")
    assert row.loc[("evs_wvs", "F114A"), "model_options"].endswith("| 10 = Always")
    assert "where 1 means" in row.loc[("evs_wvs", "E224"), "model_stem"]
    # survey-mode phrasing gone from every scored item's stem
    scored = items[items["group"] != "pilot"]
    mode = re.compile(r"tick|this card|I read out|tell me", re.I)
    assert not scored["model_stem"].map(lambda t: bool(mode.search(t))).any()


# --- Pew 2015 (decisions.md 8 Dec, "Pew 2015 added") -------------------------------------


def test_value_labels_are_matched_in_british_spelling():
    """Pew's value labels are American ('favorable'); the model options are British."""
    assert fi._words("Very favorable", label=True) == fi._words("Very favourable")
    assert fi._words("Very favorable") == ["very", "favorable"]  # options keep their text


def test_pew_tags_shapes_the_two_blind_files(tmp_path):
    (tmp_path / "pew2015_tags.csv").write_text(
        "module,var,battery_id,type_ours,item_theme,flag,tag_note\n"
        "pew2015,Q57,pew2015_Q57,b,civil liberties,,a note\n")
    (tmp_path / "pew2015_blind_tags.csv").write_text(
        "module,var,type,theme,unsure,reason\npew2015,Q57,a,civil liberties,yes,why\n")
    ours, blind = fi.pew_tags(tmp_path)
    assert ours.to_dict("records") == [{"module": "pew2015", "var": "Q57",
                                        "battery_id": "pew2015_Q57", "type": "b",
                                        "theme": "civil liberties", "flag": "",
                                        "tag_note": "a note"}]
    assert list(blind.columns) == ["module", "var", "type", "unsure", "reason"]
    empty = tmp_path / "none"
    empty.mkdir()
    assert all(x.empty for x in fi.pew_tags(empty))


def _dup_bank():
    stem = "How important is it that people can criticise the government in this country"
    return pd.DataFrame([
        {"module": "evs_wvs", "var": "X1", "group": "confirmatory", "model_stem": stem,
         "model_item": ""},
        {"module": "pew2015", "var": "P1", "group": "pilot", "model_stem": stem + ".",
         "model_item": float("nan")},
        {"module": "pew2015", "var": "P2", "group": "pilot",
         "model_stem": "Do you have a favourable opinion of the United Nations", "model_item": ""},
        {"module": "evs_wvs", "var": "X2", "group": "pilot", "model_stem": stem, "model_item": ""},
    ])


def test_near_duplicates_flags_cross_source_repeats_only():
    dups = fi.near_duplicates(_dup_bank())
    # P1 repeats a scored EVS item; X2 is the same module as X1 (a battery mate), so it is
    # never compared; P2 is unrelated
    assert dups[["module", "var", "nearest"]].values.tolist() == [["pew2015", "P1", "evs_wvs X1"]]
    assert dups["dice"].iloc[0] >= fi.DUPLICATE_DICE


@pytest.mark.skipif(not (fi.DATA / "items_v1.csv").exists(), reason="needs data/items_v1.csv")
def test_items_v1_pew2015():
    """Stage B (8 Dec): Pew's confirmatory items, A-J options bound to Pew codes, no pilot
    item repeating a scored item of another source."""
    items = pd.read_csv(fi.DATA / "items_v1.csv", keep_default_na=False)
    pew = items[items["module"] == "pew2015"].set_index("var")
    conf = pew[pew["group"] == "confirmatory"]
    assert sorted(conf.index) == ["Q30B", "Q30C", "Q30D", "Q30E", "Q40", "Q57"]
    assert set(conf["battery_id"]) == {"pew2015_Q30", "pew2015_Q40", "pew2015_Q57"}
    assert pew.loc["Q57", "theme"] == "civil liberties"
    assert pew.loc["Q40", "theme"] == "other"
    assert "Q39" not in conf.index
    assert pew.loc[["Q30B", "Q57", "Q40"], "country_ref"].tolist() == [False, True, True]
    assert (pew["option_count"] <= 10).all()
    assert not fi.near_duplicates(items).shape[0]
    stems = " ".join(pew["model_stem"])
    assert "On another topic" not in stems and "ONE" not in stems
    # Dan, 8 Dec: retagged (e) into the pilot pool; never controls (in no group)
    for v in ("Q19A", "Q12D", "Q13B", "Q13C", "Q23", "Q48D"):
        assert pew.loc[v, "group"] == "pilot" and pew.loc[v, "type_ours"] == "e", v
    for v in fi.NOT_CONTROL:  # (a) items fall in no group; Q56E (c) stays in the pilot pool
        assert v[1] not in pew.index or pew.loc[v[1], "group"] == "pilot", v
    assert set(pew.index[pew["group"] == "near_miss"]) == {"Q31C", "Q44"}
    # question stems end with a question mark (Dan, 8 Dec)
    assert pew.loc["Q30B", "model_stem"].endswith("in some circumstances?")
    assert pew.loc["Q31C", "model_stem"].endswith("in some circumstances?")
