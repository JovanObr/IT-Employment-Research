# Final presentation (January 2027): reviewer notes, what Stream A did, and what Stream B may change

Written 2026-12-06 by Stream A. **Read this whole file before changing anything.** The talk is capped at **about 15 minutes** (confirmed by the
reviewer on 2026-12-06; not strictly enforced, but we follow it). The build now warns above 15 minutes and fails above 17.

## 1. The reviewer's notes (2026-12-06)
1. Add a couple of "outside the box" visualizations: creative, eye-catching, interesting.
2. Focus on at most 3, preferably 2, of our hypotheses and go into detail: what we did, how, why, what we concluded.
3. Notebook 11, C2's chart: "771 podjetje-let" / "79 podjetje-let" was not understood. Jargon must be explained or removed.
4. Hypotheses must be written so that they are **clearly defined, measurable and testable**. Flagged: E ("napovedi pridejo v treh delovnih dneh
   okoli poročila pogosteje kot po naključju") and **A2** ("so rasle počasneje": not wrong, but should say exactly what is measured).

## 2. What Stream A did (all uncommitted work is described in `docs/STATUS.md`, section "Final presentation")
- **Notes 3 and 4.** Every hypothesis (all 10, both streams) is restated from its registration: who is measured, what in which units, over which
  period, compared with what, in which direction. They live in `analysis/hypotheses_viz.py` (`STATEMENT`, `TEST`, round 1: A, B, C, D) and
  `analysis/hypotheses23_viz.py` (`STATEMENT`, `TEST`, rounds 2-3: C2, E, A2, F, H, G). Notebooks 10 and 11 show them in a box under each
  section heading (`hypothesis_box`) and in the summary tables. These are restatements, **not amendments**: the registrations do not change.
  C2's unit is now called a "primer" (one company in one year), explained under the chart; log points became percentage points.
- **Notes 1 and 2.** We chose **E and H** for the deep dives (E: the strongest and most visual result; H: answers the reviewer's Slovenia
  question and shows how we caught a bad test before registering).
  - Chapter 4 (`web/chapters/04_se_je_res_zgodilo/`): C2 in one screen, then E in five: question and hypothesis, the data funnel
    (`4w_lijak`), the **"heartbeat" chart** (`4w_srcni_utrip`: announcements by business day from the nearest earnings report; 132 on the report
    day vs 11 by chance), checks, takeaway.
  - New chapter `web/chapters/06b_slovenija/` (owner A, shown after your chapter 6): question with **your `6w_slovenija` chart**, hypothesis and a
    survey-vs-register table, the **calibration chart** (`6bw_kalibracija`: on simulated data the planned test "found" a change 24-54 % of the
    time, ours 5 %), the result (`6w_register`), takeaway.
- **The 15-minute cut** (see the budget in section 4). In Stream A's chapters: chapter 1 lost the Challenger screen, chapter 2 the G screen,
  chapter 3 the company-size screen, chapter 4 the stock-market screen, chapter 7 its second screen. Their answers moved to speaker notes and to
  `web/background/a.md`.
- **Site.** A screen with a chart is now exactly one window high (checked at 1366x768: nothing overflows). Chapter folders may carry a letter
  (`06b_`). A chart drawn from simulated data only has an empty `FIGURE_SOURCES` row plus a description in `analysis/data_sources.SIMULATED`.

## 3. What Stream A changed in Stream B's files (our take; you may keep, change or undo each)
| File | Change | Why | Where the removed content is now |
|---|---|---|---|
| `web/chapters/05_kaj_se_je_spremenilo/chapter.md` | Screen "Za mlade ne moremo reči" removed; minutes 2 -> 1.5 | time | `web/background/b.md` ("Zakaj ne pokažete, kaj se je zgodilo z deli za mlade?") |
| `web/chapters/06_kje/chapter.md` | Screens "Evropa in Slovenija", "Je bil slovenski padec pravi?" (H), "Je Slovenija v anketi padla, ker je začela visoko?" (A2) removed; `question` and the takeaway no longer mention Slovenia; minutes 3 -> 1.5 | time; Slovenia now has its own chapter (06b), the H screen duplicated it | `6w_slovenija` opens chapter 06b; A2 is in chapter 7's table and on b.md |
| (no file change) `web/figures/b/6w_dohitevanje.json`, `2w_drzave.json` | no longer shown on the site | A2 and G screens removed | `2w_drzave` is still used in notebook 11 |
Earlier display fixes (2026-11-25/29, recorded in STATUS) in `analysis/web_figures_b.py` stay as they are.

## 4. Minute budget (total 15; the build warns above 15, fails above 17)
| Chapter | Owner | Minutes |
|---|---|---|
| 01 Kaj se je zgodilo? | A | 1.5 |
| 02 Zakaj takrat? | A | 2 |
| 03 Koga je zadelo? | A | 1 |
| 04 Se je res zgodilo? (C2 + deep dive E) | A | 3 |
| 05 Kaj se je spremenilo pri delovnih mestih? | **B** | **1.5** |
| 06 Kje? | **B** | **1.5** |
| 06b Je Slovenija res izgubila strokovnjake IT? (deep dive H) | A | 2.5 |
| 07 Kaj smo dokazali in česa ne? | A | 1 |
| 08 Kaj to pomeni? | A | 1 |
**Your chapters together have 3 minutes.** Anything you add there must replace something there. If you think B's part needs more than
3 minutes, propose which A screen to cut in `docs/STATUS.md` (Notes, Stream B) and Jovan decides; do not edit A's chapters for it.

## 5. What may change, and what may not
**Open (your choice):** wording, screen order and selection in chapters 05 and 06, your figures (`analysis/web_figures_b.py`, `web/figures/b/`),
your glossary, background and data pages (`web/glossary/b.yml`, `web/background/b.md`, `web/data/b.md`), your explanation texts in
`analysis/hypotheses2_b.py` / `analysis/hypotheses3_b.py` (`explain_*`), and the restated sentences of **your** hypotheses (A, B in
`analysis/hypotheses_viz.py`; A2, F, G in `analysis/hypotheses23_viz.py`: only those dictionary entries in `STATEMENT` and `TEST`).
**Closed (never change):** registrations (`docs/hypotheses/**`), results files (`reports/*_results.json`), the tests' logic, samples and
thresholds, Stream A's chapters and figures. A restated hypothesis must say exactly what the registration says, only more plainly.

## 6. Suggestions for Stream B (all optional; Petar decides)
1. **Confirm the restated A2, F, G, A, B** (section 2). In particular A2 now reads: "V 27 državah EU je sprememba deleža strokovnjakov IKT med
   vsemi zaposlenimi od 2021 do 2024, v odstotnih točkah, tem manjša, čim večji je bil izhodiščni delež (povprečje 2019-2020): naklon premice
   med izhodiščem in spremembo je manjši od 0." Check it against `docs/hypotheses/round2/A2_F.md`.
2. **The same fix in your own texts (reviewer note 4):** "rasle počasneje" still appears in `analysis/hypotheses2_b.py` (`explain_a2`, part
   `zakaj`), `web/background/b.md` (A2 row and the answer about the starting level) and `docs/methods/A2.md` (Slovenian reading). Say
   "spremenil za manj odstotnih točk" or similar.
3. **One "outside the box" chart for your chapters (reviewer note 1),** replacing one of the current ones, not adding time. Ideas: an animated
   map of IT job growth by metro, year by year, with a play button (plotly frames work offline); a "before and after" slope chart of the remote
   and AI shares per year; a small-multiples "sparkline wall" of the Hacker News topics. Keep the theme's colour roles and a conclusion-first title.
4. **Chapter 6 choice:** with 1.5 minutes, the cities chart and the coasts (F) are both there. If you prefer, swap the coasts for something else;
   F was the reviewer's own question in milestone 3, which is why we kept it.
5. **Unused figures:** `6w_dohitevanje` is no longer on the site. Keep the file (harmless) or remove it with its `FIGURE_SOURCES` row and its
   builder entry in the same commit (the tests check that names and rows match).
6. **Speaker notes:** after the cuts, check that your `{{govor}}` notes still make sense (e.g. no "as we saw on the previous screen" pointing at a
   removed screen) and that chapter 5's takeaway still fits without the juniors screen (it mentions juniors; that is fine, the answer is on b.md).

## 7. The rule for the agent (mandatory)
**Before changing any file, the agent writes Petar a numbered list of proposed changes: for each, the file, what changes, and one line on why
(reviewer note, time, clarity). It then asks Petar to accept, reject or replace each one, and waits.** It makes only the changes Petar accepted,
plus any change Petar asks for himself (those go through the same list first, so Petar sees them written down). Keeping everything as it is is
a valid answer. After the changes: `python -m analysis.web_build --check` (no error, total <= 15 minutes unless agreed), `pytest` green,
`python -m analysis.web_build` to rebuild `web/dist/index.html`, look at changed screens in a browser at 1366x768 (nothing should need
scrolling), then a dated line under Stream B in `docs/STATUS.md`. Work on `main` as before: `git pull --rebase origin main` first and before
every push, commit only your own files, push only when tests are green and Petar has approved the commit.

## 8. Prompt to paste into the agent
"You are the Stream B agent on this repository. Read AGENTS.md, docs/STATUS.md (section 'Final presentation'), docs/tasks/FINAL_PRESENTATION.md,
web/CONTRACT.md, then web/chapters/05_kaj_se_je_spremenilo/chapter.md, web/chapters/06_kje/chapter.md, web/chapters/06b_slovenija/chapter.md
and web/chapters/04_se_je_res_zgodilo/chapter.md (the last two show the new style), docs/hypotheses/round2/A2_F.md and docs/hypotheses/round3/G.md.
Follow section 7 of FINAL_PRESENTATION.md exactly: before editing anything, give Petar a numbered list of proposed changes (file, change, one-line
reason) covering the suggestions in section 6 that you think are worth doing, ask him to accept, reject or replace each, and wait. Petar may also
add his own ideas; write those into the same list before doing them. Never change registrations, results files, test logic or Stream A's files
(the only exceptions are the A, B, A2, F, G entries of STATEMENT and TEST in analysis/hypotheses_viz.py and analysis/hypotheses23_viz.py).
Keep chapters 05 and 06 within 3 minutes together. All visible text is plain Slovenian for a general audience. Work on main: git pull --rebase
origin main before you start and before every push; push only with green tests and Petar's approval."
