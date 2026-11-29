"""Notebook 11: verdicts per round (Holm within each round only), and every figure has its four explanation parts."""
import numpy as np

from analysis import hypotheses23_viz as h


def _res(p: dict, signs: dict | None = None) -> dict:
    signs = signs or {}
    return {k: {"primary": {"p": v, "predicted_sign": signs.get(k, True)}} for k, v in p.items()}


def test_holm_is_applied_within_each_round():
    v = h.verdicts(_res({"C2": 0.01, "E": 0.001, "A2": 0.5, "F": 0.3, "H": 0.02, "G": 0.6})).set_index("hipoteza")
    assert np.isclose(v.loc["E", "p_holm"], 0.004) and np.isclose(v.loc["C2", "p_holm"], 0.03)
    assert np.isclose(v.loc["H", "p_holm"], 0.04)                 # m = 2 in round 3, not 6
    assert v.loc["H", "sklep"] == "potrjena" and v.loc["G", "sklep"] == "ni potrjena"


def test_opposite_sign_is_never_supported():
    v = h.verdicts(_res({"C2": 0.001, "E": 0.5, "A2": 0.5, "F": 0.5, "H": 0.5, "G": 0.0001}, {"G": False})).set_index("hipoteza")
    assert v.loc["G", "sklep"] == "ni potrjena" and v.loc["G", "smer"] == "nasprotna od napovedi"


def test_incomplete_round_waits_unless_p_already_too_large():
    v = h.verdicts(_res({"C2": 0.001, "A2": 0.4})).set_index("hipoteza")
    assert v.loc["C2", "sklep"] == "čaka na vse teste kroga"
    assert v.loc["A2", "sklep"] == "ni potrjena"
    assert v.loc["E", "sklep"] == "čaka na rezultat"


def test_real_results_have_complete_explanations():
    from analysis.viz_theme import explanation_markdown
    results = h.load_results()
    items = h.build_hypotheses(results)
    for name, (_, parts) in items.items():
        assert explanation_markdown(parts)
    for k in ("C2", "E", "A2", "F", "H", "G"):
        if k in results:
            assert h.verdict_markdown(h.verdicts(results), 2 if k in h.ROUNDS[2] else 3).count(f"**{k}**") == 1
