/* enxame.js · T5. O espectador entende: "para cada cliente, um fator pesa mais no score; para a maioria ele é de calendário
   (quando a cobrança vem, há quanto tempo assina), que o CRM não move; o comportamento é o que a mensagem usa".
   Mapeamento: 1 ponto = 1 cliente do teste · fileira = o grupo do seu fator nº 1 (calendário, comportamento, texto, pagamento) ·
   x = quanto esse fator empurra o risco (SHAP do fator nº 1; à esquerda reduz) · pilha = quantos têm esse empurrão. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.enxame = function (ctx) {
    const d = ctx.dados.teste, P = ctx.P.teste, E = VTZ.EST, n = d.n;
    const passos = [{ id: 'enxame', dur: 1800 }, { id: 'calendario', dur: 1200 }, { id: 'erros', dur: 1400 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const Z = [42, 14, -14, -42], COR = [VTZ.COR.neutro, VTZ.COR.vital, VTZ.COR.dinheiro, VTZ.COR.p2];
    const q0 = VTZ.Q(n), q1 = VTZ.Q(n), q2 = VTZ.Q(n);
    VTZ.formas.nuvem(q0, [...Array(n).keys()], [0, 16, 0], 120, 18, 80, 5);
    const pilha = {};
    for (let i = 0; i < n; i++) {
      const gI = d.grupo[i], x = Math.max(-0.4, Math.min(1.4, d.shap[i])), b = Math.round(x * 60), k = gI + ':' + b;
      const j = (pilha[k] = (pilha[k] || 0) + 1) - 1;
      const pos = [-60 + b * 1.12 * 1.2, 0.6 + Math.floor(j / 6) * 1.12, Z[gI] + (j % 6) * 1.12 - 3];
      q1.p(i, ...pos); q2.p(i, ...pos);
      const c = VTZ.rgb(COR[gI]);
      q0.c(i, c).t(i, 0.9, 0); q1.c(i, c).t(i, 0.95, 0); q2.c(i, gI === 0 ? E.apagado.c : c).t(i, gI === 0 ? 0.8 : 0.95, 0);
    }
    VTZ.noMundo(ctx, q0, q1, q2);
    const cam = { alvo: [-20, 6, 0], elev: 34, azim: -6, dist: 330, fov: 32, jx: 0.41, jy: 0.62 };
    return {
      id: 'enxame', prova: 'O calendário diz quando; o comportamento diz por quê, e é só ele que a mensagem usa.', passos,
      cam: () => cam, entrada: () => ({ teste: q0 }), saida: () => ({ teste: q2 }),
      seek(t) {
        P.ordem(P.ordemPadrao); P.alfa(1); P.u.uSpread.value = 0.45; P.u.uAditivo.value = 0; P.u.uRespiro.value = 0.5;
        const ue = u(t, 'enxame'), uc = u(t, 'calendario');
        if (uc > 0) P.par(q1, q2, 1, uc, 0); else P.par(q0, q1, ue, ue, 14);
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { g0: w(-96, 2, Z[0]), g1: w(-96, 2, Z[1]), g2: w(-96, 2, Z[2]), g3: w(-96, 2, Z[3]), zero: w(-30, -2, 52) };
      },
    };
  };
})();
