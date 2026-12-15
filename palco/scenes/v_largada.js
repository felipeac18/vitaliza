/* v_largada.js · vídeo (1.1, 1.7, 2.3, 2.7, 3.5, 3.6, 4.5). O espectador entende: "estes pontos são os 14.753 pagantes (1 ponto = 1
   pessoa); três deles são os nossos clientes-fio; o curso é uma rota de 4 trechos; o mesmo score dá três respostas".
   Mapeamento: 1 ponto = 1 assinante · chegada = a base sendo contada · pino = cliente-fio (C3 apagado = quase sem treino) ·
   "?" = decisão ainda não tomada · rota no chão = as 4 aulas (trecho verde = aula feita) · cor = decisão da política (tres) ·
   relevo: altura = score; achatar = virar régua. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.largada = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, n = d.n, E = VTZ.EST, C = VTZ.COR;
    const passos = VTZ.mkPassos([['chegada.1', 3600], ['chegada.2', 2600], ['pinos.1', 2400], ['pinos.2', 2200], ['pinos.3', 2200], ['pinos.4', 2200], ['pinos.5', 2200],
      ['rota', 4200], ['rota@1.7', 3600], ['rota@2.7', 3600], ['rota@3.6', 3600], ['tres', 4800], ['tres@4.5.1', 1600], ['tres@4.5.2', 2600], ['relevo.1', 2600], ['relevo.2', 2600], ['chegada@5.1', 8000]]); // chegada@5.1: resumo, chegada + 1 ponto acende numa fala só
    const pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const todos = [...Array(n).keys()];
    const q0 = VTZ.Q(n); VTZ.formas.nuvem(q0, todos, [0, 14, 0], 190, 22, 120, 2);
    for (let i = 0; i < n; i++) VTZ.pintar(q0, i, E.neutro);
    // de longe: a nuvem chega de trás e do alto, espalhada (ordem = distância, os de perto pousam primeiro)
    const qL = q0.copia(); const ordemZ = new Float32Array(n);
    for (let i = 0; i < n; i++) { const h = VTZ.hash(i, 3); qL.pos[i * 3] = q0.pos[i * 3] * 1.8 + (h - 0.5) * 200; qL.pos[i * 3 + 1] = 60 + h * 160; qL.pos[i * 3 + 2] = q0.pos[i * 3 + 2] - 700 - h * 300; ordemZ[i] = VTZ.clamp(1 - (q0.pos[i * 3 + 2] + 130) / 260); }
    // um ponto acende: o mais à frente e ao centro
    let i0 = 0, best = 1e9; for (let i = 0; i < n; i++) { const s = Math.abs(q0.pos[i * 3]) + Math.abs(q0.pos[i * 3 + 2] - 110); if (s < best) { best = s; i0 = i; } }
    const qUm = q0.copia(); qUm.c(i0, E.desafio.c).t(i0, 5, 0);
    // três respostas
    const q1 = q0.copia(), q2 = q0.copia(), q3 = q0.copia();
    for (let i = 0; i < n; i++) {
      const a = d.acao[i], cup = a === 0 && d.acima_t[i] && d.fila[i] === 0, quieto = d.fila[i] === 3 && a === 2;
      if (a === 1) for (const q of [q1, q2, q3]) VTZ.pintar(q, i, E.holdout);
      if (a === 0) for (const q of [q1, q2, q3]) VTZ.pintar(q, i, E.desafio);
      if (cup) for (const q of [q2, q3]) { q.pos[i * 3 + 1] += 14; VTZ.pintar(q, i, E.cupom); }
      if (quieto) { q3.pos[i * 3 + 1] -= 10; VTZ.pintar(q3, i, E.silencio); }
    }
    // relevo: altura = score; depois a régua
    const qRel = q0.copia(), cN0 = VTZ.rgb(C.neutro), cP0 = VTZ.rgb(C.pulso); // relevo: altura e cor = score (cinza → coral)
    for (let i = 0; i < n; i++) { const s = d.score[i]; qRel.pos[i * 3 + 1] = s >= 0 ? 2 + s * 320 : 0; if (s < 0) VTZ.pintar(qRel, i, E.sem_score); else { const k = VTZ.clamp(s / 0.5); qRel.c(i, cN0.map((v, j) => VTZ.lerp(v, cP0[j], k))).t(i, 1.1, 0); } }
    const qReg = VTZ.montarRegua(d, false).q; for (let i = 0; i < n; i++) { VTZ.pintar(qReg, i, d.score[i] < 0 ? E.sem_score : E.neutro); qReg.pos[i * 3 + 1] *= 1; }
    // pinos dos 3 clientes-fio, na posição deles na nuvem
    const cli = ctx.dados.series.carteira.clientes_idx || [], cores = [C.pulso, C.pulso, C.pulso];
    const pinos = [0, 1, 2].map((j) => { const p = S.pino(cores[j]); p.position.set(-100 + j * 100, 0, 30 + (j === 1 ? -40 : 0)); void cli; p.scale.setScalar(1.3); g.add(p);
      const q = AV.sprite('?', '#FFD25E', 16); q.position.set(0, 34, 0); p.add(q); const nm = AV.sprite('C' + (j + 1), '#EEF3F1', 12); nm.position.set(0, 46, 0); p.add(nm); return { p, q, nm }; });
    VTZ.noMundo(ctx, q0, qL, qUm, q1, q2, q3, qRel, qReg);
    // rota: 4 trechos no chão, à frente da nuvem (V da marca: desce e sobe)
    const ptsR = [[-230, 170], [-120, 230], [-10, 280], [100, 230], [230, 170]].map(([x, z]) => new T.Vector3(x, 0.3, z));
    const tre = [0, 1, 2, 3].map((k) => { const c = new T.LineCurve3(ptsR[k], ptsR[k + 1]); const m = new T.Mesh(new T.TubeGeometry(c, 8, 2.2, 8), new T.MeshBasicMaterial({ color: C.vital, transparent: true }));
      g.add(m); const num = AV.sprite(String(k + 1), '#EEF3F1', 16); num.position.copy(ptsR[k].clone().lerp(ptsR[k + 1], 0.5)).add(new T.Vector3(0, 12, 0)); g.add(num); return { m, num }; });
    const BX = { nuvem: [-200, 0, -140, 200, 40, 140], rota: [-240, 0, -140, 240, 40, 290] };
    const perto = (j) => { const p = pinos[j].p.position; return [p.x - 45, 0, p.z - 40, p.x + 45, 60, p.z + 30]; };
    const cN = { alvo: [0, 10, 0], elev: 32, azim: -4, dist: 600, fov: 32 }, cBaixo = { alvo: [0, 10, 0], elev: 12, azim: -2, dist: 600, fov: 30 };
    pp['chegada.1'].bx = BX.nuvem; pp['chegada.1'].cam = cN; pp['chegada.2'].bx = (t) => { const p = q0.pos, o = ctx.origem, x = p[i0 * 3] - o.x, z = p[i0 * 3 + 2] - o.z;
      const k = VTZ.ease.viagem(VTZ.clamp((t - pp['chegada.2'].ini) / 1800)); return BX.nuvem.map((v, q) => VTZ.lerp(v, [x - 30, 0, z - 40, x + 30, 14, z + 10][q], k)); }; pp['chegada.2'].cam = cBaixo;
    pp['pinos.1'].bx = BX.nuvem; pp['pinos.1'].cam = cN; [2, 3, 4].forEach((j) => { pp['pinos.' + j].bx = perto(j - 2); pp['pinos.' + j].cam = { alvo: [0, 0, 0], elev: 28, azim: -6, dist: 300, fov: 30 }; });
    pp['pinos.5'].bx = BX.nuvem; pp['pinos.5'].cam = cN;
    const C51 = 0.62, k51 = (t) => VTZ.clamp((t - pp['chegada@5.1'].ini) / pp['chegada@5.1'].dur), z51 = (t) => VTZ.ease.viagem(VTZ.clamp((k51(t) - C51 - 0.05) / 0.3)); // até C51: a nuvem pousa; depois: câmera desce e um ponto acende
    pp['chegada@5.1'].cam = cN; pp['chegada@5.1'].bx = (t) => { const p = q0.pos, o = ctx.origem, x = p[i0 * 3] - o.x, z = p[i0 * 3 + 2] - o.z;
      const k = z51(t); return BX.nuvem.map((v, q) => VTZ.lerp(v, [x - 60, 0, z - 60, x + 60, 14, z + 15][q], k)); };
    for (const id of ['rota', 'rota@1.7', 'rota@2.7', 'rota@3.6']) { pp[id].bx = BX.rota; pp[id].cam = { alvo: [0, 0, 0], elev: 48, azim: 0, dist: 700, fov: 32 }; }
    for (const id of ['tres', 'tres@4.5.1', 'tres@4.5.2', 'relevo.1']) { pp[id].bx = BX.nuvem; pp[id].cam = cN; }
    pp['tres@4.5.2'].bx = BX.rota; pp['relevo.1'].bx = [-200, 0, -140, 200, 150, 140]; pp['relevo.1'].cam = { alvo: [0, 0, 0], elev: 16, azim: -10, dist: 600, fov: 32 };
    pp['relevo.2'].bx = [-160, 0, -60, 160, 40, 60]; pp['relevo.2'].cam = { alvo: [0, 0, 0], elev: 22, azim: -3, dist: 600, fov: 32 };
    const em = (t, id) => t >= pp[id].ini && t < pp[id].fim;
    return {
      id: 'largada', prova: 'Uma base, três clientes-fio, uma rota de quatro aulas.', passos,
      cam: (t) => { const c = AV.cam(t, passos, cN); return em(t, 'chegada@5.1') ? { ...c, elev: VTZ.lerp(c.elev, 8, z51(t)) } : c; }, caixa: (t) => AV.caixa(t, passos),
      entrada: () => ({ carteira: q0 }), saida: (t) => ({ carteira: t >= pp.tres.ini && t < pp.relevo.ini ? q3 : q0 }),
      seek(t) {
        P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0; P.ordem(P.ordemPadrao);
        const fasePin = t >= pp['pinos.1'].ini && t < pp.rota.ini, faseRota = t >= pp.rota.ini && t < pp.tres.ini;
        if (em(t, 'chegada@5.1')) { const k = k51(t); if (k < C51) { P.ordem(ordemZ); P.par(qL, q0, VTZ.ease.chegada(VTZ.clamp(k / C51)), 1, 0); } else { const k2 = (k - C51) / (1 - C51); P.par(q0, qUm, VTZ.clamp(k2 * 1.6 - 0.2), VTZ.clamp(k2 * 1.6 - 0.2), 0); } }
        else if (em(t, 'chegada.1')) { P.ordem(ordemZ); const k = u(t, 'chegada.1', 'linear'); P.par(qL, q0, VTZ.ease.chegada(k), 1, 0); }
        else if (em(t, 'chegada.2')) { const k = u(t, 'chegada.2'); P.par(q0, qUm, VTZ.clamp(k * 1.6 - 0.4), VTZ.clamp(k * 1.6 - 0.4), 0); }
        else if (t >= pp.tres.ini && t < pp['tres@4.5.1'].ini) { const k = VTZ.clamp((t - pp.tres.ini) / pp.tres.dur) * 4; // 4 falas: base → verde → sol → silêncio
          if (k < 1) P.parado(q0); else if (k < 2) { P.ordem(ordemZ); P.par(q0, q1, k - 1, k - 1, 0); } else if (k < 3) P.par(q1, q2, k - 2, k - 2, 0); else P.par(q2, q3, k - 3, k - 3, 0); }
        else if (t >= pp['tres@4.5.1'].ini && t < pp['relevo.1'].ini) P.parado(q3);
        else if (em(t, 'relevo.1')) { const k = u(t, 'relevo.1'); P.par(q0, qRel, k, k, 10); }
        else if (t >= pp['relevo.2'].ini) { const k = u(t, 'relevo.2'); P.par(qRel, qReg, k, k, 10); }
        else P.parado(q0);
        // pinos: sobem em pinos.1 (um por vez); C3 apagado; "?" em pinos.5 e fica
        pinos.forEach((o, j) => {
          const sobe = fasePin ? VTZ.ease.chegada(VTZ.clamp((t - pp['pinos.1'].ini - j * 500) / 1200)) : 0;
          o.p.visible = fasePin || em(t, 'tres@4.5.2'); o.p.position.y = (sobe - 1) * 30; S.alfa(o.p, sobe * (j === 2 && t >= pp['pinos.4'].ini ? 0.45 : 1));
          const qa = fasePin ? VTZ.ease.chegada(VTZ.clamp((t - pp['pinos.5'].ini - j * 300) / 900)) : 0; o.q.material.opacity = qa; o.q.visible = qa > 0.01;
          o.q.position.y = 34 + 2 * Math.sin(ctx.mundo.tempo.value / 500 + j); o.nm.material.opacity = sobe;
        });
        // rota: o trecho k fica verde; o seguinte começa a se desenhar
        const feitos = em(t, 'rota@1.7') ? 1 : em(t, 'rota@2.7') ? 2 : em(t, 'rota@3.6') ? 3 : 0, id = ['rota', 'rota@1.7', 'rota@2.7', 'rota@3.6'][feitos];
        const kr = faseRota ? u(t, id, 'linear') : 0;
        tre.forEach((o, k) => { let a = 0, cor = C.vital;
          if (faseRota) { if (feitos === 0) a = VTZ.clamp(kr * 4 - k); else if (k < feitos) a = 1; else if (k === feitos) { a = VTZ.clamp(kr * 1.5); cor = C.texto; } else a = 0.15; }
          if (em(t, 'tres@4.5.2')) a = 1;
          o.m.visible = a > 0.01; o.m.material.opacity = a; o.m.material.color.setHex(cor); o.m.scale.set(1, 1, 1); o.num.material.opacity = a; o.num.visible = a > 0.01; });
        if (faseRota && feitos === 0) for (let k = 0; k < 4; k++) { const a = VTZ.clamp(kr * 4 - k); tre[k].m.geometry.setDrawRange(0, Math.floor(a * 8) * 8 * 6 + 48); }
        else tre.forEach((o) => o.m.geometry.setDrawRange(0, Infinity));
      },
    };
  };
})();
