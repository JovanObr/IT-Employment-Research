// "Change the weights yourself" (milestone 5, chapter 06c_kam): the MAUT ranking of the 25 metros with three sliders for the group weights
// (Trg dela, Denar, Okolje) and a switch between the two personas; DEX's class of each metro is recomputed too, with the registered vetoes.
// Data: web/interactive/a/odlocanje.json (analysis/web_decisions_a.interactive_data): per metro the eight utilities (0-1) and its DEX group
// classes; per persona the AHP weights. At the AHP weights the page reproduces reports/decision_models_results.json exactly.
(function () {
  "use strict";
  const IA = window.IA, SHOW = 12, SHADES = { P1: ["#2f5b86", "#4C78A8", "#9dbad6"], P2: ["#b35d0c", "#F58518", "#f9c48e"] };

  function level4(m) { m = Math.round(m * 100) / 100; return m <= 0.5 ? 0 : m <= 1.0 ? 1 : m <= 1.5 ? 2 : 3; }
  // MAUT total and DEX root of one metro under group weights G (sum 1); local weights fixed (AHP)
  function score(d, p, G, metro) {
    const groups = d.groups.map(g => g.key);
    const parts = groups.map(g => 0);
    d.criteria.forEach((c, i) => { const gi = groups.indexOf(c.group); parts[gi] += G[c.group] * p.local_w[c.code] * metro.u[i]; });
    let m = 0;
    groups.forEach((g, gi) => { m += G[g] * metro.c[gi]; });
    let root = level4(m);
    const veto = (metro.c[groups.indexOf("trg")] === 0) || (p.veto_money && metro.c[groups.indexOf("denar")] === 0);
    if (veto) root = Math.min(root, 1);
    return { parts: parts, U: parts.reduce((a, b) => a + b, 0), root: root, veto: veto && level4(m) > 1 };
  }
  function rank(d, key, G) {
    const p = d.personas[key];
    return p.metros.map(mt => Object.assign({ name: mt.name }, score(d, p, G, mt))).sort((a, b) => b.U - a.U);
  }

  function make(stage, data, opts) {
    stage.innerHTML = "";
    const root = document.createElement("div");
    root.className = "dm";
    stage.appendChild(root);
    const ctl = document.createElement("div"), list = document.createElement("div");
    ctl.className = "dm-controls"; list.className = "dm-list";
    root.appendChild(ctl); root.appendChild(list);
    let persona = "P1", G = {};

    // persona switch
    const sw = document.createElement("div");
    sw.className = "dm-switch";
    ctl.appendChild(sw);
    const pb = {};
    Object.keys(data.personas).forEach(k => {
      pb[k] = IA.button(sw, data.personas[k].name, () => setPersona(k));
    });
    // sliders
    const sl = {};
    data.groups.forEach(g => {
      const wrap = document.createElement("label");
      wrap.className = "dm-slider";
      wrap.innerHTML = `<span class="dm-sl-name">${g.label}</span><span class="dm-sl-val"></span>`;
      const input = document.createElement("input");
      input.type = "range"; input.min = 0; input.max = 100; input.step = 1;
      input.addEventListener("input", () => move(g.key, +input.value / 100));
      input.addEventListener("change", () => input.blur());               // the arrow keys go back to moving between screens
      input.addEventListener("pointerup", () => input.blur());
      wrap.appendChild(input);
      ctl.appendChild(wrap);
      sl[g.key] = { input: input, val: wrap.querySelector(".dm-sl-val"), name: wrap.querySelector(".dm-sl-name") };
    });
    IA.button(ctl, "Uteži iz vprašalnika (AHP)", () => setPersona(persona), "dm-reset");
    const legend = document.createElement("div");
    legend.className = "dm-legend";
    legend.innerHTML = "Dolžina stolpca: MAUT (koristnost od 0 do 1).<br>Oznaka desno: razred po modelu DEX.";
    ctl.appendChild(legend);

    // one row per metro, positioned absolutely so a new order can glide into place
    const rows = {};
    data.personas.P1.metros.forEach(mt => {
      const r = document.createElement("div");
      r.className = "dm-row";
      r.innerHTML = `<span class="dm-name">${mt.name}</span><span class="dm-track"><i></i><i></i><i></i></span>` +
                    `<span class="dm-val"></span><span class="dm-pill"></span>`;
      list.appendChild(r);
      rows[mt.name] = { el: r, segs: r.querySelectorAll(".dm-track i"), val: r.querySelector(".dm-val"), pill: r.querySelector(".dm-pill") };
    });

    function move(g, v) {                        // one group weight set; the other two rescaled to keep the sum at 1 (ratios kept)
      const others = Object.keys(G).filter(k => k !== g);
      const rest = others.reduce((a, k) => a + G[k], 0);
      others.forEach(k => { G[k] = rest > 0 ? G[k] * (1 - v) / rest : (1 - v) / others.length; });
      G[g] = v;
      draw();
    }
    function setPersona(k) {
      persona = k;
      G = Object.assign({}, data.personas[k].group_w);
      Object.keys(pb).forEach(j => pb[j].classList.toggle("primary", j === k));
      draw();
    }
    function draw() {
      const H = list.clientHeight || 400, rowH = Math.min(36, Math.max(18, (H - 4) / SHOW));
      const order = rank(data, persona, G), shades = SHADES[persona];
      Object.keys(G).forEach((g, i) => {
        sl[g].input.value = Math.round(100 * G[g]);
        sl[g].val.textContent = Math.round(100 * G[g]) + " %";
        sl[g].name.style.borderLeftColor = shades[i];
      });
      order.forEach((r, i) => {
        const row = rows[r.name];
        row.el.style.height = rowH + "px";
        row.el.style.transform = `translateY(${i * rowH}px)`;
        row.el.style.opacity = i < SHOW ? 1 : 0;
        row.el.style.pointerEvents = i < SHOW ? "" : "none";
        let left = 0;
        r.parts.forEach((v, j) => {
          const s = row.segs[j];
          s.style.left = (100 * left) + "%"; s.style.width = (100 * v) + "%"; s.style.background = shades[j];
          left += v;
        });
        row.val.textContent = IA.fmt(r.U, 2);
        row.pill.textContent = data.levels[r.root] + (r.veto ? " (veto)" : "");
        row.pill.dataset.level = r.root;
      });
    }
    setPersona("P1");
    return { enter: function () { draw(); }, leave: function () {}, resize: function () { draw(); },
             state: function () { return { persona: persona, G: Object.assign({}, G), top: rank(data, persona, G).slice(0, 5).map(r => r.name) }; } };
  }
  make.rank = rank;
  IA.register("odlocanje", make);
})();
