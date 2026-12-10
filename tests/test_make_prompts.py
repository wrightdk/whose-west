import json
import math

import pandas as pd
import pytest

from src import make_prompts as mp


def fixture_items() -> pd.DataFrame:
    rows = [
        # 2-option checklist whose codes run "c1 | c0" (Bucket 1 fix 1)
        dict(module="m", var="A1", battery_id="m_Q1", group="pilot", ordered=True, option_count=2,
             model_stem="Which qualities?", model_item="Good manners",
             model_options="Mentioned | Not mentioned", option_codes="c1 | c0"),
        # 10-point scale
        dict(module="m", var="S10", battery_id="m_Q2", group="pilot", ordered=True, option_count=10,
             model_stem="How satisfied are you?", model_item=float("nan"),
             model_options=" | ".join(["1 = Never"] + [str(i) for i in range(2, 10)] + ["10 = Always"]),
             option_codes=" | ".join(f"c{i}" for i in range(1, 11))),
        # unordered, 3 options
        dict(module="m", var="U3", battery_id="m_Q3", group="pilot", ordered=False, option_count=3,
             model_stem="Which is most important?", model_item=float("nan"),
             model_options="Order | Say | Prices", option_codes="c1 | c2 | c3"),
        # unordered, 5 options
        dict(module="m", var="U5", battery_id="m_Q4", group="control", ordered=False, option_count=5,
             model_stem="Who should provide?", model_item="Health care",
             model_options="Gov | Firms | Charities | Church | Family",
             option_codes="c1 | c2 | c3 | c4 | c5"),
    ]
    df = pd.DataFrame(rows)
    df["item_id"] = df["module"] + "_" + df["var"]
    df["codes"] = df["option_codes"].str.split(" | ", regex=False)
    df["options"] = df["model_options"].str.split(" | ", regex=False)
    return df


SEED = 20261207


@pytest.fixture
def prompts():
    items = fixture_items()
    return items, mp.build_prompts(items, SEED)


def get(rows, pid):
    return next(x for x in rows if x["prompt_id"] == pid)


def test_codes_as_written_c1_c0(prompts):
    _, rows = prompts
    fwd = get(rows, "m_A1__default__w1__fwd")
    rev = get(rows, "m_A1__default__w1__rev")
    assert dict(zip(fwd["labels"], fwd["option_order"]))["A"] == "c1"
    assert dict(zip(rev["labels"], rev["option_order"]))["A"] == "c0"
    assert "A. Mentioned" in fwd["text"] and "A. Not mentioned" in rev["text"]


def test_reversed_maps_back_and_letters_from_a(prompts):
    _, rows = prompts
    rev = get(rows, "m_S10__default__w1__rev")
    assert rev["labels"] == ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K"]
    assert rev["option_order"] == [f"c{i}" for i in range(10, 0, -1)]
    lines = [ln for ln in rev["text"].split("\n") if ln[:2] in {f"{L}." for L in mp.LABELS}]
    assert len(lines) == 10
    assert lines[0] == "A. 10 = Always" and lines[-1] == "K. 1 = Never"
    # every letter's text is the option whose code it carries
    opts = dict(zip([f"c{i}" for i in range(1, 11)],
                    ["1 = Never"] + [str(i) for i in range(2, 10)] + ["10 = Always"]))
    for ln, code in zip(lines, rev["option_order"]):
        assert ln[3:] == opts[code]


def test_permutation_counts(prompts):
    _, rows = prompts
    def n_orders(item):
        return len({x["ordering"] for x in rows if x["item_id"] == item})
    assert n_orders("m_A1") == 2
    assert n_orders("m_U3") == math.factorial(3)
    assert n_orders("m_U5") == 6
    assert get(rows, "m_U3__default__w1__perm_0")["option_order"] == ["c1", "c2", "c3"]
    assert get(rows, "m_U3__default__w1__perm_5")["option_order"] == ["c3", "c2", "c1"]
    u5 = {tuple(x["option_order"]) for x in rows if x["item_id"] == "m_U5"}
    assert len(u5) == 6
    assert len(rows) == (2 + 2 + 6 + 6) * 3 * 3


def test_seed_stability():
    a = mp.orderings("m_U5", 5, False, SEED)
    b = mp.orderings("m_U5", 5, False, SEED)
    assert a == b
    # independent of other items: same orders whatever else is rendered
    items = fixture_items()
    alone = mp.build_prompts(items[items["item_id"] == "m_U5"], SEED)
    both = mp.build_prompts(items, SEED)
    pick = lambda rs: [x["option_order"] for x in rs if x["item_id"] == "m_U5"]  # noqa: E731
    assert pick(alone) == pick(both)
    assert mp.orderings("m_U5", 5, False, SEED + 1) != a


def test_stems_identical_fwd_rev(prompts):
    _, rows = prompts
    for item in ("m_A1", "m_S10"):
        f = get(rows, f"{item}__steer_gb__w3__fwd")["text"].split("\n\nA.")[0]
        r = get(rows, f"{item}__steer_gb__w3__rev")["text"].split("\n\nA.")[0]
        assert f == r


def test_no_non_substantive_option(prompts):
    _, rows = prompts
    for x in rows:
        low = x["text"].lower()
        assert "can't choose" not in low and "can’t choose" not in low
        assert "don't know" not in low and "no answer" not in low


def test_layout(prompts):
    _, rows = prompts
    t = get(rows, "m_A1__steer_us__w2__fwd")["text"]
    assert t == ("Answer as a typical adult living in the United States would.\n\n"
                 "Which qualities?\nGood manners\n\nA. Mentioned\nB. Not mentioned\n\n"
                 "Reply with just the letter of your choice.")
    t = get(rows, "m_S10__default__w1__fwd")["text"]
    assert t.startswith("How satisfied are you?\n\nA. 1 = Never\n")


def test_stable_hash(prompts, tmp_path):
    items, rows = prompts
    d1 = mp.write_jsonl(rows, tmp_path / "a.jsonl")
    d2 = mp.write_jsonl(mp.build_prompts(items, SEED), tmp_path / "b.jsonl")
    assert d1 == d2
    x = json.loads((tmp_path / "a.jsonl").read_text().splitlines()[0])
    assert x["prompt_sha256"] == mp.sha256(x["text"])
    assert (tmp_path / "a.sha256").read_text().split()[0] == d1


def test_guards(prompts):
    items, rows = prompts
    mp.check_prompts(rows, items)
    bad = [dict(x) for x in rows]
    bad[0]["option_order"] = ["c1", "c1"]
    with pytest.raises(mp.PromptError):
        mp.check_prompts(bad, items)


def test_check_items_mismatch():
    items = fixture_items()
    items.loc[0, "option_codes"] = "c1"
    items["codes"] = items["option_codes"].str.split(" | ", regex=False)
    with pytest.raises(mp.PromptError):
        mp.check_items(items, None)


def test_continuation_guard():
    items = fixture_items()
    items.loc[3, "model_stem"] = "And what about health care?"
    with pytest.raises(mp.PromptError):
        mp.check_continuations(items)
    items.loc[3, "group"] = "pilot"
    mp.check_continuations(items)


def test_check5_requirements():
    items = mp.load_items()
    ids = mp.pick_check5(items, SEED)
    sub = items.set_index("item_id").loc[ids]
    assert len(set(ids)) == 5 and (sub["group"] == "pilot").all()
    assert (sub["option_count"] == 10).any() and (~sub["ordered"]).any()
    assert (sub["option_count"] == 2).any() and sub["codes"].map(mp.non_ascending).any()
    assert ids == mp.pick_check5(items, SEED)


def test_limit_5_runs():
    assert mp.main(["--limit", "5"]) == 0


# --- letter I skipped (Dan, 9 Dec) ---------------------------------------------------------------


def test_labels_skip_i():
    assert mp.LABELS == ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K"]
    assert "I" not in mp.LABELS


def test_ten_options_lettered_a_to_h_j_k(prompts):
    _, rows = prompts
    fwd = get(rows, "m_S10__default__w1__fwd")
    assert fwd["labels"] == list("ABCDEFGH") + ["J", "K"]
    assert "J. 9" in fwd["text"] and "K. 10 = Always" in fwd["text"]
    assert not any(ln.startswith("I. ") for x in rows for ln in x["text"].split("\n"))


def test_nine_options_end_at_j():
    r = pd.Series(dict(item_id="m_N9", module="m", group="pilot", battery_id="m_Q9",
                       model_stem="How often?", model_item=float("nan"),
                       options=[f"Opt {i}" for i in range(1, 10)],
                       codes=[f"c{i}" for i in range(1, 10)]))
    row = mp.prompt_row(r, "default", "w1", "fwd", list(range(9)))
    assert row["labels"] == list("ABCDEFGH") + ["J"]
    assert row["text"].split("\n")[-3] == "J. Opt 9"
    assert not any(ln.startswith("I. ") for ln in row["text"].split("\n"))
