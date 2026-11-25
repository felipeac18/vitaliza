/* confusao.js · T3. O espectador entende: "num mês que já aconteceu, o modelo pôs quem saiu mais à direita; ao baixar o corte,
   pegamos mais de quem saiu (a curva sobe) e também mais de quem ficou (ela anda para a direita); no corte do cupom, cada acerto
   e cada erro tem preço".
   Mapeamento: 1 ponto = 1 cliente do teste fora do tempo (01/08, rotulado) · x = score · raia da frente = saiu (coral),
   raia de trás = ficou (cinza) · vidro = corte · à direita do vidro = o modelo aponta (aceso) · curva ROC = fração acesa de
   cada raia, ponderada (IPW), traçada ao vivo · 2×2 = os mesmos pontos do mensal agrupados no corte do cupom. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.confusao = function (ctx) {
    const d = ctx.dados.teste, P = ctx.P.teste, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST;
    const passos = [{ id: 'regua', dur: 1400 }, { id: 'varre', dur: 2200 }, { id: 'matriz', dur: 1600 }, { id: 'reais', dur: 1400 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const tstar = VTZ.num('threshold.cupom.t_operacional', 0.3), n = d.n;
    const X0 = -120, ESC = 380, Z = { 1: 14, 0: -14 };
    const qN = VTZ.Q(n), qR = VTZ.Q(n), qM = VTZ.Q(n);
    VTZ.formas.nuvem(qN, [...Array(n).keys()], [0, 16, 0], 120, 18, 80, 3);
    const por = {};
    for (let i = 0; i < n; i++) { const b = Math.min(59, Math.floor(d.score[i] * 100)), k = d.rotulo[i] + ':' + b; (por[k] || (por[k] = [])).push(i); }
    for (const k in por) {
      const [r, b] = k.split(':').map(Number);
      por[k].forEach((i, j) => { const c = Math.floor(j / 12), q = j % 12; qR.p(i, X0 + b * 3.8 + (q % 2) * 1.12, 0.6 + c * 1.12, Z[r] + Math.floor(q / 2) * 1.12 - 3); });
    }
    for (let i = 0; i < n; i++) { const e = d.rotulo[i] ? E.saiu : E.neutro; VTZ.pintar(qN, i, e); VTZ.pintar(qR, i, e); }
    // matriz 2×2 do mensal no corte do cupom: colunas = o modelo aponta / não aponta; linhas = saiu / ficou
    const cel = { VP: [], FN: [], FP: [], VN: [] };
    for (let i = 0; i < n; i++) {
      if (d.publico[i] !== 0) { qM.p(i, 0, -30, 0); qM.t(i, 0, 0); continue; }
      const ap = d.score[i] >= tstar, s = d.rotulo[i];
      cel[s ? (ap ? 'VP' : 'FN') : (ap ? 'FP' : 'VN')].push(i);
    }
    const O = { VP: [8, 14], FN: [-62, 14], FP: [8, -34], VN: [-62, -34] };
    for (const k in cel) { VTZ.formas.bloco(qM, cel[k], [O[k][0], 0.6, O[k][1]], 24, 14, 1.12); for (const i of cel[k]) VTZ.pintar(qM, i, k === 'VP' ? E.desafio : k === 'FN' ? E.saiu : k === 'FP' ? E.cupom : E.neutro); }
    VTZ.noMundo(ctx, qN, qR, qM);
    const vid = S.vidro(46, 30, VTZ.COR.texto); g.add(vid);
    // R$ por célula: pilar ao lado de cada bloco (altura = R$ total, reescalado para a carteira)
    const brl = { VP: 'validacao.confusao.cupom.C.vp.brl_total', FN: 'validacao.confusao.cupom.C.fn.brl_total', FP: 'validacao.confusao.cupom.C.fp.brl_total', VN: 'validacao.confusao.cupom.C.vn.brl_total' };
    const vals = { VP: VTZ.num('validacao.confusao.cupom.C.vp.brl_total', 0), FN: VTZ.num('validacao.confusao.cupom.C.fn.brl_total', 0), FP: VTZ.num('validacao.confusao.cupom.C.fp.brl_total', 0), VN: VTZ.num('validacao.confusao.cupom.C.vn.brl_total', 0) };
    void brl;
    const pil = {}; for (const k in O) { pil[k] = S.pilar(10, 10, vals[k] >= 0 ? VTZ.COR.vital : VTZ.COR.pulso); pil[k].position.set(O[k][0] - 12, 0, O[k][1] + 7); g.add(pil[k]); }
    // ROC ponderada, ao vivo: pré-calcula TPR/FPR por corte
    const cortes = []; for (let c = 0.6; c >= -0.0001; c -= 0.005) cortes.push(Math.max(0, c));
    let Wp = 0, Wn = 0; for (let i = 0; i < n; i++) (d.rotulo[i] ? (Wp += d.peso[i]) : (Wn += d.peso[i]));
    const roc = cortes.map((c) => { let tp = 0, fp = 0; for (let i = 0; i < n; i++) if (d.score[i] >= c) (d.rotulo[i] ? (tp += d.peso[i]) : (fp += d.peso[i])); return [fp / Wn, tp / Wp]; });
    const corteDe = (t) => { const k = u(t, 'varre', 'linear'); return k < 0.7 ? 0.6 - VTZ.ease.viagem(k / 0.7) * 0.6 : VTZ.ease.viagem((k - 0.7) / 0.3) * tstar; };
    const $ = (s) => ctx.el.querySelector(s), path = $('#roc-path'), ponto = $('#roc-ponto'), lc = $('[data-v-corte]');
    const RX = (v) => 40 + v * 360, RY = (v) => 380 - v * 340;
    const cams = { regua: { alvo: [-20, 8, 0], elev: 20, azim: -6, dist: 300, fov: 32, jx: 0.33, jy: 0.64 },
      matriz: { alvo: [-24, 6, -8], elev: 56, azim: -6, dist: 270, fov: 28, jx: 0.36, jy: 0.6 } };
    passos[0].cam = cams.regua; passos[2].cam = cams.matriz;
    const cont = {}; for (const k in cel) cont[k] = cel[k].length;
    const lp = $('[data-cel-prec]'); if (lp) VTZ.txt(lp, cont.VP + ' de ' + (cont.VP + cont.FP) + ' (' + Math.round(100 * cont.VP / Math.max(1, cont.VP + cont.FP)) + '%)');
    const lab = {}; ['VP', 'FN', 'FP', 'VN'].forEach((k) => { lab[k] = $(`[data-cel="${k}"]`); if (lab[k]) VTZ.txt(lab[k], VTZ.fmtNum(cont[k], { dec: 0 })); });
    return {
      id: 'confusao', prova: 'AUC diz se o modelo presta; o corte diz onde agir, e o erro tem preço.', passos,
      cam: (t) => VTZ.camMix([cams.regua], t, passos),
      entrada: () => ({ teste: qN }), saida: () => ({ teste: qM }),
      seek(t) {
        P.ordem(P.ordemPadrao); P.alfa(1); P.u.uSpread.value = 0.4; P.u.uAditivo.value = 0; P.u.uRespiro.value = 0.5;
        P.dados(d.score, null);
        const ur = u(t, 'regua'), um = u(t, 'matriz'), uv = u(t, 'varre', 'linear');
        if (um > 0) P.par(qR, qM, um, um, 12); else P.par(qN, qR, ur, ur, 14);
        const c = corteDe(t);
        S.alfa(vid, uv > 0 && um < 0.5 ? 1 : 0); vid.position.set(X0 + Math.min(c, 0.6) * 380, 0, 0);
        P.corte(1, c, uv > 0 && um <= 0 ? 1 : 0, 0b1111, VTZ.COR.sol);
        // ROC até o corte atual
        const k = Math.min(roc.length - 1, Math.round(((0.6 - c) / 0.6) * (roc.length - 1)));
        const kmax = u(t, 'varre', 'linear') >= 0.7 ? roc.length - 1 : k;
        if (path) path.setAttribute('d', roc.slice(0, kmax + 1).map((p, j) => (j ? 'L' : 'M') + RX(p[0]).toFixed(1) + ' ' + RY(p[1]).toFixed(1)).join(' '));
        if (ponto) { ponto.setAttribute('cx', RX(roc[k][0]).toFixed(1)); ponto.setAttribute('cy', RY(roc[k][1]).toFixed(1)); }
        VTZ.txt(lc, VTZ.fmtNum(c, { dec: 2 }));
        const ur2 = u(t, 'reais', 'chegada');
        for (const kk in pil) { S.altura(pil[kk], (Math.abs(vals[kk]) / 700) * ur2); S.alfa(pil[kk], ur2 > 0 ? 1 : 0); }
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z), a = {};
        for (const k in O) a[k] = w(O[k][0] + 13, 2, O[k][1] + 16);
        a.saiu = w(X0 - 12, 2, Z[1]); a.ficou = w(X0 - 12, 2, Z[0]);
        a.colA = w(O.VP[0] + 13, 0, O.FP[1] - 10); a.colN = w(O.FN[0] + 13, 0, O.FP[1] - 10); a.linS = w(O.FN[0] - 26, 0, O.FN[1] + 10); a.linF = w(O.VN[0] - 26, 0, O.VN[1] + 10);
        return a;
      },
    };
  };
})();
