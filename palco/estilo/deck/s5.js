/* Slide 5 — a conta em cascata, em escala comum: da receita preservada ao líquido depois da equipe (o número do título);
   depois o caixa acumulado do projeto cruza o zero no mês do título, e o pessimista não cruza. */
CENAS.s5 = (() => {
  const g = $('#g5'), k = D.k, X0 = 380, W = 560, sx = v => v / k.rec * W, Y0 = 452, RH = 44;
  const linhas = [['Receita preservada', k.rec, 0, '#0D1B2A', '+', 'roi_v2.regime.beneficio_mes_brl'], [`− Caixa (IA R$ ${fmt(k.ia)})`, -k.caixa, k.rec, '#FF5A47', '−', 'roi_v2.regime.custo_caixa_mes_brl'], ['− Fadiga [H]', -k.fadiga, k.rec - k.caixa, '#FF5A47', '−', 'roi_v2.regime.custo_fadiga_mes_brl'],
    ['= Antes da equipe', k.antes_eq, 0, '#0D1B2A', '=', 'roi_v2.regime.lucro_mes_brl'], ['− Revisão humana e MLOps', -k.equipe, k.antes_eq, '#FF5A47', '−', 'deriv.equipe_mes_brl'], ['= Líquido por mês', k.liq, 0, '#FFC83D', '=', 'roi_v2.lucro_mes_liquido_revisao_mlops_brl']];
  const R = linhas.map((l, i) => { const y = Y0 + i * RH, neg = l[1] < 0, w = sx(Math.abs(l[1])), x = X0 + (neg ? sx(l[2]) - w : 0), fim = i === 5, gg = svg(g, 'g');
    svg(gg, 'text', {class: 'rot', x: X0 - 18, y: y + 27, 'text-anchor': 'end', style: fim ? 'font-weight:800;font-size:22px' : l[4] === '=' ? 'font-weight:700' : 'font-weight:400'}, l[0]);
    const r = svg(gg, 'rect', {x, y: y + 6, width: 0, height: RH - 14, fill: l[3], 'fill-opacity': i === 3 ? .35 : 1, rx: 2});
    const t = svg(gg, 'text', {class: 'rot', x: X0 + (neg ? sx(l[2]) : w) + 14, y: y + 28, style: `font:800 ${fim ? 30 : 24}px var(--fc);font-feature-settings:"tnum"` + (neg ? ';fill:#C43B15' : '')}, `${neg ? '−' : ''}R$ ${fmt(Math.abs(l[1]) / 1000, 1)} mil`);
    t.setAttribute('class', 'rot n'); t.dataset.n = l[5];   // a cascata aparece no painel de origem (?)
    const lig = i < 5 ? svg(gg, 'path', {d: `M${X0 + sx(neg ? l[2] + l[1] : l[1])} ${y + RH - 8}V${y + RH + 6}`, stroke: '#C5CEC9', 'stroke-width': 1.5}) : null;
    return {gg, r, t, x, w, neg, xr: X0 + sx(l[2])}; });
  svg(g, 'path', {d: `M${X0} ${Y0}V${Y0 + 6 * RH}`, stroke: '#0D1B2A', 'stroke-width': 1.5});
  // payback
  const PX = 150, PW = 690, PY = 790, PH = 170, base = D.payback.base, pes = D.payback.pessimista, vmax = 62000, vmin = -62000;
  const mx = m => PX + m / 12 * PW, my = v => PY + PH - (v - vmin) / (vmax - vmin) * PH, gp = svg(g, 'g');
  svg(gp, 'path', {d: `M${PX} ${my(0)}H${PX + PW}`, stroke: '#0D1B2A', 'stroke-width': 1.5});
  [0, 2, 4, 6, 8, 10, 12].forEach(m => svg(gp, 'text', {class: 'tick', x: mx(m), y: PY + PH + 22, 'text-anchor': 'middle'}, m === 0 ? 'início' : 'mês ' + m));
  [-50000, 50000].forEach(v => { svg(gp, 'path', {d: `M${PX} ${my(v)}H${PX + PW}`, stroke: '#DCE3DF', 'stroke-width': 1}); svg(gp, 'text', {class: 'tick', x: PX - 10, y: my(v) + 6, 'text-anchor': 'end'}, (v < 0 ? '−' : '+') + fmt(Math.abs(v) / 1000) + ' mil'); });
  const dp = a => a.map((v, m) => (m ? 'L' : 'M') + mx(m).toFixed(1) + ' ' + my(v).toFixed(1)).join('');
  const lp = svg(gp, 'path', {d: dp(pes), fill: 'none', stroke: '#FF5A47', 'stroke-width': 3, pathLength: 1, 'stroke-dasharray': 1});
  const lb = svg(gp, 'path', {d: dp(base), fill: 'none', stroke: '#007653', 'stroke-width': 4, 'stroke-linejoin': 'round', pathLength: 1, 'stroke-dasharray': 1});
  const tI = svg(gp, 'text', {class: 'rot-s', x: mx(0) + 10, y: my(base[0]) - 10}, `começa em −R$ ${fmt(k.implant / 1000, 1)} mil (implantação)`);
  svg(gp, 'text', {class: 'tick', x: PX - 10, y: my(0) + 6, 'text-anchor': 'end'}, '0');
  const anel = svg(gp, 'circle', {cx: mx(k.pb), cy: my(base[k.pb]), r: 11, fill: '#F5F8F6', stroke: '#0D1B2A', 'stroke-width': 5});
  const tPb = svg(gp, 'text', {class: 'rot', x: mx(k.pb) - 16, y: my(base[k.pb]) - 20, 'text-anchor': 'end', style: 'font-weight:800;font-size:22px'}, `mês ${k.pb}: o projeto se paga`);
  const tB = svg(gp, 'text', {class: 'rot', x: mx(12) + 12, y: my(base[12]) + 6, style: 'fill:#007653;font-weight:700'}, `base: +R$ ${fmt(base[12] / 1000, 1)} mil`);
  const tP = svg(gp, 'text', {class: 'rot', x: mx(12) + 12, y: my(pes[12]) + 6, style: 'fill:#C43B15;font-weight:700'}, `pessimista: −R$ ${fmt(Math.abs(pes[12]) / 1000, 1)} mil`);
  function quadro(t, c) {
    const [, t2] = c.ini;
    R.forEach((r, i) => { const t0 = 1900 + i * 480, p = seg(t, t0, 600, E.out5); r.gg.style.opacity = seg(t, t0 - 100, 300);
      r.r.setAttribute('width', Math.max(0, r.w * p)); if (r.neg) r.r.setAttribute('x', r.xr - r.w * p); r.t.style.opacity = seg(t, t0 + 350, 300); });
    const p2 = t - t2; gp.style.opacity = seg(p2, 0, 500);
    lb.style.strokeDashoffset = 1 - seg(p2, 500, 1800, E.io); lp.style.strokeDashoffset = 1 - seg(p2, 2100, 1100, E.io);
    tI.style.opacity = seg(p2, 500, 400); const a = seg(p2, 500 + 1800 * k.pb / 12, 500, E.back); anel.setAttribute('r', Math.max(0, 11 * a)); tPb.style.opacity = seg(p2, 1900, 400);
    tB.style.opacity = seg(p2, 2300, 400); tP.style.opacity = seg(p2, 3100, 400);
  }
  return {quadro};
})();
