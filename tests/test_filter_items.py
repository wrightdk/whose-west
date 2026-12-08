import csv

import pandas as pd
import pytest

from src import filter_items as fi

# --- Model wording ------------------------------------------------------------------------


def test_short_option_lists_keep_text_and_fix_capitals():
    out, renum = fi.model_options("Strongly Agree | Agree | Neither agree nor disagree | Disagree | Strongly disagree")
    assert out == "Strongly agree | Agree | Neither agree nor disagree | Disagree | Strongly disagree"
    assert not renum
    assert fi.model_options("very good | good")[0] == "Very good | Good"


def test_ten_point_scale_becomes_digits_0_to_9_with_endpoints():
    scale = " | ".join(["1 = never"] + [str(d) for d in range(2, 10)] + ["10 = always"])
    out, renum = fi.model_options(scale)
    assert out == "0 = Never | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 = Always"
    assert renum


def test_nine_option_label_list_gets_digits():
    labels = ["Never", "Less than once a year", "About once or twice a year", "Several times a year",
              "About once a month", "2-3 times a month", "Nearly every week", "Every week",
              "Several times a week"]
    out, renum = fi.model_options(" | ".join(labels))
    assert out.split(" | ")[0] == "0 = Never" and out.split(" | ")[-1] == "8 = Several times a week"
    assert "5 = 2-3 times a month" in out
    assert not renum


def test_renumber_stem_follows_the_options():
    assert fi.renumber_stem("On a scale from 1 to 10 where 1 is not satisfied at all and 10 is "
                            "completely satisfied, how satisfied") == \
        "On a scale from 0 to 9 where 0 is not satisfied at all and 9 is completely satisfied, how satisfied"
    assert fi.renumber_stem("Use this scale where 1 means no and 10 means yes") == \
        "Use this scale where 0 means no and 9 means yes"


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
    ])
    blind = pd.DataFrame({"module": draft["module"], "var": draft["var"],
                          "type": list("caaaaaab"), "unsure": "0", "reason": ""})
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
    write("wording.csv", ["module", "var", "country_ref", "model_stem", "model_item",
                          "model_options", "differs_detail"],
          [(m, v, False, "Stem?", "... item", o, "") for m, v, *_, o in ITEMS])
    return tmp_path


def test_groups_on_a_synthetic_bank(bank, capsys):
    out = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "out")]).set_index("var")
    assert out["group"].to_dict() == {
        "v1": "confirmatory", "v2": "confirmatory", "v3": "near_miss", "v4": "control",
        "v5": "control", "v7": "pilot", "v8": "pilot", "E001": "pilot",
    }
    assert out.loc["v1", "confirmatory_both"] and not out.loc["v2", "confirmatory_both"]
    assert out.loc["v7", "type_ours"] == "e"
    assert out.loc["v1", "model_item"] == "item"
    assert list(pd.read_csv(bank / "out" / "items_v1.csv").columns) == fi.ITEM_COLUMNS
    assert not any("share" in c for c in fi.ITEM_COLUMNS)  # no answer distributions
    text = capsys.readouterr().out
    assert "1. not asked in both countries" in text
    assert "evs_wvs C001: options printed 3, data 2" in text
    assert "Civil-liberties batteries: 2" in text
    tags = pd.read_csv(bank / "out" / "tags_final.csv")
    assert len(tags) == len(ITEMS)


def test_ours_c_and_both_rules_shrink_the_confirmatory_set(bank, capsys):
    both = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "b"), "--tag-rule", "both"])
    conf = set(both.loc[both["group"] == "confirmatory", "var"])
    assert conf == {"v1"}
    # an item only we tag (a) counts as (c) under "both": it passes the distance filter, so
    # it isn't a control, and goes to the pilot pool
    assert both.set_index("var").at["v2", "group"] == "pilot"
    ours_c = fi.main(["--data-dir", str(bank), "--out-dir", str(bank / "c"), "--tag-rule", "ours-c"])
    assert set(ours_c.loc[ours_c["group"] == "confirmatory", "var"]) == {"v1", "v2"}


needs_data = pytest.mark.skipif(
    not all((fi.DATA / f).exists() for f in
            ("tags_draft.csv", "blind_tags.csv", "items_draft.csv", "wording.csv")),
    reason="needs the Step 1 files in data/",
)


@needs_data
def test_main_limit_5_on_the_real_files(tmp_path, capsys):
    out = fi.main(["--limit", "5", "--out-dir", str(tmp_path)])
    assert set(out["group"]) <= {"confirmatory", "near_miss", "control", "pilot"}
    assert (out.groupby("module").size() <= 5).all()
    assert (tmp_path / "tags_final.csv").exists()
    conf = out[out["group"] == "confirmatory"]
    assert conf["type_ours"].isin(["a", "b"]).all()
    assert not (out["confirmatory_both"] & (out["group"] != "confirmatory")).any()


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
    out = fi.items_v1(df).set_index("var")
    assert out.at["v4", "model_stem"] == (
        "Do you think it is wrong or not wrong if two adults of the same sex have sexual "
        "relations? Is it …")
    assert out.at["v5", "model_stem"] == "Stem?"
