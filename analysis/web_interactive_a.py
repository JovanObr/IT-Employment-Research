"""Data for the interactive elements of Stream A (web/interactive/a/*.json). Rules: web/CONTRACT.md, "Interactive elements".

    python -m analysis.web_interactive_a     # needs the same local data as analysis.web_figures_a (about a minute)

Only aggregates leave this module, as for figures: counts per month and step, counts per month and business-day offset, and for E's
simulation the 708 per-announcement chances p_i (rounded, with no company, date or order that could identify an announcement; sorted).
Every number is checked against the registered results in reports/ before it is written: a mismatch stops the export.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "interactive" / "a"
REPORTS = ROOT / "reports"
log = logging.getLogger("covid_it_data")

# The steps of the registered E sample (analysis.hypotheses2_a), in order, as the page shows them (what each step keeps). A tracker row's
# stage is the number of rules it passes: 0 = removed by the first rule ... 4 = passes all four (in the test sample).
STEPS = ["vse napovedi na seznamu Layoffs.fyi", "podjetje je na ameriški borzi", "ena napoved na podjetje in dan",
         "od 11. 3. 2020 do 30. 6. 2026", "znan koledar poročil (vsaj 3 v letu)"]
SPAN = 15            # offsets shown on the heartbeat; farther ones are collected at the edges (offset = +-(SPAN + 1))


def _stages(ev: pd.DataFrame, matches: pd.DataFrame, rel: dict) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """One row per tracker row: its month and the step at which the registered rules remove it (0-3), or 4 if it is in the sample,
    plus, for the sample, its business-day offset from the nearest release. Mirrors analysis.hypotheses2_a.announcements and
    event_table; run() checks that the counts equal theirs."""
    from analysis import hypotheses2_a as h2
    from analysis.web_figures_a import _bday_offset
    ev = ev.reset_index(drop=True).assign(row=lambda d: np.arange(len(d)))
    ev["month"] = pd.to_datetime(ev["date"], errors="coerce").dt.to_period("M").astype(str)
    stage = np.zeros(len(ev), int)                                   # 0: not matched to an SEC filer
    matched = ev["company"].isin(matches["layoffs_company"].dropna()).to_numpy()
    stage[matched] = 1                                               # 1: matched, but a repeat of the same (company, day)
    m = ev.merge(matches[["layoffs_company", "cik"]].dropna(), left_on="company", right_on="layoffs_company")
    m = m.assign(day=pd.to_datetime(m["date"], errors="coerce").dt.normalize(), cik=lambda x: x["cik"].astype(int)).dropna(subset=["day"])
    first = m.drop_duplicates(["cik", "day"])
    stage[first["row"].to_numpy()] = 2                               # 2: one announcement per (company, day), outside the period
    inper = first[(first["day"] >= pd.Timestamp(h2.E_START)) & (first["day"] <= pd.Timestamp(h2.E_END))]
    stage[inper["row"].to_numpy()] = 3                               # 3: in the period, release calendar unknown
    sample, exp, cache = [], np.zeros(2 * SPAN + 1), {}
    for e in inper.itertuples(index=False):
        d = h2._bday(e.day)
        y = int(d.astype("datetime64[Y]").astype(int) + 1970)
        rels = [r for r in rel.get(int(e.cik), []) if int(r[:4]) in (y - 1, y, y + 1)]
        if sum(int(r[:4]) == y for r in rels) < h2.E_MIN_RELEASES:
            continue
        w = h2.window_days(rels, y)
        brels = [h2._bday(r) for r in rels]
        k = _bday_offset(np.datetime64(e.day.date()), brels)
        if (int(e.cik), y) not in cache:              # expected count by offset, as in analysis.web_figures_a.e_timing
            days = np.arange(np.datetime64(f"{y}-01-01"), np.datetime64(f"{y + 1}-01-01"))
            days = days[np.is_busday(days)]
            ks = np.array([_bday_offset(x, brels) for x in days])
            inside = np.abs(ks) <= SPAN
            cache[(int(e.cik), y)] = np.bincount(ks[inside] + SPAN, minlength=2 * SPAN + 1) / len(days)
        exp += cache[(int(e.cik), y)]
        sample.append({"row": e.row, "month": e.month, "near": int(d in w), "p": len(w) / h2.business_days(y), "offset": k})
    s = pd.DataFrame(sample, columns=["row", "month", "near", "p", "offset"])
    stage[s["row"].to_numpy()] = 4                                   # 4: in the test sample
    ev["stage"] = stage
    return ev[["month", "stage"]], s, exp


def e_data() -> dict:
    """Both E elements' data from the local files, checked against the registered result (reports/hypotheses2_a_results.json)."""
    from analysis import causes as cs
    from analysis import hypotheses2_a as h2
    d = cs.load_inputs()
    ev, matches = d["events"], d["matches"]
    ann = h2.announcements(ev, matches)
    rel = h2.load_releases(sorted(ann["cik"].unique()))
    rows, s, exp = _stages(ev, matches, rel)
    reg = json.loads((REPORTS / "hypotheses2_a_results.json").read_text(encoding="utf-8"))["E"]
    reg = reg.get("primary", reg)
    t = h2.event_table(ann, rel)
    checks = {"sample size": (len(s), len(t), reg["n"]), "observed near": (int(s["near"].sum()), int(t["near"].sum()), reg["observed"]),
              "expected near": (round(float(s["p"].sum()), 6), round(float(t["p"].sum()), 6), round(reg["expected"], 6))}
    bad = {k: v for k, v in checks.items() if len(set(v)) != 1}
    if bad:
        raise SystemExit(f"interactive E data does not match the registered result: {bad}")
    n_near_by_offset = int((s["offset"].abs() <= h2.E_WINDOW).sum())
    if n_near_by_offset != reg["observed"]:
        raise SystemExit(f"offsets within +-{h2.E_WINDOW} ({n_near_by_offset}) differ from the registered near count ({reg['observed']})")
    months = pd.period_range(rows["month"].dropna().min(), rows["month"].dropna().max(), freq="M").astype(str).tolist()
    by_step = (rows.dropna(subset=["month"]).groupby(["month", "stage"]).size().unstack(fill_value=0)
               .reindex(index=months, columns=range(5), fill_value=0))
    off = s.assign(o=s["offset"].clip(-SPAN - 1, SPAN + 1))
    by_off = off.groupby(["month", "o"]).size()
    funnel = [int(len(rows))] + [int((rows["stage"] > k).sum()) for k in range(4)]
    story = {"months": months, "steps": STEPS, "funnel": funnel, "undated": int(rows["month"].isna().sum()),
             "by_month_step": by_step.to_numpy().tolist(),
             "sample_by_month_offset": [[m, int(o), int(n)] for (m, o), n in by_off.items()],
             "span": SPAN, "window": h2.E_WINDOW, "observed_near": int(reg["observed"]), "expected_near": round(float(reg["expected"]), 2),
             "expected_by_offset": np.round(exp, 3).tolist()}
    p = np.sort(np.round(s["p"].to_numpy(float), 4))
    sim = {"p": p.tolist(), "observed": int(reg["observed"]), "expected": round(float(s["p"].sum()), 2),
           "sd": round(float(np.sqrt((s["p"] * (1 - s["p"])).sum())), 3), "n": int(len(s)), "n_sim_registered": 10000,
           "p_value": reg.get("p"), "window": h2.E_WINDOW, "mean_window_share": round(float(s["p"].mean()), 4),
           "near_by_offset": [int((s["offset"] == k).sum()) for k in range(-h2.E_WINDOW, h2.E_WINDOW + 1)]}
    return {"e_pike": story, "e_simulacija": sim}


def h_data() -> dict:
    """H's null model, as registered and run (reports/hypotheses3_a_results.json): AR(1) noise, 36 months, d = mean(25-36) - mean(1-12);
    and the register's monthly share 2021-2023 (the same numbers as the 6w_register chart), checked against the registered yearly means."""
    from analysis import hypotheses3_a as h3
    from collectors.common import RAW
    r = json.loads((REPORTS / "hypotheses3_a_results.json").read_text(encoding="utf-8"))["H"]
    pr, noise = r["primary"], r["placebo"]
    s = h3.share_series(pd.read_csv(RAW / "surs_0700921S.csv", parse_dates=["month"]))["s"]
    months = s[(s.index.year >= h3.BASE) & (s.index.year <= h3.TARGET)]
    if len(months) != 36 or abs(months.iloc[:12].mean() - pr["mean_base"]) > 1e-9 or abs(months.iloc[24:].mean() - pr["mean_target"]) > 1e-9:
        raise SystemExit("interactive H data does not match the registered yearly means")
    return {"real_months": [round(float(v), 4) for v in months], "phi": noise["phi"], "sd": noise["sd"], "d": pr["d"],
            "null_sd": pr["null_sd"], "mean_base": pr["mean_base"], "mean_target": pr["mean_target"], "n_sim_registered": pr["n_sim"], "p_value": pr["p"], "base": 2021, "target": 2023,
            "survey_change": pr.get("survey_change")}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    OUT.mkdir(parents=True, exist_ok=True)
    e = e_data()
    out = {"e_pike": e["e_pike"], "e_simulacija": e["e_simulacija"], "h_simulacija": h_data()}
    for name, data in out.items():
        (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log.info("wrote %s", OUT / f"{name}.json")
    f = e["e_pike"]["funnel"]
    log.info("E funnel %s; sample %d, near %d, expected %.2f (sd %.2f); H d %.4f, noise sd %.4f (%.1f noise sds)", f,
             e["e_simulacija"]["n"], e["e_simulacija"]["observed"], e["e_simulacija"]["expected"], e["e_simulacija"]["sd"],
             out["h_simulacija"]["d"], out["h_simulacija"]["null_sd"], out["h_simulacija"]["d"] / out["h_simulacija"]["null_sd"])


if __name__ == "__main__":
    main()
