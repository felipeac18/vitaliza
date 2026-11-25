/* Slide 7 — a planta como duto: cada quadradinho é um pacote do lote; ele sai dos dados, passa pelas quatro estações e
   se empilha à direita, no app (o lote que chegou). No passo da escala chega uma segunda leva, a pilha cresce e as
   estações não mudam: escalar é lote, não arquitetura. Parado (PDF, pausa), o que se vê é a pilha arrumada. */
CENAS.t7 = (() => {
  const g = $('#g7t'), Y = 400, X0 = 96, XF = 1690, EST = [96, 540, 984, 1428], C = 12, COLS = 10, BX = 1704;
  svg(g, 'path', {d: `M${X0} ${Y}H${XF}`, stroke: '#DCE3DF', 'stroke-width': 22, 'stroke-linecap': 'round'});
  const duto = svg(g, 'path', {d: `M${X0} ${Y}H${XF}`, stroke: '#C5CEC9', 'stroke-width': 22, 'stroke-linecap': 'round', pathLength: 1, 'stroke-dasharray': 1});
  const est = EST.map(x => svg(g, 'rect', {x: x, y: Y - 22, width: 6, height: 44, fill: COR.tinta}));
  const N1 = 50, N = 100, VIA = 1500;
  const pac = Array.from({length: N}, (_, i) => ({e: svg(g, 'rect', {width: 9, height: 9, fill: COR.azul, rx: 1.5}), i,
    sx: BX + (i % COLS) * C, sy: Y + 6 - (Math.floor(i / COLS) + 1) * C}));
  function quadro(t, c) {
    const [, t2] = c.ini;
    duto.style.strokeDashoffset = 1 - seg(t, 200, 1600, E.io);
    est.forEach((e, i) => { e.style.opacity = seg(t, 300 + i * 400, 300); });
    pac.forEach(p => {
      const t0 = p.i < N1 ? 1700 + p.i * 40 : t2 + 300 + (p.i - N1) * 30, u = clamp((t - t0) / VIA);
      const xa = lerp(X0 + 10, XF, E.io(Math.min(1, u * 1.15))), cai = seg(t, t0 + VIA * .87, VIA * .13, E.out);
      const x = lerp(xa, p.sx, cai), y = lerp(Y - 4.5, p.sy, cai);
      p.e.setAttribute('x', x.toFixed(1)); p.e.setAttribute('y', y.toFixed(1)); p.e.style.opacity = t > t0 ? 1 : 0;
    });
  }
  return {quadro};
})();
