/* alcance.js · Slide 3. O espectador entende: "reagir no cancelamento só toca quem sai pelo site (1 em 3);
   agir antes toca quase todos antes de decidirem sair, e por isso B rende cerca de 3× mais".
   Mapeamento: 1 pessoinha = 1% das saídas de jun–set (as mesmas do Slide 1) · duas raias com a MESMA população ·
   vidro branco = a tela de cancelar do site (raia A) · vidro verde = contato antes do aviso (raia B) · verde = alcançado a tempo ·
   contorno = holdout (não recebe, mede) · pilares no fim = R$ por janela de 2 meses (altura = R$; faixa = incerteza). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.alcance = function (ctx) {
    const I = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST;
    const passos = [{ id: 'raiaA', dur: 2000 }, { id: 'raiaB', dur: 2000 }, { id: 'pilares', dur: 1400 }, { id: 'tabela', dur: 1000 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const nSite = Math.round(VTZ.num('deriv.saidas_icones_site', 33)), nB = Math.round(VTZ.num('deriv.contato_icones_b', 90));
    const ESP = 5, TAM = 3.8, ZA = -62, ZB = 8, XI = -175, XA = -76, XB = -112, XF = -62, NC = 10;
    const q0 = VTZ.Q(I.n), qA1 = VTZ.Q(I.n), qA2 = VTZ.Q(I.n), qB1 = VTZ.Q(I.n), qB2 = VTZ.Q(I.n);
    const todos = [q0, qA1, qA2, qB1, qB2];
    for (let i = 0; i < I.n; i++) for (const q of todos) q.t(i, 0, 2);
    const ordem = new Float32Array(I.n);
    // slots 100–199 = raia A ; 0–99 = raia B (mesmas 100 saídas)
    for (let k = 0; k < 100; k++) {
      const col = k % NC, row = Math.floor(k / NC), dz = row * ESP;
      const ia = 100 + k, ib = k, site = k < nSite, holdout = k >= nB;
      ordem[ia] = col / NC * 0.9; ordem[ib] = col / NC * 0.9;
      const xs = XI + col * ESP, xe = XF + col * ESP;
      // raia A
      for (const q of todos) q.p(ia, xs, 0, ZA + dz).c(ia, site ? E.saiu.c : E.apagado.c).t(ia, TAM, 2);
      qA1.p(ia, site ? XA + 4 + col * 1.0 : xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.apagado.c);
      qA2.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c);
      qB1.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c); qB2.p(ia, xe, 0, ZA + dz).c(ia, site ? E.desafio.c : E.saiu.c);
      // raia B
      for (const q of [q0, qA1, qA2]) q.p(ib, xs, 0, ZB + dz).c(ib, E.neutro.c).t(ib, TAM, 2);
      qB1.p(ib, XB + 8 + col * ESP, 0, ZB + dz).c(ib, holdout ? E.neutro.c : E.desafio.c).t(ib, TAM, holdout ? 4 : 2);
      qB2.p(ib, xe, 0, ZB + dz).c(ib, holdout ? E.neutro.c : E.desafio.c).t(ib, TAM, holdout ? 4 : 2);
    }
    VTZ.noMundo(ctx, ...todos);
    const vA = S.vidro(4 * ESP + 4, 24, VTZ.COR.texto); vA.position.set(XA, 0, ZA + 1.5 * ESP); g.add(vA);
    const vB = S.vidro(10 * ESP + 6, 24, VTZ.COR.vital); vB.position.set(XB, 0, ZB + 4.5 * ESP); g.add(vB);
    // pilares: 1 u = R$ 1.000
    const k = 1 / 1600, XP = XF + NC * ESP + 26;
    const aLo = 0, aHi = 0; // o valor de A não é medido com os dados do case: sem pilar de A
    const bP = VTZ.num('roi_v2.cenarios.pessimista.lucro_ciclo_brl', 0), bB = VTZ.num('roi_v2.cenarios.base.lucro_ciclo_brl', 0), bO = VTZ.num('roi_v2.cenarios.otimista.lucro_ciclo_brl', 0);
    const pA = S.pilar(12, 12, VTZ.COR.texto, 0.35), pB = S.pilar(12, 12, VTZ.COR.vital, 0.35), pBb = S.pilar(16, 16, VTZ.COR.vital);
    pA.position.set(XP, aLo * k, ZA + 12); pB.position.set(XP, bP * k, ZB + 12); pBb.position.set(XP, bB * k - 0.8, ZB + 12);
    g.add(pA, pB, pBb);
    const cams = { geral: { alvo: [-80, 10, -8], elev: 34, azim: -22, dist: 340, fov: 32, jx: 0.32, jy: 0.64 },
      pilares: { alvo: [-70, 24, -8], elev: 26, azim: -20, dist: 380, fov: 32, jx: 0.31, jy: 0.64 } };
    passos[2].cam = cams.pilares;
    // resumo 5.1 (rodada 4): cada raia e cada grupo com nome, lidos de cima; entram quando o movimento termina
    const AVe = VTZ.av && VTZ.av.etiqueta, xR = XF + NC * ESP + 6;
    const ET = AVe ? [[AVe(['reagir no cancelamento'], { alt: 9 }), -128, ZA - 14, 'A0'], [AVe(['tela do site'], { alt: 7.5, cor: '#EEF3F1' }), XA, ZA + 56, 'A0'],
      [AVe([nSite + ' alcançados (site)'], { alt: 8.5, cor: '#1FD69B', esq: true }), xR + 62, ZA + 6, 'A1'], [AVe([(100 - nSite) + ' saem sem contato (loja)'], { alt: 8.5, cor: '#FF7563', esq: true }), xR + 84, ZA + 30, 'A1'],
      [AVe(['agir antes'], { alt: 9 }), -150, ZB - 12, 'B0'], [AVe(['contato antes de decidir'], { alt: 7.5, cor: '#1FD69B' }), XB, ZB + 60, 'B0'],
      [AVe(['alcançados antes de sair'], { alt: 8.5, cor: '#1FD69B', esq: true }), xR + 80, ZB + 22, 'B1']] : [];
    ET.forEach(([m, x, z]) => { m.position.set(x, 2, z); m.visible = false; g.add(m); });
    const cena = {
      id: 'alcance', prova: 'A só enxerga quem passa pela porta do site; B alcança todos antes das portas.', passos, ordem: { icones: ordem },
      cam: (t) => VTZ.camMix([cams.geral], t, passos),
      entrada: () => ({ icones: q0 }), saida: () => ({ icones: qB2 }),
      seek(t) {
        I.ordem(ordem); I.alfa(1); I.u.uRespiro.value = 0; I.u.uSpread.value = 0.45;
        const a = u(t, 'raiaA', 'linear'), b = u(t, 'raiaB', 'linear');
        if (b > 0) {
          if (b < 0.55) { const m = b / 0.55; I.par(qA2, qB1, m, VTZ.clamp((m - 0.7) / 0.3), 0); }
          else { const m = (b - 0.55) / 0.45; I.par(qB1, qB2, m, m, 0); }
        } else if (a < 0.6) { const m = a / 0.6; I.par(q0, qA1, m, VTZ.clamp((m - 0.75) / 0.25), 0); }
        else { const m = (a - 0.6) / 0.4; I.par(qA1, qA2, m, VTZ.clamp((m - 0.6) / 0.4), 0); }
        S.alfa(vA, VTZ.clamp(a * 4)); S.alfa(vB, VTZ.clamp(b * 4));
        const p = u(t, 'pilares', 'chegada');
        S.altura(pA, (aHi - aLo) * k * p); S.altura(pB, (bO - bP) * k * p); S.altura(pBb, 1.6 * (p > 0.6 ? 1 : 0));
        S.alfa(pA, 0); S.alfa(pB, p > 0 ? 1 : 0); S.alfa(pBb, p > 0.6 ? 1 : 0);
        const r51 = VTZ.fala && VTZ.fala.cap === '5.1', vz = { A0: VTZ.clamp(a * 4), A1: VTZ.clamp((a - 0.85) / 0.15), B0: VTZ.clamp(b * 4), B1: VTZ.clamp((b - 0.85) / 0.15) };
        ET.forEach(([m, , , k]) => { const v = r51 ? (k[0] === 'A' ? Math.max(vz[k], b > 0 ? 1 : 0) : vz[k]) : 0; m.visible = v > 0.01; m.material.opacity = v; m.pinta(1); });
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { rA: w(XI + 22, 14, ZA - 6), rB: w(XI + 30, 14, ZB + 22), vA: w(XA, 30, ZA), vB: w(XB, 30, ZB),
          pA: w(XP, aHi * k + 8, ZA + 12), pB: w(XP, bO * k + 8, ZB + 12) };
      },
    };
    if (!VTZ.apelidos || !VTZ.av || !VTZ.av.tela) return cena;
    // ---- vídeo: Aula 0 (0.7: as raias + o caminho C, os atalhos, a escolha) e Aula 4 (4.5: raias, depois pilares)
    const AV = VTZ.av, C = VTZ.COR, cl = VTZ.clamp, ch = VTZ.ease.chegada, X = [], mk = (o) => { g.add(o); X.push(o); return o; };
    const FT = (w, px) => w + ' ' + px + 'px Archivo, sans-serif', tx = (x, s, X0, Y, px, c, w, al) => { x.font = FT(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X0, Y); };
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const ZC = 74, XC = [-160, -60];
    const faixaC = mk(S.faixa(XC[1] - XC[0], 8, C.vital, 0.8)); faixaC.position.set((XC[0] + XC[1]) / 2, 0.3, ZC);
    const env = (k) => { const m = mk(AV.tela(22, 16, 10, (x, W, H) => { rr(x, 0, 0, W, H, 12, '#F5F8F6'); x.strokeStyle = '#C5CEC9'; x.lineWidth = 7; x.beginPath(); x.moveTo(8, 8); x.lineTo(W / 2, H * 0.55); x.lineTo(W - 8, 8); x.stroke(); tx(x, String(k), W / 2, H * 0.92, 90, k === 1 ? '#C43B15' : '#4A5A68', 800, 'center'); })); m.pinta('1'); return m; };
    const envs = [env(1), env(2)]; envs.forEach((m, j) => m.position.set(XC[j], 9, ZC));
    const tag = (s) => { const m = mk(AV.tela(34, 11, 8, (x, W, H) => { x.setLineDash([18, 12]); x.strokeStyle = '#FFD25E'; x.lineWidth = 6; x.strokeRect(4, 4, W - 8, H - 8); tx(x, s, W / 2, H * 0.72, 56, '#FFD25E', 800, 'center'); })); m.pinta('1'); return m; };
    const tA = tag('teste'), tC = tag('teste'); tA.position.set(-76, 34, -62); tC.position.set(-110, 22, ZC);
    const placa = (s, selo, cor, z) => { const gp = mk(new T.Group()); const poste = new T.Mesh(new T.CylinderGeometry(0.8, 0.8, 34, 8), new T.MeshStandardMaterial({ color: 0xa9b8c4, transparent: true })); poste.position.y = 17; gp.add(poste);
      const b = AV.tela(84, 24, 8, (x, W, H) => { rr(x, 0, 0, W, H, 14, '#F5F8F6'); tx(x, s, 24, 78, 60, '#0D1B2A', 800); x.font = FT(800, 44); const w = x.measureText(selo).width + 30; if (cor === 'tr') { x.setLineDash([14, 10]); x.strokeStyle = '#4A5A68'; x.lineWidth = 5; x.strokeRect(20, 108, w, 62); tx(x, selo, 35, 154, 44, '#4A5A68', 800); } else { rr(x, 20, 108, w, 62, 10, '#C43B15'); tx(x, selo, 35, 154, 44, '#FFFFFF', 800); } });
      b.pinta('1'); b.position.set(0, 40, 0); gp.add(b); gp.position.set(52, 0, z); gp.rotation.y = -0.3; return gp; };
    const pl1 = placa('oferta para todos', 'custo sem retorno', 'c', -46), pl2 = placa('mexer no preço', 'hipótese', 'tr', 24);
    const porta = mk(new T.Mesh(new T.BoxGeometry(30, 44, 16).translate(0, 22, 0), new T.MeshStandardMaterial({ color: 0x0b1622, emissive: 0x050a10, roughness: 0.8, transparent: true }))); porta.position.set(-130, 0, 112);
    const lacre = mk(AV.tela(52, 36, 10, (x, W, H) => { rr(x, 0, 0, W, H, 16, '#F5F8F6'); x.strokeStyle = '#C5CEC9'; x.lineWidth = 8; x.beginPath(); x.moveTo(12, 14); x.lineTo(W / 2, H * 0.58); x.lineTo(W - 12, 14); x.stroke(); x.fillStyle = '#E5A823'; x.beginPath(); x.arc(W / 2, H * 0.58, 70, 0, 7); x.fill(); x.fillStyle = '#FFC83D'; x.beginPath(); x.arc(W / 2, H * 0.58, 56, 0, 7); x.fill(); tx(x, '10/08', W / 2, H * 0.58 + 16, 44, '#0D1B2A', 800, 'center'); }));
    lacre.pinta('1'); lacre.position.set(-60, 22, 112); const brilhoB = mk(S.faixa(56, 54, C.vital, 0.2)); brilhoB.position.set(-40, 0.2, 30);
    const seg = (t, f, tm) => ({ t, f, tm }); void seg;
    const fC = (t, f) => { const k = ch(cl(f * 2)); S.alfa(faixaC, k); faixaC.scale.x = Math.max(0.01, k); envs.forEach((m, j) => { S.alfa(m, ch(cl(f * 3 - j * 0.6))); m.rotation.y = 0.1 * Math.sin(ctx.mundo.tempo.value / 800 + j); }); };
    const fAt = (t, f) => { fC(t, 1); [pl1, pl2].forEach((p, j) => { const k = ch(cl(f * 2.5 - j * 0.7)); S.alfa(p, k); p.position.y = (1 - k) * -30; }); };
    const fEs = (t, f) => { fC(t, 1); [pl1, pl2].forEach((p) => S.alfa(p, 0.35)); const k = ch(cl(f * 2)); S.alfa(brilhoB, k * (0.8 + 0.2 * Math.sin(ctx.mundo.tempo.value / 300))); S.alfa(tA, cl(f * 3 - 1)); S.alfa(tC, cl(f * 3 - 1.3)); S.alfa(faixaC, 1 - 0.5 * k); S.alfa(vA, 1 - 0.55 * k); };
    const fPor = (t, f) => { const k = ch(cl(f * 2)); I.alfa(1 - 0.6 * k); S.alfa(porta, k); S.alfa(lacre, ch(cl(f * 2 - 0.5))); lacre.position.y = 22 + 1.5 * Math.sin(ctx.mundo.tempo.value / 600); S.alfa(brilhoB, 0.3); };
    const ce = VTZ.apelidos(cena, [['raias@0.7.1', 'alcance', 'raias', 1, '0.7', ['raiaA', 0, 0.62]], ['raias@0.7.2', 'alcance', 'raias', 2, '0.7', ['raiaA', 0.62, 1]], ['raias@0.7.3', 'alcance', 'raias', 3, '0.7', ['raiaB', 0, 1]],
      ['raia_c@0.7.1', 'alcance', 'raia_c', 1, '0.7', ['raiaB', 'fim'], fC], ['raia_c@0.7.2', 'alcance', 'raia_c', 2, '0.7', ['raiaB', 'fim'], fAt], ['raia_c@0.7.3', 'alcance', 'raia_c', 3, '0.7', ['raiaB', 'fim'], fEs],
      ['raia_c@0.7.4', 'alcance', 'raia_c', 4, '0.7', ['raiaB', 'fim'], fPor], ['raias@4.5.1', 'alcance', 'raias', 1, '4.5', ['raiaA', 'raiaB']], ['raias@4.5.2', 'alcance', 'raias', 2, '4.5', ['pilares', 'pilares']]]);
    const cam0 = { alvo: [0, 0, 0], elev: 34, azim: -14, dist: 400, fov: 30 }, ap = (id, bx, cam) => { const a = ce.apelido(id); if (a) { a.bx = bx; a.cam = cam || cam0; } };
    ['raias@0.7.1', 'raias@0.7.2', 'raias@0.7.3', 'raias@4.5.1'].forEach((id) => ap(id, [-182, 0, -70, -10, 24, 58])); ap('raia_c@0.7.1', [-182, 0, -70, -10, 24, 84]); ap('raia_c@0.7.2', [-182, 0, -70, 96, 60, 84]); ap('raia_c@0.7.3', [-182, 0, -70, 96, 60, 84]);
    ap('raia_c@0.7.4', [-160, 0, 60, -20, 50, 130], { ...cam0, elev: 24, azim: -6 }); ap('raias@4.5.2', [-182, 0, -70, 30, 60, 58]);
    const s1 = ce.seek; ce.seek = (t) => { X.forEach((o) => { o.visible = false; }); S.alfa(vA, 1); s1(t); }; return ce;
  };
})();
