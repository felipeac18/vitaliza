/* calibracao.js · vídeo 2.5. O espectador entende: "uma nota 0,30 calibrada quer dizer 30 em 100; o Brier mede o erro; Platt ajusta o
   nível sem trocar a ordem; ajustada num mês e usada no seguinte, a régua se afasta da diagonal (a base mudou): o modelo é foto, não
   filme, e tem gatilho para refazer".
   Mapeamento: 100 pessoinhas = 100 clientes com a mesma nota; coral = saem · gráfico: x = nota prevista, y = saída observada (teste
   01/08, ponderado), 1 ponto = 1 faixa de 10%; diagonal = calibração perfeita · haste = erro da faixa; medidor = Brier · deslizar
   junto = Platt (só o nível) · afastar = viés ao transferir A→B→C (p.p. dos resultados) · linha horizontal = taxa-base do mês ·
   moldura datada = o modelo congelado; fantasma = a base que continua andando; gatilho = limiar de viés. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenas.calibracao = function (ctx) {
    const I = ctx.P.icones, Pt = ctx.P.teste, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, rgb = VTZ.rgb, d = ctx.dados.teste;
    const passos = VTZ.mkPassos([['faixas', 2800], ['diagonal.1', 2600], ['diagonal.2', 2600], ['diagonal.3', 2400], ['platt.1', 2600], ['platt.2', 3000],
      ['deriva.1', 2600], ['deriva.2', 2600], ['deriva.3', 2400], ['deriva.4', 3200], ['deriva.5', 2800], ['deriva.6', 2400]]), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim;
    const N = { bL: VTZ.num('validacao.agregado.lgbm.brier', 0.122), bG: VTZ.num('validacao.agregado.logistica.brier', 0.124), bC: VTZ.num('validacao.agregado.calendario.brier', 0.127),
      v1: VTZ.num('validacao.calibracao.transferencias.0.vies_pp_platt_k', 1) / 100, v2: VTZ.num('validacao.calibracao.transferencias.1.vies_pp_platt_k', 3.4) / 100,
      tB: VTZ.num('validacao.dobras.B.taxa_base', 0.152), tC: VTZ.num('validacao.dobras.C.taxa_base', 0.116), gat: VTZ.num('validacao.calibracao.gatilho.limiar_vies_pp', 2) / 100, c1: VTZ.num('clientes.lista.0.score', 0.44) };
    // 10 faixas do teste (decis da nota): previsto × observado ponderado
    const idx = [...Array(d.n).keys()].filter((i) => d.score[i] >= 0).sort((a, b) => d.score[a] - d.score[b]), fx = [];
    for (let k = 0; k < 10; k++) { const sl = idx.slice(Math.floor((k * idx.length) / 10), Math.floor(((k + 1) * idx.length) / 10)); let w = 0, ps = 0, ob = 0;
      for (const i of sl) { w += d.peso[i]; ps += d.score[i] * d.peso[i]; ob += d.rotulo[i] * d.peso[i]; } fx.push([ps / w, ob / w]); }
    const vies = fx.reduce((a, [p, o]) => a + (o - p), 0) / 10;
    // gráfico 2D (SVG) no palco
    const D = VTZ.d2(ctx), MAXV = 0.6, GX = (v) => 90 + (v / MAXV) * 600, GY = (v) => 720 - (v / MAXV) * 600, NS = 'http://www.w3.org/2000/svg';
    const sv = D.svg(), el = (tag, at) => D.no(sv, tag, at);
    const eixo = el('g', {}); D.no(eixo, 'path', { d: `M90 120 V720 H690`, stroke: '#A9B8C4', 'stroke-width': 3, fill: 'none' });
    [0, 0.2, 0.4, 0.6].forEach((v) => { const tx = D.no(eixo, 'text', { x: GX(v), y: 760, fill: '#A9B8C4', 'font-size': 26, 'text-anchor': 'middle' }); tx.textContent = VTZ.fmtNum(v, { dec: 1 });
      const ty = D.no(eixo, 'text', { x: 70, y: GY(v) + 9, fill: '#A9B8C4', 'font-size': 26, 'text-anchor': 'end' }); ty.textContent = VTZ.fmtNum(v, { dec: 1 }); });
    const tx1 = D.no(eixo, 'text', { x: 390, y: 806, fill: '#EEF3F1', 'font-size': 30, 'text-anchor': 'middle', 'font-weight': 700 }); tx1.textContent = 'nota prevista';
    const tx2 = D.no(eixo, 'text', { x: 20, y: 96, fill: '#EEF3F1', 'font-size': 30, 'font-weight': 700 }); tx2.textContent = 'saída observada';
    const diag = el('path', { d: `M${GX(0)} ${GY(0)} L${GX(MAXV)} ${GY(MAXV)}`, stroke: '#EEF3F1', 'stroke-width': 3, 'stroke-dasharray': '10 10', fill: 'none' });
    const gat = el('path', { fill: 'rgba(31,214,155,.12)', stroke: 'none' });
    const base = el('line', { x1: GX(0), x2: GX(MAXV), stroke: '#FFD25E', 'stroke-width': 3 });
    const hastes = fx.map(() => el('line', { stroke: '#FF7563', 'stroke-width': 4 })), pts = fx.map(() => el('circle', { r: 13, fill: '#1FD69B', stroke: '#07111C', 'stroke-width': 3 }));
    const fant = fx.map(() => el('circle', { r: 11, fill: 'none', stroke: '#A9B8C4', 'stroke-width': 3, 'stroke-dasharray': '4 4' }));
    const med = [['LightGBM', N.bL, '#1FD69B'], ['logística', N.bG, '#4FB3E0'], ['calendário', N.bC, '#A9B8C4']].map(([nm, v, cor], j) => { const e = D.el(`<small>${nm}</small><div style="height:${(v * 2000).toFixed(0)}px;width:70px;background:${cor};border-radius:8px 8px 0 0;margin-top:8px"></div><b>${VTZ.fmtNum(v, { dec: 3 })}</b>`,
      { left: 790 + j * 140 + 'px', top: '200px', width: '120px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end', height: '520px' }); return e; });
    const molde = D.el('<small style="color:#FFD25E">modelo · foto de 01/06</small>', { left: '760px', top: '180px', width: '420px', height: '360px', border: '4px solid #FFD25E', borderRadius: '14px', padding: '12px' });
    const fil = D.el('<small>a base, que continua andando</small>', { left: '760px', top: '180px', width: '420px', height: '360px', border: '3px dashed #A9B8C4', borderRadius: '14px', padding: '12px', color: '#A9B8C4' });
    const pc = D.el('', { left: '760px', top: '600px', width: '440px' }); pc.innerHTML = [...Array(10).keys()].map((k) => `<i style="display:inline-block;width:40px;height:28px;margin-right:4px;border-radius:4px;background:${k >= 8 ? '#FFD25E' : '#24364A'}"></i>`).join('');
    // pessoinhas: 100 com a mesma nota
    const q30 = AV.sumir(VTZ.Q(I.n), 0, I.n); AV.grade(q30, 0, -36, -40, 8, rgb(C.neutro), 6); const qc = q30.copia(), q44 = q30.copia();
    for (let k = 0; k < 30; k++) qc.c(Math.round(k * 3.3 + 1), rgb(C.pulso)); const n44 = Math.round(N.c1 * 100); for (let k = 0; k < n44; k++) q44.c(Math.round(k * (99 / n44)), rgb(C.pulso));
    VTZ.noMundo(ctx, q30, qc, q44); const pino = S.pino(C.pulso); pino.position.set(-60, 0, 0); pino.scale.setScalar(1.3); g.add(pino);
    const bx3 = [-70, 0, -46, 44, 30, 70], bx2 = [-60, 0, -60, 60, 10, 60], c0 = { alvo: [0, 0, 0], elev: 34, azim: -4, dist: 400, fov: 30 };
    passos.forEach((p) => { p.bx = bx2; p.cam = c0; }); pp.faixas.bx = bx3; pp['platt.2'].bx = bx3;
    return {
      id: 'calibracao', prova: 'O score vira probabilidade, e envelhece.', passos, cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({ icones: q30 }),
      seek(t) {
        Pt.esconder(); const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        const tresD = em('faixas', t) || em('platt.2', t); I.alfa(tresD ? 1 : 0); I.u.uSpread.value = 0.3; vis(pino, em('platt.2', t) ? VTZ.clamp(u(t, 'platt.2') * 3) : 0);
        if (em('faixas', t)) I.par(q30, qc, 1, VTZ.clamp(u(t, 'faixas') * 1.6 - 0.3), 0); if (em('platt.2', t)) I.par(q30, q44, 1, VTZ.clamp(u(t, 'platt.2') * 1.6 - 0.4), 0);
        D.mostra(sv, tresD ? 0 : 1, 0);
        // posição de cada faixa: medida → (Platt) sem viés → transferida A→B (+v1) → B→C (+v2)
        const kp = t >= pp['platt.1'].ini ? u(t, 'platt.1') : 0, k1 = t >= pp['deriva.1'].ini ? u(t, 'deriva.1') : 0, k2 = t >= pp['deriva.2'].ini ? u(t, 'deriva.2') : 0;
        const kd = u(t, 'diagonal.1');
        fx.forEach(([p, o], j) => { const oy = VTZ.lerp(o, p + (o - p) - vies, kp) + (k1 > 0 ? -(N.v1 * k1 + (N.v2 - N.v1) * k2) : 0) * (1 - (t >= pp['deriva.5'].ini ? u(t, 'deriva.5') : 0));
          const a = VTZ.clamp(kd * 12 - j); pts[j].setAttribute('cx', GX(p).toFixed(1)); pts[j].setAttribute('cy', GY(Math.max(0, oy)).toFixed(1)); pts[j].setAttribute('opacity', a.toFixed(2));
          const kh = em('diagonal.2', t) ? u(t, 'diagonal.2') : 0; hastes[j].setAttribute('x1', GX(p)); hastes[j].setAttribute('x2', GX(p)); hastes[j].setAttribute('y1', GY(Math.max(0, oy))); hastes[j].setAttribute('y2', GY(Math.max(0, oy)) + (GY(p) - GY(Math.max(0, oy))) * kh); hastes[j].setAttribute('opacity', kh > 0 ? 1 : 0);
          const kf = em('deriva.1', t) || em('deriva.2', t) ? 1 : 0; fant[j].setAttribute('cx', GX(p)); fant[j].setAttribute('cy', GY(p + (o - p) - vies)); fant[j].setAttribute('opacity', kf * 0.8); });
        diag.setAttribute('opacity', kd); eixo.setAttribute('opacity', VTZ.clamp(kd * 3));
        med.forEach((e, j) => D.mostra(e, em('diagonal.2', t) && j === 0 ? u(t, 'diagonal.2') : em('diagonal.3', t) ? VTZ.clamp(u(t, 'diagonal.3') * 3 - j * 0.5) : 0));
        const kb = em('deriva.3', t) ? u(t, 'deriva.3') : 0, yb = GY(VTZ.lerp(N.tB, N.tC, kb)); base.setAttribute('y1', yb); base.setAttribute('y2', yb); base.setAttribute('opacity', kb > 0 ? 1 : 0);
        // moldura datada × filme; gatilho
        const k4 = ate('deriva.4', 'deriva.5', t) ? 1 : 0, ka = em('deriva.4', t) ? u(t, 'deriva.4') : 1;
        D.mostra(molde, k4); D.mostra(fil, k4 * VTZ.clamp(ka * 2)); fil.style.translate = (k4 ? (em('deriva.5', t) ? (1 - u(t, 'deriva.5')) : 1) * ka * 260 : 0).toFixed(1) + 'px ' + (k4 ? 30 * ka : 0).toFixed(1) + 'px';
        const kg = em('deriva.5', t) ? u(t, 'deriva.5') : 0; gat.setAttribute('d', `M${GX(0)} ${GY(N.gat)} L${GX(MAXV)} ${GY(MAXV + N.gat)} L${GX(MAXV)} ${GY(MAXV - N.gat)} L${GX(N.gat)} ${GY(0)} Z`); gat.setAttribute('opacity', kg > 0 || em('deriva.4', t) ? 1 : 0);
        D.mostra(pc, em('deriva.6', t) ? VTZ.clamp(u(t, 'deriva.6') * 2) : 0);
      },
    };
  };
})();
