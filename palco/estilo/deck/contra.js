/* Contracapa — a rota da marca como caminho do deck: pino na largada, seis paradas, anel na decisão da semana 14. */
CENAS.contra = (() => {
  const g = $('#g7'), P = [[1010, 250], [1330, 846], [1392, 880], [1456, 846], [1790, 250]];
  const d = `M${P[0][0]} ${P[0][1]}L${P[1][0]} ${P[1][1]}Q${P[2][0]} ${P[2][1] + 26} ${P[3][0]} ${P[3][1]}L${P[4][0]} ${P[4][1]}`;
  svg(g, 'path', {d, fill: 'none', stroke: '#DCE3DF', 'stroke-width': 30, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'});
  const rota = svg(g, 'path', {d, fill: 'none', stroke: '#00C389', 'stroke-width': 30, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', pathLength: 1, 'stroke-dasharray': 1});
  const L = rota.getTotalLength(), fr = [.1, .26, .42, .5, .66, .82], nomes = ['1 · o problema', '2 · quem cancela', '3 · as apostas', '4 · o pedido', '5 · a conta', '6 · os riscos'];
  const paradas = fr.map((f, i) => { const p = rota.getPointAtLength(L * f), esq = i < 3, gg = svg(g, 'g');
    svg(gg, 'circle', {cx: p.x, cy: p.y, r: 10, fill: '#F5F8F6', stroke: '#0D1B2A', 'stroke-width': 4});
    svg(gg, 'text', {class: 'rot', x: i === 3 ? p.x : p.x + (esq ? -36 : 36), y: i === 3 ? p.y + 64 : p.y + 8, 'text-anchor': i === 3 ? 'middle' : esq ? 'end' : 'start', style: 'font:600 24px var(--f)' + (i === 3 ? ';font-weight:800' : '')}, nomes[i]); return {gg, f}; });
  const pino = svg(g, 'circle', {cx: P[0][0], cy: P[0][1], r: 26, fill: '#FF5A47'}), anel = svg(g, 'circle', {cx: P[4][0] + 8, cy: P[4][1] - 44, r: 20, fill: '#F5F8F6', stroke: '#0D1B2A', 'stroke-width': 13});
  const fim = svg(g, 'text', {class: 'rot', x: P[4][0] + 34, y: P[4][1] - 92, 'text-anchor': 'end', style: 'font:800 30px var(--f)'}, `decisão · semana ${fmt(D.k.sem[3])}`);
  function quadro(t) {
    const p = seg(t, 900, 2600, E.io); rota.style.strokeDashoffset = 1 - p; pino.setAttribute('r', 26 * E.back(clamp((t - 600) / 500)));
    paradas.forEach(q => { const o = seg(t, 900 + 2600 * q.f, 400); q.gg.style.opacity = o; });
    const a = E.back(clamp((t - 3500) / 600)); anel.setAttribute('r', Math.max(0, 20 * a)); fim.style.opacity = seg(t, 3700, 500);
  }
  return {quadro};
})();
