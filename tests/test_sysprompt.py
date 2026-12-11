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
