"""Milestone 5: the decision models AHP, MAUT and DEX, exactly as registered in docs/decisions/REGISTRATION.md.

    python -m analysis.decision_models        # -> reports/decision_models_results.json, docs/decisions/odlocitev_P1.dxi, odlocitev_P2.dxi

Refuses to run unless the registration and every answer file are committed (the weights must exist before any ranking does).
Reader's explanation: docs/methods/DECISION_MODELS.md. The tree and the questionnaire's pairs come from analysis.ahp_form.
"""
from __future__ import annotations

import itertools
import json
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd

from analysis import ahp_form as form

ROOT = Path(__file__).resolve().parent.parent
DECISIONS = ROOT / "docs" / "decisions"
REGISTRATION = DECISIONS / "REGISTRATION.md"
RESULTS = ROOT / "reports" / "decision_models_results.json"
PANEL = ROOT / "data" / "processed" / "metro_panel.csv"
PEOPLE = ("jovan", "petar")
log = logging.getLogger("covid_it_data")

# ---------------------------------------------------------------------------------------- registered design (sections 1-2)
REGISTERED_METROS = ["New York", "Los Angeles", "Dallas", "Washington", "Philadelphia", "Miami", "Phoenix", "Boston", "Riverside",
                     "San Francisco", "Detroit", "Seattle", "Tampa", "San Diego", "Denver", "Baltimore", "Orlando", "Charlotte", "Portland",
                     "Pittsburgh", "Austin", "Sacramento", "Las Vegas", "Cleveland", "San Jose"]
N_ALTERNATIVES = 25
COLUMNS = {"K1": "it_growth_pct", "K2": "estab_growth_pct", "K3": None, "K4": "wage_it_2024", "K5": "median_gross_rent_acs_end",
           "K6": "hpi_growth_pct", "K7": "wfh_share_pct_acs_end", "K8": "bachelors_plus_pct_acs_end"}
CRITERIA = list(COLUMNS)
DIRECTION = {"P1": {"K1": 1, "K2": 1, "K3": 1, "K4": 1, "K5": -1, "K6": -1, "K7": 1, "K8": 1},
             "P2": {"K1": 1, "K2": 1, "K3": 1, "K4": -1, "K5": -1, "K6": -1, "K7": 1, "K8": 1}}
GROUP_OF = {c: g for g, (_, kids) in form.GROUPS.items() for c, _ in kids}
RI = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12}
CR_LIMIT = 0.10
LEVELS3 = ["slabo", "srednje", "dobro"]
LEVELS4 = ["neprimerno", "sprejemljivo", "dobro", "odlično"]


def short_name(metro_name: str) -> str:
    """"Dallas-Fort Worth-Arlington, TX" -> "Dallas"."""
    return str(metro_name).split(",")[0].split("-")[0].strip()


def alternatives(panel: pd.DataFrame, check: bool = True) -> pd.DataFrame:
    """The 25 most populous metros (ACS 2024) with every criterion published, Puerto Rico excluded; one row per metro, columns K1..K8."""
    p = panel[~panel["name"].fillna("").str.contains(", PR")].copy()
    p["K3_raw"] = 100 * p["emp_it_2024"] / p["emp_total_2024"]
    need = [c for c in COLUMNS.values() if c] + ["emp_it_2024", "emp_total_2024"]
    p = p[p[need].notna().all(axis=1)].sort_values("population_acs_end", ascending=False).head(N_ALTERNATIVES)
    out = pd.DataFrame({k: (p[c] if c else p["K3_raw"]).astype(float).to_numpy() for k, c in COLUMNS.items()},
                       index=[short_name(n) for n in p["name"]])
    out.index.name = "metro"
    out.attrs["emp_basis"] = dict(zip(out.index, p["emp_basis"]))
    out.attrs["cbsa"] = dict(zip(out.index, p["cbsa_code"].astype(str)))
    if check and list(out.index) != REGISTERED_METROS:
        raise SystemExit(f"the alternatives differ from the registered list: {list(out.index)}")
    return out


# ---------------------------------------------------------------------------------------- AHP (section 3)
def matrix(answers: dict[str, str], persona: str, node: str) -> np.ndarray:
    """The reciprocal comparison matrix of one node from one person's answers ({field: "L5" | "1" | "R3" ...})."""
    kids = next(k for n, _, k in form.nodes() if n == node)
    idx = {code: i for i, (code, _) in enumerate(kids)}
    a = np.ones((len(kids), len(kids)))
    for nd, lc, _, rc, _ in form.pairs():
        if nd == node:
            v = form.saaty(answers[form.field(persona, nd, lc, rc)])
            a[idx[lc], idx[rc]], a[idx[rc], idx[lc]] = v, 1.0 / v
    return a


def eigen(a: np.ndarray) -> dict:
    """Principal eigenvector (weights, sum 1), lambda_max, CI and CR (Saaty; CR = 0 for n <= 2)."""
    n = len(a)
    vals, vecs = np.linalg.eig(a)
    k = int(np.argmax(vals.real))
    w = np.abs(vecs[:, k].real)
    w = w / w.sum()
    lam = float(vals[k].real)
    ci = (lam - n) / (n - 1) if n > 2 else 0.0
    cr = ci / RI[n] if RI.get(n) else 0.0
    return {"w": w, "lambda_max": lam, "ci": max(ci, 0.0), "cr": max(cr, 0.0)}


def geometric_mean(mats: list[np.ndarray]) -> np.ndarray:
    """Aggregation of individual judgements: the geometric mean of each comparison (stays reciprocal)."""
    return np.exp(np.mean([np.log(m) for m in mats], axis=0))


def conflicts(a: np.ndarray, labels: list[str], top: int = 3) -> list[dict]:
    """The comparisons that disagree most with the weights (a_ij vs w_i / w_j, on a log scale): what a person sees before revising."""
    w = eigen(a)["w"]
    out = [{"pair": (labels[i], labels[j]), "answered": float(a[i, j]), "implied": float(w[i] / w[j]),
            "log_gap": float(abs(np.log(a[i, j]) - np.log(w[i] / w[j])))} for i in range(len(a)) for j in range(i + 1, len(a))]
    return sorted(out, key=lambda d: -d["log_gap"])[:top]


def weights(people: dict[str, dict], persona: str) -> dict:
    """Local weights and CR per node, per person and combined (geometric mean of the comparisons); global weights = group x local."""
    res = {"nodes": {}, "global": {}, "person_global": {}}
    for node, _, kids in form.nodes():
        labels = [k for k, _ in kids]
        mats = {name: matrix(ans[persona], persona, node) for name, ans in people.items()}
        comb = eigen(geometric_mean(list(mats.values())))
        res["nodes"][node] = {"labels": labels,
                              "combined": {"w": dict(zip(labels, comb["w"].round(6).tolist())), "cr": round(comb["cr"], 4)},
                              **{name: {"w": dict(zip(labels, (e := eigen(m))["w"].round(6).tolist())), "cr": round(e["cr"], 4)}
                                 for name, m in mats.items()}}
    for who in ["combined", *people]:
        g = {}
        for c in CRITERIA:
            group = GROUP_OF[c]
            g[c] = res["nodes"]["root"][who]["w"][group] * res["nodes"][group][who]["w"][c]
        s = sum(g.values())
        g = {c: v / s for c, v in g.items()}
        (res["global"].update(g) if who == "combined" else res["person_global"].__setitem__(who, g))
    return res


# ---------------------------------------------------------------------------------------- MAUT (section 4)
def utilities(x: pd.DataFrame, direction: dict[str, int], ranks: bool = False) -> pd.DataFrame:
    """Linear utility in [0, 1] between the worst and the best alternative (registered); ranks=True: evenly spaced by rank (check 6)."""
    out = {}
    for c in CRITERIA:
        v = x[c] * direction[c]
        if ranks:
            r = v.rank(method="average")
            out[c] = (r - 1) / (len(v) - 1)
        else:
            span = v.max() - v.min()
            out[c] = (v - v.min()) / span if span > 0 else pd.Series(0.5, index=v.index)
    return pd.DataFrame(out, index=x.index)


def maut(x: pd.DataFrame, direction: dict[str, int], w: dict[str, float], ranks: bool = False) -> pd.DataFrame:
    """Total utility U = sum of weight x utility; columns: one contribution per criterion, U, rank (1 = best)."""
    u = utilities(x, direction, ranks)
    contrib = u.mul(pd.Series(w))
    out = contrib.copy()
    out["U"] = contrib.sum(axis=1)
    out["rank"] = out["U"].rank(ascending=False, method="min").astype(int)
    return out.sort_values("U", ascending=False)


# ---------------------------------------------------------------------------------------- DEX (section 5)
def tertiles(x: pd.DataFrame, direction: dict[str, int]) -> pd.DataFrame:
    """Each criterion in three classes by the tertiles of the alternatives, in the persona's direction: 0 slabo, 1 srednje, 2 dobro."""
    n = len(x)
    out = {}
    for c in CRITERIA:
        r = (x[c] * direction[c]).rank(method="average")
        out[c] = np.clip(np.floor(3 * (r - 1) / n), 0, 2).astype(int)
    return pd.DataFrame(out, index=x.index)


def to_level(m: float, levels: int) -> int:
    """Weighted mean of input classes (0..2) -> output class, with the registered cut points."""
    m = round(float(m), 2)
    if levels == 3:
        return 0 if m <= 0.66 else 1 if m <= 1.33 else 2
    return 0 if m <= 0.5 else 1 if m <= 1.0 else 2 if m <= 1.5 else 3


def rule_table(local_w: dict[str, float], levels: int) -> dict[tuple[int, ...], int]:
    """Every combination of the inputs' classes (0..2) -> output class, by the registered rule (before vetoes)."""
    keys = list(local_w)
    w = np.array([local_w[k] for k in keys])
    w = w / w.sum()
    return {combo: to_level(float(np.dot(w, combo)), levels) for combo in itertools.product(range(3), repeat=len(keys))}


def apply_vetoes(root: int, groups: dict[str, int], persona: str) -> tuple[int, list[str]]:
    """Registered vetoes: a weak job market caps the result at sprejemljivo (both personas); for P1 weak money does too."""
    why = []
    if groups["trg"] == 0 and root > 1:
        why.append("trg dela slabo")
    if persona == "P1" and groups["denar"] == 0 and root > 1:
        why.append("denar slabo")
    return (min(root, 1) if why else root), why


def dex_tables(w: dict, persona: str) -> dict:
    """The decision tables of the persona's DEX model (group nodes 3 values, root 4 values), from the combined local AHP weights."""
    tables = {g: rule_table(w["nodes"][g]["combined"]["w"], 3) for g in form.GROUPS}
    root = rule_table(w["nodes"]["root"]["combined"]["w"], 4)
    root_v = {}
    for combo, v in root.items():
        root_v[combo] = apply_vetoes(v, dict(zip(form.GROUPS, combo)), persona)[0]
    tables["root"] = root_v
    tables["root_before_veto"] = root
    return tables


def dex(x: pd.DataFrame, persona: str, w: dict) -> pd.DataFrame:
    """Class of every criterion, group and the root for every alternative; `veto` names a veto that lowered the root."""
    cls = tertiles(x, DIRECTION[persona])
    tables = dex_tables(w, persona)
    rows = []
    for metro, r in cls.iterrows():
        g = {grp: tables[grp][tuple(int(r[c]) for c, _ in kids)] for grp, (_, kids) in form.GROUPS.items()}
        before = tables["root_before_veto"][tuple(g[k] for k in form.GROUPS)]
        root, why = apply_vetoes(before, g, persona)
        rows.append({"metro": metro, **{c: int(r[c]) for c in CRITERIA}, **g, "root": root, "root_before_veto": before, "veto": ", ".join(why)})
    return pd.DataFrame(rows).set_index("metro")


def dxi(x: pd.DataFrame, persona: str, w: dict, cls: pd.DataFrame | None = None) -> str:
    """The persona's DEX model as a DEXi file (XML), with the alternatives' classes, so it can be opened and evaluated in DEXi.
    Decision tables are written as DEXi's FUNCTION/LOW strings: one digit per combination, the first input changing slowest."""
    cls = dex(x, persona, w) if cls is None else cls
    tables = dex_tables(w, persona)
    name_of = {c: f"{c} {lab}" for c, lab in [(c, l) for g in form.GROUPS.values() for c, l in g[1]]}

    def scale(levels, ind):
        vals = []
        for i, v in enumerate(levels):
            grp = "<GROUP>BAD</GROUP>" if i == 0 else "<GROUP>GOOD</GROUP>" if i == len(levels) - 1 else ""
            vals.append(f"{ind}  <SCALEVALUE><NAME>{escape(v)}</NAME>{grp}</SCALEVALUE>")
        return f"{ind}<SCALE>\n" + "\n".join(vals) + f"\n{ind}</SCALE>"

    def options(col, ind):
        return "\n".join(f"{ind}<OPTION>{int(v)}</OPTION>" for v in cls[col])

    def low(table, n_inputs):
        return "".join(str(table[c]) for c in itertools.product(range(3), repeat=n_inputs))

    parts = []
    for g, (gname, kids) in form.GROUPS.items():
        leaves = "\n".join(f"      <ATTRIBUTE>\n        <NAME>{escape(name_of[c])}</NAME>\n{scale(LEVELS3, '        ')}\n"
                           f"{options(c, '        ')}\n      </ATTRIBUTE>" for c, _ in kids)
        parts.append(f"    <ATTRIBUTE>\n      <NAME>{escape(gname)}</NAME>\n{scale(LEVELS3, '      ')}\n"
                     f"      <FUNCTION>\n        <LOW>{low(tables[g], len(kids))}</LOW>\n      </FUNCTION>\n"
                     f"{options(g, '      ')}\n{leaves}\n    </ATTRIBUTE>")
    pname = form.PERSONAS[persona][0]
    alts = "\n".join(f"  <OPTION>{escape(m)}</OPTION>" for m in cls.index)
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<DEXi>\n  <VERSION>5.05</VERSION>\n'
            f"  <CREATED>{datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}</CREATED>\n"
            f"  <NAME>Primernost mesta za delo v IT ({escape(pname)})</NAME>\n"
            f"  <DESCRIPTION>Milestone 5, docs/decisions/REGISTRATION.md; tabele iz utezi AHP, z vetoji</DESCRIPTION>\n{alts}\n  <SETTINGS/>\n"
            f"  <ATTRIBUTE>\n    <NAME>Primernost</NAME>\n{scale(LEVELS4, '    ')}\n"
            f"    <FUNCTION>\n      <LOW>{low(tables['root'], 3)}</LOW>\n    </FUNCTION>\n{options('root', '    ')}\n"
            + "\n".join(parts) + "\n  </ATTRIBUTE>\n</DEXi>\n")


# ---------------------------------------------------------------------------------------- checks (section 6)
def rescale(w: dict[str, float], k: str, new: float) -> dict[str, float]:
    """Set criterion k's weight to `new` and rescale the others so the weights still sum to 1 (their ratios unchanged)."""
    rest = 1 - w[k]
    out = {c: (v * (1 - new) / rest if rest > 0 else (1 - new) / (len(w) - 1)) for c, v in w.items() if c != k}
    out[k] = new
    return out


def one_at_a_time(x, direction, w, change: float = 0.5) -> dict:
    """Each weight -50 % and +50 % (others rescaled): does the top 3 change? And the smallest change of one weight that changes the leader."""
    base = maut(x, direction, w)
    top3, first = list(base.index[:3]), base.index[0]
    rows = []
    for c in CRITERIA:
        for f in (1 - change, 1 + change):
            r = maut(x, direction, rescale(w, c, min(w[c] * f, 0.999)))
            rows.append({"criterion": c, "factor": f, "top3": list(r.index[:3]), "top3_same": list(r.index[:3]) == top3,
                         "first": r.index[0]})
    u = utilities(x, direction)[CRITERIA].to_numpy()
    names = list(x.index)
    smallest = None
    for c in CRITERIA:                       # the smallest change of this one weight (others rescaled) that gives a different leader
        for d in np.arange(0.001, 1.0, 0.001):
            hits = []
            for sign in (1, -1):
                new = w[c] + sign * d
                if 0 <= new < 1:
                    ww = rescale(w, c, new)
                    lead = names[int(np.argmax(u @ np.array([ww[k] for k in CRITERIA])))]
                    if lead != first:
                        hits.append((sign, new, lead))
            if hits:
                sign, new, lead = hits[0]
                if smallest is None or d < abs(smallest["change"]):
                    smallest = {"criterion": c, "change": round(float(sign * d), 3), "from": round(w[c], 4), "to": round(float(new), 4),
                                "new_first": lead}
                break
    return {"rows": rows, "top3_always_same": all(r["top3_same"] for r in rows), "smallest_change_of_leader": smallest}


def dirichlet(x, direction, w, n: int = 10_000, concentration: float = 50.0, seed: int = 0) -> pd.DataFrame:
    """Weights drawn around the AHP weights (Dirichlet, alpha = concentration x weights): share of draws first and in the top 3."""
    rng = np.random.default_rng(seed)
    u = utilities(x, direction)[CRITERIA].to_numpy()
    alpha = concentration * np.array([w[c] for c in CRITERIA])
    draws = rng.dirichlet(alpha, n)
    scores = draws @ u.T
    order = np.argsort(-scores, axis=1)
    first = np.bincount(order[:, 0], minlength=len(x)) / n
    top3 = np.array([(order[:, :3] == i).any(axis=1).mean() for i in range(len(x))])
    return pd.DataFrame({"first": first, "top3": top3}, index=x.index).sort_values(["first", "top3"], ascending=False)


def spearman(a: pd.Series, b: pd.Series) -> float:
    from scipy.stats import spearmanr
    return float(spearmanr(a.loc[b.index], b).statistic)


def maut_class(u: float) -> int:
    """MAUT's total utility on DEX's root scale (2 x U is the continuous analogue of DEX's weighted mean of classes)."""
    return to_level(2 * u, 4)


# ---------------------------------------------------------------------------------------- answers and the run
def load_answers(people=PEOPLE, folder: Path = DECISIONS) -> tuple[dict, dict]:
    """(answers used, revisions): each person's answers, with the nodes of `odgovori_<name>_popravek.json` (if any) replacing the originals.
    The revision file lists the revised nodes; the original answers stay in `odgovori_<name>.json` and are reported too."""
    used, revised = {}, {}
    for name in people:
        orig = json.loads((folder / f"odgovori_{name}.json").read_text(encoding="utf-8"))["answers"]
        ans = {p: dict(d) for p, d in orig.items()}
        rev_file = folder / f"odgovori_{name}_popravek.json"
        if rev_file.exists():
            rev = json.loads(rev_file.read_text(encoding="utf-8"))
            for p, d in rev["answers"].items():
                ans[p].update(d)
            revised[name] = {"nodes": rev["nodes"], "original": orig}
        used[name] = ans
    return used, revised


def _committed(paths: list[Path]) -> list[str]:
    """Files that are not committed, or have uncommitted changes."""
    bad = []
    for p in paths:
        rel = str(p.relative_to(ROOT))
        r = subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], cwd=ROOT, capture_output=True, text=True)
        d = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT, capture_output=True, text=True)
        if not r.stdout.strip() or d.stdout.strip():
            bad.append(rel)
    return bad


def run(panel: pd.DataFrame | None = None, people: dict | None = None, revised: dict | None = None) -> dict:
    if panel is None:
        panel = pd.read_csv(PANEL, dtype={"cbsa_code": str})
    if people is None:
        people, revised = load_answers()
    x = alternatives(panel)
    out = {"alternatives": x.round(4).reset_index().to_dict(orient="records"), "emp_basis": x.attrs["emp_basis"],
           "revisions": {k: v["nodes"] for k, v in (revised or {}).items()}, "personas": {}}
    for persona in form.PERSONAS:
        d = DIRECTION[persona]
        w = weights(people, persona)
        m = maut(x, d, w["global"])
        dx = dex(x, persona, w)
        res = {"weights": w, "maut": m.round(6).reset_index().to_dict(orient="records"),
               "dex": dx.reset_index().to_dict(orient="records"),
               "dex_tables": {k: {"".join(map(str, c)): v for c, v in t.items()} for k, t in dex_tables(w, persona).items()},
               "one_at_a_time": one_at_a_time(x, d, w["global"]),
               "dirichlet": dirichlet(x, d, w["global"]).round(4).reset_index().to_dict(orient="records")}
        per = {name: maut(x, d, gw) for name, gw in w["person_global"].items()}
        res["by_person"] = {name: list(r.index) for name, r in per.items()}
        names = list(per)
        res["spearman_people"] = spearman(per[names[0]]["U"], per[names[1]]["U"]) if len(names) == 2 else None
        if revised:   # the same with everyone's original answers, so both versions are reported (registration, section 3)
            orig_people = {n: (revised[n]["original"] if n in revised else a) for n, a in people.items()}
            wo = weights(orig_people, persona)
            mo = maut(x, d, wo["global"])
            res["original_answers"] = {"weights": wo["global"], "ranking": list(mo.index),
                                       "spearman_with_primary": spearman(m["U"], mo["U"])}
        mr = maut(x, d, w["global"], ranks=True)
        res["rank_utilities"] = {"ranking": list(mr.index), "spearman_with_primary": spearman(m["U"], mr["U"])}
        agree = pd.DataFrame({"maut_rank": m["rank"], "maut_class": m["U"].map(maut_class), "dex_class": dx["root"], "veto": dx["veto"]})
        agree["gap"] = (agree["maut_class"] - agree["dex_class"]).abs()
        res["maut_vs_dex"] = {"table": agree.sort_values("maut_rank").reset_index().to_dict(orient="records"),
                              "disagree_by_more_than_one": list(agree.index[agree["gap"] > 1]),
                              "spearman_U_vs_dex": spearman(m["U"], dx["root"].astype(float))}
        out["personas"][persona] = res
        (DECISIONS / f"odlocitev_{persona}.dxi").write_text(dxi(x, persona, w, dx), encoding="utf-8")
    return out


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    people, revised = load_answers()
    files = [REGISTRATION] + [DECISIONS / f"odgovori_{n}.json" for n in PEOPLE] + \
            [DECISIONS / f"odgovori_{n}_popravek.json" for n in revised]
    bad = _committed(files)
    if bad:
        raise SystemExit(f"commit these first (the weights must exist before any ranking): {bad}")
    res = run(people=people, revised=revised)
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    for p, r in res["personas"].items():
        top = [f"{d['metro']} {d['U']:.3f}" for d in r["maut"][:5]]
        log.info("%s top 5: %s | first in %.0f %% of draws", p, ", ".join(top), 100 * r["dirichlet"][0]["first"])
    log.info("wrote %s", RESULTS)


if __name__ == "__main__":
    main()
