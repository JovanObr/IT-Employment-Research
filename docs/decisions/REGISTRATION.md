# Decision model registration (milestone 5): where should IT work go?

Written 2026-12-12, **before any criterion value of the 25 metros was printed, plotted or ranked, and before anyone filled in the AHP
questionnaire.** Commit this file first; the commit is the registration. Then both decision makers fill in the questionnaire
(`docs/decisions/vprasalnik_AHP.pdf`), and only then is any model run. Plan and work split: `docs/tasks/MILESTONE_5.md`. Full explanation for
readers: `docs/methods/DECISION_MODELS.md`.

Three models are used, each for what it does best:
- **AHP** (Analytic Hierarchy Process): turns the decision makers' pairwise judgements into criterion weights, and checks their consistency.
- **MAUT** (Multi-Attribute Utility Theory): scores every metro with utility functions and the AHP weights; gives the ranking.
- **DEX** (Decision EXpert, the method behind DEXi): a qualitative model on the same tree (categories and if-then rules); a cross-check that
  does not depend on exact numbers.

## Design checks done before registration (metadata only, no values)
- `data/processed/metro_panel.csv` (built by `build_metro_panel.py`): 403 metros, 54 columns. The columns used below exist; years: QCEW
  2019 and 2024, ACS 5-year ending 2024, FHFA 2019 to 2024.
- Counts of missing values among the most populous metros (no values printed): every gap comes from QCEW withholding IT employment (and so
  the IT wage) for a metro; rent, house prices, work from home and education are complete. Puerto Rico's San Juan is outside the decision.
- The alternative rule below yields exactly 25 metros (names listed); their smallest population is about 2.0 million.

## Disclosure (what was already seen)
- **Chapter 6 of the presentation and notebook 02** already show IT employment (NAICS 5415) by metro: shares of IT jobs 2019 and 2024
  (Dallas 5.5 % -> 7.9 %, Boston -1.2 points; San Francisco and San Jose lost share; Austin, Denver, Seattle gained), and that Sun Belt metros
  grew on both outcomes while Boston, Detroit, Los Angeles, Philadelphia and San Diego lost IT jobs but added establishments (AGENTS.md, results).
  So criteria K1 and K2 are partly known for some metros. This is why the **weights are set by the questionnaire, not by us**, and why the
  criteria, directions and utility functions are fixed here before any ranking.
- No ranking, score or combination of criteria has been computed. Wages, rents, house prices, work from home and education of these metros
  have not been looked at in this project except as model predictors (notebook 02, coefficients only).

---

## 1. The decision
**Question.** Among the 25 largest US metro areas, which is the best place for IT work today (data 2019 to 2024)?

**Two decision makers' viewpoints (personas)**, each with its own weights; both are filled in by both team members (John and Petar):
- **P1, strokovnjak IT** (an IT professional choosing where to live and work).
- **P2, IT podjetje** (an IT services company choosing where to open an office).

**Alternatives.** The 25 most populous metros (ACS 2024 population) for which every criterion below is published, excluding Puerto Rico:
New York, Los Angeles, Dallas, Washington, Philadelphia, Miami, Phoenix, Boston, Riverside, San Francisco, Detroit, Seattle, Tampa, San Diego,
Denver, Baltimore, Orlando, Charlotte, Portland, Pittsburgh, Austin, Sacramento, Las Vegas, Cleveland, San Jose.
Left out because QCEW withholds their IT employment: Chicago, Houston, Atlanta, Minneapolis, St. Louis, San Antonio (said in every output).
For 3 of the 25 the IT employment growth uses the flagged fallback (`emp_basis = unmatched`, AGENTS.md section 6); reported, not excluded.

## 2. Criteria tree (the same for AHP, MAUT and DEX)
"IT" is NAICS 5415 (IT consulting and contract services), as everywhere in the project.

| Group | Code | Criterion (Slovenian label) | Column (`metro_panel.csv`) | Unit | P1 direction | P2 direction |
|---|---|---|---|---|---|---|
| **Trg dela** (job market) | K1 | rast zaposlenosti v IT 2019-2024 | `it_growth_pct` | % | more is better | more is better |
| | K2 | rast števila IT podjetij 2019-2024 | `estab_growth_pct` | % | more is better | more is better |
| | K3 | delež IT med vsemi zaposlenimi 2024 | `100 * emp_it_2024 / emp_total_2024` | % | more is better | more is better |
| **Denar** (money) | K4 | povprečna tedenska plača v IT 2024 | `wage_it_2024` | USD | more is better | **less is better** |
| | K5 | mediana najemnine 2024 | `median_gross_rent_acs_end` | USD/month | less is better | less is better |
| | K6 | rast cen stanovanj 2019-2024 | `hpi_growth_pct` | % | less is better | less is better |
| **Okolje** (people and place) | K7 | delež zaposlenih, ki delajo od doma, 2024 | `wfh_share_pct_acs_end` | % | more is better | more is better |
| | K8 | delež prebivalcev z vsaj visokošolsko izobrazbo, 2024 | `bachelors_plus_pct_acs_end` | % | more is better | more is better |

Why these directions: P1 earns the wage and pays the rent; P2 pays the wage, and rent and house prices drive the wages it must offer.
K3 is the pool of IT people (P2) and the number of IT employers (P1). K7 is flexibility (P1) and a workforce used to hybrid work (P2).
K8 is the talent pool (P2) and the kind of city (P1). K6 is how fast living there got dearer. Directions are fixed here and not changed later.

## 3. AHP: weights from pairwise comparisons
- **Questionnaire** (`docs/decisions/vprasalnik_AHP.pdf`, Slovenian, fillable or printable): for each persona, every pair within each node of
  the tree: 3 pairs of groups, 3 pairs in Trg dela, 3 in Denar, 1 in Okolje: **10 comparisons per persona, 20 per person.** Each answer is one
  of the 17 points of Saaty's scale: 9, 7, 5, 3 (left more important: extremely, very strongly, strongly, moderately), 1 (equal), and the
  same towards the right; even values (2, 4, 6, 8) are not offered, to keep the form short.
- Each person fills it in **alone**, without seeing the other's answers or any criterion value of the metros.
- **Weights:** principal eigenvector of each comparison matrix (normalised to sum 1). **Consistency:** CR = CI / RI with RI(3) = 0.58; a
  matrix of 2 is always consistent. **CR above 0.10:** the person is shown which comparisons conflict and may revise only that node, still
  before any ranking; both versions are kept in the results.
- **Group weights:** each comparison is combined across the two people by the geometric mean (aggregation of individual judgements), then
  the eigenvector of the combined matrix. Individual weights are also reported and used in the sensitivity checks.
- **Global weight** of a criterion = weight of its group x its weight within the group.

## 4. MAUT: the ranking
- **Utility of each criterion:** linear between the worst and best value among the 25 alternatives, in the persona's direction:
  u = (x - min) / (max - min) if more is better, u = (max - x) / (max - min) if less is better; so u is 0 for the worst metro and 1 for the best.
- **Total utility:** U = sum over criteria of global weight x u (additive model; the criteria were chosen to be preferentially independent:
  none of them changes how much another one matters).
- **Primary result:** the ranking of the 25 metros by U, for P1 and P2, with the combined (group) weights; each bar split by criterion.

## 5. DEX: the qualitative cross-check
- **Scales.** Each criterion gets three values, **slabo / srednje / dobro**, by tertiles of the 25 alternatives in the persona's direction
  (the 8 or 9 worst, middle, best). Group nodes (Trg dela, Denar, Okolje) take the same three values. The root, **primernost**, takes four:
  **neprimerno / sprejemljivo / dobro / odlično**.
- **Rules (decision tables).** Every combination of input values gets an output value by this rule, fixed now and applied after the AHP
  weights exist: with slabo = 0, srednje = 1, dobro = 2, the weighted mean of the inputs (weights: the persona's group AHP weights within that
  node) is mapped to the output scale: for 3-value nodes 0-0.66 slabo, 0.67-1.33 srednje, 1.34-2 dobro; for the root 0-0.5 neprimerno,
  0.51-1.0 sprejemljivo, 1.01-1.5 dobro, 1.51-2 odlično.
- **Two veto rules,** which are what a qualitative model adds over MAUT: if **Trg dela = slabo**, primernost is at most **sprejemljivo**
  (both personas: a place with a weak IT job market is not a good place for IT work, whatever it costs); for P1, if **Denar = slabo**,
  primernost is at most **sprejemljivo** (living costs that eat the wage are not offset by anything else).
- The full decision tables are printed in the results and in `docs/methods/DECISION_MODELS.md`. The model is also written as a DEXi file
  (`docs/decisions/odlocitev.dxi`), so it can be opened and checked in the DEXi program; the code's evaluation must equal DEXi's.

## 6. Checks (all reported, whatever they show)
1. **Consistency** of every AHP matrix (CR), per person and combined.
2. **Weight sensitivity (one at a time):** each global weight changed by -50 % and +50 % (the others rescaled to sum 1); reported: whether
   the top 3 of each persona changes, and the smallest change of any weight that changes the first place.
3. **Weight uncertainty (all at once):** 10,000 weight vectors drawn around the group weights (Dirichlet, concentration 50 x the weights);
   reported: for each metro the share of draws in which it is first and in the top 3.
4. **John's and Petar's own weights:** the two rankings and their rank correlation (Spearman).
5. **MAUT vs DEX:** the DEX class of every metro next to its MAUT rank; metros where they disagree by more than one class are named and
   explained (usually a veto or a tertile edge).
6. **Normalisation:** the MAUT ranking again with utilities from ranks (best = 1, worst = 0, evenly spaced) instead of values; rank
   correlation with the primary.

## 7. What the result can and cannot say
- It ranks 25 metros on 8 indicators for two stylised viewpoints; it is a worked example of the three methods on our data, not advice to a
  person or a company.
- The utilities are local: adding or removing a metro changes min and max and can reorder the others (said with the result).
- Data are 2019 to 2024; QCEW suppression keeps six large metros out.
- Weights are the judgements of two students, collected before any ranking; they are reported in full so a reader can substitute their own
  (the presentation lets the audience move the weights).

## 8. Code and outputs (to be written after this commit)
- `analysis/decision_models.py`: data table, AHP (eigenvector, CR, geometric-mean aggregation), MAUT, DEX (scales, rule tables, vetoes,
  evaluation, .dxi export), sensitivity; `python -m analysis.decision_models` writes `reports/decision_models_results.json` and refuses to
  run unless this file and the questionnaire answers (`docs/decisions/odgovori_*.json`) are committed.
- `tests/test_decision_models.py`: AHP on textbook matrices (known weights and CR), MAUT and DEX on invented data, vetoes, the .dxi export.
- Notebook `notebooks/12_odlocanje_SL.ipynb`, the presentation chapter `web/chapters/06c_kam/`, and
  `docs/methods/DECISION_MODELS.md`.

## Amendments
- **2026-12-14, clarifications before any ranking (no change to the design):** (1) the DEX model is written as one DEXi file per persona,
  `docs/decisions/odlocitev_P1.dxi` and `odlocitev_P2.dxi`, because the two personas have different directions and rules; (2) the answer files
  are `odgovori_jovan.json` and `odgovori_petar.json`, a revision of a node goes into `odgovori_<name>_popravek.json` (the original file is
  kept and both versions are reported); (3) check 5 needs MAUT on DEX's scale: a metro's MAUT class is DEX's root cut points applied to 2 x U
  (2 x U is the continuous counterpart of DEX's weighted mean of classes), and "disagree by more than one class" compares these two classes;
  (4) the confirmation box on page 1 of the questionnaire was left unticked by both. John (2026-12-14): neither of them saw the box, and
  neither looked at any metro data before filling in the questionnaire; it is to be read as ticked for both.
- **2026-12-14, consistency (section 3, before any ranking):** Jovan's 8 matrices have CR at most 0.033. Petar's have CR above 0.10 in four
  nodes: P1 Trg dela (0.18), P1 Denar (0.25), P2 groups (0.25), P2 Trg dela (0.38). He received a revision form with only those nodes, his
  earlier answers pre-selected and each conflict explained (`docs/decisions/vprasalnik_AHP_popravek_petar.pdf`).
- **2026-12-14, Petar's revision (still before any ranking):** returned `docs/decisions/vprasalnik_AHP_popravek_petar_izpolnjen.pdf`, read into
  `odgovori_petar_popravek.json`. CR after revision: P1 Trg dela 0.18 -> 0.000, P1 Denar 0.25 -> 0.033, P2 groups 0.25 -> 0.033,
  P2 Trg dela 0.38 -> 0.033. Every matrix of both people now has CR at most 0.033; the combined matrices at most 0.033. The primary run uses
  the revised answers; the ranking with his original answers is reported next to it.
