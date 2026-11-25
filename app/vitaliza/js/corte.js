// Corte do cupom · "Onde cortar o cupom?"
// Slider client-side: todos os valores saem da grade pré-calculada (51 cortes, `tools/export_app_data.py`); nenhum clique vai ao servidor.
// Ao mover o corte, a matriz de confusão se reorganiza (área de cada bloco = pessoas ou R$), e o marcador anda nas curvas.
// model.dados = {grade[], t_star, faixa:{lo,hi}, pico, break_even, valores:{vp,fp,fn,vn}, pontos[], t_min, t_max}; model.corte (sincronizado).

const nf = (v, c = 0) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c }).format(v);
const pc = (v, c = 0) => nf(v * 100, c) + "%";
const brl = (v, c = 0) => (v < 0 ? "−" : "") + "R$\u00a0" + nf(Math.abs(v), c);
const dec = (v) => nf(v, 2);

function render({ model, el }) {
  const D = model.get("dados");
  const G = D.grade;
  const T = D.textos;
  const reduz = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const porT = (t) => G.reduce((a, r) => (Math.abs(r.t - t) < Math.abs(a.t - t) ? r : a), G[0]);
  const maxCelula = Math.max(...G.flatMap((r) => [r.n_vp, r.n_fp, r.n_fn, r.n_vn]));
  const maxBrl = Math.max(...G.flatMap((r) => [r.brl_vp, r.brl_fp, r.brl_fn, r.brl_vn].map(Math.abs)));
  let modo = "pessoas";

  el.innerHTML = `
  <div class="vzc">
    <div class="vzc-head">
      <div class="vzc-val"><span class="vzc-lbl">${T.rotulo_corte}</span><output class="vzc-t">0,30</output></div>
      <div class="vzc-slidebox">
        <div class="vzc-track"><div class="vzc-band"></div><div class="vzc-tstar"><i></i><span>corte da fórmula ${dec(D.t_star)}</span></div></div>
        <input class="vzc-range" type="range" min="${D.t_min}" max="${D.t_max}" step="0.01" value="${D.t_star}" aria-label="${T.rotulo_corte}">
        <div class="vzc-ticks"><span>${dec(D.t_min)}</span><span>${dec(D.t_max)}</span></div>
      </div>
      <div class="vzc-atalhos">
        <button type="button" data-t="${D.t_star}">${T.atalho_tstar}</button>
        <button type="button" data-t="${D.faixa.lo}">${T.atalho_lo}</button>
        <button type="button" data-t="${D.faixa.hi}">${T.atalho_hi}</button>
        <button type="button" data-t="${D.t_min}">${T.atalho_todos}</button>
      </div>
    </div>
    <div class="vzc-zona"></div>
    <div class="vzc-main">
      <div class="vzc-esq">
        <div class="vzc-kpis">
          <div class="vzc-k" data-k="precisao"><span>${T.k_precisao}</span><b></b><small></small></div>
          <div class="vzc-k" data-k="recall"><span>${T.k_recall}</span><b></b><small></small></div>
          <div class="vzc-k" data-k="clientes"><span>${T.k_clientes}</span><b></b><small></small></div>
          <div class="vzc-k sol" data-k="lucro"><span>${T.k_lucro}</span><b></b><small></small></div>
        </div>
        <p class="vzc-frase"></p>
      </div>
      <div class="vzc-mat">
        <div class="vzc-mat-top"><b>${T.mat_titulo}</b>
          <div class="vzc-tog" role="group"><button type="button" data-m="pessoas" class="on">${T.mat_pessoas}</button><button type="button" data-m="brl">${T.mat_brl}</button></div></div>
        <div class="vzc-grid">
          <div class="vzc-ch c1">${T.col_cupom}</div><div class="vzc-ch c2">${T.col_desafio}</div>
          <div class="vzc-rh r1">${T.lin_sairia}</div><div class="vzc-rh r2">${T.lin_ficaria}</div>
          <div class="vzc-cell vp"></div><div class="vzc-cell fn"></div><div class="vzc-cell fp"></div><div class="vzc-cell vn"></div>
          <div class="vzc-num vp"><span>${T.vp}</span><b></b></div><div class="vzc-num fn"><span>${T.fn}</span><b></b></div>
          <div class="vzc-num fp"><span>${T.fp}</span><b></b></div><div class="vzc-num vn"><span>${T.vn}</span><b></b></div>
        </div>
        <div class="vzc-mat-nota"></div>
      </div>
    </div>
    <div class="vzc-charts">
      <figure><figcaption>${T.graf_pr}</figcaption><svg class="vzc-pr" viewBox="0 0 330 214" role="img" aria-label="${T.graf_pr}"></svg></figure>
      <figure><figcaption>${T.graf_lucro}</figcaption><svg class="vzc-lu" viewBox="0 0 330 214" role="img" aria-label="${T.graf_lucro}"></svg></figure>
    </div>
  </div>`;
  const $ = (s) => el.querySelector(s);
  const $$ = (s) => [...el.querySelectorAll(s)];
  const range = $(".vzc-range");

  // trilho: faixa de lucro ≥ 90% do máximo e marca de t*
  const pos = (t) => ((t - D.t_min) / (D.t_max - D.t_min)) * 100;
  $(".vzc-band").style.cssText = `left:${pos(D.faixa.lo)}%;width:${pos(D.faixa.hi) - pos(D.faixa.lo)}%`;
  $(".vzc-tstar").style.left = pos(D.t_star) + "%";

  // gráficos (eixos fixos; só o marcador se move)
  const M = { l: 62, r: 12, t: 14, b: 46 }, W = 330, H = 214, pw = W - M.l - M.r, ph = H - M.t - M.b;
  const svg = (inner) => inner;
  const prX = (r) => M.l + r * pw; // recall 0..1
  const prY = (p) => M.t + (1 - p / 0.7) * ph; // precisão 0..0.7
  const lcMin = Math.min(...G.map((r) => r.lucro_carteira_brl)), lcMax = Math.max(...G.map((r) => r.lucro_carteira_brl), 0);
  const lcLo = Math.floor(lcMin / 2000) * 2000, lcHi = Math.ceil((lcMax + 400) / 1000) * 1000;
  const luX = (t) => M.l + ((t - D.t_min) / (D.t_max - D.t_min)) * pw;
  const luY = (v) => M.t + (1 - (v - lcLo) / (lcHi - lcLo)) * ph;
  const linha = (xs, ys, f) => xs.map((x, i) => (i ? "L" : "M") + f.x(x).toFixed(1) + " " + f.y(ys[i]).toFixed(1)).join(" ");
  const eixos = (xt, yt, lx, ly) =>
    `<g class="ax">${yt.map((v) => `<line x1="${M.l}" x2="${W - M.r}" y1="${v.y}" y2="${v.y}"/><text x="${M.l - 6}" y="${v.y + 4}" text-anchor="end">${v.l}</text>`).join("")}
    ${xt.map((v) => `<text x="${v.x}" y="${H - M.b + 16}" text-anchor="middle">${v.l}</text>`).join("")}
    <text x="${M.l + pw / 2}" y="${H - 6}" text-anchor="middle" class="tit">${lx}</text></g>`;
  const pr = $(".vzc-pr");
  pr.innerHTML = svg(`
    ${eixos([0, 0.25, 0.5, 0.75, 1].map((r) => ({ x: prX(r), l: pc(r) })), [0, 0.2, 0.4, 0.6].map((p) => ({ y: prY(p), l: pc(p) })), T.eixo_recall, "")}
    <text transform="translate(10 ${M.t + ph / 2}) rotate(-90)" text-anchor="middle" class="ax tit">${T.eixo_precisao}</text>
    <line class="be" x1="${M.l}" x2="${W - M.r}" y1="${prY(D.break_even)}" y2="${prY(D.break_even)}"/>
    <text class="be-t" x="${W - M.r}" y="${prY(D.break_even) - 5}" text-anchor="end">${T.break_even} ${pc(D.break_even)}</text>
    <path class="curva" d="${linha(G.map((r) => r.recall), G.map((r) => r.precisao), { x: prX, y: prY })}"/>
    ${D.pontos.map((p) => { // rótulo colado ao próprio marcador, do lado livre da curva (a curva desce da esquerda para a direita)
      const L = p.lado || (p.recall > 0.8 ? "baixo" : "dir"), x = prX(p.recall), y = prY(p.precisao);
      const [dx, dy, anc] = L === "esq" ? [-9, 14, "end"] : L === "baixo" ? [-9, 16, "end"] : [9, -7, "start"];
      return `<g class="pt"><circle cx="${x}" cy="${y}" r="5"/><text x="${x + dx}" y="${y + dy}" text-anchor="${anc}">${p.nome}</text></g>`; }).join("")}
    <g class="mk"><circle r="7"/></g>`);
  const lu = $(".vzc-lu");
  const ticksL = []; for (let v = lcLo; v <= lcHi; v += 2000) ticksL.push({ y: luY(v), l: (v < 0 ? "−" : "") + nf(Math.abs(v) / 1000) });
  lu.innerHTML = svg(`
    <rect class="faixa" x="${luX(D.faixa.lo)}" y="${M.t}" width="${luX(D.faixa.hi) - luX(D.faixa.lo)}" height="${ph}"/>
    ${eixos([0.1, 0.2, 0.3, 0.4, 0.5, 0.6].map((t) => ({ x: luX(t), l: dec(t) })), ticksL, T.eixo_corte, "")}
    <text transform="translate(10 ${M.t + ph / 2}) rotate(-90)" text-anchor="middle" class="ax tit">${T.eixo_lucro}</text>
    <line class="zero" x1="${M.l}" x2="${W - M.r}" y1="${luY(0)}" y2="${luY(0)}"/>
    <line class="tst" x1="${luX(D.t_star)}" x2="${luX(D.t_star)}" y1="${M.t}" y2="${H - M.b}"/>
    <path class="curva" d="${linha(G.map((r) => r.t), G.map((r) => r.lucro_carteira_brl), { x: luX, y: luY })}"/>
    <g class="mk"><circle r="7"/></g>`);

  const cel = (c) => $(".vzc-cell." + c), num = (c) => $(".vzc-num." + c);
  const K = 118 / Math.sqrt(maxCelula), KB = 118 / Math.sqrt(maxBrl);

  function atualizar(t) {
    const r = porT(t);
    $(".vzc-t").textContent = dec(r.t);
    const ok = r.precisao >= D.break_even;
    const k = (n) => $(`.vzc-k[data-k="${n}"]`);
    k("precisao").querySelector("b").textContent = pc(r.precisao, 1);
    k("precisao").querySelector("small").textContent = (ok ? "▲ " : "▼ ") + T.k_precisao_sub.replace("{be}", pc(D.break_even, 1));
    k("precisao").classList.toggle("bad", !ok); k("precisao").classList.toggle("good", ok);
    k("recall").querySelector("b").textContent = pc(r.recall, 1);
    k("recall").querySelector("small").textContent = T.k_recall_sub.replace("{n}", nf(Math.round(r.n_vp + r.n_fn)));
    k("clientes").querySelector("b").textContent = nf(r.clientes);
    k("clientes").querySelector("small").textContent = T.k_clientes_sub.replace("{a}", pc(r.pct_P1, 1)).replace("{b}", pc(r.pct_ativos, 1));
    k("lucro").querySelector("b").textContent = brl(r.lucro_carteira_brl);
    k("lucro").querySelector("small").textContent = T.k_lucro_sub.replace("{max}", brl(D.lucro_max));
    k("lucro").classList.toggle("neg", r.lucro_carteira_brl < 0);
    // frase do trade-off, com os números do corte
    const acertos = Math.round(r.precisao * 100);
    const dentro = r.t >= D.faixa.lo - 1e-9 && r.t <= D.faixa.hi + 1e-9;
    const lado = r.t < D.faixa.lo - 1e-9 ? T.lado_baixo : r.t > D.faixa.hi + 1e-9 ? T.lado_alto : T.lado_dentro;
    $(".vzc-frase").innerHTML =
      `${T.frase_a.replace("{acertos}", `<b>${acertos}</b>`).replace("{erros}", `<b>${100 - acertos}</b>`).replace("{fp}", `<b>${brl(-D.texto_valores.fp, 2)}</b>`).replace("{vp}", `<b>${brl(D.texto_valores.vp, 2)}</b>`)} `
      + `${T.frase_b.replace("{escapam}", `<b>${pc(1 - r.recall)}</b>`)} <span class="vzc-lado ${dentro ? "ok" : "alerta"}">${lado}</span>`;
    // matriz: lado do quadrado = escala × raiz (área = pessoas ou R$)
    ["vp", "fn", "fp", "vn"].forEach((c) => {
      const v = modo === "pessoas" ? r["n_" + c] : Math.abs(r["brl_" + c]);
      const lado2 = Math.max(3, (modo === "pessoas" ? K : KB) * Math.sqrt(v));
      const e = cel(c);
      e.style.setProperty("--s", lado2.toFixed(1) + "px");
      if (modo === "brl") e.dataset.sinal = r["brl_" + c] < 0 ? "neg" : "pos"; else delete e.dataset.sinal;
      num(c).querySelector("b").textContent = modo === "pessoas" ? nf(Math.round(r["n_" + c])) : brl(r["brl_" + c]);
    });
    $(".vzc-mat-nota").textContent = modo === "pessoas" ? T.nota_pessoas.replace("{n}", nf(D.n_p1)) : T.nota_brl.replace("{l}", brl(r.lucro_decisao_brl));
    // marcadores nos gráficos
    pr.querySelector(".mk").style.transform = `translate(${prX(r.recall)}px,${prY(r.precisao)}px)`;
    lu.querySelector(".mk").style.transform = `translate(${luX(r.t)}px,${luY(r.lucro_carteira_brl)}px)`;
    range.value = r.t;
    const pctPos = pos(r.t);
    range.style.setProperty("--p", pctPos + "%");
  }

  range.addEventListener("input", () => { atualizar(parseFloat(range.value)); });
  $$(".vzc-atalhos button").forEach((b) => (b.onclick = () => { const t = parseFloat(b.dataset.t); animar(t); }));
  $$(".vzc-tog button").forEach((b) => (b.onclick = () => { modo = b.dataset.m; $$(".vzc-tog button").forEach((x) => x.classList.toggle("on", x === b)); el.querySelector(".vzc").dataset.modo = modo; atualizar(parseFloat(range.value)); }));
  function animar(alvo) { // atalhos: o marcador percorre o caminho (mostra por onde o corte passa)
    const t0 = parseFloat(range.value);
    if (reduz) return atualizar(alvo);
    const ini = performance.now(), dur = 700;
    const q = (agora) => { const u = Math.min(1, (agora - ini) / dur); const e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2; atualizar(t0 + (alvo - t0) * e); if (u < 1) requestAnimationFrame(q); };
    requestAnimationFrame(q);
  }
  const inicial = model.get("corte") || D.t_star;
  atualizar(inicial);
  el.querySelector(".vzc").dataset.modo = modo;
}
export default { render };
