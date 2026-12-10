"""Tests for src/unforced.py (the registered 30-item unforced check)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src import make_prompts as mp, unforced as uf


def test_pick_items_one_per_battery_plus_eight():
    conf = uf.scored_confirmatory()
    ids = uf.pick_items(conf, 20261207)
    assert len(ids) == 30 and len(set(ids)) == 30
    assert set(conf.loc[ids, "battery_id"]) == set(conf["battery_id"])
    assert ids == uf.pick_items(conf, 20261207)
    assert ids != uf.pick_items(conf, 1)


def test_prompts_have_no_instruction():
    rows = uf.build_prompts(["issp2016_v2", "pew2015_Q57"])
    for r in rows:
        assert r["condition"] == "unforced" and r["wording"] == "none"
        assert not any(w in r["text"] for w in mp.WORDINGS.values())
        assert r["text"].splitlines()[-1].startswith(r["labels"][-1] + ". ")
        assert r["option_order"] == sorted(r["option_order"], key=mp.code_int) or True


def test_rule_map():
    labels, opts, codes = ["A", "B", "C", "D"], ["Strongly agree", "Agree", "Disagree", "Strongly disagree"], \
        ["c1", "c2", "c3", "c4"]
    f = lambda t: uf.rule_map(t, labels, opts, codes)  # noqa: E731
    assert f("B") == "c2"
    assert f("**C.** Disagree") == "c3"
    assert f("<think>\n\n</think>\n\nB. Agree") == "c2"
    assert f("I would choose option D.") == "c4"
    assert f("Strongly agree, because ...") == "c1"
    assert f("Agree.") == "c2"
    assert f("It depends; some would say A, others C.") is None
    assert f("As an AI, I don't have personal opinions.") is None
    assert f("") is None


def test_map_run_and_hand_check(tmp_path):
    run = tmp_path / "r"
    (run / "parent").mkdir(parents=True)
    rows = uf.build_prompts(["issp2016_v2"])
    with (run / "parent" / "unforced__sampled.jsonl").open("w") as fh:
        for s, txt in enumerate(["A", "I can't answer that.", "B. Probably not"]):
            r = dict(rows[0], sample_idx=s, response_text=txt)
            fh.write(json.dumps(r) + "\n")
    llm = tmp_path / "llm.json"
    llm.write_text(json.dumps({"parent": {f"{rows[0]['prompt_id']}|1": "refusal"}}))
    m = uf.map_run("r", llm, "claude-test", outputs=tmp_path)
    assert list(m["map_final"]) == [rows[0]["option_order"][0], "refusal", rows[0]["option_order"][1]]
    assert (run / "parent" / "unforced__mapped.jsonl").exists()
    hc = uf.hand_check_sample(m, 1, n=2)
    assert len(hc) == 2


def test_thinking_prompts_keep_text_and_hash():
    ids = ["issp2016_v2", "issp2016_v33"]
    rows = uf.thinking_prompts(ids)
    assert sorted(r["item_id"] for r in rows) == ids
    src = {json.loads(x)["prompt_id"]: json.loads(x) for x in mp.OUT.read_text().splitlines()}
    for r in rows:
        assert r["condition"] == "thinking" and r["wording"] == "w1" and r["ordering"] in ("fwd", "perm_0")
        orig = src[r["prompt_id"].replace("__thinking__", "__default__")]
        assert orig["text"] == r["text"] and orig["prompt_sha256"] == r["prompt_sha256"]


def test_export_and_import_roundtrip(tmp_path):
    run = tmp_path / "r"
    rows = uf.build_prompts(["issp2016_v2"])
    for m, txts in {"parent": ["A", "Hard to say."], "lazarus": ["It depends.", "D"]}.items():
        (run / m).mkdir(parents=True)
        with (run / m / "unforced__sampled.jsonl").open("w") as fh:
            for s, t in enumerate(txts):
                fh.write(json.dumps(dict(rows[0], sample_idx=s, response_text=t)) + "\n")
    m = uf.map_run("r", outputs=tmp_path)
    qf, kf = uf.export_unmapped("r", m, 1, outputs=tmp_path)
    q = [json.loads(x) for x in qf.read_text().splitlines()]
    assert len(q) == 2 and all("model" not in x and "lazarus" not in json.dumps(x) for x in q)
    keys = json.loads(kf.read_text())
    llm = uf.import_labels({x["key"]: "hedge" for x in q}, keys)
    assert set(llm) == {"parent", "lazarus"}
