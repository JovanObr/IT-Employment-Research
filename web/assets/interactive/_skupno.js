// Shared helpers for the interactive elements (web/CONTRACT.md, "Interactive elements"). Inlined once, before the elements' own code.
// An element registers a factory: IA.register(name, (stage, data, opts) => ({ enter(dir), leave(), resize() })).
// opts.scene is the number after @ in the chapter tag; opts.fail(err) switches to the fallback chart.
window.IA = (function () {
  "use strict";
  const registry = {};
  const reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  // seeded random numbers (mulberry32): the same sequence on every run, so a rehearsal and the talk look the same
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function normal(r) {            // standard normal from a uniform generator (Box-Muller)
    let u = 0;
    while (u === 0) u = r();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r());
  }

  function css(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }
  // colour roles, as in analysis/web_theme.py: main = our data, contrast = what it is compared with, context/muted = everything else
  const C = {
    get ink() { return css("--ink", "#222222"); }, get muted() { return css("--muted", "#5f6368"); },
    get main() { return css("--accent", "#4C78A8"); }, get contrast() { return css("--amber", "#F58518"); },
    get line() { return css("--line", "#e5e5e5"); }, context: "#9aa0a6", light: "#d5d7da", band: "rgba(76,120,168,0.10)",
    get font() { return css("--font", "Arial, sans-serif"); },
  };

  // numbers the Slovenian way: thousands with a dot, decimals with a comma
  function fmt(x, dec) {
    const s = Math.abs(x).toFixed(dec || 0).split(".");
    s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return (x < 0 ? "−" : "") + s.join(",");
  }

  // the element's frame: a bar for buttons and a canvas that fills the rest (drawn at the screen's pixel density)
  function frame(stage) {
    stage.innerHTML = "";
    const bar = document.createElement("div"), box = document.createElement("div"), cv = document.createElement("canvas");
    bar.className = "ia-bar";
    box.className = "ia-canvas";
    box.appendChild(cv);
    stage.appendChild(bar);
    stage.appendChild(box);
    const f = { bar: bar, canvas: cv, ctx: cv.getContext("2d"), w: 0, h: 0 };
    f.fit = function () {
      const r = box.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
      f.w = Math.max(200, Math.round(r.width));
      f.h = Math.max(160, Math.round(r.height));
      cv.width = Math.round(f.w * dpr);
      cv.height = Math.round(f.h * dpr);
      f.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return f;
    };
    return f.fit();
  }

  // a button in the bar; it gives focus back to the page after a click, so Space and the arrow keys keep moving between screens
  function button(bar, label, onClick, cls) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "ia-btn" + (cls ? " " + cls : "");
    b.textContent = label;
    b.addEventListener("click", function (e) { b.blur(); onClick(e); });
    b.addEventListener("keydown", function (e) { if (e.key === " " || e.key.indexOf("Arrow") === 0) { e.preventDefault(); b.blur(); } });
    bar.appendChild(b);
    return b;
  }

  // one animation loop per element: run(duration ms, frame(t in 0..1), done); a new run or stop() cancels the old one.
  // Errors inside a frame switch the element to its fallback chart instead of leaving a frozen canvas.
  function animator(fail) {
    let id = null;
    const a = {
      running: false,
      stop: function () { if (id !== null) cancelAnimationFrame(id); id = null; a.running = false; },
      run: function (ms, onFrame, done) {
        a.stop();
        const t0 = performance.now(), dur = reduced ? 0 : ms;
        a.running = true;
        const step = function (now) {
          try {
            const t = dur <= 0 ? 1 : Math.min(1, (now - t0) / dur);
            onFrame(t);
            if (t < 1) { id = requestAnimationFrame(step); return; }
            id = null; a.running = false;
            if (done) done();
          } catch (e) { a.stop(); fail(e); }
        };
        id = requestAnimationFrame(step);
      },
    };
    return a;
  }
  // a queue of steps (each: ms, frame(t), optional pause after it), so a scene can play several moves in order and be skipped to its end
  function timeline(anim, steps, done) {
    let k = 0;
    const next = function () {
      if (k >= steps.length) { if (done) done(); return; }
      const s = steps[k++];
      anim.run(s.ms, s.frame, function () {
        if (s.after) s.after();
        if (s.pause && !reduced) anim.run(s.pause, function () {}, next); else next();
      });
    };
    next();
  }

  const ease = function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };     // ease in and out
  const lerp = function (a, b, t) { return a + (b - a) * t; };

  function text(ctx, s, x, y, o) {
    o = o || {};
    ctx.font = (o.weight || "400") + " " + (o.size || 14) + "px " + C.font;
    ctx.fillStyle = o.color || C.ink;
    ctx.textAlign = o.align || "left";
    ctx.textBaseline = o.base || "alphabetic";
    ctx.globalAlpha = o.alpha === undefined ? 1 : o.alpha;
    if (o.halo) { ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = "#fff"; ctx.strokeText(s, x, y); }   // white outline over lines
    ctx.fillText(s, x, y);
    ctx.globalAlpha = 1;
    return ctx.measureText(s).width;
  }

  // a histogram of integer-binned values: bars, an x axis with ticks, an optional y maximum (so it does not jump while it grows)
  function histogram(ctx, r, bins, o) {
    const n = bins.length, bw = r.w / n;
    let ymax = o.ymax || 1;
    for (let i = 0; i < n; i++) if (bins[i] > ymax) ymax = bins[i];
    ctx.fillStyle = o.color;
    for (let i = 0; i < n; i++) {
      if (!bins[i]) continue;
      const h = (bins[i] / ymax) * r.h;
      ctx.fillRect(r.x + i * bw + bw * 0.08, r.y + r.h - h, Math.max(1, bw * 0.84), h);
    }
    ctx.strokeStyle = C.context;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(r.x, r.y + r.h + 0.5);
    ctx.lineTo(r.x + r.w, r.y + r.h + 0.5);
    ctx.stroke();
    (o.ticks || []).forEach(function (t) {
      const x = r.x + (t.at + 0.5) * bw;
      ctx.beginPath(); ctx.moveTo(x, r.y + r.h); ctx.lineTo(x, r.y + r.h + 5); ctx.stroke();
      text(ctx, t.label, x, r.y + r.h + 20, { align: "center", size: 13, color: C.muted });
    });
    return { bw: bw, ymax: ymax };
  }

  return {
    registry: registry, reduced: reduced, rng: rng, normal: normal, C: C, fmt: fmt, frame: frame, button: button,
    animator: animator, timeline: timeline, ease: ease, lerp: lerp, text: text, histogram: histogram,
    register: function (name, factory) { registry[name] = factory; },
  };
})();
