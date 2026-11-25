/* sorteio.js · vídeo 3.1. O espectador entende: "risco não é efeito; o sorteio de 10/08 fez 4 grupos iguais, então a diferença de saída
   entre eles é causa; o cupom no mensal reduz a saída com folga; com 30 comparações, Holm separa o que é sorte; existem 4 tipos de
   pessoa e só os persuadíveis dão valor".
   Mapeamento: 1 ponto = 1 sorteado (14.120) · 4 blocos = 4 braços (controle, desafio, cupom, conteúdo); cor no bloco = estrato (mensal,
   anual ativo, anual parado, desligado) e a sobreposição mostra a mesma composição · pilares = tamanho de cada braço (balanceamento)
   · coral no chão = quem saiu até 30/09 · grades de 100 = saída por 100 sem e com desafio (verde = quem deixou de sair) · barra que desce
   = efeito (p.p.) que reduz a saída; bigode = IC95%; cinza = cruza o zero · 30 barras = comparações, altura = −log10(p); peneira = limiar
   de Holm (afrouxa da esquerda para a direita); acima dela = sobrevive (verde reduz, coral piora) · 4 quadrantes = tipos de uplift. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenas.sorteio = function (ctx) {
    const P = ctx.P.carteira, I = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, E = VTZ.EST, rgb = VTZ.rgb;
    const raw = atob((document.getElementById('dados-campanha') || {}).textContent || ''), nc = Math.floor(raw.length / 4), by = (k, i) => raw.charCodeAt(k * nc + i);
    const passos = VTZ.mkPassos([['voo.1', 2400], ['voo.2', 2200], ['voo.3', 3400], ['voo.4', 2000], ['voo.5', 3000], ['voo.6', 2200], ['saidas.1', 2600], ['saidas.2', 2200], ['saidas.3', 2600], ['saidas.4', 2400],
      ['barras_ic.1', 2600], ['barras_ic.2', 2000], ['barras_ic.3', 2000], ['barras_ic.4', 2000], ['holm.1', 2800], ['holm.2', 2200], ['holm.3', 3000], ['holm.4', 2600], ['holm.5', 2200], ['barras_ic.5', 2400],
      ['quatro_tipos.1', 2800], ['quatro_tipos.2', 2200], ['quatro_tipos.3', 2400]]), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim;
    const n = P.n, ESTC = [rgb(C.p1), rgb(C.p3), rgb(C.p2), rgb(C.apagado)], XB = [-120, -40, 40, 120];
    // quadros: régua solta no ar → grade de largada → 4 blocos (ordenados por estrato) → sobrepostos → saídas no chão
    const qAr = VTZ.Q(n), qG = VTZ.Q(n), qB = VTZ.Q(n), qSob = VTZ.Q(n), qS = VTZ.Q(n);
    const por = [[], [], [], []]; for (let i = 0; i < nc; i++) por[by(0, i)].push(i); por.forEach((l) => l.sort((a, b) => by(1, a) - by(1, b)));
    for (let i = 0; i < n; i++) { const h = VTZ.hash(i, 2), h2 = VTZ.hash(i, 3);
      if (i >= nc) { for (const q of [qAr, qG, qB, qSob, qS]) q.p(i, 0, -50, 0).t(i, 0, 0); continue; }
      qAr.p(i, -160 + h * 320, 30 + h2 * 50, -60 + VTZ.hash(i, 4) * 120); qG.p(i, -77 + (i % 118) * 1.3, 0.6, -75 + Math.floor(i / 118) * 1.3);
      const c = ESTC[by(1, i)]; for (const q of [qAr, qG]) q.c(i, rgb(C.neutro)).t(i, 0.9, 0); for (const q of [qB, qSob, qS]) q.c(i, c).t(i, 0.9, 0); }
    por.forEach((l, b) => l.forEach((i, k) => { const x = (k % 40) * 1.3 - 26, z = Math.floor(k / 40) % 40 * 1.3 - 26, y = 0.6 + Math.floor(k / 1600) * 1.3;
      qB.p(i, XB[b] + x, y, z); qSob.p(i, x, y, z); qS.p(i, XB[b] + x, y, z);
      if (by(2, i)) { qS.p(i, XB[b] - 26 + (k % 40) * 1.3, 0.3, 32 + VTZ.hash(i, 6) * 8).c(i, rgb(C.pulso)); } }));
    VTZ.noMundo(ctx, qAr, qG, qB, qSob, qS);
    const nomes = ['controle', 'desafio', 'cupom', 'conteúdo'].map((s, b) => { const sp = AV.sprite(s, '#EEF3F1', 9); sp.position.set(XB[b], 14, -36); g.add(sp); return sp; });
    const srm = por.map((l, b) => { const m = S.pilar(14, 6, C.dinheiro); m.position.set(XB[b], 0, -58); g.add(m); return m; }), ok = AV.sprite('✓', '#1FD69B', 16); ok.position.set(170, 30, -58); g.add(ok);
    const cal = AV.sprite('10/08', '#FFD25E', 16); cal.position.set(0, 30, -90); g.add(cal);
    const dias = VTZ.num('deriv.dias_campanha', 51), regD = [dias, 60].map((v, j) => { const m = new T.Mesh(new T.BoxGeometry(1, 4, 6).translate(0.5, 2, 0), new T.MeshStandardMaterial({ color: j ? C.sec : C.sol })); m.position.set(-100, 0, 60 + j * 10); g.add(m); return { m, v }; });
    // grades de 100 (mensal): controle × desafio; verdes = deixaram de sair
    const s0 = VTZ.num('deriv.mensal_sem_contato_100', 14.6), s1 = VTZ.num('deriv.mensal_com_contato_100', 11.1);
    const qI = AV.sumir(VTZ.Q(I.n), 0, I.n); AV.grade(qI, 0, -90, -30, 7, rgb(C.neutro), 5); AV.grade(qI, 100, 20, -30, 7, rgb(C.neutro), 5);
    const pos0 = (k, n0) => Math.round(k * (99 / n0) + 2); for (let k = 0; k < Math.ceil(s0); k++) { qI.c(pos0(k, Math.ceil(s0)), rgb(C.pulso)); qI.c(100 + pos0(k, Math.ceil(s0)), rgb(C.pulso)); }
    const qI2 = qI.copia(); for (let k = Math.round(s1); k < Math.ceil(s0); k++) qI2.c(100 + pos0(k, Math.ceil(s0)), rgb(C.vital));
    // quatro tipos: 25 em cada quadrante
    const qQ = AV.sumir(VTZ.Q(I.n), 0, I.n), tipos = [rgb(C.vital), rgb(C.neutro), rgb(C.pulso), rgb(C.apagado)];
    for (let k = 0; k < 100; k++) { const q = Math.floor(k / 25), j = k % 25; qQ.p(k, (q % 2 ? 20 : -70) + (j % 5) * 9, 0, (q < 2 ? -50 : 10) + Math.floor(j / 5) * 9).c(k, tipos[q]).t(k, 6, q === 3 ? 1 : 2); }
    const qQ2 = qQ.copia(); for (let k = 25; k < 100; k++) qQ2.c(k, rgb(C.apagado));
    VTZ.noMundo(ctx, qI, qI2, qQ, qQ2);
    const qn = ['persuadíveis', 'garantidos', 'perdidos', 'não perturbe'].map((s, q) => { const sp = AV.sprite(s, '#EEF3F1', 7); sp.position.set((q % 2 ? 38 : -52), 12, q < 2 ? -62 : 64); g.add(sp); return sp; });
    // barras de efeito (mensal): desafio, cupom, conteúdo; + cupom no anual (barras_ic.5). 1 p.p. = 3 u, zero em y = 60
    const Y0 = 60, PPU = 300, bl = [['mensal_desafio', VTZ.num('campanha.mensal_desafio.efeito', 0), VTZ.num('campanha.mensal_desafio.ic_lo', 0), VTZ.num('campanha.mensal_desafio.ic_hi', 0), VTZ.num('campanha.mensal_desafio.p', 1)],
      ['mensal_cupom', VTZ.num('campanha.mensal_cupom.efeito', 0), VTZ.num('campanha.mensal_cupom.ic_lo', 0), VTZ.num('campanha.mensal_cupom.ic_hi', 0), VTZ.num('campanha.mensal_cupom.p', 1)],
      ['mensal_conteudo', VTZ.num('campanha.mensal_conteudo.efeito', 0), VTZ.num('campanha.mensal_conteudo.ic_lo', 0), VTZ.num('campanha.mensal_conteudo.ic_hi', 0), VTZ.num('campanha.mensal_conteudo.p', 1)],
      ['anual_cupom', VTZ.num('campanha.anual_ligado_cupom.efeito', 0), VTZ.num('campanha.anual_ligado_cupom.ic_lo', 0), VTZ.num('campanha.anual_ligado_cupom.ic_hi', 0), VTZ.num('campanha.anual_ligado_cupom.p', 1)]];
    const zeroL = new T.Mesh(new T.BoxGeometry(200, 0.8, 2), new T.MeshStandardMaterial({ color: C.texto })); zeroL.position.set(0, Y0, 0); g.add(zeroL);
    const barras = bl.map((b, j) => { const m = new T.Mesh(new T.BoxGeometry(22, 1, 8).translate(0, 0.5, 0), new T.MeshStandardMaterial({ color: C.vital, transparent: true })); m.position.set(-75 + j * 50, Y0, 0); g.add(m);
      const w = new T.Mesh(new T.BoxGeometry(1.4, 1, 1.4).translate(0, 0.5, 0), new T.MeshBasicMaterial({ color: C.texto, transparent: true })); w.position.set(m.position.x, 0, 6); g.add(w);
      const pS = AV.sprite('p ' + (b[4] < 0.001 ? '< 0,001' : VTZ.fmtNum(b[4], { dec: 2 })), '#FFD25E', 7); pS.position.set(m.position.x + 22, Y0 + 8, 0); g.add(pS); return { m, w, pS, b }; });
    // Holm: 30 barras (−log10 p), peneira em degraus
    const H = ctx.dados.series.holm || [], m30 = H.length || 30, XH = (i) => -145 + i * 10, LG = (p) => Math.min(9, -Math.log10(Math.max(1e-9, p))) * 9;
    const hb = H.map((h, i) => { const vive = h.p_holm <= 0.05, cor = h.nome === 'mensal_desafio' ? C.sol : !vive ? C.apagado : h.efeito < 0 ? C.vital : C.pulso;
      const m = new T.Mesh(new T.BoxGeometry(6, 1, 6).translate(0, 0.5, 0), new T.MeshStandardMaterial({ color: C.neutro, transparent: true })); m.position.set(XH(i), 0, 0); g.add(m); return { m, h, cor, vive }; });
    const pen = H.map((h, i) => { const m = new T.Mesh(new T.BoxGeometry(10, 0.8, 10), new T.MeshBasicMaterial({ color: C.sol, transparent: true, opacity: 0.6, depthWrite: false })); m.position.set(XH(i), LG(0.05 / (m30 - i)), 0); g.add(m); return m; });
    const BXa = [-150, 0, -100, 150, 50, 90], c0 = { alvo: [0, 0, 0], elev: 32, azim: -4, dist: 400, fov: 30 }, cB = { alvo: [0, 0, 0], elev: 8, azim: -4, dist: 400, fov: 30 };
    passos.forEach((p) => { p.bx = BXa; p.cam = c0; });
    ['voo.1', 'voo.2'].forEach((id) => (pp[id].bx = [-160, 0, -90, 160, 70, 60])); ['saidas.1', 'saidas.2'].forEach((id) => (pp[id].bx = [-150, 0, -60, 150, 30, 80]));
    ['saidas.3', 'saidas.4'].forEach((id) => (pp[id].bx = [-95, 0, -36, 92, 12, 56])); ['quatro_tipos.1', 'quatro_tipos.2', 'quatro_tipos.3'].forEach((id) => (pp[id].bx = [-80, 0, -70, 70, 14, 70]));
    ['barras_ic.1', 'barras_ic.2', 'barras_ic.3', 'barras_ic.4', 'barras_ic.5'].forEach((id) => { pp[id].bx = [-100, 30, -10, 110, 80, 10]; pp[id].cam = cB; });
    ['holm.1', 'holm.2', 'holm.3', 'holm.4', 'holm.5'].forEach((id) => { pp[id].bx = [-150, 0, -10, 150, 82, 10]; pp[id].cam = cB; });
    // Aula 0 (0.3): o mesmo sorteio, sem resultado. Os 4 braços se fecham num envelope lacrado (o resultado nunca foi aberto)
    const qEnv = VTZ.Q(n); for (let i = 0; i < n; i++) { if (i >= nc) { qEnv.p(i, 0, -50, 0).t(i, 0, 0); continue; } qEnv.p(i, -31 + (i % 140) * 0.45, 0.8, -22 + Math.floor(i / 140) * 0.45).c(i, rgb(C.neutro)).t(i, 0.8, 0); }
    VTZ.noMundo(ctx, qEnv);
    const env = VTZ.av.tela(78, 54, 10, (x, W, H) => { x.fillStyle = '#F5F8F6'; x.beginPath(); x.roundRect(0, 0, W, H, 16); x.fill(); x.strokeStyle = '#C5CEC9'; x.lineWidth = 8; x.beginPath(); x.moveTo(12, 14); x.lineTo(W / 2, H * 0.58); x.lineTo(W - 12, 14); x.stroke();
      x.fillStyle = '#E5A823'; x.beginPath(); x.arc(W / 2, H * 0.58, 92, 0, 7); x.fill(); x.fillStyle = '#FFC83D'; x.beginPath(); x.arc(W / 2, H * 0.58, 74, 0, 7); x.fill(); x.fillStyle = '#0D1B2A'; x.font = '800 54px Archivo, sans-serif'; x.textAlign = 'center'; x.fillText('10/08', W / 2, H * 0.58 + 19); });
    env.pinta('1'); env.rotation.x = -Math.PI / 2 + 0.5; g.add(env);
    const cena = {
      id: 'sorteio', prova: 'Só o sorteio prova causa; Holm peneira o acaso.', passos,
      // gráficos de barras (efeito, Holm): a câmera orbita devagar para o quadro nunca congelar
      cam: (t) => { const c = AV.cam(t, passos, c0); if (t >= pp['barras_ic.1'].ini && t < pp['barras_ic.5'].fim) return { ...c, azim: (c.azim || 0) + 7 * Math.sin(ctx.mundo.tempo.value / 1900), elev: (c.elev || 0) + 3 * Math.sin(ctx.mundo.tempo.value / 2600) }; return c; },
      caixa: (t) => AV.caixa(t, passos), entrada: () => ({ carteira: qAr }), saida: () => ({ carteira: qS }),
      seek(t) {
        const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0; P.ordem(P.ordemPadrao); I.esconder();
        [...nomes, ...srm, ok, cal, zeroL, ...qn, ...regD.map((x) => x.m)].forEach((o) => vis(o, 0)); barras.forEach((b) => { vis(b.m, 0); vis(b.w, 0); vis(b.pS, 0); }); hb.forEach((b) => vis(b.m, 0)); pen.forEach((m) => vis(m, 0));
        if (em('voo.1', t)) P.par(qAr, qAr, 1, 1, 0);
        else if (em('voo.2', t)) { P.par(qAr, qG, u(t, 'voo.2'), 1, 0); vis(cal, VTZ.clamp(u(t, 'voo.2') * 3)); }
        else if (em('voo.3', t)) P.par(qG, qB, u(t, 'voo.3'), u(t, 'voo.3'), 34);
        else if (em('voo.4', t) || em('voo.6', t)) P.parado(qB);
        else if (em('voo.5', t)) { const k = Math.sin(Math.PI * u(t, 'voo.5', 'linear')); P.par(qB, qSob, k, 1, 0); }
        else if (ate('saidas.1', 'saidas.2', t)) P.par(qB, qS, u(t, 'saidas.1'), u(t, 'saidas.1'), 0);
        else if (t >= pp['saidas.3'].ini) { P.parado(qS); P.alfa(0.12); }
        nomes.forEach((s) => vis(s, ate('voo.4', 'saidas.2', t) ? (em('voo.4', t) ? VTZ.clamp(u(t, 'voo.4') * 3) : 1) : 0));
        if (em('voo.6', t)) { const k = u(t, 'voo.6'); srm.forEach((m, b) => { S.altura(m, (por[b].length / nc) * 4 * 60 * k); vis(m, 1); }); vis(ok, VTZ.clamp(k * 2 - 1)); }
        if (em('saidas.2', t)) regD.forEach((o) => { o.m.scale.x = Math.max(0.01, o.v * 3 * u(t, 'saidas.2')); vis(o.m, 1); });
        if (ate('saidas.3', 'saidas.4', t)) { I.alfa(1); I.u.uSpread.value = 0.3; if (em('saidas.3', t)) { I.par(qI, qI, 1, 1, 0); I.alfa(u(t, 'saidas.3')); } else I.par(qI, qI2, 1, u(t, 'saidas.4'), 0); }
        // efeitos com IC
        if (ate('barras_ic.1', 'barras_ic.4', t) || em('barras_ic.5', t)) { vis(zeroL, 1); P.alfa(0); const ks = [u(t, 'barras_ic.1'), u(t, 'barras_ic.2'), u(t, 'barras_ic.3'), u(t, 'barras_ic.4')];
          barras.forEach((o, j) => { const [, ef, lo, hi] = o.b, k = j === 3 ? u(t, 'barras_ic.5') : VTZ.clamp(ks[0] * 2.2 - j * 0.4), e = ef * PPU * k;
            o.m.position.y = e < 0 ? Y0 + e : Y0; o.m.scale.y = Math.max(0.05, Math.abs(e)); const cruza = lo < 0 && hi > 0, cor = j === 3 ? C.pulso : cruza && ks[3] > 0.3 ? C.apagado : ef < 0 ? C.vital : C.pulso;
            o.m.material.color.setHex(cor); vis(o.m, k > 0 ? 1 : 0); o.w.position.y = Y0 + lo * PPU; o.w.scale.y = Math.max(0.05, (hi - lo) * PPU); vis(o.w, (j === 3 ? k : ks[1]) > 0 ? 1 : 0);
            vis(o.pS, j === 1 || j === 2 ? ks[2] : 0); }); }
        // Holm
        if (ate('holm.1', 'holm.5', t)) { P.alfa(0); const k1 = u(t, 'holm.1'), k3 = u(t, 'holm.3'), k4 = u(t, 'holm.4');
          hb.forEach((o, i) => { const a = VTZ.clamp(k1 * 2.5 - i / m30); o.m.scale.y = Math.max(0.05, LG(o.h.p) * a); let cor = C.neutro;
            if (em('holm.2', t) && i >= 10 && i % 4 === 1) cor = Math.sin(ctx.mundo.tempo.value / 120) > 0 ? C.sol : C.neutro;
            if (t >= pp['holm.4'].ini) cor = o.vive || o.h.nome === 'mensal_desafio' ? o.cor : C.apagado; if (t >= pp['holm.4'].ini && !o.vive && o.h.nome !== 'mensal_desafio') { vis(o.m, 1 - 0.6 * k4); } else vis(o.m, a > 0 ? 1 : 0);
            o.m.material.color.setHex(cor); });
          pen.forEach((m, i) => { m.position.y = LG(0.05 / (m30 - i)) + (1 - VTZ.ease.chegada(k3)) * 60; vis(m, t >= pp['holm.3'].ini ? 0.6 : 0); }); }
        // quatro tipos
        if (ate('quatro_tipos.1', 'quatro_tipos.3', t)) { P.alfa(0); I.alfa(1); I.u.uSpread.value = 0.3; if (em('quatro_tipos.1', t)) I.par(qQ, qQ, 1, 1, 0); else if (em('quatro_tipos.2', t)) I.par(qQ, qQ2, 1, u(t, 'quatro_tipos.2'), 0); else { I.parado(qQ2); I.alfa(1 - u(t, 'quatro_tipos.3') * 0.8); }
          qn.forEach((s, q) => vis(s, VTZ.clamp(u(t, 'quatro_tipos.1') * 3) * (t >= pp['quatro_tipos.2'].ini && q > 0 ? 0.35 : 1))); }
        S.alfa(env, 0);
      },
    };
    const fe = (t, f) => { const k = VTZ.ease.viagem(VTZ.clamp(f / 0.55)), ke = VTZ.ease.chegada(VTZ.clamp((f - 0.45) / 0.35)); P.ordem(P.ordemPadrao); P.u.uSpread.value = 0.3; P.par(qB, qEnv, k, k, 10); P.alfa(1 - 0.85 * ke);
      nomes.forEach((sp) => S.alfa(sp, 1 - VTZ.clamp(f * 3))); S.alfa(env, ke); env.position.set(0, 4 + (1 - ke) * 30 + 1.2 * Math.sin(ctx.mundo.tempo.value / 700), 0); };
    const ce = VTZ.apelidos(cena, [['voo@0.3.1', 'sorteio', 'voo', 1, '0.3', ['voo.2', 'voo.3']], ['voo@0.3.2', 'sorteio', 'voo', 2, '0.3', ['voo.4', 'voo.4']],
      ['voo@0.3.3', 'sorteio', 'voo', 3, '0.3', ['voo.4', 'voo.4'], fe]]), ae = ce.apelido && ce.apelido('voo@0.3.3'); if (ae) { const A0 = [-150, 0, -36, 150, 16, 36], A1 = [-46, 0, -34, 46, 34, 34]; ae.bx = (f) => { const k = VTZ.ease.viagem(VTZ.clamp(f / 0.6)); return A0.map((v, q) => VTZ.lerp(v, A1[q], k)); }; ae.cam = { alvo: [0, 0, 0], elev: 52, azim: -4, dist: 400, fov: 30 }; } ['voo@0.3.1', 'voo@0.3.2'].forEach((id) => { const a = ce.apelido(id); if (a) { a.bx = [-150, 0, -36, 150, 16, 36]; a.cam = { alvo: [0, 0, 0], elev: 52, azim: -4, dist: 400, fov: 30 }; } });
    return ce;
  };
})();
