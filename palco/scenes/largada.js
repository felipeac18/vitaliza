/* largada.js · Capa. O espectador entende: "estes pontos são os 14.753 pagantes; a recomendação dá a eles três respostas".
   Mapeamento: 1 ponto = 1 assinante · cor + forma = decisão da política (verde disco = desafio; sol maior e elevado = cupom no topo
   do mensal; anel coral afundado = silêncio; cinza = sem contato: holdout, renovação já desligada, abaixo do corte).
   Movimento: cada frase do subtítulo acende o seu grupo (a legenda é a própria cena). Variante 'relevo' (Tecnologia): altura = score. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  function fabrica(relevo) {
    return function (ctx) {
      const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, n = d.n;
      const passos = [{ id: 'tres', dur: 2400 }];
      passos[0].ini = 0; passos[0].fim = 2400;
      const todos = [...Array(n).keys()];
      const q0 = VTZ.Q(n); VTZ.formas.nuvem(q0, todos, [0, 14, 0], 190, 22, 120, 2);
      for (let i = 0; i < n; i++) VTZ.pintar(q0, i, d.acao[i] === 1 ? VTZ.EST.holdout : VTZ.EST.neutro);
      // ordem "da frente para trás" (z) para a onda verde
      const ordemZ = new Float32Array(n); for (let i = 0; i < n; i++) ordemZ[i] = VTZ.clamp(1 - (q0.pos[i * 3 + 2] + 130) / 260);
      const q1 = q0.copia(), q2 = q0.copia(), q3 = q0.copia();
      for (let i = 0; i < n; i++) {
        const a = d.acao[i], cup = a === 0 && d.acima_t[i] && d.fila[i] === 0, quieto = d.fila[i] === 3 && a === 2;
        if (relevo) {
          // relevo: altura = score (parados afundam; R sem score fica no chão, apagado)
          const s = d.score[i];
          for (const q of [q1, q2, q3]) q.pos[i * 3 + 1] = s >= 0 ? 4 + s * 120 : 0;
          if (s < 0) for (const q of [q1, q2, q3]) VTZ.pintar(q, i, VTZ.EST.sem_score);
          else if (a === 0) for (const q of [q1, q2, q3]) VTZ.pintar(q, i, VTZ.EST.desafio);
          if (quieto) { q3.pos[i * 3 + 1] = -10; VTZ.pintar(q3, i, VTZ.EST.silencio); }
          continue;
        }
        if (a === 0) { VTZ.pintar(q1, i, VTZ.EST.desafio); VTZ.pintar(q2, i, VTZ.EST.desafio); VTZ.pintar(q3, i, VTZ.EST.desafio); }
        if (cup) { q2.pos[i * 3 + 1] += 14; VTZ.pintar(q2, i, VTZ.EST.cupom); q3.pos[i * 3 + 1] += 14; VTZ.pintar(q3, i, VTZ.EST.cupom); }
        if (quieto) { q3.pos[i * 3 + 1] -= 10; VTZ.pintar(q3, i, VTZ.EST.silencio); }
      }
      VTZ.noMundo(ctx, q0, q1, q2, q3);
      const pino = S.pino(); pino.position.set(-40, 0, 150); pino.scale.setScalar(1.4); g.add(pino);
      const cam = relevo ? { alvo: [0, 14, 0], elev: 16, azim: -24, dist: 560, fov: 32, jx: 0.64, jy: 0.56 }
        : { alvo: [0, 10, 0], elev: 24, azim: -18, dist: 660, fov: 32, jx: 0.70, jy: 0.56 };
      return {
        id: relevo ? 'relevo' : 'largada', prova: relevo ? 'O modelo sabe quando se calar.' : 'A mesma base recebe três respostas diferentes.', passos,
        cam: () => cam,
        entrada: () => ({ carteira: q0 }), saida: () => ({ carteira: q3 }),
        seek(t) {
          P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0;
          const k = VTZ.clamp(t / 2400);
          if (k < 1 / 3) { P.ordem(ordemZ); const m = k * 3; P.par(q0, q1, relevo ? VTZ.ease.viagem(m) : 1, m, 0); }
          else if (k < 2 / 3) { P.ordem(P.ordemPadrao); const m = (k - 1 / 3) * 3; P.par(q1, q2, m, m, 0); }
          else { P.ordem(P.ordemPadrao); const m = (k - 2 / 3) * 3; P.par(q2, q3, m, m, 0); }
          pino.position.y = 0;
        },
      };
    };
  }
  VTZ.cenas.largada = fabrica(false);
  VTZ.cenas.relevo = fabrica(true);
})();
