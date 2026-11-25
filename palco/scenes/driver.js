/* driver.js · Aula 4 (4.1). O espectador entende: "toda hipótese de por que o segmento sai vem com a métrica que a mede e o critério que a derrubaria;
   o teste decide, e o resultado vira a ficha de playbook do segmento".
   Mapeamento: cartão = 1 hipótese (driver) de 1 segmento com 3 campos (afirmação, métrica, "refuta se") · gráfico = saída em 60 dias, antes (fev–mar) e depois
   (abr–jun) de abril: cinza = demais modalidades, Sol = Estúdio, tracejado coral = onde o Estúdio estaria se piorasse como os demais (a hipótese prevê acima);
   a distância até a linha real = o efeito (diferença em diferenças, p.p.) · carimbo = veredito · ficha = playbook (gancho, canal, quem fica de fora, indicador). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const F = (w, px) => w + ' ' + px + 'px Archivo, sans-serif';
  VTZ.cartaz = VTZ.cartaz || function (w, d, px, pinta) {
    const c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(d * px);
    const tex = new T.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = T.SRGBColorSpace;
    const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
    m.rotation.x = -Math.PI / 2; let k0 = null;
    m.pinta = (k) => { if (k === k0) return; k0 = k; const x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height); pinta(x, c.width, c.height, k); tex.needsUpdate = true; };
    if (document.fonts) ['400', '600', '800'].forEach((p) => document.fonts.load(p + ' 40px Archivo').then(() => { k0 = null; }));
    return m;
  };
  VTZ.cenas.driver = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, cartaz = VTZ.cartaz, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, e = VTZ.ease.chegada;
    const passos = [['hipotese.1', 10400], ['hipotese.2', 7000], ['did.1', 9600], ['did.2', 4400], ['veredito.1', 9400], ['veredito.2', 8000], ['veredito.3', 6100], ['playbook.1', 7900], ['playbook.2', 7500], ['playbook.3', 11500], ['playbook.4', 5400]].map(([id, dur]) => ({ id, dur }));
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; }); const u = VTZ.passos(passos), L = (id) => u(ctx_t, id, 'linear'); let ctx_t = 0;
    const eP = VTZ.num('drivers.por_segmento.estudio.taxas.estudio_pre', 0.129), eQ = VTZ.num('drivers.por_segmento.estudio.taxas.estudio_pos', 0.123), dP = VTZ.num('drivers.por_segmento.estudio.taxas.demais_pre', 0.14), dQ = VTZ.num('drivers.por_segmento.estudio.taxas.demais_pos', 0.179);
    const ef = VTZ.num('drivers.por_segmento.estudio.efeito_pp', -4.5), ic0 = VTZ.num('drivers.por_segmento.estudio.ic_pp.0', -6.2), ic1 = VTZ.num('drivers.por_segmento.estudio.ic_pp.1', -2.9);
    const n1 = (v, d) => VTZ.fmtNum(v, { dec: d == null ? 1 : d });
    const SEG = [{ n: 'Estúdio', c: '#E5A823', a: 'Em abril o catálogo mudou (funcional virou HIIT) e o Estúdio saiu mais [H]', m: 'saída em 60 dias: Estúdio × demais, antes e depois de abril', r: 'IC95% do efeito todo abaixo de zero' },
      { n: 'Pedal', c: '#4FB3E0', a: 'O uso cai fora da temporada e o app compete com o ciclocomputador [H]', m: 'saída em 60 dias: pedal × demais, inverno × verão', r: 'IC95% do efeito todo abaixo de zero' },
      { n: 'Corredor de prova', c: '#9B83F0', a: 'Passada a prova, some o motivo para pagar [H]', m: 'saída em 60 dias: prova já passou × por vir', r: 'IC95% da razão de chances todo abaixo de 1' },
      { n: 'Perdendo o ritmo', c: '#E571A8', a: '', m: '', r: '' }];
    const HL = ['Conteúdo e novidade', 'Sazonalidade e clima', 'Fim do objetivo'], GANCHO = [null, null, 'depois da prova, a próxima meta', 'meta pequena de retorno: 2 treinos curtos na semana'], FIC = ['gancho', 'canal', 'quem fica de fora', 'indicador'];
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const tx = (x, s, X, Y, px, c, w, al) => { x.font = F(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const quebra = (x, s, W) => { const ls = []; let li = ''; s.split(' ').forEach((w) => { if (x.measureText(li + ' ' + w).width > W && li) { ls.push(li); li = w; } else li = li ? li + ' ' + w : w; }); ls.push(li); return ls; };
    function face(i) { const s = SEG[i]; return (x, W, H, k) => { const [modo, fq, fl] = k.split(':').map(Number), f = fq / 60;
      rr(x, 0, 0, W, H, 34, '#13212F'); rr(x, 0, 0, 26, H, 12, s.c); if (modo !== 4) tx(x, s.n, 62, 78, 68, '#EEF3F1');
      if (modo === 4) { tx(x, s.n, 62, 190, s.n.length > 12 ? 78 : 96, '#EEF3F1'); x.font = F(700, 66); x.fillStyle = s.c; quebra(x, HL[i], W - 120).forEach((l, q) => x.fillText(l, 62, 310 + q * 76)); }
      else if (modo <= 1) [['afirmação', s.a, 0, 0.4, 100], ['métrica', s.m, 0.4, 0.7, 300], ['refuta se', s.r, 0.7, 1, 500]].forEach(([lab, txt, a, b, y], j) => {
        tx(x, lab.toUpperCase(), 62, y + 36, 42, j === 2 ? '#FF7563' : s.c, 800); x.strokeStyle = '#3A5370'; x.lineWidth = 4; x.setLineDash([14, 10]); x.strokeRect(54, y + 48, W - 90, 146); x.setLineDash([]);
        if (modo === 1) { const vis = txt.slice(0, Math.round(txt.length * cl((f - a) / (b - a)))); x.font = F(700, 42); x.fillStyle = '#EEF3F1'; quebra(x, vis, W - 130).slice(0, 3).forEach((l, q) => x.fillText(l, 76, y + 98 + q * 46)); } });
      else FIC.forEach((lab, j) => { const y = 118 + j * 140 + (j > 0 && modo === 3 && GANCHO[i] ? 24 : 0), on = cl(f * 5 - j * 0.9); if (on <= 0) return; x.globalAlpha = on; tx(x, lab.toUpperCase(), 62, y + 34, 50, s.c, 800);
        if (j === 0 && modo === 3 && GANCHO[i]) { x.font = F(700, 44); x.fillStyle = '#FFD25E'; quebra(x, GANCHO[i], W - 110).slice(0, 2).forEach((l, q) => x.fillText(l, 62, y + 80 + q * 46)); } else rr(x, 62, y + 60, W - 130 - j * 40, 26, 12, '#3A5370'); x.globalAlpha = 1; });
      if (fl) { rr(x, W - 470, H - 112, 440, 84, 42, 'rgba(255,210,94,0.18)'); x.strokeStyle = '#FFD25E'; x.lineWidth = 5; x.beginPath(); x.roundRect(W - 470, H - 112, 440, 84, 42); x.stroke(); tx(x, 'correlacional', W - 250, H - 52, 56, '#FFD25E', 700, 'center'); } }; }
    const Y = (v) => 640 - (v * 100 - 10) / 10 * 520, XP = 540, XQ = 1180;
    const grafico = cartaz(250, 150, 6, (x, W, H, k) => { const [a, b, c] = k.split(':').map(Number).map((v) => v / 40);
      rr(x, 0, 0, W, H, 40, '#13212F'); x.lineWidth = 3; [10, 12, 14, 16, 18, 20].forEach((v) => { x.strokeStyle = '#24364A'; x.beginPath(); x.moveTo(170, Y(v / 100)); x.lineTo(1400, Y(v / 100)); x.stroke(); tx(x, v + '%', 150, Y(v / 100) + 20, 60, '#7F93A3', 600, 'right'); });
      tx(x, 'antes de abril', XP, 740, 62, '#A9B8C4', 600, 'center'); tx(x, 'depois', XQ, 740, 62, '#A9B8C4', 600, 'center'); tx(x, 'saída em 60 dias', 200, 70, 62, '#A9B8C4', 600);
      const lin = (v0, v1, p, col, dash) => { x.strokeStyle = col; x.lineWidth = 12; x.setLineDash(dash || []); x.beginPath(); x.moveTo(XP, Y(v0)); x.lineTo(lerp(XP, XQ, p), Y(lerp(v0, v1, p))); x.stroke(); x.setLineDash([]); };
      const pt = (xx, v, col) => { x.fillStyle = col; x.beginPath(); x.arc(xx, Y(v), 20, 0, 7); x.fill(); }, p1 = cl(a * 3), p2 = cl((a - 0.35) / 0.65);
      if (b > 0) { x.fillStyle = 'rgba(255,117,99,0.10)'; x.beginPath(); x.moveTo(XP, Y(eP)); x.lineTo(lerp(XP, XQ, cl(b * 1.2)), Y(lerp(eP, eP + dQ - dP, cl(b * 1.2)))); x.lineTo(lerp(XP, XQ, cl(b * 1.2)), 90); x.lineTo(XP, 90); x.fill(); lin(eP, eP + dQ - dP, cl(b * 1.2), '#FF7563', [30, 20]); if (b > 0.6) { tx(x, 'se fosse verdade,', 470, 190, 62, '#FF7563', 700); tx(x, 'ficaria acima', 470, 252, 62, '#FF7563', 700); } }
      if (p1 > 0) { pt(XP, dP, '#A9B8C4'); pt(XP, eP, '#E5A823'); tx(x, 'demais', XP - 36, Y(dP) - 26, 64, '#A9B8C4', 700, 'right'); tx(x, 'Estúdio', XP - 36, Y(eP) + 66, 64, '#E5A823', 800, 'right'); }
      if (p2 > 0) { lin(dP, dQ, p2, '#A9B8C4'); lin(eP, eQ, p2, '#E5A823'); if (p2 >= 1) { pt(XQ, dQ, '#A9B8C4'); pt(XQ, eQ, '#E5A823'); tx(x, n1(dQ * 100) + '%', XQ + 40, Y(dQ) + 20, 68, '#A9B8C4', 800); tx(x, n1(eQ * 100) + '%', XQ + 40, Y(eQ) + 20, 68, '#E5A823', 800); } }
      if (c > 0) { const y0 = Y(eP + dQ - dP), y1 = Y(eQ), yy = lerp(y0, y1, cl(c * 1.6)); x.strokeStyle = '#EEF3F1'; x.lineWidth = 8; x.beginPath(); x.moveTo(XQ + 28, y0); x.lineTo(XQ + 28, yy); x.stroke();
        if (c > 0.5) { rr(x, 640, 560, 520, 86, 12, '#FFD25E'); tx(x, n1(ef).replace('-', '−') + ' p.p.', 666, 626, 76, '#0D1B2A', 800); tx(x, 'IC95% [' + n1(ic0).replace('-', '−') + '; ' + n1(ic1).replace('-', '−') + ']', 760, 850, 58, '#A9B8C4', 600, 'center'); } } });
    grafico.position.set(62, 0.2, 0); g.add(grafico);
    const linha = cartaz(210, 22, 6, (x, W, H, k) => { const pin = Number(k) / 60; ['fev', 'mar', 'abr', 'mai', 'jun'].forEach((m, i) => { rr(x, 14 + i * 248, 56, 240, 18, 9, i === 2 ? '#FFD25E' : '#3A5370'); tx(x, m, 134 + i * 248, 46, 46, i === 2 ? '#FFD25E' : '#A9B8C4', 700, 'center'); });
      if (pin > 0) { x.fillStyle = '#FF7563'; x.beginPath(); x.arc(14 + 2 * 248 + 120, 64 - (1 - pin) * 30, 22, 0, 7); x.fill(); } });
    linha.position.set(0, 0.2, 108); g.add(linha);
    const setas = cartaz(330, 44, 6, (x, W, H, k) => { const f = Number(k) / 60; [['score', 'oferta'], ['segmento', 'texto']].forEach(([a, b], j) => { const X0 = j * 990, cj = j ? '#1FD69B' : '#FFD25E';
      x.strokeStyle = cj; x.lineWidth = 6; x.beginPath(); x.roundRect(X0 + 40, 70, 380, 120, 20); x.stroke(); tx(x, a, X0 + 230, 150, 70, cj, 800, 'center');
      x.strokeStyle = '#EEF3F1'; x.lineWidth = 10; x.beginPath(); x.moveTo(X0 + 440, 130); x.lineTo(X0 + 440 + 120 * cl(f * 2 - j * 0.6), 130); x.stroke();
      if (cl(f * 2 - j * 0.6) >= 1) { x.beginPath(); x.moveTo(X0 + 570, 100); x.lineTo(X0 + 600, 130); x.lineTo(X0 + 570, 160); x.stroke(); } x.globalAlpha = cl(f * 2 - 0.5 - j * 0.6); x.strokeStyle = cj; x.lineWidth = 6; x.beginPath(); x.roundRect(X0 + 610, 70, 360, 120, 20); x.stroke(); tx(x, b, X0 + 790, 150, 70, '#EEF3F1', 800, 'center'); x.globalAlpha = 1; }); });
    setas.position.set(0, 0.2, -120); g.add(setas);
    const env = cartaz(120, 80, 6, (x, W, H) => { rr(x, 0, 0, W, H, 40, '#EEF3F1'); x.strokeStyle = '#FFD25E'; x.lineWidth = 12; x.beginPath(); x.roundRect(6, 6, W - 12, H - 12, 38); x.stroke(); x.strokeStyle = '#A9B8C4'; x.lineWidth = 8; x.beginPath(); x.moveTo(30, 40); x.lineTo(W / 2, H * 0.58); x.lineTo(W - 30, 40); x.stroke(); });
    env.position.set(0, 0.3, 0); env.pinta(0); g.add(env);
    const cards = SEG.map((s, i) => { const m = new T.Group(); g.add(m); const sl = new T.Mesh(new T.BoxGeometry(105, 3, 90), new T.MeshStandardMaterial({ color: 0x13212f, roughness: 0.5, fog: false })); sl.position.y = 1.5; m.add(sl);
      const f = cartaz(105, 90, 8, face(i)); f.position.y = 3.2; f.pinta('0:0:0'); m.add(f); m.f = f; const sb = S.sombra(70); sb.scale.set(1, 0.7, 1); m.add(sb);
      const pv = new T.Group(); pv.position.y = 4; m.add(pv); m.carimbo = cartaz(86, 24, 8, (x, W, H) => { const ref = i === 0; x.strokeStyle = ref ? '#FF7563' : '#FFD25E'; x.lineWidth = 14; x.beginPath(); x.roundRect(10, 10, W - 20, H - 20, 30); x.stroke(); tx(x, ref ? 'REFUTADA' : '[H] inconclusivo', W / 2, H / 2 + 26, ref ? 100 : 78, ref ? '#FF7563' : '#FFD25E', 800, 'center'); });
      m.carimbo.pinta(0); pv.rotation.y = 0.2; pv.position.z = 16; pv.scale.setScalar(0.92); pv.add(m.carimbo); m.pv = pv; return m; });
    const A = [[[0, 0, 2], [-150, 0, 1], [-115, 0, 1], [-85, -55, 1.35]], [[0, 150, 1], [0, 150, 1], [0, 0, 1], [85, -55, 1.35]], [[115, 150, 1], [115, 150, 1], [115, 0, 1], [-85, 70, 1.35]], [[230, 70, 1], [230, 70, 1], [230, 70, 1], [85, 70, 1.35]]];
    const BX = [[-112, 0, -100, 112, 30, 120], [-205, 0, -82, 185, 25, 84], [-175, 0, -62, 175, 25, 62], [-165, 0, -145, 165, 25, 135]];
    const cam = { alvo: [0, 0, 0], elev: 62, azim: -2, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    const fases = (t) => { ctx_t = t; return [V(cl(L('did.1') / 0.22)), V(cl(L('veredito.2') / 0.4)), V(cl(L('playbook.1') / 0.5))]; };
    return {
      id: 'driver', prova: 'Toda hipótese tem métrica e critério de refutação; o veredito vira playbook.', passos, cam: () => cam,
      seek(t) {
        const [m1, m2, m3] = fases(t), tp = ctx.mundo.tempo.value / 1000, h2 = L('hipotese.2'), pl1 = L('playbook.1'), pl2 = L('playbook.2'), pl4 = L('playbook.4'), v1 = L('veredito.1'), v2 = L('veredito.2'), v3 = L('veredito.3');
        const ms = [m1, m2, m3];
        S.alfa(grafico, cl(L('did.1') * 5) * (1 - cl(v2 * 4))); grafico.pinta(Math.round(L('did.1') * 40) + ':' + Math.round(L('did.2') * 40) + ':' + Math.round(v1 * 40));
        S.alfa(linha, (1 - cl(L('did.1') * 6)) * (t > passos[1].ini ? 1 : 0)); linha.pinta(Math.round(cl((h2 - 0.55) / 0.3) * 60));
        S.alfa(setas, cl(L('playbook.3') * 4)); setas.pinta(Math.round(L('playbook.3') * 60 * 0.8)); S.alfa(env, cl(pl4 * 5) * 0.95);
        cards.forEach((c, i) => {
          let p = A[i][0]; for (let j = 0; j < 3; j++) p = p.map((v, k) => lerp(v, A[i][j + 1][k], ms[j]));
          const k4 = V(cl((pl4 - 0.12 * i) / 0.6)), fl = cl((pl1 - 0.12 * i) / 0.5), sq = Math.max(0.04, Math.abs(Math.cos(Math.PI * fl)));
          const modo = i === 3 ? (pl2 > 0.2 ? 3 : 2) : fl > 0.5 ? (pl2 > 0.2 && i === 2 ? 3 : 2) : i === 0 ? (m1 > 0.4 ? 4 : t >= passos[1].ini ? 1 : 0) : 4;
          const ff = modo === 0 || modo === 4 ? 0 : modo === 1 ? (i === 0 ? Math.round(cl(h2 * 1.1) * 60) : 60) : Math.round(cl(i === 3 ? (pl1 - 0.3) / 0.5 : (fl - 0.5) * 2) * 60 + (pl2 > 0 ? 60 : 0));
          c.f.pinta(modo + ':' + Math.min(60, ff) + ':' + (modo === 4 && v3 > 0.2 ? 1 : 0));
          c.position.set(lerp(p[0], 0, k4), 6 * Math.sin(Math.PI * fl) + 40 * Math.sin(Math.PI * k4) + 0.5 * Math.sin(tp * 1.5 + i), lerp(p[1], 0, k4)); c.scale.set(lerp(p[2], 0.35, k4), 1, lerp(p[2], 0.35, k4) * sq);
          const dim = i === 0 || i === 1 ? 1 : 1; void dim;
          const vis = i === 0 ? 1 : i === 3 ? (pl1 > 0.02 ? 1 : 0) : (m2 > 0.02 ? 1 : 0), hl = pl2 > 0 ? (i === 2 || i === 3 ? 1 : 0.5) : 1;
          S.alfa(c, vis * hl * (1 - cl((k4 - 0.8) / 0.2)));
          const sp = i === 0 ? cl((v1 - 0.55) / 0.25) : cl(((v2 - 0.55) / 0.3) - i * 0.05); c.carimbo.pinta(0);
          c.pv.position.y = 4 + (1 - e(sp)) * 60; c.pv.scale.setScalar(0.92 * (1 + (1 - e(sp)) * 0.7)); S.alfa(c.pv, (sp > 0 ? 1 : 0) * (1 - cl(pl1 * 4)));
        });
      },
      caixa(t) { ctx_t = t; let a = BX[0]; const st = [passos[2].ini, passos[5].ini, passos[7].ini];
        for (let j = 0; j < 3; j++) { const k = V(cl((t - st[j]) / 1800)); a = a.map((v, i) => lerp(v, BX[j + 1][i], k)); }
        return new T.Box3(new T.Vector3(a[0], a[1], a[2]), new T.Vector3(a[3], a[4], a[5])); },
      ancoras() { return {}; },
    };
  };
})();
