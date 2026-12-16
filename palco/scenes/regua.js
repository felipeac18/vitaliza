/* regua.js · Slide 4 (cena-herói). O espectador entende: "o mesmo score ordena todo mundo e dá três respostas:
   desafio para quase todos, cupom só no topo do mensal, silêncio para os parados".
   Mapeamento: 1 ponto = 1 assinante · x = score (0→0,80) · altura da pilha = quantas pessoas têm aquele score ·
   raias = público (mensal na frente, anual ativo, parados atrás) · R (sem score) na baia · vidro verde = corte da cobertura ·
   vidro sol = corte do cupom (só no mensal) · cor = decisão · anel coral afundado = silêncio · pinos = os 3 clientes reais. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.regua = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, R = VTZ.REGUA, el = ctx.el, g = ctx.grupo;
    const passos = [{ id: 'pedido', dur: 900 }, { id: 'ordenar', dur: 1600 }, { id: 'cobertura', dur: 1300 },
      { id: 'cupom', dur: 2600 }, { id: 'porque', dur: 1400 }, { id: 'fora', dur: 1500 }, { id: 'marcos', dur: 1200 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const pstar = VTZ.num('threshold.cobertura.p_star_P1', 0.017), tstar = VTZ.num('threshold.cupom.t_operacional', 0.3);
    const curva = ctx.dados.series.cupom_curva;
    const grupo = VTZ.grupoCart(d);
    const contaCob = VTZ.contador(d.score, grupo, 0b11), contaCup = VTZ.contador(d.score, grupo, 0b1);

    // quadros: nuvem (chegada) → régua → régua com parados afundados (anel) → final com a decisão "assada" na cor
    const qN = VTZ.Q(d.n);
    VTZ.formas.nuvem(qN, [...Array(d.n).keys()], [0, 22, 0], 150, 26, 110, 4);
    for (let i = 0; i < d.n; i++) VTZ.pintar(qN, i, d.acao[i] === 1 ? VTZ.EST.holdout : VTZ.EST.neutro);
    const rg = VTZ.montarRegua(d, false), rgA = VTZ.montarRegua(d, true);
    const qR = rg.q; for (let i = 0; i < d.n; i++) VTZ.pintar(qR, i, d.acao[i] === 1 ? VTZ.EST.holdout : d.score[i] < 0 ? VTZ.EST.sem_score : VTZ.EST.neutro);
    const qF = rgA.q; for (let i = 0; i < d.n; i++) VTZ.pintar(qF, i, d.fila[i] === 3 && d.acao[i] === 2 ? VTZ.EST.silencio : d.acao[i] === 1 ? VTZ.EST.holdout : d.score[i] < 0 ? VTZ.EST.sem_score : VTZ.EST.neutro);
    VTZ.noMundo(ctx, qN, qR, qF);
    const qFim = qF.copia(); for (let i = 0; i < d.n; i++) if (d.acao[i] === 0) VTZ.pintar(qFim, i, d.acima_t[i] && d.fila[i] === 0 && d.score[i] >= tstar ? VTZ.EST.cupom : VTZ.EST.desafio);

    // sólidos: dois vidros, três pinos
    const zP1 = R.Z[0], vCob = S.vidro(84, 40, VTZ.COR.vital), vCup = S.vidro(16, 36, VTZ.COR.sol);
    vCob.position.set(VTZ.xScore(pstar), 0, 0); vCup.position.z = zP1 + 0.5; g.add(vCob, vCup);
    const cli = ctx.dados.series.carteira.clientes_idx, pinos = cli.map(() => S.pino()); pinos.forEach((p) => g.add(p));
    const posPino = cli.map((i) => i < 0 ? null : new T.Vector3(rgA.q.pos[i * 3], rgA.topo[i] + (d.fila[i] === 3 ? -10 : 0), rgA.q.pos[i * 3 + 2]));

    const cams = {
      nuvem: { alvo: [0, 10, 0], elev: 26, azim: -14, dist: 600, fov: 32, jx: 0.38, jy: 0.66 },
      regua: { alvo: [0, 10, 0], elev: 22, azim: -3, dist: 435, fov: 32, jx: 0.34, jy: 0.64 },
      cupom: { alvo: [VTZ.xScore(0.3), 8, 22], elev: 20, azim: -4, dist: 250, fov: 32, jx: 0.36, jy: 0.64 },
      fora: { alvo: [VTZ.xScore(0.32), 6, 0], elev: 30, azim: -5, dist: 300, fov: 32, jx: 0.36, jy: 0.64 },
    };
    passos[0].cam = cams.nuvem; passos[1].cam = cams.regua; passos[3].cam = cams.cupom; passos[5].cam = cams.fora; passos[6].cam = cams.regua;
    const $ = (s) => el.querySelector(s);
    const lCup = $('[data-v-cup]'), lLucro = $('[data-v-lucro]'), lCob = $('[data-v-cob]'), ponto = $('#curva-ponto');
    const pth = $('#curva-lucro');
    const cx = (t) => 30 + ((t - 0.1) / 0.5) * 400, cy = (v) => 150 - ((v + 9000) / 10000) * 130;

    if (pth) pth.setAttribute('d', curva.map((c, j) => (j ? 'L' : 'M') + cx(c.t).toFixed(1) + ' ' + cy(c.lucro_brl).toFixed(1)).join(' '));
    function corteCupom(t) {
      if (ctx.corteFix != null) return ctx.corteFix; // vídeo-aula: o vidro vai aonde a fala manda
      const k = u(t, 'cupom', 'linear');
      if (k <= 0) return 0.6;
      // 0,60 → 0,10 (60% do tempo) → volta a t* (40%)
      return k < 0.6 ? 0.6 - VTZ.ease.viagem(k / 0.6) * 0.5 : 0.1 + VTZ.ease.viagem((k - 0.6) / 0.4) * (tstar - 0.1);
    }
    // vídeo-aula: caixa do que importa (régua inteira na cobertura; o mensal entre 0,08 e 0,62 no cupom)
    const bxT = [1e9, 0, 1e9, -1e9, 0, -1e9], bxC = [VTZ.xScore(0.08), 0, zP1 - 14, VTZ.xScore(0.62), 0, zP1 + 14];
    for (let i = 0; i < d.n; i++) { const o = ctx.origem, x = qF.pos[i * 3] - o.x, y = qF.pos[i * 3 + 1] - o.y, z = qF.pos[i * 3 + 2] - o.z; if (y < -5) continue;
      bxT[0] = Math.min(bxT[0], x); bxT[2] = Math.min(bxT[2], z); bxT[3] = Math.max(bxT[3], x); bxT[4] = Math.max(bxT[4], y); bxT[5] = Math.max(bxT[5], z);
      if (d.fila[i] === 0 && d.score[i] >= 0.08) bxC[4] = Math.max(bxC[4], y); }
    bxT[4] = Math.max(bxT[4], 40) + 4; bxC[4] = Math.max(bxC[4], 36) + 4;
    const cena = {
      id: 'regua', prova: 'Um score, três respostas: abaixo do corte o cupom destrói dinheiro; acima, se paga.', passos,
      ordem: { carteira: P.ordemPadrao },
      cam: (t) => VTZ.camMix([cams.nuvem], t, passos),
      entrada: () => ({ carteira: qN }), saida: () => ({ carteira: qFim }),
      caixa(t) {
        if (t < passos[2].ini || t >= passos[4].ini) return null;
        const k = VTZ.ease.viagem(VTZ.clamp(u(t, 'cupom', 'linear') / 0.4)), a = bxT.map((v, i) => VTZ.lerp(v, bxC[i], k));
        return new T.Box3(new T.Vector3(a[0], a[1], a[2]), new T.Vector3(a[3], a[4], a[5]));
      },
      seek(t) {
        const uo = u(t, 'ordenar'), uf = u(t, 'fora');
        P.ordem(P.ordemPadrao); P.u.uSpread.value = 0.44; P.dados(d.score, grupo); P.alfa(1);
        if (uf > 0) P.par(qR, qF, uf, uf, 0); else P.par(qN, qR, uo, uo, 18);
        P.u.uAditivo.value = uo > 0 && uo < 1 ? 0.6 : 0;
        // cobertura: vidro verde entra e acende quem está à direita (contatados)
        const uc = u(t, 'cobertura');
        S.alfa(vCob, uc); vCob.scale.y = 0.2 + 0.8 * uc;
        P.corte(1, pstar, uc, 0b11, VTZ.COR.vital);
        // cupom: vidro sol varre a raia do mensal
        const k = u(t, 'cupom'), c = corteCupom(t);
        S.alfa(vCup, k > 0 ? 1 : 0); vCup.position.x = VTZ.xScore(c);
        P.corte(2, c, k > 0 ? 1 : 0, 0b1, VTZ.COR.sol);
        VTZ.txt(lCob, VTZ.fmtNum(Math.round(VTZ.num('threshold.cobertura.clientes_ciclo', contaCob(pstar)) * uc), { dec: 0 }));
        VTZ.txt(lCup, VTZ.fmtNum(contaCup(c), { dec: 0 }) + ' no topo do mensal · corte ' + VTZ.fmtNum(c, { dec: 2 }));
        const lucro = VTZ.interp(curva, 't', 'lucro_brl', c);
        VTZ.txt(lLucro, VTZ.brl(lucro) + ' por ciclo');
        if (lLucro) lLucro.classList.toggle('coral', lucro < 0);
        if (ponto) { ponto.setAttribute('cx', cx(c).toFixed(1)); ponto.setAttribute('cy', cy(lucro).toFixed(1)); }
        // pinos caem nos clientes reais
        pinos.forEach((p, j) => {
          const v = posPino[j]; if (!v) { p.visible = false; return; }
          const up = u(t, 'fora', 'chegada'), a = VTZ.clamp((u(t, 'fora', 'linear') - j * 0.18) / 0.5);
          p.position.set(v.x, v.y + (1 - VTZ.ease.chegada(a)) * 70, v.z); S.alfa(p, a > 0 && !(VTZ.fala && /^5\./.test(VTZ.fala.cap || '')) ? Math.min(1, a * 3) : 0); // resumo: pinos sem nome saem
          void up;
        });
      },
      ancoras(t) {
        const o = ctx.mundo.paradas[ctx.parada], w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        const a = { cob: w(VTZ.xScore(pstar), 42, -42), cup: w(VTZ.xScore(corteCupom(t)), 42, zP1), r: w(R.X0 - 50, 22, 0),
          mensal: w(VTZ.xScore(0.55), -3, zP1 + 9), anual: w(VTZ.xScore(0.48), 14, 0), parados: w(VTZ.xScore(0.12), -6, R.Z[3]), titulo: w(VTZ.xScore(0.3), -2, zP1 + 34) };
        for (let s = 0; s <= 6; s += 2) a['e' + s] = w(VTZ.xScore(s / 10), -2, zP1 + 12);
        posPino.forEach((v, j) => { if (v) a['c' + (j + 1)] = w(v.x, v.y + 27, v.z); });
        return a;
      },
    };
    return cena;
  };
})();
/* clientes (Anexo C): a mesma régua, câmera rasante visitando os três pinos (o score sozinho não decide). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.clientes = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo;
    const passos = [{ id: 'c1', dur: 1200 }, { id: 'c2', dur: 1200 }, { id: 'c3', dur: 1200 }, { id: 'todos', dur: 1000 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const tstar = VTZ.num('threshold.cupom.t_operacional', 0.3);
    const rg = VTZ.montarRegua(d, true), q = rg.q;
    for (let i = 0; i < d.n; i++) VTZ.pintar(q, i, d.acao[i] === 0 ? (d.acima_t[i] && d.fila[i] === 0 && d.score[i] >= tstar ? VTZ.EST.cupom : VTZ.EST.desafio) : d.fila[i] === 3 && d.acao[i] === 2 ? VTZ.EST.silencio : d.score[i] < 0 ? VTZ.EST.sem_score : VTZ.EST.holdout);
    const cli = ctx.dados.series.carteira.clientes_idx;
    const pos = cli.map((i) => (i < 0 ? new T.Vector3() : new T.Vector3(q.pos[i * 3], rg.topo[i] + (d.fila[i] === 3 ? -10 : 0), q.pos[i * 3 + 2])));
    VTZ.noMundo(ctx, q);
    pos.forEach((v) => { const p = S.pino(); p.position.copy(v); g.add(p); });
    const vista = (v) => ({ alvo: [v.x, v.y + 6, v.z], elev: 12, azim: -28, dist: 150, fov: 34, jx: 0.32, jy: 0.62 });
    passos[0].cam = vista(pos[0]); passos[1].cam = vista(pos[1]); passos[2].cam = vista(pos[2]);
    passos[3].cam = { alvo: [0, 8, 0], elev: 14, azim: -16, dist: 330, fov: 34, jx: 0.32, jy: 0.62 };
    return {
      id: 'clientes', prova: 'Três clientes, três decisões: o score ordena, a regra decide.', passos,
      cam: (t) => VTZ.camMix([passos[3].cam], t, passos),
      entrada: () => ({ carteira: q }), saida: () => ({ carteira: q }),
      seek() { P.alfa(1); P.parado(q); P.u.uAditivo.value = 0; },
      ancoras() { const o = ctx.origem, a = {}; pos.forEach((v, j) => { a['c' + (j + 1)] = new T.Vector3(o.x + v.x, o.y + v.y + 28, o.z + v.z); }); return a; },
    };
  };
})();
