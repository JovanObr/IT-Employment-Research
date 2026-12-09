"""Interactive elements of Stream A: the exporter's stages on a small synthetic tracker, and (when Node.js is installed) the browser
simulations against the Python ones they show."""
import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

from analysis import hypotheses2_a as h2
from analysis import hypotheses3_a as h3
from analysis import web_build as wb
from analysis import web_interactive_a as wi


def test_stages_follow_the_registered_rules_in_order():
    ev = pd.DataFrame({"company": ["Other", "A", "A", "A", "B", "A"],
                       "date": ["2022-02-01", "2022-02-01", "2022-02-01", "2019-06-03", "2022-03-01", "2022-02-03"]})
    matches = pd.DataFrame({"layoffs_company": ["A", "B"], "cik": [1, 2]})
    rel = {1: ["2021-11-02", "2022-02-01", "2022-05-03", "2022-08-02", "2022-11-01", "2023-02-07"], 2: []}
    rows, s, exp = wi._stages(ev, matches, rel)
    # 0 not listed; 4 in the sample; 1 a repeat of (company, day); 2 before the period; 3 no release calendar; 4 in the sample
    assert rows["stage"].tolist() == [0, 4, 1, 2, 3, 4]
    assert rows["month"].tolist() == ["2022-02", "2022-02", "2022-02", "2019-06", "2022-03", "2022-02"]
    assert sorted(s["offset"].tolist()) == [0, 2] and s["near"].tolist() == [1, 1]
    t = h2.event_table(h2.announcements(ev, matches), rel)                     # the registered sample: same size, same chances
    assert len(t) == len(s) and np.allclose(sorted(t["p"]), sorted(s["p"]))
    assert exp.shape == (2 * wi.SPAN + 1,) and 0 < exp.sum() <= len(s)            # expected counts by offset, for the shown days only


def test_steps_name_what_each_rule_keeps():
    assert len(wi.STEPS) == 5 and wi.STEPS[0].startswith("vse napovedi")


def _node(script: str) -> dict:
    code = "\n".join((wb.WEB / "assets" / "interactive" / f).read_text(encoding="utf-8") for f in ("_skupno.js", "e_simulacija.js", "h_simulacija.js"))
    out = subprocess.run(["node", "-e", "globalThis.window = globalThis;\n" + code + "\n" + script], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_browser_simulations_match_the_python_ones():
    p = list(np.round(np.random.default_rng(3).uniform(0.05, 0.2, 700), 4))
    r = _node(f"""const c = IA.registry.e_simulacija.counts({json.dumps(p)}, 20000, 3), m = c.reduce((a, b) => a + b, 0) / c.length;
        const d = IA.registry.h_simulacija.differences(0.79, 0.0087, 20000, 5), dm = d.reduce((a, b) => a + b, 0) / d.length;
        console.log(JSON.stringify({{e_mean: m, e_sd: Math.sqrt(c.reduce((a, b) => a + (b - m) ** 2, 0) / (c.length - 1)),
                                    h_mean: dm, h_sd: Math.sqrt(d.reduce((a, b) => a + (b - dm) ** 2, 0) / (d.length - 1))}}));""")
    p = np.array(p)
    assert abs(r["e_mean"] - p.sum()) < 0.3 and abs(r["e_sd"] / np.sqrt((p * (1 - p)).sum()) - 1) < 0.03   # E: sum p_i, sqrt(sum p_i(1-p_i))
    null = h3.d_null(0.79, 0.0087, 20000, 0)                                                                # H: the registered null
    assert abs(r["h_mean"]) < 0.0005 and abs(r["h_sd"] / null.std() - 1) < 0.03


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_numbers_are_written_the_slovenian_way():
    r = _node('console.log(JSON.stringify([IA.fmt(4626), IA.fmt(0.238, 2), IA.fmt(-0.05, 2), IA.fmt(79.05, 0)]))')
    assert r == ["4.626", "0,24", "−0,05", "79"]
