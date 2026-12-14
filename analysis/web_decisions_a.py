"""Milestone 5 on the website (chapter 06c_kam): figures and the data of the interactive element, all from the committed results
reports/decision_models_results.json (python -m analysis.decision_models). Needs no raw data."""
from __future__ import annotations

import json
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analysis import ahp_form as form
from analysis import web_theme as wt
from analysis.viz_theme import PALETTE, base_layout

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "reports" / "decision_models_results.json"
LEVELS4 = ["neprimerno", "sprejemljivo", "dobro", "odlično"]
SHORT = {"K1": "rast zaposlenosti v IT", "K2": "rast števila IT podjetij", "K3": "delež IT med zaposlenimi", "K4": "plača v IT",
         "K5": "najemnina", "K6": "rast cen stanovanj", "K7": "delo od doma", "K8": "izobraženi prebivalci"}
PERSONA_COLOR = {"P1": wt.ROLE["main"], "P2": wt.ROLE["contrast"]}


def load(path: Path = RESULTS) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _pct(x: float) -> str:
    return f"{round(100 * x):d} %"


def _num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def fig_weights(r: dict) -> go.Figure:
    """Global AHP weights of the eight criteria, both personas side by side (grouped horizontal bars, tree order top to bottom)."""
    crit = [c for g in form.GROUPS.values() for c, _ in g[1]]
    group = {c: g[0] for g in form.GROUPS.values() for c, _ in g[1]}
    labels = [f"{group[c]}: {SHORT[c]}" for c in crit][::-1]
    fig = go.Figure()
    for p in ("P2", "P1"):
        w = r["personas"][p]["weights"]["global"]
        vals = [w[c] for c in crit][::-1]
        fig.add_trace(go.Bar(y=labels, x=[100 * v for v in vals], orientation="h", name=form.PERSONAS[p][0],
                             marker_color=PERSONA_COLOR[p], text=[_pct(v) for v in vals], textposition="outside", cliponaxis=False,
                             textfont=dict(size=12),
                             hovertemplate="%{y}: %{x:.0f} %<extra>" + form.PERSONAS[p][0] + "</extra>"))
    fig.update_layout(**base_layout(None, height=480))
    fig.update_layout(barmode="group", bargap=0.25, legend=dict(traceorder="reversed"))
    w1, w2 = r["personas"]["P1"]["weights"]["global"], r["personas"]["P2"]["weights"]["global"]
    top1, top2 = max(w1, key=w1.get), max(w2, key=w2.get)
    wt.title(fig, f"Strokovnjaku IT največ šteje {SHORT[top1]}, podjetju {SHORT[top2]}",
             "uteži kriterijev iz vprašalnika AHP (odgovora obeh avtorjev, združena); uteži ene vloge dajo skupaj 100 %")
    fig.update_xaxes(title_text="utež (%)", range=[0, 100 * max(max(w1.values()), max(w2.values())) + 8])
    return fig


def _bars(r: dict, p: str, n: int):
    m = r["personas"][p]["maut"][:n]
    dex = {d["metro"]: d for d in r["personas"][p]["dex"]}
    names = [d["metro"] for d in m][::-1]
    vals = [d["U"] for d in m][::-1]
    text = [f"{_num(d['U'])} · DEX: {LEVELS4[dex[d['metro']]['root']]}" for d in m][::-1]
    return names, vals, text


def fig_ranking(r: dict, n: int = 10) -> go.Figure:
    """MAUT ranking, top n for each persona (the fallback of the interactive element): total utility, with each metro's DEX class."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=[form.PERSONAS["P1"][0], form.PERSONAS["P2"][0]], horizontal_spacing=0.2)
    for col, p in ((1, "P1"), (2, "P2")):
        names, vals, text = _bars(r, p, n)
        fig.add_trace(go.Bar(y=names, x=vals, orientation="h", marker_color=PERSONA_COLOR[p], text=text, textposition="outside",
                             cliponaxis=False, textfont=dict(size=12), showlegend=False, hovertemplate="%{y}: koristnost %{x:.3f}<extra></extra>"), row=1, col=col)
        fig.update_xaxes(range=[0, 1.25], row=1, col=col, title_text="skupna koristnost (0-1)")
    fig.update_layout(**base_layout(None, height=500))
    first = {p: r["personas"][p]["maut"][0]["metro"] for p in ("P1", "P2")}
    wt.title(fig, f"Strokovnjaku IT najbolj ustreza {first['P1']}, podjetju {first['P2']}",
             "MAUT: koristnost vsakega kriterija (0 = najslabše od 25 mest, 1 = najboljše), utežena z AHP; zraven razred po modelu DEX")
    return fig


def fig_maut_dex(r: dict, p: str = "P1", n: int = 6) -> go.Figure:
    """MAUT's top n for one persona, with DEX's class; metros that a DEX veto holds back are in the contrast colour."""
    m = r["personas"][p]["maut"][:n]
    dex = {d["metro"]: d for d in r["personas"][p]["dex"]}
    names = [d["metro"] for d in m][::-1]
    vals = [d["U"] for d in m][::-1]
    vetoed = [bool(dex[d["metro"]]["veto"]) for d in m][::-1]
    cls = [LEVELS4[dex[d["metro"]]["root"]] for d in m][::-1]
    text = [f"DEX: <b>{c}</b>" + (" (veto: šibek trg dela)" if v else "") for c, v in zip(cls, vetoed)]
    fig = go.Figure(go.Bar(y=names, x=vals, orientation="h", text=text, textposition="outside", cliponaxis=False, textfont=dict(size=14),
                           marker_color=[wt.ROLE["contrast"] if v else wt.ROLE["main"] for v in vetoed],
                           hovertemplate="%{y}: MAUT %{x:.3f}<extra></extra>"))
    fig.update_layout(**base_layout(None, height=470))
    held = [d["metro"] for d in m if dex[d["metro"]]["veto"]]
    best = [d["metro"] for d in m if dex[d["metro"]]["root"] == 3]
    wt.title(fig, f"DEX {' in '.join(held[:2])} ne postavi na vrh: visoka plača ne nadomesti šibkega trga dela IT",
             f"{form.PERSONAS[p][0]}: prvih {n} po MAUT (dolžina stolpca) in razred po DEX; »odlično« po DEX: {', '.join(best)}")
    fig.update_xaxes(title_text="skupna koristnost po MAUT (0-1)", range=[0, 1.35])
    return fig


def build(r: dict | None = None) -> dict[str, go.Figure]:
    r = r or load()
    if r is None:
        return {}
    return {"6cw_utezi": fig_weights(r), "6cw_razvrstitev": fig_ranking(r), "6cw_maut_dex": fig_maut_dex(r)}


def interactive_data(r: dict | None = None) -> dict:
    """Data of the element `odlocanje` (web/assets/interactive/odlocanje.js): per persona the AHP group and local weights, and for each
    metro its eight utilities (0-1) and its DEX group classes; the page recomputes MAUT and DEX's root when the group weights move."""
    r = r or load()
    crit = [c for g in form.GROUPS.values() for c, _ in g[1]]
    group_of = {c: g for g, (_, kids) in form.GROUPS.items() for c, _ in kids}
    out = {"criteria": [{"code": c, "label": SHORT[c], "group": g} for g, (_, kids) in form.GROUPS.items() for c, _ in kids],
           "groups": [{"key": g, "label": v[0]} for g, v in form.GROUPS.items()], "levels": LEVELS4, "personas": {}}
    for p, (pname, _) in form.PERSONAS.items():
        res = r["personas"][p]
        w = res["weights"]
        glob = w["global"]
        dex = {d["metro"]: d for d in res["dex"]}
        metros = []
        for d in res["maut"]:
            u = [round(d[c] / glob[c], 4) if glob[c] > 0 else 0.0 for c in crit]
            metros.append({"name": d["metro"], "u": u, "c": [int(dex[d["metro"]][g]) for g in form.GROUPS]})
        out["personas"][p] = {"name": pname, "group_w": {g: round(w["nodes"]["root"]["combined"]["w"][g], 4) for g in form.GROUPS},
                              "local_w": {c: round(w["nodes"][group_of[c]]["combined"]["w"][c], 4) for c in crit},
                              "veto_money": p == "P1", "metros": metros}
    return out


def main() -> None:
    """Write this chapter's figures (web/figures/a/6cw_*.json) and the interactive element's data (web/interactive/a/odlocanje.json).
    The same figures are also part of analysis.web_figures_a.build_web_figures; this command needs only the results file."""
    r = load()
    if r is None:
        raise SystemExit(f"{RESULTS} is missing: run python -m analysis.decision_models first")
    out = ROOT / "web" / "figures" / "a"
    out.mkdir(parents=True, exist_ok=True)
    for name, fig in build(r).items():
        (out / f"{name}.json").write_text(fig.to_json(), encoding="utf-8")
        print("written", out / f"{name}.json")
    ia = ROOT / "web" / "interactive" / "a" / "odlocanje.json"
    ia.parent.mkdir(parents=True, exist_ok=True)
    ia.write_text(json.dumps(interactive_data(r), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("written", ia)


if __name__ == "__main__":
    main()
