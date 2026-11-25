/* A · Slide 4 — um score, três cortes. Cada ponto é um assinante com score (12.503), empilhado no próprio risco.
   O movimento ordena; o corte 1 pinta de verde; o corte 2 desliza pelo mensal enquanto a curva de lucro se desenha no MESMO eixo; o corte 3 é contexto. */
const s4 = (() => {
  const cv = $('#pts'), ctx = cv.getContext('2d'), g = $('#g4'); cv.width = 3840; cv.height = 2160;
  const XA = 262, XB = 1262, SM = .72, xs = s => XA + Math.sqrt(Math.max(0, s) / SM) * (XB - XA);
  const BASE = [612, 812, 924], ALT = [120, 184, 96], INK = '#0D1B2A', LIN = '#C5CEC9';
  // ---- empilha
  const idx = [[], [], []];
  for (let i = 0; i < D.n; i++) { const f = D.fila[i]; if (f === 2 || D.score[i] < 0) continue; idx[f === 3 ? 2 : f].push(i); }
  let P = 2.6; const COL = 3;
  const conta = p => idx.map(a => { const h = {}; let m = 0; for (const i of a) { const b = Math.floor((xs(D.score[i]) - XA) / (p * COL)); h[b] = (h[b] || 0) + 1; if (h[b] > m) m = h[b]; } return Math.ceil(m / COL) * p; });
  for (let k = 0; k < 12; k++) { const h = conta(P); if (h[0] <= ALT[0] && h[1] <= ALT[1]) break; P -= .08; }
  const n = idx[0].length + idx[1].length + idx[2].length;
  const px = new Float32Array(n), py = new Float32Array(n), ox = new Float32Array(n), oy = new Float32Array(n), dl = new Float32Array(n), sc = new Float32Array(n), ct = new Uint8Array(n), ln = new Uint8Array(n);
  let m = 0;
  idx.forEach((a, L) => {
    a.sort((i, j) => D.score[i] - D.score[j]); const h = {};
    a.forEach((i, r) => {
      const pp = L === 2 ? 3.3 : P, cc = L === 2 ? 4 : COL;
      const b = Math.floor((xs(D.score[i]) - XA) / (pp * cc)), q = h[b] = (h[b] || 0) + 1, c = (q - 1) % cc, row = Math.floor((q - 1) / cc);
      px[m] = XA + b * pp * cc + c * pp + pp / 2; py[m] = BASE[L] - row * pp - pp / 2;
      ox[m] = XA + hash(i * 7 + 3) * (XB - XA); oy[m] = 440 + hash(i * 13 + 5) * 480;
      dl[m] = r / a.length; sc[m] = D.score[i]; ct[m] = D.cat[i]; ln[m] = L; m++;
    });
  });
  // ---- eixo, cortes, curva (SVG por cima dos pontos)
  const eixo = svg(g, 'g');
  svg(eixo, 'path', {d: `M${XA} ${BASE[2] + 14}H${XB}`, stroke: INK, 'stroke-width': 1.5});
  [0, .02, .05, .1, .2, .3, .4, .6].forEach(s => { const x = xs(s); svg(eixo, 'path', {d: `M${x} ${BASE[2] + 14}v7`, stroke: INK, 'stroke-width': 1.5}); svg(eixo, 'text', {class: 'tick', x, y: BASE[2] + 42, 'text-anchor': 'middle'}, s === 0 ? '0' : fmt(s * 100) + '%'); });
    [0, 1].forEach(L => svg(eixo, 'path', {d: `M${XA} ${BASE[L] + 3}H${XB}`, stroke: LIN, 'stroke-width': 1}));
  const x1m = xs(D.k.p_star_P1), x1a = xs(D.k.p_star_P2);
  const c1 = svg(g, 'path', {d: `M${x1m} ${BASE[0] - ALT[0] - 22}V${BASE[0] + 3}H${x1a}V${BASE[1] + 3}`, stroke: '#007653', 'stroke-width': 2.5, fill: 'none', pathLength: 1, 'stroke-dasharray': 1, 'stroke-linecap': 'round'});
  // curva de lucro do cupom, no mesmo eixo do mensal
  const CY0 = 404, LS = 100 / 4400, cy = l => CY0 - l * LS, CMAX = 478, TMIN = .15;
  const cur = svg(g, 'g');
  const faixa = svg(cur, 'rect', {x: xs(D.k.faixa[0]), y: 372, width: xs(D.k.faixa[1]) - xs(D.k.faixa[0]), height: BASE[0] - 372, fill: '#FFC83D', opacity: 0});
  const zero = svg(cur, 'path', {d: `M${xs(TMIN)} ${CY0}H${XB}`, stroke: INK, 'stroke-width': 1, 'stroke-dasharray': '2 5'});
  const zl = svg(cur, 'text', {class: 'rot-s', x: xs(TMIN) - 10, y: CY0 + 5, 'text-anchor': 'end'}, 'lucro = 0');
  const tt = svg(cur, 'text', {class: 'eixo-t', x: XB, y: 366, 'text-anchor': 'end'}, 'Lucro do cupom por ciclo');
  const pts = D.curva.filter(c => c[0] <= .62 && c[0] >= TMIN).map(c => [xs(c[0]), Math.min(CMAX + 30, cy(c[1])), c[0], c[1], c[2]]);
  const dCur = pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
  const clip = svg(svg(g, 'defs'), 'clipPath', {id: 'ccur'}); const clipR = svg(clip, 'rect', {x: XB, y: 340, width: 0, height: CMAX - 340});
  const gc = svg(cur, 'g', {'clip-path': 'url(#ccur)'});
  svg(gc, 'path', {d: dCur + `L${pts[pts.length - 1][0]} ${CY0}L${pts[0][0]} ${CY0}Z`, fill: '#FF5A47', opacity: .13});
  svg(gc, 'path', {d: dCur, stroke: INK, 'stroke-width': 2.5, fill: 'none', 'stroke-linejoin': 'round'});
  const corte2 = svg(g, 'g');
  const c2l = svg(corte2, 'path', {stroke: INK, 'stroke-width': 5, 'stroke-linecap': 'round'}), c2s = svg(corte2, 'path', {stroke: '#FFC83D', 'stroke-width': 2.5, 'stroke-linecap': 'round'});
  const c2p = svg(corte2, 'circle', {r: 7, fill: '#FFC83D', stroke: INK, 'stroke-width': 2.5});
  const c2t = svg(corte2, 'text', {class: 'rot', 'text-anchor': 'end', style: 'font:800 22px var(--fc);font-feature-settings:"tnum"'});
  // posição do corte 2 no tempo: 0,60 → 0,10 → volta e pousa em 0,30
  const tCorte = t => t < 9500 ? lerp(.60, .10, E.io(clamp((t - 7500) / 2000))) : lerp(.10, D.k.t_star, E.out5(clamp((t - 9700) / 1300)));
  const lucroEm = s => { const c = D.curva; let k = Math.min(c.length - 2, Math.max(0, Math.floor((s - c[0][0]) / .005))); const w = clamp((s - c[k][0]) / .005); return lerp(c[k][1], c[k + 1][1], w); };
  // rótulos fixos e pinos
  const pos = (id, x, y) => { const e = $(id); e.style.left = x + 'px'; e.style.top = y + 'px'; };
  pos('#rn0', 96, BASE[0] - 44); pos('#rn1', 96, BASE[1] - 44); pos('#rn2', 96, BASE[2] - 34);
  pos('#r1', x1m + 22, 372); pos('#r2', xs(.30) + 26, 424); pos('#r3', 1040, 702);
  const cl = D.clientes; pos('#pc1', xs(cl[0].score), BASE[0] + 4); pos('#pc2', xs(cl[1].score), BASE[0] + 4); pos('#pc3', xs(cl[2].score), BASE[2] - 16);
  const r2n = $('#r2n');
  const COR = {n: '#8D979F', v: '#00B27C', s: '#F0AE00', c: '#FF5A47', h: '#B9C2BD'};

  function quadro(t) {
    eixo.style.opacity = seg(t, 2200, 800);
    c1.style.strokeDashoffset = 1 - seg(t, 4400, 700, E.io); c1.style.opacity = t > 4400 ? 1 : 0;
    const tc = tCorte(t), xc = xs(tc), on2 = t > 7300;
    cur.style.opacity = seg(t, 7300, 500); corte2.style.opacity = seg(t, 7300, 400);
    const tmin = t < 9500 ? Math.max(TMIN, tc) : TMIN; clipR.setAttribute('x', xs(tmin)); clipR.setAttribute('width', XB - xs(tmin) + 4);
    c2l.setAttribute('d', `M${xc} 372V${BASE[0] + 3}`); c2s.setAttribute('d', `M${xc} 372V${BASE[0] + 3}`);
    const lu = lucroEm(tc); c2p.setAttribute('cx', xc); c2p.setAttribute('cy', Math.min(CMAX, cy(lu)));
    const esq = tc > .24; c2t.setAttribute('x', esq ? xc - 14 : xc + 14); c2t.setAttribute('text-anchor', esq ? 'end' : 'start'); c2t.setAttribute('y', esq ? 366 : 352); c2t.textContent = `t = ${fmt(tc, 2)} · ${lu < 0 ? '−' : '+'}R$ ${Math.abs(lu) >= 1000 ? fmt(Math.abs(lu) / 1000, 1) + ' mil' : fmt(Math.abs(lu))}`;
    c2t.style.fill = lu < 0 ? '#C43B15' : INK; tt.style.opacity = seg(t, 10300, 500);
    faixa.setAttribute('opacity', seg(t, 10600, 700) * .2);
    // pontos
    ctx.setTransform(2, 0, 0, 2, 0, 0); ctx.clearRect(0, 0, 1920, 1080);
    const kIn = seg(t, 1700, 500, E.lin), r = P * .43;
    let nCup = 0;
    const lotes = {n: [], v: [], s: [], h: [], c: []};
    for (let i = 0; i < n; i++) {
      const w = E.io5(clamp((t - 2000 - dl[i] * 1300) / 1000)), x = lerp(ox[i], px[i], w), y = lerp(oy[i], py[i], w);
      const c = ct[i], L = ln[i]; let k = 'n';
      if (L < 2) {
        const contat = c <= 1;
        if (contat && t > 4500 + (px[i] - XA) / (XB - XA) * 1500) k = 'v';
        if (!contat && t > 4500) k = 'h';
        if (on2 && L === 0 && contat && sc[i] >= tc) { k = 's'; nCup++; }
      } else if (t > 11800 + dl[i] * 700) k = c === 2 ? 'c' : 'h';
      lotes[k].push(x, y);
    }
    ctx.globalAlpha = kIn;
    for (const k in lotes) {
      const a = lotes[k]; ctx.beginPath();
      if (k === 'c') { ctx.strokeStyle = COR.c; ctx.lineWidth = 1.05; for (let j = 0; j < a.length; j += 2) { ctx.moveTo(a[j] + 1.2, a[j + 1]); ctx.arc(a[j], a[j + 1], 1.2, 0, 6.2832); } ctx.stroke(); continue; }
      ctx.fillStyle = COR[k]; const rr = k === 's' ? r * 1.25 : r;
      for (let j = 0; j < a.length; j += 2) { ctx.moveTo(a[j] + rr, a[j + 1]); ctx.arc(a[j], a[j + 1], rr, 0, 6.2832); } ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (on2) r2n.textContent = fmt(t > 10900 ? D.k.cupom : nCup);
  }
  return {quadro};
})();
