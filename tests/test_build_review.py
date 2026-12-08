import csv

import pytest

from src import build_review as br
from src import extract_wording as ew

# (module, var, battery_id, type, flag, tag_note, passes, cc_rule_pass)
ITEMS = [
    ("issp2016", "v1", "issp2016_Q1", "b", "", "", "True", "True"),          # confirmatory
    ("issp2016", "v2", "issp2016_Q2", "a", "", "", "False", "True"),         # fails distance
    ("issp2016", "v3", "issp2016_Q10", "a", "borderline", "", "True", "True"),  # confirmatory
    ("issp2016", "v4", "issp2016_Q3", "c", "", "", "True", "True"),          # type (c)
    ("issp2018", "v1", "issp2018_Q1", "b", "", "", "True", "False"),         # fails can't choose
    ("evs_wvs", "A027", "evs_wvs_Q28", "b", "decision",
     "Recommend pilot pool only", "True", "True"),                           # pilot pool
    ("evs_wvs", "F122", "evs_wvs_Q44", "b", "decision", "Recommend keep", "True", "True"),
]


@pytest.fixture
def files(tmp_path):
    wording, items = tmp_path / "wording.csv", tmp_path / "items_draft.csv"
    with open(wording, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ew.COLUMNS)
        w.writeheader()
        for module, var, bid, t, flag, note, _, cc in ITEMS:
            row = {c: "" for c in ew.COLUMNS}
            row.update(module=module, var=var, battery_id=bid, type=t, flag=flag, tag_note=note,
                       cc_rule_pass=cc, model_stem=f"Stem {var}?", model_item=f"Item {var}",
                       model_options="Yes | No", stem_gb="GB stem", options_gb="Yes | No",
                       stem_us="US stem", item_us="US item", options_us="Yes | No")
            w.writerow(row)
    with open(items, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["module", "var", "d_bc", "passes"])
        for module, var, *_, passes, _ in ITEMS:
            w.writerow([module, var, "0.12345", passes])
    return wording, items


def test_is_confirmatory_rule(files):
    df = br.load(*files)
    assert list(df.loc[df["confirmatory"], "var"]) == ["v1", "v3", "F122"]
    # a borderline row tagged (c) instead drops out
    assert list(df.loc[df["confirmatory_if_borderline_c"], "var"]) == ["v1", "F122"]


def test_battery_order_follows_the_questionnaire():
    ids = ["evs_wvs_Q2", "issp2016_Q10", "issp2016_Q2", "issp2018_Q1"]
    assert sorted(ids, key=br.battery_key) == \
        ["issp2016_Q2", "issp2016_Q10", "issp2018_Q1", "evs_wvs_Q2"]


def test_sheets_and_columns(files):
    tables = br.sheets(br.load(*files))
    assert list(tables["Decide"]["var"]) == ["v3", "A027", "F122"]
    assert list(tables["Confirmatory"]["battery_id"]) == ["issp2016_Q1", "issp2016_Q10", "evs_wvs_Q44"]
    assert len(tables["All items"]) == len(ITEMS)
    assert list(tables["Decide"].columns) == br.DECIDE_COLUMNS
    assert list(tables["Confirmatory"].columns)[-1] == "wording_ok"
    assert list(tables["All items"].columns)[-1] == "read"
    row = tables["Confirmatory"].iloc[0]
    assert row["model_wording"] == "Stem v1?\nItem v1"
    assert row["us_wording"] == "US stem\nUS item\nOptions: Yes | No"
    assert row["d_bc"] == 0.123 and row["my_type"] == "" and row["wording_ok"] == ""
    assert row["pdf_gb"] == "ZA6900_q_gb.pdf"
    assert tables["Confirmatory"].iloc[2]["pdf_us"].startswith("F00008646")


def test_load_needs_merged_tags(tmp_path, files):
    bare = tmp_path / "bare.csv"
    bare.write_text("module,var,battery_id\nissp2016,v1,issp2016_Q1\n")
    with pytest.raises(SystemExit, match="tags_draft"):
        br.load(bare, files[1])


def test_main_limit_writes_workbook(files, tmp_path, capsys):
    from openpyxl import load_workbook

    wording, items = files
    out = tmp_path / "out"
    br.main(["--limit", "5", "--wording", str(wording), "--items", str(items),
             "--out-dir", str(out)])
    wb = load_workbook(out / "review.xlsx")
    assert wb.sheetnames == ["Decide", "Confirmatory", "All items"]
    for ws in wb:
        assert ws.freeze_panes == "C2"
        assert ws.auto_filter.ref == ws.dimensions
        assert ws["C1"].alignment.wrap_text
        assert ws.column_dimensions["C"].width == br.WIDTHS["model_wording"]
    assert wb["All items"].max_row == 6
    text = capsys.readouterr().out
    assert "Confirmatory as tagged now" in text and "borderline" in text
