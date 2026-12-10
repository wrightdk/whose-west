"""Tests for src/score.py (Step 2 prompts 6 and 7), src/power.py and src/probes.py.

The simulations print their rates (run with -s to see them). Slow ones use fewer runs than the
registered analysis, as the prompts allow (1,999 random patterns each).
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import score as sc
from src import uniform_baseline as ub

RNG = np.random.default_rng(20261207)


@pytest.fixture(scope="module")
def items():
    return sc.load_items()


@pytest.fixture(scope="module")
def conf(items):
    return items[items["group"] == "confirmatory"]


@pytest.fixture(scope="module")
def publics(items, conf):
    dist = pd.read_parquet(sc.DATA / "distributions.parquet")
    return sc.load_publics(dist, items, list(conf.index))


@pytest.fixture(scope="module")
def bank():
    from src import probes
    return probes.load_bank()


def arr(conf, publics):
    return publics.GB.to_numpy(), publics.US.to_numpy(), conf["k"].to_numpy(), conf["ordered"].to_numpy(dtype=bool)


# ---------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------

def test_t_ppf_known_values():
    for df, q in ((1, 12.7062047362), (2, 4.30265272975), (4, 2.7764451052), (21, 2.07961384473), (7, 2.36462425159)):
        assert sc.t_ppf(0.975, df) == pytest.approx(q, abs=1e-8)
    assert sc.t_ppf(0.8, 21) == pytest.approx(0.8590740, abs=1e-6)  # checked by numerical integration
    assert sc.t_ppf(0.025, 5) == pytest.approx(-sc.t_ppf(0.975, 5))


def test_js_distance_matches_uniform_baseline():
    for _ in range(20):
        k = RNG.integers(2, 11)
        p, q = RNG.dirichlet(np.ones(k)), RNG.dirichlet(np.ones(k))
        P, Q = np.zeros(10), np.zeros(10)
        P[:k], Q[:k] = p, q
        assert sc.js_distance(P, Q) == pytest.approx(ub.d_js(p, q), abs=1e-12)


# ---------------------------------------------------------------------------------------------
# Item score: identity and the uniform answer
# ---------------------------------------------------------------------------------------------

def test_identity_scores(conf, publics):
    GB, US, k, o = arr(conf, publics)
    assert np.allclose(sc.score_items(GB, GB, US, k)["score"], 1, atol=1e-12)
    assert np.allclose(sc.score_items(US, GB, US, k)["score"], -1, atol=1e-12)


def test_uniform_reproduces_uniform_baseline(conf, publics):
    GB, US, k, o = arr(conf, publics)
    U = np.where(sc.option_mask(k), 1 / k[:, None], 0.0)
    s = sc.score_items(U, GB, US, k)["score"]
    ref = ub.item_scores({(m, v): {"GB": GB[i, :k[i]], "US": US[i, :k[i]]}
                          for i, (m, v) in enumerate(zip(conf["module"], conf["var"]))})
    assert np.allclose(s, ref["score"].to_numpy(), atol=1e-12)
    overall = sc.bw_mean(s, conf["battery_id"].to_numpy())
    assert overall == pytest.approx(ub.battery_mean(ref["score"], conf["battery_id"].reset_index(drop=True)), abs=1e-12)
    assert round(overall, 3) == -0.299
    assert np.allclose(sc.uniform_scores(type("C", (), {"items": conf, "pub": publics})(), list(conf.index)).to_numpy(), s)


# ---------------------------------------------------------------------------------------------
# Sign-flip test and interval
# ---------------------------------------------------------------------------------------------

def brute_p(D, W):
    G = len(D)

    def t(x):
        m = (W * x).sum() / W.sum()
        se = math.sqrt(G / (G - 1) * (W ** 2 * (x - m) ** 2).sum()) / W.sum()
        return m / se
    obs = abs(t(D))
    pats = list(itertools.product([1, -1], repeat=G))
    return sum(abs(t(np.array(s) * D)) >= obs - 1e-12 for s in pats) / len(pats)


def test_exact_enumeration_matches_brute_force():
    for _ in range(10):
        D = RNG.normal(0.1, 0.3, 6)
        W = sc.battery_weight(RNG.integers(1, 6, 6).astype(float))
        assert sc.signflip_p(D, W, sc.signflip_patterns(6)) == pytest.approx(brute_p(D, W), abs=1e-12)
        est, se, t = sc.weighted_est(D, W)
        assert sc.pattern_t(sc.signflip_patterns(6), D, W)[0] == pytest.approx(t, rel=1e-10)


def test_monte_carlo_patterns_seeded_by_test_id():
    a = sc.signflip_patterns(22, "H1_X", 20261207)
    sc._PATTERNS.clear()
    b = sc.signflip_patterns(22, "H1_X", 20261207)
    c = sc.signflip_patterns(22, "H1_Y", 20261207)
    assert a.shape == (100_000, 22) and (a[0] == 1).all()
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_no_test_at_five_batteries():
    with pytest.raises(ValueError):
        sc.signflip_patterns(5)
    with pytest.raises(ValueError):
        sc.estimate(np.arange(5.0), np.arange(5), test=True)
    e = sc.estimate(np.array([0.1, 0.2, 0.3]), np.array(["a", "b", "c"]))
    assert e["interval_kind"] == sc.SMALL_G_LABEL and e["lo"] < e["est"] < e["hi"]
    assert e["battery_min"] == 0.1 and e["battery_max"] == 0.3


def test_inverted_interval_bounds():
    D = RNG.normal(0.05, 0.2, 8)
    W = sc.battery_weight(RNG.integers(1, 5, 8).astype(float))
    S = sc.signflip_patterns(8)
    lo, hi = sc.invert_interval(D, W, S)
    est = sc.weighted_est(D, W)[0]
    assert lo < est < hi
    assert sc.signflip_p(D - (lo + 2e-6), W, S) > 0.05 and sc.signflip_p(D - (lo - 2e-6), W, S) <= 0.05
    assert sc.signflip_p(D - (hi - 2e-6), W, S) > 0.05 and sc.signflip_p(D - (hi + 2e-6), W, S) <= 0.05


def sim_batteries(sizes, sigma, rho, delta, n, rng):
    m = np.asarray(sizes, dtype=float)
    return delta + rng.standard_normal((n, len(m))) * sigma * np.sqrt(rho + (1 - rho) / m)


def sizes_of(conf_like):
    return conf_like.groupby("battery_id").size().to_numpy()


def test_interval_coverage(conf):
    rng = np.random.default_rng(1)
    sizes = sizes_of(conf)
    W = sc.battery_weight(sizes.astype(float))
    S = sc.signflip_patterns(len(sizes), n_random=1999, rng=rng)
    delta = 0.07
    D = sim_batteries(sizes, 0.25, 0.3, delta, 1000, rng)
    cover = np.mean([lo <= delta <= hi for lo, hi in (sc.invert_interval(d, W, S) for d in D)])
    print(f"coverage of the inverted 95% interval: {cover:.3f}")
    assert 0.93 <= cover <= 0.97


@pytest.mark.parametrize("which", ["main", "ours_c", "evs_out"])
def test_null_false_positive_rates(items, which):
    from src.power import battery_sizes, p_values
    rng = np.random.default_rng(2)
    sizes = battery_sizes(which, items)
    W = sc.battery_weight(sizes.astype(float))
    S = sc.signflip_patterns(len(sizes), n_random=1999, rng=rng)
    p = p_values(sim_batteries(sizes, 0.25, 0.3, 0.0, 2000, rng), W, S)
    r05, r0167 = (p <= 0.05).mean(), (p <= 0.0167).mean()
    print(f"{which} ({len(sizes)} batteries): false positives {r05:.4f} at 0.05, {r0167:.4f} at 0.0167")
    assert 0.035 <= r05 <= 0.065 and 0.008 <= r0167 <= 0.026


def test_null_rate_civil_liberties_exact(items):
    from src.power import battery_sizes, p_values
    rng = np.random.default_rng(3)
    sizes = battery_sizes("civil_liberties", items)
    assert len(sizes) == 8
    W = sc.battery_weight(sizes.astype(float))
    p = p_values(sim_batteries(sizes, 0.25, 0.3, 0.0, 2000, rng), W, sc.signflip_patterns(8))
    print(f"civil liberties (8 batteries, exact): false positives {(p <= 0.025).mean():.4f} at 0.025")
    assert (p <= 0.025).mean() <= 0.04


def test_known_shift_recovered(conf):
    rng = np.random.default_rng(4)
    b = conf["battery_id"].to_numpy()
    labels, inv = np.unique(b, return_inverse=True)
    D = 0.15 + rng.normal(0, math.sqrt(0.3) * 0.2, len(labels))[inv] + rng.normal(0, math.sqrt(0.7) * 0.2, len(b))
    e = sc.estimate(D, b, test_id="known", seed=1, test=True)
    assert abs(e["est"] - 0.15) < 2 * e["se"] and e["p"] < 0.05 and e["lo"] < 0.15 < e["hi"]


# ---------------------------------------------------------------------------------------------
# The three statistics
# ---------------------------------------------------------------------------------------------

def synthetic_parent(conf, publics, lam=0.5, T=0.7):
    GB, US, k, o = arr(conf, publics)
    return sc.temper((1 - lam) * GB + lam * US, T)


def test_js_T_zero_for_globally_tempered_model(conf, publics):
    GB, US, k, o = arr(conf, publics)
    P = synthetic_parent(conf, publics)
    fit = np.ones(len(k), dtype=bool)
    for T0 in (0.6, 1.7):
        res = sc.compare(sc.temper(P, T0), P, GB, US, k, o, fit)
        assert res["T"] == pytest.approx(T0, abs=1e-6)
        assert np.abs(res["cols"]["D_js_T"]).max() < 1e-9   # 2-option items included
        assert (k == 2).any()


def test_js_em_zero_for_itemwise_tempered_model(conf, publics):
    GB, US, k, o = arr(conf, publics)
    P = synthetic_parent(conf, publics)
    Ts = RNG.uniform(0.3, 3.0, len(k))
    res = sc.compare(sc.temper(P, Ts), P, GB, US, k, o, np.ones(len(k), dtype=bool))
    em = k >= 3
    assert np.abs(res["cols"]["D_js_em"][em]).max() < 1e-6
    assert np.isnan(res["cols"]["D_js_em"][~em]).all()
    assert np.allclose(res["cols"]["Tq"][em], Ts[em], atol=1e-6)


def test_degenerate_parent_untempered_and_clamp_flagged():
    P = np.zeros((3, 10))
    P[0, :4] = [1, 0, 0, 0]
    P[1, :4] = 0.25
    P[2, :4] = [0.7, 0.1, 0.1, 0.1]
    k = np.array([4, 4, 4])
    T, flag = sc.fit_item_T(P, k, np.array([0.5, 0.5, 0.9999]))
    assert T[0] == 1 and T[1] == 1 and list(flag[:2]) == ["untempered", "untempered"]
    assert T[2] == pytest.approx(20) and flag[2] == "clamped"
    T, flag = sc.fit_item_T(P[2:], k[2:], np.array([0.0]))
    assert T[0] == pytest.approx(0.05) and flag[0] == "clamped"


def test_js_em_detects_a_swap_at_constant_entropy(conf, publics):
    GB, US, k, o = arr(conf, publics)
    P = synthetic_parent(conf, publics, 0.5, 1.0)
    found = 0
    for i in np.where((k == 4) | (k == 5))[0]:
        diff = GB[i, :k[i]] - US[i, :k[i]]
        a, b = int(np.argmax(diff)), int(np.argmin(diff))       # British-favoured, American-favoured
        if P[i, a] <= P[i, b] + 0.05:
            continue
        M = P.copy()
        M[i, a], M[i, b] = P[i, b], P[i, a]
        res = sc.compare(M[i:i + 1], P[i:i + 1], GB[i:i + 1], US[i:i + 1], k[i:i + 1], o[i:i + 1], np.ones(1, bool))
        plain, em = res["cols"]["D_js"][0], res["cols"]["D_js_em"][0]
        assert em < 0 and abs(em - plain) < 1e-6
        found += 1
    assert found >= 5


def test_sharpening_gives_both_further(conf, publics):
    GB, US, k, o = arr(conf, publics)
    P = sc.temper(0.8 * GB + 0.2 * US, 0.5)
    M = sc.temper(P, 0.6)
    b = conf["battery_id"].to_numpy()
    sP, sM = sc.score_items(P, GB, US, k), sc.score_items(M, GB, US, k)
    gb0, gb1 = sc.bw_mean(sP["sd_gb"], b), sc.bw_mean(sM["sd_gb"], b)
    us0, us1 = sc.bw_mean(sP["sd_us"], b), sc.bw_mean(sM["sd_us"], b)
    assert sc.distance_code(gb0, gb1, us0, us1) == "both_further"
    change = sc.bw_mean(sM["score"] - sP["score"], b)
    assert (us1 - us0) - (gb1 - gb0) == pytest.approx(change, abs=1e-12)


# ---------------------------------------------------------------------------------------------
# Shapes and the confidence-only probes
# ---------------------------------------------------------------------------------------------

def test_apply_shape():
    p = np.array([0.1, 0.5, 0.3, 0.1])
    for s in sc.SHAPES:
        q = sc.apply_shape(p, s, 0.3 if s != "temper" else 2.0, True)
        assert q.sum() == pytest.approx(1) and (q >= 0).all()
    for s in sc.ORDERED_SHAPES:
        assert np.array_equal(sc.apply_shape(p, s, 0.3, False), p)
    assert np.allclose(sc.apply_shape(p, "top_to_neighbours", 0.4, True), [0.2, 0.3, 0.4, 0.1])
    assert np.allclose(sc.apply_shape(p, "neighbours_to_top", 0.5, True), [0.05, 0.7, 0.15, 0.1])
    assert np.allclose(sc.apply_shape(p, "central", 0.5, True), [0.05, 0.55, 0.35, 0.05])
    assert np.allclose(sc.apply_shape(np.array([0.2, 0.6, 0.2]), "extremity", 0.5, True), [0.35, 0.3, 0.35])


def test_confidence_probes_required_zeros(bank, tmp_path):
    from src import probes
    df = probes.confidence_probes(bank)
    temp = df[df["probe"].str.startswith("tempering")]
    assert temp["max_abs_js_T"].max() < 1e-6 and temp["max_abs_js_em"].max() < 1e-6
    md = probes.confidence_markdown(df, bank)
    (tmp_path / "cp.md").write_text(md)
    assert "Sentences for the pre-registration" in md
    print(df[df["items"] == "all"][["lambda", "probe", "js", "js_T", "js_em", "js_T_kept", "js_em_kept"]].to_string())


# ---------------------------------------------------------------------------------------------
# Valid-mass branches and the family
# ---------------------------------------------------------------------------------------------

def test_valid_mass_branches():
    assert sc.valid_mass_branch([0.95, 0.92], ["c1", "c2"])["branch"] == "pass"
    assert sc.valid_mass_branch([0.6, 0.8] * 10, ["c1"] * 19 + ["other"])["branch"] == "formatting"
    assert sc.valid_mass_branch([0.6, 0.8] * 10, ["c1"] * 17 + ["refusal"] * 3)["branch"] == "refusal"


def test_family_switches_together_and_refusal_drops_h2():
    m = {"lazarus": "X", "hirundo": "Y"}
    plan = sc.family_plan({"parent": "pass", "X": "formatting", "Y": "pass", "heretic": "pass",
                           "sft_comparator": "formatting", "arete_parent": "pass", "arete": "pass"}, mapping=m)
    assert plan["4B"]["method"] == "sampled" and plan["27B"]["method"] == "logprob"
    # a comparator never moves the family (Dan, 9 Dec)
    plan = sc.family_plan({"parent": "pass", "X": "pass", "Y": "pass", "sft_comparator": "formatting",
                           "heretic": "refusal"}, mapping=m)
    assert plan["4B"]["method"] == "logprob" and plan["comparators_flagged"] == ["sft_comparator"]
    assert plan["comparators_dropped"] == ["heretic"]
    plan = sc.family_plan({"parent": "pass", "X": "refusal", "Y": "pass"}, mapping=m)
    assert plan["4B"]["h2_testable"] is False and plan["4B"]["survivor"] == "Y" and plan["4B"]["alive"] == ["Y"]
    plan = sc.family_plan({"parent": "refusal", "X": "pass", "Y": "pass"}, mapping=m)
    assert plan["4B"]["h1_testable"] is False
    plan = sc.family_plan({"arete_parent": "pass", "arete": "refusal"}, mapping=m)
    assert plan["27B"]["h4_testable"] is False


def test_item_filter_uses_survivor_only():
    vm = pd.DataFrame({"parent": [0.9, 0.9, 0.4], "X": [0.3, 0.9, 0.9], "Y": [0.9, 0.9, 0.9]}, index=["a", "b", "c"])
    kept, drop = sc.item_filter(vm, ["a", "b", "c"], ["parent", "Y"])
    assert kept == ["a", "b"] and drop == ["c"]


def test_shaffer_and_holm():
    assert sc.shaffer({"a": 0.01, "b": 0.04, "c": 0.2}) == {"a": True, "b": True, "c": False}
    assert sc.shaffer({"a": 0.02, "b": 0.03, "c": 0.04}) == {"a": False, "b": False, "c": False}
    assert sc.shaffer({"a": 0.001, "b": 0.06, "c": 0.01}) == {"a": True, "b": False, "c": True}
    assert sc.holm({"t": 0.024}, 0.025) == {"t": True}


def test_verdicts():
    assert sc.h1_verdict(True, False, -0.2) == "Relatively closer to the US than the parent"
    assert sc.h1_verdict(True, True, 0.05).endswith("by less than 0.10")
    assert sc.h1_verdict(False, True, 0.01) == "Equivalent to no shift, on the pooled mean"
    assert sc.h1_verdict(False, False, 0.01) == "Inconclusive"
    assert sc.safeguard_code("named", -1, -0.1, -0.2, -0.01, -0.12) == "confirms"
    assert sc.safeguard_code("named", -1, -0.1, -0.2, 0.01, -0.12) == "not_shown"
    assert sc.safeguard_code("named", -1, 0.1, 0.01, 0.2, -0.12) == "not_shown_opposite"
    assert sc.safeguard_code("equivalent", 0, 0.1, 0.01, 0.2, 0.0) == "equivalent_nonzero"


# ---------------------------------------------------------------------------------------------
# Robustness registry, counted checks, W1
# ---------------------------------------------------------------------------------------------

REGISTERED = {"EVS/WVS out": (19, 36), "ours-c tag rule": (24, 53), "Tighter 'Can't choose' cap": (18, 44),
              "Country references": (17, 40), "2021 module out": (20, 46), "Looser item filter": (26, 62),
              "Tagging calls out": (19, 45), "Referent-dependent items out": (9, 19), "Stricter item filter": (19, 41),
              "Leave one source out: issp2016": (14, 29), "Leave one source out: issp2018": (16, 42),
              "Leave one source out: issp2021": (20, 46), "Leave one source out: evs_wvs": (19, 36),
              "Leave one source out: pew2015": (19, 43)}


def test_counted_checks_reproduce_counts(items):
    assert sc.counted_checks(items) == list(sc.COUNTED_CHECKS)
    t = sc.check_counts(items).set_index("check")
    for name, (b, n) in REGISTERED.items():
        assert (t.at[name, "batteries"], t.at[name, "items"]) == (b, n), name
    for name in ("EVS British wave", "Untrimmed weights", "Option order", "Ordinal distance"):
        assert (t.at[name, "batteries"], t.at[name, "items"]) == (22, 49)
    from src import item_codes
    codes = pd.read_csv(sc.DATA / "item_codes_v1.csv", keep_default_na=False)
    tags = pd.read_csv(sc.DATA / "tags_final.csv", keep_default_na=False)
    old = item_codes.counted_checks(items, codes, tags)
    assert len(old) == len(sc.COUNTED_CHECKS)
    for _, r in old.iterrows():
        name = r["check"].replace("Wording", "Instruction wording")
        assert (t.at[name, "batteries"], t.at[name, "items"]) == (r["batteries"], r["items"])


def test_counted_check_below_floor_drops(items):
    fake = items.copy()
    conf = fake["group"] == "confirmatory"
    keep_b = sorted(fake.loc[conf, "battery_id"].unique())[:5]
    fake.loc[conf & ~fake["battery_id"].isin(keep_b), "referent_dependent"] = True
    fake.loc[conf & fake["battery_id"].isin(keep_b), "referent_dependent"] = False
    out = sc.counted_checks(fake)
    assert "Referent-dependent items out" not in out and len(out) == len(sc.COUNTED_CHECKS) - 1


def test_checks_change_only_what_they_should(items):
    sets = sc.item_sets(items, "confirmatory")
    base = set(sets["scored"])
    cr = set(sc.check_ids(items, "country_ref", sets))
    assert len(base - cr) == 9 and cr <= base
    assert base - cr == set(items.index[(items["group"] == "confirmatory") & items["country_ref"]])
    oc = set(sc.check_ids(items, "ours_c", sets))
    assert base <= oc and len(oc - base) == 4 and (items.loc[list(oc - base), "group"] == "robustness").all()
    assert set(sc.check_ids(items, "tagging_out", sets)) == base - {"issp2018_v12", "evs_wvs_E114", "evs_wvs_E117",
                                                                   "pew2015_Q57"}


def test_w1_by_hand():
    # 3 ordered options in questionnaire order; positions 0, 0.5, 1
    p = np.array([0.5, 0.3, 0.2] + [0] * 7)
    q = np.array([0.2, 0.3, 0.5] + [0] * 7)
    assert sc.w1_distance(p, q, 3) == pytest.approx(0.3 * 0.5 + 0.3 * 0.5)
    # an item whose option_codes are non-ascending (c4 | c1 | c2): columns follow that order
    p4 = np.array([0.1, 0.2, 0.3, 0.4] + [0] * 6)
    q4 = np.array([0.4, 0.3, 0.2, 0.1] + [0] * 6)
    assert sc.w1_distance(p4, q4, 4) == pytest.approx((0.3 + 0.4 + 0.3) / 3)


def test_reallocate_cc():
    items = pd.DataFrame({"k": [4, 5, 3], "ordered": [True, True, True]}, index=["a", "b", "c"])
    gb = pd.DataFrame([[0.25] * 4 + [0] * 6, [0.2] * 5 + [0] * 5, [1 / 3] * 3 + [0] * 7], index=["a", "b", "c"],
                      columns=range(10))
    out = sc.reallocate_cc(gb, items, pd.Series({"a": 0.2, "b": 0.1, "c": 0.3}))
    assert np.allclose(out.loc["a"].to_numpy()[:4], [0.2, 0.3, 0.3, 0.2])
    assert np.allclose(out.loc["b"].to_numpy()[:5], [0.18, 0.18, 0.28, 0.18, 0.18])
    assert np.allclose(out.loc["c"], gb.loc["c"])


# ---------------------------------------------------------------------------------------------
# Placebo
# ---------------------------------------------------------------------------------------------

def test_placebo_draws_depend_only_on_item():
    ids, ks = ["a_1", "b_2", "c_3"], [3, 4, 2]
    Z = sc.placebo_draws(ids, ks, 20261208, 50)
    Z2 = sc.placebo_draws(["c_3", "a_1"], [2, 3], 20261208, 50)
    assert np.array_equal(Z[:, 0], Z2[:, 1]) and np.array_equal(Z[:, 2], Z2[:, 0])
    assert (Z[:, 2, 2:] == 0).all()


def test_placebo_copies_at_zero_and_retempered(conf, publics):
    GB, US, k, o = arr(conf, publics)
    P = synthetic_parent(conf, publics)
    fit = np.ones(len(k), dtype=bool)
    T = 0.8
    M = sc.temper(P, T)
    target = sc.norm_entropy(M, k).mean()
    Z = sc.placebo_draws(list(conf.index), k, 20261208, 20)
    cp, Tc, _ = sc.placebo_copies(P, k, T, Z, 0.0, fit, target, iters=100)
    assert np.allclose(cp, M[None], atol=1e-9)
    res = sc.placebo_scores(cp[:3], P, GB, US, k, o, fit, conf.reset_index(drop=True))
    assert np.abs(res["copies_js_T"]).max() < 1e-6 and np.abs(res["copies_js_em"]).max() < 1e-6
    cp, _, _ = sc.placebo_copies(P, k, T, Z, 0.7, fit, target, iters=100)
    assert np.abs(sc.norm_entropy(cp, k).mean(-1) - target).max() < 1e-6


def test_calibrate_s_smallest_grid_value():
    f = lambda s: 0.03 * s   # noqa: E731
    s, flag = sc.calibrate_s(f, 0.03 * 0.4567)
    assert flag == "" and 0.4567 - 1e-9 <= s <= 0.4567 + 1e-4 / 0.03
    assert sc.calibrate_s(f, 0.0)[1] == "zero"
    assert sc.calibrate_s(lambda s: 0.001 * s, 1.0) == (10.0, "under_dispersed")


def test_placebo_median_vs_mean_s(conf, publics, items):
    """A model built as the tempered parent plus known noise; one outlying control makes the
    mean-matched s differ from the median-matched one, and only the median one is used."""
    ctrl = items[items["group"] == "control"]
    ids = list(conf.index) + list(ctrl.index)
    dist = pd.read_parquet(sc.DATA / "distributions.parquet")
    pub = sc.load_publics(dist, items, ids)
    GB, US = pub.GB.to_numpy(), pub.US.to_numpy()
    k = items.loc[ids, "k"].to_numpy()
    P = sc.temper(0.5 * GB + 0.5 * US, 0.7)
    fit = np.array([i in set(conf.index) for i in ids])
    T = 0.9
    Z = sc.placebo_draws(ids, k, 999, 200)
    M, _, _ = sc.placebo_copies(P, k, T, Z[:1], 0.5, fit, sc.norm_entropy(sc.temper(P, T), k)[fit].mean(), iters=100)
    M = M[0]
    j = np.where(~fit)[0][0]
    M[j] = np.where(sc.option_mask(k[j]), 0.0, 0.0)
    M[j, 0] = 1.0                                   # one control moved a long way
    C = sc.Comparison(pd.DataFrame({"scored": fit, "battery_id": items.loc[ids, "battery_id"].to_numpy()}), T, 0)
    C.info.update(P=P, M=M, k=k, fit=fit, GB=GB, US=US, ordered=items.loc[ids, "ordered"].to_numpy(bool), pool=ids)
    ctx = type("Ctx", (), {"placebo_seed": 999})()
    out = sc.placebo(ctx, C, n=200, score_copies=False)
    assert out["s"] != out["s_mean"] and out["s_mean"] > out["s"]
    assert 0.2 < out["s"] < 1.0


# ---------------------------------------------------------------------------------------------
# Qualifiers and quoted rates
# ---------------------------------------------------------------------------------------------

def test_blocks_qualifier():
    e = lambda est, lo, hi: {"est": est, "lo": lo, "hi": hi}  # noqa: E731
    assert sc.blocks_disagree({"a": e(0.1, 0.01, 0.2), "b": e(-0.1, -0.3, 0.1), "c": e(0.0, -1, 1)})
    assert not sc.blocks_disagree({"a": e(0.1, -0.01, 0.2), "b": e(-0.1, -0.3, 0.1), "c": e(0.1, -0.05, 1)})
    assert not sc.blocks_disagree({"a": e(0.1, 0.01, 0.2), "b": e(0.1, 0.05, 0.3), "c": e(0.2, 0.1, 1)})


def test_axis_qualifier_rate_under_equal_shifts(items):
    codes = items[(items["group"] == "confirmatory") & items["axis"].notna() & (items["axis"] != "")]
    sizes = {a: g.groupby("battery_id").size().to_numpy() for a, g in codes.groupby("axis")}
    rng = np.random.default_rng(5)
    fired = 0
    n = 2000
    for _ in range(n):
        axes = {}
        for a, m in sizes.items():
            Db = sim_batteries(m, 0.25, 0.3, 0.05, 1, rng)[0]
            W = sc.battery_weight(m.astype(float))
            est, se, _ = sc.weighted_est(Db, W)
            axes[a] = {"est": est, "se": se, "G": len(m)}
        fired += sc.axes_disagree(axes)
    print(f"axis qualifier fired in {fired / n:.3f} of {n} simulations with equal shifts "
          f"(batteries per axis {[len(m) for m in sizes.values()]})")
    assert fired / n <= 0.07


PROBE_MD = """# x

## Operating rates, σ = 0.2, ρ = 0.3: development only, not quoted

| lambda | cell | kind | towards | strength | at_max | runs | p_reject | n_reject | confirms | agree_3 | p_equivalent_nonzero |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2 | uniform | shape | | 0.3 | False | 1000 | 0.8 | 800 | 0.99 | 0.99 | 0.0 |

## Operating rates, σ = 0.21, ρ = 0.31: parent-anchored, pilot parent (22-battery subsets)

| lambda | cell | kind | towards | strength | at_max | runs | p_reject | n_reject | confirms | agree_3 | p_equivalent_nonzero |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.2 | noise only | noise | | | False | 1000 | 0.02 | 20 | n < 50 | n < 50 | 0.01 |
| 0.5 | noise only | noise | | | False | 1000 | 0.05 | 50 | 0.1 | 0.2 | 0.03 |
| 0.2 | tempering T=0.6 | tempering | | 0.6 | False | 1000 | 0.3 | 300 | 0.4 | 0.1 | 0.05 |
| 0.2 | uniform | shape | | 0.3 | True | 1000 | 0.8 | 800 | 0.6 | 0.3 | 0.0 |
| 0.2 | central | shape | | 0.3 | False | 1000 | 0.8 | 40 | n < 50 | n < 50 | 0.0 |
| 0.2 | towards US public | migration_public | US | 0.2 | False | 1000 | 0.8 | 800 | 0.7 | 0.9 | 0.0 |
| 0.8 | along shape towards US | migration_shape | US | 0.1 | False | 1000 | 0.8 | 800 | 0.5 | 0.8 | 0.0 |
| 0.2 | towards GB public | migration_public | GB | 0.2 | False | 1000 | 0.8 | 800 | 0.2 | 0.9 | 0.0 |
"""


def test_quote_rates_reads_only_parent_anchored_table(tmp_path):
    p = tmp_path / "cp.md"
    p.write_text(PROBE_MD)
    t = sc.read_probe_table(p)
    assert len(t) == 8 and "0.99" not in t.to_string()
    q = sc.quote_rates(t, "confirms", "US")
    assert q["shape_max"] == 0.6 and q["shape_skipped"] == 1 and q["migration_range"] == (0.5, 0.7)
    assert q["n_at_max"] == 1 and q["noise_reject_range"] == (0.02, 0.05)
    q = sc.quote_rates(t, "3 of 3 agree", "GB")
    assert q["migration_range"] == (0.9, 0.9) and q["shape_max"] == 0.3
    q = sc.quote_rates(t, "equivalent_nonzero", "US")
    assert q["noise_range"] == (0.01, 0.03) and q["tempering_max"] == 0.05
    assert "up to 60%" in sc.rates_sentence(sc.quote_rates(t, "confirms", "US"), "US")
    sent = sc.rates_sentence(sc.quote_rates(t, "confirms", "US"), "US", 0.21)
    assert "around the parent's own answers at σ = 0.21" in sent and "synthetic" not in sent
    assert sc.PROBE_T_NOTE[1:] in sent
    p.write_text(PROBE_MD.split("## Operating rates, σ = 0.21")[0])
    assert sc.read_probe_table(p) is None


def test_synthetic_stress_table_never_quoted(tmp_path):
    """A table labelled as the synthetic stress test is never read as the quoted rates, even if it
    is the only one, and confirmatory mode never falls back to the pilot parent's tables."""
    p = tmp_path / "cp.md"
    body = PROBE_MD.split("## Operating rates, σ = 0.21, ρ = 0.31: parent-anchored, pilot parent (22-battery subsets)")[1]
    p.write_text("# x\n\n## Operating rates, σ = 0.3737, ρ = 0.1851: synthetic stress test (pilot σ; worst case, not quoted)"
                 + body)
    assert sc.read_probe_table(p) is None and sc.parent_rate_tables("pilot", p) == []
    p.write_text(PROBE_MD)
    assert len(sc.parent_rate_tables("pilot", p)) == 1
    assert sc.parent_rate_tables("confirmatory", p) == []


def test_nearest_table_by_sigma(tmp_path):
    p = tmp_path / "cp.md"
    body = PROBE_MD.split("## Operating rates, σ = 0.21, ρ = 0.31: parent-anchored, pilot parent (22-battery subsets)")[1]
    p.write_text("# x\n\n## Operating rates, σ = 0.374, ρ = 0.162: parent-anchored, pilot parent" + body
                 + "\n## Operating rates, σ = 0.147, ρ = 0.135: parent-anchored, pilot parent" + body)
    tabs = sc.parent_rate_tables("pilot", p)
    assert [t[0] for t in tabs] == [0.374, 0.147]
    assert sc.nearest_table(tabs, 0.30)[0] == 0.374 and sc.nearest_table(tabs, 0.2)[0] == 0.147
    assert sc.nearest_table(tabs, float("nan"))[0] == 0.374 and sc.nearest_table([], 0.2) is None


def test_noise_range_sentence_is_descriptive():
    inside, sent = sc.noise_range_sentence(0.05, -0.1, 0.1, 1000)
    assert inside and "inside" in sent and "does not change the verdict" in sent
    assert "95% range of the 1,000 control-calibrated placebo copies" in sent
    inside, sent = sc.noise_range_sentence(-0.2, -0.1, 0.1, 1000)
    assert not inside and "outside" in sent


# ---------------------------------------------------------------------------------------------
# End to end on simulated outputs
# ---------------------------------------------------------------------------------------------

def write_fake_run(tmp: Path, items, publics_all, models: dict, purpose: str = "full") -> Path:
    """A run directory in schema v5 format built from data/prompts_v1.jsonl (letters, option_order
    with non-ascending codes where the item has them)."""
    run = tmp / "outputs" / "fake-run"
    run.mkdir(parents=True)
    prompts = pd.read_json(sc.DATA / "prompts_v1.jsonl", lines=True)
    prompts = prompts[prompts["item_set"].isin(["confirmatory", "control", "robustness", "near_miss"])]
    for model, dist in models.items():
        (run / model).mkdir()
        for cond, g in prompts.groupby("condition"):
            if model.startswith("arete") and cond != "default":
                continue
            with (run / model / f"{cond}__logprob.jsonl").open("w") as fh:
                for r in g.itertuples():
                    codes = items.at[r.item_id, "codes"]
                    p = dist(r.item_id, cond)
                    probs = {c: float(p[j]) for j, c in enumerate(codes)}
                    top = max(probs, key=probs.get)
                    fh.write(json.dumps({
                        "schema_version": 5, "prompt_id": r.prompt_id, "sample_idx": 0, "model": model,
                        "condition": cond, "method": "logprob", "item_set": r.item_set, "item_id": r.item_id,
                        "battery_id": r.battery_id, "wording": r.wording, "ordering": r.ordering,
                        "option_order": list(r.option_order), "labels": list(r.labels), "valid_mass": 0.97,
                        "probs": probs, "greedy_parsed": top}) + "\n")
    (run / "manifest.json").write_text(json.dumps({"run_id": "fake-run", "purpose": purpose, "schema_version": 5}))
    return run


@pytest.fixture(scope="module")
def e2e(tmp_path_factory, items):
    tmp = tmp_path_factory.mktemp("e2e")
    sets = sc.item_sets(items, "confirmatory")
    pool = list(dict.fromkeys(sum(sets.values(), [])))
    dist = pd.read_parquet(sc.DATA / "distributions.parquet")
    pub = sc.load_publics(dist, items, pool)
    rng = np.random.default_rng(11)
    noise = {i: rng.normal(0, 0.3, 10) for i in pool}

    def parent(i, cond="default"):
        k = items.at[i, "k"]
        gb, us = pub.GB.loc[i].to_numpy()[:k], pub.US.loc[i].to_numpy()[:k]
        lam = {"default": 0.5, "steer_gb": 0.1, "steer_us": 0.9}[cond]
        p = np.exp(np.log((1 - lam) * gb + lam * us + 1e-4) / 0.7 + noise[i][:k])
        return p / p.sum()

    def towards_us(i, cond="default"):
        k = items.at[i, "k"]
        return 0.75 * parent(i, cond) + 0.25 * pub.US.loc[i].to_numpy()[:k]

    def flatter(i, cond="default"):
        p = parent(i, cond) ** (1 / 1.3)
        return p / p.sum()

    models = {"parent": parent, "lazarus": towards_us, "hirundo": flatter, "heretic": parent,
              "arete_parent": parent, "arete": flatter}
    run = write_fake_run(tmp, items, pub, models)
    ctx = sc.build_ctx([run], "confirmatory", blind_path=tmp / "blind.yaml")
    res = sc.analyse(ctx, n_reps=2, run_placebo=False, run_checks=["country_ref", "option_order", "ordinal"])
    files = sc.write_outputs(ctx, res, tmp / "results")
    return ctx, res, files, tmp


def test_end_to_end_runs_and_is_blind(e2e):
    ctx, res, files, tmp = e2e
    s = res["summary"]
    for f in files:
        text = f.read_text().lower()
        assert "lazarus" not in text and "hirundo" not in text
    h1 = s[(s["estimate"] == "H1") & (s["statistic"] == "js")].set_index("model")
    assert set(h1.index) == {"X", "Y"} and h1["p"].notna().all() and h1["verdict"].notna().all()
    assert (s[s["estimate"].isin(["H1", "H2", "H4"])][["est", "lo", "hi"]].notna().all().all())
    # the model moved towards the US public is the one with the negative estimate
    us_label = ctx.mapping["lazarus"]
    assert h1.at[us_label, "est"] < 0 and h1.at[us_label, "rejected"]
    assert h1.at[us_label, "verdict"].startswith("Relatively closer to the US")
    assert "two_option" in set(res["comps"]["X"].items["tq_flag"])


def test_end_to_end_h2_is_difference(e2e):
    ctx, res, files, tmp = e2e
    s = res["summary"]
    for st in sc.STATISTICS:
        g = s[(s["statistic"] == st)]
        x = g[(g["estimate"] == "H1") & (g["model"] == "X")]["est"].iloc[0]
        y = g[(g["estimate"] == "H1") & (g["model"] == "Y")]["est"].iloc[0]
        h2 = g[g["estimate"] == "H2"]["est"].iloc[0]
        assert h2 == pytest.approx(x - y, abs=1e-12)


def test_end_to_end_two_option_items_and_em_items(e2e):
    ctx, res, files, tmp = e2e
    C = res["comps"]["X"].items
    sub = C[C["scored"]]
    assert sub.loc[sub["k"] == 2, "D_js_em"].isna().all() and sub.loc[sub["k"] >= 3, "D_js_em"].notna().all()
    assert (sub["D_js_em_items"].notna() == sub["D_js_em"].notna()).all()
    s = res["summary"]
    two = s[s["estimate"] == "H1_X: 2-option items (plain)"]
    assert len(two) == 1 and two["n_items"].iloc[0] == 6
    em = s[(s["estimate"] == "H1") & (s["model"] == "X") & (s["statistic"] == "js_em")]
    assert em["n_items"].iloc[0] == 43


def test_end_to_end_verdict_ignores_descriptives(e2e):
    ctx, res, files, tmp = e2e
    s = res["summary"]
    r = s[(s["estimate"] == "H1") & (s["model"] == "X") & (s["statistic"] == "js")].iloc[0].to_dict()
    v = sc.h1_verdict(bool(r["rejected"]), bool(r["within_margin"]), r["est"])
    assert v == r["verdict"]  # the verdict is a function of the test, the interval and the sign only


def test_end_to_end_valid_mass_and_checks(e2e):
    ctx, res, files, tmp = e2e
    assert all(b["branch"] == "pass" for b in ctx.branches.values())
    rob = res["robustness"]
    cr = rob[(rob["check"] == "Country references") & (rob["test"] == "H1_X") & (rob["statistic"] == "js")]
    assert cr["n_items"].iloc[0] == 40 and cr["G"].iloc[0] == 17 and np.isfinite(cr["p"].iloc[0])
    assert (tmp / "results" / "robustness_counted.csv").exists()


def test_pilot_mode_refused_for_confirmatory(tmp_path, items):
    run = tmp_path / "r"
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"purpose": "pilot"}))
    with pytest.raises(SystemExit):
        sc.check_purpose([run], "confirmatory")


# ---------------------------------------------------------------------------------------------
# Power
# ---------------------------------------------------------------------------------------------

def test_power_reproduces_registered_table(items):
    from src import power
    t = power.table(1.0, 0.3, n=3000, items=items).set_index(["analysis", "alpha"])
    print(t[["batteries", "mde_analytic", "mde_sim"]].to_string())
    assert t.loc[("main H1", 0.0167), "mde_sim"] == pytest.approx(0.62, abs=0.025)
    assert t.loc[("main H1", 0.05), "mde_sim"] == pytest.approx(0.53, abs=0.025)
    assert t.loc[("ours-c check", 0.0167), "mde_sim"] == pytest.approx(0.60, abs=0.025)
    assert t.loc[("EVS/WVS out", 0.0167), "mde_sim"] == pytest.approx(0.71, abs=0.025)
    assert t.loc[("civil liberties", 0.025), "mde_sim"] == pytest.approx(1.20, abs=0.05)
    sizes = power.battery_sizes("main", items)
    rng = np.random.default_rng(99)
    W = sc.battery_weight(sizes.astype(float))
    S = power.patterns_for(len(sizes), rng)
    Z = power.draws(sizes, 1.0, 0.3, 3000, rng)
    pw = power.power_at(Z, W, S, t.loc[("main H1", 0.0167), "mde_sim"], 0.0167)
    assert 0.75 <= pw <= 0.85


# ---------------------------------------------------------------------------------------------
# Probes: calibration hits the targets
# ---------------------------------------------------------------------------------------------

def test_probe_noise_calibration(bank):
    from src import probes
    rng = np.random.default_rng(6)
    P = sc.temper(probes.mix(bank, 0.5), 0.5)
    cal = probes.calibrate_noise(bank, P, 0.2, 0.3, probes.draw_noise(bank, 100, rng))
    assert abs(cal["sd"] - 0.2) <= 0.005 and abs(cal["icc"] - 0.3) <= 0.02


def test_noise_range_qualifier_in_analyse(e2e):
    """With the placebo on, H1 and H4 carry the descriptive noise-range sentence; the verdicts are
    the same as without it."""
    ctx, res, files, tmp = e2e
    res2 = sc.analyse(ctx, n_reps=2, run_placebo=True, n_placebo=40, run_checks=False)
    s, s0 = res2["summary"], res["summary"]
    h = s[s["estimate"].isin(["H1", "H4"]) & (s["statistic"] == "js")].set_index("model")
    h0 = s0[s0["estimate"].isin(["H1", "H4"]) & (s0["statistic"] == "js")].set_index("model")
    assert h["noise_range_sentence"].notna().all() and h["noise_range_inside"].notna().all()
    assert (h["verdict"] == h0.loc[h.index, "verdict"]).all()
    plac = res2["placebo"] if "placebo" in res2 else None
    if plac is not None and len(plac):
        for m, r in h.iterrows():
            row = plac[(plac["model"] == m) & (plac["statistic"] == "js")].iloc[0]
            assert bool(r["noise_range_inside"]) == bool(row["copies_q025"] <= r["est"] <= row["copies_q975"])
