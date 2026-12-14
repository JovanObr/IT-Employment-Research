"""Milestone 5 on the website: figures from the committed results, and the interactive element reproduces the registered model exactly."""
import json
import shutil
import subprocess

import pytest

from analysis import web_build as wb
from analysis import web_decisions_a as wd

r = wd.load()
pytestmark = pytest.mark.skipif(r is None, reason="reports/decision_models_results.json not there yet")


def test_figures_build_and_titles_name_the_leaders():
    figs = wd.build(r)
    assert set(figs) == {"6cw_utezi", "6cw_razvrstitev", "6cw_maut_dex"}
    assert r["personas"]["P1"]["maut"][0]["metro"] in figs["6cw_razvrstitev"].layout.title.text
    assert r["personas"]["P2"]["maut"][0]["metro"] in figs["6cw_razvrstitev"].layout.title.text


def test_interactive_data_holds_utilities_and_weights_only():
    d = wd.interactive_data(r)
    for p in d["personas"].values():
        assert len(p["metros"]) == 25 and abs(sum(p["group_w"].values()) - 1) < 1e-3
        assert all(0 <= u <= 1.0001 for m in p["metros"] for u in m["u"]) and all(set(m) == {"name", "u", "c"} for m in p["metros"])


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_the_page_reproduces_the_registered_ranking_and_dex_classes():
    d = wd.interactive_data(r)
    code = "\n".join((wb.WEB / "assets" / "interactive" / f).read_text(encoding="utf-8") for f in ("_skupno.js", "odlocanje.js"))
    js = ("globalThis.window = globalThis;\n" + code + f"\nconst d = {json.dumps(d)};\nconst out = {{}};\n"
          "for (const k of Object.keys(d.personas)) out[k] = IA.registry.odlocanje.rank(d, k, d.personas[k].group_w);\n"
          "console.log(JSON.stringify(out));")
    res = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    got = json.loads(res.stdout)
    for p in ("P1", "P2"):
        want = r["personas"][p]["maut"]
        dex = {x["metro"]: x["root"] for x in r["personas"][p]["dex"]}
        assert [x["name"] for x in got[p]] == [x["metro"] for x in want]
        assert all(abs(g["U"] - w["U"]) < 1e-3 for g, w in zip(got[p], want))
        assert all(g["root"] == dex[g["name"]] for g in got[p])
