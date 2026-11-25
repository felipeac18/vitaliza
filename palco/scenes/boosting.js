/* boosting.js · Aula 2 (2.3, degrau 4). O espectador entende: "no boosting as árvores trabalham em fila: cada uma pequena aprende o erro que sobrou da anterior e a
   previsão vai se aproximando; um passo pequeno e a parada quando o erro de validação achata evitam decorar; o LightGBM faz isso rápido (faixas, folha mais coral)".
   Mapeamento: ponto sol = taxa de saída observada numa faixa de dias ativos (1 variável, ilustração) · linha branca = previsão do modelo após k árvores · haste coral = o erro que
   sobrou (ponto − linha) · árvore pequena à esquerda = uma árvore da fila · bolinha no vale = o erro (perda) descendo um degrau por árvore · botão = hiperparâmetro. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.boosting = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, P = ctx.P.teste, d = ctx.dados.teste, n = d.n, rgb = VTZ.rgb, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp, ph = (a, a0, a1) => cl((a - a0) / (a1 - a0));
    const K = 0.5, gs = new T.Group(); g.add(gs); gs.scale.setScalar(K);
    const ids = ['primeira.1', 'residuo.1', 'fila.1', 'fila.2', 'fila.3', 'fila.4', 'contador.1', 'lgbm_hist.1', 'lgbm_hist.2', 'lgbm_folha.1', 'lgbm_folha.2', 'lgbm_folha.3'], D = [4471, 6762, 6197, 7001, 4858, 13845, 4382, 7120, 8370, 7655, 10602, 11212];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), M = {}; passos.forEach((p) => (M[p.id] = p));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), NA = VTZ.num('treino_final.n_arvores', 470), did = ctx.dados.series.didaticos.boosting, ET = did.etapas, all = [...Array(n).keys()];
    const s64 = atob(document.getElementById('dados-feat').textContent.trim()), by = new Uint8Array(s64.length); for (let i = 0; i < by.length; i++) by[i] = s64.charCodeAt(i); const F = new Float32Array(by.buffer, 0, 4 * n);
    // taxa observada por faixa (41 pontos de 0 a 20 dias) e previsão por etapa
    const GX = did.grade, NG = GX.length, XC = (k) => -40 + GX[k] * 8.5, YS = 300, obs = GX.map((x, k) => { let m = 0; for (let i = 0; i < n; i++) if (Math.abs(F[i] - x) <= 1.2) m++; return { r: m > 8 ? ET[ET.length - 1][k] + (VTZ.hash(k, 4) - 0.5) * 0.03 : null, m }; }); // alvo ilustrativo: o padrão que a fila de árvores vai aprendendo
    const pred = (kf) => { const k = Math.min(ET.length - 1, Math.max(0, kf)), a = Math.floor(k), b = Math.min(ET.length - 1, a + 1), f = k - a; return ET[a].map((v, j) => lp(v, ET[b][j], f)); };
    // quadros do pelotão (histograma em faixas)
    const bin = (i) => Math.min(11, Math.floor(F[i] / 2)), qS = VTZ.Q(n).todos(rgb(C.neutro), 2.6, 0), qH = VTZ.Q(n).todos(rgb(C.neutro), 2.8, 0), cnt = new Array(12).fill(0), qB = VTZ.Q(n).todos(rgb(C.neutro), 0, 0);
    for (let i = 0; i < n; i++) { qS.p(i, -140 + Math.min(1, F[i] / 24) * 280, 3 + (VTZ.hash(i, 1)) * 14, (VTZ.hash(i, 2) - 0.5) * 30); const b = bin(i), j = cnt[b]++; qH.p(i, -140 + (b + 0.5) * 23.3 + ((j % 6) - 2.5) * 3, 1 + Math.floor(j / 18) * 2.6, ((Math.floor(j / 6) % 3) - 1) * 3); qH.c(i, rgb(C.p3)); qB.p(i, 0, 0, 0); }
    [qS, qH].forEach((q) => { for (let k = 0; k < q.pos.length; k++) q.pos[k] *= K; for (let i = 0; i < n; i++) q.tf[2 * i] *= K; }); VTZ.noMundo(ctx, qS, qH, qB);
    const ordem = new Float32Array(n); for (let i = 0; i < n; i++) ordem[i] = cl(F[i] / 24);
    const regs = []; const sp = (s, cor, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const mat = (c2, em) => new T.MeshStandardMaterial({ color: c2, emissive: new T.Color(c2).multiplyScalar(em == null ? 0.22 : em), roughness: 0.5, transparent: true });
    const grp = (par) => { const o = new T.Group(); (par || gs).add(o); return o; }, box = (w, h, dd, c2, par) => { const m = new T.Mesh(new T.BoxGeometry(w, h, dd), mat(c2)); (par || gs).add(m); return m; };
    const add = (par, s) => { par.add(s); return s; };
    const seg = (par, c2, th) => { const m = new T.Mesh(new T.BoxGeometry(1, th || 1.4, th || 1.4), mat(c2, 0.4)); par.add(m); return m; }, setSeg = (m, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1]; m.scale.x = Math.max(0.01, Math.hypot(dx, dy)); m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2] || 0); m.rotation.z = Math.atan2(dy, dx); };
    // gráfico: eixos, pontos observados, linha de previsão, hastes de erro
    const gC = grp(); gC.position.z = 0; box(190, 0.8, 1.2, C.sec, gC).position.set(40, 0, 0); box(0.8, 100, 1.2, C.sec, gC).position.set(-45, 50, 0);
    const dots = obs.map((o, k) => { if (o.r == null) return null; const m = new T.Mesh(new T.SphereGeometry(1.6 + Math.min(2.4, Math.sqrt(o.m) / 9), 12, 8), mat(C.sol, 0.4)); m.position.set(XC(k), o.r * YS, 0); gC.add(m); return m; });
    const linha = []; for (let k = 0; k < NG - 1; k++) linha.push(seg(gC, C.texto, 1.8)); const hast = obs.map((o, k) => (o.r == null ? null : seg(gC, C.pulso, 1.1)));
    const lAx = add(gC, sp('dias ativos →', hex(C.sec), 12)); lAx.position.set(40, -9, 0); const lAy = add(gC, sp('taxa de saída', hex(C.sec), 12)); lAy.position.set(-45, 108, 0); const lPr = add(gC, sp('previsão', hex(C.texto), 12)); lPr.position.set(140, 30, 0); const lEr = add(gC, sp('erro que sobrou', hex(C.pulso), 12)); lEr.position.set(-6, 96, 0);
    // fila de árvores pequenas
    const mini = (cor) => { const t = new T.Group(); box(12, 1.4, 7, 0x35506a, t).position.y = 14; [-1, 1].forEach((s) => { const b = box(9, 1.4, 6, s < 0 ? cor : C.neutro, t); b.position.set(s * 8, 3, 0); const e = box(0.8, 12, 0.8, C.sec, t); e.position.set(s * 4, 8.5, 0); e.rotation.z = s * -0.55; }); return t; };
    const gQ = grp(); const fila = [...Array(7).keys()].map((k) => { const t = mini([C.pulso, C.p3, C.vital, C.sol, C.p2, C.p4, C.pulso][k]); gQ.add(t); return t; });
    const lAr = add(gs, sp('árvore 1', '#EEF3F1', 14, hex(C.vital)));
    // vale do gradiente, caderno de prova, erro de validação
    const gV = grp(), vale = []; for (let k = 0; k < 24; k++) vale.push(seg(gV, C.sec, 1.6)); for (let k = 0; k < 24; k++) { const x0 = -60 + k * 5, x1 = x0 + 5; setSeg(vale[k], [x0, 4 + 0.011 * x0 * x0 * 1.1], [x1, 4 + 0.011 * x1 * x1 * 1.1]); } gV.position.set(0, 0, 70);
    const bola = new T.Mesh(new T.SphereGeometry(4.6, 16, 10), mat(C.sol, 0.5)); gV.add(bola); const lVa = add(gV, sp('erro (perda)', hex(C.sec), 12)); lVa.position.set(0, 52, 0);
    const gN = grp(), WR = [[1, 0, 1, 1, 0, 1], [0, 0, 1, 0, 0, 1], [0, 0, 1, 0, 0, 0], [0, 0, 0, 0, 0, 0]], tiles = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 6; r++) { const m = box(15, 1.4, 9, C.neutro, gN); m.position.set(-34 + c * 20, 1, 20 + r * 12); tiles.push({ m, c, r }); } const lNt = add(gN, sp('refazer só o que errou', hex(C.sol), 12)); lNt.position.set(-4, 6, 100);
    const gE = grp(), ev = []; for (let k = 0; k < 40; k++) ev.push(seg(gE, C.p3, 1.8)); const errF = (k) => 0.2 + 0.8 * Math.exp(-k / 11) + 0.0009 * Math.max(0, k - 40) * 4; const EP = (k) => [-40 + k * 3.2, 4 + (errF(k) - 0.2) * 85];
    for (let k = 0; k < 40; k++) setSeg(ev[k], EP(k), EP(k + 1)); const bandeira = new T.Group(); box(0.8, 30, 0.8, C.texto, bandeira).position.y = 15; box(14, 8, 0.8, C.sol, bandeira).position.set(7, 26, 0); bandeira.position.set(EP(40)[0], EP(40)[1], 0); gE.add(bandeira); gE.scale.setScalar(1.7); gE.position.set(-30, 0, 0);
    const lVal = add(gE, sp('erro na validação', '#EEF3F1', 14)); lVal.position.set(30, 92, 0); const lPar = add(gE, sp('parar aqui', hex(C.sol), 14, hex(C.sol))); lPar.position.set(EP(40)[0], EP(40)[1] + 40, 0);
    const contTxt = (k) => 'árvore ' + VTZ.fmtNum(k, { dec: 0 }) + ' de ' + VTZ.fmtNum(NA, { dec: 0 }); const contC = {}; const cont = (k) => { const s = contTxt(k); if (!contC[s]) { contC[s] = sp(s, '#EEF3F1', 15, hex(C.vital)); gs.add(contC[s]); contC[s].visible = false; } return contC[s]; };
    // dois jeitos de crescer; botões; os quatro degraus
    const gL = grp(), edge = (par, a, b, c2) => { const m = seg(par, c2 || C.sec, 1); setSeg(m, a, b); return m; };
    const TL = [[0, 66], [-18, 40], [18, 40], [-27, 14], [-9, 14], [9, 14], [27, 14]], pl = (par, p, c2) => { const m = box(14, 1.6, 8, c2, par); m.position.set(p[0], p[1], 0); return m; };
    const nivel = TL.map((p, k) => { const m = pl(gL, [p[0] - 70, p[1]], k === 3 ? C.pulso : 0x35506a); return m; }); [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]].forEach((e2) => edge(gL, [TL[e2[0]][0] - 70, TL[e2[0]][1]], [TL[e2[1]][0] - 70, TL[e2[1]][1]]));
    const FL = [[0, 66], [-14, 42], [14, 42], [-26, 18], [-2, 18], [-34, -4], [-18, -4]], folha = FL.map((p, k) => pl(gL, [p[0] + 70, p[1]], k === 1 || k === 3 || k === 5 ? C.pulso : k === 2 ? C.neutro : 0x35506a)); [[0, 1], [0, 2], [1, 3], [1, 4], [3, 5], [3, 6]].forEach((e2) => edge(gL, [FL[e2[0]][0] + 70, FL[e2[0]][1]], [FL[e2[1]][0] + 70, FL[e2[1]][1]]));
    const lNv = add(gL, sp('por andares', hex(C.sec), 13)); lNv.position.set(-70, 84, 0); const lFo = add(gL, sp('pela folha mais coral', hex(C.pulso), 13)); lFo.position.set(70, 84, 0);
    const gK = grp(); gK.scale.setScalar(1.5); const KN = ['folhas', 'mínimo por folha', 'passo'], kn = KN.map((s, k) => { const o = new T.Group(); const b = new T.Mesh(new T.CylinderGeometry(12, 12, 6, 28), mat(0x35506a)); const pt = box(2, 7, 13, C.sol, o); pt.position.set(0, 4, 5); o.add(b); o.position.set(-60 + k * 60, 3, 20); gK.add(o); const l = add(gK, sp(s, '#EEF3F1', 13)); l.position.set(-60 + k * 60, 32, 20); return { o, pt, b }; });
    const gD = grp(); gD.scale.setScalar(1.4); const gD2 = null; void gD2; const DG = ['soma', 'pergunta', 'média', 'correção em fila'], dg = DG.map((s, k) => { const o = new T.Group(), b = box(34, 6, 26, 0x35506a, o); b.position.y = 3; o.position.set(-105 + k * 70, 0, 20); gD.add(o); const l = add(gD, sp(s, '#EEF3F1', 13)); l.position.set(-105 + k * 70, 56, 20);
      if (k === 0) [[-8, 10], [0, -6], [8, 16]].forEach((q, j) => { const m = box(5, Math.abs(q[1]) + 2, 5, q[1] < 0 ? C.vital : C.pulso, o); m.position.set(q[0], 6 + (Math.abs(q[1]) + 2) / 2, 0); });
      if (k === 1) { const v = S.vidro(20, 24, C.sol); v.position.set(0, 6, 0); o.add(v); } if (k === 2) [3, 7, 10, 7, 3].forEach((h, j) => { const m = box(4, h, 4, C.p3, o); m.position.set(-9 + j * 4.5, 6 + h / 2, 0); });
      if (k === 3) [0, 1, 2].forEach((j) => { const t = mini([C.pulso, C.p3, C.vital][j]); t.scale.setScalar(0.6); t.position.set(-10 + j * 10, 6, 0); o.add(t); }); return { o, b }; });
    const lGl = sp('', '#EEF3F1', 1), vH = S.vidro(44, 52, C.sol); vH.position.set(0, 0, 0); gs.add(vH); void lGl;
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; tag.textContent = 'ilustração com 1 variável (dias ativos)'; ctx.el.appendChild(tag);
    const BX = (x0, z0, x1, z1, y0, y1) => [x0, y0 || 0, z0, x1, y1 || 100, z1];
    const bxs = [[0, BX(-100, -10, 160, 10, -10, 115)], [M['fila.2'].ini, BX(-100, -10, 160, 85, -10, 115)], [M['fila.3'].ini, BX(-100, -10, 160, 115, -10, 115)], [M['fila.4'].ini, BX(-105, -10, 130, 10, -10, 160)], [M['lgbm_hist.1'].ini, BX(-150, -25, 150, 25, -5, 90)],
      [M['lgbm_folha.1'].ini, BX(-130, -10, 130, 10, -10, 100)], [M['lgbm_folha.2'].ini, BX(-110, -10, 110, 40, -5, 80)], [M['lgbm_folha.3'].ini, BX(-170, -10, 170, 60, -5, 100)]];
    const boxDe = (t) => { let k = 0; bxs.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = bxs[k][1]; if (!k) return a; const f = ez.viagem(cl((t - bxs[k][0]) / 1500)), b = bxs[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const cam = { alvo: [0, 40, 0], elev: 22, azim: -4, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    return { id: 'boosting', prova: 'Cada árvore pequena aprende o erro que sobrou da anterior; passo pequeno e parada antecipada evitam decorar.', passos, cam: () => cam, ordem: { teste: ordem },
      caixa(t) { const a = boxDe(t); return new T.Box3(new T.Vector3(a[0], a[1], a[2]).multiplyScalar(K), new T.Vector3(a[3], a[4], a[5]).multiplyScalar(K)); },
      seek(t) {
        const p = (id) => u(t, id, 'linear'), e = ez.viagem, E = ez.chegada, w = (id) => t >= M[id].ini && t < M[id].fim, ap = (i) => t >= passos[i].ini;
        const a1 = p('primeira.1'), a2 = p('residuo.1'), f1 = p('fila.1'), f2 = p('fila.2'), f3 = p('fila.3'), f4 = p('fila.4'), ct = p('contador.1'), h1 = p('lgbm_hist.1'), h2 = p('lgbm_hist.2'), l1 = p('lgbm_folha.1'), l2 = p('lgbm_folha.2'), l3 = p('lgbm_folha.3');
        const emHist = w('lgbm_hist.1') || w('lgbm_hist.2') || (w('lgbm_folha.1') && p('lgbm_folha.1') < 0.3), emL = t >= M['lgbm_folha.1'].ini, emB = t < M['lgbm_hist.1'].ini;
        // etapa do modelo (0..7) como função do tempo: 0 → 1 (resíduo) → 3 (fila) → 4 (caderno) → 5 (validação) → 7 (contador)
        const kf = t < M['residuo.1'].ini ? 0 : t < M['fila.1'].ini ? e(a2) * 0.9 : t < M['fila.2'].ini ? lp(0.9, 3, e(f1)) : t < M['fila.3'].ini ? lp(3, 3.6, f2) : t < M['fila.4'].ini ? lp(3.6, 4.3, f3) : t < M['contador.1'].ini ? lp(4.3, 5.3, f4) : lp(5.3, 7, e(ph(ct, 0, 0.9)));
        const gA = emB ? (w('fila.2') ? 0.6 : w('fila.3') ? 0.45 : w('fila.4') ? 0 : 1) : 0, pr = pred(kf);
        S.alfa(gC, gA); gC.visible = gA > 0.01 && (t >= 0);
        if (gA > 0) { pr.forEach((v, k) => { if (k < NG - 1) setSeg(linha[k], [XC(k), v * YS], [XC(k + 1), pr[k + 1] * YS]); }); const vh = a2 > 0 ? 1 : 0; hast.forEach((h, k) => { if (!h) return; h.visible = vh > 0; setSeg(h, [XC(k), obs[k].r * YS], [XC(k), pr[k] * YS]); h.scale.y = h.scale.z = 1.2; }); dots.forEach((m) => m && (m.visible = true));
          lAx.visible = lAy.visible = a1 > 0.2; lPr.visible = a1 > 0.5; lEr.visible = a2 > 0.3 && w('residuo.1'); lPr.position.set(XC(40) + 14, pr[40] * YS + 6, 0); lEr.position.set(XC(24) + 14, (obs[24].r != null ? (obs[24].r + pr[24]) / 2 : 0.1) * YS + 10, 0); }
        // fila de árvores
        const nT = emB ? (t < M['residuo.1'].ini ? 1 : t < M['fila.1'].ini ? 2 : t < M['fila.2'].ini ? 2 + Math.floor(f1 * 3.99) : 5) : 0; const gQa = emB ? (w('fila.3') ? 0.4 : w('fila.4') ? 0.15 : w('contador.1') ? 0.5 : 1) : 0; S.alfa(gQ, gQa); gQ.visible = gQa > 0.01 && emB;
        fila.forEach((tr, k) => { tr.visible = k < nT + (w('contador.1') ? 2 : 0); const sc = k < nT ? 1 : 0; const rolo = w('contador.1') ? (ct * 8 * 22) % 22 : 0; tr.position.set(-80, 0, 40 - k * 20 + rolo); tr.scale.setScalar(Math.max(0.01, sc + (w('contador.1') ? 1 : 0))); }); gQ.position.set(0, 0, 0);
        const kTxt = Math.max(1, Math.round(nT)); lAr.visible = false;
        // contador "árvore k de N"
        const kc = w('contador.1') ? Math.max(1, Math.round(1 + (NA - 1) * Math.pow(ez.linear(ph(ct, 0.05, 0.92)), 2.2))) : t >= M['lgbm_hist.1'].ini ? NA : 1; Object.values(contC).forEach((s) => (s.visible = false));
        const cc = cont(w('contador.1') ? Math.round(kc / 7) * 7 || 1 : NA); cc.visible = w('contador.1') || (t >= M['fila.4'].ini && t < M['lgbm_hist.1'].ini && f4 > 0.85); cc.position.set(95, 112, 0); const sh = (m) => m;
        void sh; void kTxt;
        // vale + bolinha, caderno, erro de validação
        const gv = w('fila.2') ? E(ph(f2, 0, 0.2)) : 0; S.alfa(gV, gv); gV.visible = gv > 0.01; const st = Math.floor(ph(f2, 0.15, 0.95) * 5.99), px = [55, 36, 22, 12, 5, 1][st] * (st >= 5 ? 1 : 1), fx = ph(f2, 0.15, 0.95) * 6 - st; bola.position.set(lp(px, [36, 22, 12, 5, 1, 0][st], e(cl(fx * 1.6))), 4 + 0.011 * 1.1 * Math.pow(lp(px, [36, 22, 12, 5, 1, 0][st], e(cl(fx * 1.6))), 2) + 4.6, 0);
        const gn = w('fila.3') ? E(ph(f3, 0, 0.15)) : 0; S.alfa(gN, gn); gN.visible = gn > 0.01; tiles.forEach((o) => { const rd = Math.floor(ph(f3, 0.1, 0.98) * 4), ok = o.c < rd || (o.c === rd && ph(f3, 0.1, 0.98) * 4 - rd > 0.5), err = WR[Math.min(3, o.c)][o.r], prev = o.c > 0 ? WR[o.c - 1][o.r] : 1; const mostra = o.c <= rd;
          o.m.visible = mostra || o.c === 0; o.m.material.color.setHex(err ? C.pulso : (prev && o.c > 0 ? C.vital : C.neutro)); o.m.scale.y = 1 + (prev && o.c > 0 && ok ? 1.5 : 0); });
        const ge = w('fila.4') ? E(ph(f4, 0, 0.1)) : 0; S.alfa(gE, ge); gE.visible = ge > 0.01; ev.forEach((m, k) => (m.visible = k < Math.floor(e(ph(f4, 0.08, 0.7)) * 40))); bandeira.visible = f4 > 0.7; lPar.visible = f4 > 0.72; lVal.visible = f4 > 0.1;
        // histograma em faixas (o pelotão) e o vidro que só para nas bordas
        P.u.uSpread.value = 0.35; P.ordem(ordem); P.alfa(emHist ? (w('lgbm_folha.1') ? 1 - ph(l1, 0, 0.3) : 1) : 0); P.par(qS, qH, e(ph(h1, 0.35, 0.9)), 1, 0);
        const hvis = w('lgbm_hist.2') ? 1 : 0, ed = [2, 4, 6, 8, 5, 3], sti = Math.min(5, Math.floor(ph(h2, 0, 0.98) * 6)), fr = ph(h2, 0, 0.98) * 6 - sti, xe = (b) => -140 + b * 23.3, from = sti ? ed[sti - 1] : 1; vH.visible = hvis > 0; vH.position.set(lp(xe(from), xe(ed[sti]), e(cl(fr * 3))), 0, 0);
        // crescimento por andares × pela folha; botões; quatro degraus
        const gl = emL && t < M['lgbm_folha.2'].ini ? E(ph(l1, 0, 0.04)) : t >= M['lgbm_folha.2'].ini && t < M['lgbm_folha.3'].ini ? 0.25 : 0; S.alfa(gL, gl); gL.visible = gl > 0.01;
        nivel.forEach((m, k) => { const lv = k === 0 ? 0 : k < 3 ? 1 : 2; m.visible = l1 > 0.02 && l1 > 0.08 + lv * 0.28; }); folha.forEach((m, k) => { const ordemF = [0, 1, 1, 2, 2, 3, 3][k]; m.visible = l1 > 0.08 + ordemF * 0.24 - 0.05; });
        lNv.visible = l1 > 0.1 && t < M['lgbm_folha.2'].ini; lFo.visible = lNv.visible;
        const gk = w('lgbm_folha.2') ? E(ph(l2, 0, 0.12)) : 0; S.alfa(gK, gk); gK.visible = gk > 0.01; kn.forEach((o, k) => { const on = Math.floor(ph(l2, 0.1, 0.95) * 3) === k; o.pt.rotation.y = (1 + Math.sin(ph(l2, 0.1, 0.95) * 9 + k * 2)) * 1.6; o.pt.material.color.setHex(on ? C.sol : C.texto); o.o.position.y = 3 + (on ? 3 : 0); });
        const gd = w('lgbm_folha.3') ? E(ph(l3, 0, 0.1)) : 0; S.alfa(gD, gd); gD.visible = gd > 0.01; dg.forEach((o, k) => { const a = E(ph(l3, 0.1 + k * 0.03, 0.4)), pu = 0.5 + 0.5 * Math.sin(t / 300); o.b.material.color.setHex(a > 0.5 ? C.vital : 0x35506a); o.b.material.emissive.setHex(a > 0.5 ? 0x0a4a36 : 0x070d14); o.o.position.y = a * 4 + pu * 1.2 * (a > 0.5 ? 1 : 0); });
        const tt = 'ilustração com 1 variável (dias ativos)'; VTZ.txt(tag, tt);
      },
      ancoras() { return {}; },
    };
  };
})();
