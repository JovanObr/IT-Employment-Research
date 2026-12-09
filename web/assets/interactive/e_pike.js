// One set of dots that tells the whole E story, across two screens (chapter tag @1 and @2).
// Scene 1: every announcement on the Layoffs.fyi list is a dot, stacked by month (the wave); then the rules registered for E remove dots
// step by step (the funnel, without a funnel chart), leaving 708. Scene 2: the 708 fly to working days from the company's nearest report
// and the spike on report day builds itself; the orange line is the count expected if every day were random.
// Data: web/interactive/a/e_pike.json (analysis/web_interactive_a.py): COUNTS only, per (month, step) and per (month, working-day offset).
// The dots are drawn from those counts; no announcement's company or date is in the page.
(function () {
  "use strict";
  const IA = window.IA, C = IA.C;
  const COL = ["main", "contrast", "context", "light"];

  // the dots: one per tracker row, by month; within a month the ones that pass more rules lie lower, so each rule takes dots off the top
  function buildDots(d) {
    const month = [], stage = [], offset = [];
    const offs = {};
    d.sample_by_month_offset.forEach(function (r) { (offs[r[0]] = offs[r[0]] || []).push([r[1], r[2]]); });
    d.months.forEach(function (m, mi) {
      const o = (offs[m] || []).sort(function (a, b) { return a[0] - b[0]; });
      const flat = [];
      o.forEach(function (x) { for (let k = 0; k < x[1]; k++) flat.push(x[0]); });
      for (let s = 4; s >= 0; s--) {
        const n = d.by_month_step[mi][s];
        for (let k = 0; k < n; k++) { month.push(mi); stage.push(s); offset.push(s === 4 ? flat[k] : 0); }
      }
    });
    return { n: month.length, month: Int16Array.from(month), stage: Int8Array.from(stage), offset: Int8Array.from(offset) };
  }

  function make(stage, data, opts) {
    const scene = opts.scene === 2 ? 2 : 1, f = IA.frame(stage), ctx = f.ctx, anim = IA.animator(opts.fail);
    const D = buildDots(data), N = D.n, M = data.months.length, span = data.span, win = data.window;
    if (N !== data.funnel[0]) throw new Error("število pik se ne ujema s seštevki");
    const rnd = IA.rng(4626), jitter = new Float32Array(N);
    for (let i = 0; i < N; i++) jitter[i] = rnd();
    let L, cur, active = 0, labels = 0, done = false;   // cur: what is on screen; active: funnel row; labels: scene 2 annotations shown (0..1)

    // ------------------------------------------------------------------ layouts (pixel positions for every dot)
    function layout() {
      const w = f.w, h = f.h, panel = Math.min(270, w * 0.25);
      L = { w: w, h: h, panel: panel, P: { x: 10, y: 34, w: w - panel - 30, h: h - 34 - 40 } };
      L.P.b = L.P.y + L.P.h;
      L.wave = waveGrid(Math.max.apply(null, data.by_month_step.map(function (r) { return r[0] + r[1] + r[2] + r[3] + r[4]; })));
      L.zoom = waveGrid(Math.max.apply(null, data.by_month_step.map(function (r) { return r[4]; })));
      heartGrid();
    }
    function fitPitch(colW, tallest, height, maxP) {
      for (let p = maxP; p > 1.6; p -= 0.1) {
        const k = Math.max(1, Math.floor(colW / p));
        if (Math.ceil(tallest / k) * p <= height) return { p: p, k: k };
      }
      return { p: 1.6, k: Math.max(1, Math.floor(colW / 1.6)) };
    }
    function waveGrid(tallest) {
      const P = L.P, colW = P.w / M, g = fitPitch(colW, tallest, P.h - 8, 9);
      const x = new Float32Array(N), y = new Float32Array(N), seen = new Int16Array(M);
      for (let i = 0; i < N; i++) {
        const m = D.month[i], j = seen[m]++;
        x[i] = P.x + m * colW + (colW - g.k * g.p) / 2 + (j % g.k + 0.5) * g.p;
        y[i] = P.b - (Math.floor(j / g.k) + 0.5) * g.p;
      }
      return { x: x, y: y, r: g.p * 0.4, colW: colW };
    }
    // scene 2 columns: one per working day from the nearest report (-15..+15), and a wider pile at each edge for the ones farther away
    function heartGrid() {
      const P = L.P, units = 3 + 0.8 + (2 * span + 1) + 0.8 + 3, u = P.w / units;
      const cols = {};
      function colOf(o) {
        if (o < -span) return { x0: P.x, w: 3 * u };
        if (o > span) return { x0: P.x + (units - 3) * u, w: 3 * u };
        return { x0: P.x + (3.8 + o + span) * u, w: u };
      }
      let tallestN = 0, tallestE = 0;
      const cnt = {};
      for (let i = 0; i < N; i++) if (D.stage[i] === 4) cnt[D.offset[i]] = (cnt[D.offset[i]] || 0) + 1;
      Object.keys(cnt).forEach(function (o) { if (Math.abs(o) > span) tallestE = Math.max(tallestE, cnt[o]); else tallestN = Math.max(tallestN, cnt[o]); });
      let g = fitPitch(u, tallestN, P.h - 40, 10);
      const ge = { k: Math.max(1, Math.floor(3 * u / g.p)) };
      if (Math.ceil(tallestE / ge.k) * g.p > P.h - 40) g = { p: (P.h - 40) / Math.ceil(tallestE / ge.k), k: g.k };
      const x = new Float32Array(N), y = new Float32Array(N), seen = {};
      const order = [];
      for (let i = 0; i < N; i++) if (D.stage[i] === 4) order.push(i);
      order.sort(function (a, b) { return D.offset[a] - D.offset[b] || D.month[a] - D.month[b]; });
      order.forEach(function (i) {
        const o = D.offset[i], c = cols[o] || (cols[o] = colOf(o)), k = Math.max(1, Math.floor(c.w / g.p)), j = seen[o] = (seen[o] || 0) + 1;
        x[i] = c.x0 + (c.w - k * g.p) / 2 + ((j - 1) % k + 0.5) * g.p;
        y[i] = P.b - (Math.floor((j - 1) / k) + 0.5) * g.p;
      });
      L.heart = { x: x, y: y, r: g.p * 0.4, u: u, p: g.p, k: g.k, colOf: colOf, cnt: cnt };
    }

    // ------------------------------------------------------------------ states: position, opacity and colour of every dot
    function state(kind, k) {
      const s = { x: new Float32Array(N), y: new Float32Array(N), a: new Float32Array(N), c: new Uint8Array(N), r: L.wave.r };
      const W = L.wave, Z = L.zoom, H = L.heart;
      for (let i = 0; i < N; i++) {
        const st = D.stage[i];
        if (kind === "rain") { s.x[i] = W.x[i]; s.y[i] = L.P.y - 10 - jitter[i] * 60; s.a[i] = 0; s.c[i] = 0; continue; }
        if (kind === "wave") {                       // after removing the first k steps (k = 0: everything is there)
          const gone = st < k;
          s.x[i] = W.x[i]; s.y[i] = gone ? W.y[i] - 40 - jitter[i] * 40 : W.y[i]; s.a[i] = gone ? 0 : 1; s.c[i] = 0;
          continue;
        }
        if (kind === "zoom") { s.r = Z.r; s.x[i] = st === 4 ? Z.x[i] : W.x[i]; s.y[i] = st === 4 ? Z.y[i] : W.y[i] - 60; s.a[i] = st === 4 ? 1 : 0; s.c[i] = 0; continue; }
        if (kind === "heart") {
          s.r = H.r;
          if (st !== 4) { s.x[i] = W.x[i]; s.y[i] = -20; s.a[i] = 0; continue; }
          const o = D.offset[i];
          s.x[i] = H.x[i]; s.y[i] = H.y[i]; s.a[i] = 1; s.c[i] = Math.abs(o) <= win ? 0 : Math.abs(o) > span ? 3 : 2;
        }
      }
      return s;
    }
    function highlight(s, k) { const t = copy(s); for (let i = 0; i < N; i++) if (D.stage[i] === k && t.a[i] > 0) t.c[i] = 1; return t; }
    function copy(s) { return { x: s.x.slice(), y: s.y.slice(), a: s.a.slice(), c: s.c.slice(), r: s.r }; }
    function between(s0, s1, t, spread) {        // every dot moves on its own clock (spread = how far apart the clocks are)
      const s = { x: new Float32Array(N), y: new Float32Array(N), a: new Float32Array(N), c: s1.c, r: IA.lerp(s0.r, s1.r, IA.ease(t)) };
      for (let i = 0; i < N; i++) {
        const ti = IA.ease(Math.max(0, Math.min(1, (t - jitter[i] * spread) / (1 - spread))));
        s.x[i] = IA.lerp(s0.x[i], s1.x[i], ti); s.y[i] = IA.lerp(s0.y[i], s1.y[i], ti); s.a[i] = IA.lerp(s0.a[i], s1.a[i], ti);
      }
      return s;
    }

    // ------------------------------------------------------------------ drawing
    function draw() {
      ctx.clearRect(0, 0, L.w, L.h);
      if (scene === 1) axisMonths(); else axisDays();
      dots(cur);
      if (scene === 1) panelSteps(); else panelHeart();
    }
    function dots(s) {
      const groups = [[], [], [], []], fading = [];
      for (let i = 0; i < N; i++) {
        if (s.a[i] <= 0.01) continue;
        if (s.a[i] < 0.99) fading.push(i); else groups[s.c[i]].push(i);
      }
      const r = s.r;
      groups.forEach(function (ids, g) {
        if (!ids.length) return;
        ctx.fillStyle = C[COL[g]];
        ctx.beginPath();
        for (let j = 0; j < ids.length; j++) { const i = ids[j]; ctx.moveTo(s.x[i] + r, s.y[i]); ctx.arc(s.x[i], s.y[i], r, 0, 6.2832); }
        ctx.fill();
      });
      for (let j = 0; j < fading.length; j++) {
        const i = fading[j];
        ctx.globalAlpha = s.a[i]; ctx.fillStyle = C[COL[s.c[i]]];
        ctx.beginPath(); ctx.arc(s.x[i], s.y[i], r, 0, 6.2832); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    function axisMonths() {
      const P = L.P, colW = P.w / M;
      ctx.strokeStyle = C.context; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(P.x, P.b + 0.5); ctx.lineTo(P.x + P.w, P.b + 0.5); ctx.stroke();
      data.months.forEach(function (m, i) {
        if (m.slice(5) !== "01" && i !== 0) return;
        const x = P.x + i * colW;
        ctx.beginPath(); ctx.moveTo(x, P.b); ctx.lineTo(x, P.b + 5); ctx.stroke();
        IA.text(ctx, m.slice(0, 4), x + 3, P.b + 19, { size: 13, color: C.muted });
      });
      IA.text(ctx, "vsaka pika je ena napoved odpuščanja, razvrščena po mesecu objave", P.x, 16, { size: 13, color: C.muted });
    }
    function axisDays() {
      const P = L.P, H = L.heart;
      const a = H.colOf(-win), b = H.colOf(win);
      ctx.fillStyle = "rgba(0,0,0,0.06)";
      ctx.fillRect(a.x0, P.y + 6, b.x0 + b.w - a.x0, P.h - 6);
      IA.text(ctx, "okno testa: ±" + win + " delovni dnevi", (a.x0 + b.x0 + b.w) / 2, P.y + 20, { size: 12, color: C.muted, align: "center" });
      ctx.strokeStyle = C.context; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(P.x, P.b + 0.5); ctx.lineTo(P.x + P.w, P.b + 0.5); ctx.stroke();
      [-15, -10, -5, 0, 5, 10, 15].forEach(function (o) {
        const c = H.colOf(o), x = c.x0 + c.w / 2;
        ctx.beginPath(); ctx.moveTo(x, P.b); ctx.lineTo(x, P.b + 5); ctx.stroke();
        IA.text(ctx, o > 0 ? "+" + o : o === 0 ? "0" : "−" + (-o), x, P.b + 19, { size: 13, color: o === 0 ? C.ink : C.muted, align: "center", weight: o === 0 ? "700" : "400" });
      });
      const le = H.colOf(-span - 1), re = H.colOf(span + 1);
      IA.text(ctx, "dlje prej", le.x0 + le.w / 2, P.b + 19, { size: 12, color: C.muted, align: "center" });
      IA.text(ctx, "dlje pozneje", re.x0 + re.w / 2, P.b + 19, { size: 12, color: C.muted, align: "center" });
      IA.text(ctx, "delovni dnevi od najbližjega četrtletnega poročila (0 = dan poročila)", P.x + P.w / 2, P.b + 37,
        { size: 13, color: C.muted, align: "center" });
      if (labels <= 0) return;
      // the count expected on each day if every announcement fell on a random working day of its year (orange, dashed)
      const e = data.expected_by_offset;
      ctx.save();
      ctx.globalAlpha = labels;
      ctx.strokeStyle = C.contrast; ctx.lineWidth = 3; ctx.setLineDash([7, 5]);
      ctx.beginPath();
      for (let o = -span; o <= span; o++) {
        const c = H.colOf(o), yv = P.b - (e[o + span] / H.k) * H.p;
        if (o === -span) ctx.moveTo(c.x0, yv); else ctx.lineTo(c.x0, yv);
        ctx.lineTo(c.x0 + c.w, yv);
      }
      ctx.stroke();
      ctx.restore();
      ctx.globalAlpha = labels;
      const z = H.colOf(0), top = P.b - Math.ceil((H.cnt[0] || 0) / Math.max(1, Math.floor(z.w / H.p))) * H.p;
      IA.text(ctx, IA.fmt(H.cnt[0] || 0, 0) + " napovedi na dan poročila", z.x0 + z.w + 8, top + 12, { size: 15, weight: "700", color: C.main });
      IA.text(ctx, "po naključju bi jih bilo okoli " + IA.fmt(e[span], 0), z.x0 + z.w + 8, top + 31, { size: 13, color: C.contrast, weight: "600" });
      [[-span - 1, "dlje prej"], [span + 1, "dlje pozneje"]].forEach(function (x) {
        const c = H.colOf(x[0]), n = H.cnt[x[0]] || 0, t = P.b - Math.ceil(n / Math.max(1, Math.floor(c.w / H.p))) * H.p;
        IA.text(ctx, IA.fmt(n, 0), c.x0 + c.w / 2, t - 6, { size: 12, color: C.muted, align: "center" });
      });
      ctx.globalAlpha = 1;
    }
    function panelSteps() {
      const x = L.w - L.panel, y0 = L.P.y + 4;
      IA.text(ctx, "Pravila, zapisana vnaprej:", x, y0 + 12, { size: 13, color: C.muted });
      data.steps.forEach(function (lab, k) {
        const y = y0 + 44 + k * 44, now = k === active, past = k < active;
        const col = now ? (k === 4 ? C.main : C.ink) : past ? C.context : C.light;
        IA.text(ctx, IA.fmt(data.funnel[k], 0), x, y, { size: now ? 24 : 18, weight: "700", color: col });
        IA.text(ctx, lab, x, y + 17, { size: 12.5, color: now ? C.ink : past ? C.context : C.light });
      });
    }
    function panelHeart() {
      const x = L.w - L.panel, y0 = L.P.y + 4;
      IA.text(ctx, IA.fmt(data.funnel[4], 0) + " napovedi; v oknu ±" + win + " dni:", x, y0 + 12, { size: 13, color: C.muted });
      IA.text(ctx, IA.fmt(data.observed_near, 0), x, y0 + 64, { size: 52, weight: "700", color: C.main, alpha: Math.max(0.15, labels) });
      IA.text(ctx, "po naključju okoli " + IA.fmt(data.expected_near, 0), x, y0 + 90, { size: 15, weight: "600", color: C.contrast, alpha: labels });
      IA.text(ctx, "modro = v oknu, sivo = zunaj okna,", x, y0 + 126, { size: 12.5, color: C.muted, alpha: labels });
      IA.text(ctx, "oranžna črta = če bi bil dan naključen", x, y0 + 143, { size: 12.5, color: C.muted, alpha: labels });
    }

    // ------------------------------------------------------------------ playing
    // a step that moves every dot from wherever it is when the step starts to the target state (computed then, so a resize is safe)
    function moveTo(target, ms, spread, extra) {
      let s0 = null, s1 = null;
      return Object.assign({
        ms: ms,
        frame: function (t) { if (!s0) { s0 = cur; s1 = target(); } cur = between(s0, s1, t, spread); draw(); },
        after: function () { cur = s1 || target(); draw(); },
      }, extra || {});
    }
    function mark(k) {                             // the dots the next rule removes turn orange for a moment
      let on = false;
      return { ms: 500, frame: function () { if (!on) { cur = highlight(cur, k); on = true; } draw(); } };
    }
    // Steps, played one per click on "Naprej" (nothing moves by itself). Scene 1: 0 = every announcement by month, 1-4 = after each rule
    // (the last one also enlarges the 708). Scene 2: 0 = the 708 by month, 1 = by working day from the nearest report, 2 = the comparison.
    const LAST = scene === 1 ? 4 : 2;
    let step = 0;
    function show(n) {                             // a step's finished picture, without animation
      anim.stop();
      step = n;
      if (scene === 1) { active = n; cur = n === 4 ? state("zoom") : state("wave", n); }
      else { cur = n === 0 ? state("zoom") : state("heart"); labels = n === 2 ? 1 : 0; }
      done = n === LAST; sync(); draw();
    }
    function forward() {
      if (anim.running) { show(step); return; }   // a click during a move finishes it
      if (step >= LAST) return;
      const n = step + 1, fin = function () { show(n); };
      let steps;
      if (scene === 1) {
        steps = [mark(n - 1), moveTo(function () { return state("wave", n); }, 950, 0.3)];
        if (n === 4) steps.push(moveTo(function () { return state("zoom"); }, 1100, 0.2));
      } else if (n === 1) steps = [moveTo(function () { return state("heart"); }, 1900, 0.35)];
      else steps = [{ ms: 700, frame: function (t) { labels = t; draw(); } }];
      step = n;
      IA.timeline(anim, steps, fin);
      sync();                                      // after the start, so "Naprej" stays clickable to finish the move
    }
    function backward() { anim.stop(); show(Math.max(0, step - 1)); }     // during a move: back to where it started

    const label = document.createElement("span");
    label.style.color = C.muted;
    const bBack = IA.button(f.bar, "Nazaj", backward);
    const bNext = IA.button(f.bar, "Naprej", forward, "primary");
    f.bar.appendChild(label);
    IA.button(f.bar, "Preskoči na rezultat", function () { show(LAST); }, "skip");
    function sync() {
      bBack.disabled = step === 0;
      bNext.disabled = step >= LAST && !anim.running;
      label.textContent = "korak " + step + " od " + LAST;
    }

    layout();
    show(0);
    return {
      // arriving moves nothing: forward = the first step, back from the next screen = the last step (where that screen started)
      enter: function (dir) { show(dir > 0 ? 0 : LAST); },
      leave: function () { if (anim.running) show(step); },
      resize: function () { f.fit(); layout(); show(step); },
      state: function () {
        let shown = 0;
        for (let i = 0; i < N; i++) if (cur.a[i] > 0.5) shown++;
        return { scene: scene, dots: N, shown: shown, done: done, active: active };
      },
    };
  }
  IA.register("e_pike", make);
})();
