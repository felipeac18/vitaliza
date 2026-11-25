/* Slide 7 — a planta como duto: o lote (cada quadradinho, um pacote de clientes) corre da base ao app e passa pelas quatro
   estações. No passo da escala o fluxo engrossa (mais pacotes por segundo) e as estações não mudam: escalar é lote, não arquitetura. */
CENAS.t7 = (() => {
  const g = $('#g7t'), Y = 400, X0 = 96, X1 = 1824, EST = [96, 540, 984, 1428];
  svg(g, 'path', {d: `M${X0} ${Y}H${X1}`, stroke: '#DCE3DF', 'stroke-width': 22, 'stroke-linecap': 'round'});
  const duto = svg(g, 'path', {d: `M${X0} ${Y}H${X1}`, stroke: '#C5CEC9', 'stroke-width': 22, 'stroke-linecap': 'round', pathLength: 1, 'stroke-dasharray': 1});
  const est = EST.map(x => svg(g, 'rect', {x: x, y: Y - 22, width: 6, height: 44, fill: COR.tinta}));
  const N = 90, pac = Array.from({length: N}, (_, i) => ({e: svg(g, 'rect', {width: 9, height: 9, y: Y - 4.5, fill: COR.azul, rx: 1.5}), f: hash(i * 3.3), j: (hash(i * 7.7) - .5) * 10, i}));
  function quadro(t, c) {
    const [, t2] = c.ini;
    duto.style.strokeDashoffset = 1 - seg(t, 200, 1600, E.io);
    est.forEach((e, i) => { e.style.opacity = seg(t, 300 + i * 400, 300); });
    const fluxo = seg(t, 1800, 600), denso = seg(t, t2 + 800, 1200, E.io), v = .00009;
    pac.forEach(p => {
      const ativo = p.i < N * (.4 + .6 * denso), u = (p.f + t * v) % 1, x = X0 + 14 + u * (X1 - X0 - 28);
      p.e.setAttribute('x', x.toFixed(1)); p.e.setAttribute('y', (Y - 4.5 + p.j * denso).toFixed(1));
      p.e.style.opacity = ativo ? fluxo * Math.min(1, u * 12, (1 - u) * 12) : 0;
    });
  }
  return {quadro};
})();
