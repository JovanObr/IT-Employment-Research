// Presentation behaviour: draw charts when they come near the screen, keyboard navigation, notes (N), timer (T), contents.
(function () {
  const config = JSON.parse(document.getElementById("plot-config").textContent);
  const screens = Array.from(document.querySelectorAll(".screen"));
  const drawn = new Set();

  function draw(el) {
    const name = el.dataset.figure;
    if (drawn.has(el)) return;
    const src = document.getElementById("fig-" + name);
    if (!src || !window.Plotly) return;
    const fig = JSON.parse(src.textContent);
    Plotly.newPlot(el, fig.data, fig.layout, config);
    drawn.add(el);
  }
  const plots = Array.from(document.querySelectorAll(".plot[data-figure]:not(.ia-fallback)"));
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) draw(e.target); }), { rootMargin: "600px 0px" });
    plots.forEach(p => io.observe(p));
  } else { plots.forEach(draw); }
  window.addEventListener("beforeprint", () => plots.forEach(draw));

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
  let current = 0, entered = -1;
  function iaOn(i, method, dir) { const s = screens[i]; if (s) s.querySelectorAll(".figure.interactive").forEach(f => iaCall(f, method, dir)); }
  function update() {
    const mid = window.innerHeight / 2;
    let best = 0;
    screens.forEach((s, i) => { if (s.getBoundingClientRect().top <= mid) best = i; });
    current = best;
    if (current !== entered) {
      const dir = current > entered ? 1 : -1;
      if (entered >= 0) iaOn(entered, "leave", dir);
      entered = current;
      iaOn(current, "enter", dir);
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
