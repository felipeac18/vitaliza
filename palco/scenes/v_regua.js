/* v_regua.js · vídeo: a régua do deck (regua.js) + passos de aula. 1.5 publicos · 3.3 cobertura/cupom (base) · 3.4 cupom@3.4 e
   cobertura@3.4 · 3.5 fora · 4.4 marcos · 4.5 todos/pedido/cupom@4.5.
   O espectador entende: "a base tem três públicos (P1, P2, R) e parados dentro deles; mover o corte do cupom muda o lucro, com um platô;
   quem fica de fora (holdout, R, parados) e os canais escassos são testes; a regra faz o grosso, o score acrescenta pouco no cupom".
   Mapeamento: 1 ponto = 1 assinante · raias = públicos (sem ordem em publicos; x = score no resto) · cinza com cadeado = renovação fora
   da janela de 60 dias · anel afundado = parado · vidro Sol = corte do cupom; mini-curva = lucro × corte (ponto = corte atual; faixa =
   platô) · faixas no topo = 300 ligações e 1.500 WhatsApp/mês (primeiras posições do score) · cofre com fatia acesa = parte do orçamento
   reservada · pilhas = R$ da regra × do score (bigode = incerteza que cruza o zero) · linha de pinos = semanas do cronograma. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.regua = function (ctx) {
    const base = VTZ.cenas.regua(ctx), bp = base.passos, B = {}; bp.forEach((p) => (B[p.id] = p));
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, E = VTZ.EST, n = d.n;
    const extra = [...Array(9).keys()].map((k) => ['publicos.' + (k + 1), 2400]).concat([...Array(5).keys()].map((k) => ['cupom@3.4.' + (k + 1), 2600]), [['cobertura@3.4', 2000]],
      [...Array(11).keys()].map((k) => ['fora.' + (k + 1), 2200]), [['marcos@4.4', 4200], ['todos', 1200], ['pedido@4.5', 1600], ['cupom@4.5', 2400], ['cupom@3.3.1', 2600], ['cupom@3.3.2', 1600]]);
    let t0 = bp[bp.length - 1].fim; const ex = extra.map(([id, dur]) => { const p = { id, dur, ini: t0 }; t0 += dur; p.fim = t0; return p; });
    const passos = bp.concat(ex), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const N = { tst: VTZ.num('threshold.cupom.t_operacional', 0.3), lo: VTZ.num('threshold.cupom.faixa.lo', 0.255), hi: VTZ.num('threshold.cupom.faixa.hi', 0.38), cad: VTZ.num('base.anual_rotulo_60d_vazio_pct', 0.84),
      ing: VTZ.num('deriv.ingenua_perde_brl', 16700), sc: VTZ.num('politica_v2.onde_o_modelo_paga.cupom.delta_brl', 740), esc: VTZ.num('politica_v2.onde_o_modelo_paga.canal_escasso.delta_brl', 6350),
      cs: VTZ.num('threshold.canais.cs.teto_mes', 300), wa: VTZ.num('threshold.canais.whatsapp.teto_mes', 1500), pst: VTZ.num('threshold.canais.cs.p_star_se_uplift_desafio', 0.55), prec: VTZ.num('threshold.canais.cs.precisao', 0.48),
      fr: VTZ.num('roi_v2.orcamento.fracao_reservada_mes', 0.11) };
    // ---- publicos: três raias sem ordem (x aleatório), R na baia; parados = anel afundado
    const qN = VTZ.Q(n), qL = VTZ.Q(n); VTZ.formas.nuvem(qN, [...Array(n).keys()], [0, 22, 0], 150, 26, 110, 4);
    const raia = (i) => (d.fila[i] === 0 ? 0 : d.fila[i] === 2 || d.score[i] < 0 ? 2 : 1);
    for (let i = 0; i < n; i++) { const r = raia(i), h = VTZ.hash(i, 5), h2 = VTZ.hash(i, 6); VTZ.pintar(qN, i, E.neutro);
      const h3 = VTZ.hash(i, 7); qL.p(i, r === 2 ? -150 + h * 60 : -110 + h * 270, 0.6 + h2 * 2.5, (r === 0 ? 44 : r === 1 ? 0 : -44) + (h3 - 0.5) * 34); VTZ.pintar(qL, i, E.neutro); }
    const qBaia = qL.copia(); for (let i = 0; i < n; i++) if (raia(i) === 2) { qBaia.pos[i * 3] -= 110; qBaia.pos[i * 3 + 2] += 40; }
    const qAc = qBaia.copia(), qCad = qBaia.copia(), qPar = qBaia.copia();
    for (let i = 0; i < n; i++) { const r = raia(i); if (r === 0) VTZ.pintar(qAc, i, E.desafio); if (r === 1) { VTZ.pintar(qAc, i, { c: VTZ.rgb(C.p3), f: 0, t: 0.9 }); }
      VTZ.pintar(qCad, i, r === 0 ? E.desafio : r === 1 ? (VTZ.hash(i, 8) < N.cad ? E.apagado : { c: VTZ.rgb(C.p3), f: 0, t: 0.9 }) : E.neutro);
      VTZ.pintar(qPar, i, r === 0 ? E.desafio : r === 1 ? (VTZ.hash(i, 8) < N.cad ? E.apagado : { c: VTZ.rgb(C.p3), f: 0, t: 0.9 }) : E.neutro);
      if (d.fila[i] === 3) { VTZ.pintar(qPar, i, E.silencio); qPar.pos[i * 3 + 1] = -4; } }
    for (let i = 0; i < n; i++) if (raia(i) !== 2) { const h = VTZ.hash(i, 5); qBaia.pos[i * 3] = qL.pos[i * 3]; void h; }
    VTZ.noMundo(ctx, qN, qL, qBaia, qAc, qCad, qPar);
    const cad = new T.Group(); const aro = new T.Mesh(new T.TorusGeometry(4, 1.1, 8, 20, Math.PI), new T.MeshStandardMaterial({ color: C.texto, roughness: 0.4 })); aro.position.y = 6;
    const corpo = new T.Mesh(new T.BoxGeometry(11, 8, 4), new T.MeshStandardMaterial({ color: C.sol, roughness: 0.4 })); corpo.position.y = 2; cad.add(aro, corpo); cad.position.set(60, 22, 0); cad.scale.setScalar(1.4); g.add(cad);
    const chave = new T.Group(); const trilho = new T.Mesh(new T.BoxGeometry(16, 5, 5), new T.MeshStandardMaterial({ color: C.borda })); const bot = new T.Mesh(new T.SphereGeometry(3.2, 14, 10), new T.MeshStandardMaterial({ color: C.vital, emissive: 0x0a5a3c }));
    chave.add(trilho, bot); chave.position.set(-80, 18, 0); g.add(chave);
    const relig = AV.sprite('religa?', '#FFD25E', 14); relig.position.set(-230, 22, 0); g.add(relig);
    const pinS = [0, 1, 2].map((j) => { const p = S.pino(C.pulso); g.add(p); return p; });
    // ---- 3.4: mini-curva de lucro (DOM, canto do palco)
    const D = VTZ.d2(ctx), curva = ctx.dados.series.cupom_curva, CX = (c) => 20 + (c / 0.6) * 440, ly = curva.map((c) => c.lucro_brl), mn = Math.min(...ly, -N.ing), mxv = Math.max(...ly), CY = (v) => 170 - ((v - mn) / (mxv - mn)) * 150;
    const card = D.el('<small>lucro do cupom por ciclo × corte</small><svg width="480" height="190"><rect class="pl" y="10" height="170" fill="rgba(255,210,94,.16)"/><line x1="20" x2="460" y1="' + CY(0).toFixed(1) + '" y2="' + CY(0).toFixed(1) + '" stroke="#A9B8C4" stroke-dasharray="4 6"/><path class="cv" fill="none" stroke="#FFD25E" stroke-width="4"/><circle class="pt" r="9" fill="#FFD25E" stroke="#07111C" stroke-width="3"/></svg><b class="vl" style="font:800 40px/46px var(--fc)"></b>', { left: '0px', top: '0px', width: '520px' }, 'a2d-card');
    card.querySelector('.cv').setAttribute('d', curva.map((c, j) => (j ? 'L' : 'M') + CX(c.t).toFixed(1) + ' ' + CY(c.lucro_brl).toFixed(1)).join(' '));
    const pl = card.querySelector('.pl'); pl.setAttribute('x', CX(N.lo).toFixed(1)); pl.setAttribute('width', (CX(N.hi) - CX(N.lo)).toFixed(1));
    const lucroDe = (c) => (c < curva[0].t ? VTZ.lerp(-N.ing, curva[0].lucro_brl, c / curva[0].t) : VTZ.interp(curva, 't', 'lucro_brl', c));
    // ---- 3.5: faixas de canal escasso, medidor de precisão, cofre, pilhas
    const ord = [...Array(n).keys()].filter((i) => d.fila[i] === 0 && d.score[i] >= 0).sort((a, b) => d.score[b] - d.score[a]);
    const sCs = d.score[ord[Math.min(ord.length - 1, N.cs)]], sWa = d.score[ord[Math.min(ord.length - 1, N.cs + N.wa)]], xMax = VTZ.xScore(0.6);
    const fx = (s0, s1, cor, z) => { const m = new T.Mesh(new T.BoxGeometry(1, 1.4, 6), new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.4), transparent: true }));
      m.scale.x = VTZ.xScore(s1) - VTZ.xScore(s0); m.position.set((VTZ.xScore(s0) + VTZ.xScore(s1)) / 2, 34, z); g.add(m); return m; };
    const fCs = fx(sCs, 0.6, C.p4, 58), fWa = fx(sWa, sCs, C.p3, 58);
    const tCs = AV.sprite('teste', '#E571A8', 18), tWa = AV.sprite('teste', '#4FB3E0', 18); tCs.position.set((VTZ.xScore(sCs) + xMax) / 2, 46, 58); tWa.position.set((VTZ.xScore(sWa) + VTZ.xScore(sCs)) / 2, 46, 58); g.add(tCs, tWa);
    const gauge = D.el(`<small>precisão da ligação</small><div style="position:relative;height:34px;margin-top:10px;background:#24364A;border-radius:8px"><i class="bar" style="position:absolute;left:0;top:0;bottom:0;border-radius:8px;background:#FF7563"></i><i style="position:absolute;top:-8px;bottom:-8px;width:4px;background:#FFD25E;left:${(N.pst * 100).toFixed(1)}%"></i></div><div style="display:flex;justify-content:space-between;margin-top:8px;font:600 26px/32px var(--f)"><span>tem</span><span style="color:#FFD25E">precisa</span></div>`, { left: '0px', top: '0px', width: '520px' }, 'a2d-card');
    const gBar = gauge.querySelector('.bar');
    const cofre = new T.Group(); cofre.position.set(-200, 0, 70); g.add(cofre); const cx0 = new T.Mesh(new T.BoxGeometry(30, 30, 24).translate(0, 15, 0), new T.MeshStandardMaterial({ color: C.borda, roughness: 0.5 })); cofre.add(cx0);
    const fatia = new T.Mesh(new T.BoxGeometry(30.4, 30 * N.fr, 24.4).translate(0, 30 * N.fr / 2, 0), new T.MeshStandardMaterial({ color: C.vital, emissive: 0x0a6a48 })); fatia.position.y = 30 * (1 - N.fr); cofre.add(fatia);
    const HP = 70 / N.ing, pR = S.pilar(20, 20, C.dinheiro), pS = S.pilar(20, 20, C.vital), pE = S.pilar(20, 20, C.vital, 0.3); pR.position.set(170, 0, 70); pS.position.set(200, 0, 70); pE.position.set(200, 0, 70); g.add(pR, pS, pE);
    const big = new T.Mesh(new T.BoxGeometry(1.2, 1, 1.2), new T.MeshBasicMaterial({ color: C.texto })); g.add(big);
    // ---- 4.4: cronograma (pinos por semana)
    const cron = ctx.dados.series.cronograma || [], XS = (s) => -150 + (s / 50) * 300;
    const linhaT = new T.Mesh(new T.BoxGeometry(300, 1, 2), new T.MeshStandardMaterial({ color: C.vital, emissive: 0x0a6a48 })); linhaT.position.set(0, 0.5, 110); g.add(linhaT);
    const pinC = cron.map((c) => { const p = Math.abs(c.semana - 9.7) < 0.5 ? S.anel(7, C.sol) : S.pino(Math.abs(c.semana - 14.06) < 0.5 ? C.vital : C.texto); p.position.set(XS(c.semana), 0, 110); g.add(p); return p; });
    const pl3 = AV.placa(ctx, 'cr', 'sol');
    const c0 = { alvo: [0, 0, 0], elev: 30, azim: -4, dist: 500, fov: 30 }, cBx = { reg: [-160, 0, -55, 140, 40, 70], pub: [-250, 0, -65, 165, 30, 70], cup: [-160, 0, -55, 140, 40, 70] };
    for (let k = 1; k <= 9; k++) { pp['publicos.' + k].bx = cBx.pub; pp['publicos.' + k].cam = { alvo: [0, 0, 0], elev: 42, azim: -4, dist: 500, fov: 30 }; }
    for (let k = 1; k <= 5; k++) { pp['cupom@3.4.' + k].bx = [-120, 0, -10, 170, 40, 60]; pp['cupom@3.4.' + k].cam = { alvo: [0, 0, 0], elev: 24, azim: -4, dist: 400, fov: 30 }; }
    pp['cobertura@3.4'].bx = cBx.reg; pp['cobertura@3.4'].cam = c0;
    for (let k = 1; k <= 11; k++) { pp['fora.' + k].bx = k >= 6 && k <= 10 ? [-230, 0, -55, 230, 80, 90] : k >= 3 && k <= 5 ? [-40, 0, -10, 170, 50, 70] : cBx.reg; pp['fora.' + k].cam = c0; }
    pp['marcos@4.4'].bx = [-160, 0, 60, 160, 40, 130]; pp['marcos@4.4'].cam = { alvo: [0, 0, 0], elev: 22, azim: -4, dist: 400, fov: 30 };
    ['todos', 'pedido@4.5', 'cupom@4.5'].forEach((id) => { pp[id].bx = cBx.reg; pp[id].cam = c0; });
    const baseT = (t) => (t < ex[0].ini ? t : t >= pp['cupom@3.3.1'].ini && t < pp['cupom@3.3.1'].fim ? B.cupom.ini + u(t, 'cupom@3.3.1', 'linear') * (B.cupom.dur - 1) : t >= pp['cupom@3.3.2'].ini ? B.cupom.fim - 1 : null);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim;
    const cli = ctx.dados.series.carteira.clientes_idx || [];
    // resumo (rodada 4): toda marca com nome; no cronograma só as duas semanas faladas, sem a régua por trás
    const rs = (txt, cor, alt) => { const m = AV.sprite(txt, cor, alt); m.visible = false; g.add(m); return m; };
    const sSem = rs('sem score', '#A9B8C4', 11), sCorte = rs('corte do cupom', '#FFD25E', 11), sEixo = rs('score →', '#A9B8C4', 10),
      s10 = rs('semana ' + Math.round(9.71) + ': segurança', '#FFD25E', 13), s14 = rs('semana ' + Math.round(14.06) + ': três caminhos', '#1FD69B', 13);
    const pinMarco = cron.map((c) => Math.abs(c.semana - 9.7) < 0.5 || Math.abs(c.semana - 14.06) < 0.5);
    function resumo(t) {
      [sSem, sCorte, sEixo, s10, s14].forEach((m) => { m.visible = false; });
      if (!(VTZ.fala && /^5\./.test(VTZ.fala.cap || ''))) return;
      const o = ctx.origem, loc = (v) => new T.Vector3(v.x - o.x, v.y - o.y, v.z - o.z), op = (m, a) => { m.visible = a > 0.01; m.material.opacity = a; };
      if (em('marcos@4.4', t)) { P.alfa(0); pl3.vis(0); const keep = new Set([linhaT, s10, s14, ...pinC]); g.children.forEach((o) => { if (!keep.has(o)) o.visible = false; }); const k = u(t, 'marcos@4.4', 'linear');
        pinC.forEach((p, j) => { if (!pinMarco[j]) { p.visible = false; } });
        const j10 = cron.findIndex((c) => Math.abs(c.semana - 9.7) < 0.5), j14 = cron.findIndex((c) => Math.abs(c.semana - 14.06) < 0.5);
        if (j10 >= 0) { s10.position.set(XS(cron[j10].semana) - 68, 40, 110); op(s10, VTZ.clamp(k * 3 - 0.6)); }
        if (j14 >= 0) { s14.position.set(XS(cron[j14].semana) + 82, 40, 110); op(s14, VTZ.clamp(k * 3 - 1.6)); }
        return; }
      const tb = baseT(t) != null ? baseT(t) : B.fora.fim - 1, an = base.ancoras ? base.ancoras(tb) : null; if (!an || !(P.u.uAlfa.value > 0.05)) return;
      const r = loc(an.r); sSem.position.set(r.x - 6, -15, 6); op(sSem, P.u.uAlfa.value);
      const ehCob = t >= B.cobertura.ini && t < B.cobertura.fim; if (!ehCob && an.cup) { const c = loc(an.cup); sCorte.position.set(c.x + 4, 48, 0); op(sCorte, P.u.uAlfa.value); }
      sEixo.position.set(VTZ.xScore(0.6) - 10, -9, 0); op(sEixo, P.u.uAlfa.value);
    }
    const OBJ = {
      id: 'regua', prova: base.prova, passos, entrada: base.entrada, saida: base.saida,
      cam: (t) => (baseT(t) != null ? base.cam(baseT(t)) : AV.cam(t, passos, c0)),
      caixa: (t) => (baseT(t) != null ? base.caixa(baseT(t)) : AV.caixa(t, passos)),
      seek(t) {
        ctx.corteFix = null; const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        [cad, chave, relig, fCs, fWa, tCs, tWa, cofre, pR, pS, pE, big, linhaT, ...pinS, ...pinC].forEach((o) => vis(o, 0)); D.mostra(card, 0); D.mostra(gauge, 0); pl3.vis(0);
        if (baseT(t) != null) { base.seek(baseT(t)); return; }
        if (ate('publicos.1', 'publicos.9', t)) { base.seek(0); P.alfa(1); P.ordem(P.ordemPadrao); P.semCortes(); P.u.uSpread.value = 0.4;
          const k = (id) => u(t, id);
          if (em('publicos.1', t)) P.par(qN, qL, k('publicos.1'), 1, 14);
          else if (t < pp['publicos.4'].ini) P.par(qL, qAc, 1, VTZ.clamp(em('publicos.2', t) ? k('publicos.2') * 0.5 : 0.5 + k('publicos.3') * 0.5), 0);
          else if (em('publicos.4', t)) P.par(qAc, qCad, 1, k('publicos.4'), 0);
          else if (em('publicos.5', t) || em('publicos.6', t)) P.par(qCad, qBaia, k('publicos.5'), 1, 10);
          else P.par(qBaia, qPar, k('publicos.7'), k('publicos.7'), 0);
          vis(chave, t >= pp['publicos.3'].ini ? 1 : 0); bot.position.x = t >= pp['publicos.4'].ini ? -4 : 4 * (1 - 2 * VTZ.clamp(k('publicos.3') * 2));
          vis(cad, t >= pp['publicos.4'].ini ? VTZ.clamp(k('publicos.4') * 2) : 0); vis(relig, t >= pp['publicos.6'].ini ? VTZ.clamp(k('publicos.6') * 2) : 0);
          pinS.forEach((p, j) => { const a = t >= pp['publicos.8'].ini ? VTZ.ease.chegada(VTZ.clamp(k('publicos.8') * 1.6 - j * 0.25)) : 0, i = cli[j];
            if (i == null || i < 0) return; const q = qPar; p.position.set(q.pos[i * 3] - ctx.origem.x, (1 - a) * 60 + (d.fila[i] === 3 ? -4 : 0), q.pos[i * 3 + 2] - ctx.origem.z); vis(p, a); });
          if (em('publicos.9', t)) P.u.uRespiro.value = 1 + Math.sin(k('publicos.9') * Math.PI) * 2;
          return; }
        // 3.4 · o vidro do cupom passeia; a mini-curva mostra o lucro
        if (ate('cupom@3.4.1', 'cupom@3.4.5', t) || em('cupom@4.5', t)) {
          const seq = [[N.tst, 0.6], [0.6, 0.2], [0.2, N.tst], [N.tst, 0], [0, N.tst]]; let c = N.tst, faixa = 0;
          for (let k = 1; k <= 5; k++) if (em('cupom@3.4.' + k, t)) { const s = seq[k - 1], kk = u(t, 'cupom@3.4.' + k); c = VTZ.lerp(s[0], s[1], kk); faixa = k === 5 ? kk : 0; }
          if (em('cupom@4.5', t)) { const kk = u(t, 'cupom@4.5'); c = VTZ.lerp(0.6, N.tst, kk); faixa = 1; }
          ctx.corteFix = c; base.seek(B.cupom.fim - 1);
          D.mostra(card, 1); const lu = lucroDe(c); const pt = card.querySelector('.pt'); pt.setAttribute('cx', CX(Math.max(0, c)).toFixed(1)); pt.setAttribute('cy', CY(lu).toFixed(1));
          pl.setAttribute('opacity', faixa.toFixed(2)); const vl = card.querySelector('.vl'); D.txt(vl, VTZ.brl(lu) + ' · corte ' + VTZ.fmtNum(c, { dec: 2 })); vl.style.color = lu < 0 ? '#FF7563' : '#FFD25E';
          return; }
        if (em('cobertura@3.4', t)) { ctx.corteFix = N.tst; base.seek(B.cobertura.ini + u(t, 'cobertura@3.4', 'linear') * (B.cobertura.dur - 1)); return; }
        // 3.5 · quem fica de fora e os testes
        if (ate('fora.1', 'fora.11', t)) {
          ctx.corteFix = N.tst; base.seek(B.fora.fim - 1);
          if (t < pp['fora.3'].ini) P.u.uRespiro.value = 1 + 1.5 * Math.sin(Math.PI * u(t, 'fora.1'));
          const a3 = t >= pp['fora.3'].ini && t < pp['fora.6'].ini ? VTZ.clamp(u(t, 'fora.3') * 2) : 0; vis(fCs, a3); vis(fWa, a3 ? VTZ.clamp(u(t, 'fora.3') * 2 - 0.5) : 0);
          vis(tCs, em('fora.5', t) ? u(t, 'fora.5') : 0); vis(tWa, tCs.visible ? u(t, 'fora.5') : 0);
          if (em('fora.4', t)) { D.mostra(gauge, VTZ.clamp(u(t, 'fora.4') * 3)); gBar.style.width = (N.prec * 100 * VTZ.ease.chegada(u(t, 'fora.4'))).toFixed(1) + '%'; }
          if (t >= pp['fora.6'].ini && t < pp['fora.11'].ini) { vis(cofre, 1); fatia.material.emissiveIntensity = 1; S.alfa(fatia, VTZ.clamp(u(t, 'fora.6') * 2)); }
          if (t >= pp['fora.7'].ini && t < pp['fora.11'].ini) { const k7 = u(t, 'fora.7', 'chegada'); S.altura(pR, N.ing * HP * k7); S.altura(pS, N.sc * HP * k7); vis(pR, 1); vis(pS, 1);
            const kb = t >= pp['fora.8'].ini ? 1 : 0; big.position.set(200, N.sc * HP, 70); big.scale.y = 14; vis(big, kb);
            if (t >= pp['fora.9'].ini) { S.altura(pE, N.esc * HP * u(t, 'fora.9', 'chegada')); vis(pE, 0.35); } }
          if (em('fora.11', t)) { const k = u(t, 'fora.11'); P.alfa(1 - k * 0.7); }
          return; }
        if (em('marcos@4.4', t)) { ctx.corteFix = N.tst; base.seek(B.fora.fim - 1); P.alfa(0.35); const k = u(t, 'marcos@4.4', 'linear');
          linhaT.scale.x = Math.max(0.01, VTZ.clamp(k * 3)); linhaT.position.x = -150 + 150 * linhaT.scale.x; vis(linhaT, 1);
          pinC.forEach((p, j) => { const a = VTZ.clamp(k * 3 * 1.0 - (XS(cron[j].semana) + 150) / 300 * 0.9); vis(p, a); });
          const k2 = VTZ.clamp(k * 3 - 1), k3 = VTZ.clamp(k * 3 - 2); if (k2 > 0) pl3.vis(k2, k3 > 0.05 ? 'semana 14: três caminhos' : 'semana 10: segurança'); return; }
        if (em('todos', t) || em('pedido@4.5', t)) { ctx.corteFix = N.tst; base.seek(B.fora.fim - 1); return; }
        base.seek(t);
      },
      ancoras(t) { const a = base.ancoras ? base.ancoras(t) : {}, o = ctx.origem;
        const j = (t >= pp['marcos@4.4'].ini && t - pp['marcos@4.4'].ini > pp['marcos@4.4'].dur * 0.66) ? 14.06 : 9.71; a.cr = new T.Vector3(o.x + XS(j), o.y + 30, o.z + 110); return a; },
    };
    const s0 = OBJ.seek; OBJ.seek = (t) => { s0(t); resumo(t); }; return OBJ;
  };
})();
