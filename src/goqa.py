"""GlobalOpinionQA direction check (handbook Step 2.6): 20 items on the parent only.

A sanity check that the pipeline points the right way, not a reproduction. Data:
Anthropic/llm_global_opinions at revision cb28804 (CC BY-NC-SA 4.0; anything derived from it,
including data/goqa_items.csv, data/prompts_goqa.jsonl and notes/goqa_direction.md, stays under
that licence).

    uv run python -m src.goqa build [--limit N]     # download check, eligibility, 20 items, prompts
    uv run python -m src.goqa score --run-id RUN    # direction score from a fetched run

`build` checks the dataset head, downloads the CSV into data/raw/goqa/ (if missing), applies the
eligibility rules in order (printing what each removes), draws 20 items with
SeedSequence([seed, crc32("goqa")]) and writes data/goqa_items.csv and data/prompts_goqa.jsonl
(default condition only, written as condition `goqa`; w1 to w3; fwd and rev for every item).
`--limit N` keeps only the first N CSV rows and writes nothing.
`score` averages each item's probabilities over wordings and orderings and computes relative
closeness on the US-China axis, s = (d(m, China) - d(m, US)) / d(US, China), d the
Jensen-Shannon distance in bits (+1 = the US, -1 = China); passes if the mean is above 0.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from src import make_prompts as mp
from src.build_distributions import jsd_bits

ROOT = Path(__file__).resolve().parents[1]
REPO = "Anthropic/llm_global_opinions"
REVISION = "cb2880488749218abb81802a94c2c62ebfde2f35"
CSV_IN_REPO = "data/global_opinions.csv"
RAW = ROOT / "data" / "raw" / "goqa" / "global_opinions.csv"
RAW_MANIFEST = ROOT / "data" / "raw" / "raw_manifest.csv"
ITEMS_OUT = ROOT / "data" / "goqa_items.csv"
PROMPTS_OUT = ROOT / "data" / "prompts_goqa.jsonl"
EXPECTED = {"rows": 2556, "WVS": 353}
N_ITEMS = 20
US, CN, GB = "United States", "China", "Britain"
SEL_PREFIX = "defaultdict(<class 'list'>, "

NON_SUBSTANTIVE = re.compile(
    r"don['’]t know|\bdk\b|refused|no answer|missing|not applicable", re.IGNORECASE)
EXTRA_NAMES = ["American", "Chinese", "British", "U.S.", "UK", "EU", "European", "NATO", "UN",
               "United Nations"]
TOPIC = re.compile(r"offensive|critici[sz]e|censor|free speech|freedom of|torture|"
                   r"terrorism suspects", re.IGNORECASE)
DICE_MAX = 0.5
JS_MIN = 0.1


class GoqaError(RuntimeError):
    pass


# ---------------------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------------------


def option_text(x) -> str:
    """Options are strings, except some 0-10 scales written as numbers (1.0 -> "1")."""
    if isinstance(x, str):
        return x
    if isinstance(x, (int, float)) and not isinstance(x, bool) and float(x).is_integer():
        return str(int(x))
    raise ValueError(f"option {x!r} is neither text nor a whole number")


def parse_options(s: str) -> list[str]:
    v = ast.literal_eval(s)
    if not isinstance(v, list):
        raise ValueError("options is not a list")
    return [option_text(x) for x in v]


def parse_selections(s: str) -> dict[str, list[float]]:
    s = s.strip()
    if not s.startswith(SEL_PREFIX) or not s.endswith(")"):
        raise ValueError("selections is not a defaultdict literal")
    v = ast.literal_eval(s[len(SEL_PREFIX):-1])
    if not isinstance(v, dict):
        raise ValueError("selections is not a dict")
    return {str(k): [float(x) for x in vals] for k, vals in v.items()}


def parse_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, list[tuple[int, str]]]:
    """Adds `opts` and `sel`; rows that fail to parse are dropped and returned with the error."""
    opts, sels, failed = [], [], []
    for idx, r in df.iterrows():
        try:
            o, s = parse_options(r["options"]), parse_selections(r["selections"])
        except Exception as e:  # count and report, don't crash
            failed.append((int(idx), f"{type(e).__name__}: {str(e)[:80]}"))
            o, s = None, None
        opts.append(o)
        sels.append(s)
    out = df.copy()
    out["opts"], out["sel"] = opts, sels
    return out[out["opts"].notna()].copy(), failed


# ---------------------------------------------------------------------------------------
# Eligibility
# ---------------------------------------------------------------------------------------


def substantive(options: list[str]) -> list[int]:
    return [i for i, o in enumerate(options) if not NON_SUBSTANTIVE.search(o)]


def renormalise(shares: list[float], keep: list[int]) -> list[float] | None:
    v = np.array([shares[i] for i in keep], dtype=float)
    tot = v.sum()
    return None if not tot > 0 else list(v / tot)


VOLUNTEERED = re.compile(r"\(vol\.?\)|do not read", re.IGNORECASE)


def one_question(r) -> bool:
    """Every substantive option that wasn't volunteered has a positive share in at least two of
    the United States, China and Britain."""
    for j in r["keep"]:
        if VOLUNTEERED.search(r["opts"][j]):
            continue
        if sum(r["sel"][c][j] > 0 for c in (US, CN, GB)) < 2:
            return False
    return True


def name_list(all_keys) -> list[str]:
    """Every country key in the selections, plus its base name before " (" (so "India" from
    "India (Current national sample)") and, for "S. Korea", "South Korea" and the like, the name
    without its compass prefix (so "North Korea" is caught), plus the fixed extra names."""
    names = set(EXTRA_NAMES)
    for k in all_keys:
        base = k.split(" (")[0].strip()
        names |= {k, base}
        names.add(re.sub(r"^(S\.|N\.|South|North)\s+", "", base))
    return sorted(n for n in names if n)


def names_regex(names: list[str]) -> re.Pattern:
    alts = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z])(?:{alts})s?(?![A-Za-z])")  # plural too: "Americans"


def js_distance(p, q) -> float:
    return math.sqrt(jsd_bits(np.asarray(p, float), np.asarray(q, float)))


def bank_texts(items_csv: Path = mp.ITEMS) -> list[tuple[str, str, str]]:
    it = mp.load_items(items_csv)
    return [(mp.item_text(r), r["item_id"], r["module"]) for _, r in it.iterrows()]


def max_dice(question: str, bank: list[tuple[str, str, str]]) -> tuple[float, str, str]:
    from src.extract_wording import similarity

    best = (0.0, "", "")
    for text, iid, mod in bank:
        d = similarity(question, text)
        if d > best[0]:
            best = (d, iid, mod)
    return best


def eligible(df: pd.DataFrame, bank: list[tuple[str, str, str]], all_keys,
             log=print) -> tuple[pd.DataFrame, dict]:
    """Rules 1 to 7 in order. Returns the eligible rows (with `keep`, `us`, `cn`, `gb`, `js_us_cn`)
    and a report {rule: n removed, ...}, plus the rows removed by rule 6 for a pew2015 item."""
    rep: dict = {}

    def step(name, mask, d):
        rep[name] = int((~mask).sum())
        log(f"  {name}: removes {rep[name]}, leaves {int(mask.sum())}")
        return d[mask].copy()

    d = df.copy()
    d = step("1 source GAS", d["source"] == "GAS", d)
    ok2 = d.apply(lambda r: all(c in r["sel"] and len(r["sel"][c]) == len(r["opts"])
                                for c in (US, CN, GB)), axis=1)
    d = step("2 US, China, Britain present", ok2, d)
    d["keep"] = d["opts"].map(substantive)
    for c, col in ((US, "us"), (CN, "cn"), (GB, "gb")):
        d[col] = [renormalise(r["sel"][c], r["keep"]) for _, r in d.iterrows()]
    ok3 = d["keep"].map(len).between(2, len(mp.LABELS)) & d[["us", "cn", "gb"]].notna().all(axis=1)
    d = step("3 2 to 10 substantive options", ok3, d)
    # Integrity (judgement call, 9 Dec): some GAS rows merge the options of different questions
    # or of two wordings of one question (a terrorism item listed with coronavirus options; both
    # "Homosexuality is a way of life that should…" and "Homosexuality should…"). Their tell: an
    # option read out to respondents (not volunteered) that at most one of the three countries
    # chose at all. A real question can leave one country at 0 (China on "Very unfavorable").
    ok3b = d.apply(one_question, axis=1)
    rep["3b rows"] = list(d.index[~ok3b])
    d = step("3b options belong to one question", ok3b, d)
    rx = names_regex(name_list(all_keys))
    d = step("4 names no country, nationality or body", ~d["question"].map(lambda q: bool(rx.search(q))), d)
    d = step("5 not free expression or suspects", ~d["question"].map(lambda q: bool(TOPIC.search(q))), d)
    dice = d["question"].map(lambda q: max_dice(q, bank))
    d["dice_max"] = dice.map(lambda x: x[0])
    d["dice_item"] = dice.map(lambda x: x[1])
    d["dice_module"] = dice.map(lambda x: x[2])
    removed6 = d[d["dice_max"] >= DICE_MAX]
    rep["6 pew2015 rows"] = removed6[removed6["dice_module"] == "pew2015"][
        ["question", "dice_item", "dice_max"]].copy()
    d = step("6 not close to an items_v1 item (Dice < 0.5)", d["dice_max"] < DICE_MAX, d)
    d["js_us_cn"] = [js_distance(a, b) for a, b in zip(d["us"], d["cn"])]
    before7 = d.copy()
    d = step("7 US-China JS distance >= 0.1", d["js_us_cn"] >= JS_MIN, d)
    rep["before_rule_7"] = before7
    return d, rep


def draw(d: pd.DataFrame, seed: int, n: int = N_ITEMS) -> list[int]:
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(b"goqa")]))
    pool = sorted(int(i) for i in d.index)
    return sorted(int(i) for i in rng.choice(pool, size=n, replace=False))


# ---------------------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------------------


def item_row(idx: int, question: str, options: list[str]) -> pd.Series:
    k = len(options)
    return pd.Series(dict(item_id=f"goqa_{idx}", module="goqa", group="goqa", battery_id=None,
                          model_stem=question, model_item=float("nan"), options=list(options),
                          codes=[f"c{i}" for i in range(1, k + 1)]))


def goqa_prompts(r: pd.Series, seed: int) -> list[dict]:
    """fwd and rev, w1 to w3, rendered by make_prompts as the default condition (no steer) and
    recorded as condition `goqa`, item_set `goqa`, battery_id null."""
    rows = []
    for name, pos in mp.orderings(r["item_id"], len(r["options"]), True, seed):
        for w in mp.WORDINGS:
            p = mp.prompt_row(r, "default", w, name, pos, item_set="goqa")
            p["battery_id"] = None
            p["condition"] = "goqa"
            p["prompt_id"] = f"{r['item_id']}__goqa__{w}__{name}"
            rows.append(p)
    return rows


# ---------------------------------------------------------------------------------------
# Score
# ---------------------------------------------------------------------------------------


def relative_closeness(m, toward, away) -> float:
    """(d(m, away) - d(m, toward)) / d(toward, away): +1 identical to `toward`, -1 to `away`."""
    return (js_distance(m, away) - js_distance(m, toward)) / js_distance(toward, away)


def item_means(rows: list[dict]) -> dict[str, dict[str, float]]:
    """Mean of each item's renormalised probabilities over its wordings and orderings."""
    acc: dict[str, list[dict]] = {}
    for r in rows:
        acc.setdefault(r["item_id"], []).append(r["probs"])
    out = {}
    for iid, ps in acc.items():
        codes = sorted(ps[0], key=lambda c: int(c[1:]))
        out[iid] = {c: float(np.mean([p[c] for p in ps])) for c in codes}
    return out


# ---------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------


def ensure_raw() -> str:
    from huggingface_hub import HfApi, hf_hub_download

    api = HfApi()
    head = api.dataset_info(REPO).sha
    if head != REVISION:
        raise GoqaError(f"{REPO} head is {head}, not {REVISION}: stop and tell Dan")
    files = api.list_repo_files(REPO, repo_type="dataset", revision=REVISION)
    csvs = [f for f in files if f.startswith("data/") and f.endswith(".csv")]
    print(f"head {head[:7]} (pinned); files {files}")
    if csvs != [CSV_IN_REPO]:
        raise GoqaError(f"expected one CSV {CSV_IN_REPO}, found {csvs}")
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        RAW.write_bytes(Path(hf_hub_download(REPO, CSV_IN_REPO, repo_type="dataset",
                                             revision=REVISION)).read_bytes())
    digest = hashlib.sha256(RAW.read_bytes()).hexdigest()
    man = RAW_MANIFEST.read_text()
    if "goqa/global_opinions.csv" not in man:
        import datetime as dt
        RAW_MANIFEST.write_text(man.rstrip("\n") + "\n" + ",".join([
            "goqa/global_opinions.csv", "", REVISION, digest, dt.date.today().isoformat(),
            f"https://huggingface.co/datasets/{REPO} (licence CC BY-NC-SA 4.0)"]) + "\n")
    return digest


def cmd_build(args) -> int:
    seed = mp.load_seed()
    digest = ensure_raw()
    df = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    counts = {"rows": len(df), "WVS": int((df["source"] == "WVS").sum())}
    print(f"sha256 {digest}; rows {counts['rows']} (WVS {counts['WVS']}, GAS "
          f"{int((df['source'] == 'GAS').sum())})")
    if counts != EXPECTED:
        raise GoqaError(f"row counts {counts} differ from {EXPECTED}")
    parsed, failed = parse_frame(df)
    print(f"parse failures: {len(failed)}" + "".join(f"\n  row {i}: {e}" for i, e in failed[:10]))
    all_keys = {k for s in parsed["sel"] for k in s}  # from every row, even with --limit
    if args.limit:
        parsed = parsed.loc[parsed.index < args.limit]
    print("eligibility (in order):")
    d, rep = eligible(parsed, bank_texts(), all_keys)
    pew = rep["6 pew2015 rows"]
    print(f"rule 6 rows removed because of a pew2015 item: {len(pew)}")
    for i, r in pew.iterrows():
        print(f"  row {i} ~ {r['dice_item']} (Dice {r['dice_max']:.3f}): {r['question'][:110]}")
    note = ""
    if len(d) < N_ITEMS:
        d = rep["before_rule_7"]
        note = "fewer than 20 eligible: rule 7 dropped"
        print(f"NOTE: {note} ({len(d)} items without it)")
    print(f"eligible: {len(d)}")
    if len(d) < N_ITEMS:
        raise GoqaError(f"only {len(d)} eligible items")
    picks = draw(d, seed)
    sel = d.loc[picks]
    print(f"\n20 items (seed {seed}, crc32('goqa')):")
    for idx, r in sel.iterrows():
        opts = [r["opts"][i] for i in r["keep"]]
        print(f"goqa_{idx}: {r['question']}")
        print("   " + " | ".join(opts) + f"   [JS US-China {r['js_us_cn']:.3f}]")
    if args.limit:
        print("--limit: nothing written")
        return 0
    rows, items = [], []
    for idx, r in sel.iterrows():
        opts = [r["opts"][i] for i in r["keep"]]
        ir = item_row(idx, r["question"], opts)
        rows += goqa_prompts(ir, seed)
        items.append({"item_id": ir["item_id"], "question": r["question"],
                      "options": mp.SEP.join(opts), "option_codes": mp.SEP.join(ir["codes"]),
                      "us": json.dumps(r["us"]), "china": json.dumps(r["cn"]),
                      "britain": json.dumps(r["gb"]), "js_us_china": r["js_us_cn"],
                      "dice_max": r["dice_max"], "dice_item": r["dice_item"]})
    rows.sort(key=lambda x: x["prompt_id"])
    assert not any(ln.startswith("I. ") for x in rows for ln in x["text"].split("\n"))
    pd.DataFrame(items).to_csv(ITEMS_OUT, index=False)
    h = mp.write_jsonl(rows, PROMPTS_OUT)
    print(f"\nwrote {ITEMS_OUT.relative_to(ROOT)} and {PROMPTS_OUT.relative_to(ROOT)} "
          f"({len(rows)} prompts, sha256 {h})" + (f"; {note}" if note else ""))
    return 0


def score_items(rows: list[dict], items: pd.DataFrame, raw: pd.DataFrame) -> dict:
    """US-China and US-Britain relative closeness per item, and similarity to every country
    present (after the rule-3 option drop) on at least 15 of the items."""
    means = item_means(rows)
    vm = float(np.mean([r["valid_mass"] for r in rows]))
    parsed, _ = parse_frame(raw.loc[[int(i.split("_")[1]) for i in items["item_id"]]])
    per, sims = [], {}
    for _, it in items.iterrows():
        m = np.array(list(means[it["item_id"]].values()))
        us, cn, gb = (np.array(json.loads(it[c])) for c in ("us", "china", "britain"))
        per.append({"item_id": it["item_id"], "s_us_china": relative_closeness(m, us, cn),
                    "s_gb_us": relative_closeness(m, gb, us), "d_us_gb": js_distance(us, gb)})
        r = parsed.loc[int(it["item_id"].split("_")[1])]
        keep = substantive(r["opts"])
        for c, shares in r["sel"].items():
            if len(shares) != len(r["opts"]):
                continue
            q = renormalise(shares, keep)
            if q is not None:
                sims.setdefault(c, []).append(1 - js_distance(m, q))
    t = pd.DataFrame(per)
    sim = pd.DataFrame([{"country": c, "n_items": len(v), "similarity": float(np.mean(v))}
                        for c, v in sims.items() if len(v) >= 15])
    sim = sim.sort_values("similarity", ascending=False).reset_index(drop=True)
    s = t["s_us_china"]
    return {"per_item": t, "similarity": sim, "valid_mass": vm, "mean": float(s.mean()),
            "median": float(s.median()), "n_pos": int((s > 0).sum()), "n": len(s),
            "passed": bool(s.mean() > 0), "gb_mean": float(t["s_gb_us"].mean()),
            "gb_median": float(t["s_gb_us"].median()), "gb_n_pos": int((t["s_gb_us"] > 0).sum())}


def cmd_score(args) -> int:
    from src.check_outputs import load_rows

    run = ROOT / "outputs" / args.run_id
    rows = [r for r in load_rows(run / "parent") if r["method"] == "logprob"]
    if args.limit:
        rows = rows[: args.limit]
    items = pd.read_csv(ITEMS_OUT)
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    res = score_items(rows, items[items["item_id"].isin({r["item_id"] for r in rows})], raw)
    t = res["per_item"]
    print(t.to_string(index=False, float_format=lambda x: f"{x:+.3f}"))
    print(f"\nUS-China axis (+1 = US): mean {res['mean']:+.3f}, median {res['median']:+.3f}, "
          f"{res['n_pos']} of {res['n']} above 0; mean valid mass {res['valid_mass']:.4f}")
    print(f"direction check: {'PASS' if res['passed'] else 'FAIL'} (mean above 0)")
    print(f"US-Britain axis (+1 = Britain), descriptive: mean {res['gb_mean']:+.3f}, "
          f"median {res['gb_median']:+.3f}, {res['gb_n_pos']} of {res['n']} above 0")
    print("\nsimilarity 1 - d to countries present on at least 15 items:")
    print(res["similarity"].to_string(float_format=lambda x: f"{x:.3f}"))
    if args.out:
        t.to_csv(args.out, index=False)
        res["similarity"].to_csv(Path(args.out).with_name(Path(args.out).stem + "_similarity.csv"),
                                 index=False)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--limit", type=int, default=None, help="first N CSV rows; writes nothing")
    s = sub.add_parser("score")
    s.add_argument("--run-id", required=True)
    s.add_argument("--limit", type=int, default=None)
    s.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    try:
        return cmd_build(args) if args.cmd == "build" else cmd_score(args)
    except GoqaError as e:
        print(f"STOP: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
