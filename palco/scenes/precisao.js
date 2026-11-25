/* precisao.js · T4. O espectador entende: "não existe um corte certo do modelo; existe um por ação: no canal barato o corte fica
   baixo (pesa o recall), no cupom fica alto (pesa a precisão), e quem arrasta o corte vê precisão, recall e lucro mudarem juntos".
   Mapeamento: 1 ponto = 1 assinante (régua do Slide 4, vista por dentro) · vidros = os três cortes (desafio, cupom, CS) ·
   aceso à direita do vidro sol = quem o corte do cupom escolhe no mensal · controle = o leitor move esse vidro. Leituras
   esperadas vêm do score calibrado (precisão = média do score acima; recall = soma do score acima ÷ soma total). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.precisao = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, R = VTZ.REGUA;
    const passos = [{ id: 'cortes', dur: 2000 }, { id: 'curva', dur: 1600 }, { id: 'arraste', dur: 800 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const pstar = VTZ.num('threshold.cobertura.p_star_P1', 0.017), tstar = VTZ.num('threshold.cupom.t_operacional', 0.3), tcs = VTZ.num('threshold.canais.cs.score_min', 0.34);
    const grupo = VTZ.grupoCart(d), curva = ctx.dados.series.cupom_curva;
    const rg = VTZ.montarRegua(d, true), q = rg.q;
    for (let i = 0; i < d.n; i++) VTZ.pintar(q, i, d.fila[i] === 3 && d.acao[i] === 2 ? VTZ.EST.silencio : d.score[i] < 0 ? VTZ.EST.sem_score : d.acao[i] === 1 ? VTZ.EST.holdout : VTZ.EST.neutro);
    VTZ.noMundo(ctx, q);
    // leituras esperadas no mensal operado (grupo 0), por corte
    const sc = []; let somaP = 0; for (let i = 0; i < d.n; i++) if (grupo[i] === 0) { sc.push(d.score[i]); somaP += d.score[i]; }
    sc.sort((a, b) => b - a); const acum = []; let s = 0; sc.forEach((v) => { s += v; acum.push(s); });
    const ler = (c) => { let k = 0; while (k < sc.length && sc[k] >= c) k++; return { n: k, prec: k ? acum[k - 1] / k : 0, rec: k ? acum[k - 1] / somaP : 0, pct: k / sc.length }; };
    const vCob = S.vidro(84, 40, VTZ.COR.vital), vCup = S.vidro(16, 36, VTZ.COR.sol), vCs = S.vidro(84, 40, VTZ.COR.pulso);
    vCob.position.x = VTZ.xScore(pstar); vCs.position.x = VTZ.xScore(tcs); vCup.position.z = R.Z[0] + 0.5; g.add(vCob, vCup, vCs);
    const cam = { alvo: [-10, 10, 0], elev: 20, azim: -3, dist: 380, fov: 32, jx: 0.33, jy: 0.66 };
    const $ = (x) => ctx.el.querySelector(x), ent = $('#corte-ctl');
    const l = { n: $('[data-l-n]'), prec: $('[data-l-prec]'), rec: $('[data-l-rec]'), lucro: $('[data-l-lucro]'), c: $('[data-l-c]') };
    let livre = null;
    if (ent) ent.addEventListener('input', () => { livre = +ent.value; if (VTZ.deck) VTZ.deck.seek(VTZ.deck.T); });
    const cena = {
      id: 'precisao', prova: 'Não existe um corte certo do modelo; existe um por ação.', passos,
      cam: () => cam, entrada: () => ({ carteira: q }), saida: () => ({ carteira: q }),
      seek(t) {
        P.alfa(1); P.parado(q); P.dados(d.score, grupo); P.u.uAditivo.value = 0;
        const uc = u(t, 'cortes');
        S.alfa(vCob, VTZ.clamp(uc * 3)); S.alfa(vCs, VTZ.clamp(uc * 3 - 1)); S.alfa(vCup, VTZ.clamp(uc * 3 - 2) > 0 ? 1 : 0);
        P.corte(1, pstar, VTZ.clamp(uc * 3) * 0.55, 0b11, VTZ.COR.vital);
        const c = livre != null && t >= passos[2].ini ? livre : tstar;
        vCup.position.x = VTZ.xScore(c); P.corte(2, c, VTZ.clamp(uc * 3 - 2), 0b1, VTZ.COR.sol);
        const r = ler(c);
        VTZ.txt(l.c, VTZ.fmtNum(c, { dec: 2 })); VTZ.txt(l.n, VTZ.fmtNum(r.n, { dec: 0 }) + ' (' + VTZ.fmtNum(r.pct * 100, { dec: 1 }) + '% do mensal)');
        VTZ.txt(l.prec, VTZ.fmtNum(r.prec * 100, { dec: 0 }) + '%'); VTZ.txt(l.rec, VTZ.fmtNum(r.rec * 100, { dec: 0 }) + '%');
        const lu = VTZ.interp(curva, 't', 'lucro_brl', Math.max(0.1, Math.min(0.6, c))); VTZ.txt(l.lucro, VTZ.brl(lu));
        if (l.lucro) l.lucro.classList.toggle('coral', lu < 0);
        if (ent && livre == null) ent.value = c;
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { cob: w(VTZ.xScore(pstar), 44, -40), cs: w(VTZ.xScore(tcs), 44, -40), cup: w(vCup.position.x, 40, R.Z[0]) };
      },
    };
    return cena;
  };
})();
