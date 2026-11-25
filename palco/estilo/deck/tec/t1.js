/* Slide 1 — a rota da marca vira a esteira do sistema: cinco paradas, e um cliente real (ponto verde) viaja de uma à outra.
   O traço só cresce quando o cliente anda: cada passo do deck é uma peça. */
CENAS.t1 = (() => {
  const g = $('#g1t'), Y = 438, X = [104, 449, 795, 1141, 1486], XF = 1812;
  svg(g, 'path', {d: `M${X[0]} ${Y}H${XF}`, stroke: '#DCE3DF', 'stroke-width': 14, 'stroke-linecap': 'round'});
  const rota = svg(g, 'path', {d: `M${X[0]} ${Y}H${XF}`, stroke: COR.verde, 'stroke-width': 14, 'stroke-linecap': 'round', pathLength: 1, 'stroke-dasharray': 1, fill: 'none'});
  const pino = svg(g, 'circle', {cx: X[0], cy: Y, r: 0, fill: COR.coral});
  const paradas = X.slice(1).map(x => svg(g, 'circle', {cx: x, cy: Y, r: 0, fill: COR.papel, stroke: COR.tinta, 'stroke-width': 4}));
  const anel = svg(g, 'circle', {cx: XF, cy: Y, r: 0, fill: COR.papel, stroke: COR.tinta, 'stroke-width': 7});
  const cli = svg(g, 'circle', {cx: X[0], cy: Y, r: 0, fill: COR.verdeT, stroke: '#fff', 'stroke-width': 4});
  const fx = x => (x - X[0]) / (XF - X[0]);
  function quadro(t, c) {
    const ini = c.ini, alvo = [X[0], X[1], X[2], X[3], X[4]];
    let x = X[0];
    for (let i = 1; i < 5; i++) { const p = seg(t, ini[i] + 100, 900, E.io); x = lerp(x, alvo[i], p); }
    const pFim = seg(t, ini[4] + 1100, 900, E.io), xr = lerp(x, XF, pFim);
    rota.style.strokeDashoffset = 1 - fx(Math.max(x, xr)) * seg(t, 1200, 400);
    pino.setAttribute('r', 13 * E.back(clamp((t - 1200) / 500)));
    paradas.forEach((p, i) => p.setAttribute('r', 10 * E.back(clamp((t - ini[i + 1] - 700) / 450))));
    anel.setAttribute('r', 15 * E.back(clamp((t - ini[4] - 1800) / 500)));
    cli.setAttribute('r', 11 * E.back(clamp((t - 1600) / 500))); cli.setAttribute('cx', xr.toFixed(1));
  }
  return {quadro};
})();
