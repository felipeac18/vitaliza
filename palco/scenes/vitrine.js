/* vitrine.js · Aula 0 (0.1). O espectador entende: "a Vitaliza é um app de treino por assinatura; das 64.948 contas, só 14.753 pagam;
   a base cresceu devagar até 2023 e disparou; dois planos com ritmos de cobrança diferentes; quatro canais de pagamento, e cada canal
   leva uma fatia diferente do preço".
   Mapeamento: celular = o produto; 3 cartões = as 3 partes (GPS, vídeo, rede social); 10 relógios = 10 contas, aceso = relógio ligado ·
   nuvem apagada = as contas que não pagam e núcleo aceso = os pagantes (1 ponto = 1 conta, mesma densidade: área = quantidade) ·
   coluna de pontos = pagantes numa data (altura = quantidade; x = tempo) · etiqueta de papel = preço; o verso = o reajuste ·
   2 discos = mensal e anual (área = pessoas); clarão Sol = uma cobrança (mensal todo mês, anual uma vez) · 4 raias com largura =
   % do canal (as mesmas pessoas) · barra Sol = o preço; a fatia que voa = a taxa do canal; a fatia cinza = custo de servir. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.vitrine = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, rgb = VTZ.rgb, E = VTZ.EST, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, ch = VTZ.ease.chegada;
    const d = ctx.dados.carteira, P = ctx.P.carteira, n = d.n;
    const L = [['produto.1', 4200], ['produto.2', 5200], ['produto.3', 5000], ['freemium.1', 5200], ['freemium.2', 7000], ['freemium.3', 5200], ['crescimento', 9000],
      ['planos.1', 6000], ['planos.2', 6400], ['planos_ritmo', 6400], ['canais', 8400], ['receita.1', 7400], ['receita.2', 7400], ['receita.3', 7000], ['receita.4', 4200]];
    const passos = VTZ.mkPassos(L.map(([id, def]) => { const m = id.match(/^(.*)\.(\d+)$/); return [id, m ? VTZ.durFala('vitrine', m[1], +m[2], '0.1', def) : VTZ.durFala('vitrine', id, 1, '0.1', def)]; }));
    const pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ja = (t, id) => t >= pp[id].ini;
    const N = { tot: VTZ.num('qualidade.inventario.0.linhas', 64948), rel: VTZ.num('ext.enun.relogio_em_10', 4), b20: VTZ.num('ext.enun.base_fim_2020', 400), b23: VTZ.num('ext.enun.base_fim_2023', 4500),
      b25: VTZ.num('base.reconciliacao.0.ativos', 8540), b26a: VTZ.num('base.reconciliacao.1.ativos', 14237), b26: VTZ.num('base.ativos_30_09', 14753),
      pm: VTZ.num('premissas.preco_mensal.valor', 39.9), pa: VTZ.num('premissas.preco_anual.valor', 299.9), pam: VTZ.num('ext.enun.anual_por_mes', 24.99), desc: VTZ.num('ext.enun.desconto_anual', 0.37), pold: VTZ.num('ext.enun.preco_mensal_ate_fev26', 34.9),
      cAS: VTZ.num('base.canal_pct.app_store', 0.366), cGP: VTZ.num('base.canal_pct.google_play', 0.336), cWC: VTZ.num('base.canal_pct.web_cartao', 0.203), cPX: VTZ.num('base.canal_pct.web_pix', 0.095),
      tL: VTZ.num('premissas.taxa_canal_app_store.valor', 0.15), tC: VTZ.num('premissas.taxa_canal_web_cartao.valor', 0.035), tP: VTZ.num('premissas.taxa_canal_web_pix.valor', 0.0099), serv: VTZ.num('premissas.custo_servir_mes.valor', 4.2) };
    const brl = (v) => 'R$ ' + VTZ.fmtNum(v, { dec: 2 }), FT = (w, px, it) => (it ? 'italic ' : '') + w + ' ' + px + 'px Archivo, sans-serif';
    const tx = (x, s, X, Y, px, c, w, al, it) => { x.font = FT(w || 800, px, it); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const mat = (cor, em2, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(em2 == null ? 0.14 : em2), roughness: 0.45, transparent: true, opacity: op == null ? 1 : op });
    const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, cl(a)); };
    // ---- celular (o produto): corpo escuro + tela com a marca (rota em V: pino coral → anel)
    const FX = -78, fone = new T.Group(); fone.position.set(FX, 0, 0); g.add(fone);
    const corpo = new T.Mesh(new T.BoxGeometry(38, 76, 3.4), mat(0x1a2836, 0.05)); corpo.position.y = 44; fone.add(corpo); fone.add(S.sombra(26));
    const tela = AV.tela(34, 70, 12, (x, W, H, k) => { const a = +k / 100; const gr = x.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#13283A'); gr.addColorStop(1, '#07111C'); rr(x, 0, 0, W, H, 40, gr);
      x.globalAlpha = a; x.strokeStyle = '#1FD69B'; x.lineWidth = 34; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(W * 0.2, H * 0.3); x.lineTo(W * 0.5, H * 0.48); x.lineTo(W * 0.8, H * 0.3); x.stroke();
      x.fillStyle = '#FF7563'; x.beginPath(); x.arc(W * 0.2, H * 0.3, 30, 0, 7); x.fill(); x.strokeStyle = '#EEF3F1'; x.lineWidth = 14; x.beginPath(); x.arc(W * 0.8, H * 0.3, 26, 0, 7); x.stroke();
      tx(x, 'Vitaliza', W / 2, H * 0.66, 92, '#EEF3F1', 800, 'center', true); x.globalAlpha = 1; });
    tela.position.set(0, 44, 1.8); fone.add(tela);
    // ---- 3 cartões (pictogramas, sem texto): mapa com rota, vídeo guiado, feed
    const PIC = [(x, W, H) => { x.strokeStyle = '#DCE3DF'; x.lineWidth = 10; for (let i = 1; i < 6; i++) { x.beginPath(); x.moveTo(0, i * H / 6 + 20); x.lineTo(W, i * H / 6 - 30); x.stroke(); x.beginPath(); x.moveTo(i * W / 6, 0); x.lineTo(i * W / 6 + 30, H); x.stroke(); }
        x.strokeStyle = '#00C389'; x.lineWidth = 22; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(70, H - 90); x.bezierCurveTo(60, 200, 300, 330, 230, 140); x.lineTo(W - 70, 90); x.stroke();
        x.fillStyle = '#FF5A47'; x.beginPath(); x.arc(70, H - 90, 26, 0, 7); x.fill(); x.strokeStyle = '#0D1B2A'; x.lineWidth = 12; x.beginPath(); x.arc(W - 70, 90, 22, 0, 7); x.stroke(); },
      (x, W, H) => { rr(x, 30, 40, W - 60, H - 150, 22, '#0D1B2A'); x.fillStyle = '#EEF3F1'; x.beginPath(); x.arc(W / 2, H / 2 - 50, 62, 0, 7); x.fill(); x.fillStyle = '#0D1B2A'; x.beginPath(); x.moveTo(W / 2 - 18, H / 2 - 84); x.lineTo(W / 2 + 34, H / 2 - 50); x.lineTo(W / 2 - 18, H / 2 - 16); x.fill();
        rr(x, 30, H - 80, W - 60, 18, 9, '#DCE3DF'); rr(x, 30, H - 80, (W - 60) * 0.42, 18, 9, '#00C389'); },
      (x, W, H) => { for (let r = 0; r < 3; r++) { const y = 70 + r * 130; x.fillStyle = ['#3A5BD9', '#00C389', '#FFC83D'][r]; x.beginPath(); x.arc(70, y + 30, 36, 0, 7); x.fill(); rr(x, 130, y + 4, W - 190, 20, 10, '#C5CEC9'); rr(x, 130, y + 40, (W - 190) * 0.6, 20, 10, '#DCE3DF');
        x.fillStyle = '#FF5A47'; x.beginPath(); const hx = W - 60, hy = y + 74; x.moveTo(hx, hy + 14); x.bezierCurveTo(hx - 34, hy - 10, hx - 14, hy - 34, hx, hy - 14); x.bezierCurveTo(hx + 14, hy - 34, hx + 34, hy - 10, hx, hy + 14); x.fill(); } }];
    const cartoes = PIC.map((f, j) => { const m = AV.tela(34, 44, 10, (x, W, H) => { rr(x, 0, 0, W, H, 26, '#F5F8F6'); f(x, W, H); x.strokeStyle = '#0D1B2A'; x.lineWidth = 6; x.beginPath(); x.moveTo(26, 3); x.lineTo(W - 26, 3); x.stroke(); }); m.pinta('0'); g.add(m); return m; });
    const POSC = [[-14, 50, 6, 0.18], [30, 56, 10, 0], [74, 50, 6, -0.18]];
    // ---- 10 relógios (1 relógio = 1 em 10 contas; aceso = relógio ligado)
    const relogios = [...Array(10).keys()].map((j) => { const r = new T.Group(); r.position.set(-100 + j * 22, 0, 46); g.add(r); const aceso = j < Math.round(N.rel);
      const pul = new T.Mesh(new T.BoxGeometry(6, 26, 1.2), mat(0x24364a, 0.05)); pul.position.y = 13; r.add(pul);
      const cx = new T.Mesh(new T.CylinderGeometry(7, 7, 2.6, 32), mat(aceso ? 0x13212f : 0x1a2836, 0.05)); cx.rotation.x = Math.PI / 2; cx.position.set(0, 13, 1.4); r.add(cx);
      const anel = new T.Mesh(new T.TorusGeometry(4.6, 0.9, 10, 40), mat(C.vital, 0.9)); anel.position.set(0, 13, 2.9); r.add(anel); r.add(S.sombra(7)); return { r, anel, aceso }; });
    // ---- pontos: contas que não pagam (pelotão próprio, local) + pagantes (carteira)
    const nF = Math.max(0, Math.round(N.tot) - n), F = AV.pelotao(ctx, nF), SP = 1.25, GA = Math.PI * (3 - Math.sqrt(5));
    const disco = (k, cx, cz) => { const r = SP * 0.56 * Math.sqrt(k + 0.5), a = k * GA; return [cx + r * Math.cos(a), cz + r * Math.sin(a)]; };
    const scr = [FX, 44, 2], cApag = [0.36, 0.43, 0.5], cBril = [0.9, 0.94, 0.95];
    const qF0 = VTZ.Q(nF), qFd = VTZ.Q(nF), qFc = VTZ.Q(nF);
    for (let j = 0; j < nF; j++) { const h = VTZ.hash(j, 5), [x, z] = disco(n + j, 0, 0); qF0.p(j, scr[0] + (h - 0.5) * 20, scr[1] + (VTZ.hash(j, 6) - 0.5) * 50, scr[2]).c(j, cApag).t(j, 0.8, 0); qFd.p(j, x, 0.8 + h * 4, z).c(j, cApag).t(j, 0.8, 0); }
    // colunas: pagantes em cada data (x = meses desde dez/2020; 16×16 por camada)
    const COLS = [['2020', N.b20, 0], ['2023', N.b23, 36], ['jan/25', N.b25, 49], ['abr/26', N.b26a, 64], ['set/26', N.b26, 70]], XM = (m) => -140 + m * 4;
    const col = (q, i, k, ci) => { const ly = Math.floor(k / 256), r = k % 256; q.p(i, XM(COLS[ci][2]) - 9.75 + (r % 16) * 1.3, 0.7 + ly * 1.3, -9.75 + Math.floor(r / 16) * 1.3); };
    const ordF = new Float32Array(nF); let base = 0; for (let j = 0; j < nF; j++) qFc.p(j, qFd.pos[j * 3], 0, qFd.pos[j * 3 + 2]).c(j, rgb(C.neutro)).t(j, 0, 0);
    for (let ci = 0; ci < 4; ci++) { const m = Math.round(COLS[ci][1]); for (let k = 0; k < m && base + k < nF; k++) { col(qFc, base + k, k, ci); qFc.t(base + k, 0.95, 0); ordF[base + k] = ci * 0.17 + (k / m) * 0.12; } base += m; }
    // pagantes: celular → núcleo → (núcleo aceso) → coluna → planos → raias
    const qP0 = VTZ.Q(n), qPd = VTZ.Q(n), qPb = VTZ.Q(n), qPc = VTZ.Q(n), qR = VTZ.Q(n), qRm = VTZ.Q(n), qRa = VTZ.Q(n), qK = VTZ.Q(n), qKe = VTZ.Q(n), qKs = VTZ.Q(n);
    const rk = [...Array(n).keys()].sort((a, b) => VTZ.hash(a, 11) - VTZ.hash(b, 11)), can = new Uint8Array(n), cut = [N.cAS, N.cAS + N.cGP, N.cAS + N.cGP + N.cWC];
    rk.forEach((i, k) => { const f = k / n; can[i] = f < cut[0] ? 0 : f < cut[1] ? 1 : f < cut[2] ? 2 : 3; });
    const LW = [N.cAS, N.cGP, N.cWC, N.cPX].map((p) => p * 236), LX = []; { let x = -128; LW.forEach((w, j) => { LX.push(x); x += w + (j === 1 ? 18 : 5); }); }
    const cnt = [0, 0, 0, 0], km = [0, 0], ordP = new Float32Array(n), ordK = new Float32Array(n);
    for (let k = 0; k < n; k++) { const i = rk[k], h = VTZ.hash(i, 7), [x, z] = disco(k, 0, 0);
      qP0.p(i, scr[0] + (h - 0.5) * 20, scr[1] + (VTZ.hash(i, 8) - 0.5) * 50, scr[2]).c(i, rgb(C.neutro)).t(i, 0.95, 0); qPd.p(i, x, 1.6 + h * 4, z).c(i, rgb(C.neutro)).t(i, 0.95, 0);
      qPb.p(i, x, 1.6 + h * 4, z).c(i, cBril).t(i, 1.15, 0); qPc.c(i, rgb(C.neutro)).t(i, 0.95, 0); col(qPc, i, k, 4); ordP[i] = (Math.floor(k / 256) / 58) * 0.5;
      const pl = d.plano[i], [rx, rz] = disco(km[pl]++, pl === 0 ? -72 : 72, 0); for (const q of [qR, qRm, qRa]) q.p(i, rx, 1.6 + h * 3, rz).c(i, rgb(C.neutro)).t(i, 0.95, 0);
      (pl === 0 ? qRm : qRa).c(i, rgb(C.sol)).t(i, 1.25, 0);
      const c = can[i], w = LW[c], kk = cnt[c]++, cols = Math.max(1, Math.floor(w / SP)); for (const q of [qK, qKe, qKs]) q.p(i, LX[c] + (kk % cols) * SP + 0.6, 0.8, 48 - Math.floor(kk / cols) * SP).c(i, rgb(C.neutro)).t(i, 0.95, 0);
      ordK[i] = (Math.floor(kk / cols) * SP) / 100 * 0.8; if (c < 2) qKe.c(i, rgb(C.apagado).map((v) => v * 0.8)); if (c < 2) qKs.c(i, rgb(C.apagado).map((v) => v * 0.8)); }
    let i0 = 0, best = 1e9; for (let i = 0; i < n; i++) { const s = Math.abs(qPb.pos[i * 3]) + Math.abs(qPb.pos[i * 3 + 2] - 80); if (s < best) { best = s; i0 = i; } }
    const qUm = qPd.copia(); qUm.c(i0, [1, 1, 1]).t(i0, 4.2, 0);
    const soltos = []; for (let i = 0; i < n && soltos.length < 60; i++) if (Math.abs(qPd.pos[i * 3 + 2]) > 0 && Math.hypot(qPd.pos[i * 3], qPd.pos[i * 3 + 2]) > 83) soltos.push(i);
    const qSol = qPd.copia(); soltos.forEach((i, j) => { const x = qPd.pos[i * 3], z = qPd.pos[i * 3 + 2], r = Math.hypot(x, z); qSol.p(i, x * (1 + 0.25 + 0.15 * VTZ.hash(j, 3)), 2, z * (1 + 0.25 + 0.15 * VTZ.hash(j, 4))).c(i, rgb(C.pulso)).t(i, 1.3, 0); void r; });
    VTZ.noMundo(ctx, qP0, qPd, qPb, qPc, qR, qRm, qRa, qK, qKe, qKs, qUm, qSol);
    // ---- chão escrito: datas das colunas; meses do ritmo; loja × site
    const chao = (w, h, px, f) => { const m = AV.tela(w, h, px, f); m.rotation.x = -Math.PI / 2; m.position.y = 0.3; g.add(m); return m; };
    const datas = chao(380, 26, 6, (x, W, H) => COLS.forEach(([s, , m]) => s !== 'abr/26' && tx(x, s, (XM(m) + 190) * 6, 110, 92, '#EEF3F1', 800, 'center'))); datas.position.z = 28; datas.pinta('1');
    const meses = chao(260, 30, 6, (x, W, H, k) => { 'JFMAMJJASOND'.split('').forEach((s, j) => { const on = j === +k, X = 40 + j * 122; rr(x, X, 14, 112, 150, 20, on ? '#FFD25E' : '#13212F'); tx(x, s, X + 56, 124, 96, on ? '#0D1B2A' : '#A9B8C4', 800, 'center'); }); }); meses.position.z = 96; const dl = chao(260, 22, 6, (x, W, H) => [['mensal', -72], ['anual', 72]].forEach(([s, X]) => tx(x, s, (X + 130) * 6, 100, 96, '#EEF3F1', 800, 'center'))); dl.position.z = -86; dl.pinta('1');
    const portas = chao(260, 20, 6, (x, W, H) => { const xs = (a, b) => [(a + 130) * 6, (b + 130) * 6]; [[...xs(LX[0], LX[1] + LW[1]), 'loja'], [...xs(LX[2], LX[3] + LW[3]), 'site']].forEach(([a, b, s]) => { x.fillStyle = '#24364A'; x.fillRect(a, 10, b - a, 6); tx(x, s, (a + b) / 2, 104, 88, '#EEF3F1', 800, 'center'); }); });
    portas.position.z = 62; portas.pinta('1');
    const faixas = LW.map((w, j) => { const m = S.faixa(w + 3, 102, j < 2 ? 0x24364a : 0x2b4a63, 0.5); m.position.set(LX[j] + w / 2, 0.08, 0); g.add(m); return m; });
    // ---- etiquetas de papel (preço) com barbante; o verso do mensal = o reajuste
    const etiqueta = (frente, verso) => { const gr = new T.Group(); g.add(gr); const fio = new T.Mesh(new T.CylinderGeometry(0.25, 0.25, 40, 6), mat(0xa9b8c4, 0.2)); fio.position.y = 36; gr.add(fio);
      const a = AV.tela(64, 44, 10, frente); a.pinta('1'); a.position.y = 0; gr.add(a); let b = null; if (verso) { b = AV.tela(64, 44, 10, verso); b.pinta('1'); b.rotation.y = Math.PI; b.position.z = -0.2; gr.add(b); a.material.side = b.material.side = T.FrontSide; } return { gr, a, b }; };
    const papel = (x, W, H, olho, preco, nota, mt) => { rr(x, 0, 0, W, H, 18, '#F5F8F6'); x.fillStyle = '#0D1B2A'; x.fillRect(30, 26, W - 60, 5); x.fillStyle = '#C5CEC9'; x.beginPath(); x.arc(W / 2, 64, 13, 0, 7); x.fill();
      tx(x, olho, 34, 124, 54, '#4A5A68', 700); tx(x, preco, 34, 250, 112, '#0D1B2A', 800); if (nota) { x.font = FT(700, 54); const w = x.measureText(nota).width; if (mt) rr(x, 28, 294, w + 18, 72, 8, '#FFC83D'); tx(x, nota, 37, 348, 54, '#0D1B2A', 700); } };
    const tM = etiqueta((x, W, H) => papel(x, W, H, 'MENSAL', brl(N.pm), 'por mês'), (x, W, H) => { papel(x, W, H, 'DESDE 01/03/2026', brl(N.pm), null); tx(x, brl(N.pold), 34, 340, 62, '#C43B15', 700); x.strokeStyle = '#C43B15'; x.lineWidth = 8; x.beginPath(); x.moveTo(30, 322); x.lineTo(34 + x.measureText(brl(N.pold)).width + 6, 312); x.stroke(); });
    const tA = etiqueta((x, W, H) => papel(x, W, H, 'ANUAL', brl(N.pa), brl(N.pam) + '/mês · −' + VTZ.fmtNum(N.desc * 100, { dec: 0 }) + '%', true));
    const pinoM = S.pino(C.pulso); pinoM.scale.setScalar(0.7); tM.gr.add(pinoM); pinoM.position.set(-25, 16, -3);
    // ---- barras do preço por canal (1 u = R$ 0,62): taxa do canal no topo, custo de servir embaixo dela, margem na base
    const K = 1.9, TX = [N.tL, N.tL, N.tC, N.tP], barras = LW.map((w, j) => { const bw = Math.min(34, w * 0.8), x0 = LX[j] + w / 2, hT = N.pm * TX[j] * K, hS = N.serv * K, hM = N.pm * K - hT - hS;
      const mk = (h, cor) => { const m = new T.Mesh(new T.BoxGeometry(bw, h, 10).translate(0, h / 2, 0), mat(cor, 0.18)); m.position.set(x0, 0, -62); g.add(m); return m; };
      const o = { m: mk(hM, C.sol), s: mk(hS, C.neutro), t: mk(Math.max(0.35, hT), C.sol), hM, hS, hT, x0, sb: S.sombra(bw * 0.8) }; o.sb.position.set(x0, 0.06, -62); g.add(o.sb); return o; });
    // ---- câmera e caixas
    const c0 = { alvo: [0, 0, 0], elev: 34, azim: -4, dist: 400, fov: 30 }, cF = { alvo: [0, 0, 0], elev: 10, azim: -4, dist: 400, fov: 30 };
    const set = (id, bx, cam) => { pp[id].bx = bx; pp[id].cam = cam || c0; };
    set('produto.1', [FX - 24, 2, -6, FX + 24, 86, 6], cF); set('produto.2', [FX - 24, 2, -6, 96, 86, 14], cF); set('produto.3', [-112, 0, -6, 112, 86, 54], { ...cF, elev: 14 });
    set('freemium.1', [-168, 0, -168, 168, 10, 168]); set('freemium.2', [-168, 0, -168, 168, 10, 168]); set('freemium.3', (t) => { const x = qPb.pos[i0 * 3] - ctx.origem.x, z = qPb.pos[i0 * 3 + 2] - ctx.origem.z, k = V(cl((t - pp['freemium.3'].ini) / 1800)); return [-180, 0, -180, 180, 10, 180].map((v, q) => lerp(v, [x - 40, 0, z - 50, x + 40, 8, z + 10][q], k)); }, { ...c0, elev: 22 });
    set('crescimento', [-150, 0, -12, 150, 70, 34], { ...c0, elev: 14 }); set('planos.1', [-100, 20, -50, 100, 108, 40], { ...c0, elev: 12 }); set('planos.2', [-100, 44, -10, -20, 104, 10], { ...c0, elev: 8, azim: -10 });
    set('planos_ritmo', [-140, 0, -90, 140, 20, 104], { ...c0, elev: 30 }); set('canais', [-130, 0, -52, 130, 8, 72], { ...c0, elev: 40 });
    ['receita.1', 'receita.2', 'receita.3'].forEach((id) => set(id, [-130, 0, -68, 130, 76, 56], { ...c0, elev: 22 })); set('receita.4', [-140, 0, -140, 140, 10, 140], { ...c0, elev: 34 });
    return {
      id: 'vitrine', prova: 'A base paga é uma fração das contas, paga por canais que levam fatias diferentes do preço.', passos,
      cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({}),
      seek(t) {
        const tp = ctx.mundo.tempo.value / 1000;
        // celular, cartões e relógios (produto); somem quando as contas saem do celular
        const kF1 = u(t, 'freemium.1'), prodA = t < pp['freemium.1'].ini ? ch(cl(u(t, 'produto.1', 'linear') * 2.5)) : 1 - cl(kF1 * 2.2);
        vis(fone, prodA); fone.position.y = (t < pp['produto.2'].ini ? (1 - ch(cl(u(t, 'produto.1', 'linear') * 2))) * -30 : 0) + kF1 * 40; fone.rotation.y = 0.12 * Math.sin(tp * 0.5);
        tela.pinta(String(Math.round(cl(u(t, 'produto.1', 'linear') * 1.6 - 0.4) * 100)));
        cartoes.forEach((m, j) => { const k = V(cl(u(t, 'produto.2', 'linear') * 1.5 - j * 0.22)), [x, y, z, r] = POSC[j]; m.position.set(lerp(FX, x, k), lerp(44, y, k) + Math.sin(tp * 0.8 + j) * 0.8, lerp(2, z, k)); m.rotation.y = r * k; m.scale.setScalar(lerp(0.3, 1, k)); vis(m, t >= pp['produto.2'].ini ? cl(k * 3) * prodA : 0); });
        relogios.forEach((o, j) => { const k = ch(cl(u(t, 'produto.3', 'linear') * 2.2 - j * 0.08)), on = o.aceso ? cl(u(t, 'produto.3', 'linear') * 3 - 1.6 - j * 0.12) : 0; vis(o.r, (t >= pp['produto.3'].ini ? k : 0) * prodA); o.r.position.y = (1 - k) * -14; vis(o.anel, on * prodA * k); o.anel.rotation.z = tp * 0.6; });
        // pontos
        F.sync(P); F.alfa(0); P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0; P.ordem(P.ordemPadrao); F.u.uSpread.value = 0.5; F.u.uRespiro.value = 0.6;
        if (t < pp['freemium.1'].ini) P.esconder();
        else if (em('freemium.1', t)) { const k = cl(kF1 * 1.15); F.ordem(new Float32Array(nF)); F.par(qF0, qFd, k, 1, 30); F.alfa(cl(kF1 * 4)); P.par(qP0, qPd, k, 1, 30); }
        else if (em('freemium.2', t)) { const k = u(t, 'freemium.2'); F.parado(qFd); F.alfa(1 - 0.55 * k); P.par(qPd, qPb, k, k, 0); }
        else if (em('freemium.3', t)) { const k = u(t, 'freemium.3'); F.parado(qFd); F.alfa(0.45); P.par(qPb, qUm, 1, cl(k * 1.6 - 0.5), 0); }
        else if (em('crescimento', t)) { const k = u(t, 'crescimento', 'linear'), kc = cl(k / 0.72), kv = V(cl((k - 0.74) / 0.26)); F.ordem(ordF); F.u.uSpread.value = 0.55; F.par(qFd, qFc, kc, cl(kc * 3), 0); F.alfa(lerp(0.45, 1, cl(kc * 4)) * (1 - kv));
          P.ordem(ordP); if (k < 0.74) P.par(qPb, qPc, cl(kc * 1.2 - 0.2), cl(kc * 3), 0); else { P.ordem(P.ordemPadrao); P.par(qPc, qPd, kv, kv, 20); } }
        else if (t < pp['planos_ritmo'].ini) { P.parado(qPd); P.alfa(0.55); }
        else if (em('planos_ritmo', t)) { const k = u(t, 'planos_ritmo', 'linear'), km2 = V(cl(k / 0.28)), mm = cl((k - 0.3) / 0.68) * 12, mi = Math.min(11, Math.floor(mm)), fr = mm - mi, pul = k > 0.3 ? Math.exp(-fr * 6) : 0;
          if (k < 0.3) P.par(qPd, qR, km2, km2, 0); else if (mi === 11 && fr > 0.2) P.par(qR, qRa, 1, Math.exp(-(fr - 0.2) * 5), 0); else P.par(qR, qRm, 1, pul, 0); meses.pinta(k > 0.3 ? String(mi) : '-1'); }
        else if (em('canais', t)) { const k = u(t, 'canais', 'linear'); P.ordem(ordK); P.u.uSpread.value = 0.55; P.par(qR, qK, cl(k * 1.15), cl(k * 1.15), 14); }
        else if (t < pp['receita.3'].ini) P.parado(qK);
        else if (em('receita.3', t)) P.par(qK, qKe, 1, u(t, 'receita.3'), 0);
        else { const k = u(t, 'receita.4'); P.ordem(P.ordemPadrao); P.u.uSpread.value = 0.4; if (k < 0.6) P.par(qKe, qPd, V(k / 0.6), V(k / 0.6), 16); else { P.u.uSpread.value = 0; P.par(qPd, qSol, (k - 0.6) / 0.4, (k - 0.6) / 0.4, 0); } }
        // chão escrito e faixas
        vis(datas, em('crescimento', t) ? cl(u(t, 'crescimento') * 4) * (1 - cl((u(t, 'crescimento', 'linear') - 0.8) * 5)) : 0); vis(meses, em('planos_ritmo', t) ? cl((u(t, 'planos_ritmo', 'linear') - 0.25) * 6) : 0); vis(dl, em('planos_ritmo', t) ? cl((u(t, 'planos_ritmo', 'linear') - 0.2) * 6) : 0);
        const fx = ja(t, 'canais') && t < pp['receita.4'].ini ? cl(u(t, 'canais') * 3) : 0; vis(portas, fx); faixas.forEach((m, j) => vis(m, fx * (j < 2 && ja(t, 'receita.3') ? 1 - 0.6 * u(t, 'receita.3') : 1)));
        // etiquetas: penduram (planos.1), o mensal vira (planos.2), ficam sobre os discos (ritmo)
        const tg = ja(t, 'planos.1') && t < pp.canais.ini ? ch(cl(u(t, 'planos.1', 'linear') * 1.6)) * (1 - cl((u(t, 'canais', 'linear')) * 4)) : 0, xr = ja(t, 'planos_ritmo') ? V(cl(u(t, 'planos_ritmo', 'linear') / 0.28)) : 0;
        [[tM, -60, -72, 0], [tA, 60, 72, 0.4]].forEach(([o, x1, x2, ph]) => { vis(o.gr, tg); o.gr.position.set(lerp(x1, x2, xr), 74 + (1 - tg) * 50, 0); if (o === tA && em('planos.2', t)) S.alfa(o.gr, tg * (1 - cl(u(t, 'planos.2', 'linear') * 6))); if (ja(t, 'planos_ritmo')) S.alfa(o.gr, tg * (1 - V(cl((u(t, 'planos_ritmo', 'linear') - 0.15) / 0.2)))); o.gr.rotation.z = 0.05 * Math.sin(tp * 1.1 + ph); });
        tM.gr.rotation.y = Math.PI * V(u(t, 'planos.2')); vis(pinoM, em('planos.2', t) ? cl(u(t, 'planos.2', 'linear') * 3 - 1.4) : ja(t, 'planos_ritmo') ? tg : 0);
        // barras: sobem (receita.1), a taxa voa; o custo de servir sai igual de todas (receita.2); loja escurece (receita.3)
        const kb = ja(t, 'receita.1') && t < pp['receita.4'].ini ? ch(cl(u(t, 'receita.1', 'linear') * 2.6)) : 0, ktx = V(cl((u(t, 'receita.1', 'linear') - 0.42) / 0.5)), ksv = V(cl((u(t, 'receita.2', 'linear') - 0.5) / 0.45)), ke = u(t, 'receita.3');
        barras.forEach((o, j) => { const esc = j < 2 ? 1 - 0.55 * ke : 1; o.m.scale.y = Math.max(0.001, kb); o.s.position.y = o.hM * kb + ksv * 26; o.s.scale.y = Math.max(0.001, kb);
          o.t.position.y = (o.hM + o.hS) * kb + ktx * 34; o.t.scale.y = Math.max(0.001, kb); vis(o.m, kb * esc); vis(o.s, kb * (1 - ksv) * esc); vis(o.t, kb * (1 - ktx)); vis(o.sb, kb);
          o.t.material.color.setHex(ktx > 0.05 ? C.apagado : C.sol); });
      },
    };
  };
})();
