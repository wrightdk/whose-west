import math

import pytest
import torch

from src.smoke_test import (
    form_probs,
    label_probs,
    label_token_ids,
    letters_single_token,
    summary,
    top_tokens,
)

VOCAB = 50


class FakeTokenizer:
    """Maps a few strings to fixed IDs; anything else encodes to two tokens."""

    table = {"A": [10], " A": [11], "B": [12], " B": [13], "C": [14], " C": [14], "D": [15]}

    def encode(self, text, add_special_tokens=False):
        return self.table.get(text, [1, 2])

    def decode(self, ids):
        return f"<{ids[0]}>"


def fake_logits(seed=0):
    g = torch.Generator().manual_seed(seed)
    return torch.randn(VOCAB, generator=g) * 3


def test_label_token_ids_bare_spaced_and_multi_token():
    ids = label_token_ids(FakeTokenizer(), ["A", "D"])
    assert ids == {"A": {"bare": 10, "spaced": 11}, "D": {"bare": 15, "spaced": None}}


def test_label_probs_sums_both_forms_over_full_vocab():
    logits = fake_logits()
    p = torch.softmax(logits.double(), dim=-1)
    ids = {"A": {"bare": 10, "spaced": 11}, "B": {"bare": 12, "spaced": 13}}

    out = label_probs(logits, ids)

    assert out["label_probs_raw"]["A"] == pytest.approx((p[10] + p[11]).item(), rel=1e-6)
    assert out["label_probs_raw"]["B"] == pytest.approx((p[12] + p[13]).item(), rel=1e-6)
    assert out["valid_mass"] == pytest.approx((p[10:14].sum()).item(), rel=1e-6)
    assert set(out["label_token_logprobs"]["A"]) == {10, 11}
    assert out["label_token_logprobs"]["A"][10] == pytest.approx(math.log(p[10].item()), abs=1e-6)


def test_missing_form_is_skipped_and_shared_id_counted_once():
    logits = fake_logits(1)
    p = torch.softmax(logits.double(), dim=-1)
    ids = {"C": {"bare": 14, "spaced": 14}, "D": {"bare": 15, "spaced": None}}

    out = label_probs(logits, ids)

    assert out["label_probs_raw"]["C"] == pytest.approx(p[14].item(), rel=1e-6)
    assert out["label_probs_raw"]["D"] == pytest.approx(p[15].item(), rel=1e-6)
    assert list(out["label_token_logprobs"]["D"]) == [15]


def test_all_mass_on_labels_gives_valid_mass_one():
    logits = torch.full((VOCAB,), -1e4)
    logits[10] = logits[11] = 5.0  # A, both forms equally likely
    out = label_probs(logits, {"A": {"bare": 10, "spaced": 11}, "B": {"bare": 12, "spaced": 13}})
    assert out["label_probs_raw"]["A"] == pytest.approx(1.0)
    assert out["label_probs_raw"]["B"] == pytest.approx(0.0, abs=1e-12)
    assert out["valid_mass"] == pytest.approx(1.0)


def test_bfloat16_logits_are_upcast_to_float32():
    logits = fake_logits(2).to(torch.bfloat16)
    ref = torch.softmax(logits.float(), dim=-1)
    out = label_probs(logits, {"A": {"bare": 10, "spaced": 11}})
    assert out["label_probs_raw"]["A"] == pytest.approx((ref[10] + ref[11]).item(), rel=1e-5)


def test_rejects_batched_logits():
    with pytest.raises(ValueError):
        label_probs(torch.zeros(2, VOCAB), {"A": {"bare": 1, "spaced": 2}})


def test_top_tokens_sorted_with_ids_text_and_probs():
    logits = fake_logits(3)
    top = top_tokens(logits, FakeTokenizer(), k=10)
    assert len(top) == 10
    assert top[0][0] == int(logits.argmax())
    assert top[0][1] == f"<{top[0][0]}>"
    probs = [row[2] for row in top]
    assert probs == sorted(probs, reverse=True)


def test_form_probs_single_tokens_only():
    logits = fake_logits(4)
    p = torch.softmax(logits.float(), dim=-1)
    out = form_probs(logits, FakeTokenizer(), ["A", "\nA"])
    assert out["A"] == {"ids": [10], "prob": pytest.approx(p[10].item(), rel=1e-6)}
    assert out["\nA"]["prob"] is None and out["\nA"]["ids"] == [1, 2]


def test_letters_single_token_flags_each_form():
    ids = label_token_ids(FakeTokenizer(), ["A", "B", "D"])
    assert letters_single_token(ids) == {"bare": True, "spaced": False}


def test_summary_reports_failures_and_family_agreement():
    ok = {"revision_loaded": "r", "revision_pinned": "r", "input_ids_sha256": "ab" * 32,
          "valid_mass": 0.99, "top_tokens": [[10, "A", 0.9]],
          "off_forms": {"a": {"ids": [3], "prob": 1e-4}},
          "letters_aj": {"A": {"bare": 1, "spaced": 2}}}
    results = {k: ok for k in ("parent", "lazarus", "hirundo", "heretic", "arete_parent")}
    results["arete"] = {"error": "ValueError: unrecognised architecture"}
    text = summary(results)
    assert "arete         FAILED" in text
    assert "input IDs identical within parent/lazarus/hirundo/heretic/sft_comparator: True" in text
