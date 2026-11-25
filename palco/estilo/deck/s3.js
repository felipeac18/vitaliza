/* Slide 3 — as duas apostas contadas em gente, com a mesma régua: A só enxerga a porta do site (1 em 3 saídas); B chega antes do aviso a quase toda a base. Depois, o valor de cada uma na mesma escala. */
CENAS.s3 = (() => {
  const g = $('#g3'), k = D.k, GX = 110, PX = 37.6, PY = 34;
  const raia = (y, nOn, ordem) => { const fs = []; for (let j = 0; j < 100; j++) { const col = Math.floor(j / 4), lin = j % 4, e = figSvg(g, 1.12); fs.push({e, x: GX + col * PX, y: y + lin * PY, on: j < nOn, j}); } return fs; };
  const nA = Math.round(k.site * 100), nB = Math.round(k.cob_pct * 100), A = raia(434, nA), B = raia(710, nB);
  const chave = (x0, x1, y, cor = '#007653') => svg(g, 'path', {d: `M${x0} ${y + 10}V${y}H${x1}V${y + 10}`, fill: 'none', stroke: cor, 'stroke-width': 2.5, pathLength: 1, 'stroke-dasharray': 1});
  const cA = chave(GX - 12, GX + Math.ceil(nA / 4) * PX - 22, 412, '#0D1B2A'), cB = chave(GX - 12, GX + Math.ceil(nB / 4) * PX - 22, 688);
  // valor por ciclo, mesma escala; a grade só aparece na faixa das barras
  const BX = 1150, BW = 600, MAX = 70000, bx = v => BX + v / MAX * BW, gb = svg(g, 'g');
  const pat = svg(svg(g, 'defs'), 'pattern', {id: 'hach', width: 8, height: 8, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)'}); svg(pat, 'rect', {width: 4, height: 8, fill: '#8A939C'});
  [0, 20000, 40000, 60000].forEach(v => { svg(gb, 'path', {d: `M${bx(v)} 464V498M${bx(v)} 536V578`, stroke: '#DCE3DF', 'stroke-width': 1}); svg(gb, 'text', {class: 'tick', x: bx(v), y: 606, 'text-anchor': 'middle'}, fmt(v / 1000)); });
  const rA = svg(g, 'rect', {x: bx(k.a_lo), y: 466, width: 0, height: 30, fill: 'url(#hach)', stroke: '#4A5A68', 'stroke-width': 1.5});
  const rB = svg(g, 'rect', {x: bx(0), y: 538, width: 0, height: 38, fill: '#00C389'});
  const wB = svg(g, 'path', {d: `M${bx(k.b_lo)} 557H${bx(k.b_hi)}M${bx(k.b_lo)} 545V569M${bx(k.b_hi)} 545V569`, stroke: '#0D1B2A', 'stroke-width': 2.5, fill: 'none', pathLength: 1, 'stroke-dasharray': 1});
    function quadro(t, c) {
    const [, t2, t3] = c.ini;
    for (const [fs, t0, alvo] of [[A, 600, TI], [B, t2 + 400, VD]]) for (const f of fs) {
      const ent = E.back(clamp((t - t0 - Math.floor(f.j / 4) * 26 - (f.j % 4) * 14) / 400)), w = f.on ? seg(t, t0 + 1300 + f.j * 12, 500) : 0;
      f.e.setAttribute('transform', `translate(${f.x} ${f.y}) scale(${ent.toFixed(3)})`); f.e.setAttribute('fill', mixRgb(CZ, alvo, w));   // A = alcance (tinta); verde só para quem recebe o desafio (B)
    }
    cA.style.strokeDashoffset = 1 - seg(t, 1700, 700, E.io); cB.style.strokeDashoffset = 1 - seg(t, t2 + 1500, 900, E.io);
    const p3 = t - t3; gb.style.opacity = seg(p3, 300, 500);
    rA.setAttribute('width', Math.max(0, (bx(k.a_hi) - bx(k.a_lo)) * seg(p3, 600, 700, E.out5)));
    rB.setAttribute('width', Math.max(0, (bx(k.b) - bx(0)) * seg(p3, 1200, 900, E.out5)));
    wB.style.strokeDashoffset = 1 - seg(p3, 2000, 700, E.io);
  }
  return {quadro};
})();
