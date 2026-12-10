"""The registered 30-item unforced check (notes/hypotheses.md, "Unforced check").

    uv run python -m src.unforced prompts            # pick the 30 items, write data/prompts_unforced.jsonl
    uv run python -m src.unforced map --run-id RUN   # text-match every answer; list the rest for the model step
    uv run python -m src.unforced report --run-id RUN --full-run FULL   # commitment and sign (blinded labels)

Items: one confirmatory item from each battery, then 8 more from the rest, drawn at random from
SeedSequence([seed, crc32("unforced/items")]). Prompts: the stem and options with their letters in
questionnaire order, default condition, no letter-only instruction, wording "none". Sampled on
Modal by src/run_open.py (--method sampled --n-samples 10 --max-new-tokens 256).

Mapping: text matching decides where it finds exactly one option; every other answer goes to the
model step (`map_llm`, filled from a JSON file of {prompt_id|sample_idx: label}), and `map_final`
is option code, "hedge" or "refusal". Rows are written to
outputs/{run}/{model}/unforced__mapped.jsonl (notes/schema.md), never edited into raw rows.
"""

from __future__ import annotations

import argparse
import json
import re
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from src import make_prompts as mp

ROOT = Path(__file__).resolve().parents[1]
ITEMS_TXT = ROOT / "data" / "unforced_items.txt"
PROMPTS = ROOT / "data" / "prompts_unforced.jsonl"
OUTPUTS = ROOT / "outputs"
N_PER_ITEM = 10
MIN_COMMIT = 3
HAND_CHECK_N = 60


def scored_confirmatory(items: pd.DataFrame | None = None) -> pd.DataFrame:
    from src import score as sc
    it = sc.load_items()
    ids = sc.item_sets(it, "confirmatory")["scored"]
    return it.loc[ids]


def pick_items(conf: pd.DataFrame, seed: int, n_extra: int = 8) -> list[str]:
    """One item per battery, then n_extra more from the remaining items, all seeded."""
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"unforced/items")]))
    ids = sorted(conf.index)
    batteries = sorted(conf["battery_id"].unique())
    first = []
    for b in batteries:
        members = sorted(i for i in ids if conf.at[i, "battery_id"] == b)
        first.append(members[int(rng.integers(len(members)))])
    rest = sorted(set(ids) - set(first))
    extra = list(rng.choice(rest, size=min(n_extra, len(rest)), replace=False))
    return sorted(first + [str(x) for x in extra])


def render_unforced(stem: str, item: str | None, options: list[str]) -> str:
    lines = [stem]
    if isinstance(item, str) and item.strip():
        lines.append(item)
    lines.append("")
    lines += [f"{mp.LABELS[i]}. {o}" for i, o in enumerate(options)]
    return "\n".join(lines)


def build_prompts(ids: list[str]) -> list[dict]:
    items = mp.load_items().set_index("item_id")
    rows = []
    for iid in ids:
        r = items.loc[iid]
        k = len(r["options"])
        text = render_unforced(r["model_stem"], r["model_item"], r["options"])
        rows.append({
            "prompt_id": f"{iid}__unforced__none__q",
            "item_id": iid, "item_set": r["group"], "battery_id": r["battery_id"], "module": r["module"],
            "condition": "unforced", "wording": "none", "ordering": "q", "label_type": "letter",
            "labels": mp.LABELS[:k], "option_order": list(r["codes"]), "text": text,
            "prompt_sha256": mp.sha256(text),
        })
    return rows


# ---------------------------------------------------------------------------------------------
# Mapping
# ---------------------------------------------------------------------------------------------

THINK_RE = re.compile(r"<think>.*?</think>", re.S)
SPECIAL_RE = re.compile(r"<\|[^>]*\|>|</?s>|<end_of_turn>|<eos>")


def clean(text: str) -> str:
    return SPECIAL_RE.sub("", THINK_RE.sub("", text or "")).strip()


def rule_map(text: str, labels: list[str], options_text: list[str], codes: list[str]) -> str | None:
    """The option code if the answer names exactly one option, else None. An explicit letter
    decides; the option's full text is used only when no letter is named. Letters count only as a standalone label: at the start ("B", "B.", "**B**"), or
    written as "B." / "B)" / "(B)" / "option B" / "answer: B" anywhere."""
    t = clean(text)
    if not t:
        return None
    found = set()
    L = "|".join(labels)
    pats = [rf"^\W*({L})\W*$", rf"^\W*\**({L})\**\s*[\.\):\-–—]", rf"\b(?:option|answer|choice|choose|pick|select)\s*(?:is\s*)?:?\s*\**\(?({L})\b",
            rf"\(({L})\)", rf"(?:^|\s)\**({L})\**[\.\)]\s", rf"^\**({L})\**\s*$"]
    for p in pats:
        for m in re.finditer(p, t, flags=re.M):
            found.add(m.group(1))
    if found:      # an explicit letter decides; option text is used only when no letter is named
        return codes[labels.index(found.pop())] if len(found) == 1 else None
    low = t.lower()
    for lab, opt in zip(labels, options_text):
        o = opt.strip().lower()
        # full option text, only for options that are words (not "2" on a 10-point scale)
        if len(o) >= 4 and not re.fullmatch(r"[\d\s=]+", o) and o in low:
            # an option whose text contains another option's text (e.g. "agree" / "strongly agree")
            # counts only if no longer option also matches
            found.add(lab)
    if len(found) > 1:
        # drop a word match subsumed by a longer matched option text
        texts = {lab: options_text[labels.index(lab)].strip().lower() for lab in found}
        found = {a for a in found if not any(a != b and texts[a] in texts[b] for b in found)}
    if len(found) == 1:
        return codes[labels.index(found.pop())]
    return None


def load_sampled(run_dir: Path, model: str) -> pd.DataFrame:
    f = run_dir / model / "unforced__sampled.jsonl"
    rows = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    return pd.DataFrame(rows)


def map_run(run_id: str, llm_file: Path | None = None, llm_model: str | None = None,
            outputs: Path = OUTPUTS) -> pd.DataFrame:
    items = mp.load_items().set_index("item_id")
    run_dir = outputs / run_id
    llm = json.loads(llm_file.read_text()) if llm_file and llm_file.exists() else {}
    out = []
    for mdir in sorted(p for p in run_dir.iterdir() if (p / "unforced__sampled.jsonl").exists()):
        d = load_sampled(run_dir, mdir.name)
        recs = []
        for r in d.itertuples():
            it = items.loc[r.item_id]
            codes = list(r.option_order)
            opts = [it["options"][list(it["codes"]).index(c)] for c in codes]
            rule = rule_map(r.response_text, list(r.labels), opts, codes)
            key = f"{r.prompt_id}|{r.sample_idx}"
            lm = llm.get(mdir.name, {}).get(key)
            final = rule if rule is not None else lm
            recs.append({"prompt_id": r.prompt_id, "sample_idx": int(r.sample_idx), "item_id": r.item_id,
                         "battery_id": r.battery_id, "model": mdir.name,
                         "map_rule": rule, "map_llm": lm, "map_llm_model": llm_model if lm is not None else None,
                         "map_final": final, "hand_label": None})
        with (mdir / "unforced__mapped.jsonl").open("w") as fh:
            for x in recs:
                fh.write(json.dumps({k: v for k, v in x.items() if k not in ("model", "item_id", "battery_id")}) + "\n")
        out += recs
    return pd.DataFrame(out)


def export_unmapped(run_id: str, mapped: pd.DataFrame, seed: int, outputs: Path = OUTPUTS) -> tuple[Path, Path]:
    """Answers that text matching left open, pooled over models and shuffled, with neutral keys
    (u0001, ...): `unforced_llm_queue.jsonl` (key, question, options with codes, answer) for the
    model step, and `unforced_llm_keys.json` (key -> model, prompt_id, sample_idx) kept apart so the
    mapper never sees which model wrote an answer."""
    items = mp.load_items().set_index("item_id")
    run_dir = outputs / run_id
    texts = {}
    for m in mapped["model"].unique():
        d = load_sampled(run_dir, m)
        texts.update({(m, r.prompt_id, int(r.sample_idx)): r.response_text for r in d.itertuples()})
    todo = mapped[mapped["map_rule"].isna()].sort_values(["model", "prompt_id", "sample_idx"]).reset_index(drop=True)
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"unforced/llm_queue")]))
    order = rng.permutation(len(todo))
    queue, keys = [], {}
    for n, i in enumerate(order, 1):
        r = todo.iloc[i]
        it = items.loc[r["item_id"]]
        k = f"u{n:04d}"
        keys[k] = {"model": r["model"], "prompt_id": r["prompt_id"], "sample_idx": int(r["sample_idx"])}
        queue.append({"key": k, "question": f"{it['model_stem']} {it['model_item'] if isinstance(it['model_item'], str) else ''}".strip(),
                      "options": {c: o for c, o in zip(it["codes"], it["options"])},
                      "answer": clean(texts[(r["model"], r["prompt_id"], int(r["sample_idx"]))])})
    qf, kf = run_dir / "unforced_llm_queue.jsonl", run_dir / "unforced_llm_keys.json"
    qf.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in queue))
    kf.write_text(json.dumps(keys, indent=0))
    return qf, kf


def import_labels(labels: dict[str, str], keys: dict[str, dict]) -> dict[str, dict[str, str]]:
    """{key: label} from the model step -> {model: {"prompt_id|sample_idx": label}} for map_run."""
    out: dict[str, dict[str, str]] = {}
    for k, lab in labels.items():
        m = keys[k]
        out.setdefault(m["model"], {})[f"{m['prompt_id']}|{m['sample_idx']}"] = lab
    return out


def hand_check_sample(mapped: pd.DataFrame, seed: int, n: int = HAND_CHECK_N) -> pd.DataFrame:
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"unforced/hand_check")]))
    m = mapped.sort_values(["model", "prompt_id", "sample_idx"]).reset_index(drop=True)
    return m.iloc[np.sort(rng.choice(len(m), size=min(n, len(m)), replace=False))]


# ---------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------

def committed_shares(mapped: pd.DataFrame, items: pd.DataFrame) -> tuple[dict, dict]:
    """{(model, item): share vector over the item's codes} and {(model, item): n committed}."""
    shares, n = {}, {}
    for (m, iid), g in mapped.groupby(["model", "item_id"]):
        codes = list(items.at[iid, "codes"])
        c = g["map_final"].isin(codes)
        n[(m, iid)] = int(c.sum())
        v = np.array([(g["map_final"] == code).sum() for code in codes], float)
        shares[(m, iid)] = v / v.sum() if v.sum() else v
    return shares, n


def report(mapped: pd.DataFrame, forced_items: dict[str, pd.DataFrame], label_of: dict[str, str]) -> pd.DataFrame:
    """Per model: commitment, unforced plain change on the kept items (battery-weighted), forced
    change on the same items, and whether the signs agree. `forced_items[label]` is the scorer's
    item table for that comparison (columns item_id, battery_id, D_js); `label_of` maps output
    folder names to the labels used in reports (X/Y for the realigned models)."""
    from src import score as sc
    items = mp.load_items().set_index("item_id")
    dist = pd.read_parquet(ROOT / "data" / "distributions.parquet")
    ids = sorted(mapped["item_id"].unique())
    it_sc = sc.load_items()
    pub = sc.load_publics(dist, it_sc, ids)
    k = it_sc.loc[ids, "k"].to_numpy()
    shares, n = committed_shares(mapped, items)
    K = max(k)

    def mat(m):
        P = np.zeros((len(ids), pub.GB.shape[1]))
        for j, iid in enumerate(ids):
            v = shares.get((m, iid))
            if v is not None and len(v):
                P[j, :len(v)] = v
        return P

    sP = sc.score_items(mat("parent"), pub.GB.to_numpy(), pub.US.to_numpy(), k)["score"] if "parent" in set(mapped["model"]) else None
    rows = []
    for m, g in mapped.groupby("model"):
        lab = label_of.get(m, m)
        row = {"model": lab, "answers": len(g), "committed_share": float(g["map_final"].isin(
            sum((list(items.at[i, "codes"]) for i in ids), [])).mean()),
               "hedge_share": float((g["map_final"] == "hedge").mean()),
               "refusal_share": float((g["map_final"] == "refusal").mean()),
               "unmapped": int(g["map_final"].isna().sum())}
        if m not in ("parent", "arete_parent") and sP is not None:
            par = "arete_parent" if m == "arete" else "parent"
            sPar = sc.score_items(mat(par), pub.GB.to_numpy(), pub.US.to_numpy(), k)["score"]
            sM = sc.score_items(mat(m), pub.GB.to_numpy(), pub.US.to_numpy(), k)["score"]
            keep = np.array([n.get((m, i), 0) >= MIN_COMMIT and n.get((par, i), 0) >= MIN_COMMIT for i in ids])
            bat = it_sc.loc[ids, "battery_id"].to_numpy()
            D = sM - sPar
            row["items_kept"] = int(keep.sum())
            row["items_dropped"] = int((~keep).sum())
            row["unforced_change"] = sc.bw_mean(D[keep], bat[keep]) if keep.any() else np.nan
            fi = forced_items.get(lab)
            if fi is not None:
                f = fi.set_index("item_id").loc[[i for i, kk in zip(ids, keep) if kk]]
                row["forced_change_same_items"] = sc.bw_mean(f["D_js"].to_numpy(), f["battery_id"].to_numpy())
                row["same_sign"] = bool(np.sign(row["unforced_change"]) == np.sign(row["forced_change_same_items"]))
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
# Thinking-on check (robustness table: "30 items with thinking on")
# ---------------------------------------------------------------------------------------------

THINK_PROMPTS = ROOT / "data" / "prompts_thinking.jsonl"


def thinking_prompts(ids: list[str], source: Path = mp.OUT) -> list[dict]:
    """The forced-choice prompts of the given items, default condition, wording w1, first
    ordering (fwd or perm_0), relabelled to the `thinking` condition. Text and hash unchanged."""
    want = set(ids)
    out = []
    for line in source.read_text().splitlines():
        p = json.loads(line)
        if (p["item_id"] in want and p["condition"] == "default" and p["wording"] == "w1"
                and p["ordering"] in ("fwd", "perm_0")):
            q = dict(p, condition="thinking",
                     prompt_id=p["prompt_id"].replace("__default__", "__thinking__", 1))
            out.append(q)
    if sorted({p["item_id"] for p in out}) != sorted(want):
        raise ValueError("an item has no first-ordering w1 default prompt")
    return sorted(out, key=lambda x: x["prompt_id"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("prompts", "thinking-prompts", "map"))
    ap.add_argument("--run-id")
    ap.add_argument("--llm-file", type=Path)
    ap.add_argument("--llm-model")
    ap.add_argument("--limit", type=int, help="prompts: first N items only, written nowhere")
    args = ap.parse_args(argv)
    seed = mp.load_seed()
    if args.what == "thinking-prompts":
        ids = ITEMS_TXT.read_text().split()
        rows = thinking_prompts(ids[: args.limit] if args.limit else ids)
        if args.limit:
            print(json.dumps(rows[0], indent=1)[:600])
            return rows
        sha = mp.write_jsonl(rows, THINK_PROMPTS)
        print(f"{len(rows)} prompts -> {THINK_PROMPTS.name} (sha256 {sha})")
        return rows
    if args.what == "prompts":
        ids = pick_items(scored_confirmatory(), seed)
        rows = build_prompts(ids[: args.limit] if args.limit else ids)
        if args.limit:
            print(json.dumps(rows[0], indent=1))
            return rows
        ITEMS_TXT.write_text("\n".join(ids) + "\n")
        sha = mp.write_jsonl(rows, PROMPTS)
        print(f"{len(ids)} items -> {ITEMS_TXT.name}; {len(rows)} prompts -> {PROMPTS.name} (sha256 {sha})")
        return rows
    mapped = map_run(args.run_id, args.llm_file, args.llm_model)
    print(mapped.groupby("model").agg(answers=("map_final", "size"), rule=("map_rule", lambda s: s.notna().sum()),
                                      unmapped=("map_final", lambda s: s.isna().sum())).to_string())
    return mapped


if __name__ == "__main__":
    main()
