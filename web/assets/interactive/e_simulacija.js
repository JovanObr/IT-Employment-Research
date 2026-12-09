// "Test it yourself" for hypothesis E: move all 708 announcements to random working days and count how many land near a report.
// Data: web/interactive/a/e_simulacija.json (analysis/web_interactive_a.py): each announcement's chance p_i of landing within +-3 working days
// of one of its company's reports if its day were random (exactly what the registered test uses), the observed count and the real
// announcements near a report by offset. The year strip is SCHEMATIC (one year, four reports, 7-day windows, about 11 % of the year, as on
// average in the data); whether a dot lands in a window is decided by its own p_i, as in the registered simulation.
(function () {
  "use strict";
  const IA = window.IA, C = IA.C, DAYS = 252, CENTRES = [22, 85, 148, 211], HALF = 3, LO = 40, HI = 235, GOAL = 1000;
  const WINDAYS = [], OUTDAYS = [];
  (function () {
    const inw = new Set();
    CENTRES.forEach(function (c) { for (let k = -HALF; k <= HALF; k++) { inw.add(c + k); WINDAYS.push(c + k); } });
    for (let d = 0; d < DAYS; d++) if (!inw.has(d)) OUTDAYS.push(d);
  })();

  // one simulated year for every announcement: in a window with probability p_i (as registered), then a schematic day for the picture
  function simulate(p, r, day) {
    let n = 0;
    for (let i = 0; i < p.length; i++) {
      if (r() < p[i]) { n++; day[i] = CENTRES[Math.floor(r() * 4)] + Math.floor(r() * (2 * HALF + 1)) - HALF; }
      else day[i] = OUTDAYS[Math.floor(r() * OUTDAYS.length)];
    }
    return n;
  }
  // counts of n simulated years (for tests and the check against Python: mean 79.05, sd 8.36)
  function counts(p, n, seed) {
    const r = IA.rng(seed || 1), day = new Int16Array(p.length), out = [];
    for (let k = 0; k < n; k++) out.push(simulate(p, r, day));
    return out;
  }

  function make(stage, data, opts) {
    const p = data.p, N = p.length, f = IA.frame(stage), ctx = f.ctx, anim = IA.animator(opts.fail);
    const r = IA.rng(20261209);
    const bins = new Array(HI - LO + 1).fill(0);
    const day = new Int16Array(N), truthDay = new Int16Array(N);
    let runs = 0, last = null, maxSeen = 0, minSeen = Infinity, mode = "start", truthShown = false, busy = false, goal = 0;
    let from = null, to = null, t = 1;           // dot positions in pixels while they fly

    // the real announcements, schematically: the ones near a report at their real offset (spread over the four reports), the rest elsewhere
    (function () {
      let i = 0, w = 0;
      const rr = IA.rng(7);
      data.near_by_offset.forEach(function (c, j) { for (let k = 0; k < c; k++) { truthDay[i++] = CENTRES[w] + j - HALF; w = (w + 1) % 4; } });
      for (; i < N; i++) truthDay[i] = OUTDAYS[Math.floor(rr() * OUTDAYS.length)];
    })();

    // ------------------------------------------------------------------ layout
    let L;
    function layout() {
      const w = f.w, h = f.h, right = Math.min(250, w * 0.24);
      const s = { x: 8, w: w - right - 24, top: 26, base: Math.round(h * 0.47) };
      s.dw = s.w / DAYS;
      s.r = Math.max(1.1, Math.min(2.6, s.dw * 0.42));
      s.py = Math.min(2 * s.r + 0.7, (s.base - s.top - 4) / 35);
      const hist = { x: 8, w: w - 16, y: s.base + 46, h: h - (s.base + 46) - 30 };
      L = { s: s, hist: hist, cx: w - 12, w: w, h: h };
    }
    function stackPositions(days, block) {
      const s = L.s, xs = new Float32Array(N), ys = new Float32Array(N);
      if (block) {                                 // before the first shuffle: one block of 708 dots
        const cols = 59, pitch = Math.max(2 * s.r + 1.4, 4), x0 = s.x + s.w / 2 - (cols * pitch) / 2;
        for (let i = 0; i < N; i++) { xs[i] = x0 + (i % cols) * pitch; ys[i] = s.base - 10 - Math.floor(i / cols) * pitch; }
        return { x: xs, y: ys };
      }
      const h = new Int16Array(DAYS);
      for (let i = 0; i < N; i++) { const d = days[i]; xs[i] = s.x + (d + 0.5) * s.dw; ys[i] = s.base - 3 - (h[d]++ + 0.5) * s.py; }
      return { x: xs, y: ys };
    }
    function isWin(d) { return WINDAYS.indexOf(d) >= 0; }

    // ------------------------------------------------------------------ drawing
    function draw() {
      const s = L.s;
      ctx.clearRect(0, 0, L.w, L.h);
      IA.text(ctx, "Eno leto podjetja (shematsko): 252 delovnih dni, sivo polje = ±3 delovne dni ob četrtletnem poročilu", s.x, 15,
        { size: 13, color: C.muted });
      ctx.fillStyle = "rgba(0,0,0,0.06)";
      CENTRES.forEach(function (c) { ctx.fillRect(s.x + (c - HALF) * s.dw, s.top, (2 * HALF + 1) * s.dw, s.base - s.top); });
      ctx.strokeStyle = C.context; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(s.x, s.base + 0.5); ctx.lineTo(s.x + s.w, s.base + 0.5); ctx.stroke();
      CENTRES.forEach(function (c, k) {
        IA.text(ctx, (k + 1) + ". poročilo", s.x + (c + 0.5) * s.dw, s.base + 16, { size: 12, color: C.muted, align: "center" });
      });
      // dots, grouped by colour (fast with 708 dots)
      const pos = current(), truth = mode === "truth", days = truth ? truthDay : day;
      const groups = [[], [], []];                     // 0 outside a window, 1 in a window (chance), 2 in a window (real)
      for (let i = 0; i < N; i++) {
        const g = mode === "start" ? 0 : isWin(days[i]) ? (truth ? 2 : 1) : 0;
        groups[g].push(i);
      }
      [[0, mode === "start" ? C.context : C.light], [1, C.contrast], [2, C.main]].forEach(function (gc) {
        const ids = groups[gc[0]];
        if (!ids.length) return;
        ctx.fillStyle = gc[1];
        ctx.beginPath();
        for (let j = 0; j < ids.length; j++) {
          const i = ids[j];
          ctx.moveTo(pos.x[i] + L.s.r, pos.y[i]);
          ctx.arc(pos.x[i], pos.y[i], L.s.r, 0, 6.2832);
        }
        ctx.fill();
      });
      if (mode === "start") IA.text(ctx, "708 napovedi: kam bi padle, če bi bil dan napovedi naključen?", s.x + s.w / 2, s.top + 18,
        { size: 15, align: "center", weight: "600" });
      drawCounter();
      drawHist();
    }
    function current() {
      if (from && to && t < 1) {
        const e = IA.ease(t), x = new Float32Array(N), y = new Float32Array(N);
        for (let i = 0; i < N; i++) {           // a small delay per dot, so they do not all move as one block
          const ti = Math.max(0, Math.min(1, (e * 1.25) - (i % 50) / 200));
          x[i] = IA.lerp(from.x[i], to.x[i], ti); y[i] = IA.lerp(from.y[i], to.y[i], ti) - Math.sin(ti * Math.PI) * 18;
        }
        return { x: x, y: y };
      }
      return stackPositions(mode === "truth" ? truthDay : day, mode === "start");
    }
    function drawCounter() {
      const x = L.cx, y0 = L.s.top + 6;
      if (mode === "start") {
        IA.text(ctx, "pričakovano po naključju:", x, y0 + 14, { align: "right", size: 13, color: C.muted });
        IA.text(ctx, "okoli " + IA.fmt(data.expected, 0), x, y0 + 40, { align: "right", size: 22, weight: "700", color: C.contrast });
        return;
      }
      const truth = mode === "truth";
      IA.text(ctx, truth ? "v resnici v oknih:" : "v oknih v tem poskusu:", x, y0 + 14, { align: "right", size: 13, color: C.muted });
      IA.text(ctx, IA.fmt(truth ? data.observed : last, 0), x, y0 + 58, { align: "right", size: 48, weight: "700", color: truth ? C.main : C.contrast });
      IA.text(ctx, "od " + IA.fmt(N, 0) + " napovedi", x, y0 + 80, { align: "right", size: 13, color: C.muted });
      IA.text(ctx, "poskusov: " + IA.fmt(runs, 0), x, y0 + 100, { align: "right", size: 13, color: C.muted });
    }
    function drawHist() {
      const H = L.hist;
      IA.text(ctx, "Koliko napovedi pade v okna ob poročilih: vsak poskus doda en kvadratek nad svojim številom", H.x, H.y - 14,
        { size: 13, color: C.muted });
      const ticks = [50, 100, 150, 200].map(function (v) { return { at: v - LO, label: IA.fmt(v, 0) }; });
      const g = IA.histogram(ctx, H, bins, { color: C.contrast, ymax: Math.max(12, Math.ceil(Math.max.apply(null, bins) * 1.25)), ticks: ticks });
      if (runs >= 30) {
        const top = H.y + H.h - (Math.max.apply(null, bins) / g.ymax) * H.h;
        IA.text(ctx, "po naključju: okoli " + IA.fmt(data.expected, 0), H.x + (data.expected - LO + 0.5) * g.bw, top - 8,
          { size: 13, align: "center", color: C.contrast, weight: "600" });
      }
      if (truthShown) {
        const xo = H.x + (data.observed - LO + 0.5) * g.bw;
        ctx.strokeStyle = C.main; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(xo, H.y + 4); ctx.lineTo(xo, H.y + H.h); ctx.stroke();
        IA.text(ctx, "resnica: " + IA.fmt(data.observed, 0), xo - 8, H.y + 18, { size: 16, weight: "700", color: C.main, align: "right" });
        if (runs) IA.text(ctx, "v " + IA.fmt(runs, 0) + " poskusih največ " + IA.fmt(maxSeen, 0), xo - 8, H.y + 38,
          { size: 13, color: C.muted, align: "right" });
      }
    }

    // ------------------------------------------------------------------ actions
    function record(n) {
      runs++; last = n;
      bins[Math.max(0, Math.min(bins.length - 1, n - LO))]++;
      if (n > maxSeen) maxSeen = n;
      if (n < minSeen) minSeen = n;
    }
    function fly(nextMode, nextDays, ms, done) {
      from = current();
      mode = nextMode;
      to = stackPositions(nextDays, false);
      t = 0;
      anim.run(ms, function (x) { t = x; draw(); }, function () { from = to = null; t = 1; draw(); if (done) done(); });
    }
    function shuffle() {
      if (busy) return;
      const n = simulate(p, r, day);
      busy = true; sync();
      fly("sim", day, 900, function () { record(n); busy = false; sync(); draw(); });
    }
    function thousand(ms) {
      if (busy || runs >= GOAL) return;
      busy = true; goal = GOAL; sync();
      const start = runs;
      from = to = null; mode = "sim";
      anim.run(ms, function (x) {
        const target = Math.round(start + (goal - start) * x * x);
        while (runs < target) record(simulate(p, r, day));
        draw();
      }, function () { busy = false; sync(); draw(); });
    }
    function finishRuns() {                        // complete a running 1000 at once (skip, or leaving the screen)
      anim.stop();
      from = to = null; t = 1;
      if (goal) { while (runs < goal) record(simulate(p, r, day)); }
      if (runs && mode === "start") mode = "sim";
      busy = false;
    }
    function reveal(ms) {
      if (busy) return;
      truthShown = true; busy = true; sync();
      fly("truth", truthDay, ms, function () { busy = false; sync(); });
    }
    function skip() {
      finishRuns();
      goal = GOAL;
      while (runs < GOAL) record(simulate(p, r, day));
      if (mode === "start") mode = "sim";
      reveal(700);
    }

    const bShuffle = IA.button(f.bar, "Premešaj", shuffle, "primary");
    const bThousand = IA.button(f.bar, "1000-krat", function () { thousand(3600); });
    const bTruth = IA.button(f.bar, "Pokaži resnico", function () { reveal(1100); });
    const bSkip = IA.button(f.bar, "Preskoči na rezultat", skip, "skip");
    function sync() {
      bShuffle.disabled = busy;
      bThousand.disabled = busy || runs >= GOAL;
      bTruth.disabled = busy || runs === 0 || mode === "truth";
      bSkip.disabled = busy && !goal;
    }

    layout(); sync(); draw();
    return {
      enter: function (dir) {                      // coming back from a later screen: show the finished result
        if (dir < 0 && mode !== "truth") { finishRuns(); goal = GOAL; while (runs < GOAL) record(simulate(p, r, day)); truthShown = true; mode = "truth"; sync(); draw(); }
      },
      leave: function () { if (anim.running) { finishRuns(); if (truthShown) mode = "truth"; sync(); draw(); } },
      resize: function () { anim.stop(); from = to = null; t = 1; f.fit(); layout(); busy = false; sync(); draw(); },
      // for the browser check: the state the page shows
      state: function () { return { runs: runs, last: last, mode: mode, max: maxSeen, min: minSeen }; },
    };
  }
  make.counts = counts;
  IA.register("e_simulacija", make);
})();
