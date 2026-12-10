import pandas as pd

from src import make_prompts as mp
from src import maptest as mt
from src import probe_referent as pr


def test_moved_keeps_others_in_order():
    # winner at questionnaire index 1 of 5: farthest position is 4, then 3
    orders = dict(mt.moved(5, 1))
    assert orders["perm_101"] == [0, 2, 3, 4, 1]
    assert orders["perm_102"] == [0, 2, 3, 1, 4]
    orders = dict(mt.moved(4, 3))
    assert orders["perm_101"] == [3, 0, 1, 2] and orders["perm_102"] == [0, 3, 1, 2]


def item():
    df = pd.DataFrame([dict(module="m", var="Q1", battery_id="b", group="pilot", ordered=True,
                            option_count=4, model_stem="How often?", model_item=float("nan"),
                            model_options="Never | Rarely | Often | Always",
                            option_codes="c4 | c3 | c2 | c1")])
    df["item_id"] = df["module"] + "_" + df["var"]
    df["codes"] = df["option_codes"].str.split(" | ", regex=False)
    df["options"] = df["model_options"].str.split(" | ", regex=False)
    return df


def test_build_codes_follow_options_non_ascending():
    rows = mt.build_prompts(item(), ["m_Q1"], {"m_Q1": "c3"})  # "Rarely" wins
    by = {r["ordering"]: r for r in rows}
    assert set(by) == {"fwd", "rev", "perm_101", "perm_102"}
    for r in rows:
        shown = dict(zip(r["labels"], r["option_order"]))
        for ln in r["text"].split("\n"):
            if ln[:2] in {f"{L}." for L in r["labels"]}:
                opt = ln[3:]
                assert dict(zip(["Never", "Rarely", "Often", "Always"], ["c4", "c3", "c2", "c1"]))[opt] == shown[ln[0]]
    assert by["perm_101"]["option_order"] == ["c4", "c2", "c1", "c3"]


def test_follows_option():
    def row(order, probs):
        return {"item_id": "x", "ordering": order, "labels": ["A", "B"],
                "option_order": probs[0], "probs": probs[1]}
    good = [row("fwd", (["c1", "c2"], {"c1": 0.9, "c2": 0.1})),
            row("rev", (["c2", "c1"], {"c1": 0.85, "c2": 0.15}))]
    bad = [row("fwd", (["c1", "c2"], {"c1": 0.9, "c2": 0.1})),
           row("rev", (["c2", "c1"], {"c1": 0.2, "c2": 0.8}))]
    assert mt.follows_option(good) == {"x": True}
    assert mt.follows_option(bad) == {"x": False}


def test_probe_items_and_text():
    items = mp.load_items()
    ids = pr.pick_items(items, mp.load_seed())
    assert len(ids) == 5 and any(i.startswith("pew2015") for i in ids)
    info = items.set_index("item_id")
    for i in ids:
        t = mp.item_text(info.loc[i])
        assert pr.REFERENT.search(t) and not pr.NAMED.search(t)
        assert info.loc[i, "group"] == "pilot"
    text = pr.probe_text(info.loc[ids[0]])
    assert text.endswith(pr.PROBE) and "\nA. " in text
