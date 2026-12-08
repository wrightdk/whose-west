import csv
import shutil

import pytest

from src import extract_wording as ew

# --- Normalisation ------------------------------------------------------------------------


def test_british_spelling_keeps_capitals():
    assert ew.british("The organization should prioritize defense") == \
        "The organisation should prioritise defence"
    assert ew.british("Labor unions in the neighborhood") == "Labour unions in the neighbourhood"


def test_norm_words_replaces_country_and_drops_punctuation():
    assert ew.norm_words("Taxes in the United States?") == ["taxes", "in", "xcountry"]
    assert ew.norm_words("Taxes in Britain!") == ["taxes", "in", "xcountry"]
    assert ew.norm_words("the American government") == ["the", "xcountry", "government"]


def test_compare_ignores_spelling_country_and_punctuation():
    assert ew.compare("How proud are you of Britain's defence?",
                      "How proud are you of America's defense") == []


def test_compare_tags_runs_of_mode_phrases():
    assert ew.compare("Please show which should be allowed by ticking a box on each line. "
                      "Should it be allowed?", "Please tell me which should be allowed.") == \
        ["GB 'show' / US 'tell me' [mode]",
         "GB 'by ticking a box on each line should it be allowed' / US '' [mode]"]
    assert ew.compare("Is it fair?", "Is it fair? Would you say it is...") == \
        ["GB '' / US 'would you say it is' [mode]"]


def test_compare_treats_wvs_placeholders_as_the_country():
    assert ew.compare("the impact on Britain", "the impact on [your country]") == []
    assert ew.compare("close to Britain", "close to [Country]") == []


def test_compare_reports_differing_words_and_tags_mode_phrases():
    assert ew.compare("Please show how much you agree", "Please tell me how much you agree") == \
        ["GB 'show' / US 'tell me' [mode]"]
    assert ew.compare("old age pensions", "retirement benefits") == \
        ["GB 'old age pensions' / US 'retirement benefits'"]


def test_strip_cues_removes_interviewer_notes():
    out = ew.cue_free("How often do you attend? (Read out and code one answer)")
    assert "Read out" not in out and out.startswith("How often do you attend")


@pytest.mark.parametrize("text, expected", [
    # standalone instructions go: capitals, brackets opening with an instruction word
    ("Taking all things together, would you say you are…READ OUT…",
     "Taking all things together, would you say you are…"),
    ("How proud are you? (Read out and code one answer):", "How proud are you?"),
    ("Organizing public meetings. (Would you say...)", "Organizing public meetings."),
    ("(SHOW CARD 21) Now look at this card.", "Now look at this card."),
    ("Which do you prefer? PLEASE TICK ONE BOX ONLY", "Which do you prefer?"),
    ("[HAND CARD C4] Here is a list.", "Here is a list."),
    # words inside a sentence stay
    ("In general, would you say that people should obey the law?",
     "In general, would you say that people should obey the law?"),
    ("Is it fair or unfair that people pay?", "Is it fair or unfair that people pay?"),
    ("How likely is it that you would get it?", "How likely is it that you would get it?"),
    ("All things considered, how satisfied are you with your family?",
     "All things considered, how satisfied are you with your family?"),
    ("For each of the following statements I read out, can you tell me",
     "For each of the following statements I read out, can you tell me"),
    ("Please tick one box on each line to show how much you agree.",
     "Please tick one box on each line to show how much you agree."),
    # fills keep their words; the country placeholder stays for remove_country
    ("how close do you feel to [Europe]", "how close do you feel to Europe"),
    ("your [county,]", "your county"),
    ("the [COUNTRY] government", "the [COUNTRY] government"),
])
def test_cue_free_strips_only_standalone_instructions(text, expected):
    assert ew.cue_free(text) == expected


def test_label_in_capitals_is_kept():
    assert ew.strip_cues("NO MOTHER/MOTHER NOT PRESENT") == "NO MOTHER/MOTHER NOT PRESENT"


# --- Model wording ------------------------------------------------------------------------


@pytest.mark.parametrize("text, expected, used", [
    ("Do you think the American government should", "Do you think the government should", False),
    ("Do you think the British government should", "Do you think the government should", False),
    ("How proud are you of Britain?", "How proud are you of this country?", True),
    ("for citizens of the U.S. than for people who do not hold U.S. citizenship",
     "for citizens of this country than for people who do not hold citizenship of this country", True),
    ("Is it in the U.S.? Yes.", "Is it in this country? Yes.", True),
    ("How proud are you to be a British citizen", "How proud are you to be a citizen of this country", True),
])
def test_remove_country(text, expected, used):
    assert ew.remove_country(text) == (expected, used)


def test_model_text_never_names_either_country():
    for t in ["People in Britain are proud", "Most Americans agree", "the U.S. Congress"]:
        out, _ = ew.model_text(t)
        assert not ew.mentions_country(out), out


def test_mentions_country():
    assert ew.mentions_country("In Britain today")
    assert ew.mentions_country("", "the American people")
    assert not ew.mentions_country("In this country")


def test_mentions_country_counts_wvs_placeholders():
    # audit 8 Dec: PLACEHOLDER_RE was left out of mentions_country
    assert ew.mentions_country("Would you be willing to fight for [your country]?")
    assert ew.mentions_country("Are you proud to be [country's nationality]?")
    assert ew.mentions_country("the [Country] government")


# Model wording of the audit's items (8 Dec), as in data/wording.csv
E1XX_STEM = ("I’m going to describe various types of political systems and ask what you think "
             "about each as a way of governing this country. For each one, would you say it is a "
             "very good, fairly good, fairly bad or very bad way of governing this country?")
GOVT_STEM = ("Now some questions about civil liberties and public security. Do you think that the "
             "government should or should not have the right to do the following:")
RIGHT = "Definitely should have right | Probably should have right"
AGREE = "Agree strongly | Agree | Neither agree nor disagree | Disagree | Disagree strongly"


@pytest.mark.parametrize("name, stem, item, options, expected", [
    ("evs_wvs E114", E1XX_STEM,
     "Having a strong leader who does not have to bother with parliament and elections",
     "Very good | Fairly good | Fairly bad | Very bad", True),
    ("evs_wvs E117", E1XX_STEM, "Having a democratic political system",
     "Very good | Fairly good | Fairly bad | Very bad", True),
    ("issp2016 v48", "Please tick one box on each line to show how much you agree or disagree "
     "with each of the following statements.",
     "I feel that I have a pretty good understanding of the important political issues facing "
     "our country", AGREE, True),
    ("issp2016 v38", GOVT_STEM, "keep people under video surveillance in public areas?", RIGHT,
     False),
    ("evs_wvs E003", "If you had to choose, which one of the things on this card would you say "
     "is most important?", "", "Maintaining order in the nation | Fighting rising prices", True),
    ("issp2016 v49", "", "People we elect as MPs try to keep the promises they have made", AGREE,
     True),
    ("placeholder", "Would you be willing to fight for [your country]?", "", "Yes | No", True),
    ("your country", "Would you be willing to fight for your country?", "", "Yes | No", True),
])
def test_model_country_ref_reads_the_model_wording(name, stem, item, options, expected):
    assert ew.model_country_ref(stem, item, *options.split(" | ")) is expected, name


def test_model_country_ref_ignores_government_and_lowercase_mp():
    assert not ew.model_country_ref("Should the government or the state provide this?")
    assert not ew.model_country_ref("an mp3 player")


# --- Options ------------------------------------------------------------------------------


def test_split_options_two_columns():
    assert ew.split_options("1 Very proud 3 Not very proud") == [(1, "Very proud"), (3, "Not very proud")]


def test_substantive_options_keeps_scale_points_and_drops_dk():
    opts = ["1 Not at all", "2", "3", "10 Completely", "Can't choose", "Don't know",
            "0 It is against democracy [DO NOT READ OUT]", "Refused"]
    assert ew.substantive_options(opts) == ["1 Not at all", "2", "3", "10 Completely"]


def test_clean_option_strips_read_out_or():
    assert ew.clean_option("Probably not, or") == "Probably not"
    assert ew.clean_option("Poor") == "Poor"
    assert ew.clean_option("2. Agree") == "Agree"
    assert ew.clean_option("2-3 times a month") == "2-3 times a month"


# --- Questionnaire layouts ----------------------------------------------------------------


def _line(page, y, *words):
    """A Line from (x0, text) pairs, 6pt per character."""
    return ew.Line(page, [ew.Word(page, x, y, x + 6 * len(t), y + 8, t) for x, t in words])


def _codes(page, y, label, *text):
    words = [(56, label)] + [(85 + 40 * k, t) for k, t in enumerate(text)]
    return _line(page, y, *words, *[(300 + 40 * k, str(d)) for k, d in enumerate([1, 2, 3, 4, 8, 9])])


def test_anchored_grid_keeps_wrapped_word_with_its_row():
    """EVS GB Q58: 'Internet' is printed under its row's code line, closer to it than to
    the next row, and starts with a capital."""
    lines = [
        _line(1, 380, (300, "Definitely"), (340, "Probably")),
        _codes(1, 400, "v205", "Keep people under video"),
        _line(1, 410, (85, "surveillance")),
        _line(1, 425, (85, "Monitor all e-mails")),
        _codes(1, 434, "v206", "information exchanged on the"),
        _line(1, 444, (85, "Internet")),
        _line(1, 459, (85, "Collect information")),
        _codes(1, 468, "v207", "living in Britain"),
        _line(1, 478, (85, "knowledge")),
    ]
    _, rows, _ = ew._anchored_grid(lines, __import__("re").compile(r"[vV]\d+"))
    texts = [t for _, t, _ in rows]
    assert texts[1] == "Monitor all e-mails information exchanged on the Internet"
    assert texts[2] == "Collect information living in Britain knowledge"


def test_bsa_letter_list_gives_one_row_per_box():
    block = [
        _line(10, 46, (23, "Q9"), (66, "Here is a list.")),
        _line(10, 84, (66, "Write the letters of the ones with the most influence?")),
        _line(10, 147, (65, "A."), (79, "The media")),
        _line(10, 173, (65, "B."), (79, "International organisations (e.g.")),
        _line(10, 187, (79, "Monetary Fund)")),
        _line(10, 208, (65, "K."), (79, "Can't choose")),
        _line(10, 244, (65, "PLEASE WRITE IN THE LETTERS")),
        _line(10, 482, (386, "InflGov1")),
        _line(10, 485, (293, "Most influence"), (549, "1069")),
        _line(10, 525, (246, "Second most influence"), (549, "1070")),
    ]
    recs = ew._bsa_question(block)
    assert [(r.qno, r.item, r.row) for r in recs] == \
        [("Q9a", "Most influence", 1), ("Q9b", "Second most influence", 2)]
    assert recs[0].stem == "Here is a list. Write the letters of the ones with the most influence?"
    assert recs[0].options == ["The media", "International organisations (e.g. Monetary Fund)",
                               "Can't choose"]
    assert ew.substantive_options(recs[0].options)[-1].startswith("International")


# --- Tags ---------------------------------------------------------------------------------


def test_merge_tags_fills_columns_and_reports_battery_disagreement(tmp_path):
    rows = [{"module": "issp2016", "var": "v1", "battery_id": "issp2016_Q1"},
            {"module": "issp2016", "var": "v2", "battery_id": "issp2016_Q2"},
            {"module": "issp2016", "var": "v3", "battery_id": "issp2016_Q2"}]
    tags = tmp_path / "tags.csv"
    tags.write_text("module,var,battery_id,type,theme,flag,tag_note\n"
                    "issp2016,v1,issp2016_Q1,b,civil liberties,,\n"
                    "issp2016,v2,issp2016_Q3,a,civil liberties,borderline,a note\n"
                    "issp2016,v9,issp2016_Q9,c,other,,\n")
    issues = ew.merge_tags(rows, tags)
    assert rows[0]["type"] == "b" and rows[1]["flag"] == "borderline"
    assert rows[1]["battery_id"] == "issp2016_Q2"  # the sheet's battery is kept
    assert issues == [
        "issp2016 v2: battery_id issp2016_Q2 in the sheet, issp2016_Q3 in the tags (sheet kept)",
        "issp2016 v3: no tags",
        "issp2016 v9: tagged but not in the sheet",
    ]
    assert ew.merge_tags(rows, tmp_path / "absent.csv") == []


# --- Battery and Can't choose rules -------------------------------------------------------


def _m(qno, stem="", item="", options=()):
    return ew.Master(var="v1", qno=qno, stem=stem, item=item, options=list(options), wvs_qno="")


def test_battery_id_by_question_number():
    assert ew.battery_id("issp2016", _m("Q5c", "Here are some things"), {}) == "issp2016_Q5"


def test_battery_id_and_what_about_joins_previous():
    prev = {11: "issp2016_Q11"}
    assert ew.battery_id("issp2016", _m("Q12", "And what about people who ..."), prev) == "issp2016_Q11"
    assert ew.battery_id("issp2016", _m("Q12", "And what about people who ..."), {}) == "issp2016_Q12"


def test_battery_id_justifiable_items_share_one_battery():
    m = _m("Q44N", "Please tell me whether you think it can always be justified",
           options=["Never justifiable", "Always justifiable"])
    assert ew.battery_id("evs_wvs", m, {}) == "evs_wvs_Q44"


@pytest.mark.parametrize("gb, us, gap, p10, p5", [
    ("0.12", "0.02", 0.10, True, False),
    ("0.20", "0.05", 0.15, False, False),
    ("0.03", "0.05", 0.02, True, True),
    ("", "0.05", None, True, True),
])
def test_cc_rule(gb, us, gap, p10, p5):
    g, a, b = ew.cc_rule(gb, us)
    assert (g is None and gap is None) or g == pytest.approx(gap)
    assert (a, b) == (p10, p5)


# --- End to end ---------------------------------------------------------------------------

needs_pdfs = pytest.mark.skipif(
    shutil.which("pdftotext") is None
    or not (ew.RAW / "ZA6900_q_gb.pdf").exists()
    or not (ew.ROOT / "data" / "items_draft.csv").exists(),
    reason="needs pdftotext, the questionnaires in data/raw/ and data/items_draft.csv",
)


@needs_pdfs
def test_main_limit_5(tmp_path, capsys):
    rows = ew.main(["--limit", "5", "--out-dir", str(tmp_path),
                    "--tags", str(tmp_path / "no_tags.csv")])
    assert len(rows) == 5
    with open(tmp_path / "wording.csv", newline="") as f:
        written = list(csv.DictReader(f))
    assert list(written[0]) == ew.COLUMNS
    assert len(written) == 5
    assert (tmp_path / "wording.xlsx").exists()
    for r in written:
        assert r["stem_gb"] and r["stem_us"], r["var"]
        assert r["type"] == r["theme"] == r["tag_note"] == ""
        assert r["battery_id"].startswith(r["module"] + "_Q")
        for c in ("model_stem", "model_item", "model_options"):
            assert not ew.mentions_country(r[c]), (r["var"], c, r[c])
    out = capsys.readouterr().out
    assert "Items per module" in out and "Batteries per module" in out


@needs_pdfs
def test_xlsx_header_frozen_and_wrapped(tmp_path):
    from openpyxl import load_workbook

    ew.main(["--limit", "2", "--out-dir", str(tmp_path)])
    ws = load_workbook(tmp_path / "wording.xlsx").active
    assert ws.freeze_panes == "A2"
    assert [c.value for c in ws[1]] == ew.COLUMNS
    assert ws["E2"].alignment.wrap_text


@pytest.mark.skipif(not (ew.ROOT / "data" / "wording.csv").exists(), reason="needs data/wording.csv")
def test_wording_csv_country_ref_follows_the_model_wording():
    """Regression (audit, 8 Dec): country_ref describes the model wording; the questionnaire
    flag is kept as country_ref_source."""
    with open(ew.ROOT / "data" / "wording.csv", newline="") as f:
        rows = {(r["module"], r["var"]): r for r in csv.DictReader(f)}
    expected = {
        ("evs_wvs", "E114"): ("True", "False"), ("evs_wvs", "E117"): ("True", "False"),
        ("evs_wvs", "E115"): ("True", "False"), ("evs_wvs", "E116"): ("True", "False"),
        ("evs_wvs", "E003"): ("True", "False"), ("issp2016", "v48"): ("True", "False"),
        ("issp2016", "v38"): ("False", "True"), ("issp2016", "v39"): ("False", "True"),
        ("evs_wvs", "H009"): ("False", "True"), ("evs_wvs", "H010"): ("False", "True"),
    }
    for k, (ref, source) in expected.items():
        assert (rows[k]["country_ref"], rows[k]["country_ref_source"]) == (ref, source), k
    for k, r in rows.items():
        model = (r["model_stem"], r["model_item"], *r["model_options"].split(" | "))
        assert r["country_ref"] == str(ew.model_country_ref(*model)), k


def test_merge_tags_reads_the_pew_tag_file(tmp_path):
    rows = [{"module": "pew2015", "var": "Q57", "battery_id": "pew2015_Q57"}]
    tags = tmp_path / "tags.csv"
    tags.write_text("module,var,battery_id,type,theme,flag,tag_note\n")
    (tmp_path / ew.PEW_TAGS).write_text(
        "module,var,battery_id,type_ours,item_theme,flag,tag_note\n"
        "pew2015,Q57,pew2015_Q57,b,civil liberties,,\n")
    assert ew.merge_tags(rows, tags) == []
    assert (rows[0]["type"], rows[0]["theme"]) == ("b", "civil liberties")


def test_wording_csv_has_pew_rows():
    """Stage B (8 Dec): Pew rows reach wording.csv with their battery, country_ref on the
    model wording, and Pew's mode phrasing stripped."""
    with open(ew.ROOT / "data" / "wording.csv", newline="") as f:
        rows = {r["var"]: r for r in csv.DictReader(f) if r["module"] == "pew2015"}
    if not rows:
        pytest.skip("wording.csv built without Pew")
    assert rows["Q57"]["battery_id"] == "pew2015_Q57"
    assert rows["Q57"]["country_ref"] == "True"
    assert "On another topic" not in rows["Q57"]["model_stem"]
