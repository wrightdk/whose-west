"""Tests for src/probes.py (strength scan, rates table, CLI --limit) and src/pilot_gate.py helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import pilot_gate as pg, probes, score as sc


def test_strength_scan_finds_first_crossing(monkeypatch):
    """A non-monotone rate curve: the scan takes the first grid step reaching 0.8, then bisects inside it."""
    curve = lambda a: 0.9 if 0.12 <= a < 0.2 else (0.5 if a < 0.6 else 0.95)  # noqa: E731
    monkeypatch.setattr(probes, "strength_rate", lambda bank, P, lam, T, cell, noise, cal, a: curve(a))
    a, at_max = probes.calibrate_strength(None, None, 0.5, 0.5, ("shape", "uniform"), {"noise": None})
    assert not at_max and 0.12 <= a < 0.1201
    monkeypatch.setattr(probes, "strength_rate", lambda *args: 0.1)
    a, at_max = probes.calibrate_strength(None, None, 0.5, 0.5, ("shape", "uniform"), {"noise": None})
    assert at_max and a == probes.a_max(("shape", "uniform"), 0.5)


def test_operating_rates_limit_runs():
    bank = probes.load_bank(limit=12)
    tab, info = probes.operating_rates(0.2, 0.3, None, 1, runs=60, cal_runs=40, bank=bank, lambdas=(0.5,),
                                       which_cells=[("noise", None), ("shape", "uniform")])
    assert list(tab["cell"]) == ["noise only", "uniform"]
    assert tab["runs"].eq(60).all() and tab["p_reject"].between(0, 1).all()
    md = probes.rates_markdown(tab, info, 0.2, 0.3, "development only, not quoted", None)
    assert "development only, not quoted" in md and "| lambda |" in md


def test_md_table_formats():
    out = pg.md(pd.DataFrame({"a": ["x"], "b": [0.12345]}))
    assert out.splitlines() == ["| a | b |", "|---|---|", "| x | 0.123 |"]


def test_pooled_icc_and_abs_changes():
    rng = np.random.default_rng(0)
    rows = []
    for comp in ("X - parent", "Y - parent"):
        for b in range(12):
            u = rng.normal(0, 1)
            for j in range(4):
                v = u + rng.normal(0, 0.3)
                rows.append({"comparison": comp, "battery_id": f"b{b}", "scored": True, "D_js": v,
                             "D_js_T": v, "D_js_em": np.nan if j == 0 else v})
    d = pd.DataFrame(rows)
    assert pg.pooled_icc(d, ["X - parent", "Y - parent"], "D_js") > 0.8
    p = pg.ROOT / "notes" / "pilot" / "_test_items.csv"
    try:
        d.to_csv(p, index=False)
        r = pg.real_abs_changes(p)
        assert list(r["comparison"]) == ["X - parent", "Y - parent"]
        assert (r["mean_abs_js"] > 0).all() and r["mean_abs_js_em"].notna().all()
    finally:
        p.unlink(missing_ok=True)


def test_power_rows_columns(monkeypatch):
    items = sc.load_items()
    sig = {(h, s): 1.0 for h in ("H1", "H2") for s in sc.STATISTICS}
    rho = {(h, s): 0.3 for h in ("H1", "H2") for s in sc.STATISTICS}
    monkeypatch.setattr(pg.power, "mde_sim", lambda *a, **k: 0.6)
    t = pg.power_rows(sig, rho, 10, items)
    assert len(t) == 8 and t["batteries"].iloc[0] == 22 and t["js_sim_share_of_margin"].iloc[0] == pytest.approx(6.0)
    assert t.loc[0, "js_formula"] == pytest.approx(0.6149, abs=1e-3)


# ---------------------------------------------------------------------------------------------
# Parent-anchored operating rates (Dan, 9 Dec)
# ---------------------------------------------------------------------------------------------

def test_runs_estimator_matches_est_se_on_all_batteries():
    bank = probes.load_bank(limit=10)
    rng = np.random.default_rng(3)
    D = rng.normal(0, 0.3, (7, len(bank.k)))
    e1, s1 = probes.est_se(D, bank.sub(np.ones(len(bank.k), dtype=bool)))
    e2, s2, G = probes.runs_est_se(bank, D)
    assert np.allclose(e1, e2) and np.allclose(s1, s2) and (G == len(bank.labels)).all()


def test_runs_estimator_on_battery_subsets():
    bank = probes.load_bank(limit=10)
    bank.subsets = probes.draw_subsets(bank, 6, 5, seed=1)
    assert bank.subsets.shape == (5, 10) and (bank.subsets.sum(1) == 6).all()
    assert (probes.draw_subsets(bank, 6, 5, seed=1) == bank.subsets).all()
    rng = np.random.default_rng(4)
    D = rng.normal(0, 0.3, (7, len(bank.k)))
    est, se, G = probes.runs_est_se(bank, D)
    assert (G == 6).all()
    for r in range(7):     # run r uses subset r % 5
        keep = np.isin(bank.battery, bank.labels[bank.subsets[r % 5]])
        e, s = probes.est_se(D[r:r + 1, keep], bank.sub(keep))
        assert np.isclose(est[r], e[0]) and np.isclose(se[r], s[0])
    # an item mask restricts within batteries; batteries left empty drop out of G
    m = bank.k >= 3
    est_m, _, G_m = probes.runs_est_se(bank, D, m)
    keep = np.isin(bank.battery, bank.labels[bank.subsets[0]]) & m
    assert np.isclose(est_m[0], probes.est_se(D[:1, keep], bank.sub(keep))[0][0])
    assert G_m[0] == len(np.unique(bank.battery[keep]))


def test_real_parent_tilt_cell():
    bank = probes.load_bank(limit=10)
    P = probes.temper(probes.mix(bank, 0.5), 1.3)
    assert np.allclose(probes.cell_base(bank, P, None, 1.0, ("migration_shape", "US"), 0.0), P)
    up = probes.cell_base(bank, P, None, 1.0, ("migration_shape", "US"), 0.8)
    down = probes.cell_base(bank, P, None, 1.0, ("migration_shape", "GB"), 0.8)
    assert np.allclose(up.sum(1), 1) and np.all(up[~bank.mask] == 0)
    s0 = sc.score_items(P, bank.GB, bank.US, bank.k)["score"]
    assert (sc.score_items(up, bank.GB, bank.US, bank.k)["score"] - s0).mean() < 0      # towards the US: negative
    assert (sc.score_items(down, bank.GB, bank.US, bank.k)["score"] - s0).mean() > 0
    assert probes.a_max(("migration_shape", "US"), None) == probes.TILT_MAX


def test_operating_rates_around_a_given_parent():
    bank = probes.load_bank(limit=12)
    P = probes.temper(probes.mix(bank, 0.4), 1.2)
    bank.subsets = probes.draw_subsets(bank, 8, 60, seed=2)
    tab, info = probes.operating_rates(0.2, 0.2, None, 1, runs=60, cal_runs=40, bank=bank, parent=P,
                                       which_cells=[("noise", None), ("migration_shape", "US")])
    assert list(tab["lambda"]) == ["parent", "parent"] and list(info["lambda"]) == ["parent"]
    assert "noise_est" in info["lambda"]["parent"]
    md = probes.rates_markdown(tab, info, 0.2, 0.2, "parent-anchored, pilot parent", None, "Anchored on a test parent.")
    assert "real parent:" in md and "noise-only plain change over the runs" in md and "Anchored on a test parent." in md
    assert sc.read_probe_tables.__name__  # the quoting side reads this heading (tested in test_score.py)


def test_parent_loader_reads_only_the_parent(tmp_path, monkeypatch):
    """load_parent_bank opens only the parent's folder: another model's folder holds a file that
    would fail to parse if it were read."""
    items = sc.load_items()
    ids = sc.item_sets(items, "confirmatory")["scored"]
    prompts = pd.read_json(sc.DATA / "prompts_v1.jsonl", lines=True)
    prompts = prompts[(prompts["item_set"] == "confirmatory") & (prompts["condition"] == "default")]
    run = tmp_path / "outputs" / "fake-run"
    (run / "parent").mkdir(parents=True)
    (run / "lazarus").mkdir()
    (run / "lazarus" / "default__logprob.jsonl").write_text("not json\n")
    import json
    with (run / "parent" / "default__logprob.jsonl").open("w") as fh:
        for r in prompts.itertuples():
            codes = items.at[r.item_id, "codes"]
            probs = {c: 1 / len(codes) for c in codes}
            fh.write(json.dumps({"schema_version": 5, "prompt_id": r.prompt_id, "sample_idx": 0, "model": "parent",
                                 "condition": "default", "method": "logprob", "item_set": r.item_set,
                                 "item_id": r.item_id, "battery_id": r.battery_id, "wording": r.wording,
                                 "ordering": r.ordering, "option_order": list(r.option_order),
                                 "labels": list(r.labels), "valid_mass": 0.97, "probs": probs,
                                 "greedy_parsed": codes[0]}) + "\n")
    (run / "manifest.json").write_text(json.dumps({"run_id": "fake-run", "purpose": "full", "schema_version": 5}))
    bank, P = probes.load_parent_bank("fake-run", "confirmatory", outputs=tmp_path / "outputs")
    assert bank.ids == ids and P.shape == bank.GB.shape
    assert np.allclose(P.sum(1), 1) and np.allclose(P[bank.mask], np.repeat(1 / bank.k, bank.k))
    with pytest.raises(SystemExit):
        probes.load_parent_bank("fake-run", "confirmatory", parent="arete_parent", outputs=tmp_path / "outputs")
