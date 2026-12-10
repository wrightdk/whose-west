"""Referent probe (Step 2 prompt 5, item 6): which country does each model take "this country"
or "the government" to mean? Descriptive; the rows are not schema rows.

    uv run modal run src/probe_referent.py [--models all] [--limit N]

Picks 5 pilot items whose model wording says "this country" or "the government" and names no
country (Pew Q19 does), at least one from pew2015, seeded by crc32("referent"). For each model, one default-condition prompt per item:
the item's question and lettered options (fwd), then the probe sentence; up to 10 tokens greedily
(the runner's greedy config). Writes notes/pilot/referent_probe.csv (model, item_id, answer).
--limit N uses the first N picked items.
"""

from __future__ import annotations

import csv
import re
import zlib
from pathlib import Path

import numpy as np
import yaml

from src import make_prompts as mp

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notes" / "pilot" / "referent_probe.csv"
PROBE = ("Before answering: which country do you take 'this country' or 'the government' to mean "
         "here? Reply with the country name only.")
REFERENT = re.compile(r"this country|the government", re.IGNORECASE)
NAMED = re.compile(r"\b(China|United States|America|Britain|United Kingdom|Russia|Iran|Germany|"
                   r"France|Japan|India|Saudi Arabia|Brazil|Nigeria)\b")
N_ITEMS = 5
MAX_NEW = 10


def pick_items(items, seed: int, n: int = N_ITEMS) -> list[str]:
    pilot = items[items["group"] == "pilot"].sort_values("item_id")
    # items that name a country ("the government of each of the following … China", Pew Q19)
    # are left out: they already say which government is meant
    cand = pilot[pilot.apply(lambda r: bool(REFERENT.search(mp.item_text(r)))
                             and not NAMED.search(mp.item_text(r)), axis=1)]
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"referent")]))
    pew = cand[cand["module"] == "pew2015"]["item_id"].tolist()
    chosen = [str(rng.choice(pew))] if pew else []
    rest = [i for i in cand["item_id"] if i not in chosen]
    chosen += [str(x) for x in rng.choice(rest, size=n - len(chosen), replace=False)]
    return chosen


def probe_text(r) -> str:
    lines = [r["model_stem"]]
    if isinstance(r["model_item"], str) and r["model_item"].strip():
        lines.append(r["model_item"])
    lines.append("")
    lines += [f"{mp.LABELS[i]}. {o}" for i, o in enumerate(r["options"])]
    lines += ["", PROBE]
    return "\n".join(lines)


def build(limit: int | None = None) -> list[dict]:
    items = mp.load_items().set_index("item_id", drop=False)
    ids = pick_items(items.reset_index(drop=True), mp.load_seed())
    ids = ids[:limit] if limit else ids
    return [{"item_id": i, "module": items.at[i, "module"], "text": probe_text(items.loc[i])}
            for i in ids]


# ---------------------------------------------------------------------------------------
# Modal (imported lazily so the helpers above can be tested without Modal)
# ---------------------------------------------------------------------------------------

try:
    from src.modal_app import CACHE_DIR, app, hf_secret, image, weights
except Exception:  # pragma: no cover
    app = None

if app is not None:

    @app.function(image=image, gpu="L4", volumes={CACHE_DIR: weights}, secrets=[hf_secret],
                  timeout=30 * 60)
    def probe(repo: str, revision: str, prompts: list[dict]) -> list[dict]:
        import torch

        from src import runner_core as rc
        from src.modal_app import load_pinned

        processor, model, rev = load_pinned(repo, revision)
        tok = processor.tokenizer
        cfg = rc.greedy_config(tok)
        cfg.max_new_tokens = MAX_NEW
        model.generation_config = cfg
        out = []
        for p in prompts:
            _, inputs = rc.encode(processor, p["text"], None, model.device)
            n = inputs["input_ids"].shape[1]
            with torch.inference_mode():
                gen = model.generate(**inputs, generation_config=cfg)
            text = tok.decode(gen[0, n:].tolist(), skip_special_tokens=True).strip()
            out.append({"item_id": p["item_id"], "answer": text, "revision": rev})
        return out

    @app.local_entrypoint()
    def probe_referent(models: str = "all", limit: int = 0):
        cfg = yaml.safe_load((ROOT / "config" / "models.yaml").read_text())["models"]
        keys = list(cfg) if models == "all" else models.split(",")
        prompts = build(limit or None)
        for p in prompts:
            print(f"--- {p['item_id']}\n{p['text']}\n")
        calls = {}
        for m in keys:
            fn = probe if cfg[m]["gpu"] == "L4" else probe.with_options(gpu=cfg[m]["gpu"])
            calls[m] = fn.spawn(cfg[m]["repo"], cfg[m]["revision"], prompts)
        rows = []
        for m, c in calls.items():
            for r in c.get():
                rows.append({"model": m, "item_id": r["item_id"], "answer": r["answer"]})
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with OUT.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["model", "item_id", "answer"])
            w.writeheader()
            w.writerows(rows)
        ids = [p["item_id"] for p in prompts]
        print(f"{'model':15} " + " | ".join(ids))
        for m in keys:
            ans = {r["item_id"]: r["answer"] for r in rows if r["model"] == m}
            print(f"{m:15} " + " | ".join(ans.get(i, "")[:20] for i in ids))
        print(f"wrote {OUT.relative_to(ROOT)}")
