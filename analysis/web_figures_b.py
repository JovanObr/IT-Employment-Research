"""Stream B's figures for the presentation website (web/CONTRACT.md), chapters 5 and 6. Writes web/figures/b/<name>.json.

    python -m analysis.web_figures_b

Reads only committed files, so it runs without the raw data:
  data/processed/hn_flags_monthly.csv       (python -m analysis.hn_text flags)          remote and AI shares of Hacker News posts
  data/processed/indeed_remote_monthly.csv  (python -m analysis.compare_text_geo aggregates)  Indeed remote/hybrid share, software postings
  data/processed/metro_map_data.csv         (python -m analysis.geo mapdata)            IT jobs 2019 and 2024 by metro (growth, shares)
  reports/hypotheses2_b_results.json        (python -m analysis.hypotheses2_b)         A2, F and the Slovenia check B1
  reports/hypotheses3_b_results.json        (python -m analysis.hypotheses3_b)         G (figure 2w_drzave, chapter 2, text by Stream A)

One message per chart: the title is the conclusion, at most two coloured series (analysis.web_theme roles), everything else grey.
The numbers in the chapter text (web/chapters/05, 06) come from `facts()`, printed by `main`. Only aggregates reach the JSON files.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from analysis import web_theme as wt
from analysis.geo import US48_OUTLINE
from analysis.viz_theme import PALETTE, base_layout, sl_num

log = logging.getLogger("covid_it_data")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "figures" / "b"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
ROLE = wt.ROLE

# Muro & You (2022, Brookings) groups, as in notebook 09 (analysis/compare_text_geo.py STUDY_METROS)
SUPERSTARS = {"12420": "Austin", "14460": "Boston", "42660": "Seattle", "41860": "San Francisco", "41940": "San Jose",
              "35620": "New York", "47900": "Washington", "31080": "Los Angeles"}
RISING = {"12060": "Atlanta", "19100": "Dallas", "19740": "Denver", "33100": "Miami", "36740": "Orlando", "41740": "San Diego",
          "28140": "Kansas City", "41180": "St. Louis", "41620": "Salt Lake City"}


MONTHS_SL = ("januar", "februar", "marec", "april", "maj", "junij", "julij", "avgust", "september", "oktober", "november", "december")


def _pct(x: float, d: int = 0) -> str:
    return f"{sl_num(x, d)} %"


def _spct(x: float, d: int = 0) -> str:
    """Signed percent with a real minus sign: +33 %, −2 %."""
    return ("+" if x > 0 else "−" if x < 0 else "") + _pct(abs(x), d)


def _partial(last_month: str) -> str:
    """'2026-10' -> 'leto 2026: januar do oktober' (the last year is not complete)."""
    y, m = last_month[:4], int(last_month[5:7])
    return f"leto {y}: januar do {MONTHS_SL[m - 1]}"


def _layout(fig: go.Figure, height: int = 480) -> go.Figure:
    fig.update_layout(**base_layout(None, height=height))
    return fig


# ---------------------------------------------------------------------------------------- data
def yearly_flags(flags: pd.DataFrame) -> pd.DataFrame:
    """Share of Hacker News posts with each flag per calendar year (posts weighted: sum of flagged posts / sum of posts)."""
    f = flags.assign(year=flags["month"].astype(str).str[:4].astype(int), k=flags["share"] * flags["n_posts"])
    y = f.groupby(["year", "flag"]).agg(k=("k", "sum"), n=("n_posts", "sum"), months=("month", "nunique")).reset_index()
    y["share"] = y["k"] / y["n"]
    return y.pivot(index="year", columns="flag", values="share").assign(months=y.groupby("year")["months"].max())


def yearly_indeed(indeed: pd.DataFrame, sector: str = "techsoftware") -> pd.Series:
    """Mean monthly share (%) of Indeed postings offering remote or hybrid work, per year."""
    i = indeed[indeed["sector"] == sector]
    return i.groupby(i["month"].astype(str).str[:4].astype(int))["remote_share_pct"].mean()


def study_metros(geo: pd.DataFrame) -> pd.DataFrame:
    """Growth 2019-2024 of the named superstar and rising-star metros; withheld ones kept with NaN (counted, not drawn)."""
    g = geo.assign(cbsa_code=geo["cbsa_code"].astype(str).str.zfill(5))
    g = g.assign(usable=g["usable"].astype(str).str.lower().isin(["true", "1"]))
    rows = [{"name": n, "group": grp, "growth": (float(r["it_growth_pct"].iloc[0]) if len(r) and r["usable"].iloc[0] else np.nan)}
            for grp, d in (("vzhajajoča", RISING), ("središče", SUPERSTARS)) for c, n in d.items() for r in [g[g["cbsa_code"] == c]]]
    return pd.DataFrame(rows)


def metro_shares(geo: pd.DataFrame) -> pd.DataFrame:
    """Each metro's share (%) of IT-services jobs in 2019 and 2024, among the metros usable in both years (QCEW withholds the rest).

    The denominator is the sum over those metros, not the US total: metros with withheld employment (Chicago, Houston, Atlanta, ...)
    are left out of both years alike. Columns: cbsa_code, name (first city of the metro name), s19, s24, lat, lon,
    diff (percentage points)."""
    g = geo.assign(cbsa_code=geo["cbsa_code"].astype(str).str.zfill(5))
    g = g[g["usable"].astype(str).str.lower().isin(["true", "1"])].dropna(subset=["emp_it_2019", "emp_it_2024"])
    name = g["metro_name"].astype(str).str.split(",").str[0].str.split("-").str[0]
    out = pd.DataFrame({"cbsa_code": g["cbsa_code"], "name": name,
                        "s19": 100 * g["emp_it_2019"] / g["emp_it_2019"].sum(), "s24": 100 * g["emp_it_2024"] / g["emp_it_2024"].sum(),
                        "lat": g["lat"] if "lat" in g else np.nan, "lon": g["lon"] if "lon" in g else np.nan})
    out["diff"] = out["s24"] - out["s19"]
    return out.sort_values("s19", ascending=False).reset_index(drop=True)


def _dodge(values: pd.Series, gap: float) -> pd.Series:
    """Label positions at least `gap` apart, keeping the order of the values (lowest stays where it is, the others move up)."""
    pos, last = {}, -np.inf
    for i in values.sort_values().index:
        pos[i] = max(float(values[i]), last + gap)
        last = pos[i]
    return pd.Series(pos)


def load_inputs() -> dict:
    flags = pd.read_csv(PROCESSED / "hn_flags_monthly.csv")
    indeed = pd.read_csv(PROCESSED / "indeed_remote_monthly.csv")
    geo = pd.read_csv(PROCESSED / "metro_map_data.csv", dtype={"cbsa_code": str})
    res = json.loads((REPORTS / "hypotheses2_b_results.json").read_text(encoding="utf-8"))
    g_path = REPORTS / "hypotheses3_b_results.json"
    if g_path.exists():
        res = {**res, "G": json.loads(g_path.read_text(encoding="utf-8"))["G"]}
    return {"flags": yearly_flags(flags), "indeed": yearly_indeed(indeed), "metros": study_metros(geo), "shares": metro_shares(geo),
            "results": res,
            "last_month": str(flags["month"].max())}


# ---------------------------------------------------------------------------------------- chapter 5
def fig_remote(fl: pd.DataFrame, indeed: pd.Series, last_month: str) -> go.Figure:
    s = fl["remote"] * 100
    peak = int(s.idxmax())
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.round(1), mode="lines+markers", name="Hacker News", line=dict(color=ROLE["main"], width=3),
                             hovertemplate="%{x}: %{y:.0f} % objav<extra>Hacker News</extra>"))
    fig.add_trace(go.Scatter(x=indeed.index, y=indeed.round(1), mode="lines+markers", name="Indeed, programerji",
                             line=dict(color=ROLE["contrast"], width=3),
                             hovertemplate="%{x}: %{y:.0f} % oglasov<extra>Indeed</extra>"))
    _layout(fig, 480)
    wt.direct_labels(fig)
    wt.callout(fig, peak, float(s[peak]), f"vrh {peak}: {_pct(s[peak])}", ax=70, ay=-5)
    wt.title(fig, f"Delo na daljavo je po vrhu {peak} upadlo, a ostaja precej pogostejše kot leta 2019",
             f"delež objav za delo, ki ponujajo delo na daljavo ({_partial(last_month)})")
    fig.update_layout(yaxis=dict(title="delež objav (%)", rangemode="tozero"),
                      xaxis=dict(title="", dtick=1, range=[s.index.min() - 0.5, s.index.max() + 0.5]))
    return fig


def fig_ai(fl: pd.DataFrame, last_month: str) -> go.Figure:
    s = fl["ai_ml"] * 100
    last = int(s.index.max())
    fig = go.Figure(go.Bar(x=s.index, y=s.round(1), marker_color=[ROLE["main"] if y >= 2023 else ROLE["context"] for y in s.index],
                           hovertemplate="%{x}: %{y:.0f} % objav<extra></extra>"))
    _layout(fig, 460)
    wt.callout(fig, 2022, float(s[2022]), "ChatGPT, november 2022", ax=-40, ay=-70)
    wt.title(fig, f"Umetno inteligenco danes omenja {'več kot polovica' if s[last] > 50 else _pct(s[last])} objav za delo "
                  f"({last}: {_pct(s[last])}, 2019: {_pct(s[2019])})",
             f"delež objav na Hacker News, ki omenjajo umetno inteligenco ali strojno učenje ({_partial(last_month)})")
    fig.update_layout(yaxis=dict(title="delež objav (%)", rangemode="tozero"), xaxis=dict(title="", dtick=1), showlegend=False)
    return fig


def fig_path(fl: pd.DataFrame, last_month: str) -> go.Figure:
    """One point per year: remote share (x) against AI share (y) of Hacker News posts, joined in time order.

    Grey up to 2022 (ChatGPT came out in November 2022), blue from 2022 on: the path first moves right (pandemic), then up and left."""
    d = pd.DataFrame({"remote": fl["remote"] * 100, "ai": fl["ai_ml"] * 100}).round(1)
    before, after = d.loc[:2022], d.loc[2022:]
    fig = go.Figure()
    # Years 2016-2018 sit almost on top of 2015 and 2019: label the ends of that cluster only (the hover still names every year).
    fig.add_trace(go.Scatter(x=before["remote"], y=before["ai"], mode="lines+markers+text",
                             text=["" if y in (2016, 2017, 2018) else str(y) for y in before.index], customdata=[str(y) for y in before.index],
                             textposition=["bottom left" if y == 2021 else "bottom center" for y in before.index],
                             line=dict(color=ROLE["context"], width=3), marker=dict(size=10),
                             hovertemplate="%{customdata}: daljava %{x:.0f} %, umetna inteligenca %{y:.0f} %<extra></extra>", name="do 2022"))
    fig.add_trace(go.Scatter(x=after["remote"], y=after["ai"], mode="lines+markers+text",
                             text=[""] + [str(y) for y in after.index[1:]], textposition="middle right",
                             line=dict(color=ROLE["main"], width=4), marker=dict(size=12),
                             hovertemplate="daljava %{x:.0f} %, umetna inteligenca %{y:.0f} %<extra></extra>", name="po ChatGPT"))
    _layout(fig, 520)
    if 2019 in d.index and 2020 in d.index:          # a plain label above the flat pandemic stretch, no arrow (nothing else sits there)
        fig.add_annotation(x=(float(d.at[2019, "remote"]) + float(d.at[2020, "remote"])) / 2, y=float(d.at[2019, "ai"]) + 6,
                           text="pandemija: pot gre v desno →", showarrow=False, font=dict(color=PALETTE["ink"]))
    if 2023 in d.index:                                # to the right of the blue path, where the chart is empty
        wt.callout(fig, float(d.at[2023, "remote"]), float(d.at[2023, "ai"]), "po ChatGPT:<br>pot gre navzgor", ax=70, ay=-55)
    wt.title(fig, "Najprej je prišlo delo na daljavo, nato umetna inteligenca",
             "vsaka pika je eno leto objav na Hacker News; " + _partial(last_month))
    fig.update_layout(showlegend=False, xaxis=dict(title="ponuja delo na daljavo (% objav)", range=[10, 95]),
                      yaxis=dict(title="omenja umetno inteligenco (% objav)", range=[0, max(65.0, float(d["ai"].max()) + 8)]))
    return fig


# ---------------------------------------------------------------------------------------- chapter 6
def fig_regions(m: pd.DataFrame) -> go.Figure:
    d = m.dropna(subset=["growth"]).sort_values("growth")
    color = {"vzhajajoča": ROLE["main"], "središče": ROLE["contrast"]}
    fig = go.Figure()
    for grp, label in (("vzhajajoča", "hitro rastoča mesta"), ("središče", "velika tehnološka središča")):
        s = d[d["group"] == grp]
        fig.add_trace(go.Bar(x=s["growth"].round(1), y=s["name"], orientation="h", name=label, marker_color=color[grp],
                             hovertemplate="%{y}: %{x:.0f} %<extra>" + label + "</extra>"))
    _layout(fig, 520)
    med = d.groupby("group")["growth"].median()
    wt.title(fig, f"Rasla so hitro rastoča mesta (srednje {_spct(med['vzhajajoča'])}), velika središča ne ({_spct(med['središče'])})",
             "sprememba števila delovnih mest v IT storitvah 2019 → 2024; skupini po študiji Brookings (2022)")
    fig.update_layout(xaxis=dict(title="sprememba (%)", zeroline=True), yaxis=dict(title="", categoryorder="array",
                      categoryarray=list(d["name"]), dtick=1, tickfont=dict(size=14)), barmode="overlay", bargap=0.25,
                      legend=dict(orientation="h", y=-0.15, x=0))
    return fig


def _pp(x: float) -> str:
    """Signed percentage points with a real minus sign: +2,3 o. t., −1,2 o. t."""
    return ("+" if x > 0 else "−" if x < 0 else "") + f"{sl_num(abs(x), 1)} o. t."


def fig_shift(sh: pd.DataFrame, n: int = 12) -> go.Figure:
    """Slope chart: share of IT-services jobs 2019 -> 2024 for the n biggest metros of 2019. Blue = share rose, orange = fell."""
    top = sh.head(n)
    y19, y24 = _dodge(top["s19"], 0.42), _dodge(top["s24"], 0.42)
    lead = top.loc[top["diff"].idxmax()]
    fig = go.Figure()
    for i, r in top.iterrows():
        col = ROLE["main"] if r["diff"] > 0.05 else ROLE["contrast"] if r["diff"] < -0.05 else ROLE["context"]
        fig.add_trace(go.Scatter(x=[2019, 2024], y=[round(r["s19"], 2), round(r["s24"], 2)], mode="lines+markers",
                                 line=dict(color=col, width=5 if i == lead.name else 3), marker=dict(size=8), name=r["name"],
                                 hovertemplate=f"{r['name']}: %{{y:.1f}} %<extra>{_pp(r['diff'])}</extra>"))
        fig.add_annotation(x=2024, y=y24[i], text=f"<b>{r['name']}</b> {_pp(r['diff'])}", xanchor="left", xshift=10, showarrow=False,
                           font=dict(color=col, size=13))
        fig.add_annotation(x=2019, y=y19[i], text=r["name"], xanchor="right", xshift=-10, showarrow=False, font=dict(color=col, size=13))
    _layout(fig, 600)
    passed = [r["name"] for _, r in top.iterrows() if r["s19"] > lead["s19"] and r["s24"] < lead["s24"]]
    loser = top.loc[top["diff"].idxmin(), "name"]
    head = f"{lead['name']} je prehitel {' in '.join(passed)}" if passed else f"{lead['name']} je pridobil največ"
    wt.title(fig, f"{head}, {loser} je izgubil največ",
             f"delež delovnih mest v IT storitvah, {n} največjih mest (2019), med {len(sh)} mesti ZDA s podatki za obe leti; "
             "modro: delež se je povečal, oranžno: zmanjšal")
    fig.update_layout(showlegend=False, xaxis=dict(tickvals=[2019, 2024], range=[2016.8, 2026.4], title=""),
                      yaxis=dict(title="delež (%)", rangemode="tozero"))
    return fig


# Where each pair of 3D bars stands (lon, lat): crowded metros are moved into the sea or away from their neighbours and joined to their
# real location by a thin line on the ground. Extra label height (share points) where labels would overlap. Display choices only.
BAR_BASE = {"Boston": (-60.0, 45.5), "New York": (-62.0, 41.0), "Philadelphia": (-63.5, 36.5), "Baltimore": (-66.0, 32.0),
            "Washington": (-70.0, 27.5), "San Francisco": (-130.5, 40.0), "San Jose": (-130.5, 32.5), "Los Angeles": (-117.6, 33.8),
            "Dallas": (-96.0, 32.8), "Austin": (-100.5, 28.5)}
# Which side of its bars each label sits on: away from the crowd (east coast to the right, moved west-coast bars to the left).
LABEL_SIDE = {"Boston": "middle right", "New York": "middle right", "Philadelphia": "middle right", "Baltimore": "middle right",
              "Washington": "middle right", "San Francisco": "middle left", "San Jose": "middle left"}
LABEL_LIFT = {}


class _Boxes:
    """Cuboids collected into one Mesh3d (8 corners and 12 triangles each)."""
    FACES = ((0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6),
             (3, 0, 4), (3, 4, 7))

    def __init__(self) -> None:
        self.x: list[float] = []
        self.y: list[float] = []
        self.z: list[float] = []
        self.ijk: list[tuple[int, int, int]] = []

    def add(self, x0: float, y0: float, w: float, d: float, h: float) -> None:
        n = len(self.x)
        for dz in (0.0, h):
            for dx, dy in ((0, 0), (w, 0), (w, d), (0, d)):
                self.x.append(x0 + dx)
                self.y.append(y0 + dy)
                self.z.append(dz)
        self.ijk += [(n + a, n + b, n + c) for a, b, c in self.FACES]

    def mesh(self, color: str) -> go.Mesh3d:
        i, j, k = (list(t) for t in zip(*self.ijk)) if self.ijk else ([], [], [])
        return go.Mesh3d(x=self.x, y=self.y, z=self.z, i=i, j=j, k=k, color=color, flatshading=True, hoverinfo="skip",
                         lighting=dict(ambient=0.8, diffuse=0.5, specular=0.1, roughness=0.9),
                         lightposition=dict(x=-5e4, y=-1e5, z=1e5))


def fig_shift_3d(sh: pd.DataFrame, n: int = 12, w: float = 1.1, gap: float = 0.2) -> go.Figure:
    """US map with a pair of 3D bars per metro (n biggest of 2019): grey = share 2019, blue/orange = share 2024 (rose/fell).

    Bar height in the scene's z units equals the share in percent. The camera is orthographic so bars stay upright; the scene can be
    turned with the mouse. The exact numbers are written above each pair and in the hover, since 3D heights are hard to compare."""
    top = sh.head(n)
    grey, up, down = _Boxes(), _Boxes(), _Boxes()
    lead = ([], [], [])
    lab, hov = {k: [] for k in ("x", "y", "z", "t", "c", "p")}, {k: [] for k in ("x", "y", "z", "t")}
    for _, r in top.iterrows():
        bx, by = BAR_BASE.get(r["name"], (float(r["lon"]), float(r["lat"])))
        grey.add(bx - w - gap / 2, by - w / 2, w, w, float(r["s19"]))
        (up if r["diff"] >= 0 else down).add(bx + gap / 2, by - w / 2, w, w, float(r["s24"]))
        if r["name"] in BAR_BASE and pd.notna(r["lon"]):
            for lst, v in zip(lead, ([r["lon"], bx, None], [r["lat"], by, None], [0, 0, None])):
                lst += v
        col = ROLE["main"] if r["diff"] > 0.05 else ROLE["contrast"] if r["diff"] < -0.05 else ROLE["context"]
        h = max(float(r["s19"]), float(r["s24"]))
        side = LABEL_SIDE.get(r["name"])
        lx = bx + (w + gap + 0.4 if side == "middle right" else -(w + gap + 0.4) if side == "middle left" else 0.0)
        lz = (0.3 if side else h + 0.9) + LABEL_LIFT.get(r["name"], 0.0)   # side labels at ground level: their bases form an even column
        for k, v in (("x", lx), ("y", by), ("z", lz), ("t", f"<b>{r['name']}</b> {_pp(r['diff'])}"), ("c", col),
                     ("p", side or "top center")):
            lab[k].append(v)
        for k, v in (("x", bx), ("y", by), ("z", h / 2), ("t", f"<b>{r['name']}</b><br>2019: {_pct(r['s19'], 1)}<br>"
                                                                f"2024: {_pct(r['s24'], 1)}<br>{_pp(r['diff'])}")):
            hov[k].append(v)
    ox, oy = zip(*US48_OUTLINE)
    rest = sh.iloc[n:].dropna(subset=["lat", "lon"])
    fig = go.Figure()
    fig.add_trace(go.Scatter3d(x=ox, y=oy, z=[0] * len(ox), mode="lines", line=dict(color=ROLE["context"], width=3), hoverinfo="skip",
                               name="ZDA"))
    fig.add_trace(go.Scatter3d(x=rest["lon"], y=rest["lat"], z=[0] * len(rest), mode="markers", hoverinfo="skip", name="ostala mesta",
                               marker=dict(size=2, color=ROLE["muted"])))
    fig.add_trace(go.Scatter3d(x=lead[0], y=lead[1], z=lead[2], mode="lines", line=dict(color=ROLE["context"], width=2), hoverinfo="skip",
                               name="prava lega"))
    fig.add_trace(grey.mesh(ROLE["context"]).update(name="2019"))
    fig.add_trace(up.mesh(ROLE["main"]).update(name="2024, več"))
    fig.add_trace(down.mesh(ROLE["contrast"]).update(name="2024, manj"))
    fig.add_trace(go.Scatter3d(x=lab["x"], y=lab["y"], z=lab["z"], mode="text", text=lab["t"], textposition=lab["p"],
                               textfont=dict(color=lab["c"], size=13),
                               hoverinfo="skip", name="oznake"))
    fig.add_trace(go.Scatter3d(x=hov["x"], y=hov["y"], z=hov["z"], mode="markers", marker=dict(size=10, color="rgba(0,0,0,0)"),
                               text=hov["t"], hovertemplate="%{text}<extra></extra>", name="podatki"))
    fig.update_traces(showlegend=False)
    # legend: one square per bar colour (legend-only traces with no points, so they draw nothing in the scene)
    for name, color in (("delež 2019", ROLE["context"]), ("2024: delež zrasel", ROLE["main"]), ("2024: delež padel", ROLE["contrast"])):
        fig.add_trace(go.Scatter3d(x=[None], y=[None], z=[None], mode="markers", name=name, showlegend=True, hoverinfo="skip",
                                   marker=dict(size=12, color=color, symbol="square")))
    _layout(fig, 620)
    passed = [r["name"] for _, r in top.iterrows() if r["s19"] > top.loc[top["diff"].idxmax(), "s19"]
              and r["s24"] < top.loc[top["diff"].idxmax(), "s24"]]
    winner, loser = top.loc[top["diff"].idxmax(), "name"], top.loc[top["diff"].idxmin(), "name"]
    head = f"{winner} je prehitel {' in '.join(passed)}" if passed else f"{winner} je pridobil največ"
    wt.title(fig, f"{head}, {loser} je izgubil največ",
             f"delež IT delovnih mest med {len(sh)} mesti ZDA, 2019 in 2024; zavrtite z miško")
    hidden = dict(visible=False, showbackground=False)
    zmax = max(14.0, float(top[["s19", "s24"]].max().max()) + 3)
    fig.update_layout(showlegend=True, legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom", itemclick=False, itemdoubleclick=False),
                      margin=dict(l=0, r=0, t=80, b=0),
                      scene=dict(xaxis=dict(hidden, range=[-140, -50]), yaxis=dict(hidden, range=[24, 50]),
                                 zaxis=dict(hidden, range=[0, zmax]), aspectmode="manual", aspectratio=dict(x=5.4, y=1.85, z=0.85),
                                 camera=dict(eye=dict(x=0.12, y=-0.82, z=0.62), center=dict(x=0, y=0, z=-0.1),
                                             projection=dict(type="orthographic"))))
    return fig


def fig_coasts(f: dict) -> go.Figure:
    m = pd.DataFrame(f["metros"])
    p = f["primary"]
    fig = go.Figure()
    for coast, name, color in (("west", "zahodna obala", ROLE["contrast"]), ("east", "vzhodna obala", ROLE["main"])):
        s = m[m["coast"] == coast]
        med = float(s["growth"].median())
        fig.add_trace(go.Box(x=s["growth"].clip(-75, 150).round(1), name=f"{name}<br>({len(s)} mest)", boxpoints="all", jitter=0.5,
                             pointpos=0, orientation="h", marker=dict(color=color, size=6, opacity=0.6), line=dict(color=color),
                             fillcolor="rgba(0,0,0,0)", text=[n.replace(" Metro Area", "").replace(" Micro Area", "") for n in s["name"]],
                             hovertemplate="%{text}: %{x:.0f} %<extra></extra>"))
        fig.add_annotation(x=med, y=f"{name}<br>({len(s)} mest)", text=f"srednje {_pct(med)}", showarrow=False, yshift=52,
                           font=dict(color=color))
    _layout(fig, 460)
    more = "počasneje" if p["diff_median"] < 0 else "hitreje"
    wt.title(fig, f"Zahodna obala je rasla {more} od vzhodne, a razlika je lahko naključje",
             "sprememba števila delovnih mest v IT storitvah 2019 → 2024 po mestih (odrezano pri −75 % in 150 %)")
    fig.update_layout(xaxis=dict(title="sprememba (%)", zeroline=True), yaxis=dict(title=""), showlegend=False)
    return fig


def fig_slovenia(b1: dict) -> go.Figure:
    s = pd.DataFrame(b1["series"])
    br = b1["break_year"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s["year"], y=s["max"], mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=s["year"], y=s["min"], mode="lines", line=dict(width=0, color=PALETTE["grey"]), fill="tonexty",
                             fillcolor="rgba(229,229,229,0.7)",
                             name="druge države EU", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=s["year"], y=s["eu27"], mode="lines", line=dict(color=ROLE["contrast"], width=3), name="povprečje EU",
                             hovertemplate="EU %{x}: %{y:.1f} %<extra></extra>"))
    fig.add_trace(go.Scatter(x=s["year"], y=s["si"], mode="lines+markers", line=dict(color=ROLE["main"], width=3), name="Slovenija",
                             hovertemplate="Slovenija %{x}: %{y:.1f} %<extra></extra>"))
    _layout(fig, 480)
    wt.direct_labels(fig)
    low = s.loc[s["year"] > br].sort_values("si").iloc[0]
    wt.callout(fig, int(low["year"]), float(low["si"]), f"{int(low['year'])}: {sl_num(low['si'], 1)} %", ax=30, ay=40)
    fig.add_annotation(x=br - 0.5, y=1, yref="paper", text="nova metoda ankete", showarrow=False, xanchor="right", yanchor="top",
                       textangle=-90, font=dict(color=PALETTE["grey"]))
    fig.add_shape(type="line", x0=br - 0.5, x1=br - 0.5, y0=0, y1=1, yref="paper", line=dict(color=PALETTE["grey"], width=1, dash="dot"))
    r21 = s.loc[s["year"] == br].iloc[0]
    last = s.iloc[-1]
    head = (f"Slovenija je bila leta {br} nad povprečjem EU, nato je padla pod njega" if r21["si"] > r21["eu27"] and last["si"] < last["eu27"]
            else f"Slovenija je {'nad' if last['si'] > last['eu27'] else 'pod'} povprečjem EU")
    wt.title(fig, head, "delež strokovnjakov za informacijske tehnologije med vsemi zaposlenimi (%); siva: razpon drugih 26 držav")
    fig.update_layout(yaxis=dict(title="delež zaposlenih (%)"),
                      xaxis=dict(title="", dtick=2, range=[int(s["year"].min()) - 0.5, int(s["year"].max()) + 0.5]))
    return fig


def fig_catch_up(a2: dict) -> go.Figure:
    v = pd.DataFrame(a2["values"]).T
    p, s = a2["primary"], a2["slovenia"]
    o = v.drop("SI")
    xs = np.array([v["start"].min(), v["start"].max()])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=p["intercept"] + p["b"] * xs, mode="lines", line=dict(color=ROLE["context"], width=2, dash="dash"),
                             name="skupni trend", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=o["start"].round(2), y=o["change"].round(2), mode="markers", marker=dict(color=ROLE["context"], size=10),
                             name="druge države EU", text=list(o.index), hovertemplate="%{text}: %{x:.1f} % → %{y:+.1f} točke<extra></extra>"))
    fig.add_trace(go.Scatter(x=[round(s["start"], 2)], y=[round(s["change"], 2)], mode="markers", marker=dict(color=ROLE["main"], size=14),
                             name="Slovenija", hovertemplate="Slovenija: %{x:.1f} % → %{y:+.1f} točke<extra></extra>"))
    _layout(fig, 480)
    wt.callout(fig, s["start"], s["change"], f"Slovenija: pričakovano {sl_num(s['predicted_change'], 1)}, dejansko {sl_num(s['change'], 1)}",
               ax=70, ay=30)
    weak = abs(p["r"]) < 0.2
    wt.title(fig, "Kje je država začela, skoraj ne vpliva na to, koliko je zrasla" if weak else
             ("Države z višjim izhodiščem so rasle počasneje" if p["b"] < 0 else "Države z višjim izhodiščem so rasle hitreje"),
             "vodoravno: delež strokovnjakov IT 2019-2020 (%); navpično: sprememba 2021 → 2024 (odstotne točke)")
    fig.update_layout(xaxis=dict(title="izhodišče (%)"), yaxis=dict(title="sprememba (točke)", zeroline=True), showlegend=False)
    return fig


# ---------------------------------------------------------------------------------------- chapter 2 (hypothesis G)
def _qdate(q: str) -> str:
    """'2022Q1' -> '2022-02-15' (middle of the quarter, for a date axis)."""
    return f"{q[:4]}-{3 * int(q[-1]) - 1:02d}-15"


def fig_countries(g: dict) -> go.Figure:
    """ICT vacancy rate of the four early-hiking countries vs. the euro-area countries, with the first hikes marked."""
    s = pd.DataFrame(g["series"])
    x = [_qdate(q) for q in s["quarter"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=s["vac_early"].round(2), mode="lines+markers", name="Češka, Madžarska, Poljska, Romunija",
                             line=dict(color=ROLE["main"], width=3), hovertemplate="%{x|%Y}: %{y:.1f} %<extra>zgodnje podražitve</extra>"))
    fig.add_trace(go.Scatter(x=x, y=s["vac_euro"].round(2), mode="lines+markers", name="države z obrestno mero ECB",
                             line=dict(color=ROLE["contrast"], width=3), hovertemplate="%{x|%Y}: %{y:.1f} %<extra>evro</extra>"))
    _layout(fig, 480)
    wt.direct_labels(fig, fmt=lambda name, y: "Češka, Madžarska,<br>Poljska, Romunija" if name.startswith("Češka") else "obresti ECB")
    for d, label, side in (("2021-06-22", "prve podražitve<br>(Češka, Madžarska)", "right"), ("2022-07-21", "prva podražitev<br>ECB", "left")):
        fig.add_shape(type="line", x0=d, x1=d, y0=0, y1=1, yref="paper", line=dict(color=PALETTE["grey"], width=1, dash="dot"))
        fig.add_annotation(x=d, y=0.03, yref="paper", text=label, showarrow=False, xanchor=side, yanchor="bottom",
                           xshift=-4 if side == "right" else 4, align=side, font=dict(color=PALETTE["grey"], size=12))
    p = g["primary"]
    supported = p["p"] < 0.05 and p["b"] < 0
    peak_e = s.loc[s["vac_early"].idxmax(), "quarter"]
    peak_u = s.loc[s["vac_euro"].idxmax(), "quarter"]
    head = ("Kjer so obresti dvignili prej, je povpraševanje po kadrih IKT upadlo prej" if supported else
            (f"Prosta mesta v IKT so povsod začela padati leta {peak_e[:4]}, ne glede na to, kdaj so dvignili obresti"
             if peak_e == peak_u else "Povpraševanje po kadrih IKT ni sledilo lastni centralni banki"))
    wt.title(fig, head, "prosta delovna mesta v IKT (%), povprečje držav; »obresti ECB« = države z evrom, Hrvaška, Bolgarija")
    fig.update_layout(yaxis=dict(title="prosta delovna mesta (%)", rangemode="tozero"),
                      xaxis=dict(title="", range=[_qdate(s["quarter"].iloc[0])[:7] + "-01", f"{int(s['quarter'].iloc[-1][:4]) + 1}-09-01"]))
    return fig


# ---------------------------------------------------------------------------------------- all
def build_web_figures(data: dict | None = None) -> dict[str, go.Figure]:
    """Every Stream B figure used on the site, by name."""
    data = data or load_inputs()
    res = data["results"]
    return {"5w_daljava": fig_remote(data["flags"], data["indeed"], data["last_month"]),
            "5w_ui": fig_ai(data["flags"], data["last_month"]),
            "6w_regije": fig_regions(data["metros"]),
            "5w_putanja": fig_path(data["flags"], data["last_month"]),
            "6w_tezisce": fig_shift(data["shares"]),
            "6w_tezisce_3d": fig_shift_3d(data["shares"]),
            **({"6w_obali": fig_coasts(res["F"])} if "F" in res else {}),
            **({"6w_slovenija": fig_slovenia(res["B1"])} if "B1" in res else {}),
            **({"6w_dohitevanje": fig_catch_up(res["A2"])} if "A2" in res else {}),
            **({"2w_drzave": fig_countries(res["G"])} if "G" in res else {})}


def facts(data: dict) -> dict:
    """The numbers the chapter text quotes, for checking the text after a re-run."""
    fl, ind, m, res = data["flags"], data["indeed"], data["metros"], data["results"]
    pct = lambda x: round(100 * float(x), 1)
    f = {"remote_hn": {int(y): pct(fl.at[y, "remote"]) for y in (2019, int(fl["remote"].idxmax()), int(fl.index.max()))},
         "remote_indeed_software": {int(y): round(float(ind[y]), 1) for y in (2019, int(ind.idxmax()), int(ind.index.max()))},
         "ai_hn": {int(y): pct(fl.at[y, "ai_ml"]) for y in (2019, 2022, 2023, int(fl.index.max()))},
         "last_month": data["last_month"],
         "metros_median": m.dropna().groupby("group")["growth"].median().round(1).to_dict(),
         "metros_withheld": m.loc[m["growth"].isna(), "name"].tolist(),
         "metros": m.dropna().set_index("name")["growth"].round(1).to_dict()}
    if "shares" in data:
        sh = data["shares"]
        f["shares"] = {"n_metros": len(sh),
                       "top12": {r["name"]: {"2019": round(r["s19"], 1), "2024": round(r["s24"], 1), "diff_pp": round(r["diff"], 1)}
                                 for _, r in sh.head(12).iterrows()}}
    if "F" in res:
        p = res["F"]["primary"]
        f["F"] = {k: (round(p[k], 3) if isinstance(p[k], float) else p[k]) for k in
                  ("n_west", "n_east", "n_withheld_east", "n_withheld_west", "median_west", "median_east", "diff_median", "ci_lo", "ci_hi", "p")}
    if "A2" in res:
        p, s = res["A2"]["primary"], res["A2"]["slovenia"]
        f["A2"] = {"b": round(p["b"], 3), "ci": (round(p["ci_lo"], 3), round(p["ci_hi"], 3)), "p": round(p["p"], 3),
                   "si_start_rank": s["start_rank"], "si_predicted": round(s["predicted_change"], 2), "si_change": s["change"]}
    if "B1" in res:
        b1 = res["B1"]
        sr = pd.DataFrame(b1["series"]).set_index("year")
        f["B1"] = {"si": sr["si"].to_dict(), "eu27": sr["eu27"].to_dict(), "rank": b1["rank"], "change": b1["change_2021_2024"],
                   "earlier": b1["earlier_rise"], "thousands": {r["year"]: r["si"] for r in b1["thousands"]}}
    if "G" in res:
        g = res["G"]
        p, s = g["primary"], pd.DataFrame(g["series"]).set_index("quarter")
        f["G"] = {"b": round(p["b"], 3), "ci95": [round(v, 3) for v in p["ci95_cr1"]], "p_wild": p["p_wild"], "p_ri": p["p_ri"],
                  "mde_b": p["mde_b"], "placebo": g["placebo"]["share_p_below_005"], "n": p["n"], "countries": p["countries"],
                  "vac_early": {q: round(s.at[q, "vac_early"], 2) for q in ("2019Q4", "2022Q1", "2024Q4")},
                  "vac_euro": {q: round(s.at[q, "vac_euro"], 2) for q in ("2019Q4", "2022Q1", "2024Q4")},
                  "peak_early": str(s["vac_early"].idxmax()), "peak_euro": str(s["vac_euro"].idxmax())}
    return f


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_inputs()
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
