"""The AHP questionnaire (milestone 5): the tree and pairs match the registration, the scale maps to Saaty values, and a filled form reads back."""
import random
from pathlib import Path

import pytest

from analysis import ahp_form as f


def test_tree_and_pairs_match_the_registration():
    assert [c for g in f.GROUPS.values() for c, _ in g[1]] == [f"K{i}" for i in range(1, 9)]
    assert len(f.pairs()) == 10                                      # 3 groups + 3 + 3 + 1, per persona
    assert set(f.PERSONAS) == {"P1", "P2"}
    assert [c for c, *_ in f.CRITERIA_HELP] == [f"K{i}" for i in range(1, 9)]
    assert [d for c, *_, d in f.CRITERIA_HELP if c == "K4"] == ["manj je bolje (plačate)"]   # the wage is a cost only for the company


def test_scale_maps_to_saaty_values():
    assert f.saaty("L9") == 9 and f.saaty("1") == 1 and f.saaty("R3") == pytest.approx(1 / 3)
    for bad in ("L2", "X3", "R"):
        with pytest.raises(ValueError):
            f.saaty(bad)


def test_filled_form_reads_back(tmp_path):
    pytest.importorskip("reportlab")
    from pypdf import PdfReader, PdfWriter
    blank = f.build(tmp_path / "form.pdf")
    w = PdfWriter(clone_from=PdfReader(str(blank)))
    random.seed(3)
    want = {f.field(p, n, lc, rc): random.choice(f.SCALE) for p in f.PERSONAS for n, lc, _, rc, _ in f.pairs()}
    for page in w.pages:
        w.update_page_form_field_values(page, {**{k: "/" + v for k, v in want.items()}, "ime": "Test", "brez_podatkov": "/Yes"},
                                        auto_regenerate=False)
    w.write(tmp_path / "filled.pdf")
    res = f.read(tmp_path / "filled.pdf")
    assert {k: v for d in res["answers"].values() for k, v in d.items()} == want
    assert res["missing"] == [] and res["ime"] == "Test" and res["brez_podatkov"] is True
    empty = f.read(blank)                                            # an unfilled form: every comparison missing
    assert len(empty["missing"]) == 20 and empty["brez_podatkov"] is False
