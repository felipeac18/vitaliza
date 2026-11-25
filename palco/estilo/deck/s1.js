/* Slide 1 — o churn contado em gente e, depois, as mesmas saídas passando por duas portas: o site (a tela de cancelar vê) e a loja (só avisa depois). */
const figSvg = (pai, sc = 1) => { const e = svg(pai, 'g'); svg(e, 'circle', {cx: 0, cy: -8.6 * sc, r: 4.6 * sc}); const b = 6.6 * sc;
  svg(e, 'path', {d: `M${-b} ${9.6 * sc}V${1.6 * sc}A${b} ${b} 0 0 1 ${b} ${1.6 * sc}V${9.6 * sc}Q${b} ${11 * sc} ${5.2 * sc} ${11 * sc}H${-5.2 * sc}Q${-b} ${11 * sc} ${-b} ${9.6 * sc}Z`}); return e; };
const mixRgb = (a, b, w) => `rgb(${Math.round(lerp(a[0], b[0], w))},${Math.round(lerp(a[1], b[1], w))},${Math.round(lerp(a[2], b[2], w))})`;
const CZ = [181, 191, 186], CR = [255, 90, 71], VD = [0, 163, 115], TI = [13, 27, 42];
CENAS.s1 = (() => {
  const g = $('#g1'), k = D.k, GX = 120, GY = 446, PX = 56, PY = 50;
  // 100 pagantes (10 × 10); os que saem ficam juntos, na coluna da direita
  const nSai = k.churn26 * 100, cheio = Math.floor(nSai), resto = nSai - cheio;
  const defs = svg(g, 'defs'), cp = svg(defs, 'clipPath', {id: 'meia'}); svg(cp, 'rect', {x: -18, y: 21 - 47 * resto, width: 36, height: 50});
  const base = [], sair = svg(g, 'g');
  for (let j = 0; j < 100; j++) { const col = 9 - Math.floor(j / 10), lin = j % 10, e = figSvg(g, 1.9); base.push({e, x: GX + col * PX, y: GY + lin * PY, j}); }
  const meia = figSvg(sair, 1.9); meia.setAttribute('clip-path', 'url(#meia)'); meia.setAttribute('fill', '#FF5A47');
  // 100 saídas → duas portas
  const nSite = Math.round(k.site * 100), saidas = [], PXs = 34, PYs = 36;
  for (let j = 0; j < 100; j++) { const site = j < nSite, q = site ? j : j - nSite, cols = 12, e = figSvg(g, 1.15);
    saidas.push({e, site, x0: GX + (j % 10) * PXs + 40, y0: GY + Math.floor(j / 10) * PYs + 20, x: GX + (q % cols) * PXs, y: (site ? 452 : 692) + Math.floor(q / cols) * PYs, j}); }
  const porta = (y, h, cor) => svg(g, 'path', {d: `M${GX - 24} ${y}H${GX + 12 * PXs - 8}V${y + h}H${GX - 24}`, fill: 'none', stroke: cor, 'stroke-width': 3, pathLength: 1, 'stroke-dasharray': 1, 'stroke-linejoin': 'round'});
  const pS = porta(428, 128, '#0D1B2A'), pL = porta(668, 236, '#0D1B2A');
  // linha do churn mensal
  const LX = 1180, LW = 600, LY0 = 572, LH = 176, ch = D.churn, vx = i => LX + i / (ch.length - 1) * LW, vy = v => LY0 + LH - (v - .045) / .04 * LH;
  const gl = svg(g, 'g');
  [.05, .06, .07, .08].forEach(v => { svg(gl, 'path', {d: `M${LX} ${vy(v)}H${LX + LW}`, stroke: '#DCE3DF', 'stroke-width': 1}); svg(gl, 'text', {class: 'tick', x: LX + LW + 8, y: vy(v) + 6}, fmt(v * 100) + '%'); });
  const n25 = ch.filter(c => c[0].startsWith('2025')).length;
  const m25 = svg(gl, 'path', {d: `M${vx(0)} ${vy(k.churn25)}H${vx(n25 - 1)}`, stroke: '#8A939C', 'stroke-width': 3}), m26 = svg(gl, 'path', {d: `M${vx(n25)} ${vy(k.churn26)}H${vx(ch.length - 1)}`, stroke: '#FF5A47', 'stroke-width': 3});
  svg(gl, 'text', {class: 'rot-s', x: vx(0), y: vy(k.churn25) - 34}, `média de 2025 · ${fmt(k.churn25 * 100, 1)}%`);
  svg(gl, 'text', {class: 'rot-s', x: vx(n25) + 4, y: vy(k.churn26) + 60, style: 'fill:#C43B15'}, `média de 2026 · ${fmt(k.churn26 * 100, 1)}%`);
  const linha = svg(gl, 'path', {d: ch.map((c, i) => (i ? 'L' : 'M') + vx(i).toFixed(1) + ' ' + vy(c[1]).toFixed(1)).join(''), fill: 'none', stroke: '#0D1B2A', 'stroke-width': 3, 'stroke-linejoin': 'round', pathLength: 1, 'stroke-dasharray': 1});
  const ip = ch.findIndex(c => c[1] === Math.max(...ch.map(x => x[1]))), pico = svg(gl, 'circle', {cx: vx(ip), cy: vy(ch[ip][1]), r: 7, fill: '#FF5A47', stroke: '#F5F8F6', 'stroke-width': 3});
  const picoT = svg(gl, 'text', {class: 'rot', x: vx(ip) - 14, y: vy(ch[ip][1]) - 12, 'text-anchor': 'end'}, `pico em abr/26 · ${fmt(k.churn_pico * 100, 1)}%`);
  svg(gl, 'text', {class: 'tick', x: LX, y: LY0 + LH + 30}, 'jan/25'); svg(gl, 'text', {class: 'tick', x: LX + LW, y: LY0 + LH + 30, 'text-anchor': 'end'}, 'set/26');
  function quadro(t, c) {
    const [t1, t2] = c.ini, p2 = t - t2;
    const some = seg(p2, 0, 600, E.io);
    for (const f of base) {
      const ent = E.back(clamp((t - 1200 - (9 - Math.floor(f.j / 10)) * 40 - (f.j % 10) * 22) / 420)), sai = f.j < cheio ? seg(t, 2500 + f.j * 90, 600, E.io) : 0;
      f.e.setAttribute('transform', `translate(${f.x + sai * 18} ${f.y}) scale(${(ent * (1 - some)).toFixed(3)})`); f.e.setAttribute('fill', mixRgb(CZ, CR, sai));
    }
    const fm = base[cheio], sm = seg(t, 2500 + cheio * 90, 600, E.io);
    meia.setAttribute('transform', `translate(${fm.x} ${fm.y}) scale(${(1 - some).toFixed(3)})`); meia.style.opacity = sm; fm.e.setAttribute('transform', `translate(${fm.x} ${fm.y}) scale(${(E.back(clamp((t - 1200) / 420)) * (1 - some)).toFixed(3)})`);   // a 7ª fica no lugar, pintada só na fração que sai
    for (const f of saidas) {
      const ent = E.back(clamp((p2 - 300 - f.j * 9) / 420)), vai = E.io(clamp((p2 - 1500 - (f.site ? 0 : 300) - (f.j % 33) * 14) / 900));
      f.e.setAttribute('transform', `translate(${lerp(f.x0, f.x, vai).toFixed(1)} ${lerp(f.y0, f.y, vai).toFixed(1)}) scale(${ent.toFixed(3)})`); f.e.setAttribute('fill', mixRgb(CR, CR, 0));   // as duas portas são saídas: coral nas duas
    }
    pS.style.strokeDashoffset = 1 - seg(p2, 1200, 800, E.io); pL.style.strokeDashoffset = 1 - seg(p2, 1400, 800, E.io);
    gl.style.opacity = seg(t, 1900, 600); linha.style.strokeDashoffset = 1 - seg(t, 2000, 1600, E.io);
    pico.style.opacity = picoT.style.opacity = seg(t, 3400, 400); m25.style.opacity = seg(t, 2400, 400); m26.style.opacity = seg(t, 3000, 400);
  }
  return {quadro};
})();
