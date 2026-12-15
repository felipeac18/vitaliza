/* Anexo F (era o slide 2) — vetor puro. Quadrante Valor × Risco com os 11 segmentos reais e, ao lado, o experimento contado em gente:
   100 anuais ativos e 100 anuais parados recebem a mesma onda de mensagem; num grupo voltam 4, no outro saem mais 22. */
CENAS.anF = (() => {
  const g = $('#g2');
  const X0 = 150, X1 = 1066, Y0 = 440, Y1 = 884, LX = [.68, 2.0], VY = [9, 29.5], lg = Math.log;
  const X = l => X0 + (lg(l) - lg(LX[0])) / (lg(LX[1]) - lg(LX[0])) * (X1 - X0), Y = v => Y1 - (lg(v) - lg(VY[0])) / (lg(VY[1]) - lg(VY[0])) * (Y1 - Y0);
  const INK = '#0D1B2A', MUT = '#4A5A68', LIN = '#C5CEC9';
  // quadrantes (palavras grandes e fracas: o chão do gráfico)
  const xm = X(1), ym = Y(D.vpp_cart);
  const fundo = svg(g, 'g');
  const q = [['Priorizar', X1 - 10, Y0 + 196, 'end'], ['Manter', X0 + 16, Y1 - 10, 'start'], ['Proteger', X0 + 12, Y0 + 46, 'start'], ['Monitorar', X1 - 10, Y1 - 14, 'end']]
    .map(a => svg(fundo, 'text', {class: 'quad-t', x: a[1], y: a[2], 'text-anchor': a[3]}, a[0]));
  svg(fundo, 'rect', {x: xm, y: Y0, width: X1 - xm, height: ym - Y0, fill: '#00C389', opacity: .05});
  const eixos = svg(g, 'g');
  const lv = svg(eixos, 'path', {d: `M${xm} ${Y1}V${Y0}`, stroke: INK, 'stroke-width': 1.5, pathLength: 1, 'stroke-dasharray': 1, fill: 'none'});
  const lh = svg(eixos, 'path', {d: `M${X0} ${ym}H${X1}`, stroke: INK, 'stroke-width': 1.5, pathLength: 1, 'stroke-dasharray': 1, fill: 'none'});
  const base = svg(eixos, 'path', {d: `M${X0} ${Y0}V${Y1}H${X1}`, stroke: LIN, 'stroke-width': 1.5, fill: 'none'});
  const rot = svg(g, 'g');
  [.7, .8, 1, 1.2, 1.4, 1.6, 2].forEach(l => { svg(rot, 'path', {d: `M${X(l)} ${Y1}v7`, stroke: LIN, 'stroke-width': 1.5}); svg(rot, 'text', {class: 'tick', x: X(l), y: Y1 + 30, 'text-anchor': 'middle'}, fmt(l, 1) + '×'); });
  [10, 15, 20, 25].forEach(v => { svg(rot, 'path', {d: `M${X0} ${Y(v)}h-7`, stroke: LIN, 'stroke-width': 1.5}); svg(rot, 'text', {class: 'tick', x: X0 - 14, y: Y(v) + 5, 'text-anchor': 'end'}, v); });
  svg(rot, 'text', {class: 'eixo-t', x: X1, y: Y0 - 32, 'text-anchor': 'end'}, 'lift de risco (log) →');
  svg(rot, 'text', {class: 'eixo-t', x: X0 - 54, y: Y0 - 32}, '↑ R$ em risco por pessoa');
  svg(rot, 'text', {class: 'rot-s', x: xm + 10, y: Y0 + 22}, 'risco médio = 1,0×');
  svg(rot, 'text', {class: 'rot-s', x: X1 - 6, y: ym + 24, 'text-anchor': 'end'}, `média da carteira · R$ ${fmt(D.vpp_cart, 2)}`);
  // tendência (o "por pessoa acompanha o risco")
  const tend = svg(g, 'path', {d: `M${X(.74)} ${Y(10.75)}L${X(1.95)} ${Y(28.3)}`, stroke: INK, 'stroke-width': 1.5, 'stroke-dasharray': '2 7', 'stroke-linecap': 'round', fill: 'none', opacity: .55});
  const tendT = svg(g, 'text', {class: 'rot-s', x: X(1.36) + 16, y: Y(19.6) + 28}, `ρ = ${fmt(D.k.spearman, 2)}`);
  // rótulos diretos, posição afinada à mão: [x, y, âncora, ponto do fio no rótulo]
  const POS = {corrida_prova: [-22, -28, 'end'], perdendo: [-64, -26, 'end'], pedal: [30, -26, 'start'], corrida_longa: [26, 14, 'start'], corrida_10k: [44, 56, 'start'],
    caminhada: [-74, -34, 'end'], corrida_5k: [-34, -30, 'end'], estudio: [44, -50, 'start', -10, 15], forca: [34, 16, 'start'], companhia: [150, 62, 'start'], pausa: [30, 8, 'start']};
  const segs = D.segs.slice().sort((a, b) => a.lift - b.lift).map((s, k) => {
    const cx = X(s.lift), cy = Y(s.vpp), r = .55 * Math.sqrt(s.n), pausa = s.quad === 'Não acordar', pri = s.quad === 'Priorizar', dest = s.id === 'perdendo';
    const grp = svg(g, 'g');
    const c = svg(grp, 'circle', {cx, cy, r, fill: pausa ? 'none' : pri ? '#00C389' : '#8A939C', 'fill-opacity': pausa ? 0 : pri ? .32 : .26,
      stroke: pausa ? '#FF5A47' : pri ? '#007653' : '#4A5A68', 'stroke-width': pausa ? 6 : 2, 'stroke-dasharray': s.validar ? '5 5' : 'none', style: 'mix-blend-mode:multiply'});
    const [dx, dy, anc, fx, fy] = POS[s.id], lx = cx + dx, ly = cy + dy;
    const tx = fx != null ? lx + fx : anc === 'end' ? lx + 10 : lx - 10, ty = fy != null ? ly + fy : ly - 7, ang = Math.atan2(ty - cy, tx - cx), rr = s.id === 'companhia' ? r : r + 3;
    const fio = svg(grp, 'path', {d: `M${cx + Math.cos(ang) * rr} ${cy + Math.sin(ang) * rr}L${tx} ${ty}`, stroke: INK, 'stroke-width': 1.2, fill: 'none', pathLength: 1, 'stroke-dasharray': 1});
    const tg = svg(grp, 'g'); let marca = null;
    if (dest) marca = svg(tg, 'rect', {x: lx - 282, y: ly - 26, width: 0, height: 35, rx: 6, fill: '#FFC83D'});
    const tx1 = svg(tg, 'text', {class: 'rot', x: lx, y: ly, 'text-anchor': anc, style: dest ? 'font-weight:800;font-size:24px;stroke:none' : pausa ? 'fill:#C43B15' : ''});
    svg(tx1, 'tspan', {}, s.nome + (dest ? ` · ${fmt(s.lift, 2)}×` : pausa ? ' · não acordar' : ''));
    const extra = dest ? `${fmt(s.n)} · a validar` : s.id === 'corrida_prova' ? `${fmt(s.n)} · ${fmt(s.lift, 2)}× · a validar` : ['estudio', 'corrida_10k', 'caminhada'].includes(s.id) ? `${fmt(s.n)} · ${fmt(s.lift, 2)}× · R$ ${fmt(s.vr / 1000, 1)} mil` : `${fmt(s.n)} · ${fmt(s.lift, 2)}×`;
    svg(tg, 'text', {class: 'rot-s', x: lx, y: ly + 22, 'text-anchor': anc}, extra);
    return {s, c, fio, tg, r, cx, cy, k, grp, marca};
  });
  const pulso = svg(g, 'circle', {fill: 'none', stroke: '#FF5A47', 'stroke-width': 3});
  const pausa = segs.find(z => z.s.id === 'pausa');
  // recorte (knockout): as linhas de referência, a tendência e as guias se interrompem atrás de qualquer rótulo (4 px de folga).
  // Feito uma vez, com as fontes carregadas: nenhuma linha cruza texto.
  let recortado = false;
  function recorta() {
    const cx = [...segs.map(z => [...z.tg.querySelectorAll('text')]).flat(), tendT, ...[...rot.querySelectorAll('text')]].map(e => { const b = e.getBBox(); return {e, x0: b.x - 4, y0: b.y - 3, x1: b.x + b.width + 4, y1: b.y + b.height + 3}; });
    const corta = (x1, y1, x2, y2, fora) => {   // intervalos de u ∈ [0,1] em que o segmento passa por alguma caixa
      let livres = [[0, 1]];
      for (const b of cx) { if (fora && fora.includes(b.e)) continue;
        let u0 = 0, u1 = 1; const dx = x2 - x1, dy = y2 - y1;
        for (const [p, q] of [[-dx, x1 - b.x0], [dx, b.x1 - x1], [-dy, y1 - b.y0], [dy, b.y1 - y1]]) { if (p === 0) { if (q < 0) { u0 = 1; u1 = 0; } continue; } const r = q / p; if (p < 0) u0 = Math.max(u0, r); else u1 = Math.min(u1, r); }
        if (u0 >= u1) continue;
        livres = livres.flatMap(([a, c]) => (u1 <= a || u0 >= c) ? [[a, c]] : [[a, Math.max(a, u0)], [Math.min(c, u1), c]].filter(([m, n]) => n - m > .002)); }
      return livres.map(([a, c]) => `M${(x1 + (x2 - x1) * a).toFixed(1)} ${(y1 + (y2 - y1) * a).toFixed(1)}L${(x1 + (x2 - x1) * c).toFixed(1)} ${(y1 + (y2 - y1) * c).toFixed(1)}`).join('');
    };
    lv.setAttribute('d', corta(xm, Y1, xm, Y0)); lh.setAttribute('d', corta(X0, ym, X1, ym));
    tend.setAttribute('d', corta(X(.74), Y(10.75), X(1.95), Y(28.3), [tendT]));
    for (const z of segs) { const d = z.fio.getAttribute('d').match(/[-\d.]+/g).map(Number), proprios = [...z.tg.querySelectorAll('text')]; z.fio.setAttribute('d', corta(d[0], d[1], d[2], d[3], proprios)); }
    for (const z of segs) if (z.marca) { const b = z.marca.nextSibling.getBBox(); z.marca.setAttribute('x', b.x - 8); z.marca.setAttribute('y', b.y - 2); z.marca.setAttribute('height', b.height + 4); z.marcaW = b.width + 16; }
    recortado = true;
  }

  // ---- isótipos: 2 painéis × 100 figuras
  const iso = svg(g, 'g');
  const COLS = 20, DXI = 31, DYI = 24, GX = 1196, CINZA = [181, 191, 186], CORAL = [255, 90, 71], VERDE = [0, 179, 126];
  function painel(topo, antes, depois) {
    const figs = [];
    for (let j = 0; j < 100; j++) {
      const col = COLS - 1 - Math.floor(j / 5), lin = j % 5;       // j = 0 é o canto direito: quem sai fica junto, a fatia se lê como área
      const e = svg(iso, 'g'); svg(e, 'circle', {cx: 0, cy: -8.6, r: 4.6}); svg(e, 'path', {d: 'M-6.6 9.6V1.6A6.6 6.6 0 0 1 6.6 1.6V9.6Q6.6 11 5.2 11H-5.2Q-6.6 11-6.6 9.6Z'});
      figs.push({e, x: GX + col * DXI, y: topo + lin * DYI, col, lin, j});
    }
    return {figs, antes, depois, topo};
  }
  const pa = painel(482, Math.round(D.k.ativo[0]), Math.round(D.k.ativo[1])), pb = painel(734, Math.round(D.k.parado[0]), Math.round(D.k.parado[1]));
  const onda = svg(g, 'g'); const ondaL = svg(onda, 'path', {stroke: INK, 'stroke-width': 2, fill: 'none'});
  const ondaR = $('#ondaR');
  const mix = (a, b, w) => `rgb(${Math.round(lerp(a[0], b[0], w))},${Math.round(lerp(a[1], b[1], w))},${Math.round(lerp(a[2], b[2], w))})`;
  const T_ON = 7300, D_ON = 1300;

  function quadro(t) {
    if (!recortado && document.fonts.status === 'loaded') recorta();
    // gráfico
    fundo.style.opacity = seg(t, 900, 900); rot.style.opacity = seg(t, 900, 700); base.style.opacity = seg(t, 700, 600);
    lv.style.strokeDashoffset = 1 - seg(t, 1000, 900, E.io); lh.style.strokeDashoffset = 1 - seg(t, 1150, 900, E.io);
    for (const z of segs) {
      const t0 = 1500 + z.k * 150, p = E.back(clamp((t - t0) / 650));
      z.c.setAttribute('r', Math.max(0, z.r * p)); z.fio.style.strokeDashoffset = 1 - seg(t, t0 + 350, 450, E.io);
      z.tg.style.opacity = seg(t, t0 + 500, 500); z.tg.style.transform = `translateY(${(1 - seg(t, t0 + 500, 600, E.out5)) * 10}px)`;
      if (z.marca) { const w = seg(t, 3900, 700, E.io); z.marca.setAttribute('width', (z.marcaW || 290) * w); }
    }
    const pt = seg(t, 3300, 900, E.io); tend.style.strokeDasharray = `${pt * 1200} 1200`; tend.style.opacity = t > 3300 ? .55 : 0; tendT.style.opacity = seg(t, 4000, 600) * .9;
    tend.setAttribute('stroke-dasharray', '2 7'); tend.style.strokeDasharray = ''; tend.style.clipPath = `inset(0 ${(1 - pt) * 100}% 0 0)`;
    // "não acordar": o anel de Em pausa pulsa quando o veredito entra
    const pp = clamp((t - 11000) / 1400); pulso.setAttribute('cx', pausa.cx); pulso.setAttribute('cy', pausa.cy); pulso.setAttribute('r', pausa.r + 4 + E.out(pp) * 30); pulso.style.opacity = t > 11000 ? (1 - pp) * .9 : 0;
    // isótipos
    const xo = GX - 26 + E.io(clamp((t - T_ON) / D_ON)) * (COLS * DXI + 30), vis = t > T_ON - 400 && t < T_ON + D_ON + 500;
    ondaL.setAttribute("d", `M${xo} 404V414M${xo} 470V606M${xo} 724V848`); onda.style.opacity = vis ? seg(t, T_ON - 400, 300) * (1 - seg(t, T_ON + D_ON, 400)) : 0;
    ondaR.style.left = (xo + 12) + 'px'; ondaR.style.top = '380px'; ondaR.style.opacity = onda.style.opacity;
    for (const [P, alvo] of [[pa, VERDE], [pb, CORAL]]) {
      for (const f of P.figs) {
        const ent = E.back(clamp((t - 5700 - (COLS - 1 - f.col) * 28 - f.lin * 18) / 420));
        const sai0 = f.j < P.antes ? seg(t, 6500 + f.j * 40, 500, E.io) : 0;          // sem contato: estes saem
        const tw = T_ON + D_ON * clamp((f.x - GX + 26) / (COLS * DXI + 30));          // instante em que a onda toca a figura
        const toque = clamp((t - tw) / 520), pulo = Math.sin(Math.PI * clamp((t - tw + 90) / 300)) * 4;
        let dx = sai0 * 16, cor;
        if (P === pa) { const volta = f.j >= P.depois && f.j < P.antes ? E.io(toque) : 0; dx = (sai0 - volta) * 16;
          cor = f.j < P.antes ? (volta > 0 ? mix(CORAL, VERDE, volta) : mix(CINZA, CORAL, sai0)) : mix(CINZA, CINZA, 0); }
        else { const novo = f.j >= P.antes && f.j < P.depois ? E.io(toque) : 0; dx = (sai0 + novo) * 16; cor = mix(CINZA, CORAL, Math.max(sai0, novo)); }
        f.e.setAttribute('transform', `translate(${(f.x + dx).toFixed(1)} ${(f.y - pulo).toFixed(1)}) scale(${ent.toFixed(3)})`); f.e.setAttribute('fill', cor);
      }
    }
  }
  return {quadro};
})();
