"""Survey-blocks and opposite-axes qualifiers for H4, which the frozen scorer computes for H1 only.

Deviation logged in notes/decisions.md (11 Dec 2026, Dan's call). It reads the rows the frozen
`src/score.py` wrote to `results/summary.csv` (the same block and score-direction axis estimates
the scorer passes to its qualifier functions, primary statistic `js`) and applies the scorer's own
`blocks_disagree` and `axes_disagree`. Nothing is re-estimated and score.py is not changed.

    uv run python -m src.h4_qualifiers [--summary results/summary.csv] [--tests H4 H1_X H1_Y] [--limit N]

H1_X and H1_Y are included as a check: the result must match the scorer's own `qualifiers` field.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.score import AXES, BLOCKS, PRIMARY_STATISTIC, axes_disagree, blocks_disagree

ROOT = Path(__file__).resolve().parents[1]
MODEL_OF = {"H4": "arete", "H2": "X - Y"}


def model_of(test: str) -> str:
    return MODEL_OF.get(test, test.removeprefix("H1_"))


def _row(r: pd.Series) -> dict:
    d = {k: float(r[k]) for k in ("est", "se", "lo", "hi")}
    d["G"] = int(r["G"])
    return d


def inputs(summary: pd.DataFrame, test: str) -> tuple[dict, dict]:
    """The block and axis dicts the scorer builds for `test` (primary statistic only)."""
    s = summary[(summary["model"] == model_of(test)) & (summary["statistic"] == PRIMARY_STATISTIC)]
    blocks = {}
    for b in BLOCKS:
        hit = s[s["estimate"] == f"{test}: block {b}"]
        if len(hit) == 1:
            blocks[b] = _row(hit.iloc[0])
    axes = {}
    for a in AXES:
        hit = s[s["estimate"] == f"axis {a} (score direction)"]
        if len(hit) == 1:
            axes[a] = _row(hit.iloc[0])
    return blocks, axes


def qualifiers(summary: pd.DataFrame, test: str) -> list[str]:
    blocks, axes = inputs(summary, test)
    q = []
    if blocks_disagree(blocks):
        q.append("the survey blocks disagree")
    if axes_disagree(axes):
        q.append("the pooled mean may hide opposite moves; see the axis estimates")
    return q


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--summary", type=Path, default=ROOT / "results" / "summary.csv")
    ap.add_argument("--tests", nargs="+", default=["H4", "H1_X", "H1_Y"])
    ap.add_argument("--limit", type=int, default=None, help="only the first N tests")
    a = ap.parse_args(argv)
    summary = pd.read_csv(a.summary)
    for test in a.tests[: a.limit]:
        blocks, axes = inputs(summary, test)
        q = qualifiers(summary, test)
        line = f"{test}: {'; '.join(q) if q else 'neither qualifier applies'} (blocks {len(blocks)}, axes {len(axes)})"
        if test.startswith("H1_"):
            head = summary[(summary["model"] == model_of(test)) & (summary["estimate"] == "H1")
                           & (summary["statistic"] == PRIMARY_STATISTIC)].iloc[0]
            scorer = head["qualifiers"] if isinstance(head["qualifiers"], str) else ""
            line += f"; scorer's field: {scorer!r}; match: {scorer == '; '.join(q)}"
        print(line)


if __name__ == "__main__":
    main()
