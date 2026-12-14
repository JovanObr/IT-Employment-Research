# Decision models in this project: AHP, MAUT and DEX

How and where the project uses the three multi-criteria decision models of milestone 5. This is the reader's document: what each model
is, why it is used, how the three connect, exactly which data and code they use, where the results appear, and what they can and cannot say.
The binding design (written before any result) is `docs/decisions/REGISTRATION.md`; the plan and work split are `docs/tasks/MILESTONE_5.md`.

**Status (2026-12-14):** registered, questionnaires filled in (Petar revised four inconsistent nodes), models run, results below, presentation chapter built. Notebook: `notebooks/12_odlocanje_SL.ipynb`. Sections marked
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
| Presentation | chapter `web/chapters/06c_kam/` (after "Kje?" and the Slovenian deep dive, before the summary); figures `analysis/web_decisions_a.py`; element `web/assets/interactive/odlocanje.js` |

## 5. In the presentation
Chapter `web/chapters/06c_kam/` (»Kam bi šli?«, 1.5 minutes), three screens: (1) the decision and its tree with both personas' AHP weights; (2) the MAUT ranking for both
personas, bars split by criterion, with DEX's class next to each metro; (3) "change the weights yourself": sliders for the groups, and the
ranking rearranges live (the interactive element `odlocanje`, `web/assets/interactive/odlocanje.js`; fallback chart `6cw_razvrstitev`). Figures: `analysis/web_decisions_a.py` (`python -m analysis.web_decisions_a`), from the results file only; a test checks that the page reproduces the registered ranking and DEX classes exactly.

## 6. Results (run of 2026-12-14, `reports/decision_models_results.json`)
### 6.1 AHP weights and consistency
All 16 individual matrices (2 people x 2 personas x 4 nodes) have CR at most 0.033 after Petar's revision of four nodes (his original CRs there were 0.18, 0.25, 0.25 and 0.38; registration, Amendments). Combined matrices: CR at most 0.033.

| Criterion | P1 strokovnjak IT | P2 IT podjetje |
|---|---|---|
| **Trg dela** (group) | **0.18** | **0.59** |
| K1 rast zaposlenosti v IT 2019-2024 | 0.045 | 0.184 |
| K2 rast števila IT podjetij 2019-2024 | 0.123 | 0.290 |
| K3 delež IT med vsemi zaposlenimi | 0.017 | 0.117 |
| **Denar** (group) | **0.59** | **0.24** |
| K4 plača v IT | 0.371 | 0.167 |
| K5 najemnina | 0.136 | 0.036 |
| K6 rast cen stanovanj 2019-2024 | 0.087 | 0.036 |
| **Okolje** (group) | **0.22** | **0.17** |
| K7 delo od doma | 0.189 | 0.030 |
| K8 visoko izobraženi prebivalci | 0.032 | 0.138 |

Group weights in bold; criterion rows are global weights (group x local), summing to 1 per persona.

### 6.2 MAUT ranking, both personas
| Rank | P1 strokovnjak IT | U | DEX | P2 IT podjetje | U | DEX |
|---|---|---|---|---|---|---|
| 1 | San Francisco | 0.678 | sprejemljivo (veto) | Denver | 0.742 | odlično |
| 2 | San Jose | 0.658 | sprejemljivo (veto) | Charlotte | 0.699 | odlično |
| 3 | Austin | 0.637 | odlično | Austin | 0.668 | odlično |
| 4 | Seattle | 0.569 | odlično | Tampa | 0.661 | odlično |
| 5 | Denver | 0.564 | odlično | Dallas | 0.636 | odlično |
| 6 | Washington | 0.506 | sprejemljivo (veto) | Orlando | 0.610 | dobro |
| 7 | Portland | 0.494 | dobro | Phoenix | 0.610 | dobro |
| 8 | Boston | 0.458 | sprejemljivo (veto) | Miami | 0.589 | dobro |
| 9 | Charlotte | 0.455 | sprejemljivo | Washington | 0.555 | sprejemljivo |
| 10 | Phoenix | 0.413 | sprejemljivo | Portland | 0.553 | sprejemljivo |
| 11 | Tampa | 0.410 | sprejemljivo | Cleveland | 0.539 | odlično |
| 12 | New York | 0.405 | sprejemljivo (veto) | Seattle | 0.523 | sprejemljivo |
| 13 | Dallas | 0.395 | neprimerno | Baltimore | 0.455 | sprejemljivo |
| 14 | Baltimore | 0.389 | sprejemljivo (veto) | Philadelphia | 0.445 | neprimerno |
| 15 | Orlando | 0.382 | sprejemljivo | Sacramento | 0.423 | neprimerno |
| 16 | Philadelphia | 0.382 | sprejemljivo | San Francisco | 0.421 | sprejemljivo |
| 17 | Pittsburgh | 0.357 | sprejemljivo | Las Vegas | 0.416 | sprejemljivo |
| 18 | Cleveland | 0.349 | neprimerno | New York | 0.393 | neprimerno |
| 19 | Sacramento | 0.342 | neprimerno | Detroit | 0.386 | dobro |
| 20 | Los Angeles | 0.328 | sprejemljivo | Boston | 0.385 | neprimerno |
| 21 | Miami | 0.323 | neprimerno | San Jose | 0.383 | sprejemljivo |
| 22 | Detroit | 0.318 | neprimerno | Pittsburgh | 0.379 | sprejemljivo |
| 23 | San Diego | 0.311 | neprimerno | San Diego | 0.353 | neprimerno |
| 24 | Las Vegas | 0.293 | sprejemljivo | Los Angeles | 0.323 | neprimerno |
| 25 | Riverside | 0.142 | neprimerno | Riverside | 0.280 | neprimerno |

U = total utility (0 to 1). P1's leaders win mostly on the IT wage and on work from home; P2's on IT establishment and employment growth.

### 6.3 Sensitivity
- **P1 (Strokovnjak IT).** One weight at a time (-50 %, +50 %): the top 3 changes in 5 of 16 cases (K2 x1.5: San Francisco, Austin, San Jose; K4 x0.5: Austin, Denver, San Francisco; K4 x1.5: San Jose, San Francisco, Austin; K5 x1.5: San Francisco, Austin, San Jose; K7 x1.5: San Francisco, Austin, San Jose). Smallest single change that replaces the leader: K3 from 0.0166 to 0.0626 -> San Jose. 10,000 random weight vectors around the AHP weights: San Francisco 60 % first / 100 % top 3, San Jose 20 % first / 89 % top 3, Austin 19 % first / 100 % top 3, Denver 0 % first / 11 % top 3. Rankings from Jovan's and Petar's own weights: Spearman 0.92 (top 5 Jovan: San Francisco, San Jose, Austin, Denver, Seattle; Petar: San Francisco, Austin, San Jose, Seattle, Denver). Petar's original (unrevised) answers: Spearman 0.998 with the primary. Utilities from ranks: Spearman 0.91 (top 3: Austin, Seattle, San Francisco).
- **P2 (IT podjetje).** One weight at a time (-50 %, +50 %): the top 3 changes in 10 of 16 cases (K1 x0.5: Denver, Charlotte, Tampa; K2 x0.5: Denver, Austin, Dallas; K2 x1.5: Denver, Charlotte, Tampa; K3 x0.5: Denver, Charlotte, Tampa; K3 x1.5: Denver, Austin, Charlotte; K4 x0.5: Denver, Austin, Charlotte; K4 x1.5: Denver, Charlotte, Tampa; K6 x0.5: Denver, Charlotte, Tampa; K8 x0.5: Denver, Charlotte, Tampa; K8 x1.5: Denver, Austin, Charlotte). Smallest single change that replaces the leader: K5 from 0.0364 to 0.1944 -> Charlotte. 10,000 random weight vectors around the AHP weights: Denver 93 % first / 100 % top 3, Charlotte 6 % first / 93 % top 3, Austin 0 % first / 53 % top 3, Dallas 0 % first / 9 % top 3. Rankings from Jovan's and Petar's own weights: Spearman 0.74 (top 5 Jovan: Dallas, Denver, Charlotte, Austin, Orlando; Petar: Denver, Charlotte, Austin, Tampa, Phoenix). Petar's original (unrevised) answers: Spearman 0.990 with the primary. Utilities from ranks: Spearman 0.98 (top 3: Charlotte, Denver, Dallas).

### 6.4 DEX classes and agreement with MAUT
- **P1.** DEX »odlično«: Austin, Seattle, Denver. Lowered by a veto: San Francisco, San Jose, Washington, Boston, New York, Baltimore. Spearman between MAUT's U and DEX's class: 0.71. Metros more than one class apart: none.
- **P2.** DEX »odlično«: Denver, Charlotte, Austin, Tampa, Dallas, Cleveland. Lowered by a veto: none. Spearman between MAUT's U and DEX's class: 0.80. Metros more than one class apart: none.

**Reading.** For the IT professional, MAUT puts San Francisco and San Jose first because their IT wages are the highest of the 25; their IT employment fell slightly from 2019 to 2024 and their number of IT firms grew among the slowest, which MAUT lets the wage make up for. DEX does not: the job-market veto keeps both at »sprejemljivo«, and DEX's »odlično« goes to Austin, Seattle and Denver. For the IT company the two models agree at the top (MAUT's first five are all »odlično« in DEX), and Denver is first in 93 % of the random weight vectors. Austin is in the top 3 for both personas in MAUT and »odlično« in DEX for both. Washington, Philadelphia and Charlotte use the flagged fallback for IT employment growth.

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
