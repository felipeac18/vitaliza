/* Slide 5 — o porquê separado por família. Os clientes do teste começam misturados numa faixa só; cada ponto voa para a linha
   do grupo do seu fator nº 1 (o que mais empurrou o score dele), na posição do SHAP desse fator. A linha do calendário enche:
   é ele que mais pesa. À direita, nas MESMAS linhas, o peso de cada grupo no score da carteira. */
CENAS.t5 = (() => {
  const cv = $('#c5t'), ctx = cv.getContext('2d'), g = $('#g5t'), en = T.enxame, n = en.n;
  const gi = b64(en.g, Uint8Array), xs = b64(en.x, Int16Array), js = b64(en.y, Int16Array);
  const ORD = ['calendário', 'comportamento', 'pagamento', 'texto'], idx = ORD.map(nm => en.grupos.indexOf(nm));
  const cont = idx.map(k => { let c = 0; for (let i = 0; i < n; i++) if (gi[i] === k) c++; return c; });
  const X0 = 330, X1 = 1150, S0 = 0, S1 = 1.4, sx = v => X0 + (v - S0) / (S1 - S0) * (X1 - X0);
  const alt = cont.map(c => Math.max(46, Math.round(c * .065))), Y = []; let yy = 420; alt.forEach(h => { Y.push(yy + h / 2); yy += h + 16; });
  const linhaDe = new Int8Array(n); for (let i = 0; i < n; i++) linhaDe[i] = idx.indexOf(gi[i]);
  const COL = ['#6F7A84', '#3A5BD9', '#6F7A84', '#6F7A84'];
  const FIM = Float32Array.from({length: n}, (_, i) => Y[linhaDe[i]] + js[i] / 1000 * (alt[linhaDe[i]] / 2 - 3));
  const INI = Float32Array.from({length: n}, (_, i) => 576 + (hash(i * 2.7) - .5) * 300), atr = Float32Array.from({length: n}, (_, i) => hash(i * 9.1));
  // rótulos das linhas, eixo, barras de peso
  const gl = svg(g, 'g'), yE = yy + 4;
  const nomes = ORD.map((nm, r) => svg(gl, 'text', {class: 'rot', x: 96, y: Y[r] + 7, style: r === 1 ? 'fill:#3A5BD9' : ''}, nm));
  const ge = svg(g, 'g');
  svg(ge, 'path', {d: `M${X0} ${yE}H${X1}`, stroke: COR.tinta, 'stroke-width': 1.5});
  [0, .25, .5, .75, 1, 1.25].forEach(v => { svg(ge, 'path', {d: `M${sx(v)} ${yE}v8`, stroke: COR.tinta, 'stroke-width': 1.5}); svg(ge, 'text', {class: 'tick', x: sx(v), y: yE + 30, 'text-anchor': 'middle'}, fmt(v, 2)); });
  svg(ge, 'text', {class: 'eixo-t', x: X1, y: yE + 58, 'text-anchor': 'end'}, 'quanto o fator nº 1 empurra o risco →');
  const BX = 1240, BW = 330, PMAX = Math.max(...Object.values(T.participacao)), gb = svg(g, 'g');
  const barras = ORD.map((nm, r) => { const v = T.participacao[nm], w = v / PMAX * BW, h = Math.min(30, alt[r] - 14);
    const rc = svg(gb, 'rect', {x: BX, y: Y[r] - h / 2, width: 0, height: h, fill: COL[r]});
    const tx = svg(gb, 'text', {class: 'rot', x: BX + w + 12, y: Y[r] + 8, style: 'font:800 26px var(--fc)'}, pct(v));
    const f1 = svg(gb, 'text', {class: 'tick', x: 1824, y: Y[r] + 7, 'text-anchor': 'end'}, pct(T.fator1[nm]));
    return {rc, tx, f1, w, r}; });
  const PR = 2.6;
  function pinta(t) {
    ctx.setTransform(2, 0, 0, 2, 0, 0); ctx.clearRect(0, 0, 1920, 1080);
    const ent = seg(t, 300, 600);
    if (ent <= 0) return;
    for (let i = 0; i < n; i++) {
      const v = E.io(clamp((t - 1400 - atr[i] * 1400) / 1300)), y = lerp(INI[i], FIM[i], v), x = sx(xs[i] / 1000);
      ctx.globalAlpha = ent * .82; ctx.fillStyle = v > .5 ? COL[linhaDe[i]] : '#8A939C';
      ctx.beginPath(); ctx.arc(x, y, PR, 0, 6.283); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
  let ultimo = -1;
  function quadro(t, c) {
    const [, t2, t3] = c.ini;
    const tq = Math.round(Math.min(t, t2) / 16); if (tq !== ultimo) { ultimo = tq; pinta(Math.min(t, t2)); }
    ge.style.opacity = seg(t, 300, 500);
    nomes.forEach((e, r) => e.style.opacity = seg(t, 2300 + r * 250, 500));
    const p2 = t - t2;
    barras.forEach(b => { const o = seg(p2, 300 + b.r * 200, 800, E.out5); b.rc.setAttribute('width', Math.max(0, b.w * o)); b.tx.setAttribute('x', BX + b.w * o + 12); b.tx.style.opacity = seg(p2, 600 + b.r * 200, 500); b.f1.style.opacity = seg(p2, 1500 + b.r * 150, 500); });
  }
  return {quadro};
})();
