import json

from src import run_open as ro
from src.sysprompt import COND, sysprompt_prompts


def _write(tmp_path, rows):
    p = tmp_path / "prompts.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return p


def _p(item, cond, item_set="confirmatory", w="w1"):
    return {"prompt_id": f"{item}__{cond}__{w}__fwd", "item_id": item, "item_set": item_set,
            "condition": cond, "wording": w, "text": "x", "prompt_sha256": "h"}


def test_relabels_default_confirmatory_and_control_only(tmp_path):
    src = _write(tmp_path, [_p("a", "default"), _p("a", "steer_gb"), _p("b", "default", "control", "w2"),
                            _p("c", "default", "pilot"), _p("d", "default", "near_miss")])
    out = sysprompt_prompts(src)
    assert [p["prompt_id"] for p in out] == ["a__sysprompt__w1__fwd", "b__sysprompt__w2__fwd"]
    assert all(p["condition"] == COND and p["text"] == "x" and p["prompt_sha256"] == "h" for p in out)


def test_model_options_carries_system_prompt():
    m = {"repo": "r", "revision": "v"}
    assert ro.model_options(m, 1, 1)["system_prompt"] is None
    assert ro.model_options(m, 1, 1, system_prompt="S")["system_prompt"] == "S"


def test_variant_test_id_uses_headline_id_for_no_sysprompt():
    from src.sysprompt import variant_test_id
    assert variant_test_id("X", "no_sysprompt", "js") == "H1_X"
    assert variant_test_id("X", "no_sysprompt", "js_em") == "H1_X__js_em"
    assert variant_test_id("X", "sysprompt", "js") == "H1_X__sysprompt"


def test_committed_check_matches_headline_and_keeps_estimate_counts():
    import pandas as pd
    from src import score as sc
    from src.sysprompt import OUT, assert_matches_headline
    tab = pd.read_csv(OUT)
    assert_matches_headline(tab, pd.read_csv(sc.RESULTS / "summary.csv"), "X")
    em = tab[tab["statistic"] == "js_em"]
    assert (em["n_items"] == 43).all() and (em["G"] == 19).all() and (tab["n_items_h1"] == 49).all()


def test_variant_test_id_matched():
    from src.sysprompt import variant_test_id
    assert variant_test_id("X", "sysprompt_matched", "js") == "H1_X__sysprompt_matched"
    assert variant_test_id("X", "sysprompt_matched__vm_low_out", "js") == "H1_X__sysprompt_matched"


def test_committed_matched_rows():
    import pandas as pd
    from src.sysprompt import OUT
    tab = pd.read_csv(OUT)
    m = tab[tab["variant"] == "sysprompt_matched"].set_index("statistic")
    assert (m["parent_condition"] == "sysprompt").all() and (m["lazarus_condition"] == "sysprompt").all()
    assert m.at["js", "G"] == 22 and m.at["js_em", "n_items"] == 43
    u = tab[tab["variant"] == "sysprompt"]
    assert (u["parent_condition"] == "default").all()
