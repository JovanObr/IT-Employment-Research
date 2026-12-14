"""Stream A's figures for the presentation website (web/CONTRACT.md). Needs the local data; writes web/figures/a/<name>.json.

    python -m analysis.web_figures_a

One message per chart: the title is the conclusion, one series is in colour and everything else is grey (analysis.web_theme).
The numbers in the chapter text (web/chapters/01-04, 07) come from `facts()`, printed by `main`, so text and charts can be checked
against each other after every re-run. Only aggregates reach the JSON files (no per-company rows).
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analysis import web_theme as wt
from analysis.viz_theme import PALETTE, base_layout

log = logging.getLogger("covid_it_data")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "figures" / "a"
REPORTS = ROOT / "reports"
ALPHA = 0.05


def _fmt(x: float, d: int = 0) -> str:
    """Slovenian number: decimal comma, thousands dot."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _days(idx) -> list[str]:
    """Dates as text: plotly reads them as dates everywhere (traces, annotations), with no time-zone or number conversion."""
    return pd.DatetimeIndex(idx).strftime("%Y-%m-%d").tolist()


def _layout(fig: go.Figure, height: int = 480) -> go.Figure:
    fig.update_layout(**base_layout(None, height=height))
    return fig


# ---------------------------------------------------------------------------------------- data
def indeed_monthly(raw: Path | None = None, country: str = "US") -> pd.DataFrame:
    """Monthly mean of Indeed's daily postings index (1 Feb 2020 = 100): software development, and all postings (seasonally adjusted)."""
    raw = raw or ROOT / "data" / "raw"
    it = pd.read_csv(raw / "indeed_it_sector_postings.csv", parse_dates=["date"])
    it = it[(it["jobcountry"] == country) & (it["variable"] == "total postings") & (it["display_name"] == "Software Development")]
    ag = pd.read_csv(raw / "indeed_aggregate_postings.csv", parse_dates=["date"])
    ag = ag[(ag["jobcountry"] == country) & (ag["variable"] == "total postings")]
    out = pd.DataFrame({"software": it.set_index("date")["indeed_job_postings_index"].resample("MS").mean(),
                        "all": ag.set_index("date")["indeed_job_postings_index_SA"].resample("MS").mean()})
    return out.dropna(how="all")


def load_results() -> dict:
    """The hypothesis results files that exist (round 1: A, B, C, D; round 2: C2, E and, once Stream B delivers them, A2, F)."""
    out = {}
    for name in ("hypotheses_a_results", "hypotheses_b_results", "hypotheses2_a_results", "hypotheses2_b_results",
                 "hypotheses3_a_results", "hypotheses3_b_results"):
        p = REPORTS / f"{name}.json"
        if p.exists():
            out.update({k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if isinstance(v, dict) and "primary" in v})
    return out


def prepare_web_data() -> dict:
    """Run the parts of the analyses the site needs (about a minute; no stock prices, no model fitting)."""
    from analysis import causes as cs
    from analysis import comparisons as cp
    from analysis.compare_viz import load_headcount
    from collectors.common import PROCESSED
    d = cs.load_inputs()
    ev = d["events"]
    h2 = cs.run_h2(ev, d["fred"], d["jolts"])
    panel = pd.read_csv(PROCESSED / "company_panel.csv", dtype={"sic": str, "sic2": str})
    out = {"indeed": indeed_monthly(), "quarterly": cs.quarterly_layoffs(ev), "monthly": cs.monthly_layoffs(ev),
           "macro": cs.monthly_macro(d["fred"]), "studies": h2["studies"], "jolts": h2["jolts"],
           "panel": panel, "challenger": cp.challenger_compare(ev), "results": load_results()}
    if (ROOT / "data" / "raw" / "surs_0700921S.csv").exists():
        out["slovenia"] = slovenia_series()
    out["e_timing"] = e_timing()
    out["h_calibration"] = h_calibration()
    heads = load_headcount()
    if heads is not None:
        boom = cs.run_h3(d["fin"], d["revenue"], d["universe"], d["matches"], ev)["used"]
        out["headcount"] = cp.headcount_overhiring(heads, boom, n_boot=50)    # only the quartile tables are used here
    return out


def size_deciles(panel: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Share of company-quarters followed by a layoff announcement within two quarters, by size decile (log assets); as notebook 08."""
    d = panel.dropna(subset=["log_assets"]).copy()
    d["group"] = pd.qcut(d["log_assets"], n, labels=False, duplicates="drop") + 1
    return d.groupby("group").agg(rows=("y_next2q", "size"), positive=("y_next2q", "sum"), share=("y_next2q", "mean")).reset_index()


# ---------------------------------------------------------------------------------------- chapter 1
def fig_postings(ind: pd.DataFrame) -> go.Figure:
    s, a = ind["software"].dropna(), ind["all"].dropna()
    fig = go.Figure([
        go.Scatter(x=_days(a.index), y=a, name="vsi oglasi", mode="lines", line=dict(color=wt.ROLE["context"], width=2),
                   hovertemplate="%{x|%m/%Y}: %{y:.0f}<extra>vsi oglasi</extra>"),
        go.Scatter(x=_days(s.index), y=s, name="razvoj programske opreme", mode="lines", line=dict(color=wt.ROLE["main"], width=4),
                   hovertemplate="%{x|%m/%Y}: %{y:.0f}<extra>razvoj programske opreme</extra>")])
    fig.add_hline(y=100, line=dict(color=PALETTE["ink"], width=1, dash="dot"))
    _layout(fig)
    peak = s.idxmax()
    wt.title(fig, f"Oglasov za programerje je bilo leta 2022 {_fmt(s.max() / s.iloc[-1], 0)}-krat več kot danes",
             "oglasi za delo na Indeedu v ZDA, februar 2020 = 100")
    wt.direct_labels(fig, fmt=lambda name, y: "programerji" if name.startswith("razvoj") else name)
    wt.callout(fig, peak.strftime("%Y-%m-%d"), s.max(), f"vrh: {peak.month}/{peak.year}<br>{_fmt(s.max())}", ax=60, ay=-10)
    fig.update_yaxes(title_text="indeks (feb. 2020 = 100)", rangemode="tozero")
    fig.update_xaxes(range=[_days(a.index[:1])[0], _days(s.index[-1:] + pd.DateOffset(months=1))[0]])
    return fig


def fig_people(q: pd.DataFrame) -> go.Figure:
    peak = q.loc[q["people"].idxmax()]
    colors = [wt.ROLE["loss"] if k == peak.name else "rgba(228,87,86,0.55)" for k in q.index]
    fig = go.Figure(go.Bar(x=q["quarter"], y=q["people"], marker_color=colors, customdata=np.c_[q["events_with_people"], q["events"]],
                           hovertemplate="%{x}: %{y:,.0f} ljudi<br>število znano pri %{customdata[0]} od %{customdata[1]} napovedi<extra></extra>"))
    _layout(fig)
    wt.title(fig, f"Na vrhu, v začetku leta 2023, so v ZDA napovedali odpuščanje {_fmt(round(peak['people'], -3))} ljudi v treh mesecih",
             "ljudje v napovedih odpuščanj tehnoloških podjetij v ZDA, po četrtletjih (le napovedi s številom)")
    fig.update_yaxes(title_text="ljudje v četrtletju", tickformat=",.0f")
    fig.update_xaxes(tickangle=-45)
    return fig


# ---------------------------------------------------------------------------------------- chapter 2
def fig_rate_and_layoffs(macro: pd.DataFrame, monthly: pd.DataFrame, hike, chatgpt) -> go.Figure:
    m = monthly[monthly.index >= "2020-04-01"]
    r = macro.loc[macro.index >= "2020-04-01", "fedfunds"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.4, 0.6],
                        subplot_titles=["obrestna mera Fed (%)", "napovedi odpuščanj v ZDA na mesec"])
    fig.add_trace(go.Scatter(x=_days(r.index), y=r, mode="lines", line=dict(color=wt.ROLE["main"], width=3), showlegend=False,
                             hovertemplate="%{x|%m/%Y}: %{y:.2f} %<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Bar(x=_days(m.index), y=m["events"], marker_color=wt.ROLE["loss"], showlegend=False,
                         hovertemplate="%{x|%m/%Y}: %{y} napovedi<extra></extra>"), row=2, col=1)
    for when, text, dash, side in ((hike, "prvo zvišanje<br>obrestne mere", "dash", "right"), (chatgpt, "ChatGPT", "dot", "left")):
        x = pd.Timestamp(when).strftime("%Y-%m-%d")
        fig.add_shape(type="line", x0=x, x1=x, xref="x", y0=0, y1=1, yref="paper", line=dict(color=PALETTE["ink"], width=1.5, dash=dash))
        fig.add_annotation(x=x, y=0.5, xref="x", yref="paper", text=text, showarrow=False, xanchor=side, xshift=-4 if side == "right" else 4,
                           yanchor="middle", align=side, font=dict(color=PALETTE["ink"]))
    _layout(fig, height=560)
    wt.title(fig, "Napovedi so poskočile nekaj mesecev po prvem zvišanju obrestne mere", "obrestna mera ameriške centralne banke (zgoraj) in število napovedi odpuščanj (spodaj)")
    return fig


def fig_before_after(studies: dict) -> go.Figure:
    """Mean announcements per week in the 26 weeks before and after each date."""
    names = {"first Fed hike 2022-03-16": "prvo zvišanje obrestne mere<br>(16. 3. 2022)", "ChatGPT 2022-11-30": "izid ChatGPT<br>(30. 11. 2022)"}
    keys = [k for k in names if k in studies]
    x = [names[k] for k in keys]
    before = [studies[k]["before_mean"] for k in keys]
    after = [studies[k]["after_mean"] for k in keys]
    fig = go.Figure([go.Bar(x=x, y=before, name="pol leta prej", marker_color=wt.ROLE["context"], text=[_fmt(v, 1) for v in before],
                            textposition="outside", hovertemplate="%{x}<br>pol leta prej: %{y:.1f} na teden<extra></extra>"),
                     go.Bar(x=x, y=after, name="pol leta potem", marker_color=wt.ROLE["loss"], text=[_fmt(v, 1) for v in after],
                            textposition="outside", hovertemplate="%{x}<br>pol leta potem: %{y:.1f} na teden<extra></extra>")])
    _layout(fig, height=460)
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
    s = studies.get("first Fed hike 2022-03-16")
    wt.title(fig, f"Po prvem zvišanju obrestne mere {_fmt(s['ratio'], 0)}-krat več napovedi, po ChatGPT enako kot prej" if s else "Pred in po",
             "povprečno število napovedi odpuščanj v ZDA na teden, 26 tednov pred in po datumu")
    fig.update_yaxes(title_text="napovedi na teden", rangemode="tozero")
    return fig


# ---------------------------------------------------------------------------------------- chapter 3
def fig_size(dec: pd.DataFrame) -> go.Figure:
    top, low = dec.iloc[-1], dec.iloc[0]
    colors = [wt.ROLE["main"] if g == top["group"] else wt.ROLE["context"] for g in dec["group"]]
    fig = go.Figure(go.Bar(x=dec["group"], y=100 * dec["share"], marker_color=colors, text=[_fmt(100 * v, 0) + " %" for v in dec["share"]],
                           textposition="outside", customdata=np.c_[dec["rows"], dec["positive"]],
                           hovertemplate="velikostna skupina %{x}<br>%{customdata[1]} od %{customdata[0]} četrtletij: %{y:.1f} %<extra></extra>"))
    _layout(fig, height=460)
    if low["share"] > 0:
        head = f"Največja podjetja so odpuščanja napovedala {_fmt(top['share'] / low['share'], 0)}-krat pogosteje kot najmanjša"
    else:
        head = f"Pri največjih podjetjih je napoved sledila vsakemu {_fmt(1 / top['share'], 0)}. četrtletju, pri najmanjših nobenemu"
    wt.title(fig, head,
             "delež četrtletij, ki jim v pol leta sledi napoved odpuščanj; javna tehnološka podjetja v ZDA po velikosti (premoženju)")
    fig.update_xaxes(title_text="velikost podjetja: 1 = najmanjša desetina, 10 = največja desetina", dtick=1)
    fig.update_yaxes(title_text="%", rangemode="tozero")
    return fig


def fig_hiring(h: dict) -> go.Figure:
    q = h["quartiles"]
    labels = ["najpočasneje", "2. četrtina", "3. četrtina", "najhitreje"]
    colors = [wt.ROLE["context"]] * (len(q) - 1) + [wt.ROLE["loss"]]
    fig = go.Figure(go.Bar(x=labels[:len(q)], y=100 * q["rate"], marker_color=colors, text=[_fmt(100 * v, 0) + " %" for v in q["rate"]],
                           textposition="outside", customdata=np.c_[q["laid_off"], q["companies"]],
                           hovertemplate="%{x}: %{y:.0f} %<br>%{customdata[0]} od %{customdata[1]} podjetij<extra></extra>"))
    _layout(fig, height=460)
    wt.title(fig, "Kdor je v pandemiji najhitreje zaposloval, je kasneje najpogosteje odpuščal",
             "delež podjetij z napovedjo odpuščanj 2022-2023, po rasti števila zaposlenih 2019-2021 (četrtine podjetij)")
    fig.update_xaxes(title_text="kako hitro je podjetje zaposlovalo 2019-2021")
    fig.update_yaxes(title_text="%", rangemode="tozero")
    return fig


# ---------------------------------------------------------------------------------------- chapter 4
def fig_c2(c2: dict) -> go.Figure:
    p = c2["primary"]
    vals = [100 * np.expm1(p["median_not"]), 100 * np.expm1(p["median_announced"])]
    # One case = one company in one year (a company with reports for 2024 and 2025 counts twice), hence "primerov", not "podjetij".
    names = [f"brez napovedi<br>({p['n_not']} primerov)", f"z napovedjo odpuščanj<br>({p['n_announced']} primerov)"]
    fig = go.Figure(go.Bar(x=names, y=vals, marker_color=[wt.ROLE["context"], wt.ROLE["loss"]],
                           text=[("+" if v > 0 else "") + _fmt(v, 1) + " %" for v in vals], textposition="outside",
                           hovertemplate="%{x}<br>mediana spremembe: %{y:.1f} %<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=PALETTE["ink"], width=1))
    _layout(fig, height=460)
    wt.title(fig, "Kdor je napovedal odpuščanja, je imel konec leta res manj zaposlenih",
             f"mediana spremembe zaposlenih v letu (10-K); primer = eno podjetje v enem letu, {p['n_rows']} primerov iz {p['n_companies']} podjetij")
    lo = min(vals)
    fig.update_yaxes(title_text="sprememba zaposlenih (%)", range=[min(-6, lo * 1.5), max(3, max(vals) * 2.5)])
    return fig


def fig_e(e: dict) -> go.Figure:
    p = e["primary"]
    fig = go.Figure(go.Bar(y=["če bi bil datum naključen", "v resnici"], x=[p["expected"], p["observed"]], orientation="h",
                           marker_color=[wt.ROLE["context"], wt.ROLE["main"]], text=[_fmt(p["expected"]), _fmt(p["observed"])],
                           textposition="outside", hovertemplate="%{y}: %{x:.0f} napovedi<extra></extra>"))
    _layout(fig, height=380)
    wt.title(fig, f"Odpuščanja napovedo ob poročilu o poslovanju {_fmt(p['ratio'], 1)}-krat pogosteje kot po naključju",
             f"od {p['n']} napovedi: koliko jih je največ 3 delovne dni pred ali po četrtletnem poročilu podjetja")
    fig.update_xaxes(title_text="število napovedi", range=[0, p["observed"] * 1.25])
    fig.update_layout(margin=dict(l=220))
    return fig


# ---------------------------------------------------------------------------------------- chapter 6 (hypothesis H; the screen is Stream B's)
def slovenia_series(raw: Path | None = None, start: int = 2015) -> dict:
    """Register (SURS 0700921S): monthly share of persons in employment in J62 + J63. Survey (Eurostat isoc_sks_itspt, PC_EMP): yearly
    share of ICT specialists. Both as an index, mean of 2021 = 100, so the two different measures can share one axis."""
    from analysis import hypotheses3_a as h3
    raw = raw or ROOT / "data" / "raw"
    reg = h3.share_series(pd.read_csv(raw / "surs_0700921S.csv", parse_dates=["month"]))["s"]
    reg = reg[reg.index.year >= start]
    eu = pd.read_csv(raw / "eurostat_isoc_sks_itspt.csv")
    sv = eu[(eu["geo"] == "SI") & (eu["unit"] == "PC_EMP") & (eu["time"] >= start)].set_index("time")["value"].astype(float)
    return {"register": 100 * reg / reg[reg.index.year == 2021].mean(), "survey": 100 * sv / sv.loc[2021],
            "register_level": reg, "survey_level": sv}


def survey_by_industry(raw: Path | None = None, years=(2021, 2023, 2024)) -> dict:
    """Check made AFTER H's registration (2026-12-10), not part of its test: the survey (Eurostat lfsa_egan22d, Labour Force Survey) also counts
    people by the industry of the firm they work in, the register's own definition (J62 + J63, everyone in IT firms whatever their job).
    Returns {year: (survey persons, survey share %, register persons, register share %)}; survey persons rounded to hundreds (as published,
    in thousands with one decimal). Eurostat flags 2021 as a break in series and J63 as unreliable (small sample) in every year."""
    from analysis import hypotheses3_a as h3
    raw = raw or ROOT / "data" / "raw"
    eu = pd.read_csv(raw / "eurostat_lfsa_egan22d.csv")
    eu = eu[(eu["geo"] == "SI") & (eu["nace_r2"].isin(["J62", "J63", "TOTAL"]))].pivot_table(index="time", columns="nace_r2", values="value")
    sh = h3.share_series(pd.read_csv(raw / "surs_0700921S.csv", parse_dates=["month"]))
    out = {}
    for y in years:
        it = float(eu.loc[y, "J62"] + eu.loc[y, "J63"])
        reg = sh[sh.index.year == y]
        out[y] = (round(it * 1000), round(100 * it / float(eu.loc[y, "TOTAL"]), 2), round(float(reg["it"].mean())), round(float(reg["s"].mean()), 2))
    return out


def fig_register(d: dict) -> go.Figure:
    r, sv = d["register"], d["survey"]
    sx = [f"{y}-07-01" for y in sv.index]
    fig = go.Figure([
        go.Scatter(x=sx, y=sv.values, name="anketa (strokovnjaki IKT)", mode="lines+markers", line=dict(color=wt.ROLE["contrast"], width=3),
                   marker=dict(size=9), customdata=d["survey_level"].values,
                   hovertemplate="%{x|%Y}: indeks %{y:.0f} (delež %{customdata:.1f} %)<extra>anketa</extra>"),
        go.Scatter(x=_days(r.index), y=r.values, name="register (zaposleni v IT podjetjih)", mode="lines", line=dict(color=wt.ROLE["main"], width=4),
                   customdata=d["register_level"].values,
                   hovertemplate="%{x|%m/%Y}: indeks %{y:.0f} (delež %{customdata:.2f} %)<extra>register</extra>")])
    fig.add_hline(y=100, line=dict(color=PALETTE["ink"], width=1, dash="dot"))
    _layout(fig)
    r23 = r[r.index.year == 2023].mean()
    wt.title(fig, f"Po registru je delež IT v Sloveniji 2021-2023 zrasel za {_fmt(r23 - 100)} %, po anketi padel za {_fmt(100 - sv.loc[2023])} %",
             "delež zaposlenih v IT, indeks (povprečje 2021 = 100); register šteje vse zaposlene, anketa le vzorec")
    wt.direct_labels(fig, fmt=lambda name, y: "anketa" if name.startswith("anketa") else "register")
    fig.update_yaxes(title_text="indeks (2021 = 100)")
    return fig



# ---------------------------------------------------------------------------------------- chapter 4, deep dive E
E_SPAN = 15          # business days shown either side of the nearest earnings release


def _bday_offset(day, releases) -> int:
    """Signed business days from the nearest release to `day` (0 = release day, +1 = next business day); an announcement exactly between two releases counts as after the earlier one (positive)."""
    o = [int(np.busday_count(r, day)) if day >= r else -int(np.busday_count(day, r)) for r in releases]
    return min(o, key=lambda x: (abs(x), -x))


def e_timing(span: int = E_SPAN) -> dict:
    """E's sample (as registered: analysis.hypotheses2_a.event_table) by business day relative to the nearest earnings release.
    observed[k] = announcements k business days from a release; expected[k] = the same count if each announcement fell on a random business
    day of its own year (exact: share of that year's business days at offset k, summed over announcements). Also the steps from the
    whole tracker to the test sample. Only counts leave this function."""
    from analysis import causes as cs
    from analysis import hypotheses2_a as h2
    d = cs.load_inputs()
    ev, matches = d["events"], d["matches"]
    ann = h2.announcements(ev, matches)
    period = ann[(ann["date"] >= pd.Timestamp(h2.E_START)) & (ann["date"] <= pd.Timestamp(h2.E_END))]
    rel = h2.load_releases(sorted(ann["cik"].unique()))
    t = h2.event_table(ann, rel)
    obs, exp = np.zeros(2 * span + 1), np.zeros(2 * span + 1)
    for e in t.itertuples(index=False):
        rels = [h2._bday(r) for r in rel[e.cik] if int(r[:4]) in (e.year - 1, e.year, e.year + 1)]
        k = _bday_offset(np.datetime64(e.date.date()), rels)
        if abs(k) <= span:
            obs[k + span] += 1
        days = np.arange(np.datetime64(f"{e.year}-01-01"), np.datetime64(f"{e.year + 1}-01-01"))
        days = days[np.is_busday(days)]
        ks = np.array([_bday_offset(x, rels) for x in days])
        inside = np.abs(ks) <= span
        exp += np.bincount(ks[inside] + span, minlength=2 * span + 1) / len(days)
    funnel = {"rows": len(ev), "matched_rows": int(ev["company"].isin(matches["layoffs_company"].dropna()).sum()),
              "unique": len(ann), "period": len(period), "usable": len(t), "near": int(t["near"].sum()), "expected_near": float(t["p"].sum())}
    return {"offsets": list(range(-span, span + 1)), "observed": obs.tolist(), "expected": exp.tolist(), "funnel": funnel}


def fig_heartbeat(et: dict) -> go.Figure:
    k, obs, exp = et["offsets"], np.array(et["observed"]), np.array(et["expected"])
    peak = int(np.argmax(obs))
    colors = [wt.ROLE["main"] if -3 <= x <= 3 else wt.ROLE["muted"] for x in k]
    fig = go.Figure([
        go.Bar(x=k, y=obs, name="napovedi", marker_color=colors, hovertemplate="%{x:+d} delovnih dni: %{y:.0f} napovedi<extra></extra>"),
        go.Scatter(x=k, y=exp, name="če bi bil dan naključen", mode="lines", line=dict(color=wt.ROLE["contrast"], width=3, dash="dash"),
                   hovertemplate="%{x:+d}: pričakovano %{y:.1f}<extra>naključni dan</extra>")])
    fig.add_vrect(x0=-3.5, x1=3.5, fillcolor=PALETTE["light_grey"], opacity=0.35, line_width=0, layer="below")
    _layout(fig, height=480)
    ratio = obs[peak] / exp[peak]
    wt.title(fig, f"Na dan poročila o poslovanju {_fmt(ratio, 0)}-krat več napovedi odpuščanj, kot bi jih bilo po naključju",
             f"{_fmt(et['funnel']['usable'])} napovedi po delovnih dneh od najbližjega četrtletnega poročila; sivo polje = okno testa (±3 dni)")
    wt.callout(fig, k[peak], obs[peak], f"{_fmt(obs[peak])} napovedi na dan poročila<br>(po naključju okoli {_fmt(exp[peak])})", ax=150, ay=10)
    fig.update_xaxes(title_text="delovni dnevi od najbližjega poročila (0 = dan poročila, +1 = dan po njem)", dtick=3, zeroline=False)
    fig.update_yaxes(title_text="število napovedi")
    fig.update_layout(showlegend=True, bargap=0.15)
    return fig


def fig_funnel(et: dict) -> go.Figure:
    """From the whole tracker to the announcements near a report: each step of the registered sample rules, as a funnel."""
    f = et["funnel"]
    steps = [("vse napovedi na seznamu", f["rows"]), ("podjetje je na ameriški borzi", f["matched_rows"]),
             ("ena napoved na podjetje in dan", f["unique"]), ("od 11. 3. 2020 do 30. 6. 2026", f["period"]),
             ("znan koledar poročil (vsaj 3 v letu)", f["usable"]), ("<b>±3 delovne dni od poročila</b>", f["near"])]
    colors = [wt.ROLE["context"]] * 4 + [wt.ROLE["main"], wt.ROLE["contrast"]]
    fig = go.Figure(go.Funnel(y=[n for n, _ in steps], x=[v for _, v in steps], marker=dict(color=colors),
                              texttemplate="%{value:,.0f}", textposition="auto", textfont=dict(size=16), cliponaxis=False,
                              connector=dict(line=dict(color=PALETTE["light_grey"], width=1)),
                              hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
    _layout(fig, height=480)
    wt.title(fig, f"Od {_fmt(f['rows'])} napovedi do {_fmt(f['usable'])} v vzorcu; ob poročilih {_fmt(f['near'])}, po naključju bi jih bilo {_fmt(f['expected_near'])}",
             "vsak korak je pravilo, zapisano pred testom")
    fig.update_layout(margin=dict(l=300), showlegend=False)
    return fig


# ---------------------------------------------------------------------------------------- chapter 6b, deep dive H
def h_calibration(phis=(0.3, 0.6, 0.9), sd: float = 0.03) -> dict:
    """The check made before H was registered (simulated data only): how often each test finds a change that is not there,
    24 monthly values with AR(1) noise. Same calls as in the registration (docs/hypotheses/round3/H.md)."""
    from analysis import hypotheses3_a as h3
    return {"phi": list(phis),
            "newey_west": [float((h3.simulate(f, sd, 0.0, 500, 3, test="nw") < 0.05).mean()) for f in phis],
            "simulated_null": [float((h3.simulate(f, sd, 0.0, 1000, 3) < 0.05).mean()) for f in phis]}


def fig_calibration(c: dict) -> go.Figure:
    x = [f"šibko<br>(phi = {_fmt(f, 1)})" if f < 0.5 else (f"srednje<br>(phi = {_fmt(f, 1)})" if f < 0.8 else f"močno<br>(phi = {_fmt(f, 1)})")
         for f in c["phi"]]
    nw, sim = [100 * v for v in c["newey_west"]], [100 * v for v in c["simulated_null"]]
    fig = go.Figure([
        go.Bar(x=x, y=nw, name="običajni test (Newey-West)", marker_color=wt.ROLE["loss"], text=[_fmt(v, 0) + " %" for v in nw],
               textposition="outside", hovertemplate="%{x}: %{y:.1f} %<extra>običajni test</extra>"),
        go.Bar(x=x, y=sim, name="naš test (simulirano nihanje)", marker_color=wt.ROLE["main"], text=[_fmt(v, 0) + " %" for v in sim],
               textposition="outside", hovertemplate="%{x}: %{y:.1f} %<extra>naš test</extra>")])
    fig.add_hline(y=5, line=dict(color=PALETTE["ink"], width=1.5, dash="dot"))
    fig.add_annotation(x=1.0, xref="paper", y=5, text="dovoljeno:<br>5 %", showarrow=False, xanchor="left", xshift=6, align="left",
                       font=dict(color=PALETTE["ink"]))
    _layout(fig, height=460)
    fig.update_layout(barmode="group", legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom"))
    wt.title(fig, f"Načrtovani test bi »našel« spremembo, ki je ni, v do {_fmt(max(nw), 0)} % primerov; zato smo ga zamenjali",
             "izmišljeni mesečni podatki brez spremembe (24 mesecev); skupine: kako močno je mesec podoben prejšnjemu")
    fig.update_yaxes(title_text="zmotno najdena sprememba (%)", rangemode="tozero", range=[0, max(nw) * 1.2])
    fig.update_layout(margin=dict(r=100))
    return fig

# ---------------------------------------------------------------------------------------- chapter 7
# Every hypothesis in plain words: the question and what we expected (both streams; the table fills in as results arrive).
HYPOTHESES = {
    1: [("C", "Imajo podjetja z napovedjo odpuščanj 2021-2023 večji padec zaposlenih?"),
        ("D", "Borza ponovljene napovedi odpuščanj kaznuje bolj kot prve?"),
        ("A", "Slovenija: je delež strokovnjakov IKT 2021-2024 zrasel bolj kot v EU?"),
        ("B", "Je po zvišanju obrestne mere San Francisco izgubil proti Austinu?")],
    2: [("C2", "Se napoved odpuščanj 2024-2025 pokaže v številu zaposlenih?"),
        ("E", "Podjetja odpuščanja napovedo ob četrtletnih poročilih?"),
        ("A2", "Je delež IKT 2021-2024 zrasel za manj točk v državah z višjim izhodiščem?"),
        ("F", "Je bila rast IT 2019-2024 na vzhodni obali drugačna kot na zahodni?")],
    3: [("G", "So prosta delovna mesta v IT v državah EU sledila lastni obrestni meri?"),
        ("H", "Je delež IT v Sloveniji po registru 2021-2023 zrasel (anketa: padec)?")],
}


def hypothesis_table(results: dict) -> pd.DataFrame:
    """One row per hypothesis: round, question, Holm p within its round, answer. A round with missing results uses the bound
    m x p (m = 4, the full family), which is never smaller than Holm's, so an answer of "da" cannot change when the rest arrive."""
    from analysis.hypotheses import holm
    rows = []
    for rnd, items in HYPOTHESES.items():
        have = {k: results[k]["primary"]["p"] for k, _ in items if k in results and results[k]["primary"].get("p") is not None}
        complete = len(have) == len(items)
        h = holm(have).set_index("hypothesis")["p_holm"] if complete and have else None
        for k, q in items:
            if k not in have:
                rows.append({"krog": rnd, "oznaka": k, "vprasanje": q, "p_holm": np.nan, "odgovor": "še računamo"})
                continue
            p = have[k]
            ph = float(h.loc[k]) if h is not None else min(1.0, len(items) * p)
            sign = results[k]["primary"].get("predicted_sign")
            if ph < ALPHA and sign is not False:
                ans = "da"
            elif ph < ALPHA:
                ans = "ne, učinek je v nasprotni smeri"
            else:
                ans = "ne moremo trditi"
            rows.append({"krog": rnd, "oznaka": k, "vprasanje": q, "p_holm": ph, "odgovor": ans})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------- all
def build_web_figures(data: dict | None = None) -> dict[str, go.Figure]:
    """Every Stream A figure used on the site, by name."""
    from analysis import causes as cs
    data = data or prepare_web_data()
    res = data["results"]
    hc = data.get("headcount") or {}
    from analysis import web_decisions_a
    dm = web_decisions_a.build()            # milestone 5 (decision models), from the committed results file
    return {"1w_oglasi": fig_postings(data["indeed"]), "1w_ljudje": fig_people(data["quarterly"]),
            "2w_obresti": fig_rate_and_layoffs(data["macro"], data["monthly"], cs.FED_HIKE, cs.CHATGPT),
            "2w_pred_po": fig_before_after(data["studies"]), "3w_velikost": fig_size(size_deciles(data["panel"])),
            **({"3w_rast": fig_hiring(hc)} if "quartiles" in hc else {}),
            **({"4w_zaposleni": fig_c2(res["C2"])} if "C2" in res else {}),
            **({"4w_porocila": fig_e(res["E"])} if "E" in res else {}),
            **({"6w_register": fig_register(data["slovenia"])} if data.get("slovenia") else {}),
            **({"4w_srcni_utrip": fig_heartbeat(data["e_timing"]), "4w_lijak": fig_funnel(data["e_timing"])} if data.get("e_timing") else {}),
            **({"6bw_kalibracija": fig_calibration(data["h_calibration"])} if data.get("h_calibration") else {}),
            **({"6cw_utezi": dm["6cw_utezi"], "6cw_razvrstitev": dm["6cw_razvrstitev"], "6cw_maut_dex": dm["6cw_maut_dex"]} if dm else {})}


def facts(data: dict) -> dict:
    """The numbers the chapter text quotes, for checking the text after a re-run."""
    ind, q, ch = data["indeed"]["software"].dropna(), data["quarterly"], data["challenger"].set_index("period")
    dec = size_deciles(data["panel"])
    f = {"postings_peak": (str(ind.idxmax().date()), round(ind.max())), "postings_last": (str(ind.index[-1].date()), round(ind.iloc[-1])),
         "people_peak": q.loc[q["people"].idxmax(), ["quarter", "people"]].tolist(), "people_total": float(q["people"].sum()),
         "challenger_2023": (ch.loc["2023", "challenger"], ch.loc["2023", "tracker_us"]),
         "studies": {k: (round(v["before_mean"], 1), round(v["after_mean"], 1), round(v["ratio"], 1), round(v["rank_share"], 3))
                     for k, v in data["studies"].items()},
         "jolts": {k: (round(v["information"]["before"], 2), round(v["information"]["after"], 2)) for k, v in data["jolts"].items()},
         "size": (round(dec["share"].iloc[0], 3), round(dec["share"].iloc[-1], 3))}
    if data.get("headcount") and "quartiles" in data["headcount"]:
        f["hiring_quartiles"] = [round(r, 3) for r in data["headcount"]["quartiles"]["rate"]]
    if data.get("e_timing"):
        et = data["e_timing"]
        f["e_day0"] = (et["observed"][E_SPAN], round(et["expected"][E_SPAN], 1))
        f["e_day1"] = (et["observed"][E_SPAN + 1], round(et["expected"][E_SPAN + 1], 1))
        f["e_funnel"] = et["funnel"]
    if data.get("h_calibration"):
        f["h_calibration"] = data["h_calibration"]
    if (ROOT / "data" / "raw" / "eurostat_lfsa_egan22d.csv").exists() and (ROOT / "data" / "raw" / "surs_0700921S.csv").exists():
        f["h_survey_by_industry"] = survey_by_industry()     # after registration: survey vs register on the same definition
    f["hypotheses"] = hypothesis_table(data["results"])[["oznaka", "p_holm", "odgovor"]].round(4).values.tolist()
    return f


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    OUT.mkdir(parents=True, exist_ok=True)
    data = prepare_web_data()
    figs = build_web_figures(data)
    for old in OUT.glob("*.json"):
        if old.stem not in figs:
            log.info("not built any more, left in place (delete by hand if unused): %s", old.name)
    for name, fig in figs.items():
        (OUT / f"{name}.json").write_text(fig.to_json(), encoding="utf-8")
        log.info("wrote %s", OUT / f"{name}.json")
    log.info("numbers quoted in the chapters:\n%s", json.dumps(facts(data), indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
