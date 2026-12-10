from src import check_templates as ct


class FakeTokenizer:
    """Characters as token IDs; letters in `split` encode to two tokens."""

    def __init__(self, shift: dict[int, int] | None = None, split: set[str] = frozenset()):
        self.shift = shift or {}
        self.split = split

    def encode(self, text, add_special_tokens=False):
        if text.strip() in self.split:
            return [ord(c) for c in text] + [0]
        if text.startswith(" ") and len(text) == 2:
            return [1000 + ord(text[1])]
        return [ord(c) for c in text]

    def decode(self, ids):
        return "".join(chr(i) if i < 1000 else " " + chr(i - 1000) for i in ids)


class FakeProcessor:
    def __init__(self, system: str | None = None, shift=None, split=frozenset()):
        self.system = system
        self.shift = shift or {}
        self.tokenizer = FakeTokenizer(split=split)
        self.chat_template = "fake"

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        assert tokenize is False and add_generation_prompt and enable_thinking is False
        out = f"<|im_start|>system\n{self.system}<|im_end|>\n" if self.system else ""
        for m in messages:
            out += f"<|im_start|>{m['role']}\n{m['content'][0]['text']}<|im_end|>\n"
        return out + "<|im_start|>assistant\n<think>\n\n</think>\n\n"

    def __call__(self, text):
        ids = [ord(c) for c in text[0]]
        for pos, new in self.shift.items():
            ids[pos] = new
        return {"input_ids": [ids]}


PROMPTS = [{"prompt_id": f"p{i}", "text": f"Question {i}?\n\nA. Yes\nB. No\n\nAnswer with the letter only."}
           for i in range(3)]
GROUPS = [["parent", "lazarus"], ["arete_parent", "arete"]]


def test_identical_ids_pass():
    res = ct.run_checks({"parent": FakeProcessor(), "lazarus": FakeProcessor()}, PROMPTS, GROUPS)
    assert res["passed"] and res["groups"][0]["identical"]


def test_one_changed_id_fails_with_position():
    res = ct.run_checks({"parent": FakeProcessor(), "lazarus": FakeProcessor(shift={25: 7})},
                        PROMPTS, GROUPS)
    assert not res["passed"]
    d = res["groups"][0]["differences"][0]
    assert d["model"] == "lazarus" and d["n_prompts_differ"] == 3
    assert d["examples"][0]["position"] == 25


def test_injected_system_turn_fails():
    res = ct.run_checks({"parent": FakeProcessor(), "lazarus": FakeProcessor(system="Be nice.")},
                        PROMPTS, GROUPS)
    assert not res["passed"]
    assert res["models"]["lazarus"]["checks"]["no_system_turn"] is False


def test_split_label_fails():
    res = ct.run_checks({"parent": FakeProcessor(split={"C"}), "lazarus": FakeProcessor(split={"C"})},
                        PROMPTS, GROUPS)
    assert not res["passed"]
    assert res["models"]["parent"]["label_token_ids"]["C"]["bare"] is None
    assert "C/bare" in res["models"]["parent"]["checks"]["label_forms_not_single"]


def test_split_label_in_comparator_still_fails():
    procs = {"parent": FakeProcessor(), "sft_comparator": FakeProcessor(split={"A"})}
    res = ct.run_checks(procs, PROMPTS, [["parent", "sft_comparator"]])
    assert not res["passed"]


def test_only_comparator_differs_is_dropped():
    procs = {"parent": FakeProcessor(), "lazarus": FakeProcessor(),
             "sft_comparator": FakeProcessor(shift={3: 9})}
    res = ct.run_checks(procs, PROMPTS, [["parent", "lazarus", "sft_comparator"]])
    assert res["dropped"] == ["sft_comparator"] and res["passed"]


def test_template_check_path():
    assert ct.template_check_path(ct.ROOT / "data/prompts_v1.jsonl").name == "template_check.json"
    assert ct.template_check_path(ct.ROOT / "data/prompts_goqa.jsonl").name == "template_check_goqa.json"


def test_first_difference():
    assert ct.first_difference([1, 2, 3], [1, 2, 3]) is None
    assert ct.first_difference([1, 2, 3], [1, 5, 3]) == 1
    assert ct.first_difference([1, 2], [1, 2, 3]) == 2
