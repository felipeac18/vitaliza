/* alcance.js · Slide 3. O espectador entende: "reagir no cancelamento só toca quem sai pelo site (1 em 3);
   agir antes toca quase todos antes de decidirem sair, e por isso B rende cerca de 3× mais".
   Mapeamento: 1 pessoinha = 1% das saídas de jun–set (as mesmas do Slide 1) · duas raias com a MESMA população ·
   vidro branco = a tela de cancelar do site (raia A) · vidro verde = contato antes do aviso (raia B) · verde = alcançado a tempo ·
   contorno = holdout (não recebe, mede) · pilares no fim = R$ por janela de 2 meses (altura = R$; faixa = incerteza). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.alcance = function (ctx) {
    const I = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST;
    const passos = [{ id: 'raiaA', dur: 2000 }, { id: 'raiaB', dur: 2000 }, { id: 'pilares', dur: 1400 }, { id: 'tabela', dur: 1000 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const nSite = Math.round(VTZ.num('deriv.saidas_icones_site', 33)), nB = Math.round(VTZ.num('deriv.contato_icones_b', 90));
    const ESP = 5, TAM = 3.8, ZA = -62, ZB = 8, XI = -175, XA = -76, XB = -112, XF = -62, NC = 10;
    const q0 = VTZ.Q(I.n), qA1 = VTZ.Q(I.n), qA2 = VTZ.Q(I.n), qB1 = VTZ.Q(I.n), qB2 = VTZ.Q(I.n);
    const todos = [q0, qA1, qA2, qB1, qB2];
    for (let i = 0; i < I.n; i++) for (const q of todos) q.t(i, 0, 2);
    const ordem = new Float32Array(I.n);
    // slots 100–199 = raia A ; 0–99 = raia B (mesmas 100 saídas)
    for (let k = 0; k < 100; k++) {
      const col = k % NC, row = Math.floor(k / NC), dz = row * ESP;
      const ia = 100 + k, ib = k, site = k < nSite, holdout = k >= nB;
      ordem[ia] = col / NC * 0.9; ordem[ib] = col / NC * 0.9;
      const xs = XI + col * ESP, xe = XF + col * ESP;
      // raia A
      for (const q of todos) q.p(ia, xs, 0, ZA + dz).c(ia, site ? E.saiu.c : E.apagado.c).t(ia, TAM, 2);
      qA1.p(ia, site ? XA + 4 + col * 1.0 : xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.apagado.c);
      qA2.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c);
      qB1.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c); qB2.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c);
      // raia B
      for (const q of [q0, qA1, qA2]) q.p(ib, xs, 0, ZB + dz).c(ib, E.neutro.c).t(ib, TAM, 2);
      qB1.p(ib, XB + 8 + col * ESP, 0, ZB + dz).c(ib, holdout ? E.neutro.c : E.desafio.c).t(ib, TAM, holdout ? 4 : 2);
      qB2.p(ib, xe, 0, ZB + dz).c(ib, holdout ? E.neutro.c : E.desafio.c).t(ib, TAM, holdout ? 4 : 2);
    }
    VTZ.noMundo(ctx, ...todos);
    const vA = S.vidro(4 * ESP + 4, 24, VTZ.COR.texto); vA.position.set(XA, 0, ZA + 1.5 * ESP); g.add(vA);
    const vB = S.vidro(10 * ESP + 6, 24, VTZ.COR.vital); vB.position.set(XB, 0, ZB + 4.5 * ESP); g.add(vB);
    // pilares: 1 u = R$ 1.000
    const k = 1 / 1600, XP = XF + NC * ESP + 26;
    const aLo = VTZ.num('deriv.caminho_a.valor_onda_lo_brl', 0), aHi = VTZ.num('deriv.caminho_a.valor_onda_hi_brl', 0);
    const bP = VTZ.num('roi_v2.cenarios.pessimista.lucro_ciclo_brl', 0), bB = VTZ.num('roi_v2.cenarios.base.lucro_ciclo_brl', 0), bO = VTZ.num('roi_v2.cenarios.otimista.lucro_ciclo_brl', 0);
    const pA = S.pilar(12, 12, VTZ.COR.texto, 0.35), pB = S.pilar(12, 12, VTZ.COR.vital, 0.35), pBb = S.pilar(16, 16, VTZ.COR.vital);
    pA.position.set(XP, aLo * k, ZA + 12); pB.position.set(XP, bP * k, ZB + 12); pBb.position.set(XP, bB * k - 0.8, ZB + 12);
    g.add(pA, pB, pBb);
    const cams = { geral: { alvo: [-80, 10, -8], elev: 34, azim: -22, dist: 340, fov: 32, jx: 0.32, jy: 0.64 },
      pilares: { alvo: [-70, 24, -8], elev: 26, azim: -20, dist: 380, fov: 32, jx: 0.31, jy: 0.64 } };
    passos[2].cam = cams.pilares;
    return {
      id: 'alcance', prova: 'A só enxerga quem passa pela porta do site; B alcança todos antes das portas.', passos, ordem: { icones: ordem },
      cam: (t) => VTZ.camMix([cams.geral], t, passos),
      entrada: () => ({ icones: q0 }), saida: () => ({ icones: qB2 }),
      seek(t) {
        I.ordem(ordem); I.alfa(1); I.u.uRespiro.value = 0; I.u.uSpread.value = 0.45;
        const a = u(t, 'raiaA', 'linear'), b = u(t, 'raiaB', 'linear');
        if (b > 0) {
          if (b < 0.55) { const m = b / 0.55; I.par(qA2, qB1, m, VTZ.clamp((m - 0.7) / 0.3), 0); }
          else { const m = (b - 0.55) / 0.45; I.par(qB1, qB2, m, m, 0); }
        } else if (a < 0.6) { const m = a / 0.6; I.par(q0, qA1, m, VTZ.clamp((m - 0.75) / 0.25), 0); }
        else { const m = (a - 0.6) / 0.4; I.par(qA1, qA2, m, VTZ.clamp((m - 0.6) / 0.4), 0); }
        S.alfa(vA, VTZ.clamp(a * 4)); S.alfa(vB, VTZ.clamp(b * 4));
        const p = u(t, 'pilares', 'chegada');
        S.altura(pA, (aHi - aLo) * k * p); S.altura(pB, (bO - bP) * k * p); S.altura(pBb, 1.6 * (p > 0.6 ? 1 : 0));
        S.alfa(pA, p > 0 ? 1 : 0); S.alfa(pB, p > 0 ? 1 : 0); S.alfa(pBb, p > 0.6 ? 1 : 0);
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { rA: w(XI + 22, 14, ZA - 6), rB: w(XI + 30, 14, ZB + 22), vA: w(XA, 30, ZA), vB: w(XB, 30, ZB),
          pA: w(XP, aHi * k + 8, ZA + 12), pB: w(XP, bO * k + 8, ZB + 12) };
      },
    };
  };
})();
