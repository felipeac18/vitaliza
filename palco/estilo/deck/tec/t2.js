/* Slide 2 — o muro anda no tempo. Em cada dobra, as fotos mensais de treino enchem até o muro (a data do corte); o teste
   são os 60 dias depois dele. À direita, nas MESMAS linhas, a AUC de cada dobra para os três modelos. */
CENAS.t2 = (() => {
  const g = $('#g2t'), dob = T.dobras, MES = ['fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out'];
  const X0 = 250, PXM = 92.5, mi = s => { const [a, m] = s.split('-').map(Number); return (a - 2026) * 12 + m - 2; }, xm = m => X0 + m * PXM;
  const LIN = {A: 478, B: 556, fora: 634, C: 712}, BH = 30;
  const pat = svg(svg(g, 'defs'), 'pattern', {id: 'hach2', width: 9, height: 9, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)'}); svg(pat, 'rect', {width: 3, height: 9, fill: '#B5BFBA'});
  // eixo dos meses (sob a última linha)
  const eixo = svg(g, 'g');
  MES.forEach((m, i) => { svg(eixo, 'path', {d: `M${xm(i)} ${LIN.A - 34}V${LIN.C + 26}`, stroke: '#DCE3DF', 'stroke-width': 1}); svg(eixo, 'text', {class: 'tick', x: xm(i) + 6, y: LIN.C + 54}, m); });
  svg(eixo, 'text', {class: 'tick', x: X0 - 154, y: LIN.C + 54}, '2026');
  const linhas = {};
  for (const d of ['A', 'B', 'C']) {
    const o = dob[d], y = LIN[d], gg = svg(g, 'g');
    const rot = svg(gg, 'text', {class: 'rot', x: 96, y: y + 8, style: 'font:400 20px var(--fm)'}, o.nome);
    const blocos = o.treino.map(s => svg(gg, 'rect', {x: xm(mi(s)) + 2, y: y - BH / 2, width: 0, height: BH, fill: COR.tinta}));
    const xc = xm(mi(o.corte)), teste = svg(gg, 'rect', {x: xc + 3, y: y - BH / 2, width: 0, height: BH, fill: COR.azul});
    const muro = svg(gg, 'path', {d: `M${xc} ${y - 30}V${y + 30}`, stroke: COR.coral, 'stroke-width': 5, 'stroke-linecap': 'round', pathLength: 1, 'stroke-dasharray': 1});
    linhas[d] = {rot, blocos, teste, muro, xc, treino: o.treino.map(mi)};
  }
  // a dobra que ficou fora
  const fx = xm(mi('2026-07-01')), gf = svg(g, 'g');
  svg(gf, 'text', {class: 'rot', x: 96, y: LIN.fora + 8, style: 'font:400 20px var(--fm);fill:#4A5A68;text-decoration:line-through'}, T.fora);
  svg(gf, 'rect', {x: fx + 3, y: LIN.fora - BH / 2, width: 2 * PXM - 6, height: BH, fill: 'url(#hach2)', stroke: '#8A939C', 'stroke-width': 1.5});
  svg(gf, 'path', {d: `M${fx} ${LIN.fora - 30}V${LIN.fora + 30}`, stroke: '#8A939C', 'stroke-width': 5, 'stroke-linecap': 'round', 'stroke-dasharray': '2 9'});
  // legenda do esquema
  const leg = svg(g, 'g'), LY = 812;
  svg(leg, 'rect', {x: X0, y: LY - 15, width: 26, height: 18, fill: COR.tinta}); svg(leg, 'text', {class: 'rot-s', x: X0 + 36, y: LY}, 'foto mensal de treino');
  svg(leg, 'path', {d: `M${X0 + 290} ${LY - 20}V${LY + 6}`, stroke: COR.coral, 'stroke-width': 5, 'stroke-linecap': 'round'}); svg(leg, 'text', {class: 'rot-s', x: X0 + 304, y: LY}, 'muro = corte');
  svg(leg, 'rect', {x: X0 + 480, y: LY - 15, width: 26, height: 18, fill: COR.azul}); svg(leg, 'text', {class: 'rot-s', x: X0 + 516, y: LY}, 'teste: 60 dias');
  // AUC por dobra, mesmas linhas
  const AX0 = 1150, AX1 = 1640, A0 = .55, A1 = .72, ax = v => AX0 + (v - A0) / (A1 - A0) * (AX1 - AX0), gA = svg(g, 'g');
  [.55, .6, .65, .7].forEach(v => { svg(gA, 'path', {d: `M${ax(v)} ${LIN.A - 34}V${LIN.C + 26}`, stroke: '#DCE3DF', 'stroke-width': 1}); svg(gA, 'text', {class: 'tick', x: ax(v), y: LIN.C + 54, 'text-anchor': 'middle'}, fmt(v, 2)); });
  svg(gA, 'text', {class: 'eixo-t', x: AX1 + 184, y: LIN.C + 54, 'text-anchor': 'end'}, 'AUC →');
  const refL = svg(gA, 'path', {d: `M${ax(T.agregado)} ${LIN.A - 30}V${LIN.C + 26}`, stroke: COR.azul, 'stroke-width': 2, 'stroke-dasharray': '6 6'});
  const refC = svg(gA, 'path', {d: `M${ax(T.agregado_cal)} ${LIN.A - 30}V${LIN.C + 26}`, stroke: '#8A939C', 'stroke-width': 2, 'stroke-dasharray': '6 6'});
  const tL = svg(gA, 'text', {class: 'rot-s', x: ax(T.agregado) + 8, y: LIN.A - 36, style: 'fill:#3A5BD9'}, `LightGBM agregado ${fmt(T.agregado, 3)}`);
  const tC = svg(gA, 'text', {class: 'rot-s', x: ax(T.agregado_cal) - 8, y: LIN.A - 36, 'text-anchor': 'end'}, `só calendário ${fmt(T.agregado_cal, 3)}`);
  const pts = ['A', 'B', 'C'].map(d => { const o = dob[d], y = LIN[d], gg = svg(gA, 'g');
    const ic = svg(gg, 'path', {d: `M${ax(o.ic[0])} ${y}H${ax(o.ic[1])}`, stroke: COR.azul, 'stroke-width': 4, 'stroke-linecap': 'round'});
    const cal = svg(gg, 'circle', {cx: ax(o.auc.calendario), cy: y, r: 8, fill: '#8A939C'});
    const log = svg(gg, 'circle', {cx: ax(o.auc.logistica), cy: y, r: 7, fill: COR.papel, stroke: COR.tinta, 'stroke-width': 3});
    const lgb = svg(gg, 'circle', {cx: ax(o.auc.lgbm), cy: y, r: 10, fill: COR.azul});
    const val = svg(gg, 'text', {class: 'rot', x: 1824, y: y + 9, 'text-anchor': 'end', style: 'font:800 28px var(--fc);fill:#3A5BD9'}, fmt(o.auc.lgbm, 3));
    return {gg, ic, cal, log, lgb, val}; });
  const legA = svg(gA, 'g'); let lx = AX0;
  svg(legA, 'circle', {cx: lx + 8, cy: LY - 6, r: 8, fill: '#8A939C'}); svg(legA, 'text', {class: 'rot-s', x: lx + 24, y: LY}, 'só calendário'); lx += 196;
  svg(legA, 'circle', {cx: lx + 8, cy: LY - 6, r: 7, fill: COR.papel, stroke: COR.tinta, 'stroke-width': 3}); svg(legA, 'text', {class: 'rot-s', x: lx + 24, y: LY}, 'logística'); lx += 152;
  svg(legA, 'circle', {cx: lx + 8, cy: LY - 6, r: 10, fill: COR.azul}); svg(legA, 'text', {class: 'rot-s', x: lx + 24, y: LY}, 'LightGBM');
  function quadro(t, c) {
    const [, t2, t3] = c.ini;
    eixo.style.opacity = seg(t, 200, 500); leg.style.opacity = seg(t, 4600, 500);
    ['A', 'B', 'C'].forEach((d, f) => {
      const L = linhas[d], t0 = 500 + f * 1350;
      L.rot.style.opacity = seg(t, t0, 300);
      L.blocos.forEach((b, i) => b.setAttribute('width', Math.max(0, (PXM - 4) * seg(t, t0 + i * 110, 260))));
      const tm = t0 + L.blocos.length * 110 + 120;
      L.muro.style.strokeDashoffset = 1 - seg(t, tm, 300, E.io);
      L.teste.setAttribute('width', Math.max(0, (2 * PXM - 6) * seg(t, tm + 300, 520, E.io)));
    });
    gf.style.opacity = seg(t, t2 + 200, 600);
    const p3 = t - t3; gA.style.opacity = seg(p3, 100, 400);
    pts.forEach((q, i) => { const o = seg(p3, 400 + i * 300, 500); q.gg.style.opacity = o; q.lgb.setAttribute('r', 10 * E.back(clamp((p3 - 400 - i * 300) / 500))); });
    [refL, tL].forEach(e => e.style.opacity = seg(p3, 1600, 500)); [refC, tC].forEach(e => e.style.opacity = seg(p3, 1900, 500));
    legA.style.opacity = seg(p3, 2200, 500);
  }
  return {quadro};
})();
