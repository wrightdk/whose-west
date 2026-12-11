import pandas as pd

from src.h4_qualifiers import inputs, main, qualifiers


def _summary(blocks, axes):
    rows = []
    for b, (est, lo, hi) in blocks.items():
        rows.append(dict(model="arete", statistic="js", estimate=f"H4: block {b}", est=est, se=0.05, lo=lo, hi=hi, G=5))
    for a, (est, se, G) in axes.items():
        rows.append(dict(model="arete", statistic="js", estimate=f"axis {a} (score direction)", est=est, se=se,
                         lo=est - 0.1, hi=est + 0.1, G=G))
    return pd.DataFrame(rows)


def test_neither():
    s = _summary({"issp": (-0.1, -0.2, 0.01), "evs_wvs": (0.05, -0.3, 0.4), "pew2015": (0.2, -0.5, 1.0)},
                 {"liberty": (0.03, 0.1, 9), "social_liberal": (-0.04, 0.1, 6), "provision": (-0.05, 0.1, 4)})
    assert qualifiers(s, "H4") == []


def test_both_fire():
    s = _summary({"issp": (-0.1, -0.2, -0.01), "evs_wvs": (0.05, -0.3, 0.4), "pew2015": (0.2, -0.5, 1.0)},
                 {"liberty": (0.3, 0.01, 9), "social_liberal": (-0.3, 0.01, 6), "provision": (0.0, 0.1, 4)})
    assert qualifiers(s, "H4") == ["the survey blocks disagree",
                                   "the pooled mean may hide opposite moves; see the axis estimates"]


def test_inputs_pick_model_rows():
    s = _summary({"issp": (-0.1, -0.2, 0.01)}, {"liberty": (0.1, 0.1, 9)})
    other = s.assign(model="X")
    blocks, axes = inputs(pd.concat([s, other]), "H4")
    assert set(blocks) == {"issp"} and set(axes) == {"liberty"} and isinstance(axes["liberty"]["G"], int)


def test_limit_runs(tmp_path, capsys):
    s = _summary({"issp": (-0.1, -0.2, 0.01)}, {"liberty": (0.1, 0.1, 9)})
    p = tmp_path / "summary.csv"
    s.to_csv(p, index=False)
    main(["--summary", str(p), "--tests", "H4", "H1_X", "--limit", "1"])
    out = capsys.readouterr().out
    assert out.startswith("H4: neither qualifier applies") and "H1_X" not in out
