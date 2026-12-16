/* v_duas_portas_b.js · parte de VTZ.cenasAula.duas_portas = (1.4 e 4.5: medir o churn, planos, aniversário, portas).
   O espectador entende: "churn = saídas ÷ ativos do dia 1; o mensal sai 3× mais que o anual, que sai no aniversário; 2 em cada 3
   saídas passam pela loja, onde a Vitaliza não vê; a pesquisa só ouve quem sai pelo site".
   Mapeamento: grade de 100 = ativos no dia 1 (denominador); as que sobem acima da linha = saídas do mês (numerador) · fita = churn
   mês a mês (altura = %) · duas grades = mensal × anual, coral = saídas por 100 · relógio de 12 meses = calendário do anual; pilha no
   mês do aniversário = saídas concentradas · barras de peso = mistura de planos; barra de decomposição = efeito dentro de cada plano
   e da mistura (p.p.) · porta acesa = site (a tela vê), túnel escuro = loja (só avisa depois); 1 pessoinha = 1% das saídas jun–set ·
   balões = respostas da pesquisa. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const L = [['churn@1.4.1', 1800], ['churn@1.4.2', 2600], ['churn@1.4.3', 3200], ['churn@1.4.4', 1800], ['planos.1', 2800], ['aniversario.1', 3200], ['aniversario.2', 3000], ['aniversario.3', 2600],
    ['planos.2', 2200], ['planos.3', 2200], ['planos.4', 3200]].concat([...Array(10).keys()].map((k) => ['portas.' + (k + 1), k === 1 ? 2400 : k === 2 || k === 3 ? 3600 : 2400]), [['portas@4.5', 2000]]);
  let st = null;
  VTZ.dp2 = { passos: L, seek(t, b) { if (!st) st = init(b); st(t); } };
  function init(b) {
    const { ctx, I, S, g, pp, u } = b, C = VTZ.COR, rgb = VTZ.rgb, AV = VTZ.av, P = ctx.P.carteira, d = ctx.dados.carteira;
    const N = { m: VTZ.num('churn.media_por_plano.mensal_2026', 0.108) * 100, a: VTZ.num('churn.media_por_plano.anual_2026', 0.033) * 100, aniv: VTZ.num('churn.anual_share_saidas_no_aniversario', 0.97),
      vol: VTZ.num('deriv.pct_voluntario_2026', 0.92), mx25: VTZ.num('churn.mix_mensal_na_base.2025', 0.47), mx26: VTZ.num('churn.mix_mensal_na_base.2026', 0.44), site: VTZ.num('deriv.saidas_site_pct', 0.33),
      dm: VTZ.num('churn.decomposicao_plano_pp.dentro_mensal', 0.0085), da: VTZ.num('churn.decomposicao_plano_pp.dentro_anual', 0.0034), mix: VTZ.num('churn.decomposicao_plano_pp.mix', -0.002),
      resp: VTZ.num('churn.pesquisa.respostas_encerradas_jun_set', 354), tot: VTZ.num('churn.pesquisa.encerradas_jun_set_total', 3389), ch: VTZ.num('deriv.churn_por_100', 6.6) };
    const mat = (cor, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.14), roughness: 0.45, transparent: true, opacity: op == null ? 1 : op });
    const PS = 7.2, X0 = -110, Z0 = -40, nS = Math.ceil(N.ch), saem = [...Array(nS).keys()].map((j) => Math.round(j * (99 / nS) + 4));
    const Q = () => AV.sumir(VTZ.Q(I.n), 0, I.n);
    const qA = AV.grade(Q(), 0, X0, Z0, PS, rgb(C.neutro), 5), qNum = qA.copia(); saem.forEach((i, j) => qNum.p(i, X0 + 14 + j * 7, 0, Z0 - 34).c(i, rgb(C.pulso)));
    const qMeio = qA.copia(); for (let k = 0; k < 100; k++) qMeio.pos[k * 3] += (k % 10 < 5 ? -14 : 14);
    const qP = Q(); AV.grade(qP, 0, -150, Z0, PS, rgb(C.neutro), 5); AV.grade(qP, 100, 20, Z0, PS, rgb(C.neutro), 5);
    for (let j = 0; j < Math.ceil(N.m); j++) qP.c(Math.round(j * (99 / Math.ceil(N.m)) + 3), rgb(C.pulso)); for (let j = 0; j < Math.ceil(N.a); j++) qP.c(100 + Math.round(j * (99 / Math.ceil(N.a)) + 7), rgb(C.pulso));
    // relógio do anual: 20 saídas; quase todas no mês do aniversário (mês 0 = topo)
    const RC = [60, 0, -10], ang = (m) => (m / 12) * Math.PI * 2, qR1 = Q(), qR2 = Q(), nAn = Math.round(20 * N.aniv);
    for (let k = 0; k < 20; k++) { const m = k < nAn ? 0 : 1 + ((k * 5) % 11), r = k < nAn ? 44 + Math.floor(k / 4) * 5 : 44, s = k < nAn ? (k % 4 - 1.5) * 4 / 44 : 0;
      qR1.p(200 + k, RC[0] + Math.sin(ang(m) + s) * 60, 0, RC[2] - Math.cos(ang(m) + s) * 60).c(200 + k, rgb(C.apagado)).t(200 + k, 0, 2);
      qR2.p(200 + k, RC[0] + Math.sin(ang(m) + s) * r, 0, RC[2] - Math.cos(ang(m) + s) * r).c(200 + k, rgb(C.pulso)).t(200 + k, 5, 2); }
    const qR3 = qR2.copia(), nVol = Math.round(20 * N.vol); for (let k = 0; k < 20; k++) qR3.p(200 + k, k < nVol ? 140 + (k % 5) * 6 : 140 + (k % 5) * 6, 0, k < nVol ? -30 + Math.floor(k / 5) * 7 : 30).c(200 + k, k < nVol ? rgb(C.pulso) : rgb(C.apagado));
    // portas: fila de 100 (1% das saídas), 33 pelo site (z −28), 67 pela loja (z +28)
    const nSite = Math.round(100 * N.site), qF0b = Q(), qF0 = qF0b, qF1 = Q(), qF2 = Q(), qF3 = Q();
    for (let k = 0; k < 100; k++) { const site = k < nSite, j = site ? k : k - nSite, lane = site ? -28 : 28;
      qF0.p(k, -160 + (k % 25) * 5, 0, -8 + Math.floor(k / 25) * 5).c(k, rgb(C.neutro)).t(k, 4.5, 2);
      qF1.p(k, 60 + (j % 8) * 5.5, 0, lane - 10 + Math.floor(j / 8) * 5.5).c(k, site ? rgb(C.sol) : rgb(C.apagado)).t(k, 4.5, 2);
      qF2.p(k, 60 + (j % 8) * 5.5, 0, lane - 10 + Math.floor(j / 8) * 5.5).c(k, site ? rgb(C.sol) : rgb(C.pulso)).t(k, 4.5, 2);
      qF3.p(k, 150 + (k % 10) * 5.5, 0, -30 + Math.floor(k / 10) * 5.5).c(k, site ? rgb(C.sol) : rgb(C.pulso)).t(k, 4.5, 2); }
    const qF0r = Q(); for (let k = 0; k < 100; k++) qF0r.p(k, 62 + (k % 10) * 5.5, 0, -27 + Math.floor(k / 10) * 5.5).c(k, rgb(C.neutro)).t(k, 4.5, 2); // resumo: a fila já começa perto das portas (enquadramento cheio)
    const ordemF = Float32Array.from({ length: I.n }, (_, k) => (k < 100 ? (k < nSite ? k / nSite : (k - nSite) / (100 - nSite)) * 0.85 : 0));
    VTZ.noMundo(ctx, qA, qNum, qMeio, qP, qR1, qR2, qR3, qF0, qF0r, qF1, qF2, qF3);
    // carteira ao fundo (portas.6) e os 3 fios (ponte)
    const qC = VTZ.Q(d.n), qC3 = VTZ.Q(d.n); VTZ.formas.nuvem(qC, [...Array(d.n).keys()], [-330, 14, 0], 120, 18, 90, 2);
    for (let i = 0; i < d.n; i++) { VTZ.pintar(qC, i, VTZ.EST.neutro); const f = d.fila[i] === 0 ? 0 : d.fila[i] === 2 ? 2 : 1, h = VTZ.hash(i, 9); qC3.p(i, -300 + h * 600, 2, (f - 1) * 40 + (VTZ.hash(i, 4) - 0.5) * 14); VTZ.pintar(qC3, i, VTZ.EST.neutro); }
    VTZ.noMundo(ctx, qC, qC3);
    // sólidos: linha da fração, fita mensal, relógio, barras de peso e decomposição, portas, balões
    const linha = new T.Mesh(new T.BoxGeometry(76, 0.8, 1.2), mat(C.texto)); linha.position.set(X0 + 32, 0.5, Z0 - 16); g.add(linha);
    const serie = ctx.dados.series.churn || [], fita = serie.map((s, j) => { const m = S.pilar(5, 5, s.mes === '2026-04' ? C.sol : C.pulso); m.position.set(-100 + j * 8, 0, -110); g.add(m); return m; });
    const relog = new T.Mesh(new T.TorusGeometry(60, 0.8, 8, 96), mat(C.borda)); relog.rotation.x = Math.PI / 2; relog.position.set(RC[0], 0.4, RC[2]); g.add(relog);
    const marca = new T.Mesh(new T.SphereGeometry(4, 16, 12), mat(C.vital)); g.add(marca); const marcaA = new T.Mesh(new T.SphereGeometry(4, 16, 12), mat(C.sol)); g.add(marcaA);
    const pesoM = S.pilar(12, 12, C.pulso), pesoA = S.pilar(12, 12, C.apagado); pesoM.position.set(-115, 0, 60); pesoA.position.set(55, 0, 60); g.add(pesoM, pesoA);
    const dec = [['dm', N.dm, C.pulso], ['da', N.da, C.p1], ['mix', N.mix, C.vital]].map(([k, v, cor], j) => { const m = new T.Mesh(new T.BoxGeometry(1, 8, 10).translate(0.5, 4, 0), mat(cor)); m.position.set(0, 0, 90); g.add(m); return { m, v }; });
    const portaS = new T.Group(), portaL = new T.Group(); g.add(portaS, portaL);
    const fr = (cor, em) => { const m = new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(em), roughness: 0.4 }); return m; };
    [[-1, 0], [1, 0]].forEach(([s]) => { const p = new T.Mesh(new T.BoxGeometry(2, 30, 2).translate(0, 15, 0), fr(C.sol, 0.9)); p.position.set(20, 0, -28 + s * 12); portaS.add(p); });
    const topoS = new T.Mesh(new T.BoxGeometry(2, 2, 26), fr(C.sol, 0.9)); topoS.position.set(20, 30, -28); portaS.add(topoS);
    const tunel = new T.Mesh(new T.BoxGeometry(46, 26, 28).translate(0, 13, 0), fr(0x0b1622, 0)); tunel.position.set(20, 0, 28); portaL.add(tunel);
    const baloes = [...Array(10).keys()].map((k) => { const m = new T.Mesh(new T.SphereGeometry(2.6, 14, 10), mat(k < 9 ? C.sol : C.apagado)); g.add(m); return m; });
    const BX = { g: [X0 - 4, 0, Z0 - 40, X0 + 70, 12, Z0 + 80], fita: [-104, 0, -120, 66, 40, -100], p: [-154, 0, Z0 - 6, 90, 12, Z0 + 92], rel: [-10, 0, -75, 130, 14, 60], dec: [-154, 0, Z0 - 6, 90, 20, 100],
      po: [-165, 0, -50, 110, 34, 50], po2: [-30, 0, -50, 210, 34, 50], pc: [-460, 0, -130, 210, 34, 130] };
    const c0 = { alvo: [0, 0, 0], elev: 36, azim: -4, dist: 400, fov: 30 }, cP = { alvo: [0, 0, 0], elev: 26, azim: -10, dist: 400, fov: 30 };
    const set = (id, bx, cam) => { pp[id].bx = bx; pp[id].cam = cam || c0; };
    set('churn@1.4.1', BX.g); set('churn@1.4.2', BX.g); set('churn@1.4.3', BX.fita, { alvo: [0, 0, 0], elev: 14, azim: -4, dist: 400, fov: 30 }); set('churn@1.4.4', BX.g); set('planos.1', BX.p);
    set('aniversario.1', BX.rel); set('aniversario.2', BX.rel); set('aniversario.3', [-154, 0, -75, 180, 12, 60]); set('planos.2', BX.dec); set('planos.3', BX.dec); set('planos.4', BX.dec);
    [1, 2, 3, 4, 5].forEach((k) => set('portas.' + k, k === 5 ? BX.po2 : BX.po, cP)); set('portas.6', BX.pc, cP); set('portas.7', BX.po2, cP); set('portas.8', BX.po2, cP); set('portas.9', BX.po2, cP); set('portas.10', BX.pc, cP); set('portas@4.5', BX.po, cP);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim;
    const pl = AV.placa(ctx, 'p2', '');
    // resumo (rodada 4): portas = placas claras com nome; cada grupo com rótulo; lidos de cima
    const ER = [[AV.etiqueta(['SITE', 'tela de cancelar'], { caixa: true, alt: 7, borda: '#FFD25E' }), 20, -24, 'porta'],
      [AV.etiqueta(['LOJA', 'sem tela'], { caixa: true, alt: 7, borda: '#FF7563', fundo: '#C9D3DB' }), 20, 40, 'porta'],
      [AV.etiqueta(['100 saídas · 1 pessoinha = 1%'], { alt: 6 }), 86, -38, 'fila'],
      [AV.etiqueta([nSite + ' pelo site'], { alt: 7, cor: '#FFD25E' }), 136, -24, 'grupo'],
      [AV.etiqueta([(100 - nSite) + ' pela loja'], { alt: 7, cor: '#FF7563' }), 136, 40, 'grupo']];
    ER.forEach(([m, x, z]) => { m.position.set(x, 2, z); m.visible = false; g.add(m); });
    return function (t) {
      const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
      [linha, relog, marca, marcaA, pesoM, pesoA, portaS, portaL, ...fita, ...baloes, ...dec.map((x) => x.m)].forEach((o) => vis(o, 0)); P.esconder();
      I.alfa(1); I.u.uSpread.value = 0.3; I.ordem(new Float32Array(I.n));
      // 1.4 · medir
      if (em('churn@1.4.1', t)) I.par(qA, qA, 1, 1, 0);
      if (em('churn@1.4.2', t)) { const k = u(t, 'churn@1.4.2'); I.par(qA, qNum, VTZ.clamp(k * 1.4 - 0.3), VTZ.clamp(k * 1.4 - 0.3), 20); vis(linha, VTZ.clamp(k * 3)); }
      if (em('churn@1.4.3', t)) { const k = u(t, 'churn@1.4.3', 'linear'); I.par(qNum, qNum, 1, 1, 0); I.alfa(1 - VTZ.clamp(k * 4)); fita.forEach((m, j) => { const a = VTZ.clamp(k * fita.length * 1.2 - j); S.altura(m, serie[j].churn * 500 * a); vis(m, a > 0 ? 1 : 0); }); }
      if (em('churn@1.4.4', t)) { const k = u(t, 'churn@1.4.4'); I.par(qA, qMeio, k, 1, 0); }
      // planos e decomposição
      if (ate('planos.1', 'planos.1', t) || ate('planos.2', 'planos.4', t)) { const k = u(t, 'planos.1'); I.par(qMeio, qP, k, k, 0); if (t >= pp['planos.2'].ini) I.parado(qP); }
      if (ate('planos.2', 'planos.4', t)) { const k2 = u(t, 'planos.2'), k3 = u(t, 'planos.3'), mx = VTZ.lerp(N.mx25, N.mx26, k3);
        S.altura(pesoM, mx * 60 * k2); S.altura(pesoA, (1 - mx) * 60 * k2); vis(pesoM, 1); vis(pesoA, 1);
        const k4 = u(t, 'planos.4'); let x = -150; dec.forEach((o, j) => { const w = Math.abs(o.v) * 100 * 60 * VTZ.clamp(k4 * 3 - j); if (o.v < 0) x -= w; o.m.position.x = x; o.m.scale.x = Math.max(0.01, w); vis(o.m, w > 0.1 ? 1 : 0); if (o.v >= 0) x += w; }); }
      // relógio do anual
      if (ate('aniversario.1', 'aniversario.3', t)) { I.par(qP, qP, 1, 1, 0); I.alfa(0.25); const k1 = u(t, 'aniversario.1', 'linear'); vis(relog, 1);
        const qa = t < pp['aniversario.3'].ini ? qR2 : qR3; if (t < pp['aniversario.3'].ini) { I.par(qR1, qR2, k1, k1, 0); } else I.par(qR2, qR3, u(t, 'aniversario.3'), 1, 20); void qa; I.alfa(1);
        if (em('aniversario.2', t)) { const k = u(t, 'aniversario.2', 'linear') * 12, a1 = ang(k), on = 1; marca.position.set(RC[0] + Math.sin(a1) * 60, 2, RC[2] - Math.cos(a1) * 60); vis(marca, on);
          marcaA.position.set(RC[0], 2, RC[2] - 60); vis(marcaA, 0.4 + 0.6 * Math.max(0, Math.cos(a1 * 1))); } }
      // portas
      if (ate('portas.1', 'portas.10', t) || em('portas@4.5', t)) {
        vis(portaS, VTZ.clamp(u(t, 'portas.1') * 2) || (em('portas@4.5', t) ? 1 : 0)); vis(portaL, portaS.visible ? 1 : 0);
        const k3 = u(t, 'portas.3', 'linear'), k4 = u(t, 'portas.4', 'linear'), k5 = u(t, 'portas.5'), qF0 = VTZ.fala && VTZ.fala.cap === '5.1' ? qF0r : qF0b;
        if (t < pp['portas.3'].ini) { I.par(qF0, qF0, 1, 1, 0); I.alfa(t < pp['portas.2'].ini ? 0 : u(t, 'portas.2')); }
        else if (t < pp['portas.4'].ini) { I.ordem(ordemF); I.u.uSpread.value = 0.12; const m = Float32Array.from({ length: I.n }, (_, k) => k); void m; I.par(qF0, qF1, k3 * 0.5, k3 * 0.5, 0); }
        else if (t < pp['portas.5'].ini) { I.ordem(ordemF); I.u.uSpread.value = 0.12; I.par(qF1, qF2, k4, VTZ.clamp(k4 * 1.4 - 0.4), 0); }
        else if (t < pp['portas.6'].ini) I.par(qF2, qF3, k5, 1, 0); else I.parado(qF3);
        if (t >= pp['portas.3'].ini && t < pp['portas.4'].ini) { I.par(qF0, qF1, k3, k3, 0); }
        if (em('portas@4.5', t)) I.parado(qF2);
        if (ate('portas.6', 'portas.10', t)) { P.alfa(1); P.u.uSpread.value = 0.5; P.ordem(P.ordemPadrao); const k10 = u(t, 'portas.10'); if (em('portas.10', t)) P.par(qC, qC3, k10, 1, 30); else P.par(qC, qC, 1, 1, 0); P.alfa(em('portas.6', t) ? u(t, 'portas.6') : 1); }
        // balões: 9 de 10 sobem do lado do site
        const kb = t >= pp['portas.7'].ini ? VTZ.clamp((t - pp['portas.7'].ini) / 2600) : 0, lado = VTZ.clamp((t - pp['portas.8'].ini) / 1400);
        baloes.forEach((m, k) => { const a = VTZ.clamp(kb * 10 - k * 0.6); m.position.set(150 + (k % 5) * 9 + (k === 9 ? 40 * lado : 0), 8 + a * 34 + 2 * Math.sin(ctx.mundo.tempo.value / 600 + k), -24 + Math.floor(k / 5) * 8 + (k === 9 ? 40 : 0)); vis(m, a); });
        if (em('portas.5', t) || em('portas.9', t)) pl.vis(VTZ.clamp(u(t, 'portas.5') * 2), '1/3 visto · 2/3 no escuro'); else pl.vis(0);
      } else pl.vis(0);
      const r51 = VTZ.fala && VTZ.fala.cap === '5.1' && ate('portas.3', 'portas.4', t);
      if (r51) { vis(portaS, 0); vis(portaL, 0); }
      ER.forEach(([m, , , tipo]) => { const a = !r51 ? 0 : tipo === 'fila' ? 1 - VTZ.clamp((t - pp['portas.3'].ini) / 1500) : tipo === 'porta' ? VTZ.clamp((t - pp['portas.3'].ini) / 900) : VTZ.clamp((t - pp['portas.3'].ini - 1800) / 900);
        m.visible = a > 0.01; m.material.opacity = a; m.pinta(1); });
      VTZ.dp2._pl = [150 + 25, 40, 0];
    };
  }
})();
