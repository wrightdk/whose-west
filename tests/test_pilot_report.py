import pandas as pd

from src import pilot_report as pr


def rows(model, n, match, refusal=0, item="evs_wvs_A1", condition="default", vm=0.95, typ="c"):
    out = []
    for i in range(n):
        gp = "c1" if i < match else ("refusal" if i < match + refusal else "c2")
        out.append({"model": model, "prompt_id": f"{item}__{condition}__w1__p{i}", "item_id": item,
                    "condition": condition, "wording": "w1", "ordering": f"p{i}",
                    "valid_mass": vm, "greedy_parsed": gp, "top_code": "c1",
                    "valid_code": gp != "refusal", "match": gp == "c1", "other_number": False,
                    "type_ours": typ})
    return out


def test_gate_primary_and_comparator():
    df = pd.DataFrame(rows("parent", 100, 95) + rows("lazarus", 100, 92) + rows("hirundo", 100, 91)
                      + rows("heretic", 100, 50) + rows("arete_parent", 100, 99) + rows("arete", 100, 89))
    t = pr.gate_table(df)
    dec = pr.gate_decision(t)
    # a failing comparator never switches the 4B family; a failing Arete does switch its family
    assert dec["families"] == {"4B": "logprob", "27B": "sampled"}
    assert "flag" in dec["models"]["heretic"] and "flag" not in dec["models"]["parent"]


def test_gate_non_d_and_refusals_are_mismatches():
    df = pd.DataFrame(rows("parent", 10, 10, typ="c") + rows("parent", 10, 0, refusal=10,
                                                              item="issp2018_v41", typ="d"))
    t = pr.gate_table(df).set_index("model")
    assert t.loc["parent", "match_all"] == 0.5
    assert t.loc["parent", "match_non_d"] == 1.0
    assert t.loc["parent", "match_among_parsed"] == 1.0
    assert t.loc["parent", "refusal"] == 0.5


def test_vm_preview_branches():
    df = pd.DataFrame(rows("parent", 10, 10, vm=0.95) + rows("lazarus", 10, 10, vm=0.8)
                      + rows("hirundo", 10, 0, refusal=10, vm=0.8)
                      + rows("parent", 10, 0, refusal=10, condition="steer_gb", vm=0.1))
    p = pr.vm_preview(df).set_index("model")["branch"]
    assert p["parent"] == "pass"  # steered rows don't count
    assert p["lazarus"].startswith("branch 1") and p["hirundo"].startswith("branch 2")
