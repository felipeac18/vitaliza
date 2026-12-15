/* Slide 5 — primeiro a cadeia inteira (dado → previsão → ação → mensagem → resultado, em HTML); depois a conta em cascata,
   em escala comum: da receita preservada ao líquido depois da equipe (o número do título). O caixa mês a mês fica no Excel. */
CENAS.s5 = (() => {
  const g = $('#g5'), k = D.k, X0 = 380, W = 560, sx = v => v / k.rec * W, Y0 = 700, RH = 42;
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
  function quadro(t, c) {
    const [, t2] = c.ini;
    R.forEach((r, i) => { const t0 = t2 + 300 + i * 480, p = seg(t, t0, 600, E.out5); r.gg.style.opacity = seg(t, t0 - 100, 300);
      r.r.setAttribute('width', Math.max(0, r.w * p)); if (r.neg) r.r.setAttribute('x', r.xr - r.w * p); r.t.style.opacity = seg(t, t0 + 350, 300); });
  }
  return {quadro};
})();
