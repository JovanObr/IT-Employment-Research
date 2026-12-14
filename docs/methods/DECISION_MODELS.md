# Decision models in this project: AHP, MAUT and DEX

How and where the project uses the three multi-criteria decision models of milestone 5. This is the reader's document: what each model
is, why it is used, how the three connect, exactly which data and code they use, where the results appear, and what they can and cannot say.
The binding design (written before any result) is `docs/decisions/REGISTRATION.md`; the plan and work split are `docs/tasks/MILESTONE_5.md`.

**Status (2026-12-14):** design registered; both questionnaires filled in; Petar revising four inconsistent nodes; code and tests done; results and presentation chapter not yet done. Sections marked
*(after the run)* are filled in from `reports/decision_models_results.json` once the model has run.

---

## 1. Why decision models, and why this decision

The rest of the project describes what happened to IT work after COVID-19: where it grew, where it shrank, who was laid off and why. A
decision model asks the practical question that follows: **given all that, where would you go?** That question has no single right answer,
because the criteria pull against each other: the metros where IT grew fastest are not the ones with the highest wages, and the highest
wages come with the highest rents. Multi-criteria decision models exist for exactly this: they make the trade-offs explicit and show how
the answer depends on what the decision maker cares about.

The decision is made among **the 25 largest US metro areas** (the most populous ones for which every criterion is published), for two
viewpoints:
- **P1, strokovnjak IT:** an IT professional choosing where to live and work;
- **P2, IT podjetje:** an IT services company choosing where to open an office.

The data are the ones the geography part of the project already uses (chapter 6, notebook 02): no new downloads.

## 2. The criteria tree

All three models share one tree, so their answers can be compared:

```
Primernost mesta za delo v IT
├── Trg dela (job market)
│   ├── K1 rast zaposlenosti v IT 2019-2024          (%)        QCEW, metro panel: it_growth_pct
│   ├── K2 rast števila IT podjetij 2019-2024         (%)        QCEW: estab_growth_pct
│   └── K3 delež IT med vsemi zaposlenimi 2024        (%)        QCEW: emp_it_2024 / emp_total_2024
├── Denar (money)
│   ├── K4 povprečna tedenska plača v IT 2024         (USD)      QCEW: wage_it_2024
│   ├── K5 mediana najemnine 2024                     (USD/mes.) Census ACS 5-year: median_gross_rent_acs_end
│   └── K6 rast cen stanovanj 2019-2024               (%)        FHFA house price index: hpi_growth_pct
└── Okolje (people and place)
    ├── K7 delež zaposlenih, ki delajo od doma, 2024  (%)        Census ACS: wfh_share_pct_acs_end
    └── K8 delež z vsaj visokošolsko izobrazbo, 2024  (%)        Census ACS: bachelors_plus_pct_acs_end
```
"IT" is NAICS 5415 (IT consulting and contract services), as everywhere in the project. Directions: more is better for every criterion except
rent and house-price growth (less is better for both personas) and the wage, which is good for the professional (P1) and a cost for the
company (P2). The reasons for each criterion and direction are in the registration, section 2.

## 3. The three models, and what each one does here

### 3.1 AHP (Analytic Hierarchy Process): the weights
**What it is.** Saaty's method (1980) for turning judgements into weights. Instead of asking "how much does rent matter, from 0 to 100?",
which people answer badly, it asks pairs: "for this persona, is rent more important than the wage, and how much?", on a scale from 1 (equally
important) to 9 (extremely more important). The answers fill a reciprocal matrix A (a_ij = how much more important i is than j; a_ji = 1/a_ij).
The weights are the principal eigenvector of A, normalised to sum to 1.

**Consistency.** If you say rent matters 3 times more than wages, and wages 3 times more than house prices, you should say rent matters
about 9 times more than house prices. AHP measures how far the answers are from such consistency: CI = (lambda_max - n) / (n - 1) and the
consistency ratio CR = CI / RI, with RI the average CI of random matrices (0.58 for n = 3). **CR above 0.10 means the answers contradict each
other;** the person is shown which pairs conflict and may revise that node (before any ranking exists).

**How it is used here.**
- The questionnaire `docs/decisions/vprasalnik_AHP.pdf` (Slovenian, fillable or printable): per persona 10 comparisons (3 between the groups,
  3 within Trg dela, 3 within Denar, 1 within Okolje), 20 per person. Built by `analysis/ahp_form.py` (`python -m analysis.ahp_form build`).
- John and Petar fill it in **alone and before seeing any metro data**; the answers are read with `python -m analysis.ahp_form read FILE.pdf
  name` into `docs/decisions/odgovori_<name>.json`.
- Weights are computed per node and per person; the two people are combined by the **geometric mean of each comparison** (the standard way
  to aggregate individual judgements in AHP), then the eigenvector of the combined matrix.
- The **global weight** of a criterion = weight of its group x its weight within the group.

### 3.2 MAUT (Multi-Attribute Utility Theory): the ranking
**What it is.** The approach of Keeney and Raiffa (1976): each alternative's value on each criterion is turned into a **utility** between 0
(worst) and 1 (best), and the total utility is a weighted sum. It assumes the criteria are preferentially independent (how much you value
one does not depend on the level of another), which the tree was built to respect.

**How it is used here.**
- Utility per criterion: linear between the worst and the best of the 25 metros, in the persona's direction:
  u = (x - min) / (max - min) for "more is better", u = (max - x) / (max - min) for "less is better".
- Total utility U = sum of global weight x utility; the ranking is by U, separately for P1 and P2.
- Each metro's bar is split into the contribution of each criterion, so it is visible *why* a metro ranks where it does.

**Robustness checks** (registration, section 6): each weight -50 % and +50 % one at a time; 10,000 random weight vectors around the AHP
weights (how often each metro is first and in the top 3); John's and Petar's own weights separately; utilities from ranks instead of values.

### 3.3 DEX (Decision EXpert): the qualitative cross-check
**What it is.** A qualitative multi-criteria method developed at the Jožef Stefan Institute (Bohanec and Rajkovič, 1990) and implemented
in the program DEXi. Every attribute takes a few **words** instead of numbers ("slabo, srednje, dobro"), and every node of the tree has a
**decision table** of if-then rules that says what each combination of its inputs gives. It is transparent (every rule can be read and
argued with) and can express things a weighted sum cannot, such as a **veto**: a bad value on one criterion that no good value elsewhere
can make up for.

**How it is used here.**
- Scales: each criterion is cut into three classes by the tertiles of the 25 metros (in the persona's direction); group nodes have the same
  three values; the root, **primernost**, has four: neprimerno, sprejemljivo, dobro, odlično.
- Rules: each decision table is generated by one rule fixed in the registration: the weighted mean of the input classes (with the
  persona's AHP weights within that node) mapped to the output scale. On top of that, **two vetoes**: a weak job market (Trg dela = slabo)
  caps primernost at sprejemljivo for both personas; for the professional, weak money (Denar = slabo) does the same.
- The models are exported as DEXi files `docs/decisions/odlocitev_P1.dxi` and `odlocitev_P2.dxi` (one per persona), so they can be opened in DEXi; the code's evaluation must give the
  same classes as DEXi.
- **Comparison with MAUT:** if both models put the same metros at the top, the result does not hinge on the exact numbers or on the
  linear utilities; where they disagree, the reason (usually a veto or a metro near a tertile edge) is named.

### 3.4 How the three connect
```
questionnaire  ->  AHP  ->  weights (+ consistency)  ->  MAUT  ->  ranking (+ sensitivity)
                                  \                                   \
                                   ->  DEX rule tables (+ vetoes)  ->  classes  ->  compared with the MAUT ranking
```
AHP supplies the one thing the data cannot: how much each criterion matters to each persona. MAUT uses the full numeric detail of the
data. DEX checks the answer with a different logic (classes and rules, including vetoes) and is readable rule by rule.

## 4. Where it lives

| What | Where |
|---|---|
| Design, fixed before any result | `docs/decisions/REGISTRATION.md` (commit = registration) |
| Plan, order of steps, work split | `docs/tasks/MILESTONE_5.md` |
| Questionnaire (blank) and how it is built and read | `docs/decisions/vprasalnik_AHP.pdf`, `analysis/ahp_form.py` |
| Filled questionnaires and answers | `docs/decisions/vprasalnik_AHP_<name>.pdf`, `docs/decisions/odgovori_<name>.json`; a revision of inconsistent nodes: `vprasalnik_AHP_popravek_<name>.pdf`, `odgovori_<name>_popravek.json` |
| Models (AHP, MAUT, DEX, sensitivity, .dxi export) | `analysis/decision_models.py` |
| Tests | `tests/test_decision_models.py` (textbook AHP matrices, invented data, DEXi file read back with DEXiPy), `tests/test_ahp_form.py` |
| Data | `data/processed/metro_panel.csv` (QCEW, Census ACS, FHFA; built by `build_metro_panel.py`) |
| Results | `reports/decision_models_results.json` |
| DEXi models | `docs/decisions/odlocitev_P1.dxi`, `docs/decisions/odlocitev_P2.dxi` |
| Notebook | `notebooks/12_odlocanje_SL.ipynb` |
| Presentation | chapter `web/chapters/06c_kam/` (after "Kje?" and the Slovenian deep dive, before the summary) |

## 5. In the presentation *(planned)*
One chapter of about 1.5 minutes, three screens: (1) the decision and its tree with both personas' AHP weights; (2) the MAUT ranking for both
personas, bars split by criterion, with DEX's class next to each metro; (3) "change the weights yourself": sliders for the groups, and the
ranking rearranges live (an interactive element with a fallback chart).

## 6. Results *(after the run)*
### 6.1 AHP weights and consistency
*(per person and combined; CR of every matrix)*
### 6.2 MAUT ranking, both personas
*(top 10 with total utility and the main contributions)*
### 6.3 Sensitivity
*(top-3 stability under +-50 %; share of draws in which each metro is first / top 3; John vs Petar; rank-based utilities)*
### 6.4 DEX classes and agreement with MAUT
*(class of every metro; disagreements and why)*

## 7. What the models can and cannot say
- They rank 25 metros on 8 indicators for two stylised viewpoints: a worked example of the methods on our data, not advice to a real person
  or company.
- Utilities are scaled to the 25 metros; adding or removing a metro changes the scale and can reorder others.
- Six large metros (Chicago, Houston, Atlanta, Minneapolis, St. Louis, San Antonio) are out because their IT employment is withheld; three of
  the 25 use the flagged fallback estimate of IT employment growth.
- The weights are two students' judgements; they are published in full, and the presentation lets the audience substitute their own.
- The data stop in 2024 (ACS 5-year estimates ending 2024 average 2020-2024).

## 8. Glossary (Slovenian terms used in the presentation)
- **alternativa:** one of the options being compared (here a metro area).
- **kriterij:** one property the options are judged on (here K1 to K8).
- **utež:** how much a criterion counts in the decision (from AHP).
- **koristnost (utility):** a criterion's value turned into a score from 0 (worst metro) to 1 (best).
- **primerjava v parih:** the AHP question "which of the two is more important, and how much?".
- **razmerje skladnosti (CR):** how consistent the pairwise answers are; above 0,10 they contradict each other.
- **odločitvena pravila (DEX):** the if-then table that turns classes of inputs into a class of the output.
- **veto:** a rule by which one bad value limits the result, whatever the other values are.

## References
- Saaty, T. L. (1980). *The Analytic Hierarchy Process.* McGraw-Hill.
- Keeney, R. L., Raiffa, H. (1976). *Decisions with Multiple Objectives: Preferences and Value Tradeoffs.* Wiley.
- Bohanec, M., Rajkovič, V. (1990). DEX: An expert system shell for decision support. *Sistemica* 1(1), 145-157.
- Bohanec, M. DEXi: Program for Multi-Attribute Decision Making (Jožef Stefan Institute), and the DEXiPy Python package.
