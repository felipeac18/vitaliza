/* lacunas.js · Aula 0 (0.3). O espectador entende: "a empresa não consegue responder a quatro perguntas: por que o churn subiu (há
   três fatos, nenhum testado), por que cada um saiu (a loja esconde a saída e só manda dois avisos; o site tem tela e pesquisa),
   [a campanha, na cena do sorteio] e quem contatar (o CRM tem teto: só uma fatia passa)".
   Mapeamento: cadeado = pergunta sem resposta (aberto = a pergunta em exame) · linha no chão = 2026 (jan → set); pino = fato datado;
   "?" Sol = não testado; pino vazado = causa desconhecida · celular da loja × vidro fosco × app = a Vitaliza não vê a tela; envelope
   = aviso da loja (1 desligou, 2 expirou), faixa verde = o intervalo em que a pessoa ainda é assinante · janela de papel = a tela do
   site com a pesquisa · 1 ponto = 1 pagante; funil = canal com teto (boca ∝ √capacidade); pilha sob o funil = contatos do mês
   (1 ponto = 1 contato: teto do WhatsApp e do time de sucesso, pelas chaves). */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.lacunas = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, rgb = VTZ.rgb, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, ch = VTZ.ease.chegada;
    const d = ctx.dados.carteira, P = ctx.P.carteira, n = d.n;
    const L = [['um', 3], ['dois', 5], ['quatro', 4]], lst = []; L.forEach(([p, m]) => { for (let k = 1; k <= m; k++) lst.push([p + '.' + k, VTZ.durFala('lacunas', p, k, '0.3', 5200)]); });
    const passos = VTZ.mkPassos(lst), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ja = (t, id) => t >= pp[id].ini;
    const FT = (w, px) => w + ' ' + px + 'px Archivo, sans-serif', tx = (x, s, X, Y, px, c, w, al) => { x.font = FT(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const mat = (cor, e, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(e == null ? 0.14 : e), roughness: 0.45, transparent: true, opacity: op == null ? 1 : op });
    const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, cl(a)); };
    const chao = (w, h, px, f) => { const m = AV.tela(w, h, px, f); m.rotation.x = -Math.PI / 2; m.position.y = 0.3; g.add(m); return m; };
    // ---- 4 cadeados (chegam da cena anterior em fila na frente; depois vão para o fundo e o da vez abre)
    const cads = [0, 1, 2, 3].map((j) => { const c = AV.cadeado(j + 1); c.scale.setScalar(1.3); g.add(c); return c; });
    const ativo = (t) => (ja(t, 'quatro.3') ? -1 : ja(t, 'quatro.1') ? 3 : ja(t, 'dois.1') ? 1 : 0);
    // ---- lacuna 1: 2026 no chão (jan → set), 3 pinos de fatos datados, "?" e um pino vazado (outras causas)
    const XM = (m) => -102 + m * 26;
    const linha = chao(300, 40, 6, (x, W, H) => { const X = (m) => (XM(m) + 150) * 6; x.fillStyle = '#3A5370'; x.fillRect(X(0), 20, W - X(0), 10); 'jan fev mar abr mai jun jul ago set'.split(' ').forEach((s, m) => { x.fillStyle = '#A9B8C4'; x.fillRect(X(m) - 3, 6, 6, 38); tx(x, s, X(m + 0.5), 150, 86, '#EEF3F1', 700, 'center'); }); tx(x, '2026', X(0) - 20, 60, 86, '#1FD69B', 800, 'right'); });
    linha.position.set(0, 0.3, 17); linha.pinta('1');
    const FATOS = [2, 5, 7 + 9 / 31], pinos = FATOS.concat([0.9]).map((m, j) => { const p = S.pino(j < 3 ? C.texto : C.neutro); p.position.set(XM(m), 0, 0); g.add(p);
      const q = AV.sprite('?', '#FFD25E', 14); q.position.set(0, 34, 0); p.add(q); if (j === 3) p.traverse((o) => { if (o.material) { o.material.transparent = true; o.material.opacity = 0.35; o.material.__base = 0.35; } }); return { p, q }; });
    // ---- lacuna 2: celular da loja (interruptor), vidro fosco, o app do outro lado; envelopes no tempo; a tela do site
    const tela = (w, h, px, f) => { const m = AV.tela(w, h, px, f); g.add(m); return m; };
    const loja = new T.Group(); g.add(loja); loja.position.set(-72, 0, 0); const corpo = new T.Mesh(new T.BoxGeometry(44, 88, 3.4), mat(0x1a2836, 0.05)); corpo.position.y = 50; loja.add(corpo); loja.add(S.sombra(30));
    const tLoja = AV.tela(40, 82, 10, (x, W, H, k) => { const on = 1 - cl(+k / 100); rr(x, 0, 0, W, H, 36, '#F5F8F6'); tx(x, 'Ajustes', 34, 96, 62, '#0D1B2A', 800); x.fillStyle = '#C5CEC9'; x.fillRect(34, 120, W - 68, 3);
      tx(x, 'Assinatura', 34, 220, 54, '#4A5A68', 600); tx(x, 'Vitaliza', 34, 290, 64, '#0D1B2A', 800); tx(x, 'Premium', 34, 354, 64, '#0D1B2A', 800); x.fillStyle = '#C5CEC9'; x.fillRect(34, 400, W - 68, 3);
      tx(x, 'Renovação', 34, 490, 58, '#0D1B2A', 700); tx(x, 'automática', 34, 556, 58, '#0D1B2A', 700); const X0 = 34, Y0 = 600; rr(x, X0, Y0, 190, 104, 52, on > 0.5 ? '#00C389' : '#B5BFBA'); x.fillStyle = '#FFFFFF'; x.beginPath(); x.arc(X0 + 52 + 86 * on, Y0 + 52, 42, 0, 7); x.fill();
      if (+k > 0 && +k < 100) { x.fillStyle = 'rgba(13,27,42,0.25)'; x.beginPath(); x.arc(X0 + 52 + 86 * on, Y0 + 52, 70, 0, 7); x.fill(); } });
    tLoja.position.set(0, 50, 1.8); loja.add(tLoja);
    const vidro = new T.Mesh(new T.PlaneGeometry(56, 96), new T.MeshStandardMaterial({ color: 0xdfe8ee, transparent: true, opacity: 0.22, roughness: 0.2, depthWrite: false, side: T.DoubleSide })); vidro.rotation.y = 0.5; vidro.position.set(-20, 48, -6); g.add(vidro);
    const app = new T.Group(); g.add(app); app.position.set(34, 0, -14); const ca = new T.Mesh(new T.BoxGeometry(38, 76, 3.4), mat(0x1a2836, 0.05)); ca.position.y = 44; app.add(ca);
    const tApp = AV.tela(34, 70, 10, (x, W, H) => { rr(x, 0, 0, W, H, 34, '#0F2030'); x.strokeStyle = '#1FD69B'; x.lineWidth = 28; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(W * 0.22, H * 0.36); x.lineTo(W * 0.5, H * 0.5); x.lineTo(W * 0.78, H * 0.36); x.stroke(); tx(x, 'Vitaliza', W / 2, H * 0.66, 70, '#EEF3F1', 800, 'center'); });
    tApp.pinta('1'); tApp.position.set(0, 44, 1.8); app.add(tApp); app.add(S.sombra(26));
    const XE = [-58, 58], envs = [1, 2].map((k) => { const m = tela(28, 20, 10, (x, W, H) => { rr(x, 0, 0, W, H, 14, '#F5F8F6'); x.strokeStyle = '#C5CEC9'; x.lineWidth = 8; x.beginPath(); x.moveTo(10, 10); x.lineTo(W / 2, H * 0.55); x.lineTo(W - 10, 10); x.stroke(); tx(x, String(k), W / 2, H * 0.92, 110, k === 1 ? '#C43B15' : '#4A5A68', 800, 'center'); }); m.pinta('1'); return m; });
    const tempo = chao(220, 8, 6, (x, W, H) => { x.fillStyle = '#3A5370'; x.fillRect(0, 18, W, 10); x.beginPath(); x.moveTo(W, 23); x.lineTo(W - 40, 0); x.lineTo(W - 40, 46); x.fill(); }); tempo.position.set(0, 0.3, 44); tempo.pinta('1');
    const intervalo = S.faixa(1, 12, C.vital, 0.75); intervalo.position.set(XE[0], 0.4, 44); g.add(intervalo);
    const site = tela(76, 56, 10, (x, W, H) => { rr(x, 0, 0, W, H, 20, '#F5F8F6'); rr(x, 0, 0, W, 64, 20, '#DCE3DF'); ['#FF5A47', '#FFC83D', '#00C389'].forEach((c, j) => { x.fillStyle = c; x.beginPath(); x.arc(40 + j * 40, 32, 12, 0, 7); x.fill(); });
      tx(x, 'Cancelar assinatura', 40, 150, 58, '#0D1B2A', 800); tx(x, 'Por que você está saindo?', 40, 230, 46, '#4A5A68', 600); tx(x, '(opcional)', 40, 284, 40, '#8A939C', 600);
      [0, 1, 2].forEach((j) => { x.strokeStyle = '#8A939C'; x.lineWidth = 5; x.beginPath(); x.arc(56, 336 + j * 52, 16, 0, 7); x.stroke(); rr(x, 92, 326 + j * 52, 260 - j * 50, 20, 10, '#DCE3DF'); });
      rr(x, W - 330, H - 104, 290, 76, 14, '#C43B15'); tx(x, 'Cancelar', W - 185, H - 50, 46, '#FFFFFF', 800, 'center'); });
    site.pinta('1'); site.position.set(52, 50, -8); site.scale.setScalar(1.25);
    // ---- lacuna 4: pagantes (disco) e dois funis com teto; a pilha embaixo = contatos do mês (1 ponto = 1 contato)
    const tW = Math.round(VTZ.num('premissas.teto_whatsapp_mes.valor', 1500)), tC = Math.round(VTZ.num('premissas.teto_cs_mes.valor', 300));
    const FX = [30, 100], funis = [tW, tC].map((v, j) => { const r = 24 * Math.sqrt(v / tW), m = new T.Mesh(new T.CylinderGeometry(r, 2, 32, 32, 1, true), new T.MeshStandardMaterial({ color: 0xdfe8ee, transparent: true, opacity: 0.35, side: T.DoubleSide, depthWrite: false }));
      m.position.set(FX[j], 52, 0); g.add(m); const bico = new T.Mesh(new T.CylinderGeometry(2, 2, 10, 16, 1, true), m.material); bico.position.set(FX[j], 31, 0); g.add(bico); return [m, bico]; }).flat();
    const nomes = chao(140, 18, 6, (x, W, H) => [['WhatsApp', FX[0]], ['CS', FX[1]]].forEach(([s, X]) => tx(x, s, (X - 65 + 70) * 6, 80, 72, '#EEF3F1', 800, 'center'))); nomes.position.set(65, 0.3, 24); nomes.pinta('1');
    const qD = VTZ.Q(n), qF = VTZ.Q(n), GA = Math.PI * (3 - Math.sqrt(5)), ord = new Float32Array(n), ix = [...Array(n).keys()].sort((a, b) => VTZ.hash(a, 21) - VTZ.hash(b, 21)), cw = [0, 0];
    ix.forEach((i, k) => { const r = 0.56 * Math.sqrt(k + 0.5), a = k * GA, h = VTZ.hash(i, 22); qD.p(i, -72 + r * Math.cos(a), 1 + h * 3, r * Math.sin(a)).c(i, rgb(C.neutro)).t(i, 0.95, 0);
      const j = k < tW ? 0 : k < tW + tC ? 1 : -1; if (j < 0) { qF.p(i, qD.pos[i * 3], qD.pos[i * 3 + 1], qD.pos[i * 3 + 2]).c(i, rgb(C.apagado)).t(i, 0.9, 0); return; }
      const c = cw[j]++, ly = Math.floor(c / 100), rr2 = c % 100; qF.p(i, FX[j] - 7.2 + (rr2 % 10) * 1.6, 0.8 + ly * 1.6, -7.2 + Math.floor(rr2 / 10) * 1.6).c(i, rgb(C.texto)).t(i, 1.3, 0); ord[i] = (c / (j ? tC : tW)) * 0.7; });
    VTZ.noMundo(ctx, qD, qF);
    const perg = chao(250, 26, 6, (x, W, H) => [['por que', 'subiu?'], ['por que', 'saiu?'], ['a campanha', 'funcionou?'], ['quem', 'contatar?']].forEach(([a, b], j) => { tx(x, a, (-93 + j * 62 + 125) * 6, 64, 56, '#A9B8C4', 700, 'center'); tx(x, b, (-93 + j * 62 + 125) * 6, 132, 60, '#EEF3F1', 800, 'center'); })); perg.position.set(0, 0.3, 34); perg.pinta('1');
    const mesa = new T.Group(); g.add(mesa); mesa.position.set(0, 0, -150); const tampo = new T.Mesh(new T.BoxGeometry(220, 4, 44), mat(0x8a6a3a, 0.08)); tampo.position.y = 26; mesa.add(tampo);
    [[-100, -16], [100, -16], [-100, 16], [100, 16]].forEach(([x, z]) => { const p = new T.Mesh(new T.BoxGeometry(4, 26, 4), mat(0x6b512c, 0.05)); p.position.set(x, 13, z); mesa.add(p); });
    // ---- câmera e caixas
    const c0 = { alvo: [0, 0, 0], elev: 26, azim: -4, dist: 400, fov: 30 }, cF = { ...c0, elev: 10 };
    const set = (id, bx, cam) => { pp[id].bx = bx; pp[id].cam = cam || c0; };
    set('um.1', (t) => { const k = V(cl((t - pp['um.1'].ini) / pp['um.1'].dur * 2 - 0.8)); return [-60, 0, -20, 60, 60, 40].map((v, q) => lerp(v, [-150, 0, -10, 125, 40, 36][q], k)); }, { ...c0, elev: 30 }); set('um.2', [-140, 0, -10, 125, 40, 36], { ...c0, elev: 38 }); set('um.3', [-140, 0, -10, 125, 40, 36], { ...c0, elev: 38 });
    set('dois.1', [-100, 0, -14, 60, 100, 6], cF); set('dois.2', [-100, 0, -14, 60, 100, 6], cF); set('dois.3', [-100, 0, -14, 100, 100, 52], { ...c0, elev: 18 }); set('dois.4', [-90, 0, 20, 90, 30, 52], { ...c0, elev: 30 });
    set('dois.5', [-100, 0, -14, 104, 92, 52], { ...c0, elev: 14 }); set('quatro.1', [-142, 0, -70, 126, 68, 50], { ...c0, elev: 20 }); set('quatro.2', [-142, 0, -70, 126, 68, 50], { ...c0, elev: 20 });
    set('quatro.3', [-122, 0, -10, 122, 34, 50], { ...c0, elev: 26 }); set('quatro.4', [-120, 0, -175, 120, 40, 40], { ...c0, elev: 40 });
    return {
      id: 'lacunas', prova: 'A empresa não consegue responder a quatro perguntas.', passos,
      cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({}),
      seek(t) {
        const tp = ctx.mundo.tempo.value / 1000, at = ativo(t);
        // cadeados: entram em fila na frente; vão para o fundo; o da vez sobe e abre; no fim voltam à frente, alinhados
        const kv = V(cl(u(t, 'um.1', 'linear') * 1.6)), kf = V(cl(u(t, 'quatro.3') * 1.4));
        const ini = { 0: 'um.1', 1: 'dois.1', 3: 'quatro.1' }, ka = at >= 0 ? cl((t - pp[ini[at]].ini) / 2600) : 0;
        cads.forEach((c, j) => { const frente = [-78 + j * 52, 0, 86], fim = [-93 + j * 62, 0, 10];
          if (ja(t, 'quatro.3')) { const p = frente.map((v, q) => lerp(v, fim[q], kf)); c.position.set(p[0], 0, p[2]); c.scale.setScalar(1.6); c.abre(0); c.mat.emissive.setHex(0x0e141a); vis(c, ch(cl(kf * 2)) * (1 - 0.3 * u(t, 'quatro.4'))); return; }
          if (j !== at) { if (at === 0 && j > 0 && kv < 1) { c.position.set(frente[0], 0, frente[2]); c.scale.setScalar(1.3); c.abre(0); vis(c, 1 - cl(kv * 2.5)); } else vis(c, 0); return; }
          const pos = at === 0 ? frente.map((v, q) => lerp(v, [0, 0, 10][q], kv)) : [0, 0, 10]; c.position.set(pos[0], 8 * ch(ka), pos[2]); c.scale.setScalar(1.3 + 0.9 * ch(cl(ka * 2))); c.abre(ch(cl(ka * 2.2 - 0.5)));
          c.mat.emissive.setHex(0x2a3a48); vis(c, at === 0 && kv < 1 ? 1 : 1 - cl((ka - 0.6) / 0.4)); });
        // lacuna 1
        const l1 = t < pp['dois.1'].ini ? 1 - cl((t - pp['um.3'].fim + 600) / 600) : 0; vis(linha, l1 * ch(cl(u(t, 'um.1', 'linear') * 2 - 0.6)));
        pinos.forEach((o, j) => { const k = j < 3 ? ch(cl(u(t, 'um.2', 'linear') * 3.2 - j * 0.85)) : ch(cl(u(t, 'um.3', 'linear') * 3 - 1.2)); o.p.position.y = (1 - k) * 40; vis(o.p, k * l1);
          const kq = j < 3 ? cl(u(t, 'um.3', 'linear') * 4 - j * 0.6) : k; o.q.material.opacity = kq * (0.65 + 0.35 * Math.sin(tp * 4 + j)); o.q.visible = kq > 0.01 && l1 > 0.01; });
        // lacuna 2
        const l2 = ja(t, 'dois.1') && t < pp['quatro.1'].ini ? 1 : 0, sw = u(t, 'dois.2', 'linear'), k5 = V(u(t, 'dois.5'));
        vis(loja, l2 * ch(cl(u(t, 'dois.1', 'linear') * 2))); loja.rotation.y = 0.08 * Math.sin(tp * 0.6); tLoja.pinta(String(Math.round(cl((sw - 0.35) / 0.3) * 100)));
        vis(vidro, l2 * cl(sw * 3 - 0.6) * (1 - k5)); vis(app, l2 * cl(sw * 3 - 0.9) * (1 - k5));
        envs.forEach((m, j) => { const k = V(cl(u(t, 'dois.3', 'linear') * 2.4 - j * 1.25)), x0 = -72, y0 = 70; m.position.set(lerp(x0, XE[j], k), lerp(y0, 12, k) + 10 * Math.sin(Math.PI * k), lerp(0, 44, k)); m.rotation.set(-0.35 * k, 0, 0.3 * (1 - k)); vis(m, l2 * (ja(t, 'dois.3') ? cl(k * 4) : 0)); });
        vis(tempo, l2 * (ja(t, 'dois.3') ? cl(u(t, 'dois.3') * 4) : 0)); const ki = V(u(t, 'dois.4')); intervalo.scale.x = Math.max(0.01, (XE[1] - XE[0]) * ki); intervalo.position.x = XE[0] + (XE[1] - XE[0]) * ki / 2; vis(intervalo, l2 * (ki > 0 ? 0.8 + 0.2 * Math.sin(tp * 3) : 0));
        vis(site, l2 * k5); site.position.y = 50 + (1 - k5) * 20; site.rotation.y = -0.18;
        // lacuna 4
        const l4 = ja(t, 'quatro.1') ? 1 : 0, k4 = u(t, 'quatro.2', 'linear'); funis.forEach((m) => vis(m, l4 * ch(cl(u(t, 'quatro.1', 'linear') * 2 - 0.4)) * (1 - 0.7 * u(t, 'quatro.3'))));
        vis(nomes, l4 * cl(u(t, 'quatro.1', 'linear') * 2 - 0.6) * (1 - u(t, 'quatro.3'))); vis(perg, cl(u(t, 'quatro.3', 'linear') * 2 - 0.5)); vis(mesa, u(t, 'quatro.4'));
        P.alfa(1); P.u.uSpread.value = 0.6; P.u.uAditivo.value = 0;
        if (!l4) P.esconder(); else if (t < pp['quatro.2'].ini) { P.ordem(P.ordemPadrao); P.parado(qD); P.alfa(ch(cl(u(t, 'quatro.1', 'linear') * 2))); }
        else { P.ordem(ord); P.par(qD, qF, cl(k4 * 1.15), cl(k4 * 1.15), 70); P.alfa(1 - 0.85 * u(t, 'quatro.3')); }
      },
    };
  };
})();
