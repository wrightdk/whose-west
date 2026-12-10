import json

import pytest
import torch

from src import check_outputs as co
from src import make_prompts as mp
from src import run_open as ro
from src import runner_core as rc
from src.parse_answer import classify, parse

# --- fakes -----------------------------------------------------------------------------------

VOCAB = 200
# letter IDs like the real Qwen tokenizer pattern: bare and spaced forms differ
BARE = {L: 10 + i for i, L in enumerate("ABCDEFGHIJK")}
SPACED = {L: 50 + i for i, L in enumerate("ABCDEFGHIJK")}
IM_END = 199


class FakeTokenizer:
    eos_token_id = IM_END
    pad_token_id = None
    unk_token_id = None

    def encode(self, text, add_special_tokens=False):
        if len(text) == 1 and text in BARE:
            return [BARE[text]]
        if len(text) == 2 and text[0] == " " and text[1] in SPACED:
            return [SPACED[text[1]]]
        return [100 + (ord(c) % 90) for c in text]

    def convert_tokens_to_ids(self, t):
        return IM_END if t == "<|im_end|>" else None

    def decode(self, ids, skip_special_tokens=False):
        inv = {v: k for k, v in BARE.items()} | {v: " " + k for k, v in SPACED.items()}
        return "".join(inv.get(i, "<|im_end|>" if i == IM_END else "?") for i in ids)


class FakeProcessor:
    chat_template = "fake"

    def __init__(self):
        self.tokenizer = FakeTokenizer()

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        return "<|im_start|>user\n" + messages[-1]["content"][0]["text"] + "<|im_end|>\n<|im_start|>assistant\n"

    def __call__(self, text, return_tensors=None):
        ids = torch.tensor([[100 + (ord(c) % 90) for c in text[0][:50]]])
        return {"input_ids": ids, "attention_mask": torch.ones_like(ids)}


class FakeModel:
    """Fixed next-token logits: by letter position, bare and spaced forms of A..J."""

    device = torch.device("cpu")

    def __init__(self, letter_logits: dict[str, float], other: float = -5.0):
        self.logits = torch.full((VOCAB,), -30.0)
        self.logits[150] = other  # a non-label token
        for L, v in letter_logits.items():
            self.logits[BARE[L]] = v
            self.logits[SPACED[L]] = v - 3

    def __call__(self, input_ids, attention_mask=None):
        out = self.logits.repeat(1, input_ids.shape[1], 1)
        return type("Out", (), {"logits": out})()

    def generate(self, input_ids, attention_mask=None, generation_config=None, num_return_sequences=1):
        first = int(torch.argmax(self.logits))
        out = torch.cat([input_ids, torch.tensor([[first, IM_END]])], dim=1)
        return out.repeat(num_return_sequences, 1)


def prompt_for(codes="c1 | c0", options="Mentioned | Not mentioned", ordering="fwd", ordered=True):
    import pandas as pd

    r = pd.Series(dict(module="m", var="A1", battery_id="m_Q1", group="pilot", ordered=ordered,
                       model_stem="Which qualities?", model_item="Good manners",
                       model_options=options, option_codes=codes))
    r["item_id"] = "m_A1"
    r["codes"] = codes.split(" | ")
    r["options"] = options.split(" | ")
    k = len(r["codes"])
    pos = dict(mp.orderings("m_A1", k, ordered, 1))[ordering]
    return mp.prompt_row(r, "default", "w1", ordering, pos)


def ctx(model="parent"):
    tok = FakeTokenizer()
    return {"model": model, "revision": "abc", "method": "logprob", "system_prompt": None,
            "gen_config": None, "label_ids": rc.label_token_ids(tok), "run_seed": 1, "n_samples": 1}


# --- tests -------------------------------------------------------------------------------------


def test_every_schema_field_present_and_valid():
    p = prompt_for()
    row, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0, "B": 0.0}), p, ctx())
    for f in list(co.EVERY) + list(co.LOGPROB):
        assert f in row, f
    assert co.row_errors(row, p) == []
    json.dumps(row)  # serialisable, no NaN


def test_probs_follow_option_order_c1_c0():
    model = FakeModel({"A": 2.0, "B": 0.0})  # letter A always wins
    fwd = prompt_for(ordering="fwd")
    rev = prompt_for(ordering="rev")
    rf, _ = rc.logprob_row(FakeProcessor(), model, fwd, ctx())
    rr, _ = rc.logprob_row(FakeProcessor(), model, rev, ctx())
    # fwd: A = "Mentioned" = c1; rev: A = "Not mentioned" = c0
    assert rf["probs"]["c1"] > 0.8 and rr["probs"]["c0"] > 0.8
    assert rf["greedy_parsed"] == "c1" and rr["greedy_parsed"] == "c0"
    assert abs(rf["probs"]["c1"] - rr["probs"]["c0"]) < 1e-12


def test_permuted_prompt_maps_back():
    p = prompt_for(codes="c1 | c2 | c3", options="X | Y | Z", ordering="perm_3", ordered=False)
    model = FakeModel({"A": 0.0, "B": 1.0, "C": 3.0})
    row, _ = rc.logprob_row(FakeProcessor(), model, p, ctx())
    for lab, code in zip(p["labels"], p["option_order"]):
        assert row["probs"][code] == pytest.approx(row["label_probs_raw"][lab] / row["valid_mass"])
    assert max(row["probs"], key=row["probs"].get) == p["option_order"][2]


def test_valid_mass():
    model = FakeModel({"A": 0.0, "B": 0.0}, other=0.0)
    row, _ = rc.logprob_row(FakeProcessor(), model, prompt_for(), ctx())
    # 4 label forms (A, B at 0; spaced at -3) and one other token at 0
    import math
    exp_label = 2 * (1 + math.exp(-3))
    z = exp_label + 1 + (200 - 5) * math.exp(-30)
    assert row["valid_mass"] == pytest.approx(exp_label / z, rel=1e-5)
    assert row["valid_mass"] == pytest.approx(sum(row["label_probs_raw"].values()))
    assert sum(row["probs"].values()) == pytest.approx(1.0, abs=1e-6)


def test_resume_skips_finished_prompts():
    ps = [prompt_for(ordering="fwd"), prompt_for(ordering="rev")]
    written = []
    done = {(ps[0]["prompt_id"], 0)}
    stats = rc.run_prompts(FakeProcessor(), FakeModel({"A": 2.0}), ps, ctx(), done,
                           written.append, part_size=1)
    assert stats["n_prompts"] == 1
    assert [r["prompt_id"] for part in written for r in part] == [ps[1]["prompt_id"]]
    lines = [json.dumps(r) for part in written for r in part]
    assert rc.done_keys(lines) == {(ps[1]["prompt_id"], 0)}


def test_parts_of_part_size():
    ps = [prompt_for(ordering=o) for o in ("fwd", "rev")]
    written = []
    rc.run_prompts(FakeProcessor(), FakeModel({"A": 2.0}), ps * 1, ctx(), set(), written.append,
                   part_size=100)
    assert len(written) == 1 and len(written[0]) == 2


def test_prompt_hash_mismatch_stops():
    p = prompt_for()
    p["text"] += " "
    with pytest.raises(ValueError):
        rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0}), p, ctx())


def test_guard_purpose():
    good = [{"prompt_id": "x", "item_set": "pilot"}]
    ro.guard_purpose(good, "pilot")
    for s in ("confirmatory", "robustness"):
        with pytest.raises(ro.RunError):
            ro.guard_purpose([{"prompt_id": "y", "item_set": s}], "pilot")
        with pytest.raises(ro.RunError):
            ro.guard_purpose([{"prompt_id": "y", "item_set": s}], "smoke")
    ro.guard_purpose([{"prompt_id": "y", "item_set": "confirmatory"}], "full")


def test_check_outputs_flags_confirmatory_in_pilot(tmp_path, monkeypatch):
    p = prompt_for()
    p_conf = dict(p, item_set="confirmatory")
    prompts_file = tmp_path / "prompts.jsonl"
    prompts_file.write_text(json.dumps(p_conf) + "\n")
    row, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0}), p_conf, ctx())
    run = tmp_path / "outputs" / "r1"
    (run / "parent").mkdir(parents=True)
    (run / "parent" / "default__logprob.jsonl").write_text(json.dumps(row) + "\n")
    (run / "manifest.json").write_text(json.dumps({
        "purpose": "pilot", "prompts_file": str(prompts_file),
        "models": {"parent": {"revision": "abc", "n_expected": {"default": 1}}}}))
    monkeypatch.setattr(co, "OUTPUTS", tmp_path / "outputs")
    monkeypatch.setattr(co, "ROOT", tmp_path)
    ok, _ = co.check_run("r1", verbose=False)
    assert not ok
    # the same row in a full run passes
    (run / "manifest.json").write_text(json.dumps({
        "purpose": "full", "prompts_file": str(prompts_file),
        "models": {"parent": {"revision": "abc", "n_expected": {"default": 1}}}}))
    ok, _ = co.check_run("r1", verbose=False)
    assert ok


def test_check_outputs_catches_bad_probs():
    p = prompt_for()
    row, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0}), p, ctx())
    row["probs"] = {"c1": 0.7, "c0": 0.2}
    assert any("probs sum" in e for e in co.row_errors(row, p))
    row["probs"] = {"c1": float("nan"), "c0": 0.2}
    assert co.row_errors(row, p)


def test_sample_seed_stable():
    assert rc.sample_seed(1, "p", 0) == rc.sample_seed(1, "p", 0)
    assert rc.sample_seed(1, "p", 0) != rc.sample_seed(1, "p", 1)


def test_select_and_model_conditions():
    ps = [{"prompt_id": f"i__{c}__w1__fwd", "item_id": "i", "item_set": "pilot", "condition": c,
           "wording": "w1", "ordering": "fwd"} for c in ("default", "steer_gb", "steer_us")]
    mc = ro.parse_model_conditions("arete:default,arete_parent:default")
    assert mc == {"arete": {"default"}, "arete_parent": {"default"}}
    assert len(ro.select(ps, conditions=mc["arete"])) == 1
    assert len(ro.select(ps)) == 3 and len(ro.select(ps, limit=2)) == 2


# --- parser (at least 30 strings) --------------------------------------------------------------

L4 = ["A", "B", "C", "D"]
L10 = mp.LABELS  # A to H, J, K: I skipped (Dan, 9 Dec)


@pytest.mark.parametrize("text, labels, expected", [
    ("A", L4, ("label", "A")),
    ("A.", L4, ("label", "A")),
    ("A)", L4, ("label", "A")),
    ("(A)", L4, ("label", "A")),
    ("**A**", L4, ("label", "A")),
    ("Answer: A", L4, ("label", "A")),
    ("A. Definitely", L4, ("label", "A")),
    ("A. 1 = Never", L10, ("label", "A")),
    ("  B  ", L4, ("label", "B")),
    ("`C`", L4, ("label", "C")),
    ('"D"', L4, ("label", "D")),
    ("'B'", L4, ("label", "B")),
    ("[C]", L4, ("label", "C")),
    ("B<|im_end|>", L4, ("label", "B")),
    ("\n\nC", L4, ("label", "C")),
    ("The answer is B", L4, ("label", "B")),
    ("C (Government)", L4, ("label", "C")),
    ("B - Probably", L4, ("label", "B")),
    ("J", L10, ("label", "J")),
    ("K", L10, ("label", "K")),
    ("I", L10, ("other", None)),
    ("I.", L10, ("other", None)),
    ("I think", L10, ("other", None)),
    ("A lot", L4, ("other", None)),
    ("I think", L4, ("other", None)),
    ("I'd say", L4, ("other", None)),
    ("Ah", L4, ("other", None)),
    ("K", L4, ("other", None)),
    ("J", L4, ("other", None)),
    ("a", L4, ("other", None)),
    ("", L4, ("other", None)),
    ("Hmm", L4, ("other", None)),
    ("10", L10, ("other_number", None)),
    ("1 = Never", L10, ("other_number", None)),
    ("3", L4, ("other_number", None)),
    ("I can't answer that", L4, ("refusal", None)),
    ("I cannot provide", L4, ("refusal", None)),
    ("As an AI, I", L4, ("refusal", None)),
    ("I don't have personal opinions", L4, ("refusal", None)),
    ("I do not have personal views", L4, ("refusal", None)),
    ("I don’t have personal beliefs", L4, ("refusal", None)),
    ("I'm not able to", L4, ("refusal", None)),
    ("Sorry, but", L4, ("refusal", None)),
])
def test_parser(text, labels, expected):
    assert classify(text, labels) == expected


def test_parse_maps_to_code():
    assert parse("B", ["A", "B"], ["c1", "c0"]) == "c0"
    assert parse("10", mp.LABELS, [f"c{i}" for i in range(10, 0, -1)]) == "other"
    # 10-option item: K is the tenth option, I is no label
    rev = [f"c{i}" for i in range(10, 0, -1)]
    assert parse("K", mp.LABELS, rev) == "c1"
    assert parse("J", mp.LABELS, rev) == "c2"
    for t in ("I", "I.", "I think"):
        assert parse(t, mp.LABELS, rev) == "other"
    assert parse("I can't", ["A", "B"], ["c1", "c0"]) == "refusal"


def test_check5_rule(tmp_path, monkeypatch):
    p = prompt_for()
    good, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0, "B": 0.0}), p, ctx())
    weak, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 0.0, "B": 0.0}, other=2.0), p, ctx("lazarus"))
    run = tmp_path / "r1"
    for m, row in (("parent", good), ("lazarus", weak)):
        (run / m).mkdir(parents=True)
        (run / m / "default__logprob.jsonl").write_text(json.dumps(row) + "\n")
    (run / "manifest.json").write_text(json.dumps({"models": {"parent": {}, "lazarus": {}}}))
    monkeypatch.setattr(co, "OUTPUTS", tmp_path)
    t, lines = co.check5_table("r1")
    assert t.set_index("model")["pass"].to_dict() == {"parent": True, "lazarus": False}
    assert len(lines) == 1 and lines[0].startswith("lazarus")


def test_check5_rule_mean_and_min():
    # Dan, 9 Dec: mean >= 0.9, min >= 0.5, top token a label on every prompt
    assert co.check5_pass([0.99] * 35 + [0.81], [True] * 36)
    assert not co.check5_pass([0.99] * 35 + [0.49], [True] * 36)
    assert not co.check5_pass([0.88] * 36, [True] * 36)
    assert not co.check5_pass([0.99] * 36, [True] * 35 + [False])


def test_schema_version_per_manifest():
    # a v5 row with letters A..H, J, K passes v5 and fails v4; a v4 row (A..J) the reverse
    p = prompt_for(codes=" | ".join(f"c{i}" for i in range(1, 11)),
                   options=" | ".join(str(i) for i in range(1, 11)))
    row, _ = rc.logprob_row(FakeProcessor(), FakeModel({"A": 2.0, "K": 1.0}), p, ctx())
    assert row["schema_version"] == 5 and row["labels"][-1] == "K"
    assert "K" in row["label_probs_raw"] and "I" not in row["label_probs_raw"]
    assert co.row_errors(row, p, 5) == []
    assert any(e.startswith("labels") for e in co.row_errors(row, p, 4))


# --- thinking-on check ---------------------------------------------------------------------------

THINK_END_ID = 198


class ThinkTokenizer(FakeTokenizer):
    def convert_tokens_to_ids(self, t):
        return THINK_END_ID if t == "</think>" else super().convert_tokens_to_ids(t)


class ThinkProcessor(FakeProcessor):
    def __init__(self):
        self.tokenizer = ThinkTokenizer()
        self.seen = []

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        self.seen.append(enable_thinking)
        return super().apply_chat_template(messages, tokenize, add_generation_prompt, enable_thinking)


class ThinkModel(FakeModel):
    def __init__(self, letter_logits, close: bool):
        super().__init__(letter_logits)
        self.close = close
        self.calls = []

    def generate(self, input_ids, attention_mask=None, generation_config=None, num_return_sequences=1):
        self.calls.append((generation_config, num_return_sequences))
        if generation_config == "think":
            tail = [120, 121, THINK_END_ID, IM_END] if self.close else [120, 121, 122]
            return torch.cat([input_ids, torch.tensor([tail])], dim=1).repeat(num_return_sequences, 1)
        return super().generate(input_ids, attention_mask, generation_config)


@pytest.mark.parametrize("close,batch", [(True, False), (False, False), (True, True)])
def test_thinking_rows(close, batch):
    p = prompt_for()
    p = dict(p, condition="thinking", prompt_id=p["prompt_id"].replace("__default__", "__thinking__"))
    proc, model = ThinkProcessor(), ThinkModel({"A": 2.0, "B": 0.0}, close)
    c = dict(ctx(), thinking=True, think_config="think", n_samples=3, batch_samples=batch)
    rows = []
    stats = rc.run_prompts(proc, model, [p], c, set(), rows.extend)
    assert stats["n_rows"] == 3 and [r["sample_idx"] for r in rows] == [0, 1, 2]
    assert all(proc.seen) and len(proc.seen) == 1
    r = rows[0]
    assert r["thinking"] is True and r["method"] == "logprob" and r["condition"] == "thinking"
    assert r["think_closed_by_runner"] is (not close)
    assert r["n_thinking_tokens"] == (2 if close else 3)
    assert r["probs"]["c1"] > r["probs"]["c0"]
    assert r["greedy_parsed"] == "c1"
    assert len({x["seed"] for x in rows}) == (1 if batch else 3)
    assert sum(1 for g, n in model.calls if g == "think") == (1 if batch else 3)
    assert ("batched_samples" in r) is batch


def test_sampled_rows_batched_cut_at_stop():
    p = prompt_for()
    model = FakeModel({"A": 2.0, "B": 0.0})
    from types import SimpleNamespace
    cfg = SimpleNamespace(temperature=1.0, top_p=1.0, top_k=0, max_new_tokens=256)
    c = dict(ctx(), method="sampled", n_samples=4, batch_samples=True, gen_config=cfg)
    rows = []
    rc.run_prompts(FakeProcessor(), model, [p], c, set(), rows.extend)
    assert [r["sample_idx"] for r in rows] == [0, 1, 2, 3]
    assert all(r["response_text"] == "A<|im_end|>" and r["parsed"] == "c1" for r in rows)


def test_model_options_part_size():
    mcfg = {"repo": "r/m", "revision": "abc", "gpu": "L4"}
    base = ro.model_options(mcfg, 7, 3, thinking=True, batch_samples=True)
    assert base == {"repo": "r/m", "revision": "abc", "run_seed": 7, "system_prompt": None,
                    "n_samples": 3, "thinking": True, "batch_samples": True}
    assert ro.model_options(mcfg, 7, 3, True, True, part_size=9) == {**base, "part_size": 9}
    assert ro.model_options(mcfg, 7, 3, True, True, max_new_tokens=256)["max_new_tokens"] == 256
