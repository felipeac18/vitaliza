/* v_confusao.js · vídeo 2.4 (régua, AUC, ROC), 2.6 (um corte, quatro caixas) e 3.3 (matriz em R$, de confusao.js:matrizAula).
   O espectador entende: "AUC = chance de a nota de quem sai ser maior que a de quem fica; a ROC é a régua varrida; um corte dobra os
   pontos em 4 caixas; acurácia engana; precisão olha a linha de cima, recall a coluna; mexer no corte troca um pelo outro".
   Mapeamento: 1 ponto = 1 cliente do teste 01/08 · x = nota · raia da frente = saiu (coral), de trás = ficou (cinza) · vidro = corte;
   à direita do vidro = o modelo aponta (aceso) · ROC (coluna) = fração acesa de cada raia, ponderada, traçada ao vivo; área = AUC ·
   grade 2×2 no piso (mesma do 3.3): caixa acesa = a que a fala nomeia · medidores = acurácia, precisão (linha de cima), recall (coluna). */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.confusao = function (ctx) {
    const ma = VTZ.matrizAula(ctx), d = ctx.dados.teste, P = ctx.P.teste, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, E = VTZ.EST, n = d.n;
    const mine = VTZ.mkPassos([['regua@2.4.1', 2400], ['regua@2.4.2', 2400], ['regua@2.4.3', 2000], ['varre@2.4.1', 4200], ['varre@2.4.2', 2400], ['regua@2.6.1', 2200], ['regua@2.6.2', 1800]]
      .concat([...Array(12).keys()].map((k) => ['matriz.' + (k + 1), 2000]), [['varre@2.6.1', 2600], ['varre@2.6.2', 2600], ['varre@2.6.3', 2400]]));
    const T1 = mine[mine.length - 1].fim, rp = ma.passos.map((p) => ({ ...p, ini: p.ini + T1, fim: p.fim + T1 })), passos = mine.concat(rp), pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim;
    const tstar = VTZ.num('threshold.cupom.t_operacional', 0.3), X0 = -120, Z = { 1: 14, 0: -14 };
    const qR = VTZ.Q(n), por = {};
    for (let i = 0; i < n; i++) { const b = Math.min(59, Math.floor(d.score[i] * 100)), k = d.rotulo[i] + ':' + b; (por[k] || (por[k] = [])).push(i); }
    for (const k in por) { const [r, b] = k.split(':').map(Number); por[k].forEach((i, j) => { const c = Math.floor(j / 12), q = j % 12; qR.p(i, X0 + b * 3.8 + (q % 2) * 1.12, 0.6 + c * 1.12, Z[r] + Math.floor(q / 2) * 1.12 - 3); }); }
    for (let i = 0; i < n; i++) VTZ.pintar(qR, i, d.rotulo[i] ? E.saiu : E.neutro);
    // par de pontos (um que saiu, um que ficou) para a AUC
    let iS = 0, iF = 0; for (let i = 0; i < n; i++) { if (d.rotulo[i] && Math.abs(d.score[i] - 0.32) < Math.abs(d.score[iS] - 0.32)) iS = i; if (!d.rotulo[i] && Math.abs(d.score[i] - 0.12) < Math.abs(d.score[iF] - 0.12)) iF = i; }
    const qPar = qR.copia(); qPar.t(iS, 4, 0).t(iF, 4, 0); qPar.c(iF, VTZ.rgb(C.texto));
    VTZ.noMundo(ctx, qR, qPar);
    const vid = S.vidro(46, 30, C.texto); g.add(vid);
    // ROC ponderada
    const cortes = []; for (let c = 0.6; c >= -0.0001; c -= 0.005) cortes.push(Math.max(0, c));
    let Wp = 0, Wn = 0; for (let i = 0; i < n; i++) (d.rotulo[i] ? (Wp += d.peso[i]) : (Wn += d.peso[i]));
    const stat = (c) => { let tp = 0, fp = 0; for (let i = 0; i < n; i++) if (d.score[i] >= c) (d.rotulo[i] ? (tp += d.peso[i]) : (fp += d.peso[i])); return [fp / Wn, tp / Wp, tp / Math.max(1e-9, tp + fp)]; };
    const roc = cortes.map(stat);
    // coluna: ROC e medidores (zona da coluna de texto)
    const zona = document.createElement('div'); zona.className = 'conf-zona'; // vai para VTZ.aulaZona no 1º seek (a coluna nasce depois da cena)
    zona.innerHTML = '<svg class="roc" width="440" height="440" viewBox="0 0 440 440"><rect x="40" y="10" width="380" height="380" fill="none" stroke="#24364A" stroke-width="2"/><path d="M40 390 L420 10" stroke="#A9B8C4" stroke-dasharray="8 8" stroke-width="2"/>' +
      '<path class="area" fill="rgba(31,214,155,.22)"/><path class="cv" fill="none" stroke="#1FD69B" stroke-width="5"/><circle class="pt" r="9" fill="#FFD25E"/><text x="230" y="430" fill="#A9B8C4" font-size="24" text-anchor="middle">fração de quem ficou acesa</text></svg>' +
      '<div class="med" style="display:flex;flex-direction:column;gap:14px">' + ['acurácia', 'precisão', 'recall'].map((m) => `<div><small style="font:600 26px/30px var(--f);color:#A9B8C4">${m}</small><div style="height:26px;background:#24364A;border-radius:8px;position:relative"><i class="b-${m.normalize('NFD').replace(/[^a-z]/g, '')}" style="position:absolute;left:0;top:0;bottom:0;border-radius:8px;background:#FFD25E"></i></div></div>`).join('') + '<b class="selo" style="align-self:flex-start;font:800 30px/36px var(--f);color:#07111C;background:#FF7563;padding:4px 14px;border-radius:8px">engana</b></div>';
    const RX = (v) => 40 + v * 380, RY = (v) => 390 - v * 380, cv = zona.querySelector('.cv'), area = zona.querySelector('.area'), pt = zona.querySelector('.pt'), roc0 = zona.querySelector('.roc'), medw = zona.querySelector('.med'), selo = zona.querySelector('.selo');
    const bA = zona.querySelector('.b-acuracia'), bP = zona.querySelector('.b-precisao'), bR = zona.querySelector('.b-recall');
    const VP = VTZ.num('threshold.matriz_confusao_t_star.vp.n', 144), FP = VTZ.num('threshold.matriz_confusao_t_star.fp.n', 141), FN = VTZ.num('threshold.matriz_confusao_t_star.fn.n', 582), VN = VTZ.num('threshold.matriz_confusao_t_star.vn.n', 4542);
    // 2.6: realce das caixas na grade do piso (mesma geometria de matrizAula: célula 70, centros ±37)
    const cel = { vp: [37, 37], fp: [37, -37], fn: [-37, 37], vn: [-37, -37] }, real = {};
    for (const k in cel) { const m = new T.Mesh(new T.BoxGeometry(70, 0.6, 70), new T.MeshBasicMaterial({ color: k === 'vp' ? C.pulso : k === 'fp' ? C.sol : k === 'fn' ? C.pulso : C.texto, transparent: true, opacity: 0.22, depthWrite: false }));
      m.position.set(cel[k][0], 0.4, cel[k][1]); g.add(m); real[k] = m; }
    const linha = new T.Mesh(new T.BoxGeometry(150, 0.7, 74), new T.MeshBasicMaterial({ color: C.sol, transparent: true, opacity: 0.18, depthWrite: false })), coluna = linha.clone();
    linha.scale.set(1, 1, 1); g.add(linha); coluna.scale.set(74 / 150, 1, 150 / 74); g.add(coluna);
    const c0 = { alvo: [0, 0, 0], elev: 24, azim: -4, dist: 400, fov: 30 }, bxR = [-130, 0, -22, 110, 20, 22];
    mine.forEach((p) => { p.bx = bxR; p.cam = c0; }); for (let k = 1; k <= 12; k++) pp['matriz.' + k].bx = (t) => { const b = ma.caixa(rp[0].fim - 1); return [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z]; };
    for (let k = 1; k <= 12; k++) pp['matriz.' + k].cam = { alvo: [0, 0, 0], elev: 50, azim: -2, dist: 400, fov: 30 };
    const soma = ctx.el.querySelector('[data-ancora="soma"]');
    const corteDe = (t) => { if (em('varre@2.4.1', t)) return 0.6 - VTZ.ease.viagem(u(t, 'varre@2.4.1', 'linear')) * 0.6; if (em('varre@2.4.2', t)) return 0;
      if (em('regua@2.6.1', t)) return VTZ.lerp(0.6, tstar, u(t, 'regua@2.6.1')); if (em('varre@2.6.1', t)) return VTZ.lerp(tstar, 0.12, u(t, 'varre@2.6.1')); if (em('varre@2.6.2', t)) return VTZ.lerp(0.12, 0.5, u(t, 'varre@2.6.2'));
      if (em('varre@2.6.3', t)) return VTZ.lerp(0.5, tstar, u(t, 'varre@2.6.3')); return tstar; };
    return {
      id: 'confusao', prova: 'AUC diz se o modelo presta; o corte diz onde agir; o erro tem preço.', passos, entrada: () => ({ teste: qR }), saida: ma.saida,
      cam: (t) => (t >= T1 ? ma.cam(t - T1) : AV.cam(t, passos, c0)), caixa: (t) => (t >= T1 ? ma.caixa(t - T1) : AV.caixa(t, passos)),
      ancoras: (t) => (t >= T1 ? ma.ancoras(t - T1) : {}),
      seek(t) {
        const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        if (!zona.parentNode && VTZ.aulaZona) VTZ.aulaZona.appendChild(zona);
        [vid, linha, coluna, ...Object.values(real)].forEach((o) => vis(o, 0)); zona.style.display = 'none';
        if (t >= T1) { ma.seek(t - T1); return; }
        const mtz = ate('matriz.1', 'matriz.12', t);
        ma.seek(mtz ? (em('matriz.1', t) ? u(t, 'matriz.1', 'linear') * (rp[0].dur - 1) : rp[0].dur - 1) : 0); if (soma) { soma.style.opacity = 0; soma.style.visibility = 'hidden'; }
        P.u.uRespiro.value = 0.5;
        if (!mtz) { // régua
          P.ordem(P.ordemPadrao); P.alfa(1); P.u.uSpread.value = 0.4; P.dados(d.score, null);
          if (em('regua@2.4.1', t)) P.par(qR, qR, 1, 1, 0); else if (em('regua@2.4.2', t)) P.par(qR, qPar, u(t, 'regua@2.4.2'), u(t, 'regua@2.4.2'), 0); else P.parado(qR);
          const c = corteDe(t), varre = ate('varre@2.4.1', 'varre@2.4.2', t) || t >= pp['regua@2.6.1'].ini;
          vid.position.set(X0 + c * 380, 0, 0); vis(vid, varre ? 1 : 0); P.corte(1, c, varre ? 1 : 0, 0b1111, C.sol);
          if (ate('regua@2.4.3', 'varre@2.4.2', t) || ate('varre@2.6.1', 'varre@2.6.3', t)) {
            zona.style.display = 'block'; const k = Math.min(roc.length - 1, Math.round(((0.6 - c) / 0.6) * (roc.length - 1)));
            const kmax = em('varre@2.4.2', t) || t >= pp['varre@2.6.1'].ini ? roc.length - 1 : em('regua@2.4.3', t) ? 0 : k;
            cv.setAttribute('d', roc.slice(0, kmax + 1).map((p, j) => (j ? 'L' : 'M') + RX(p[0]).toFixed(1) + ' ' + RY(p[1]).toFixed(1)).join(' '));
            area.setAttribute('d', cv.getAttribute('d') + ` L${RX(1)} ${RY(0)} L${RX(0)} ${RY(0)} Z`); area.setAttribute('opacity', em('varre@2.4.2', t) ? u(t, 'varre@2.4.2') : 0);
            pt.setAttribute('cx', RX(roc[k][0]).toFixed(1)); pt.setAttribute('cy', RY(roc[k][1]).toFixed(1));
            const ver = t >= pp['varre@2.6.1'].ini; roc0.style.display = ver ? 'none' : 'block'; medw.style.display = ver ? 'flex' : 'none'; selo.style.display = 'none';
            if (ver) { const s = stat(c); bA.parentNode.parentNode.style.display = 'none'; bP.parentNode.parentNode.style.display = 'block'; bR.parentNode.parentNode.style.display = 'block'; bP.style.width = (s[2] * 100).toFixed(1) + '%'; bR.style.width = (s[1] * 100).toFixed(1) + '%'; }
          }
          return;
        }
        // 2.6 · matriz: caixas acesas na ordem da fala; acurácia; precisão (linha de cima = aponta) e recall (coluna de quem saiu)
        const caixaDo = { 2: 'vp', 3: 'fp', 4: 'fn', 5: 'vn' };
        for (let k = 2; k <= 5; k++) if (em('matriz.' + k, t)) vis(real[caixaDo[k]], 0.4 + 0.6 * Math.sin(Math.PI * Math.min(1, u(t, 'matriz.' + k) * 1.5)));
        if (em('matriz.6', t)) for (const k in real) vis(real[k], u(t, 'matriz.6') * 0.6);
        if (em('matriz.8', t)) { zona.style.display = 'block'; roc0.style.display = 'none'; medw.style.display = 'flex'; bP.parentNode.parentNode.style.display = 'none'; bR.parentNode.parentNode.style.display = 'none';
          bA.parentNode.parentNode.style.display = 'block'; bA.style.width = ((VP + VN) / (VP + FP + FN + VN) * 100 * u(t, 'matriz.8')).toFixed(1) + '%'; selo.style.display = u(t, 'matriz.8') > 0.6 ? 'block' : 'none'; }
        // precisão: coluna "aponta" (x > 0) = VP ÷ (VP + FP); recall: linha "saiu" (z > 0) = VP ÷ (VP + FN)
        if (em('matriz.9', t)) { coluna.position.set(37, 0.5, 0); vis(coluna, u(t, 'matriz.9')); vis(real.vp, 0.8); vis(real.fp, 0.5); }
        if (em('matriz.10', t)) { linha.position.set(0, 0.5, 37); vis(linha, u(t, 'matriz.10')); vis(real.vp, 0.8); vis(real.fn, 0.5); }
        if (em('matriz.11', t) || em('matriz.12', t)) { vis(real.vp, 0.3); }
      },
    };
  };
})();
