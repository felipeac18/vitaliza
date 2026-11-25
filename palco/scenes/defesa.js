/* defesa.js · Aula 4 (4.5). O espectador entende: "a banca faz seis perguntas difíceis; cada resposta começa pelo número que a sustenta".
   Mapeamento: 1 cartão = 1 pergunta da banca (azul = negócio, verde = tecnologia); virado para baixo → vira e mostra a pergunta → cresce em painel e
   o número da resposta se desenha (altura/comprimento/pontos = o dado: lift e precisão × break-even; regra × score em R$; 100 pessoas com e sem contato;
   pilar pessimista e bandeira da semana 14; efeito de religamento colado no zero e 2/3 das saídas fora do alcance de A; quatro provas contra vazamento)
   → ao fim, os seis cartões ficam com o número em destaque (marca-texto Sol). */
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
  VTZ.cenas.defesa = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, cartaz = VTZ.cartaz, cl = VTZ.clamp, lerp = VTZ.lerp, e = VTZ.ease.chegada, V = VTZ.ease.viagem;
    const D = [[3200, 13500], [3900, 13600], [4400, 7000], [3500, 9400], [3700, 12000], [4500, 15500]];
    const passos = [{ id: 'perguntas.1', dur: 10100 }]; D.forEach(([a, b], i) => passos.push({ id: 'q' + (i + 1) + '.1', dur: a }, { id: 'q' + (i + 1) + '.2', dur: b }));
    passos.push({ id: 'q6.3', dur: 8500 }, { id: 'q6.4', dur: 8400 }, { id: 'q6.5', dur: 3150 });
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; }); const u = VTZ.passos(passos);
    const lift = VTZ.num('validacao.agregado.lgbm.lift_top10', 2.2), prec = VTZ.num('validacao.precisao_cupom.manchete', 0.49), be = VTZ.num('threshold.cupom.precisao_break_even', 0.3);
    const regra = VTZ.num('deriv.ingenua_perde_brl', 16716), score = VTZ.num('politica_v2.onde_o_modelo_paga.canal_escasso.delta_brl', 6352);
    const sem = VTZ.num('deriv.parado_sem_contato_100', 8.4), com = VTZ.num('deriv.parado_com_contato_100', 30.4), pess = VTZ.num('roi_v2.cenarios.pessimista.lucro_mes_regime_brl', 1348);
    const sem14 = VTZ.num('experimentos_v2.cronograma.5.semana', 14), efeito = VTZ.num('campanha.religamento_desligados_desafio.efeito', 0.002), nTestes = VTZ.num('deriv.n_testes', 347);
    const n1 = (v, d) => VTZ.fmtNum(v, { dec: d || 0 }), mil = (v) => 'R$ ' + n1(v / 1000, v < 10000 ? 1 : 0) + ' mil';
    const Q = [['Tecnologia', 'O AUC de vocês é baixo. Por que confiar?'], ['Negócio', 'O modelo não decide nada; é tudo regra.'], ['Negócio', 'Por que não falar com todo mundo, inclusive com os parados?'],
      ['Negócio', 'E se o efeito de agosto não se repetir?'], ['Negócio', 'Por que não o caminho A, que é mais rápido?'], ['Tecnologia', 'Como vocês sabem que não há vazamento?']];
    const NUM = ['2,2×', mil(regra), n1(sem) + ' → ' + n1(com), mil(pess) + '/mês', '+' + n1(efeito * 100, 1) + ' p.p.', n1(nTestes) + ' testes'];
    const W = 880, H = 660, cor = (c) => '#' + c.toString(16).padStart(6, '0');
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const tx = (x, s, X, Y, px, c, w, al) => { x.font = F(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const marca = (x, s, X, Y, px) => { x.font = F(800, px); const w = x.measureText(s).width; rr(x, X - 12, Y - px * 0.85, w + 24, px * 1.05, 10, '#FFD25E'); tx(x, s, X, Y, px, '#0D1B2A'); };
    const dots = (x, X, Y, n, c) => { for (let k = 0; k < 100; k++) { x.fillStyle = k < n ? c : '#3A5370'; x.beginPath(); x.arc(X + (k % 10) * 28, Y + 252 - Math.floor(k / 10) * 28, 9, 0, 7); x.fill(); } };
    const EV = [ // evidência de cada cartão: p ∈ [0,1] (o dado se desenha); área y 200–590
      (x, p) => { rr(x, 70, 500 - 100 * p, 100, 100 * p, 8, '#7F93A3'); const h = lift / 2.4 * 230 * p; rr(x, 210, 500 - h, 100, h, 8, '#1FD69B');
        tx(x, 'média', 120, 548, 40, '#A9B8C4', 600, 'center'); tx(x, 'topo 10%', 260, 548, 40, '#A9B8C4', 600, 'center'); marca(x, n1(lift * p, 1) + '×', 190, 500 - h - 24, 56);
        tx(x, 'precisão do cupom', 470, 235, 42, '#A9B8C4', 600); rr(x, 470, 300, 360 * prec / 0.6 * p, 60, 8, '#FFD25E'); x.fillStyle = '#FF7563'; x.fillRect(470 + 360 * be / 0.6 - 3, 280, 6, 100);
        tx(x, 'break-even ' + n1(be * 100) + '%', 470 + 360 * be / 0.6, 420, 40, '#FF7563', 700, 'center'); marca(x, n1(prec * 100 * p) + '%', 560, 475, 64); },
      (x, p) => { const h1 = regra / 18000 * 280 * p, h2 = score / 18000 * 280 * p; rr(x, 120, 520 - h1, 190, h1, 8, '#1FD69B'); rr(x, 500, 520 - h2, 190, h2, 8, '#FFD25E');
        tx(x, 'a regra evita', 215, 566, 40, '#A9B8C4', 600, 'center'); tx(x, 'o score vale até', 595, 566, 40, '#A9B8C4', 600, 'center'); marca(x, mil(regra * p), 150, 520 - h1 - 26, 52); marca(x, mil(score * p), 520, 520 - h2 - 26, 52); },
      (x, p) => { dots(x, 90, 280, Math.round(sem * p), '#FF7563'); dots(x, 500, 280, Math.round(com * p), '#FF7563'); tx(x, 'sem contato', 215, 576, 40, '#A9B8C4', 600, 'center'); tx(x, 'com contato', 625, 576, 40, '#A9B8C4', 600, 'center');
        marca(x, n1(sem * p) + ' em 100', 120, 262, 48); marca(x, n1(com * p) + ' em 100', 530, 262, 48); },
      (x, p) => { const h = Math.max(4, 190 * p); rr(x, 110, 520 - h, 170, h, 8, '#FF7563'); marca(x, mil(pess) + '/mês', 70, 520 - h - 26, 50); tx(x, 'pessimista', 195, 566, 40, '#A9B8C4', 600, 'center');
        x.fillStyle = '#EEF3F1'; x.fillRect(520, 270, 8, 280); const w = 300 * VTZ.clamp(p * 2 - 0.5); rr(x, 528, 270, w, 90, 6, '#FFD25E'); if (p > 0.6) { tx(x, 'semana ' + n1(sem14), 540, 328, 54, '#0D1B2A'); tx(x, 'para tudo antes', 540, 410, 46, '#EEF3F1', 700); tx(x, 'de escalar', 540, 462, 46, '#EEF3F1', 700); } },
      (x, p) => { tx(x, 'religamento em agosto', 40, 235, 42, '#A9B8C4', 600); x.fillStyle = '#5C7183'; x.fillRect(60, 320, 760, 5); [-5, 0, 5].forEach((v) => { x.fillRect(440 + v * 70 - 2, 300, 4, 45); tx(x, (v > 0 ? '+' : '') + v, 440 + v * 70, 385, 38, '#A9B8C4', 600, 'center'); });
        x.fillStyle = '#FFD25E'; x.beginPath(); x.arc(440 + efeito * 100 * 70 * p, 322, 20, 0, 7); x.fill(); marca(x, '+' + n1(efeito * 100 * p, 1) + ' p.p.', 330, 280, 44); tx(x, 'o caminho A enxerga só 1 em 3 saídas', 40, 450, 40, '#A9B8C4', 600);
        rr(x, 60, 480, 250 * cl(p * 1.5), 56, 6, '#1FD69B'); rr(x, 310, 480, 500 * cl(p * 1.5), 56, 6, '#5C7183'); },
      (x, p) => { ['variáveis só antes do corte', 'teste que apaga o futuro: ' + n1(nTestes), 'teste sempre depois do treino', 'corte de julho: fora'].forEach((s, i) => { const a = cl(p * 4.2 - i * 0.9); if (a <= 0) return;
        x.globalAlpha = a; tx(x, '✓', 40, 270 + i * 82, 64, '#1FD69B'); tx(x, s, 110, 270 + i * 82, 50, '#EEF3F1', 700); if (i === 3) { x.fillStyle = '#5C7183'; for (let k = 0; k < 16; k++) x.fillRect(110 + k * 22, 306 + i * 82 - 8, 10, 6); } x.globalAlpha = 1; }); },
    ];
    function pinta(i) { return (x, Wc, Hc, k) => { const [est, pq] = k.split(':').map(Number), p = pq / 60, area = Q[i][0] === 'Tecnologia' ? C.vital : C.dinheiro;
      rr(x, 0, 0, Wc, Hc, 36, '#13212F'); x.lineWidth = 8; x.strokeStyle = est === 0 ? '#3A5370' : cor(area); x.beginPath(); x.roundRect(4, 4, Wc - 8, Hc - 8, 34); x.stroke();
      if (est === 0) { tx(x, '?', Wc / 2, 410, 360, '#FFD25E', 800, 'center'); tx(x, 'pergunta ' + (i + 1), Wc / 2, 560, 70, '#A9B8C4', 700, 'center'); return; }
      tx(x, Q[i][0].toUpperCase() + ' · ' + (i + 1), 40, 72, 44, cor(area), 800);
      const fs = est === 1 ? 104 : 54; x.font = F(800, fs); const ls = []; let li = ''; ('“' + Q[i][1] + '”').split(' ').forEach((w) => { if (x.measureText(li + ' ' + w).width > Wc - 80 && li) { ls.push(li); li = w; } else li = li ? li + ' ' + w : w; }); ls.push(li);
      ls.forEach((s, j) => tx(x, s, 40, (est === 1 ? 200 : 134) + j * fs * 1.08, fs, '#EEF3F1', 800));
      if (est === 2) { x.save(); x.translate(0, 60); EV[i](x, p); x.restore(); } else if (est === 3) marca(x, NUM[i], 60, 520, NUM[i].length > 12 ? 88 : NUM[i].length > 9 ? 112 : 150); }; }
    const POS = [-126, 0, 126].flatMap((px) => [-55, 55].map((pz) => [px, pz])).sort((a, b) => a[1] - b[1] || a[0] - b[0]);
    const cards = Q.map((q, i) => { const m = new T.Group(); g.add(m); const sl = new T.Mesh(new T.BoxGeometry(110, 3, 82.5), new T.MeshStandardMaterial({ color: C.painel, roughness: 0.5, fog: false })); sl.position.y = 1.5; m.add(sl);
      const f = cartaz(110, 82.5, 8, pinta(i)); f.position.y = 3.2; f.pinta('0:0'); m.add(f); const sb = S.sombra(70); sb.scale.set(1, 0.6, 1); m.add(sb); m.f = f; return m; });
    const cam = { alvo: [0, 0, 0], elev: 62, azim: -2, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    const X0 = passos[0].ini, A = [-196, 0, -100, 196, 30, 100], B = [-150, 0, -112, 150, 40, 112];
    const grow = (i, t) => { const q2 = u(t, 'q' + (i + 1) + '.2', 'linear'), nx = i < 5 ? u(t, 'q' + (i + 2) + '.1', 'linear') : u(t, 'q6.3', 'linear'); return V(cl(q2 / 0.18)) * (1 - V(cl(nx / 0.3))); };
    return {
      id: 'defesa', prova: 'Cada objeção da banca tem uma resposta que começa por um número.', passos, cam: () => cam,
      seek(t) {
        const tp = ctx.mundo.tempo.value / 1000, d0 = u(t, 'perguntas.1', 'linear'); let any = 0; const gr = cards.map((_, i) => grow(i, t)); gr.forEach((v) => (any = Math.max(any, v)));
        const fin = u(t, 'q6.3', 'linear');
        cards.forEach((m, i) => {
          const k = cl((d0 - 0.11 * i) / 0.4), fl = u(t, 'q' + (i + 1) + '.1', 'linear'), p2 = u(t, 'q' + (i + 1) + '.2', 'linear'), kk = cl((fin - 0.1 * i) / 0.25);
          let est = fl > 0.5 ? (p2 > 0.12 ? 2 : 1) : 0; const pq = kk > 0 ? 60 : Math.round(cl((p2 - 0.2) / 0.55) * 60); if (kk > 0.5) est = 3; else if (kk > 0) est = 2;
          const sq = Math.max(0.03, Math.abs(Math.cos(Math.PI * fl) * Math.cos(Math.PI * kk))), ly = 30 * Math.sin(Math.PI * fl) + 24 * Math.sin(Math.PI * kk), g_ = gr[i], bob = 0.5 * Math.sin(tp * 1.6 + i * 1.3);
          m.f.pinta(est + ':' + pq); const [px, pz] = POS[i], esc = lerp(1, 2.6, g_);
          m.position.set(lerp(px, 0, g_), (1 - e(k)) * 90 + ly + 14 * g_ + bob + (g_ > 0.5 ? 1.2 * Math.sin(tp * 1.1) : 0), lerp(pz, 0, g_)); m.scale.set(esc, 1, esc * sq);
          S.alfa(m, k > 0 ? lerp(1, 0.22, any * (1 - g_)) : 0);
        });
      },
      caixa(t) { let any = 0; cards.forEach((_, i) => (any = Math.max(any, grow(i, t)))); const m = A.map((v, i) => lerp(v, B[i], any)); return new T.Box3(new T.Vector3(m[0], m[1], m[2]), new T.Vector3(m[3], m[4], m[5])); },
      ancoras() { return {}; },
    };
  };
})();
