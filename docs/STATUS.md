# Status board (updated 2026-10-30)

Each person edits **only their own section**. Tick a task when its pull request is merged; add one line on what changed and any caveat.

## Stream A: Companies and causes
- [x] A1 SEC financials (more XBRL concepts, quarterly)
- [x] A2 Tech-company universe from SEC SIC codes
- [x] A3 Company-quarter panel + layoff-risk baseline (notebook 03)
- [x] A4 *(stretch)* Macro data (FRED, JOLTS) and causes tests (notebook 04)

Notes:
- A1: `sec_fin` (8 concepts + 3 components; gross profit and SG&A filled from components where not reported, tag `derived_*`). 8+ quarters for 201 of 204 matched companies; ASML, Freightos, Sportradar (foreign filers) have none.
- A2: `sec_universe` (7,065 companies, 1,010 tech by SIC 357x/366x/367x/737x on 2026-10-30; first run 7,044 and 999) also writes `sec_revenue_universe.csv`. 184 of 350 matched layoff companies are tech by SIC (first run: 111 of 204); **model on `is_tech`, not `in_universe`**.
- A3: `python -m analysis.company_panel`, then `python -m analysis.company_models`, then notebook 03. Run order for data: `layoffs`, `sec`, `sec_universe`, `sec_fin`. Panel: 866 tech companies, 14,709 rows, 3.0% base rate; test 2023Q1+ has 294 positives from 90 companies.
- A4: `python collect.py --sources macro`, `python -m analysis.causes`, notebook 04. FRED and JOLTS both work (JOLTS API answered on 2026-10-30; the flat-file fallback exists). Results: tracker event counts (not people laid off, not the official JOLTS layoff rate) line up with Fed funds changes and the NASDAQ; the step up in weekly events came around May 2022 with no further jump at ChatGPT, while the JOLTS information-sector layoff rate hardly moved; fast growers of 2019-2021 appear more in the tracker later, but costs outrunning revenue does not. Associations only; see the limits in the notebook.
- A3 result (rerun 2026-10-30, 350 matched layoff companies): panel 869 tech companies, 14,723 rows, 648 positives (4.4%); test 2023Q1+ has 386 positives from 131 companies. Logistic PR-AUC 0.22 (0.14-0.30) vs base rate 0.054, **but company size alone gives 0.28**; without size about 0.08 (1.5x base rate). Read the limits section of notebook 03 before quoting numbers; rerun the notebook so its saved outputs match the text.

## Stream B: Text, geography and quality
- [x] B1 Tests (pytest) and CI
- [~] B2 Hacker News text analysis (notebook 05): code and notebook done and run end to end on synthetic data; **real run and the 100-post hand labelling still to do locally**
- [~] B3 Geography maps, metro-code stability (notebook 06): code, collector and notebook done; **maps and the code-stability list need a local run** (`collect.py --sources gazetteer`, then notebook 06)
- [ ] B4 *(not started)* *(stretch)* County Business Patterns for the 5 missing metros

Notes:
- 2026-10-27 B1: 120+ new tests (162 in total with the existing ones) (`tests/`), CI workflow `.github/workflows/ci.yml` (compileall + pytest, Python 3.12). `tests/conftest.py` sets `DATA_DIR` to a temp folder before imports, so tests never touch `data/`. Chicago/DC suppression patterns are in `tests/test_metro_panel.py`.
- 2026-10-27 B2: `analysis/hn_text.py` (TF-IDF + NMF, own binary segmentation instead of `ruptures`, before/after 2022-11-30 with pre-trend gap, negation diagnostic, validation sample + precision/recall with Wilson intervals). Decision: threads up to 2022-11 count as "before" (the Nov 2022 thread is posted on 1 Nov). Logistics words (remote, onsite, visa) are removed from the topic vocabulary so topics do not repeat the flags. The validation sample is written to `data/manual/` because it holds raw text.
- 2026-10-27 B3: `collectors/census_gazetteer.py` (source name `gazetteer`; URL checked on the Census page, not downloaded here). `analysis/geo.py` draws the maps with a hand-simplified lower-48 outline (about 100 points, not an official boundary); AK/HI/PR are counted but not drawn. `build_metro_panel.py` gained `emp_it_2019_reported` (bubble size for Chicago-type metros); existing columns unchanged, so `metro_panel.csv` needs a rebuild to get it (the maps fall back to `emp_it_2019` without it).
- B4 (County Business Patterns) not started.
- 2026-11-02 M-B: change points use `n_bkps=3`, the same call as notebook 05 (remote shifts 2020-04, 2020-10, 2023-10; AI/ML 2023-02, 2024-06, 2025-07). `junior` is left out of the committed flags (recall about 5 %). Topic labels are translated in `TOPIC_SL`; a refitted topic model with new labels shows the English label until the map is updated. Map colour range = 95th percentile of |growth| rounded up to 10, said on the colour bar. Real run: 259 metros drawn with usable job growth, 131 withheld or incomplete (grey crosses), 4 outside the lower 48, 3 without a centroid. Slovenian texts still need John's proofreading.

## Milestone: complex visualization, due Thursday 2026-11-05
Output: `notebooks/08_zgodba_SL.ipynb` (Slovenian, casual audience), exported to HTML. Palette and layout: `analysis/viz_theme.py`.
**Every figure comes with four plain-language parts (kaj vidimo, zakaj smo to naredili, kaj to pomeni, česa ne vemo), numbers computed from the data.**
- [~] M-A *(Stream A)* chapters 1-3 done (`analysis/viz.py`, explanations in `analysis/story_text.py`); chapter 6 (stock reaction: `collectors/prices.py`, `analysis/event_study.py`, figures and explanations) done; first real run 2026-10-31: 611 usable events, average reaction -0.5 to -0.7 % over days 0..+1 in every variant (raw, winsorised, S&P 500 benchmark, without 2020) and every 95 % interval includes zero; Patell Z over-rejects (false positives 12 % in the placebo), so the day-clustered bootstrap is the primary test; notebook 08 (Slovenian) is built and loads Petar's chapters 4-5 through `build_chapter_4_5()` (tested with his committed aggregates, 18 figures with 18 explanation blocks); the closing summary now also reports the Hacker News and map findings, with the same definitions as his figures (259 lower-48 metros with usable data, 131 withheld). Remaining: run notebook 08 on the real data, proofread the Slovenian (`python -m analysis.story_text export`), export to HTML
- [x] M-B *(Stream B)* chapters 4-5 done and merged to `main` (2026-11-02): `analysis/viz_text_geo.py` exposes `build_chapter_4_5()` with `4_teme_povrsina`, `4_teme_mali_grafi`, `4_teme_toplotna`, `4_daljava_ui`, `5_zemljevid` and the stretch `5_regije`, each with the four explanation parts (numbers computed from the data). Committed aggregates: `hn_flags_monthly.csv`, `hn_change_points.csv` (`python -m analysis.hn_text flags`), `metro_map_data.csv` (`python -m analysis.geo mapdata`). Preview: `python -m analysis.viz_text_geo preview`. Tests: `tests/test_viz_text_geo.py` (25, synthetic only)

People and share of staff (2026-11-05): chapter 1 now also shows how many people the announcements cover (`analysis/causes.py`: `weekly_people`, `quarterly_layoffs`, `top_announcements`, `people_coverage`, `parse_share`) in the timeline and calendar dropdowns, the event windows, a quarterly people/share chart and a top-10 chart. The numbers are lower bounds (known only for part of the announcements).
Proofreading text: `python -m analysis.story_text export` writes every explanation (including Stream B's) and the summary to `reports/zgodba_besedila.md`, and the spoken versions (about 30 seconds per chapter, numbers from the same data) to `reports/zgodba_govor.md`.
Export the story: `jupyter nbconvert --to html --execute --no-input notebooks/08_zgodba_SL.ipynb --output-dir reports` (needs internet to open the result;
switch the renderer in the setup cell to "notebook" for an offline file). Print to PDF from the browser if a PDF is wanted.

## Milestone 2: case studies and data sources, due Thursday 2026-11-12
**Status 2026-11-11: done.** Notebook 09 runs end to end on the real data with all 10 verdict rows (7 Stream A, 3 Stream B; `9b_mladi` stays out because junior_v2 failed its rule) and is exported to `reports/09_primerjava_SL.html`; notebook 08 re-exported to `reports/08_zgodba_SL.html` with a "Viri podatkov" line under all 20 figures; `reports/zgodba_besedila.md` regenerated for proofreading. 436 tests pass; `python -m analysis.data_sources` OK.
- Review of Stream B (A, 2026-11-11): matches the brief; published numbers checked by B (Stanford 19 %, HN remote peak 87 % in 2/2022 corrected). One display fix made by A in `analysis/compare_text_geo.py` `fig_ai_compare` (no change to numbers or text logic): the AI-share line was hidden behind the post-count bars, so the bars moved to the left axis and the line to the right (axis words in `kaj` swapped to match), the note under the figure no longer overlaps the legend, and the right axis has whole-number ticks.
- Headcount after the re-read (5 filings left that the latest rules reject): size-controlled odds ratio for hiring growth 1.34 (0.93-2.22), not significant; layoff rate by hiring quartile 8 % -> 27 %; headcount change 2022-2023 unrelated to earlier hiring (rank correlation 0.02); verdict *delno*.
- [x] Case studies compared with our findings: Claude Docs doc "Case studies vs. our findings" (14 sources; verdict table, gaps, references).
- [x] **Data sources under every graph** (2026-11-07): `analysis/data_sources.py` holds, for every figure, the CSV files it reads (`FIGURE_SOURCES`), how each derived file is built and from what (`DERIVED`), and the original source in Slovenian (`SOURCE_LABELS`). Notebook 08 and `reports/zgodba_besedila.md` show a "**Viri podatkov:**" line under every figure (original source + exact files + the derived file and the command that builds it). `python -m analysis.data_sources` prints every line and the check. `tests/test_data_sources.py` fails if a figure from `viz.build_figures` or `viz_text_geo.build_figures` has no entry, or names a file that is neither in the committed `data/manifest.json` nor derived from files that are. **Rule for every new graph: add it to `FIGURE_SOURCES` in the same commit.**
- [~] Like-for-like tests from the case studies: `python -m analysis.comparisons` (`analysis/comparisons.py`, tests `tests/test_comparisons.py`). First real run 2026-11-07:
  - *Challenger* (US tech job cuts): tracker people at US companies 108,546 vs. Challenger 97,171 in 2022 (ratio 1.12), 178,725 vs. 168,032 in 2023 (1.06), then 0.80 (2024) and 0.67 (2025); Q1 2022 7,762 vs. 267 (Challenger's "Technology" is narrower than the tracker). Tracker totals are lower bounds (about 60 % of announcements give a number).
  - *Stock reaction by share of staff* (Worrell et al., meta-analysis): > 10 % of staff -1.91 % (n 152) vs. <= 10 % -0.51 % (n 226); difference -1.40 % (95 % interval -3.83 to +1.31), rank correlation -0.07 (p 0.15). Same direction as the studies, not significant. Announcements without a share: +0.21 %.
  - *Within-firm model* (Weingarden): firm + quarter fixed effects, clustered by firm. Revenue below a year earlier: -0.02 points (interval -1.0 to +1.0; base rate 5 %); revenue growth -0.06 points per sd. Between firms, size +4.6 points per sd. Falling revenue does not predict layoffs even within a firm; only 153-163 firms have both layoff and non-layoff quarters.
  - *10-K headcount* (Srivastava et al.): collector `collectors/sec_headcount.py` (`python collect.py --sources sec_headcount`, needs CONTACT_EMAIL, resumable; reads only until the headcount sentence). First run 2026-11-07: 2,669 filings of 835 tech companies, 82 % with a number. Hand check found three error types (undated numbers from tables/biographies, subsets such as "employees engaged in R&D", part-time only); the parser now accepts only dated statements and excludes those, and `recheck()` re-reads the 293 rows that no longer pass on the next run. **Preliminary (before the re-read):** 221 companies; tracker layoff rate 2022-23 rises from 7 % to 29 % across quartiles of headcount growth 2019-2021, AUC 0.67, size-controlled odds ratio 1.96 per sd (1.30-3.19). But headcount change 2022 -> 2023 is unrelated to earlier hiring (rank correlation +0.07, -0.08 to +0.23); companies that cut had a median cut of 8 % after +13 % growth, 53 % still above their 2019 headcount.
- [~] Stream B comparisons (junior flag, remote/AI/geography vs. studies): brief `docs/tasks/MILESTONE_2.md` (was `MILESTONE_2_petar.md`). 2026-11-10, branch `milestone2/compare-b`:
  - **Exists:** `analysis/compare_text_geo.py` with `build_comparisons_b()` -> `9b_daljava_primerjava`, `9b_ui_primerjava`, `9b_regije_primerjava` (figure, four-part explanation, verdict; `ocena` chosen by a rule written in each `verdict_*` docstring). `9b_mladi` is written but appears only once `hn_flags_monthly.csv` contains `junior_v2`. New collector `collectors/indeed_remote.py` (`python collect.py --sources indeed_remote`, Indeed Hiring Lab remote tracker, CC BY 4.0) and committed aggregate `data/processed/indeed_remote_monthly.csv` (`python -m analysis.compare_text_geo aggregates`). Tests `tests/test_compare_text_geo.py` (50, synthetic). Preview `python -m analysis.compare_text_geo preview`. The figures were not looked at as images here (no kaleido); open the previews before the review.
  - **Published numbers checked on the study pages (2026-11-10):** Hansen et al. (WP 2629, 19 Aug 2026): "rose more than three-fold" 2019-2026, remote = at least one day a week, no peak date given. Bernard (2025): ML engineers +59 % and software engineers -49 % (early 2020 to early 2025), Austin -28 %, Boston -51 %; Seattle, Minneapolis, San Francisco only "over 40 %", no exact numbers. Muro & You (2022): superstars San Jose, New York, San Francisco, Washington, Seattle, Boston, Los Angeles, Austin; rising stars Atlanta, Dallas, Denver, Miami, Orlando, San Diego, Kansas City, St. Louis, Salt Lake City. **Stanford "Canaries" page (revised 12 Aug 2026) now says 19 %**, not the 16 % in the brief; the code uses 19 %.
  - **Real-data results (verdicts by rule):** remote *delno*: HN 32 % (2019) to 54 % (2026), 1.7x; Indeed US all postings 2.6 % to 8.7 %, 3.3x (matches Hansen); both peak 2/2022 (the brief's "about 84 % in August 2022" is not what the monthly file gives: the maximum is 87 % in 2/2022). AI *se ujema*: early 2020 to early 2025, all HN posts -43 %, AI-mentioning posts +37 %, share 17 % to 40 %. Geography *se ujema*: Austin +40 % vs Boston -18 % jobs (Bernard: -28 % vs -51 % postings), 3 of 3 checkable pairs in Bernard's order (Austin vs Minneapolis withheld); rising stars median +33 % (6 metros) vs superstars -2 % (8); Minneapolis, Atlanta, Kansas City, St. Louis withheld.
  - **D1 junior flag: FAIL (2026-11-10), junior hiring is not compared.** 240 hand labels (31 junior): `junior_v2` precision 0.37 (CI 0.25-0.51), recall 0.55 (CI 0.38-0.71); stratum-weighted precision 0.37, recall 0.42, prevalence 5 %. Old `junior` on the same labels: precision 0.41, recall 0.58. Precision misses the fixed 0.8 by far, so `9b_mladi` stays out and `hn_flags_monthly.csv` keeps no `junior_v2`; rule not changed after the result. The sample CSV was saved by Excel as cp1252; `read_labels()` now accepts that. Original plan: Rule `junior_v2` in `analysis/hn_text.py` (old `junior` unchanged): entry-level phrases (junior/jr., intern, entry-level, new/recent grads, early career, graduate as a role, Engineer I, 0-2 years, bootcamp grads, apprentice, trainee, starting your career), dropped when negated or when the text is about mentoring juniors; "1+ years" left out (mostly per-technology requirements in senior ads). On all 81,495 posts it flags 7.2 % (old flag 7.4 %; 5,334 both, 516 new, 659 dropped). **Finding:** the old labels in `data/manual/hn_validation_sample.csv` mark 81 of 100 posts junior = 1, including staff/senior roles, so the old "recall about 5 %" probably reflects the labels, not the rule. Fresh sample `data/manual/hn_validation_sample_junior_v2.csv` (240 posts, seed 20261110, 120 from posts with any seniority word + 120 others, with stratum weights, flags hidden): **Petar or John label `label_junior`**, then `python -m analysis.hn_text validate2` prints precision/recall with Wilson intervals and the decision. Rule fixed in `JUNIOR_V2_RULE` before any junior_v2 trend was looked at: precision >= 0.8, recall >= 0.5, lower recall CI >= 0.35. If it passes: `python -m analysis.hn_text flags --with-junior-v2`, add `data/raw/hn_whoishiring_text.csv` to the `DERIVED` inputs of `hn_flags_monthly.csv`, and `9b_mladi` appears by itself. If it fails, junior hiring cannot be compared.
  - **Source lines of chapters 4-5 checked:** `4_teme_*` (posts + text) and `4_daljava_ui` (posts only) are right. `metro_map_data.csv` also holds `wfh_share_pct_acs2019` from Census ACS (no figure draws it), so `data/raw/census_acs5_metro.csv` was added to its `DERIVED` inputs; the `5_*` source lines now also name Census ACS.
- [~] Comparison notebook 09 (2026-11-07): `notebooks/09_primerjava_SL.ipynb` (Slovenian, casual), figures, explanations and verdict rows in `analysis/compare_viz.py` (`build_comparisons_a()`, same shape as Stream B's `build_comparisons_b()`; preview `python -m analysis.compare_viz preview`), tests `tests/test_compare_viz.py`. Verdict table: 7 rows (3 from notebook 08, recomputed; 4 new), every `ocena` chosen by a rule from the numbers. Stream B's `9b_*` figures appear automatically once `analysis/compare_text_geo.py` exists. Export: `python -m jupyter nbconvert --to html --execute --no-input notebooks/09_primerjava_SL.ipynb --output-dir reports`. **To do:** re-run `sec_headcount` (79 filings to re-read after the parser fix) and re-export; John proofreads the Slovenian.
  - Headcount result is **sensitive to the parser**: before the stricter rules (251 companies) the size-controlled odds ratio for hiring growth was 1.81 (1.18-2.87); after them, with 79 filings not yet re-read (240 companies), 1.38 (0.91-2.35). The text and verdict follow whatever the data give; re-check after the re-read.
- [ ] Statista: probably not used for layoffs (its layoff statistics are Layoffs.fyi); licensed files must never be committed

## Milestone 3: narrow hypotheses with statistical tests
Pre-registration: `docs/hypotheses/PREREGISTRATION.md` (2026-11-14). **Commit it before any test is run; the commit is the registration.**
Four hypotheses, one primary test each, Holm correction across the four (`analysis.hypotheses.holm`). Dropped before testing: semiconductors
vs. software within-firm (power 60 % for a large effect, only 10 semiconductor firms with variation).
- [x] A Slovenia ICT specialists 2021-2024 vs. EU-27 (Stream B, `analysis/hypotheses_b.py`, tests `tests/test_hypotheses_b.py`). Code and tests committed before the run (`40f4e25`); real run 2026-11-16, results `reports/hypotheses_b_results.json` (with input hashes). **Primary:** Slovenia -0.50 pp (2021 -> 2024) vs. mean of the other 26 +0.58 pp (sd 0.45); t = -2.35 (25 df), p = 0.027; **opposite to the predicted sign** (rank 27 of 27, the smallest change). Placebo: 1 of 26 countries (LT) with p < 0.05 (3.8 %). Secondary: rank p 1.0; 2019 -> 2024 (crosses the 2021 break) +0.40 vs. +1.19 pp, t = -1.45, p = 0.16, rank 27; relative change -10.4 % vs. +13.3 %; Slovenia minus EU27_2020 -0.90 pp; Shapiro-Wilk p = 0.12 for the 26 others (primary p not flagged as approximate). Data notes: 2021 is flagged `b` in almost every country; SI 2024 is an estimate (`e`), and 10 other countries have a flagged 2024 value (`e`, `d` or `b`); all listed in `secondary.flagged_cells`.
- [x] B San Francisco vs. Austin IT employment after the first rate hike (Stream B, same files). **Primary:** pre-trend 2019Q1-2022Q1 significant (slope -0.024 log points per quarter, p = 0.00002), so **the linear trend was added** as registered (b = break from trend); b = -0.051 (95 % CI -0.150 to +0.047), Newey-West se 0.047, p = 0.29; predicted sign, not significant. 13 pre and 13 post quarters, 2019Q1-2025Q2, no disclosed quarter in either series. Placebo (30 largest complete metros, 434 pairs, SF-Austin left out): 29 % of pairs have p < 0.05 (the short design over-rejects; synthetic size test about 14 %), 83 % get the trend; SF-Austin |b| ranks 241, 55 % of pairs have |b| at least as large. Secondary: without 2020Q1 b = -0.051 (-0.144 to +0.041), p = 0.26; establishments b = -0.102 (-0.317 to +0.112), p = 0.33 (trend added in both). **Amendment 2026-11-16** (registration, end): the QCEW file holds unpublished placeholder rows for 2025Q3-Q4 (levels 0, code `-`) in all metros; the first run ended the sample there, which left the placebo empty. The end is now the last published quarter (2025Q2); primary b unchanged. Newey-West code matches a statsmodels 0.15 reference (test). No conclusion here: Holm across the four tests is Stream A's.
- [x] C Announced layoffs vs. 10-K headcount 2021-2023 (Stream A, `analysis/hypotheses.py`, tests `tests/test_hypotheses.py`). Registration commit `1de58cb` (2026-11-14 09:05 +01); single real run 2026-11-14, results `reports/hypotheses_a_results.json` (with input hashes). **Primary:** 102 announced vs. 321 not; median log change 2021-2023 +0.044 vs. +0.074, difference -0.030 (95 % bootstrap -0.087 to +0.029), Mann-Whitney p = 0.348; predicted sign, not significant (minimum detectable shift 0.12). Placebo false-positive rate 4.5 % (1,000 shuffles). Secondary: size-controlled OLS -0.082 (-0.173 to +0.008), p = 0.075; **2022 -> 2023 window** -0.070 (-0.097 to -0.020), p = 0.00002 (secondary: cannot change the verdict; reported as exploratory).
- [x] D Repeat announcements vs. stock reaction (Stream A, same files, same run). **Primary:** 383 repeat vs. 228 first; winsorised mean abnormal return -0.14 % vs. -1.31 %, difference +1.16 percentage points, permutation p = 0.126; **opposite to the predicted sign**, not significant (minimum detectable 2.1). Placebo false-positive rate 4 % (100 runs of random dates). Secondary: day-clustered bootstrap -0.38 to +2.62; Mann-Whitney on raw values p = 0.009 (same opposite direction); without events before 2020-09-11 +1.29, p = 0.091 (identical to "without 2020": every 2020 event is before 2020-09-11).
  - C and D cannot be supported whatever A and B give: their raw p-values are already above 0.05, and the Holm correction only raises them.
- [x] Results notebook (Stream A): `notebooks/10_hipoteze_SL.ipynb`, export `reports/10_hipoteze_SL.html` (2026-11-18, all four tests). **Holm across A-D: none supported.** A p 0.027 -> 0.107, opposite sign (Slovenia's share fell, rank 27 of 27); B 0.290 -> 0.579 (predicted sign; this design's placebo rejects in 29 % of metro pairs, so B is weak even in principle); C 0.348 -> 0.579 (predicted sign); D 0.126 -> 0.379 (opposite sign). Review of Stream B (A, 2026-11-18): A and B recomputed independently from the raw Eurostat and QCEW files (statsmodels HAC as reference) and match to every printed digit; the amendment of 2026-11-16 is justified (placeholder quarters; primary estimate unchanged). Exploratory (no verdict): announced layoffs show up in 10-K headcount 2022 -> 2023; the market reacts more to a company's first announcement than to repeats.

## Milestone 4 (due 2026-12-02): round 2 hypotheses, presentation theme, first version of the final presentation
Plan and Stream B brief: `docs/tasks/MILESTONE_4.md`. Round 2 rules: `docs/hypotheses/round2/README.md`. Dossier template: `docs/methods/TEMPLATE.md`.
Website (Slovenian): `web/`, built into a self-contained `web/dist/` (GitHub Pages and offline on a laptop).
- [x] Phase 0 (A), 2026-11-20: source-type column in notebook 09 (`compare_viz.SOURCE_TYPES`, every study classified, a test refuses unclassified ones; export rerun); `web/CONTRACT.md` and a working site skeleton (`analysis/web_build.py`, `analysis/web_theme.py`, `web/assets/`, 8 chapter stubs, 15 of 20 minutes; self-contained `web/dist/index.html` verified offline with no network requests; `.github/workflows/pages.yml`); registration `docs/hypotheses/round2/C2_E.md` written (**commit it before `python collect.py --sources sec_headcount_2425`**)
- [x] Phase 0 (B), 2026-11-23: registration `docs/hypotheses/round2/A2_F.md` committed **before** any test and before the B1 figures
  (`fdd6e00`; B1 shows every country's level, which would reveal the A2 relation, so it was done after). Design checks were counts only.
  Decisions in the registration: A2 start level = mean of 2019-2020 (not 2021, to avoid regression to the mean); F coasts by state list,
  **PA included in the East** (Philadelphia), first state in the metro name, withheld metros excluded and counted.
  B1 Slovenia (exploratory, no test, `B1` in `reports/hypotheses2_b_results.json`, figures `11x_slovenija_*`): 2021 rank 10 of 27 (4.8 %,
  EU 4.5 %), 2019 rank 14, 2024 rank 24; 2015 -> 2020 +0.80 points vs. others +0.87 (no earlier rise); 2021 was Slovenia's highest year,
  3.8 % in 2023, 4.5 % in 2025; absolute numbers (Eurostat `THS_PER`, already in the file, no new collector): 46.5 thousand (2021),
  37.2 (2023), 45.2 (2025). Normalisation answered in `docs/methods/A.md`.
- [x] Phase 1 (A), 2026-11-20: **C2 and E run once** (`analysis/hypotheses2_a.py`, tests `tests/test_hypotheses2_a.py`, results `reports/hypotheses2_a_results.json`; registration `ad835e5` committed before the 2024-2025 headcounts were downloaded). C2: announcers -4.2 % vs. +0.9 % median headcount change, difference -0.051 log points (-0.095 to -0.0001), permutation p = 0.0009, both years the same direction, placebo 4.4 %. E: 219 of 708 announcements within 3 business days of an earnings release vs. 79.1 expected (2.77x, 2.42-3.15), p = 0.0002 (simulation floor), mostly after the release (3.8x), placebo with shifted release dates finds nothing. Holm can at most multiply by 4, so **both are supported whatever A2 and F give**. Dossiers `docs/methods/C.md`, `D.md`, `C2.md`, `E.md` (generated: `python -m analysis.methods_dossiers_a`; round 1's C reproduced exactly from the grown headcount file). Full theme: colour roles, chart helpers (`title`, `direct_labels`, `highlight`, `callout`), components `{{stevilka}}` and `{{poudarek}}`, style guide `web/build/vzorec.html`; contract updated (sections "Theme" and "Components").
- [x] Phase 1 (B), 2026-11-23: **A2 and F run once** (`analysis/hypotheses2_b.py`, tests `tests/test_hypotheses2_b.py` committed before the
  run in `e79b61e`; results `reports/hypotheses2_b_results.json`, `7ac6b78`). **A2:** slope -0.025 (-0.198 to +0.096), permutation p = 0.734,
  predicted sign but tiny; placebo 4.55 % (naive 2021 start 5.1 %); Slovenia starts 13th of 27, the line without it predicts +0.59, observed
  -0.50 (residual -1.09, rank 27): the start level does not explain it. **F:** West 41 metros median +2.0 %, East 97 median +12.7 %, difference
  -10.7 points (-25.4 to +14.5), Mann-Whitney p = 0.292, predicted sign; withheld East 30, West 4; size-weighted -2.9 % vs. +0.2 %;
  establishments p = 0.117; placebo 4.2 %. **Holm across round 2 (computed here for checking, notebook 11 is A's):** E 0.0008, C2 0.0027,
  F 0.585, A2 0.734, so A2 and F not supported. Dossiers `docs/methods/A.md`, `B.md`, `A2.md`, `F.md` (hand-written, numbers copied
  from the results files). Figures for notebook 11: `build_figures_b(results)` -> `11a2_dohitevanje`, `11f_obali`, `11x_slovenija_delez`,
  `_rang`, `_sprememba`, `_stevilo` with the four parts; `pomen` states no verdict. Not looked at as images (no kaleido here); titles and
  texts checked against the numbers.
- [x] Phase 2 (A), 2026-11-21: chapters 1-4, 7, 8 written (Slovenian, conclusion first, speaker notes; 15 of 20 minutes with B's placeholders).
  Nine web figures in `analysis/web_figures_a.py` (`1w_oglasi`, `1w_ljudje`, `2w_obresti`, `2w_pred_po`, `3w_velikost`, `3w_rast`, `4w_zaposleni`,
  `4w_porocila`, `7w_hipoteze`), each with a `FIGURE_SOURCES` row; `python -m analysis.web_figures_a` also prints every number the chapters quote.
  `7w_hipoteze` is built from all results files, so A2 and F appear when `reports/hypotheses2_b_results.json` exists (until then, round 2 uses
  the bound 4 x p, which can only fall when Holm is applied). Data section: curated `web/data/a.md` (stub `b.md` for B) shown before the
  automatic file list; background page `web/background/a.md` (dossier links, expected questions); three glossary terms; contract sections
  "Data section" and "Numbers in the text"; tables in figures get small margins (`web_theme.apply`). Checked offline in a browser, no console errors.
  The figures `1_ljudje.json` and `2_datumi.json` in `web/figures/a/` are no longer used by the site (Phase 0 demo).
- [x] Phase 2 (B), 2026-11-23: chapters 5 (2 min: remote, AI, juniors not measurable) and 6 (2.5 min: rising stars vs. hubs, coasts = F,
  Slovenia = B1 + A2), `analysis/web_figures_b.py` (six figures `5w_daljava`, `5w_ui`, `6w_regije`, `6w_obali`, `6w_slovenija`,
  `6w_dohitevanje`, built only from committed files; `python -m analysis.web_figures_b` prints the quoted numbers), tests
  `tests/test_web_figures_b.py`, `web/glossary/b.yml` (5 terms), `web/background/b.md`, `web/data/b.md`. `--check --strict` passes, 15 of
  20 minutes; `web/dist/index.html` rebuilt (browser check: see Phase 3 (B)).
  Caveat: `metro_name` in `metro_map_data.csv` comes from Census ACS, or FHFA for 5 metros; FHFA is not in that file's `DERIVED` inputs.
- [ ] Phase 3: notebook 11 (Holm across A2, F, C2, E); rehearsal with a timer; non-expert test; proofreading
  - Phase 3 (B), 2026-11-23, **done by the coding agent (Claude), not by a person**:
    - Figures looked at as images (kaleido): all 6 web figures and the 6 notebook-11 figures. Fixed: `5w_daljava` x axis ran to 2028 and the
      peak note covered the line; `6w_slovenija` band label was black and the axis ran to 2026; `6w_obali` median labels overlapped the box.
      Left as is: country codes PT/ES overlap in `11a2_dohitevanje`.
    - Site in headless Chrome (copy of `web/dist/index.html` with all charts drawn at once): 18 of 18 charts drawn, no JavaScript errors;
      chapter 5-6 screens rendered with text, glossary links, charts and source lines.
    - Proofreading of chapters 5-6 against the numbers (`python -m analysis.web_figures_b`): chapter 6 called Denver and Salt Lake City
      "the South" and said every hub stayed flat or fell (Seattle +15 %, Austin +40 %); both corrected.
    - Timing **estimated from word counts, not spoken aloud**: speaker notes chapter 5 = 189 words (about 1.3-1.5 min at 130-150 words per
      minute), chapter 6 = 286 words after trimming from 326 (about 1.9-2.2 min); budgets 2 and 2.5 min. A real rehearsal with the T timer
      is still needed.
    - **Not done: the non-expert test** (needs a real person) and a read-through by a native Slovenian speaker.
    - `7w_hipoteze` re-exported from the four results files with Stream A's own code (`web_figures_a.fig_hypotheses(hypothesis_table(load_results()))`,
      no other A figure touched): 8 hypotheses, 2 supported (C2, E); A2 0.734, F 0.585 after Holm. Jovan: rerun `python -m analysis.web_figures_a`
      on your data whenever convenient; it should give the same table.

## Requests between streams
(Write "A asks B: ..." or "B asks A: ..." here; the owner of the file makes the change.)
- 2026-10-30 A asks B (and everyone, `collect.py` is frozen): `collect.py` overwrote `data/manifest.json` with only the sources of that run, so every partial run (`--sources sec_fin`, `macro`, ...) wiped the other entries. Proposed change, already in this commit: `merge_manifest()` keeps old entries and replaces the ones that were re-run (test: `tests/test_collect_manifest.py`). The committed manifest currently holds only one entry; run `python collect.py` once (everything is cached) to rebuild it.

- 2026-11-07 A asks B: please check the source lines of chapters 4-5 (`python -m analysis.data_sources`, entries `4_*` and `5_*` in `FIGURE_SOURCES`); I listed `hn_topics_monthly.csv` as built from the posts and text files, and `metro_map_data.csv` as QCEW areas + Gazetteer only (no FHFA/ACS, since the map uses only job and establishment growth). New figures in `viz_text_geo.py` need an entry there too, or the test fails.

- 2026-11-23 B tells A (Jovan): `reports/hypotheses2_b_results.json` is pushed with keys `A2` and `F`, each with `primary.p` and
  `primary.predicted_sign`. B re-exported only `7w_hipoteze.json` from the results files (see Phase 3 (B)) and rebuilt `web/dist/`. Notebook 11 can take B's figures from `analysis.hypotheses2_b.build_figures_b(load_results())`.

- 2026-11-28 B tells A (Jovan): `reports/hypotheses3_b_results.json` is pushed with key `G` (`primary.p` = 0.5163, `primary.predicted_sign` = false),
  figure `web/figures/b/2w_drzave.json` (`analysis/web_figures_b.py` `fig_countries`, `FIGURE_SOURCES` row) and the facts block at the end of
  `docs/methods/G.md` for your chapter 2 screen. Please add G to `HYPOTHESES` for `7w_hipoteze` and notebook 11. Chapter 6 now has the H screen
  (after "Evropa in Slovenija", minutes 2.5 -> 3) and two glossary terms in `web/glossary/b.yml` (`register zaposlenih`, `anketa o delovni sili`).

## Blocked / questions
- 2026-11-25 (A), review of Stream B's round 2 and chapters 5-6: A2 (b = -0.025, p = 0.734) and F (medians West +2.0 % vs East +12.7 %, U = 1762,
  p = 0.292) recomputed independently from the committed inputs (SHA-256 match) and identical; registration `fdd6e00` precedes the code and
  the run. Round 2 Holm: E 0.0008, C2 0.003, F 0.585, A2 0.734, so C2 and E supported, A2 and F not. Small display fixes: `6w_regije`
  title shortened (it was cut off) and every city label shown (`analysis/web_figures_b.py`, agreed display fix); the theme puts the legend
  below the x-axis title (`web_theme.apply`); chapter 8 gets a fourth takeaway from chapters 5-6.
- 2026-11-25: **Round 3 planned** (`docs/tasks/MILESTONE_4_ROUND3.md`, rules `docs/hypotheses/round3/README.md`): G (Stream B) = own central
  bank vs. common shock, EU job vacancies in ICT; H (Stream A) = Slovenia's survey dip checked against the SURS employment register.
  Registrations due Thu 26 Nov, before the data are downloaded.
- 2026-11-25 (A): **H registered** (`docs/hypotheses/round3/H.md`, to be committed before any SURS download): metadata check of SiStat
  0700921S (J62, J63, total; 2000M01-2025M12); collector `collectors/surs.py` (PC-Axis parser), test code `analysis/hypotheses3_a.py`,
  synthetic tests `tests/test_hypotheses3_a.py` (10, passing). Primary changed before registration from Newey-West (over-rejects 24-54 %
  with 24 autocorrelated months) to a simulated null from the 2015-2019 noise (5 %). **Not run on real data yet.**
- 2026-11-25 (A): **H run once** (registration `c28fcb4` committed 15:35:34, SURS file downloaded 15:36:18). Register share of J62+J63 in
  employment 2.06 % (2021) -> 2.30 % (2023), d = +0.238 points (0.211-0.265), p = 0.0001 (simulation floor); persons 18,564 -> 21,475
  (+15.7 %); every secondary the same direction (2024: +0.33; J62 alone +0.24; employees only +0.21; phi 0.9 still p = 0.0001); 2022-2023
  0.11 points above the 2015-2019 trend (no slowdown). Block placebo 0 % with p < 0.05 (the AR(1) model is, if anything, cautious).
  Holm (m = 2) can at most double p, so **H is supported whatever G gives**. Dossier `docs/methods/H.md` (generated, with the facts block for
  Petar's chapter 6 screen), figure `6w_register` (register vs survey, index 2021 = 100), `7w_hipoteze` now has round 3 (G pending), SURS row
  in `web/data/a.md`, H in `web/background/a.md`. The January steps in the register share are seasonal (total employment dips every January).
- 2026-11-28 (B), **done by the coding agent (Claude), not by a person**: **G registered** (`docs/hypotheses/round3/G.md`, commit `849b2ea`,
  13:56:22; collector run 13:56:35). Design check (metadata, counts, flags only): indicator is `JVR`; all 27 countries publish section J NSA and SA,
  France misses 2020Q1, Slovenia flagged `u`; BG and HR have no own 3-month rate in the window (both take the ECB rate); only CZ, HU, PL, RO
  depart from the euro-area rate (SE, DK follow it). Synthetic calibration before registration: cluster-robust t over-rejects 13-21 %, the
  restricted wild cluster bootstrap 2.3-5.5 % on the real rate paths, so it stayed the primary. **Single real run: b = +0.024 (95 % -0.048 to
  +0.097), wild p = 0.516, wrong sign: not supported**; Holm (m = 2) leaves 0.516. Placebo 3.9 %; power logged before b: 0.16. Every secondary the
  same (lags 0/2, without SI, all industries, leave-one-out). Descriptive: ICT vacancies peaked in 2022Q1 in both the early hikers and the
  ECB-rate countries. Dossier `docs/methods/G.md` (facts block for Jovan), figure `2w_drzave`, chapter 6 screen for H, `web/data/b.md` and
  `web/background/b.md` rows. Not done: a human read-through of the Slovenian text, rehearsal of chapter 6 at 3 minutes.
- 2026-11-29 (A): review of G (Stream B). Registration `849b2ea` precedes the run `837ac39`; design checks and synthetic calibration are
  disclosed (wild cluster bootstrap holds about 5 %, CR1 t over-rejects 13-21 %). Result b = +0.024 (CR1 interval -0.048 to +0.097),
  wild p = 0.516, so **G not supported**; round 3 Holm: H 0.0002, G 0.516. Not yet recomputed independently (the Eurostat files are on
  Petar's machine; Jovan to run `python collect.py --sources eurostat_g`, then compare hashes). Chapter 2 gets the G screen (2 -> 2.5 min,
  total 16 of 20); `7w_hipoteze` re-exported with round 3 complete (3 of 10 supported); display fix in `2w_drzave` (subtitle and the
  blue label were cut off; rebuilt from the results file, data unchanged); `7w_hipoteze` sources list the two new Eurostat files.
- 2026-11-29 (A): **G recomputed independently**: the Eurostat files downloaded on Jovan's machine have the same SHA-256 as in
  `reports/hypotheses3_b_results.json`; b = +0.02433 and CR1 se 0.03523 reproduced exactly with separate code (wild bootstrap p not re-run).
- 2026-11-29 (A): **Notebook 11** `notebooks/11_hipoteze2_SL.ipynb` (+ `reports/11_hipoteze2_SL.html`): rounds 2 and 3 as two families
  (Holm m = 4 and m = 2), all three rounds summarised (3 of 10 supported: C2, E, H), one section per hypothesis with figure, four explanation
  parts and sources; Stream B's A2, F and Slovenia figures from `hypotheses2_b.build_figures_b` (their "decided in notebook 11" sentence is
  replaced by the verdict). Module `analysis/hypotheses23_viz.py` reads only the results files (H's figure also needs the SURS file);
  tests `tests/test_hypotheses23_viz.py`; figure names shared with the website, so no new `FIGURE_SOURCES` rows.

## Final presentation (after milestone 4; talk capped at about 15 minutes)
Reviewer notes 2026-12-06: (1) a few creative visualizations, (2) go deep on 2-3 hypotheses (chosen: E and H), (3) "podjetje-let" unclear,
(4) hypotheses must read as clearly defined, measurable and testable.
- [x] (A) 2026-12-06, notes 3 and 4: every hypothesis restated from its registration (who, what in which units, period, comparison, direction)
  in `hypotheses_viz.STATEMENT` and `hypotheses23_viz.STATEMENT`, shown in a box under each heading in notebooks 10 and 11 with the test in
  plain words and the verdict rule; A2's "počasneje" now says percentage points (Petar to confirm). C2's unit is a "primer" (one company in one
  year), explained under the chart and in its subtitle; log points replaced by approximate percentage points. Notebooks re-run.
- [x] (A) 2026-12-06, notes 1 and 2: deep dive E in chapter 4 (5 screens: question and hypothesis, data funnel `4w_lijak`, the "heartbeat"
  chart `4w_srcni_utrip` = announcements by business day from the nearest earnings report: 132 on the report day vs 11.4 by chance, checks,
  takeaway); deep dive H as its own chapter `06b_slovenija` (question, survey vs register table, the pre-registration calibration
  `6bw_kalibracija` (simulated data: Newey-West 24/31/54 % vs our test 5.3/5.1/5.6 %), result `6w_register`, takeaway). Both reproduce the
  registered numbers exactly (219 vs 79.05; calibration rates). Cuts in A's chapters: chapter 1 without the Challenger screen (now in a
  speaker note), chapter 3 without the size screen, chapter 7 without "how we know tests work", chapter 4 without the stock screen (both moved
  to `web/background/a.md`). Time 19 of 20: the rest of the cut (chapter 2, B's chapters 5-6) is the next step.
  `web_build` accepts chapter folders like `06b_`; `data_sources.SIMULATED` describes figures drawn from simulated data only.
- [x] (A) 2026-12-06, the cut to 15 minutes (A's take, including B's chapters; B may change it, see the brief for B):
  chapter 2 without the G screen (2.5 -> 2; G in one speaker-note sentence, chapter 7's table and `web/background/b.md`), chapter 3 one chart
  (1), chapter 4 (3), chapter 5 without the juniors screen (2 -> 1.5; answer on b.md), chapter 6 without the Slovenia, H and A2 screens
  (3 -> 1.5; Slovenia now opens chapter 6b with B's `6w_slovenija`; A2 in chapter 7's table and on b.md), chapter 6b (2.5), 7 (1), 8 (1):
  **15 minutes**. Time check now warns above 15 and fails above 17 (`web_build.MAX_MINUTES`). Theme: a screen with a chart is exactly
  one window high and the chart takes the room left (checked: no screen taller than 1366x768, no console errors).
- [ ] (B) Review A's changes and suggestions: `docs/tasks/FINAL_PRESENTATION.md` (rule: the agent proposes, Petar decides, then edits).
- [x] (B) 2026-12-09, reviewer note 1, **done by the coding agent (Claude), changes accepted by Petar**: two new figures in
  `analysis/web_figures_b.py`. `5w_putanja` = one point per year, Hacker News remote share (x) against AI share (y), 2015-2026
  (pandemic: right, 31.8 % -> 83.0 %; after ChatGPT: up and left, AI 17.6 % -> 56.8 %, remote 53.7 %). `6w_tezisce` = slope chart of each
  metro's share of IT-services jobs 2019 -> 2024, 12 biggest metros, shares among the 263 metros usable in both years (not the US total;
  Chicago, Houston, Atlanta withheld): Dallas 5.5 % -> 7.9 % (+2.3 points) passes San Francisco and San Jose, Boston -1.2 points.
  Chapter 5 now has one screen (`5w_putanja`, 1.5 -> 1 min), chapter 6 opens with `6w_tezisce` instead of `6w_regije` (1.5 -> 2 min);
  total still 15. Old figures `5w_daljava`, `5w_ui`, `6w_regije` are **kept** in the builder and `FIGURE_SOURCES` as spares (Petar's choice).
  New helpers `metro_shares`, `_dodge`, `facts()["shares"]`; 5 new tests; 570 tests pass; `web/dist/` rebuilt. Figures looked at as PNG;
  **not checked** as screens in a browser at 1366x768 (headless Chrome screenshot did not render the page) and not rehearsed aloud.
- [x] (B) 2026-12-09, same day, **done by the coding agent (Claude), changes accepted by Petar**: chapter 6's first screen now shows
  `6w_tezisce_3d` (`fig_shift_3d`): the same shares as `6w_tezisce` as a 3D map, a pair of bars per metro (grey 2019, blue/orange 2024)
  on the US outline (`geo.US48_OUTLINE`, works offline), orthographic camera, turnable with the mouse; crowded metros (east coast,
  SF/San Jose, Dallas/Austin) moved by `BAR_BASE` with a thin line to their real place (display only). Exact numbers above each pair and
  in the hover, because 3D heights are hard to compare. `6w_tezisce` (slope) kept as a spare; `metro_shares` now carries lat/lon.
  2 new tests; 572 tests pass; `--check` 15 of 17 minutes; `web/dist/` rebuilt. Figure looked at as PNG (kaleido); not checked in the
  site at 1366x768 and not rehearsed aloud.
- (A) 2026-12-09: candidate charts on a preview page only (`analysis/web_preview_a.py` -> `web/build/predogled.html`: story loop, dot grids,
  evidence ruler); not in the presentation. Plan for two interactive visualizations of E: `docs/tasks/INTERACTIVE_VIZ.md`.
- (A) 2026-12-09, review of B's `57037f8`: numbers of `6w_tezisce` recomputed (263 metros; Dallas 5.54 -> 7.87 %, Boston -1.17 points) and
  correct; both new screens checked in a browser at 1366x768 with WebGL: fit one screen, no console errors. Open: overlapping labels in both
  new charts, subtitles cut off; the 3D map needs WebGL; suggestions 1-2 of `FINAL_PRESENTATION.md` (A2 wording, "počasneje") not done yet.
- (A) 2026-12-09, display fixes in B's `analysis/web_figures_b.py` (labels only, no numbers changed): `5w_putanja` labels 2016-2018 dropped (hover keeps them), pandemic note and ChatGPT callout moved to empty space, subtitle shortened; `6w_tezisce_3d` east-coast and moved west-coast bars re-placed, their labels set beside the bars at ground level, subtitle shortened. Checked in a browser at 1366x768 with WebGL: no overlapping text. Test for the path labels updated; 572 tests pass. Map size left for B to decide.
- (A) 2026-12-09, **interactive visualizations (plan `docs/tasks/INTERACTIVE_VIZ.md`, ideas 1 and 2), built and checked, not yet reviewed by
  John**: new element type `{{interaktivno: ime[@prizor] | nadomestni_graf}}` (`web_build`, `app.js`, `theme.css`, contract section
  "Interactive elements"): Canvas 2D, seeded, inlined (still one offline file), fallback chart if the code fails or there is no canvas.
  Data: `python -m analysis.web_interactive_a` -> `web/interactive/a/` (counts and anonymous p_i only; stops if any number differs from
  `reports/`): funnel 4,626 / 911 / 905 / 864 / 708, 219 near a report, expected 79.05; H d = 0.238, noise sd 0.0138.
  Elements: `e_pike` (chapter 4: the wave by month, the registered rules remove dots step by step, then the 708 fly to working days from
  the nearest report), `e_simulacija` (E test run live: shuffle, 1000 runs, reveal 219), `h_simulacija` (06b result: AR(1) noise years,
  1000 runs, reveal +0.24). Browser vs Python, 10,000 runs: E mean 78.9 (79.05), sd 8.45 (8.36); H sd 0.0137 (0.0138). Chapter 4 gets one
  screen more (3 -> 3.5 min, **total 15.5: above the 15-minute cap**, build warns); the E test screen no longer states 79 and 219 before the
  animation shows them; 06b's result screen shows `h_simulacija` instead of `6w_register` (now its fallback). Checked at 1366x768: every
  screen one window high, no console errors, arrow keys and Space still move screens after clicking, fallback shown when canvas is off.
  New tests: `tests/test_web_build.py` (element build and checks), `tests/test_web_interactive_a.py` (stages on a synthetic tracker; JS vs
  Python when Node.js is installed). Not rehearsed aloud; not checked on the projector laptop.
- (A) 2026-12-09, John's request: `e_pike` no longer plays by itself; each step is a click on "Naprej" ("Nazaj" one step back, "korak N od M" shown; a click during a move finishes it). Arriving on a screen shows a still picture (coming back: the last step). Contract: nothing in an interactive element moves by itself. The two simulations already waited for clicks.
