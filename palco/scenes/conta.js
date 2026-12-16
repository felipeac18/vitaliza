/* conta.js · Slide 5. O espectador entende: "de todos os contatados, algumas centenas de saídas são evitadas, metade fica um ano,
   e a receita desses retidos paga o custo com folga; mudando só a reversão, o resultado encolhe ou cresce, mas fecha".
   Mapeamento: 1 ponto = 1 contatado (bloco verde) · pontos à frente = saídas evitadas na janela de 60 dias (valor esperado, não
   pessoas marcadas) · os que ficam acesos = retidos em 12 meses · 1 tijolo azul = 1 retido (receita de 12 meses de uma pessoa) ·
   pilar coral = custo de caixa na mesma escala de R$ · pilar azul-escuro = líquido. Cenários mexem só no número de evitadas. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.conta = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST;
    const passos = [{ id: 'conta', dur: 3200 }, { id: 'cenarios', dur: 2400 }, { id: 'kpis', dur: 1000 }, { id: 'mensagem', dur: 1200 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const ev = { pess: VTZ.num('roi_v2.cenarios.pessimista.saidas_evitadas_60d', 0), base: VTZ.num('roi_v2.cenarios.base.saidas_evitadas_60d', 0), otim: VTZ.num('roi_v2.cenarios.otimista.saidas_evitadas_60d', 0) };
    const ret = { pess: VTZ.num('roi_v2.cenarios.pessimista.retidos_persistentes', 0), base: VTZ.num('roi_v2.cenarios.base.retidos_persistentes', 0), otim: VTZ.num('roi_v2.cenarios.otimista.retidos_persistentes', 0) };
    const custo = VTZ.num('roi_v2.regime.custo_caixa_mes_brl', 0), porRet = VTZ.num('deriv.receita_por_retido_brl', 234), fx = VTZ.num('roi_v2.regime.fator', 0.5);
    for (const k in ev) { ev[k] *= fx; ret[k] *= fx; }
    const contTodos = VTZ.ordenar(VTZ.onde(d.n, (i) => d.acao[i] === 0), (i) => VTZ.hash(i, 3)), nMes = Math.round(VTZ.num('roi_v2.regime.contatados_mes', contTodos.length / 2));
    const cont = contTodos.slice(0, nMes), setC = new Set(cont), fora = VTZ.onde(d.n, (i) => !setC.has(i));
    // ordem determinística (hash) para escolher quem "dá o passo"; ilustra um valor esperado
    const sorteio = VTZ.ordenar(cont, (i) => VTZ.hash(i, 9));
    const B0 = [-100, 0, -150], GZ = 6, GX = -70;
    const qBase = VTZ.Q(d.n);
    VTZ.formas.grade(qBase, cont, B0, 110, 1.12, false);
    VTZ.formas.sumir(qBase, fora, [0, -20, 0]);
    for (const i of cont) VTZ.pintar(qBase, i, E.apagado);
    const q0 = qBase.copia(); for (const i of cont) VTZ.pintar(q0, i, E.neutro);
    const q1 = qBase.copia(); for (const i of cont) VTZ.pintar(q1, i, E.desafio);
    const frente = (q, n, retidos) => {
      for (let k = 0; k < sorteio.length; k++) {
        const i = sorteio[k];
        if (k < n) { q.p(i, GX + (k % 24) * 1.6, 0.6, GZ + Math.floor(k / 24) * 1.6); VTZ.pintar(q, i, k < retidos ? E.desafio : E.apagado); q.t(i, k < retidos ? 1.1 : 0.8, 0); }
      }
      return q;
    };
    const q2 = frente(q1.copia(), Math.round(ev.base), Math.round(ev.base));
    const q3 = frente(qBase.copia(), Math.round(ev.base), Math.round(ret.base));
    const qc = {}; for (const c of ['pess', 'base', 'otim']) qc[c] = frente(qBase.copia(), Math.round(ev[c]), Math.round(ret[c]));
    // os retidos viram tijolos: somem do chão (o tijolo assume)
    const q4 = qc.base.copia(); for (let k = 0; k < Math.round(ev.base); k++) { const i = sorteio[k]; if (k < Math.round(ret.base)) { q4.p(i, 60, 30, GZ); q4.t(i, 0, 0); } }
    VTZ.noMundo(ctx, q0, q1, q2, q3, q4, qc.pess, qc.base, qc.otim);
    for (const c in qc) { const q = qc[c]; for (let k = 0; k < sorteio.length; k++) { const i = sorteio[k]; if (k < Math.round(ret[c]) && k < Math.round(ev[c])) q.t(i, 0, 0); } }
    // pilares: 4 tijolos por camada, 1 tijolo = 1 retido = R$ porRet
    const TB = 5, TH = 2, XR = 30, XC = 58, XL = 86, ZP = 24; let RT = null;
    const tij = S.tijolos(Math.ceil(ret.otim) + 8, TB, TH, TB, VTZ.COR.dinheiro); tij.position.set(XR, 0, ZP); g.add(tij);
    const m4 = new T.Matrix4();
    for (let k = 0; k < tij.instanceMatrix.count; k++) { m4.makeTranslation((k % 3) * TB - TB, Math.floor(k / 9) * TH + TH / 2, (Math.floor(k / 3) % 3) * TB - TB); tij.setMatrixAt(k, m4); }
    tij.instanceMatrix.needsUpdate = true;
    const hPorRet = TH / 9, pC = S.pilar(3 * TB, 3 * TB, VTZ.COR.pulso), pL = S.pilar(3 * TB, 3 * TB, 0x5a72d6);
    pC.position.set(XC, 0, ZP - TB / 2 + TB / 2); pL.position.set(XL, 0, ZP); g.add(pC, pL);
    const cams = { bloco: { alvo: [-40, 6, -60], elev: 42, azim: -10, dist: 360, fov: 32, jx: 0.32, jy: 0.62 },
      conta: { alvo: [34, 20, -20], elev: 24, azim: -16, dist: 330, fov: 32, jx: 0.27, jy: 0.64 } };
    passos[1].cam = cams.conta;
    let ultRet = -1;
    return {
      id: 'conta', prova: 'Conversão longe de 100%, e a conta fecha.', passos,
      cam: (t) => (u(t, 'conta', 'linear') < 0.55 ? cams.bloco : VTZ.mixSpec(cams.bloco, cams.conta, VTZ.ease.viagem(VTZ.clamp((u(t, 'conta', 'linear') - 0.55) / 0.3)))),
      entrada: () => ({ carteira: q0 }), saida: () => ({ carteira: qc.base }),
      seek(t) {
        P.ordem(P.ordemPadrao); P.alfa(1); P.u.uSpread.value = 0.4; P.u.uAditivo.value = 0; P.u.uRespiro.value = 0.6;
        const a = u(t, 'conta', 'linear'), c = u(t, 'cenarios', 'linear');
        let nRet = 0;
        if (c > 0) {
          const f = [['base', 'pess'], ['pess', 'otim'], ['otim', 'base']], j = Math.min(2, Math.floor(c * 3)), m = VTZ.ease.viagem(c * 3 - j);
          P.par(qc[f[j][0]], qc[f[j][1]], m, m, 0); nRet = VTZ.lerp(ret[f[j][0]], ret[f[j][1]], m);
        } else if (a < 0.18) P.par(q0, q1, 1, a / 0.18, 0);
        else if (a < 0.42) { const m = (a - 0.18) / 0.24; P.par(q1, q2, m, m, 10); }
        else if (a < 0.6) { const m = (a - 0.42) / 0.18; P.par(q2, q3, m, m, 0); }
        else { const m = VTZ.clamp((a - 0.6) / 0.3); P.par(q3, q4, m, m, 30); nRet = ret.base * VTZ.clamp((a - 0.65) / 0.3); }
        const nr = Math.round(nRet); if (nr !== ultRet) { tij.count = nr; ultRet = nr; }
        tij.visible = nr > 0;
        const hC = (custo / porRet) * hPorRet, uc = c > 0 ? 1 : VTZ.clamp((a - 0.9) / 0.1);
        S.altura(pC, hC * uc); S.altura(pL, Math.max(0, nRet - custo / porRet) * hPorRet * uc);
        // resumo 5.7 (rodada 4), fala do lucro vista de frente: os pontos saem (viram uma linha) e cada pilar tem nome
        const r57 = VTZ.fala && VTZ.fala.cap === '5.7' && VTZ.fala.k === 1 && VTZ.av; if (r57 && !RT) RT = [['receita', '#7F9CFF', XR, ret.base * hPorRet + 9], ['custo', '#FF7563', XC, hC + 9], ['sobra', '#AFC0FF', XL, (ret.base - custo / porRet) * hPorRet + 9]].map(([tx, cor, x, y]) => { const m = VTZ.av.sprite(tx, cor, 8); m.position.set(x, y, ZP); g.add(m); return m; });
        if (RT) RT.forEach((m) => { m.visible = !!r57; }); if (r57) P.alfa(0);
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { bloco: w(B0[0] + 40, 12, B0[2]), frente: w(GX + 20, 10, GZ - 4), rec: w(XR, ret.base * hPorRet + 10, ZP), cus: w(XC + TB, 18, ZP), liq: w(XL, (ret.base - custo / porRet) * hPorRet + 6, ZP) };
      },
    };
  };
})();
