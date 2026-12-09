// "Test it yourself" for hypothesis H: how big a difference between the 2021 and 2023 averages can ordinary month-to-month noise make?
// Data: web/interactive/a/h_simulacija.json (analysis/web_interactive_a.py): the registered noise model (AR(1) coefficient phi and innovation
// sd, measured on 2015-2019), the observed difference d and the register's monthly share 2021-2023. Each trial is exactly what the
// registered test simulates (analysis/hypotheses3_a.d_null): 36 months of AR(1) noise, d = mean(months 25-36) - mean(months 1-12).
(function () {
  "use strict";
  const IA = window.IA, C = IA.C, LO = -0.06, HI = 0.27, BW = 0.002, GOAL = 1000;

  function trial(phi, sd, r, path) {
    const sd0 = sd / Math.sqrt(Math.max(1 - phi * phi, 1e-6));
    path[0] = IA.normal(r) * sd0;
    for (let k = 1; k < 36; k++) path[k] = phi * path[k - 1] + IA.normal(r) * sd;
    let a = 0, b = 0;
    for (let k = 0; k < 12; k++) { a += path[k]; b += path[24 + k]; }
    return (b - a) / 12;
  }
  function differences(phi, sd, n, seed) {         // for the check against Python (sd of the null: 0.0138)
    const r = IA.rng(seed || 1), path = new Float64Array(36), out = [];
    for (let k = 0; k < n; k++) out.push(trial(phi, sd, r, path));
    return out;
  }
  function pp(x) { return (x > 0.0005 ? "+" : "") + IA.fmt(x, 2); }

  function make(stage, data, opts) {
    const f = IA.frame(stage), ctx = f.ctx, anim = IA.animator(opts.fail), r = IA.rng(20261125);
    const bins = new Array(Math.round((HI - LO) / BW) + 1).fill(0);
    const path = new Float64Array(36), real = data.real_months, base = data.mean_base;
    let runs = 0, last = null, maxSeen = -Infinity, draw01 = 1, realDraw = 0, mode = "start", busy = false, goal = 0;
    const ghosts = [];                              // the last few simulated paths, drawn faintly

    let L;
    function layout() {
      const w = f.w, h = f.h, right = Math.min(250, w * 0.24);
      const top = { x: 46, w: w - right - 70, y: 28, h: Math.round(h * 0.42) - 28 };
      top.b = top.y + top.h;
      const hist = { x: 8, w: w - 16, y: top.b + 70, h: h - (top.b + 70) - 30 };
      L = { w: w, h: h, top: top, hist: hist, cx: w - 12, y0: 1.98, y1: 2.42 };
    }
    function X(k) { return L.top.x + (k + 0.5) * (L.top.w / 36); }
    function Y(v) { return L.top.b - (v - L.y0) / (L.y1 - L.y0) * L.top.h; }

    function line(vals, upto, color, width, alpha) {
      const n = Math.max(0, Math.min(36, upto));
      if (n < 2) return;
      ctx.globalAlpha = alpha === undefined ? 1 : alpha;
      ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = "round";
      ctx.beginPath();
      for (let k = 0; k < n; k++) { const x = X(k), y = Y(vals[k]); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
    function means(vals, color, label) {           // the two yearly averages and the gap between them
      let a = 0, b = 0;
      for (let k = 0; k < 12; k++) { a += vals[k]; b += vals[24 + k]; }
      a /= 12; b /= 12;
      ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(X(0) - 6, Y(a)); ctx.lineTo(X(11) + 6, Y(a)); ctx.moveTo(X(24) - 6, Y(b)); ctx.lineTo(X(35) + 6, Y(b)); ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath(); ctx.moveTo(X(26), Y(a)); ctx.lineTo(X(26), Y(b)); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(X(11) + 6, Y(a)); ctx.lineTo(X(26), Y(a)); ctx.strokeStyle = color; ctx.globalAlpha = 0.35; ctx.stroke(); ctx.globalAlpha = 1;
      const big = Math.abs(Y(a) - Y(b)) > 30, ty = big ? (Y(a) + Y(b)) / 2 + 5 : Math.min(Y(a), Y(b)) - 12;   // small gap: label above it
      IA.text(ctx, label + pp(b - a) + " o. t.", X(26) + 8, ty, { size: 14, weight: "700", color: color, halo: true });
    }
    function draw() {
      const T = L.top;
      ctx.clearRect(0, 0, L.w, L.h);
      IA.text(ctx, "Delež vseh zaposlenih v Sloveniji, ki delajo v IT podjetjih (%), po mesecih", T.x, 15, { size: 13, color: C.muted });
      ctx.fillStyle = "rgba(0,0,0,0.04)";
      ctx.fillRect(X(12) - T.w / 72, T.y, T.w / 3, T.h);
      ctx.strokeStyle = C.context; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(T.x, T.b + 0.5); ctx.lineTo(T.x + T.w, T.b + 0.5); ctx.stroke();
      [2021, 2022, 2023].forEach(function (yr, k) { IA.text(ctx, String(yr), X(12 * k + 5.5), T.b + 17, { size: 13, color: C.muted, align: "center" }); });
      [2.0, 2.1, 2.2, 2.3, 2.4].forEach(function (v) {
        IA.text(ctx, IA.fmt(v, 1), T.x - 8, Y(v) + 4, { size: 12, color: C.muted, align: "right" });
        ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(T.x, Y(v)); ctx.lineTo(T.x + T.w, Y(v)); ctx.stroke();
      });
      if (mode === "start") {
        IA.text(ctx, "Kako veliko razliko med letoma 2021 in 2023 naredi samo običajno mesečno nihanje?", T.x + T.w / 2, T.y + 26,
          { size: 15, weight: "600", align: "center" });
      }
      ghosts.forEach(function (g, j) { line(g, 36, C.contrast, 1.2, 0.12 + 0.04 * j); });
      if (last !== null) {
        const v = Array.from(path, function (e) { return base + e; });
        line(v, Math.ceil(draw01 * 36), C.contrast, 2.5, mode === "truth" ? 0.35 : 1);
        if (draw01 >= 1 && mode !== "truth") means(v, C.contrast, "brez spremembe: ");
      }
      if (mode === "truth") {
        line(real, Math.ceil(realDraw * 36), C.main, 3.5, 1);
        if (realDraw >= 1) means(real, C.main, "resnica: ");
      }
      counter();
      hist();
    }
    function counter() {
      const x = L.cx, y0 = L.top.y + 4;
      if (mode === "start") {
        IA.text(ctx, "nihanje izmerjeno", x, y0 + 14, { align: "right", size: 13, color: C.muted });
        IA.text(ctx, "v letih 2015-2019", x, y0 + 32, { align: "right", size: 13, color: C.muted });
        return;
      }
      const truth = mode === "truth";
      IA.text(ctx, truth ? "resnična razlika:" : "razlika v tem poskusu:", x, y0 + 14, { align: "right", size: 13, color: C.muted });
      IA.text(ctx, pp(truth ? data.d : last), x, y0 + 56, { align: "right", size: 44, weight: "700", color: truth ? C.main : C.contrast });
      IA.text(ctx, "odstotne točke", x, y0 + 76, { align: "right", size: 13, color: C.muted });
      IA.text(ctx, "poskusov: " + IA.fmt(runs, 0), x, y0 + 96, { align: "right", size: 13, color: C.muted });
    }
    function hist() {
      const H = L.hist;
      IA.text(ctx, "Razlika med povprečjema let 2023 in 2021 (odstotne točke): vsak poskus brez spremembe doda en kvadratek",
        H.x, H.y - 14, { size: 13, color: C.muted });
      const ticks = [-0.05, 0, 0.05, 0.1, 0.15, 0.2, 0.25].map(function (v) { return { at: Math.round((v - LO) / BW), label: pp(v).replace("+", "") }; });
      const g = IA.histogram(ctx, H, bins, { color: C.contrast, ymax: Math.max(12, Math.ceil(Math.max.apply(null, bins) * 1.25)), ticks: ticks });
      if (runs >= 30) {
        const top = H.y + H.h - (Math.max.apply(null, bins) / g.ymax) * H.h;
        IA.text(ctx, "samo nihanje", H.x + (Math.round(-LO / BW) + 0.5) * g.bw, top - 8, { size: 13, align: "center", color: C.contrast, weight: "600" });
      }
      if (mode === "truth" && realDraw >= 1) {
        const xo = H.x + (Math.round((data.d - LO) / BW) + 0.5) * g.bw;
        ctx.strokeStyle = C.main; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(xo, H.y + 4); ctx.lineTo(xo, H.y + H.h); ctx.stroke();
        IA.text(ctx, "resnica: " + pp(data.d), xo - 8, H.y + 18, { size: 16, weight: "700", color: C.main, align: "right" });
        if (runs) IA.text(ctx, "v " + IA.fmt(runs, 0) + " poskusih največ " + pp(maxSeen), xo - 8, H.y + 38, { size: 13, color: C.muted, align: "right" });
      }
    }

    function record(d) {
      runs++; last = d;
      bins[Math.max(0, Math.min(bins.length - 1, Math.round((d - LO) / BW)))]++;
      if (d > maxSeen) maxSeen = d;
    }
    function keepGhost() { if (last !== null) { ghosts.push(Array.from(path, function (e) { return base + e; })); if (ghosts.length > 4) ghosts.shift(); } }
    function one() {
      if (busy) return;
      keepGhost();
      const d = trial(data.phi, data.sd, r, path);
      busy = true; if (mode === "start" || mode === "truth") mode = "sim"; last = d; sync();
      anim.run(900, function (t) { draw01 = t; draw(); }, function () { record(d); busy = false; sync(); draw(); });
    }
    function thousand(ms) {
      if (busy || runs >= GOAL) return;
      busy = true; goal = GOAL; mode = "sim"; draw01 = 1; sync();
      const start = runs;
      anim.run(ms, function (x) {
        const target = Math.round(start + (goal - start) * x * x);
        while (runs < target) record(trial(data.phi, data.sd, r, path));
        draw();
      }, function () { busy = false; sync(); draw(); });
    }
    function fill() { anim.stop(); draw01 = 1; while (runs < GOAL) record(trial(data.phi, data.sd, r, path)); goal = GOAL; busy = false; }
    function reveal(ms) {
      if (busy) return;
      busy = true; mode = "truth"; realDraw = 0; sync();
      anim.run(ms, function (t) { realDraw = t; draw(); }, function () { realDraw = 1; busy = false; sync(); draw(); });
    }
    const bOne = IA.button(f.bar, "Nov poskus", one, "primary");
    const bThousand = IA.button(f.bar, "1000-krat", function () { thousand(3600); });
    const bTruth = IA.button(f.bar, "Pokaži resnico", function () { reveal(1200); });
    IA.button(f.bar, "Preskoči na rezultat", function () { fill(); reveal(600); }, "skip");
    function sync() {
      bOne.disabled = busy; bThousand.disabled = busy || runs >= GOAL; bTruth.disabled = busy || runs === 0 || mode === "truth";
    }

    layout(); sync(); draw();
    return {
      enter: function (dir) { if (dir < 0 && mode !== "truth") { fill(); mode = "truth"; realDraw = 1; sync(); draw(); } },
      leave: function () { if (anim.running) { if (goal && runs < goal) fill(); anim.stop(); draw01 = 1; if (mode === "truth") realDraw = 1; busy = false; sync(); draw(); } },
      resize: function () { anim.stop(); f.fit(); layout(); draw01 = 1; if (mode === "truth") realDraw = 1; busy = false; sync(); draw(); },
      state: function () { return { runs: runs, last: last, mode: mode, max: maxSeen }; },
    };
  }
  make.differences = differences;
  IA.register("h_simulacija", make);
})();
