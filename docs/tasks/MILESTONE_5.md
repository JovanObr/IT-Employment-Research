# Milestone 5: decision models (AHP, MAUT, DEX)

Written 2026-12-12. The milestone asks for at least one of MAUT, DEX or AHP; we use **all three**, each for what it does best, on one decision
our data describe well: **which of the 25 largest US metros is the best place for IT work**, for two viewpoints (an IT professional and an IT
company). The design is fixed in `docs/decisions/REGISTRATION.md` before anyone sees a ranking; the full explanation for readers is
`docs/methods/DECISION_MODELS.md`. It also goes into the final presentation as one new chapter.

## How the three fit together
```
questionnaire (John, Petar)  ->  AHP: weights + consistency  ->  MAUT: utilities x weights = ranking  ->  sensitivity
                                                         \->  DEX: categories + rules (+ vetoes) = class  ->  compare with MAUT
```
Criteria tree (the same in all three): **Trg dela** (K1 IT employment growth, K2 IT establishment growth, K3 IT share of jobs),
**Denar** (K4 IT wage, K5 rent, K6 house-price growth), **Okolje** (K7 work from home, K8 degree share). Data: all from files we already have
(`data/processed/metro_panel.csv`); **no new downloads.**

## Status (2026-12-14)
Steps 1-5, 7 and 8 done: registration committed 12 Dec; questionnaires filled 14 Dec (Petar revised four inconsistent nodes); models run
(`reports/decision_models_results.json`); notebook `notebooks/12_odlocanje_SL.ipynb` (+ `reports/12_odlocanje_SL.html`); results in
`docs/methods/DECISION_MODELS.md`; chapter `web/chapters/06c_kam/` with the interactive element `odlocanje`. Open: step 6 (DEXi check, optional,
Petar) and step 9 (rehearsal). Optional polish for Petar: `docs/tasks/PETAR_OPTIONAL.md`.

## Order (the order matters: weights before rankings)
| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Read and agree on `docs/decisions/REGISTRATION.md`; commit it (that commit is the registration) | both read, John commits | committed and pushed |
| 2 | Fill in the questionnaire `docs/decisions/vprasalnik_AHP.pdf` **alone**, without looking at the other's answers or at metro data | both | two filled PDFs in `docs/decisions/` (`vprasalnik_AHP_jovan.pdf`, `vprasalnik_AHP_petar.pdf`) |
| 3 | Read the answers into `docs/decisions/odgovori_jovan.json`, `odgovori_petar.json`; consistency check; anyone above CR 0.10 revises only that node | A (code), each person for their own revision | both answer files committed |
| 4 | Code: AHP, MAUT, DEX, sensitivity, .dxi export; tests on textbook and invented data | A | `pytest` green, synthetic checks pass |
| 5 | One real run: `python -m analysis.decision_models` -> `reports/decision_models_results.json` | A | results committed |
| 6 | Optional check in the DEXi program: open `docs/decisions/odlocitev_P1.dxi` and `odlocitev_P2.dxi`, evaluate the 25 metros, compare with the code | B (Petar) | one line in `docs/STATUS.md`: same classes or the differences |
| 7 | Notebook `notebooks/12_odlocanje_SL.ipynb`; `docs/methods/DECISION_MODELS.md` results sections | A | notebook runs end to end |
| 8 | Presentation chapter `web/chapters/06c_kam/` (after "Kje?" and the Slovenian deep dive, before the summary): criteria tree, ranking for both personas, "change the weights yourself" (interactive), DEX next to MAUT | A writes, B reviews | `web_build --check` clean, every screen one window at 1366x768 |
| 9 | Rehearsal with the timer | both | time known (see below) |

## Time in the talk
The new chapter is planned at 1.5 minutes, which brings the talk to 17 minutes (the build's hard limit). We decided not to cut anything yet
(2026-12-12) and to see at the rehearsal whether the talk fits 15 minutes anyway.

## Brief for Petar (Stream B)
- Your part: read the registration (step 1), fill in the questionnaire alone (step 2), and, if you have DEXi installed, the DEXi check (step 6).
  Review the new chapter when it exists (step 8).
- Same agreement as for the final presentation: your agent proposes changes and asks you first; nothing in your chapters changes.
- Please do not look at metro values (rents, wages, growth) before filling in the questionnaire: the weights must be your own judgement,
  not a reaction to the numbers.

## Decision log
- 2026-12-14: Petar's four inconsistent nodes revised before any ranking; results: P1 San Francisco, San Jose, Austin (DEX vetoes SF and SJ to "sprejemljivo"); P2 Denver, Charlotte, Austin.
- 2026-12-12: all three models (AHP for weights, MAUT for the ranking, DEX as a qualitative cross-check); US metros only; two personas;
  questionnaire as a fillable PDF; no time cut for now.
