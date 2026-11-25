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
      matriz: { alvo: [-24, 6, -8], elev: 56, azim: -6, dist: 270, fov: 28, jx: 0.36, jy: 0.6 }, reais: { alvo: [-24, 14, -6], elev: 30, azim: -16, dist: 210, fov: 30, jx: 0.5, jy: 0.55 } };
    passos[0].cam = cams.regua; passos[2].cam = cams.matriz; passos[3].cam = cams.reais;
    const cont = {}; for (const k in cel) cont[k] = cel[k].length;
        if (!ctx.el.querySelector('[data-cel]')) { // vídeo-aula: a cena cria os rótulos das quatro caixas
      const nomes = { VP: ['placa verde', 'acertou', 'validacao.confusao.cupom.C.vp.brl_total'], FP: ['placa sol', 'alarme falso', 'validacao.confusao.cupom.C.fp.brl_total'],
        FN: ['placa coral', 'deixou passar', 'validacao.confusao.cupom.C.fn.brl_total'], VN: ['placa', 'acertou quieto', 'validacao.confusao.cupom.C.vn.brl_total'] };
      for (const k in nomes) { const e = document.createElement('div'); e.className = nomes[k][0]; e.dataset.ancora = k; e.dataset.passo = 'matriz';
        e.innerHTML = nomes[k][1] + ': <span data-cel="' + k + '"></span><small>' + VTZ.brl(vals[k]) + ' no total</small>'; ctx.el.appendChild(e); }
    }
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
  /* Vídeo-aula (3.3): a matriz de confusão como GRADE 2×2 no chão, com eixos escritos no próprio piso
     (linhas = aconteceu: saiu / ficou; colunas = o modelo disse: desafio / cupom). Cada célula: os pontos do teste que caem nela,
     a contagem (reescalada para os clientes do P1 por ciclo) e o R$ da célula; o pilar de R$ cresce DENTRO da célula
     (verde = ganho, coral = perda; 1 u = R$ 600) e no fim os quatro pilares viajam e se empilham num pilar único: os verdes
     somam, os corais descontam do topo, e o que sobra é a soma = lucro da camada por ciclo. */
  VTZ.matrizAula = (ctx) => matrizAula(ctx); // usada por v_confusao.js (vídeo)
  function matrizAula(ctx) {
    const d = ctx.dados.teste, P = ctx.P.teste, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST, C = VTZ.COR;
    const passos = [{ id: 'reais.1', dur: 2600 }, { id: 'reais.2', dur: 2200 }, { id: 'reais.3', dur: 2200 }, { id: 'reais.4', dur: 3400 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), n = d.n, tstar = VTZ.num('threshold.cupom.t_operacional', 0.3);
    const K = 'threshold.matriz_confusao_t_star.', ks = ['vp', 'fn', 'fp', 'vn'];
    const val = { vp: VTZ.num('threshold.matriz_confusao_t_star.vp.brl_total', 0), fn: VTZ.num('threshold.matriz_confusao_t_star.fn.brl_total', 0),
      fp: VTZ.num('threshold.matriz_confusao_t_star.fp.brl_total', 0), vn: VTZ.num('threshold.matriz_confusao_t_star.vn.brl_total', 0) };
    const cnt = { vp: VTZ.num('threshold.matriz_confusao_t_star.vp.n', 0), fn: VTZ.num('threshold.matriz_confusao_t_star.fn.n', 0),
      fp: VTZ.num('threshold.matriz_confusao_t_star.fp.n', 0), vn: VTZ.num('threshold.matriz_confusao_t_star.vn.n', 0) }; void K;
    const soma = VTZ.num('deriv.matriz_t_star_soma_brl', 0), base = ks.reduce((a, k) => a + cnt[k], 0);
    // célula: coluna (0 desafio, 1 cupom) × linha (0 saiu = frente, 1 ficou = fundo)
    const CEL = { vp: [1, 0], fn: [0, 0], fp: [1, 1], vn: [0, 1] }, LADO = 70, cx = (c) => (c ? 1 : -1) * (LADO / 2 + 2), cz = (r) => (r ? -1 : 1) * (LADO / 2 + 2);
    const NOME = { vp: ['VP', 'acertou'], fn: ['FN', 'deixou passar'], fp: ['FP', 'alarme falso'], vn: ['VN', 'acertou quieto'] };
    // pontos: régua (raias por desfecho) → blocos nas células
    const X0 = -120, Z = { 1: 14, 0: -14 }, qR = VTZ.Q(n), qM = VTZ.Q(n), cel = { vp: [], fn: [], fp: [], vn: [] }, por = {};
    for (let i = 0; i < n; i++) { const b = Math.min(59, Math.floor(d.score[i] * 100)), k = d.rotulo[i] + ':' + b; (por[k] || (por[k] = [])).push(i); }
    for (const k in por) { const [r, b] = k.split(':').map(Number); por[k].forEach((i, j) => { const c = Math.floor(j / 12), q = j % 12; qR.p(i, X0 + b * 3.8 + (q % 2) * 1.12, 0.6 + c * 1.12, Z[r] + Math.floor(q / 2) * 1.12 - 3); }); }
    for (let i = 0; i < n; i++) {
      const e = d.rotulo[i] ? E.saiu : E.neutro; VTZ.pintar(qR, i, e); VTZ.pintar(qM, i, e);
      if (d.publico[i] !== 0) { qM.p(i, 0, -30, 0); qM.t(i, 0, 0); continue; }
      const ap = d.score[i] >= tstar; cel[d.rotulo[i] ? (ap ? 'vp' : 'fn') : (ap ? 'fp' : 'vn')].push(i);
    }
    for (const k of ks) { const [c, r] = CEL[k]; VTZ.formas.bloco(qM, cel[k], [cx(c) - 31, 0.6, cz(r) + 2], 22, 26, 1.2); }
    VTZ.noMundo(ctx, qR, qM);
    // piso escrito: grade, eixos e textos das células (camada base) + camada de R$ (entra com os pilares)
    const PX = 8, X_0 = -150, X_1 = 82, Z_0 = -118, Z_1 = 90, W = (X_1 - X_0) * PX, Hh = (Z_1 - Z_0) * PX;
    const tx = (x) => (x - X_0) * PX, tz = (z) => (z - Z_0) * PX;
    function camada(desenha) {
      const c = document.createElement('canvas'); c.width = W; c.height = Hh; const tex = new T.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = T.SRGBColorSpace;
      const m = new T.Mesh(new T.PlaneGeometry(X_1 - X_0, Z_1 - Z_0), new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
      m.rotation.x = -Math.PI / 2; m.position.set((X_0 + X_1) / 2, 0.08, (Z_0 + Z_1) / 2); m.renderOrder = -5; g.add(m);
      const pinta = () => { const x = c.getContext('2d'); x.clearRect(0, 0, W, Hh); desenha(x); tex.needsUpdate = true; };
      pinta(); if (document.fonts) document.fonts.ready.then(pinta); return m;
    }
    const F = (w, px) => w + ' ' + px + 'px Archivo, sans-serif';
    const piso = camada((x) => {
      x.textBaseline = 'middle';
      for (const k of ks) { const [c, r] = CEL[k], x0 = tx(cx(c) - LADO / 2), z0 = tz(cz(r) - LADO / 2);
        x.fillStyle = c ? 'rgba(255,210,94,0.08)' : 'rgba(31,214,155,0.07)'; x.fillRect(x0, z0, LADO * PX, LADO * PX);
        x.strokeStyle = '#3A5370'; x.lineWidth = 5; x.strokeRect(x0, z0, LADO * PX, LADO * PX);
        x.textAlign = 'left'; x.fillStyle = '#EEF3F1'; x.font = F(800, 76); x.fillText(NOME[k][0] + ' · ' + VTZ.fmtNum(Math.round(cnt[k]), { dec: 0 }), x0 + 28, z0 + 62);
        x.fillStyle = '#A9B8C4'; x.font = F(500, 52); x.fillText(NOME[k][1], x0 + 28, z0 + 132); }
      x.textAlign = 'center'; x.fillStyle = '#A9B8C4'; x.font = F(600, 54); x.fillText('o modelo disse', tx(0), tz(-LADO - 22));
      x.fillStyle = '#1FD69B'; x.font = F(800, 84); x.fillText('desafio', tx(cx(0)), tz(-LADO - 10));
      x.fillStyle = '#FFD25E'; x.fillText('cupom', tx(cx(1)), tz(-LADO - 10));
      x.textAlign = 'right'; x.fillStyle = '#A9B8C4'; x.font = F(600, 54); x.fillText('aconteceu', tx(-LADO - 6), tz(0));
      x.fillStyle = '#FF7563'; x.font = F(800, 84); x.fillText('saiu', tx(-LADO - 6), tz(cz(0)));
      x.fillStyle = '#C9D4DC'; x.fillText('ficou', tx(-LADO - 6), tz(cz(1)));
      x.textAlign = 'center'; x.fillStyle = '#7F93A3'; x.font = F(500, 44); x.fillText('clientes do P1 por ciclo (' + VTZ.fmtNum(Math.round(base), { dec: 0 }) + ') · corte do cupom ' + VTZ.fmtNum(tstar, { dec: 2 }), tx(0), tz(LADO + 9));
    });
    const reais = {}; for (const k of ks) reais[k] = camada((x) => { const [c, r] = CEL[k]; x.textBaseline = 'middle'; x.textAlign = 'left';
      x.fillStyle = val[k] >= 0 ? '#1FD69B' : '#FF7563'; x.font = F(800, 64); x.fillText(VTZ.brl(val[k]), tx(cx(c) - LADO / 2) + 28, tz(cz(r) - LADO / 2) + 206); });
    // pilares de R$ (dentro da célula, canto da frente à direita) e o pilar-soma à direita da grade
    const ESC = 1 / 320, h = {}, pil = {}, sb = {}, COR = { vp: C.vital, fn: C.verdeMarca, fp: C.pulso, vn: C.pulso }, POS = {};
    for (const k of ks) { const [c, r] = CEL[k]; h[k] = Math.abs(val[k]) * ESC; POS[k] = [cx(c) + 24, cz(r) + 20];
      pil[k] = S.pilar(k === 'fp' || k === 'vn' ? 16.6 : 16, k === 'fp' || k === 'vn' ? 16.6 : 16, COR[k]); g.add(pil[k]);
      sb[k] = S.sombra(16); sb[k].position.set(POS[k][0], 0, POS[k][1]); g.add(sb[k]); }
    const XS = 116, ZS = 6, sbS = S.sombra(20); sbS.position.set(XS, 0, ZS); g.add(sbS);
    const topoV = h.vp + h.fn, alvoSoma = soma * ESC;
    const L = document.createElement('div'); L.className = 'placa verde'; L.dataset.ancora = 'soma'; ctx.el.appendChild(L);
    L.textContent = 'soma = lucro da camada'; void soma;
    const cam = { alvo: [0, 0, 0], elev: 50, azim: -2, dist: 300, fov: 30, jx: 0.35, jy: 0.53 };
    passos.forEach((p) => (p.cam = cam));
    const arco = (k, a, b, y0) => [VTZ.lerp(a[0], b[0], k), y0 + 26 * Math.sin(Math.PI * k), VTZ.lerp(a[1], b[1], k)];
    return {
      id: 'confusao', prova: 'A matriz de confusão vira uma conta em reais; a soma é o lucro da camada.', passos,
      cam: () => cam, entrada: () => ({ teste: qR }), saida: () => ({ teste: qM }),
      seek(t) {
        P.ordem(P.ordemPadrao); P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0; P.u.uRespiro.value = 0.6; P.dados(d.score, null);
        const u1 = u(t, 'reais.1'), u2 = u(t, 'reais.2', 'chegada'), u3 = u(t, 'reais.3', 'chegada'), u4 = u(t, 'reais.4', 'linear');
        P.par(qR, qM, VTZ.clamp(u1 * 1.3), VTZ.clamp(u1 * 1.3), 14);
        S.alfa(piso, VTZ.clamp((u1 - 0.15) * 2.5));
        const cresce = { vp: u2, fp: u2, fn: u3, vn: u3 };
        for (const k of ks) S.alfa(reais[k], VTZ.clamp(cresce[k] * 2) * (1 - VTZ.clamp((u4 - 0.1) * 4) * 0.6));
        // empilhar: verdes viajam (0–0,4), corais pousam no topo (0,3–0,65), o topo desce o que os corais descontam (0,65–0,9)
        const kv = VTZ.ease.viagem(VTZ.clamp(u4 / 0.4)), kc = VTZ.ease.viagem(VTZ.clamp((u4 - 0.3) / 0.35)), ks_ = VTZ.ease.chegada(VTZ.clamp((u4 - 0.65) / 0.25));
        const desc = (h.fp + h.vn) * ks_, topo = topoV - desc;
        const fim = { vp: [XS, 0], fn: [XS, h.vp], fp: [XS, topo - h.fp * (1 - ks_)], vn: [XS, topo - (h.fp + h.vn) * (1 - ks_)] };
        for (const k of ks) {
          const kk = k === 'vp' || k === 'fn' ? kv : kc, a = POS[k], b = [XS, ZS], [x, y, z] = arco(kk, a, b, kk > 0 ? VTZ.lerp(0, fim[k][1], kk) : 0);
          pil[k].position.set(x, y, z);
          let hh = h[k] * cresce[k]; if (k === 'fn') hh -= (h.fp + h.vn) * ks_; if (k === 'fp' || k === 'vn') hh *= 1 - ks_;
          S.altura(pil[k], Math.max(0, hh)); S.alfa(pil[k], cresce[k] > 0 && hh > 0.02 ? 1 : 0);
          sb[k].position.set(x, 0, z); S.alfa(sb[k], cresce[k] > 0 && kk < 0.98 ? 0.8 : 0);
        }
        S.alfa(sbS, kv > 0.5 ? 1 : 0);
        const la = VTZ.clamp((u4 - 0.85) / 0.15); L.style.opacity = la; L.style.visibility = la > 0.01 ? 'inherit' : 'hidden';
        void alvoSoma;
      },
      caixa(t) {
        const u4 = VTZ.ease.viagem(VTZ.clamp((t - passos[3].ini) / (passos[3].dur * 0.4))), top = Math.max(16, h.fn * VTZ.clamp((t - passos[2].ini) / passos[2].dur) + 6);
        return new T.Box3(new T.Vector3(X_0 + 18, 0, Z_0 + 16), new T.Vector3(VTZ.lerp(X_1, XS + 16, u4), VTZ.lerp(top, topoV + 8, u4), Z_1));
      },
      ancoras() { const o = ctx.origem; return { soma: new T.Vector3(o.x + XS, o.y + alvoSoma + 6, o.z + ZS) }; },
    };
  }
})();
