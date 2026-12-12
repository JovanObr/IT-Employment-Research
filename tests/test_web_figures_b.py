"""Stream B's website figures (chapters 5-6): built from synthetic aggregates, one message per chart, conclusion-first titles."""
import numpy as np
import pandas as pd

from analysis import web_figures_b as wb
from analysis import web_theme


def _flags():
    rows = []
    for y in range(2015, 2027):
        for m in range(1, 13 if y < 2026 else 11):
            remote = {2019: 0.3, 2022: 0.8}.get(y, 0.5)
            rows += [{"month": f"{y}-{m:02d}", "flag": "remote", "share": remote, "n_posts": 100},
                     {"month": f"{y}-{m:02d}", "flag": "ai_ml", "share": 0.15 if y < 2023 else 0.55, "n_posts": 100}]
    return pd.DataFrame(rows)


def _indeed():
    return pd.DataFrame([{"month": f"{y}-{m:02d}", "sector": s, "remote_share_pct": v, "n_days": 30}
                         for y in range(2019, 2027) for m in range(1, 10) for s, v in (("all", 5.0), ("techsoftware", 10.0 + y - 2019))])


def _geo():
    rows = []
    for i, c in enumerate(list(wb.RISING) + list(wb.SUPERSTARS)):
        rising = c in wb.RISING
        rows.append({"cbsa_code": c, "metro_name": f"City{i}-Other, XX Metro Area", "it_growth_pct": 30.0 if rising else -2.0,
                     "lat": 30.0 + i, "lon": -120.0 + 3 * i, "emp_it_2019": 1000.0 + 100 * i, "emp_it_2024": (1000.0 + 100 * i) * (1.3 if rising else 0.98),
                     "usable": "False" if c == "12060" else "True"})
    return pd.DataFrame(rows)


def _results():
    rng = np.random.default_rng(0)
    countries = ["AT", "BE", "SI", "DE", "FR"]
    values = {c: {"start": 3 + i, "change": 0.5 - 0.01 * i, "level_2021": 3.0 + i} for i, c in enumerate(countries)}
    series = [{"year": y, "si": 4.0 + (0.5 if y == 2021 else 0) - (0.6 if y == 2023 else 0), "eu27": 3.5 + 0.1 * (y - 2015),
               "min": 2.0, "max": 7.0, "q25": 3.0, "median": 4.0, "q75": 5.0} for y in range(2015, 2026)]
    metros = [{"name": f"M{i}, CA Metro Area", "coast": "west", "growth": float(rng.normal(0, 30)), "jobs_2019": 1000.0} for i in range(10)]
    metros += [{"name": f"N{i}, NY Metro Area", "coast": "east", "growth": float(rng.normal(10, 30)), "jobs_2019": 1000.0} for i in range(20)]
    return {"A2": {"values": values, "primary": {"b": -0.01, "intercept": 0.53, "r": -0.05, "p": 0.8, "ci_lo": -0.2, "ci_hi": 0.1,
                                                  "predicted_sign": True},
                   "slovenia": {"start": 5.0, "change": -0.5, "predicted_change": 0.6, "start_rank": 3}},
            "F": {"metros": metros, "primary": {"diff_median": -10.0, "p": 0.3, "n_west": 10, "n_east": 20, "median_west": 0.0,
                                                 "median_east": 10.0, "ci_lo": -25.0, "ci_hi": 5.0, "n_withheld_east": 3, "n_withheld_west": 1}},
            "B1": {"series": series, "break_year": 2021, "rank": {}, "change_2021_2024": {}, "earlier_rise": {},
                   "thousands": [{"year": y, "si": 40.0} for y in range(2015, 2026)]}}


def _data():
    return {"flags": wb.yearly_flags(_flags()), "indeed": wb.yearly_indeed(_indeed()), "metros": wb.study_metros(_geo()),
            "shares": wb.metro_shares(_geo()), "results": _results(), "last_month": "2026-10"}


def test_yearly_flags_weight_by_posts():
    f = pd.DataFrame([{"month": "2020-01", "flag": "remote", "share": 1.0, "n_posts": 1},
                      {"month": "2020-02", "flag": "remote", "share": 0.0, "n_posts": 3}])
    assert wb.yearly_flags(f).loc[2020, "remote"] == 0.25


def test_study_metros_keep_withheld_as_missing():
    m = wb.study_metros(_geo())
    assert np.isnan(m.loc[m["name"] == "Atlanta", "growth"].iloc[0])
    assert len(m) == len(wb.RISING) + len(wb.SUPERSTARS)


def test_all_figures_build_with_conclusion_titles_and_web_theme():
    figs = wb.build_web_figures(_data())
    assert set(figs) == {"5w_daljava", "5w_ui", "6w_regije", "5w_putanja", "6w_tezisce", "6w_tezisce_3d", "6w_obali",
                         "6w_slovenija", "6w_dohitevanje"}
    for name, fig in figs.items():
        assert fig.layout.title.text, name
        web_theme.apply(fig)                                   # the build's theme accepts every figure


def test_titles_follow_the_data():
    figs = wb.build_web_figures(_data())
    assert "2022" in figs["5w_daljava"].layout.title.text
    assert "več kot polovica" in figs["5w_ui"].layout.title.text
    assert figs["5w_putanja"].layout.title.text.startswith("Najprej je prišlo delo na daljavo")
    assert "je izgubil največ" in figs["6w_tezisce"].layout.title.text
    assert figs["6w_tezisce_3d"].layout.title.text.split("<br>")[0] == figs["6w_tezisce"].layout.title.text.split("<br>")[0]
    assert "počasneje" in figs["6w_obali"].layout.title.text and "naključje" in figs["6w_obali"].layout.title.text
    assert figs["6w_slovenija"].layout.title.text.startswith("Slovenija je bila leta 2021 nad povprečjem EU")
    assert "skoraj ne vpliva" in figs["6w_dohitevanje"].layout.title.text
    assert "leto 2026: januar do oktober" in figs["5w_ui"].layout.title.text


def test_at_most_two_coloured_series():
    grey = {web_theme.ROLE["context"], web_theme.ROLE["muted"], "rgba(0,0,0,0)"}   # fully transparent markers (hover targets) draw no colour
    for name, fig in wb.build_web_figures(_data()).items():
        colours = set()
        for tr in fig.data:
            for c in (getattr(getattr(tr, "line", None), "color", None), getattr(getattr(tr, "marker", None), "color", None)):
                if isinstance(c, str):
                    colours.add(c)
                elif c is not None:
                    colours.update(x for x in c if isinstance(x, str))
        assert len(colours - grey) <= 2, (name, colours)


def test_facts_has_the_numbers_the_chapters_quote():
    f = wb.facts(_data())
    assert f["remote_hn"][2019] == 30.0 and f["remote_hn"][2022] == 80.0
    assert {"F", "A2", "B1"} <= set(f) and "Atlanta" in f["metros_withheld"]


def test_metro_shares_use_only_metros_usable_in_both_years():
    sh = wb.metro_shares(_geo())
    assert "12060" not in set(sh["cbsa_code"])                  # Atlanta withheld: out of both years' denominators
    assert len(sh) == len(wb.RISING) + len(wb.SUPERSTARS) - 1
    assert abs(sh["s19"].sum() - 100) < 1e-9 and abs(sh["s24"].sum() - 100) < 1e-9
    assert np.allclose(sh["diff"], sh["s24"] - sh["s19"])
    assert list(sh["s19"]) == sorted(sh["s19"], reverse=True)   # biggest first: fig_shift takes the head
    assert not sh["name"].str.contains(",|-").any()              # "City3-Other, XX Metro Area" -> "City3"


def test_metro_shares_keep_leading_zeros():
    g = _geo().assign(cbsa_code=lambda d: d["cbsa_code"].str.lstrip("0"))
    assert all(len(c) == 5 for c in wb.metro_shares(g)["cbsa_code"])


def test_dodge_keeps_order_and_gap():
    v = pd.Series({"a": 3.0, "b": 3.1, "c": 3.15, "d": 8.0})
    p = wb._dodge(v, 0.4)
    assert p["a"] == 3.0 and p["d"] == 8.0
    assert p["b"] >= p["a"] + 0.4 - 1e-9 and p["c"] >= p["b"] + 0.4 - 1e-9


def test_path_has_one_point_per_year_in_time_order():
    fl = wb.yearly_flags(_flags())
    fig = wb.fig_path(fl, "2026-10")
    grey, blue = fig.data
    assert len(grey.x) + len(blue.x) == len(fl) + 1                # 2022 ends the grey part and starts the blue one
    assert grey.x[-1] == blue.x[0] and grey.y[-1] == blue.y[0]
    assert list(grey.customdata) == [str(y) for y in range(2015, 2023)]   # hover names every year
    assert list(grey.text) == ["2015", "", "", "", "2019", "2020", "2021", "2022"]   # 2016-2018 unlabelled: they sit on 2015/2019


def test_shift_title_names_who_was_overtaken():
    sh = pd.DataFrame({"cbsa_code": ["1", "2", "3"], "name": ["Big", "Mid", "Riser"],
                       "s19": [50.0, 30.0, 20.0], "s24": [40.0, 25.0, 35.0]}).assign(diff=lambda d: d["s24"] - d["s19"])
    title = wb.fig_shift(sh, n=3).layout.title.text
    assert title.startswith("Riser je prehitel Mid") and "Big je izgubil največ" in title


def _bars(fig):
    """Each Mesh3d of the 3D map as a list of (x0, y0, height) per cuboid (8 corners each)."""
    out = {}
    for tr in fig.data:
        if tr.type == "mesh3d":
            x, y, z = list(tr.x), list(tr.y), list(tr.z)
            out[tr.name] = [(x[i], y[i], max(z[i:i + 8])) for i in range(0, len(x), 8)]
            assert len(tr.i) == 12 * (len(x) // 8)
    return out


def test_shift_3d_has_two_bars_per_metro_with_share_heights():
    sh = pd.DataFrame({"cbsa_code": ["1", "2", "3"], "name": ["Big", "Mid", "Riser"], "s19": [50.0, 30.0, 20.0],
                       "s24": [40.0, 25.0, 35.0], "lat": [40.0, 35.0, 33.0], "lon": [-75.0, -90.0, -97.0]})
    sh = sh.assign(diff=sh["s24"] - sh["s19"])
    bars = _bars(wb.fig_shift_3d(sh, n=3))
    assert sorted(h for _, _, h in bars["2019"]) == [20.0, 30.0, 50.0]
    assert [h for _, _, h in bars["2024, več"]] == [35.0]
    assert sorted(h for _, _, h in bars["2024, manj"]) == [25.0, 40.0]
    grey = {(round(y, 3), h) for _, y, h in bars["2019"]}
    assert (round(33.0 - 1.1 / 2, 3), 20.0) in grey                  # unmoved metro stands on its own latitude


def test_shift_3d_moves_crowded_metros_and_draws_a_line_back():
    sh = pd.DataFrame({"cbsa_code": ["1"], "name": ["Boston"], "s19": [5.0], "s24": [4.0], "lat": [42.4], "lon": [-71.1]})
    fig = wb.fig_shift_3d(sh.assign(diff=-1.0), n=1)
    line = next(tr for tr in fig.data if tr.name == "prava lega")
    assert list(line.x)[:2] == [-71.1, wb.BAR_BASE["Boston"][0]]
    assert fig.layout.scene.camera.projection.type == "orthographic"
