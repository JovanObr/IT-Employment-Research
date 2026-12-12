"""Stream A's deep-dive figures: the business-day offset used by the E "heartbeat" chart, and the simulated-data source note."""
import numpy as np

from analysis import web_figures_a as w
from analysis.data_sources import FIGURE_SOURCES, SIMULATED, sources_markdown


def _d(s):
    return np.datetime64(s)


def test_offset_is_zero_on_release_day_and_counts_business_days():
    rel = [_d("2024-05-02")]                                   # Thursday
    assert w._bday_offset(_d("2024-05-02"), rel) == 0
    assert w._bday_offset(_d("2024-05-03"), rel) == 1          # Friday
    assert w._bday_offset(_d("2024-05-06"), rel) == 2          # Monday: the weekend does not count
    assert w._bday_offset(_d("2024-04-30"), rel) == -2


def test_offset_uses_the_nearest_release_and_a_tie_counts_as_after():
    rel = [_d("2024-05-01"), _d("2024-05-07")]                 # Wed and the next Tue: Fri 3 May is 2 after and 2 before
    assert w._bday_offset(_d("2024-05-02"), rel) == 1
    assert w._bday_offset(_d("2024-05-03"), rel) == 2


def test_simulated_figure_says_it_has_no_real_data():
    assert FIGURE_SOURCES["6bw_kalibracija"] == [] and "6bw_kalibracija" in SIMULATED
    assert "izmišljeni" in sources_markdown("6bw_kalibracija")


def test_survey_by_industry_compares_survey_and_register_on_the_same_definition(tmp_path):
    import pandas as pd
    from analysis import hypotheses3_a as h3
    rows = [{"geo": g, "nace_r2": n, "time": t, "value": v}
            for t, (j62, j63, tot) in {2021: (21.4, 2.5, 969.6), 2023: (19.1, 2.1, 987.8), 2024: (20.9, 2.6, 996.1)}.items()
            for g, n, v in (("SI", "J62", j62), ("SI", "J63", j63), ("SI", "TOTAL", tot), ("AT", "J62", 99.0))]
    pd.DataFrame(rows).to_csv(tmp_path / "eurostat_lfsa_egan22d.csv", index=False)
    reg = []
    for m in pd.date_range("2021-01-01", "2024-12-01", freq="MS"):
        for act, v in ((h3.TOTAL, 1000.0), ("J62 Računalniško programiranje", 15.0 + m.year - 2021), ("J63 Druge informacijske dejavnosti", 5.0)):
            reg.append({"activity": act, "status": h3.ALL_PERSONS, "month": m, "value": v})
    pd.DataFrame(reg).to_csv(tmp_path / "surs_0700921S.csv", index=False)
    out = w.survey_by_industry(tmp_path)
    assert out[2021] == (23900, 2.46, 20, 2.0) and out[2023] == (21200, 2.15, 22, 2.2)       # thousands -> persons; other countries ignored


def test_summary_chapter_matches_the_registered_results():
    """Chapter 07 writes the answers by hand (two hypotheses, eight research questions): they must equal the computed table."""
    import re
    from analysis import web_build as wb
    text = (wb.WEB / "chapters" / "07_kaj_smo_dokazali" / "chapter.md").read_text(encoding="utf-8")
    t = w.hypothesis_table(w.load_results()).set_index("oznaka")
    rows = dict(re.findall(r"^\| \*\*([A-Z]\d?)\*\*[^|]*\|.*\| ([^|]+) \|$", text, re.M))
    assert set(rows) == set(t.index)                                        # all ten, each once
    for k, ans in rows.items():
        confirmed = ans.startswith("**potrjena**") or ans.strip() == "**da**"
        assert confirmed == (t.loc[k, "odgovor"] == "da"), k
    assert "p-vrednost" not in text and "| p |" not in text                  # no p values on these screens
