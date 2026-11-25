/* Slide 6 — tornado com as premissas reais (cor = veredito de cada ponta) e a persistência φ contada em gente: de cada 100 saídas evitadas, quantas ficam 12 meses. */
CENAS.s6 = (() => {
  const g = $('#g6'), k = D.k, T = D.tornado.slice(0, 9), X0 = 470, W = 470, MAXV = 62000, sx = v => X0 + v / MAXV * W, Y0 = 444, RH = 40;
  const COR = {segue: '#00C389', encolhe: '#FFC83D', para: '#FF5A47'}, usados = new Set(); T.forEach(r => { usados.add(r.vlo); usados.add(r.vhi); });
  $('#leg6').innerHTML = ['segue', 'encolhe', 'para'].filter(v => usados.has(v)).map(v => `<i style="display:inline-block;width:14px;height:14px;background:${COR[v]};margin:0 6px 0 16px;vertical-align:-1px"></i>${v}`).join('');
  const guias = svg(g, 'g');
  [[0, 'zero'], [k.base_ciclo * .5, '50% do base'], [k.base_ciclo, `base R$ ${fmt(k.base_ciclo / 1000, 1)} mil`]].forEach(([v, t], i) => { svg(guias, 'path', {d: `M${sx(v)} ${Y0 - 8}V${Y0 + T.length * RH}`, stroke: i === 2 ? '#0D1B2A' : '#C5CEC9', 'stroke-width': i === 2 ? 1.5 : 1, 'stroke-dasharray': i === 1 ? '3 5' : 'none'});
    svg(guias, 'text', {class: 'tick', x: sx(v), y: Y0 - 16, 'text-anchor': i === 2 ? 'start' : 'middle'}, t); });
  const R = T.map((r, i) => { const y = Y0 + i * RH, gg = svg(g, 'g');
    svg(gg, 'text', {class: 'rot', x: X0 - 16, y: y + 27, 'text-anchor': 'end', style: 'font-weight:' + (i === 0 ? 800 : 400)}, r.p.replace(' (IC95%)', '').replace(' [H]', ''));
    const a = svg(gg, 'rect', {y: y + 8, height: RH - 16, fill: COR[r.vlo]}), b = svg(gg, 'rect', {x: sx(k.base_ciclo), y: y + 8, height: RH - 16, fill: COR[r.vhi]});
    const fimV = /φ do mensal|Fadiga/.test(r.p), lo = Math.min(r.lo, r.hi), hi = Math.max(r.lo, r.hi);   // R$ mil nas pontas das premissas que mais pesam
    const vlo = fimV ? svg(gg, 'text', {class: 'tick', x: sx(k.base_ciclo) - 8, y: y + 26, 'text-anchor': 'end', style: 'fill:#0D1B2A'}, fmt(lo / 1000, 1)) : null, vhi = fimV ? svg(gg, 'text', {class: 'tick', x: sx(hi) - 8, y: y + 26, 'text-anchor': 'end', style: 'fill:#0D1B2A'}, fmt(hi / 1000, 1)) : null;
    return {gg, a, b, lo, hi, vlo, vhi}; });
  const eixo6 = svg(g, 'g'), YE = Y0 + T.length * RH + 24; [0, 20000, 40000, 60000].forEach(v => svg(eixo6, 'text', {class: 'tick', x: sx(v), y: YE, 'text-anchor': 'middle'}, v ? `R$ ${fmt(v / 1000)} mil` : '0'));
  const marc = svg(g, 'path', {stroke: '#0D1B2A', 'stroke-width': 3, 'stroke-linecap': 'round'}), bol = svg(g, 'circle', {r: 9, fill: '#F5F8F6', stroke: '#0D1B2A', 'stroke-width': 4});
  // 100 saídas evitadas; φ × 100 ficam
  const figs = []; for (let j = 0; j < 100; j++) figs.push({e: figSvg(g, .92), x: 110 + (j % 50) * 16.9, y: 918 + Math.floor(j / 50) * 30, j});
  const ePhi = $('[data-phi]'), eN = $('[data-n6]'), eL = $('[data-l6]'), hi = D.tornado[0].hi;
  const lucro = f => f <= .5 ? lerp(k.phi025, k.base_ciclo, (f - .25) / .25) : lerp(k.base_ciclo, hi, (f - .5) / .5);
  function quadro(t, c) {
    const [, t2] = c.ini;
    guias.style.opacity = eixo6.style.opacity = seg(t, 900, 500);
    R.forEach((r, i) => { const p = seg(t, 1300 + i * 170, 700, E.out5), xb = sx(k.base_ciclo); r.gg.style.opacity = seg(t, 1200 + i * 170, 300);
      const wl = (xb - sx(r.lo)) * p, wh = (sx(r.hi) - xb) * p; r.a.setAttribute('x', xb - wl); r.a.setAttribute('width', Math.max(0, wl)); r.b.setAttribute('width', Math.max(0, wh)); if (r.vlo) r.vlo.style.opacity = r.vhi.style.opacity = seg(t, 1900 + i * 170, 400); });
    const p2 = t - t2, f = p2 < 1900 ? lerp(1, .25, E.io(clamp((p2 - 300) / 1600))) : lerp(.25, .5, E.out5(clamp((p2 - 2200) / 1200)));
    const on = seg(p2, 100, 400), xm = sx(lucro(f)); marc.setAttribute('d', `M${xm} ${Y0 + 2}V${Y0 + RH - 2}`); bol.setAttribute('cx', xm); bol.setAttribute('cy', Y0 + RH / 2); marc.style.opacity = bol.style.opacity = on;
    ePhi.textContent = fmt(f, 2); eN.textContent = fmt(Math.round(f * 100)); eL.textContent = `R$ ${fmt(lucro(f) / 1000, 1)} mil`;
    for (const q of figs) { const ent = E.back(clamp((p2 - 200 - q.j * 8) / 380)); q.e.setAttribute('transform', `translate(${q.x} ${q.y}) scale(${ent.toFixed(3)})`); q.e.setAttribute('fill', q.j < Math.round(f * 100) ? 'rgb(0,163,115)' : 'rgb(181,191,186)'); }
  }
  return {quadro};
})();
