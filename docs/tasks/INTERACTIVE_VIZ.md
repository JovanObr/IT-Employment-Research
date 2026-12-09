# Plan: two interactive visualizations for the E deep dive (Stream A)

Written 2026-12-09. Goal: one or two visualizations that make people say "that's a good way of showing that", by showing **how we tested**,
not only the result. Target: the next milestone; if done earlier, the current one. The talk stays at 15 minutes: both replace existing
screens' charts, they do not add screens.

## Status (2026-12-09)
Both ideas built and checked in a browser (steps 1-4 and most of 5; see `docs/STATUS.md`). Decided during the build: idea 2 runs over **two**
screens (`e_pike@1`: wave and rules; `e_pike@2`: the 708 by working day), idea 1 for E stays on the "Test" screen, so chapter 4 has one screen
more (3.5 minutes; total 15.5). Idea 1 for H replaces `6w_register` on the 06b result screen. Open: John's review, rehearsal with the timer,
the projector laptop, telling Petar (the contract changed; his chapters are untouched).

## The two ideas
**1. "Test it yourself": the simulation behind E, run live.** A schematic year strip with report windows (shaded, 11 % of the year, as on
average in the data). Button "Premešaj": all 708 announcements jump to random working days; a counter shows how many land in a window
(about 79). Button "1000-krat": the simulation runs fast and a histogram of the counts builds up (a hump between about 55 and 105). Button
"Pokaži resnico": a marker drops in at **219**, far outside the hump. The same component, with other data, shows H: the month-to-month noise
hump and the register's real change (+0.24 points, about 17 noise standard deviations away). Replaces the chart on the E "Test" screen (the
current heartbeat chart stays as the fallback and moves to the next screen if we keep both).

**2. One set of dots that tells the whole E story.** Each announcement is a dot, and the same dots move across three consecutive screens:
(a) 4,626 dots stacked by month on a 2020-2026 timeline (the wave); (b) step by step the dots that the registered rules remove slide away and
fade, leaving 708 (the funnel, without a funnel chart); (c) the 708 fly into the heartbeat histogram by working days from the nearest report,
and the spike on report day builds itself from dots the audience has been following. Replaces the funnel (`4w_lijak`) and heartbeat
(`4w_srcni_utrip`) charts on the "Podatki" and "Test" screens.

## How it fits the site (one new element type, documented in `web/CONTRACT.md`)
- New chapter tag `{{interaktivno: <name> | <fallback figure>}}`, e.g. `{{interaktivno: e_simulacija | 4w_srcni_utrip}}`. The build inlines
  `web/interactive/a/<name>.json` (data) and `web/assets/interactive/<name>.js` (code), like figures; the page stays one offline file.
- Canvas 2D, no library and no WebGL (works on any laptop and projector machine; Petar's 3D map needs WebGL, ours must not).
- If the script fails or the browser is old, the fallback figure is shown instead (the page never shows an empty box).
- Buttons are inside the component; arrow keys and Space keep moving between screens (the component never captures them). A "Preskoči na
  rezultat" button for the live talk.
- Seeded random numbers (same sequence on every run), so a rehearsal and the talk look the same.
- `web_build --check` learns the tag: unknown component, missing data, missing code or missing sources row is an error.
- Sources: the same `FIGURE_SOURCES` rows as the charts they replace (same data), plus the code path in the source line.

## Data (aggregates only, as for every figure on the site)
- **Idea 1, E:** the 708 per-announcement chances p_i of landing near a report by chance (rounded to 4 decimals, no company, no date; they
  are what `hypotheses2_a.event_table` computes), and the observed 219. Check: mean and spread of the JS simulation equal the Python ones
  (mean 79.05, sd = sqrt(sum p_i(1 - p_i))).
- **Idea 1, H:** phi, innovation sd and the observed d from `reports/hypotheses3_a_results.json` (no new data).
- **Idea 2:** **counts only**, never one row per announcement: the number of announcements per (month, the step at which the rules removed it)
  and, for the 708, per (month, working-day offset). The dots are drawn in JS from these counts, so no tracker row is published. Check: the
  counts add up to 4,626 / 911 / 905 / 864 / 708 and to the heartbeat histogram already on the site.

## Steps and effort
| # | Step | Effort | Done when |
|---|---|---|---|
| 1 | Element type in `web_build` (tag, inlining, checks, fallback), contract section, tests | 0.5 day | a dummy component builds, `--check` catches each error, fallback shows when the script throws |
| 2 | Idea 1 for E: data export, component, buttons, histogram, reveal | 1 day | JS mean/sd match Python; runs at 60 fps on a laptop; looks right at 1366x768 |
| 3 | Idea 1 for H (same component, other data) | 0.5 day | the H screen uses it; hump and marker match the registered numbers |
| 4 | Idea 2: counts export, three-scene animation driven by entering each screen | 1.5-2 days | counts add up; smooth with 4,626 dots; works forwards and backwards (arrow keys both ways) |
| 5 | Integration: chapter text and speaker notes, rehearsal with the timer, browser check, Petar informed | 0.5 day | 15 minutes, no screen needs scrolling, both run offline from `web/dist/index.html` |
Order: 1 -> 2 (preview page first, as for the three candidate charts) -> decision -> 3 -> 4 -> 5. Idea 1 alone is worth doing even if 2 slips.

## Risks
- Live demo failure: seeded runs, "Preskoči na rezultat", automatic fallback figure, and we rehearse on the projector laptop.
- Performance with 4,626 dots: Canvas 2D handles it; if not, dots for removed announcements are drawn as groups of 5 (said in the caption).
- Honesty: the year strip in idea 1 is **schematic** (each company's real windows differ; the simulation itself uses each announcement's own
  chance). The caption says so.
