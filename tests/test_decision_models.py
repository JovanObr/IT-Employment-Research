"""Milestone 5 decision models on textbook matrices and invented data only (the real run is `python -m analysis.decision_models`)."""
import numpy as np
import pandas as pd
import pytest

from analysis import ahp_form as form
from analysis import decision_models as dm


def answers(value="1", overrides=None):
    """One person's answers for both personas: every comparison `value`, except `overrides` ({field: answer})."""
    a = {p: {form.field(p, n, lc, rc): value for n, lc, _, rc, _ in form.pairs()} for p in form.PERSONAS}
    for k, v in (overrides or {}).items():
        a[k.split("_")[0]][k] = v
    return a


def invented(n=25, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(size=(n, 8)) * [5, 5, 1, 300, 400, 10, 4, 8] + [5, 10, 3, 2000, 1600, 40, 15, 38],
                        columns=dm.CRITERIA, index=[f"M{i:02d}" for i in range(n)])


# ---------------------------------------------------------------------------------------- AHP
def test_consistent_matrix_gives_exact_weights_and_zero_cr():
    a = np.array([[1, 2, 4], [1 / 2, 1, 2], [1 / 4, 1 / 2, 1]])
    e = dm.eigen(a)
    assert np.allclose(e["w"], [4 / 7, 2 / 7, 1 / 7]) and e["cr"] == pytest.approx(0, abs=1e-9) and e["lambda_max"] == pytest.approx(3)


def test_saaty_textbook_example_cr():
    # Saaty's classic 3x3: weights about (0.64, 0.26, 0.10) and CR about 0.03
    e = dm.eigen(np.array([[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]]))
    assert np.allclose(e["w"], [0.637, 0.258, 0.105], atol=0.002) and e["cr"] == pytest.approx(0.033, abs=0.002)


def test_contradictory_answers_exceed_the_limit_and_conflicts_point_at_them():
    a = np.array([[1, 1 / 5, 1 / 5], [5, 1, 7], [5, 1 / 7, 1]])        # K2 and K3 each 5x K1, but K2 7x K3
    assert dm.eigen(a)["cr"] > dm.CR_LIMIT
    worst = dm.conflicts(a, ["K1", "K2", "K3"])[0]["pair"]
    assert "K2" in worst and "K3" in worst or "K1" in worst


def test_matrix_reads_left_and_right_answers():
    ans = answers(overrides={"P1_trg_K1_K2": "L5", "P1_trg_K1_K3": "R3"})
    a = dm.matrix(ans["P1"], "P1", "trg")
    assert a[0, 1] == 5 and a[1, 0] == pytest.approx(1 / 5) and a[0, 2] == pytest.approx(1 / 3) and a[2, 0] == 3
    assert np.allclose(a * a.T, 1)


def test_geometric_mean_combines_two_people_reciprocally():
    m1, m2 = np.array([[1, 9], [1 / 9, 1]]), np.array([[1, 1], [1, 1]])
    g = dm.geometric_mean([m1, m2])
    assert g[0, 1] == pytest.approx(3) and g[1, 0] == pytest.approx(1 / 3)


def test_equal_answers_give_equal_weights_and_global_weights_sum_to_one():
    w = dm.weights({"a": answers(), "b": answers()}, "P1")
    assert sum(w["global"].values()) == pytest.approx(1)
    assert w["global"]["K1"] == pytest.approx(1 / 9) and w["global"]["K7"] == pytest.approx(1 / 6)      # 1/3 x 1/3 and 1/3 x 1/2
    assert set(w["person_global"]) == {"a", "b"}


def test_group_weight_times_local_weight():
    ans = answers(overrides={"P2_root_trg_denar": "L9", "P2_root_trg_okolje": "L9", "P2_root_denar_okolje": "1"})
    w = dm.weights({"a": ans}, "P2")
    g = w["nodes"]["root"]["combined"]["w"]
    assert g["trg"] > 0.8 and w["global"]["K1"] == pytest.approx(g["trg"] / 3, rel=1e-6)


# ---------------------------------------------------------------------------------------- MAUT
def test_utilities_are_zero_for_the_worst_and_one_for_the_best_in_the_persona_direction():
    x = invented()
    u = dm.utilities(x, dm.DIRECTION["P2"])
    assert (u.min() == 0).all() and (u.max() == 1).all()
    assert u["K4"].idxmax() == x["K4"].idxmin() and u["K1"].idxmax() == x["K1"].idxmax()       # the wage is a cost for P2
    assert dm.utilities(x, dm.DIRECTION["P1"])["K4"].idxmax() == x["K4"].idxmax()


def test_a_dominating_alternative_ranks_first_whatever_the_weights():
    x = invented()
    best = {c: (x[c].max() + 1 if dm.DIRECTION["P1"][c] > 0 else x[c].min() - 1) for c in dm.CRITERIA}
    x.loc["Best"] = best
    rng = np.random.default_rng(0)
    for _ in range(20):
        w = dict(zip(dm.CRITERIA, rng.dirichlet(np.ones(8))))
        assert dm.maut(x, dm.DIRECTION["P1"], w).index[0] == "Best"


def test_maut_total_is_the_sum_of_contributions_and_ranks_are_consistent():
    x = invented()
    w = dict(zip(dm.CRITERIA, np.full(8, 1 / 8)))
    m = dm.maut(x, dm.DIRECTION["P1"], w)
    assert np.allclose(m[dm.CRITERIA].sum(axis=1), m["U"]) and list(m["rank"]) == sorted(m["rank"]) and m["rank"].iloc[0] == 1


def test_rescale_keeps_the_sum_and_the_ratios_of_the_others():
    w = dict(zip(dm.CRITERIA, [0.2, 0.1, 0.1, 0.2, 0.1, 0.1, 0.1, 0.1]))
    r = dm.rescale(w, "K1", 0.4)
    assert sum(r.values()) == pytest.approx(1) and r["K1"] == 0.4 and r["K4"] / r["K2"] == pytest.approx(2)


def test_sensitivity_and_dirichlet_on_invented_data():
    x = invented()
    w = dict(zip(dm.CRITERIA, np.full(8, 1 / 8)))
    s = dm.one_at_a_time(x, dm.DIRECTION["P1"], w)
    assert len(s["rows"]) == 16 and s["smallest_change_of_leader"] is not None
    d = dm.dirichlet(x, dm.DIRECTION["P1"], w, n=2000)
    assert d["first"].sum() == pytest.approx(1) and d["top3"].sum() == pytest.approx(3) and (d["top3"] >= d["first"]).all()


# ---------------------------------------------------------------------------------------- DEX
def test_tertiles_split_25_alternatives_9_8_8_in_the_persona_direction():
    x = invented()
    t = dm.tertiles(x, dm.DIRECTION["P1"])
    assert sorted(t["K1"].value_counts().tolist()) == [8, 8, 9]
    assert t.loc[x["K5"].idxmin(), "K5"] == 2 and t.loc[x["K5"].idxmax(), "K5"] == 0           # low rent is good


def test_cut_points_follow_the_registration():
    assert [dm.to_level(m, 3) for m in (0, 0.66, 0.67, 1.33, 1.34, 2)] == [0, 0, 1, 1, 2, 2]
    assert [dm.to_level(m, 4) for m in (0, 0.5, 0.51, 1.0, 1.01, 1.5, 1.51, 2)] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_rule_tables_are_complete_and_monotone():
    t = dm.rule_table({"K1": 0.5, "K2": 0.3, "K3": 0.2}, 3)
    assert len(t) == 27 and t[(0, 0, 0)] == 0 and t[(2, 2, 2)] == 2
    for combo, v in t.items():          # improving any input never makes the output worse
        for i in range(3):
            if combo[i] < 2:
                up = list(combo); up[i] += 1
                assert t[tuple(up)] >= v


def test_vetoes():
    assert dm.apply_vetoes(3, {"trg": 0, "denar": 2, "okolje": 2}, "P2") == (1, ["trg dela slabo"])
    assert dm.apply_vetoes(3, {"trg": 2, "denar": 0, "okolje": 2}, "P1") == (1, ["denar slabo"])
    assert dm.apply_vetoes(3, {"trg": 2, "denar": 0, "okolje": 2}, "P2") == (3, [])             # money veto only for P1
    assert dm.apply_vetoes(1, {"trg": 0, "denar": 0, "okolje": 0}, "P1") == (1, [])             # nothing to cap


def test_dex_evaluates_every_alternative_and_the_dexi_file_gives_the_same_classes():
    x = invented()
    w = dm.weights({"a": answers(overrides={"P1_root_trg_denar": "L3"})}, "P1")
    d = dm.dex(x, "P1", w)
    assert len(d) == 25 and d["root"].between(0, 3).all() and (d["root"] <= d["root_before_veto"]).all()
    xml = dm.dxi(x, "P1", w, d)
    dexipy = pytest.importorskip("dexipy.dexi")
    model = dexipy.read_dexi_from_string(xml)
    alts = model.alternatives
    got = dexipy.evaluate(model, alts)
    for i, metro in enumerate(d.index):
        root_name = model.root.inputs[0].name
        v = got[i][root_name] if isinstance(got, list) else got.loc[i, root_name]
        assert v == d.loc[metro, "root"], metro


# ---------------------------------------------------------------------------------------- data
def test_alternatives_rule_on_an_invented_panel():
    rng = np.random.default_rng(2)
    n = 40
    panel = pd.DataFrame({c: rng.uniform(1, 100, n) for c in dm.COLUMNS.values() if c})
    panel["emp_it_2024"], panel["emp_total_2024"] = rng.uniform(1e3, 1e5, n), rng.uniform(1e6, 5e6, n)
    panel["population_acs_end"] = np.arange(n, 0, -1) * 1e5
    panel["name"] = [f"City{i}-Other, ST" for i in range(n)]
    panel.loc[3, "name"] = "San Juan-Bayamón, PR"
    panel.loc[5, "wage_it_2024"] = np.nan                       # withheld: skipped, the next metro takes its place
    panel["emp_basis"], panel["cbsa_code"] = "matched", [f"{10000 + i}" for i in range(n)]
    x = dm.alternatives(panel, check=False)
    assert len(x) == 25 and "City3" not in x.index and "City5" not in x.index and x.index[0] == "City0"
    assert x.loc["City0", "K3"] == pytest.approx(100 * panel.loc[0, "emp_it_2024"] / panel.loc[0, "emp_total_2024"])
    with pytest.raises(SystemExit):
        dm.alternatives(panel)                                  # not the registered list
