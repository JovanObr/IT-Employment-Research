"""Notebook 11 (notebooks/11_hipoteze2_SL.ipynb): rounds 2 and 3 of the pre-registered hypotheses, each round its own family.

Round 2: C2, E (Stream A), A2, F (Stream B), Holm with m = 4.  Round 3: H (Stream A), G (Stream B), Holm with m = 2.
Everything is read from the results files in reports/, so the notebook runs on either machine; only H's figure also reads the SURS and
Eurostat files (data/raw), and without them it is skipped with a note. Stream B's own figures and explanations for A2, F and the Slovenia
exploration come from analysis.hypotheses2_b.build_figures_b (unchanged).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from analysis.hypotheses import holm
from analysis.viz_theme import ROOT, sl_num

ALPHA = 0.05
FILES = {2: ("hypotheses2_a_results", "hypotheses2_b_results"), 3: ("hypotheses3_a_results", "hypotheses3_b_results")}
ROUNDS = {2: ("C2", "E", "A2", "F"), 3: ("H", "G")}
OWNER = {"C2": "A", "E": "A", "H": "A", "A2": "B", "F": "B", "G": "B"}
NAMES = {"C2": "Napovedi odpuščanj in število zaposlenih (2024-2025)", "E": "Napovedi odpuščanj in četrtletna poročila",
         "A2": "Dohitevanje med državami EU", "F": "Vzhodna proti zahodni obali ZDA",
         "H": "Slovenija: register zaposlenih proti anketi", "G": "Lastna centralna banka ali skupni sunek"}
# Each hypothesis stated so that it is clearly defined, measurable and testable (who, what in which units, period, comparison, direction).
# Restatements of the registrations in docs/hypotheses/round2/ and round3/, not changes to them.
STATEMENT = {
    "C2": "Ameriška tehnološka podjetja, ki so v letu t (2024 ali 2025) napovedala odpuščanja, imajo manjšo mediano spremembe števila "
          "zaposlenih od konca leta t-1 do konca leta t (letna poročila 10-K) kot tehnološka podjetja brez napovedi v istem letu.",
    "E": "Med 708 napovedmi odpuščanj ameriških borznih podjetij (2020-2026) je delež napovedi, objavljenih največ 3 delovne dni pred ali po "
         "četrtletnem poročilu istega podjetja (poročilo 8-K, točka 2.02), večji od deleža, ki bi ga pričakovali, če bi bil dan napovedi "
         "naključen delovni dan istega leta (pričakovano 11,2 %).",
    "A2": "V 27 državah EU je sprememba deleža strokovnjakov IKT med vsemi zaposlenimi od 2021 do 2024, v odstotnih točkah, tem manjša, "
          "čim večji je bil izhodiščni delež (povprečje 2019-2020): naklon premice med izhodiščem in spremembo je manjši od 0.",
    "F": "Mediana rasti števila zaposlenih v IT storitvah (NAICS 5415, v %) od 2019 do 2024 se razlikuje med mestnimi območji zahodne obale "
         "ZDA (Washington, Oregon, Kalifornija) in vzhodne obale (od Maina do Floride, s Pensilvanijo); napovedali smo, da je na zahodu nižja.",
    "H": "Povprečni mesečni delež vseh delovno aktivnih v Sloveniji, ki delajo v dejavnostih J62 in J63 (register Statističnega urada RS), "
         "je bil leta 2023 večji kot leta 2021 (razlika v odstotnih točkah je večja od 0).",
    "G": "V 27 državah EU (2019-2024) dvigu domače trimesečne obrestne mere v enem letu sledi (četrtletje pozneje) padec stopnje prostih "
         "delovnih mest v IKT v enem letu, poleg sprememb, skupnih vsem državam v istem četrtletju: naklon je manjši od 0.",
}
PREDICTION = STATEMENT          # kept for older callers
TEST = {"C2": "razlika median obeh skupin; p iz 10.000 naključnih premešanj oznake »z napovedjo« znotraj vsakega leta",
        "E": "dejansko število napovedi ob poročilih proti pričakovanemu; p iz 10.000 simulacij z naključnimi dnevi napovedi",
        "A2": "naklon premice; p iz 10.000 naključnih premešanj sprememb med državami",
        "F": "primerjava rangov obeh skupin mest (Mann-Whitneyjev test, dvostranski)",
        "H": "razlika letnih povprečij; p iz 10.000 simulacij mesečnega nihanja, izmerjenega v letih 2015-2019",
        "G": "regresija z učinki države in četrtletja; p iz 9.999 ponovnih vzorčenj po državah (divji bootstrap)"}
REGISTRATION = {2: "`docs/hypotheses/round2/C2_E.md` (commit `ad835e5`, 20. 11. 2026) in `docs/hypotheses/round2/A2_F.md` (commit `fdd6e00`, 23. 11. 2026)",
                3: "`docs/hypotheses/round3/H.md` (commit `c28fcb4`, 25. 11. 2026) in `docs/hypotheses/round3/G.md` (commit `849b2ea`, 28. 11. 2026)"}


def _p(p: float) -> str:
    return "< 0,001" if p < 0.001 else sl_num(p, 3)


def _pp(x: float, d: int = 2) -> str:
    return ("+" if x > 0 else "") + sl_num(x, d)


def _pct_log(x: float, d: int = 1) -> str:
    return _pp(100 * np.expm1(x), d) + " %"


# ---------------------------------------------------------------------------------------- results and verdicts
def load_results() -> dict:
    """{name: result} for every hypothesis of rounds 2 and 3 whose results file exists; the Slovenia exploration B1 under "B1"."""
    out = {}
    for files in FILES.values():
        for f in files:
            p = ROOT / "reports" / f"{f}.json"
            if p.exists():
                out.update({k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if isinstance(v, dict)})
    return out


def verdicts(results: dict) -> pd.DataFrame:
    """One row per hypothesis: round, p, Holm p within its round (only when the round is complete), sign, verdict."""
    rows = []
    for rnd, names in ROUNDS.items():
        have = {k: results[k]["primary"]["p"] for k in names if k in results and results[k].get("primary", {}).get("p") is not None}
        h = holm(have).set_index("hypothesis")["p_holm"] if len(have) == len(names) else None
        for k in names:
            if k not in have:
                rows.append({"krog": rnd, "hipoteza": k, "p": np.nan, "p_holm": np.nan, "smer": "", "sklep": "čaka na rezultat"})
                continue
            sign = results[k]["primary"].get("predicted_sign") is not False
            if h is None:
                verdict = "ni potrjena" if have[k] >= ALPHA else "čaka na vse teste kroga"
                ph = np.nan
            else:
                ph = float(h.loc[k])
                verdict = "potrjena" if (ph < ALPHA and sign) else "ni potrjena"
            rows.append({"krog": rnd, "hipoteza": k, "p": have[k], "p_holm": ph,
                         "smer": "kot napovedano" if sign else "nasprotna od napovedi", "sklep": verdict})
    return pd.DataFrame(rows)


def verdict_markdown(v: pd.DataFrame, rnd: int) -> str:
    head = ("| | Tema | Hipoteza (merljivo, kot je zapisana vnaprej) | Glavni test | Tok | Smer | p | p po popravku (Holm) | Sklep |\n"
            "|---|---|---|---|---|---|---|---|---|\n")
    lines = []
    for r in v[v["krog"] == rnd].itertuples():
        p = "" if np.isnan(r.p) else _p(r.p)
        ph = "" if np.isnan(r.p_holm) else _p(r.p_holm)
        lines.append(f"| **{r.hipoteza}** | {NAMES[r.hipoteza]} | {STATEMENT[r.hipoteza]} | {TEST[r.hipoteza]} | {OWNER[r.hipoteza]} | "
                     f"{r.smer} | {p} | {ph} | **{r.sklep}** |")
    return head + "\n".join(lines)


def overall_markdown(v: pd.DataFrame) -> str:
    """All three rounds in one sentence each (round 1 from notebook 10's results)."""
    from analysis import hypotheses_viz as hv
    v1 = hv.verdicts(hv.load_results())
    n1, y1 = len(v1), int((v1["sklep"] == "potrjena").sum())
    done = v[v["sklep"].isin(["potrjena", "ni potrjena"])]
    lines = [f"- **1. krog** (zvezek 10): {y1} od {n1} potrjenih.",
             *[f"- **{r}. krog**: {int((done['krog'].eq(r) & done['sklep'].eq('potrjena')).sum())} od {int(done['krog'].eq(r).sum())} potrjenih "
               f"({', '.join(done[(done['krog'] == r) & (done['sklep'] == 'potrjena')]['hipoteza']) or 'nobena'})." for r in ROUNDS]]
    total, yes = n1 + len(done), y1 + int((done["sklep"] == "potrjena").sum())
    return "\n".join(lines) + f"\n\nSkupaj **{yes} od {total}** vnaprej zapisanih hipotez."


def hypothesis_box(k: str) -> str:
    """The hypothesis as registered, how it is tested, and when it counts as supported (shown under each section heading)."""
    rnd = next(r for r, names in ROUNDS.items() if k in names)
    m = {2: "oba testa", 4: "vse štiri teste"}[len(ROUNDS[rnd])]
    return (f"**Hipoteza (zapisana vnaprej).** {STATEMENT[k]}\n\n**Kako jo preverimo.** {TEST[k][0].upper() + TEST[k][1:]}.\n\n"
            f"**Kdaj je potrjena.** Če je p po popravku za {m} {rnd}. kroga (Holm) manjši od 0,05 in je učinek v napovedani smeri.")


def _verdict_sentence(v: pd.DataFrame, k: str) -> str:
    r = v.set_index("hipoteza").loc[k]
    m = {2: "dva testa", 4: "štiri teste"}[len(ROUNDS[int(r["krog"])])]
    if r["sklep"] == "potrjena":
        return f"Po popravku za {m} v tem krogu je p {_p(r['p_holm'])}, zato je hipoteza **potrjena**."
    if r["sklep"] == "ni potrjena" and not np.isnan(r["p_holm"]):
        return f"Po popravku za {m} v tem krogu je p {_p(r['p_holm'])}, zato hipoteza **ni potrjena**."
    return "Končni sklep bo znan, ko bodo izračunani vsi testi kroga."


# ---------------------------------------------------------------------------------------- explanations (Stream A's C2, E, H and G)
def explain_c2(res: dict, v: pd.DataFrame) -> dict:
    p, s, pl = res["primary"], res["secondary"], res["placebo"]
    pct = lambda x, d=0: sl_num(100 * np.expm1(x), d)
    return {
        "kaj": (f"Vsako tehnološko podjetje smo pogledali posebej za leto 2024 in za leto 2025: za vsako leto smo iz letnih poročil 10-K "
                f"izračunali, za koliko odstotkov se je spremenilo število zaposlenih od konca prejšnjega leta. En **primer** je torej eno "
                f"podjetje v enem letu; podjetje, ki ima poročila za obe leti, šteje kot dva primera. Tako dobimo {p['n_rows']} primerov iz "
                f"{p['n_companies']} podjetij: {p['n_announced']} primerov, ko je podjetje v tistem letu napovedalo odpuščanja, in "
                f"{p['n_not']}, ko jih ni. Stolpca kažeta mediano (srednjo vrednost) vsake skupine."),
        "zakaj": ("Napoved še ni odpuščanje. V prvem krogu smo razliko opazili le v obdobju 2022-2023, ki ga nismo vnaprej izbrali, zato smo jo "
                  "preverili na novih letih, ki je niso navdihnila; podatke za 2024 in 2025 smo prenesli šele po registraciji. Leti štejemo "
                  "ločeno, ker se napoved nanaša na leto, v katerem je bila objavljena."),
        "pomen": (f"Ob napovedi se je število zaposlenih v sredini spremenilo za {_pct_log(p['median_announced'])}, brez nje za "
                  f"{_pct_log(p['median_not'])}: razlika približno {sl_num(100 * (np.expm1(p['median_not']) - np.expm1(p['median_announced'])), 0)} "
                  f"odstotnih točk (95 % interval približno od {pct(-p['ci_hi'], 0)} do {pct(-p['ci_lo'], 0)} točk), p {_p(p['p'])}. Ista smer v "
                  f"obeh letih (2024: p {_p(s['year_2024']['p'])}, 2025: p {_p(s['year_2025']['p'])}) in v izračunu, ki upošteva velikost in "
                  f"panogo podjetja (p {_p(s['ols']['p'])}). "
                  f"{_verdict_sentence(v, 'C2')}"),
        "omejitve": (f"Število zaposlenih je en dan na leto in prebrano iz besedila poročila; napoved lahko zadeva ljudi v tujini; prevzemi "
                     f"spreminjajo število. Placebo (oznake »z napovedjo« naključno premešane) je dal p < 0,05 v "
                     f"{sl_num(100 * pl['false_positive_rate'], 1)} % primerov, kot mora. Test zanesljivo opazi razliko okoli "
                     f"{pct(p['mde_log'])} odstotnih točk; manjše razlike bi lahko spregledal."),
    }


def explain_e(res: dict, v: pd.DataFrame) -> dict:
    p, s, pl = res["primary"], res["secondary"], res["placebo"]
    return {
        "kaj": (f"Za {p['n']} napovedi odpuščanj ({p['n_companies']} podjetij) smo pogledali, ali je bila največ tri delovne dni pred ali po "
                "četrtletnem poročilu o poslovanju istega podjetja (datum poročila 8-K s točko 2.02). Stolpca primerjata dejansko število s "
                "številom, ki bi ga pričakovali, če datum napovedi s poročilom ne bi bil povezan."),
        "zakaj": ("Če so odpuščanja načrtovana poslovna odločitev, jih uprava sporoči skupaj z rezultati; če so odziv na nenadne težave, "
                  "pridejo kadar koli. Pričakovano število upošteva koledar vsakega podjetja v vsakem letu posebej."),
        "pomen": (f"Ob poročilih je bilo {p['observed']} napovedi, pričakovali bi jih {sl_num(p['expected'], 1)}: {sl_num(p['ratio'], 2)}-krat več "
                  f"(95 % interval od {sl_num(p['ci_lo'], 2)} do {sl_num(p['ci_hi'], 2)}), p {_p(p['p'])}. Večinoma pridejo po poročilu "
                  f"({sl_num(s['after_only_0_3']['ratio'], 1)}-krat), manj pred njim ({sl_num(s['before_only_3_1']['ratio'], 1)}-krat). "
                  f"{_verdict_sentence(v, 'E')}"),
        "omejitve": ("Datum na seznamu je datum novice, ki lahko za dan ali dva zamuja; okno to pokrije. Za leti 2020 in 2021 je podatkov malo "
                     "(koledar poročil velikih podjetij v SEC ne seže tako daleč). Placebo s premaknjenimi datumi poročil (±30 in ±45 dni) ne "
                     f"najde ničesar (razmerja od {sl_num(min(x['ratio'] for x in pl.values() if isinstance(x, dict)), 2)} do {sl_num(max(x['ratio'] for x in pl.values() if isinstance(x, dict)), 2)}). "
                     "Test pove kdaj, ne zakaj."),
    }


def explain_h(res: dict, v: pd.DataFrame) -> dict:
    p, s, pl = res["primary"], res["secondary"], res["placebo"]
    return {
        "kaj": ("Modra črta je delež vseh zaposlenih v Sloveniji, ki delajo v IT podjetjih (dejavnosti J62 in J63), mesečno iz registra "
                "Statističnega urada. Oranžne pike so delež strokovnjakov IKT iz Eurostatove ankete o delovni sili. Obe sta prikazani kot "
                "indeks (povprečje 2021 = 100), ker merita različno."),
        "zakaj": ("Anketa je pokazala padec s 4,8 % (2021) na 3,8 % (2023), ki ga v 1. in 2. krogu nismo znali pojasniti. Anketa vpraša le "
                  "vzorec, register pa šteje vsakega zaposlenega vsak mesec in nima napake vzorca."),
        "pomen": (f"Po registru je delež zrasel z {sl_num(p['mean_base'], 2)} % na {sl_num(p['mean_target'], 2)} % (+{sl_num(p['d'], 3)} točke, "
                  f"95 % interval od {sl_num(p['ci_lo'], 3)} do {sl_num(p['ci_hi'], 3)}), p {_p(p['p'])}; ljudi je bilo "
                  f"{sl_num(s['persons_change_pct'], 0)} % več ({sl_num(s['persons_base'], 0)} → {sl_num(s['persons_target'], 0)}). "
                  f"Rast se ni upočasnila: 2022-2023 je bil delež {sl_num(s['slowdown']['mean_deviation'], 2)} točke nad trendom 2015-2019. "
                  f"{_verdict_sentence(v, 'H')} Padec v anketi je zato najverjetneje naključje majhnega vzorca."),
        "omejitve": ("Register šteje ljudi v IT podjetjih (tudi tiste, ki niso strokovnjaki), anketa strokovnjake IKT v vseh panogah; razlika je "
                     "lahko tudi resnična. Da bi bil padec v anketi pravi, bi moralo zunaj IT podjetij v dveh letih izginiti okoli 9.000 do 12.000 "
                     "strokovnjakov. Test smo pred registracijo zamenjali: običajni test (Newey-West) je na izmišljenih podatkih brez učinka pri samo 24 "
                     "mesečnih podatkih »našel« učinek v 24-54 % primerov namesto v 5 %; "
                     f"placebo iz resničnega šuma 2015-2019 je dal p < 0,05 v {sl_num(100 * pl['share_p_below_005'], 1)} % primerov, torej je test, "
                     "če kaj, previden."),
    }


def explain_g(res: dict, v: pd.DataFrame) -> dict:
    p, s, pl = res["primary"], res["secondary"], res["placebo"]
    loo = s["leave_one_out"]
    return {
        "kaj": ("Modra črta je povprečna stopnja prostih delovnih mest v informacijskih in komunikacijskih dejavnostih v Češki, Madžarski, "
                "Poljski in Romuniji, ki so obresti dvignile že leta 2021; oranžna v državah z obrestno mero ECB (prvi dvig julija 2022). "
                "Navpični črti označujeta prve podražitve."),
        "zakaj": ("V 2. poglavju vidimo, da so odpuščanja prišla za dražjim denarjem. V ZDA je bil en datum, v Evropi pa so države obresti "
                  "dvigovale ob različnih časih: naravni poskus. Izračun odstrani vse, kar je bilo vsem državam "
                  "skupno (Fed, ECB, svetovni tehnološki cikel): vsako državo primerjamo z ostalimi v istem četrtletju, zato ostane le vpliv domače "
                  "obrestne mere."),
        "pomen": (f"Ocena je {_pp(p['b'], 3)} točke prostih mest na točko obresti (95 % interval od {sl_num(p['ci95_cr1'][0], 3)} do "
                  f"{sl_num(p['ci95_cr1'][1], 3)}), p {_p(p['p'])}: celo v nasprotni smeri od napovedi in daleč od dokaza. Obe skupini sta dosegli "
                  f"vrh v istem četrtletju. Brez katere koli od šestih držav z lastno obrestno mero ostane p nad "
                  f"{sl_num(min(x['p_wild'] for x in loo.values()), 2)}. {_verdict_sentence(v, 'G')} Val je zadel vse države hkrati, kot en skupen "
                  "sunek, ne vsako ob dvigu njene centralne banke."),
        "omejitve": (f"Le štiri države nosijo skoraj vso informacijo, najbolj Madžarska. Prosta delovna mesta niso zaposlenost. Test zanesljivo "
                     f"opazi učinek okoli {sl_num(p['mde_b'], 2)} točke, torej majhnega vpliva ne izključimo. Obrestna mera se lahko tudi sama odziva "
                     f"na domače gospodarstvo. Placebo (premešane poti obresti) je dal p < 0,05 v {sl_num(100 * pl['share_p_below_005'], 1)} % "
                     "primerov. Običajni test bi pri tem načrtu na izmišljenih podatkih zmotno našel učinek v 13-21 % primerov, zato p izračunamo s "
                     "ponovnim vzorčenjem po državah (divji bootstrap), ki se drži 5 %."),
    }


# ---------------------------------------------------------------------------------------- figures
def build_figures(results: dict) -> dict[str, go.Figure]:
    """Stream A's notebook figures (names shared with the website, so their sources rows are the same)."""
    from analysis import web_figures_a as wa
    from analysis import web_figures_b as wb
    out = {**({"4w_zaposleni": wa.fig_c2(results["C2"])} if "C2" in results else {}),
           **({"4w_porocila": wa.fig_e(results["E"])} if "E" in results else {}),
           **({"2w_drzave": wb.fig_countries(results["G"])} if "G" in results else {})}
    if "H" in results and (ROOT / "data" / "raw" / "surs_0700921S.csv").exists() and (ROOT / "data" / "raw" / "eurostat_isoc_sks_itspt.csv").exists():
        out.update({"6w_register": wa.fig_register(wa.slovenia_series())})
    for f in out.values():
        f.update_layout(height=470)
    return out


def build_hypotheses(results: dict) -> dict[str, tuple[go.Figure, dict]]:
    """Every figure of notebook 11 with its four explanation parts: Stream A's (C2, E, G, H) and Stream B's (A2, F, Slovenia)."""
    from analysis import hypotheses2_b as h2b
    v = verdicts(results)
    figs = build_figures(results)
    explain = {"4w_zaposleni": lambda: explain_c2(results["C2"], v), "4w_porocila": lambda: explain_e(results["E"], v),
               "2w_drzave": lambda: explain_g(results["G"], v), "6w_register": lambda: explain_h(results["H"], v)}
    out = {n: (f, explain[n]()) for n, f in figs.items()}
    out.update(h2b.build_figures_b({k: results[k] for k in ("A2", "F", "B1") if k in results}))
    for name in ("11a2_dohitevanje", "11f_obali"):
        if name in out:                                  # Stream B leaves the verdict to this notebook
            fig, parts = out[name]
            k = "A2" if name.startswith("11a2") else "F"
            parts = dict(parts)
            parts["pomen"] = parts["pomen"].replace("Ali je hipoteza potrjena, odloči šele popravek za vse štiri hipoteze v zvezku 11.", "").rstrip() + " " + _verdict_sentence(v, k)
            out[name] = (fig, parts)
    return out


def exploratory_markdown(results: dict) -> str:
    """Registered secondary findings that point somewhere new. They change no verdict."""
    items = []
    e = results.get("E", {}).get("secondary", {})
    if e.get("window_1"):
        items.append(f"**Napovedi se zgostijo tik ob poročilu.** Z oknom enega delovnega dne pred ali po poročilu je razmerje "
                     f"{sl_num(e['window_1']['ratio'], 1)}-kratno, s petimi dnevi {sl_num(e['window_5']['ratio'], 1)}-kratno.")
    h = results.get("H", {}).get("secondary", {})
    if h.get("slowdown"):
        items.append(f"**Slovenski IT po dvigu obresti ni upočasnil.** V letih 2022-2023 je bil delež {sl_num(h['slowdown']['mean_deviation'], 2)} "
                     "točke nad trendom 2015-2019, medtem ko so v ZDA tedaj množično odpuščali. Opisno, ne kot dokaz.")
    g = results.get("G", {}).get("secondary", {})
    if g.get("all_industries_BS"):
        items.append(f"**Tudi v vseh panogah skupaj domača obrestna mera ne napove prostih delovnih mest** (ocena "
                     f"{_pp(g['all_industries_BS']['b'], 3)}, p {_p(g['all_industries_BS']['p_wild'])}), torej IKT ni izjema.")
    if not items:
        return "*Pomožni testi niso pokazali ničesar, kar bi kazalo v novo smer.*"
    return ("Te ugotovitve niso bile glavni testi, zato **ne spremenijo nobenega sklepa**.\n\n" + "\n\n".join(f"- {x}" for x in items))
