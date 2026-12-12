// Presentation behaviour: draw charts when they come near the screen, keyboard navigation, notes (N), timer (T), contents.
(function () {
  const config = JSON.parse(document.getElementById("plot-config").textContent);
  const screens = Array.from(document.querySelectorAll(".screen"));
  const drawn = new Set();
  const animate = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);   // chart entrance, see play()

  function draw(el) {
    const name = el.dataset.figure;
    if (drawn.has(el)) return;
    const src = document.getElementById("fig-" + name);
    if (!src || !window.Plotly) return;
    const fig = JSON.parse(src.textContent);
    if (animate) el.classList.add("anim-wait");          // drawn early but hidden until its screen becomes the current one
    Plotly.newPlot(el, fig.data, fig.layout, config);
    drawn.add(el);
    const s = el.closest(".screen");
    if (s && screens.indexOf(s) === current && entered === current) play(el);   // drawn after its screen was entered (a jump)
  }

  // chart entrance: lines and points sweep in from left to right, bars grow from their base one after another, labels and notes
  // fade in last (theme.css, "chart entrance"). Plays each time the screen is entered going forward; going back the chart is simply there.
  function settle(el) { clearTimeout(el._animT); el.classList.remove("anim-wait", "anim-play"); }
  function play(el) {
    if (!animate || !el._fullLayout) return settle(el);
    clearTimeout(el._animT);
    el.classList.remove("anim-play");
    el.querySelectorAll(".barlayer .trace").forEach(tr => {
      const cd = tr.__data__, t = cd && cd[0] && cd[0].trace, h = t && t.orientation === "h";
      tr.querySelectorAll(".point").forEach((pt, i) => {
        const path = pt.querySelector("path");
        if (!path) return;
        const neg = pt.__data__ && pt.__data__.s < 0;     // negative bars grow away from zero too
        path.style.transformOrigin = h ? (neg ? "100% 50%" : "0% 50%") : (neg ? "50% 0%" : "50% 100%");
        path.style.setProperty("--i", Math.min(i, 20));
        path.setAttribute("data-grow", h ? "x" : "y");
      });
    });
    // a line that doubles back (x not in order, e.g. a path through the years) is drawn along itself, trace after trace, instead of the
    // left-to-right sweep, so the story keeps its order
    const back = (el._fullData || []).some(t => {        // _fullData: x decoded (in .data it can still be Plotly's packed binary form)
      const x = t.x && (Array.isArray(t.x) || ArrayBuffer.isView(t.x)) ? Array.from(t.x) : [];
      return (t.type || "scatter") === "scatter" && x.some((v, j) => j > 0 && typeof v === "number" && v < x[j - 1]);
    });
    el.classList.toggle("anim-path", back);
    if (back) el.querySelectorAll(".scatterlayer .trace").forEach((tr, k) => {
      tr.style.setProperty("--t", k);
      tr.querySelectorAll(".js-line").forEach(l => l.style.setProperty("--len", Math.ceil(l.getTotalLength()) + 1));
    });
    void el.offsetWidth;                                // restart the animations
    el.classList.remove("anim-wait");
    el.classList.add("anim-play");
    el._animT = setTimeout(() => settle(el), back ? 3200 : 2600);    // afterwards no animation styles remain (hover, resize and print are unaffected)
  }
  function screenPlots(i) { const s = screens[i]; return s ? Array.from(s.querySelectorAll(".plot[data-figure]:not(.ia-fallback)")) : []; }
  let current = 0, entered = -1;
  const plots = Array.from(document.querySelectorAll(".plot[data-figure]:not(.ia-fallback)"));
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) draw(e.target); }), { rootMargin: "600px 0px" });
    plots.forEach(p => io.observe(p));
  } else { plots.forEach(draw); }
  window.addEventListener("beforeprint", () => plots.forEach(el => { draw(el); settle(el); }));

  // interactive elements (web/CONTRACT.md): each one's code registers in window.IA; any failure shows its fallback chart instead
  const iaFigs = Array.from(document.querySelectorAll(".figure.interactive"));
  const iaInst = new Map();
  function iaFallback(fig, err) {
    if (fig.dataset.failed) return;
    fig.dataset.failed = "1";
    if (window.console) console.warn("interaktivni prikaz " + fig.dataset.interactive + " ne deluje, prikazan je graf:", err);
    const inst = iaInst.get(fig);
    iaInst.delete(fig);
    try { if (inst && inst.leave) inst.leave(); } catch (e) { /* already failing */ }
    const st = fig.querySelector(".ia-stage"), fb = fig.querySelector(".ia-fallback");
    if (st) st.remove();
    if (fb) { fb.hidden = false; draw(fb); }
  }
  function iaMount(fig) {
    if (iaInst.has(fig) || fig.dataset.failed) return iaInst.get(fig);
    try {
      const name = fig.dataset.interactive, make = window.IA && window.IA.registry[name];
      if (!make) throw new Error("koda manjka");
      const probe = document.createElement("canvas");
      if (!probe.getContext || !probe.getContext("2d")) throw new Error("brskalnik ne riše na platno");
      const data = JSON.parse(document.getElementById("ia-" + name).textContent);
      const inst = make(fig.querySelector(".ia-stage"), data, { scene: +fig.dataset.scene || 1, fail: e => iaFallback(fig, e) });
      if (!fig.dataset.failed) iaInst.set(fig, inst);
      return inst;
    } catch (e) { iaFallback(fig, e); }
  }
  function iaCall(fig, method, arg) {
    const inst = iaMount(fig);
    if (inst && inst[method]) { try { inst[method](arg); } catch (e) { iaFallback(fig, e); } }
  }
  if ("IntersectionObserver" in window) {
    const io2 = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) iaMount(e.target); }), { rootMargin: "600px 0px" });
    iaFigs.forEach(f => io2.observe(f));
  } else { iaFigs.forEach(iaMount); }

  // current screen and progress bar; an interactive element hears when its screen becomes current (enter, with the direction) or stops being it
  function iaOn(i, method, dir) { const s = screens[i]; if (s) s.querySelectorAll(".figure.interactive").forEach(f => iaCall(f, method, dir)); }
  function update() {
    const mid = window.innerHeight / 2;
    let best = 0;
    screens.forEach((s, i) => { if (s.getBoundingClientRect().top <= mid) best = i; });
    current = best;
    if (current !== entered) {
      const dir = current > entered ? 1 : -1;
      if (entered >= 0) iaOn(entered, "leave", dir);
      if (entered >= 0) screenPlots(entered).forEach(settle);
      entered = current;
      iaOn(current, "enter", dir);
      screenPlots(current).forEach(el => { if (!drawn.has(el)) draw(el); else if (dir > 0) play(el); else settle(el); });
      markDot();
    }
    document.getElementById("progress").style.width = (100 * (current + 1) / screens.length) + "%";
    updateTimer();
  }
  window.addEventListener("scroll", () => window.requestAnimationFrame(update), { passive: true });

  function go(i) { const t = screens[Math.max(0, Math.min(screens.length - 1, i))]; if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); }

  // timer: total time since T was first pressed, and the planned minutes of the current chapter
  const timer = document.getElementById("timer");
  let started = null;
  function chapterOf(i) { const s = screens[i]; return s ? s.closest(".chapter") : null; }
  function fmt(sec) { const m = Math.floor(sec / 60), s = Math.floor(sec % 60); return m + ":" + String(s).padStart(2, "0"); }
  function updateTimer() {
    if (timer.hidden || started === null) return;
    const total = (Date.now() - started) / 1000;
    const ch = chapterOf(current);
    const plan = ch && ch.dataset.minutes ? " · poglavje: " + ch.dataset.minutes.replace(".", ",") + " min" : "";
    timer.textContent = fmt(total) + " / 20:00" + plan;
    timer.classList.toggle("over", total > 20 * 60);
  }
  setInterval(updateTimer, 1000);

  document.addEventListener("keydown", e => {
    if (e.target.closest("input, textarea")) return;
    const k = e.key;
    if (["ArrowDown", "ArrowRight", "PageDown", " "].includes(k)) { e.preventDefault(); go(current + 1); }
    else if (["ArrowUp", "ArrowLeft", "PageUp"].includes(k)) { e.preventDefault(); go(current - 1); }
    else if (k === "Home") { e.preventDefault(); go(0); }
    else if (k === "End") { e.preventDefault(); go(screens.length - 1); }
    else if (k === "n" || k === "N") { document.body.classList.toggle("show-notes"); }
    else if (k === "t" || k === "T") { if (started === null) started = Date.now(); timer.hidden = !timer.hidden; updateTimer(); }
  });

  // chapter dots on the right edge: one per chapter, the current one highlighted; hover shows the title, a click jumps there
  const chapters = Array.from(document.querySelectorAll("section.chapter[data-title]"));
  const dots = document.createElement("nav");
  dots.id = "dots";
  dots.setAttribute("aria-label", "Poglavja");
  chapters.forEach((c, k) => {
    const b = document.createElement("button");
    b.type = "button";
    b.setAttribute("aria-label", (k + 1) + ". " + c.dataset.title);
    const tip = document.createElement("span");
    tip.textContent = (k + 1) + ". " + c.dataset.title;
    b.appendChild(tip);
    b.addEventListener("click", () => { b.blur(); go(screens.indexOf(c.querySelector(".screen"))); });
    dots.appendChild(b);
  });
  document.body.appendChild(dots);
  function markDot() {
    const ch = chapterOf(current), k = chapters.indexOf(ch);
    Array.from(dots.children).forEach((d, j) => d.setAttribute("aria-current", j === k ? "true" : "false"));
  }

  // table of contents
  const toc = document.getElementById("toc"), btn = document.getElementById("toc-toggle");
  btn.addEventListener("click", () => { toc.classList.toggle("open"); btn.setAttribute("aria-expanded", toc.classList.contains("open")); });
  toc.querySelectorAll("a").forEach(a => a.addEventListener("click", () => toc.classList.remove("open")));

  window.addEventListener("resize", () => {
    drawn.forEach(el => Plotly.Plots.resize(el));
    iaInst.forEach((inst, fig) => { if (inst.resize) { try { inst.resize(); } catch (e) { iaFallback(fig, e); } } });
  });
  update();
})();
