"""Candidate charts for the presentation, shown on a separate preview page before anyone decides to use them.

    python -m analysis.web_preview_a        # -> web/build/predogled.html (git-ignored; open it in a browser)

Nothing here is on the site: the figures have no FIGURE_SOURCES rows yet and no chapter uses them. If one is adopted, move its function to
analysis/web_figures_a.py, add it to build_web_figures and give it a FIGURE_SOURCES row (the tests then check it like every other figure).
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats

from analysis import web_theme as wt
from analysis.viz_theme import PALETTE
from analysis.web_figures_a import _fmt, _layout, hypothesis_table, indeed_monthly, load_results

log = logging.getLogger("covid_it_data")
ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------------------- 1. the whole story in one loop
def loop_data() -> pd.DataFrame:
    """Per complete quarter: mean Indeed index for software development (US, Feb 2020 = 100) and people in US layoff announcements."""
    from analysis import causes as cs
    ind = indeed_monthly()["software"].dropna()
    q_ind = ind.groupby(ind.index.to_period("Q")).agg(["mean", "count"])
    q_ind = q_ind[q_ind["count"] == 3]["mean"]
    q = cs.quarterly_layoffs(cs.load_inputs()["events"])
    q["period"] = pd.PeriodIndex(q["quarter"], freq="Q")
    d = q.set_index("period")[["people"]].join(q_ind.rename("ads"), how="inner").reset_index()
    d["label"] = d["period"].astype(str)
    return d


def fig_loop(d: pd.DataFrame) -> go.Figure:
    """Connected scatter: ads (x) against layoffs (y), one point per quarter, joined in time order."""
    years = d["period"].dt.year
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["ads"], y=d["people"], mode="lines", line=dict(color=PALETTE["light_grey"], width=3), hoverinfo="skip",
                             showlegend=False))
    palette = {2020: "#9ecae1", 2021: "#6baed6", 2022: "#E45756", 2023: "#b2182b", 2024: "#9A9A9A", 2025: "#7a7a7a", 2026: "#4d4d4d"}
    for y, g in d.groupby(years):
        fig.add_trace(go.Scatter(x=g["ads"], y=g["people"], mode="markers", name=str(y),
                                 marker=dict(size=13, color=palette.get(y, PALETTE["grey"]), line=dict(color="white", width=1.5)),
                                 customdata=g["label"], hovertemplate="%{customdata}<br>oglasi: %{x:.0f}<br>odpuščeni: %{y:,.0f}<extra></extra>"))
    notes = {"2021Q4": ("val zaposlovanja:<br>oglasov vedno več", -110, -40), "2022Q1": ("vrh oglasov", 40, -40),
             "2023Q1": ("vrh odpuščanj:<br>124.000 ljudi", 90, 10), "2026Q3": ("danes: malo oglasov,<br>odpuščanja ostajajo", 70, -60)}
    for lab, (text, ax, ay) in notes.items():
        r = d[d["label"] == lab]
        if len(r):
            wt.callout(fig, float(r["ads"].iloc[0]), float(r["people"].iloc[0]), text, ax=ax, ay=ay)
    _layout(fig, height=520)
    wt.title(fig, "Najprej so podjetja iskala ljudi kot še nikoli, nato so jih odpuščala",
             "vsaka pika je eno četrtletje 2020-2026; vodoravno oglasi za programerje, navpično odpuščeni v ZDA")
    fig.update_xaxes(title_text="oglasi za programerje (indeks)", rangemode="tozero")
    fig.update_yaxes(title_text="ljudje v napovedih odpuščanj na četrtletje", tickformat=",.0f", rangemode="tozero")
    fig.update_layout(legend=dict(orientation="h", y=-0.2, x=0, title_text="leto: "))
    return fig


# ---------------------------------------------------------------------------------------- 2. out of every 100 companies
def waffle_data() -> pd.DataFrame:
    """The four hiring-speed quarters of chapter 3's chart (analysis.comparisons.headcount_overhiring)."""
    from analysis import causes as cs
    from analysis import comparisons as cp
    from analysis.compare_viz import load_headcount
    d = cs.load_inputs()
    boom = cs.run_h3(d["fin"], d["revenue"], d["universe"], d["matches"], d["events"])["used"]
    return cp.headcount_overhiring(load_headcount(), boom, n_boot=20)["quartiles"]


def fig_waffle(q: pd.DataFrame) -> go.Figure:
    """Four 10 x 10 grids of dots; red dots = companies per 100 that later announced layoffs."""
    labels = ["zaposlovala najpočasneje", "2. četrtina", "3. četrtina", "zaposlovala najhitreje"]
    xs, ys, cols, texts = [], [], [], []
    gap = 12.5
    for j, r in enumerate(q.itertuples()):
        red = int(round(100 * r.rate))
        for k in range(100):
            row, col = divmod(k, 10)
            xs.append(j * gap + col)
            ys.append(9 - row)
            cols.append(wt.ROLE["loss"] if k < red else PALETTE["light_grey"])
            texts.append(f"{labels[j]}: {red} od 100 ({r.laid_off} od {r.companies} podjetij)")
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=13, color=cols, symbol="circle"), text=texts,
                               hovertemplate="%{text}<extra></extra>", showlegend=False))
    for j, r in enumerate(q.itertuples()):
        fig.add_annotation(x=j * gap + 4.5, y=-1.4, text=f"<b>{int(round(100 * r.rate))} od 100</b><br>{labels[j]}", showarrow=False,
                           yanchor="top", font=dict(size=15, color=wt.ROLE["loss"] if j == len(q) - 1 else PALETTE["ink"]))
    _layout(fig, height=500)
    lo, hi = int(round(100 * q["rate"].iloc[0])), int(round(100 * q["rate"].iloc[-1]))
    wt.title(fig, f"Od 100 podjetij, ki so najhitreje zaposlovala, jih je pozneje odpuščalo {hi}; od najpočasnejših {lo}",
             "podjetja v štirih enako velikih skupinah po rasti števila zaposlenih 2019-2021; rdeča pika = napoved odpuščanj 2022-2023")
    fig.update_xaxes(visible=False, range=[-1.5, 3 * gap + 10.5])
    fig.update_yaxes(visible=False, range=[-4.2, 10], scaleanchor="x", scaleratio=1)
    return fig


# ---------------------------------------------------------------------------------------- 3. the evidence ruler
SIM_FLOOR = {"E", "H"}       # p at the simulation floor: the true evidence is at least this strong


def ruler_data() -> pd.DataFrame:
    """Each hypothesis as a signed z: Phi^-1(1 - p_holm / 2), positive in the predicted direction, negative against it."""
    res = load_results()
    t = hypothesis_table(res)
    t = t[t["odgovor"] != "še računamo"].copy()
    sign = np.array([1 if res[k]["primary"].get("predicted_sign") is not False else -1 for k in t["oznaka"]])
    t["z"] = sign * stats.norm.isf(np.clip(t["p_holm"].to_numpy(float), 1e-12, 1) / 2)
    return t


def fig_ruler(t: pd.DataFrame) -> go.Figure:
    zc = float(stats.norm.isf(0.05 / 2))
    order = t.sort_values(["krog", "z"], ascending=[False, True]).reset_index(drop=True)
    names = {"C": "C: napovedi in zaposleni 2021-23", "D": "D: borza in ponovljene napovedi", "A": "A: Slovenija raste hitreje",
             "B": "B: San Francisco proti Austinu", "C2": "C2: napovedi in zaposleni 2024-25", "E": "E: napovedi ob poročilih",
             "A2": "A2: dohitevanje v EU", "F": "F: vzhodna proti zahodni obali", "H": "H: Slovenija, register", "G": "G: lastna centralna banka"}
    y = [f"{names.get(k, k)} <span style='color:{PALETTE['grey']}'>({r}. krog)</span>" for k, r in zip(order["oznaka"], order["krog"])]
    yes = order["odgovor"] == "da"
    fig = go.Figure()
    fig.add_vrect(x0=zc, x1=4.5, fillcolor="rgba(76,120,168,0.10)", line_width=0, layer="below")
    fig.add_vline(x=0, line=dict(color=PALETTE["ink"], width=1))
    fig.add_vline(x=zc, line=dict(color=wt.ROLE["main"], width=2, dash="dash"))
    for i, (z, k) in enumerate(zip(order["z"], order["oznaka"])):
        fig.add_shape(type="line", x0=0, x1=z, y0=i, y1=i, line=dict(color=wt.ROLE["main"] if yes[i] else PALETTE["light_grey"], width=3))
    fig.add_trace(go.Scatter(x=order["z"], y=list(range(len(order))), mode="markers+text",
                             marker=dict(size=16, color=[wt.ROLE["main"] if v else (wt.ROLE["loss"] if z < 0 else PALETTE["grey"])
                                                         for v, z in zip(yes, order["z"])], line=dict(color="white", width=1.5)),
                             text=["da" if v else "" for v in yes],
                             textposition="middle right", textfont=dict(color=wt.ROLE["main"], size=15),
                             customdata=np.c_[order["p_holm"]], hovertemplate="p po popravku: %{customdata[0]:.3f}<extra></extra>", showlegend=False))
    fig.add_annotation(x=zc, y=len(order) - 0.4, text="meja za »da«", showarrow=False, xanchor="left", xshift=6, font=dict(color=wt.ROLE["main"]))
    fig.add_annotation(x=-2.2, y=-1.1, text="← podatki kažejo v nasprotno smer", showarrow=False, xanchor="left", font=dict(color=PALETTE["grey"]))
    fig.add_annotation(x=4.4, y=-1.1, text="podatki podpirajo napoved →", showarrow=False, xanchor="right", font=dict(color=PALETTE["grey"]))
    _layout(fig, height=540)
    wt.title(fig, f"Tri od {len(order)} napovedi so prestale test; ostale so blizu nič ali celo v nasprotni smeri",
             "kako močno podatki podpirajo vsako vnaprej zapisano napoved (po popravku za več testov); 0 = nič dokaza")
    fig.update_xaxes(range=[-2.3, 4.5], zeroline=False, tickvals=[-2, -1, 0, 1, 2, 3, 4], title_text="moč dokaza (z-vrednost)")
    fig.update_yaxes(tickvals=list(range(len(order))), ticktext=y, range=[-1.6, len(order) - 0.2], showgrid=False, zeroline=False)
    return fig


# ---------------------------------------------------------------------------------------- the page
def build_preview() -> Path:
    from analysis import web_build as wb
    figs = {"p_zanka": fig_loop(loop_data()), "p_mreza": fig_waffle(waffle_data()), "p_ravnilo": fig_ruler(ruler_data())}
    intro = ("<div class='screen title-screen'><h1>Predogled: trije novi grafi</h1><p class='subtitle'>Niso v predstavitvi. Vsak bi "
             "nadomestil obstoječi graf, zato se čas ne podaljša.</p></div>")
    blurbs = {"p_zanka": ("1. poglavje (ali 8.): vsa zgodba v enem grafu", "Nadomesti grafa <code>1w_oglasi</code> in <code>1w_ljudje</code>."),
              "p_mreza": ("3. poglavje: od vsakih 100 podjetij", "Nadomesti graf <code>3w_rast</code> (iste številke)."),
              "p_ravnilo": ("7. poglavje: ravnilo dokazov", "Nadomesti tabelo <code>7w_hipoteze</code>; tabela gre na stran Za radovedne.")}
    screens = [intro]
    for name in figs:
        h, sub = blurbs[name]
        screens.append(f"<div class='screen'><h2>{h}</h2><p>{sub}</p><div class='figure'><div class='plot' data-figure='{name}'></div></div></div>")
    out = ROOT / "web" / "build" / "predogled.html"
    return wb._write(out, wb._document("Predogled grafov", [], [f"<section class='chapter'>{''.join(screens)}</section>"], figs, ROOT / "web"))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    log.info("wrote %s", build_preview())


if __name__ == "__main__":
    main()
