/* clusters.js · Aula 1 (1.6). O espectador entende: "os perfis vêm do comportamento (sem churn): o k-means atribui cada pessoa ao centro mais
   perto e recentra até estabilizar; a escolha de k combina silhueta, estabilidade e utilidade; os 4 perfis viram 11 segmentos que servem
   para escrever a mensagem, não para prever a saída".
   Mapeamento: 1 ponto = 1 assinante (14.753) · posição = projeção 2D (PCA) das 8 medidas de uso (ilustração, não o modelo) · cor = grupo ·
   pino = centro do k-means · barra = silhueta por k (R$ nenhum) · disco = persona (área = pessoas) · mosaico = os 11 segmentos (área = pessoas). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.clusters = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, P = ctx.P.carteira, d = ctx.dados.carteira, n = d.n, rgb = VTZ.rgb, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp;
    const K = 0.5, gs = new T.Group(); g.add(gs); gs.scale.setScalar(K); // projeta tudo em escala K (câmera mais perto: menos névoa)
    const ids = ['espaco.1', 'espaco.2', 'espaco.3', 'centros.1', 'centros.2', 'centros.3', 'centros.4', 'centros.5', 'centros.6', 'centros.7', 'personas.1', 'personas.2', 'personas.3', 'personas.4', 'personas.5', 'personas.6',
      'arvore_segmentos.1', 'arvore_segmentos.2', 'arvore_segmentos.3', 'arvore_segmentos.4', 'arvore_segmentos.5', 'arvore_segmentos.6', 'arvore_segmentos.7'];
    const D = [4530, 10750, 9456, 6078, 6584, 8340, 6673, 4917, 10810, 8489, 4307, 3712, 3861, 4947, 10988, 6242, 10185, 7596, 4054, 9292, 7090, 9902, 6331];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), ph = (a, a0, a1) => cl((a - a0) / (a1 - a0)), ini = (id) => passos.find((p) => p.id === id).ini;
    const sil = [VTZ.num('clusters.cotovelo.silhueta.3', 0.34), VTZ.num('clusters.cotovelo.silhueta.4', 0.23), VTZ.num('clusters.cotovelo.silhueta.5', 0.24), VTZ.num('clusters.cotovelo.silhueta.6', 0.24), VTZ.num('clusters.cotovelo.silhueta.7', 0.23), VTZ.num('clusters.cotovelo.silhueta.8', 0.23)], kMax = VTZ.num('clusters.cotovelo.k_maior_silhueta', 3), kEsc = VTZ.num('clusters.cotovelo.k_escolhido', 5);
    // ---- dados: projeção 2D e rótulos do k-means por iteração (clusters.bin)
    const s64 = atob(document.getElementById('dados-clusters').textContent.trim()), by = new Uint8Array(s64.length); for (let i = 0; i < by.length; i++) by[i] = s64.charCodeAt(i);
    const X = new Float32Array(by.buffer, 0, n), Y = new Float32Array(by.buffer, 4 * n, n), L = [1, 2, 3, 4].map((k) => new Uint8Array(by.buffer, 8 * n + (k - 1) * n, n));
    const ESC = 36, px = (i) => X[i] * ESC, pz = (i) => -Y[i] * ESC, all = [...Array(n).keys()];
    let cx = 0, cz = 0; for (let i = 0; i < n; i++) { cx += px(i) / n; cz += pz(i) / n; }
    const cor = (h) => rgb(h), KC = [0xe5a823, 0x4fb3e0, 0x1fd69b, 0x9b83f0, 0xe571a8], PC = [0x1fd69b, 0xe5a823, 0xe571a8, 0x4fb3e0];
    const SC = [0xb8d86b, 0xff9a5c, 0x1fd69b, 0x7aeccb, 0x0e9c78, 0xc6f7e8, 0x4fb3e0, 0x9b83f0, 0x8fb4ff, 0xe5a823, 0xe571a8]; // segmento: 0 caminhante 1 ciclista 2 10km 3 5km 4 longa 5 prova 6 pausa 7 estúdio 8 força 9 perdendo 10 companhia
    const cen = (lab, j) => { let a = 0, b = 0, m = 0; for (let i = 0; i < n; i++) if (lab[i] === j) { a += px(i); b += pz(i); m++; } return [a / m, b / m, m]; };
    const L0 = new Uint8Array(n), c0 = [0, 1, 2, 3, 4].map((j) => { const cand = all.filter((i) => L[0][i] === j && VTZ.hash(i, 5) < 0.02); const i = cand.reduce((b, k) => (Math.hypot(px(k) - cx, pz(k) - cz) > Math.hypot(px(b) - cx, pz(b) - cz) ? k : b), cand[0]); return [px(i), pz(i)]; });
    for (let i = 0; i < n; i++) { let b = 0, bd = 1e9; c0.forEach((c, j) => { const dd = (px(i) - c[0]) ** 2 + (pz(i) - c[1]) ** 2; if (dd < bd) { bd = dd; b = j; } }); L0[i] = b; }
    const LL = [L0, ...L], CC = LL.map((lab, k) => (k ? [0, 1, 2, 3, 4].map((j) => cen(lab, j)) : c0.map((c) => [c[0], c[1], 0]))), trocas = LL.map((lab, k) => (k ? all.filter((i) => lab[i] !== LL[k - 1][i]).length : 0));
    const U = [(CC[4][2][0] * CC[4][2][2] + CC[4][3][0] * CC[4][3][2]) / (CC[4][2][2] + CC[4][3][2]), (CC[4][2][1] * CC[4][2][2] + CC[4][3][1] * CC[4][3][2]) / (CC[4][2][2] + CC[4][3][2])];
    // ---- quadros do pelotão
    const base = () => { const q = VTZ.Q(n); for (let i = 0; i < n; i++) { q.p(i, px(i), 0.6, pz(i)); q.c(i, rgb(C.neutro)); q.t(i, 2, 0); } return q; };
    const colorir = (q, f) => { for (let i = 0; i < n; i++) q.c(i, cor(f(i))); return q; };
    const qBlob = VTZ.Q(n); VTZ.formas.nuvem(qBlob, all, [cx, 8, cz], 90, 10, 80, 3); qBlob.todos(rgb(C.neutro), 2, 0);
    const qPCA = base(), qIt = LL.map((lab) => colorir(base(), (i) => KC[lab[i]])), qFus = colorir(base(), (i) => KC[L[3][i] === 3 ? 2 : L[3][i]]);
    const gP = [[], [], [], []], gS = []; for (let s = 0; s < 11; s++) gS.push([]); for (let i = 0; i < n; i++) { gP[d.persona[i]].push(i); gS[d.segmento[i]].push(i); }
    const disc = (q, idx, c) => VTZ.formas.disco(q, idx, [c[0], 0.6, c[1]], 1.45);
    const LP = [[-75, 0], [60, 60], [120, 55], [100, -45]]; // persona: 0 rotina 1 perdendo 2 companhia 3 pausa
    const ordP = [0, 3, 1, 2], qS = [1, 2, 3, 4].map((k) => { const q = colorir(base(), (i) => PC[d.persona[i]]); ordP.slice(0, k).forEach((p) => disc(q, gP[p], LP[p])); return q; });
    const LB = { 7: [-125, -35], 5: [-45, 40], 0: [-150, 50], 1: [-5, -40], 8: [-75, -100] }, LC = { 2: [-62, 50], 3: [0, 22], 4: [-30, 105], 5: [-95, 105] };
    const modal = (i) => { const s = d.segmento[i]; return s >= 2 && s <= 5 ? 5 : s; };
    const qB = colorir(base(), (i) => (d.persona[i] ? PC[d.persona[i]] : SC[modal(i) === 5 ? 2 : d.segmento[i]])), qC = colorir(base(), (i) => (d.persona[i] ? PC[d.persona[i]] : SC[d.segmento[i]]));
    for (let p = 1; p < 4; p++) { disc(qB, gP[p], LP[p]); disc(qC, gP[p], LP[p]); }
    for (const m in LB) disc(qB, all.filter((i) => d.persona[i] === 0 && modal(i) === +m), LB[m]);
    for (const m in LB) if (+m !== 5) disc(qC, gS[+m], LB[m]); for (const s in LC) disc(qC, gS[+s], LC[s]);
    const qM = colorir(base(), (i) => SC[d.segmento[i]]), W = 300, H = 190, tot = [[7, 6], [2, 0, 1], [3, 9, 10, 4, 8, 5]], rect = {}, X0 = -150, Z0 = -95; let zz = Z0;
    tot.forEach((row) => { const sm = row.reduce((a, s) => a + gS[s].length, 0), h = H * sm / n; let xx = X0; row.forEach((s) => { const w = W * gS[s].length / sm; rect[s] = [xx, zz, w, h]; xx += w; }); zz += h; });
    for (let s = 0; s < 11; s++) { const [x, z, w, h] = rect[s], m = gS[s].length, cols = Math.max(1, Math.ceil(Math.sqrt(m * w / h))), rows = Math.ceil(m / cols); gS[s].forEach((i, k) => qM.p(i, x + 1 + (k % cols + 0.5) * (w - 2) / cols, 0.6, z + 1 + (Math.floor(k / cols) + 0.5) * (h - 2) / rows)); }
    [qBlob, qPCA, ...qIt, qFus, ...qS, qB, qC, qM].forEach((q) => { for (let k = 0; k < q.pos.length; k++) q.pos[k] *= K; for (let i = 0; i < n; i++) q.tf[2 * i] *= K; });
    VTZ.noMundo(ctx, qBlob, qPCA, ...qIt, qFus, ...qS, qB, qC, qM);
    const ordem = new Float32Array(n); for (let i = 0; i < n; i++) ordem[i] = cl(Math.hypot(px(i) - cx, pz(i) - cz) / 260);
    // ---- objetos 3D: sprites de texto, anel de eixos, vidro, pinos, gráfico de silhueta, minis, glifos, cartão, moldura, envelope, régua
    const regs = []; const sp = (s, cor, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20; m.userData.t = s;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); gs.add(m); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), nom = ['dias ativos', 'tendência', 'minutos', 'ar livre', 'sessões no app', 'conexões', 'posts', 'em companhia'], RX = 190, RZ = 150;
    const eixos = nom.map((s, i) => { const a = (i / 8) * 2 * Math.PI - Math.PI / 2, gr = new T.Group(), L = sp(s, '#EEF3F1', 30, hex(C.vital)), bar = new T.Mesh(new T.BoxGeometry(26, 1.4, 1.8), new T.MeshBasicMaterial({ color: C.vital }));
      bar.rotation.y = -Math.atan2(Math.sin(a) * RZ, Math.cos(a) * RX); bar.position.set(-Math.cos(a) * 8, 0, -Math.sin(a) * 8); L.position.set(Math.cos(a) * 30, 12, Math.sin(a) * 18); gr.add(bar, L);
      gr.position.set(cx + Math.cos(a) * RX * 0.93, 1, cz + Math.sin(a) * RZ * 0.93); gs.add(gr); return gr; });
    const vid = S.vidro(150, 70, C.pulso); vid.position.set(cx - RX * 1.5, 0, cz); gs.add(vid); const churn = sp('churn', hex(C.pulso), 28, hex(C.pulso)); gs.add(churn);
    const pins = KC.map((c) => { const p = S.pino(c); p.scale.setScalar(1.5); gs.add(p); return p; }), itTxt = [1, 2, 3, 4].map((k) => { const s = sp('iteração ' + k + ' · ' + VTZ.fmtNum(trocas[k], { dec: 0 }) + ' trocaram de grupo', '#EEF3F1', 28, hex(C.vital)); s.position.set(cx, 10, cz - RZ * 1.12); return s; });
    const bx = (k) => 215 + k * 30, bars = sil.map((v, k) => { const m = S.pilar(21, 21, k === kMax - 3 ? C.sol : C.neutro); m.position.set(bx(k), 0, cz + 20); gs.add(m); const l = sp(String(k + 3), '#EEF3F1', 28); l.position.set(bx(k), 4, cz + 42); return { m, l, v }; });
    const pouco = sp('pouco acionável', hex(C.sol), 28, hex(C.sol)), kTag = sp('k = ' + kEsc + ' → 4 personas', hex(C.vital), 28, hex(C.vital)); pouco.position.set(bx(0), 118, cz + 20); kTag.position.set(cx + 40, 70, cz - 130);
    const dist = (a, b) => { const m = new T.Mesh(new T.BoxGeometry(1, 1.1, 1.1), new T.MeshBasicMaterial({ color: b })); gs.add(m); return m; }, lin = (m, a, b, k) => { const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) * k; m.scale.x = Math.max(0.01, l); m.position.set(a[0] + dx * k / 2, 3, a[1] + dz * k / 2); m.rotation.y = -Math.atan2(dz, dx); };
    const pi = all.filter((i) => L[3][i] === 2 && Math.hypot(px(i) - CC[4][2][0], pz(i) - CC[4][2][1]) > 30 && VTZ.hash(i, 9) < 0.01)[0], lp1 = dist(0, C.vital), lp2 = dist(0, C.pulso), ptM = sp('próprio', hex(C.vital), 15), pvM = sp('vizinho', hex(C.pulso), 15);
    const mini = [0, 1, 2].map((r) => { const idx = all.filter((i) => VTZ.hash(i, 40 + r) < 0.04), geo = new T.BufferGeometry(), ps = new Float32Array(idx.length * 3), cs = new Float32Array(idx.length * 3); idx.forEach((i, k) => { ps.set([(px(i) - cx) * 0.34 + (VTZ.hash(i, 41 + r) - 0.5) * 2, 0, (pz(i) - cz) * 0.34], k * 3); cs.set(cor(KC[L[3][i]]), k * 3); });
      geo.setAttribute('position', new T.BufferAttribute(ps, 3)); geo.setAttribute('color', new T.BufferAttribute(cs, 3)); const pt = new T.Points(geo, new T.PointsMaterial({ size: 1.6, vertexColors: true, transparent: true })); const fr = S.faixa(116, 100, C.borda, 0.25); const gr = new T.Group(); gr.add(pt, fr);
      const l = sp('rodada ' + (r + 1), '#A9B8C4', 12); l.position.set(0, 4, 64); gr.add(l); gr.position.set(cx + 300 + 0, 1, cz - 130 + r * 125); gs.add(gr); return gr; });
    const shp = (k, cor2) => { const m = new T.Mesh(new T.CircleGeometry(11, [48, 4, 3, 4][k]), new T.MeshBasicMaterial({ color: cor2, side: T.DoubleSide })); m.rotation.x = -Math.PI / 2; m.rotation.z = [0, 0, Math.PI, Math.PI / 4][k]; if (k === 1) m.scale.set(0.7, 1, 1); gs.add(m); return m; };
    const rad = (m) => 1.45 * 0.56 * Math.sqrt(m + 0.5), glifos = [0, 3, 1, 2].map((p, k) => { const m = shp(k, PC[p]), r = rad(gP[p].length); m.position.set(LP[p][0] - 22, 2, LP[p][1] + r + 22); const c = sp(VTZ.fmtNum(gP[p].length, { dec: 0 }), '#EEF3F1', 30); c.position.set(LP[p][0] + 14, 6, LP[p][1] + r + 22); return { m, c, p }; });
    const caixas = ['setup', 'conflito', 'resolução', 'evidência', 'decisão', 'limite'].map((s, k) => { const gr = new T.Group(), m = new T.Mesh(new T.PlaneGeometry(92, 56), new T.MeshBasicMaterial({ color: C.painel, transparent: true })), ed = new T.Mesh(new T.PlaneGeometry(94, 58), new T.MeshBasicMaterial({ color: C.vital, transparent: true })); ed.position.z = -0.1;
      const lab = sp(s, '#EEF3F1', 26); lab.position.set(0, 12, 1); const lns = [0, 1].map((j) => { const b = new T.Mesh(new T.PlaneGeometry(80 - j * 26, 4.4), new T.MeshBasicMaterial({ color: C.sec, transparent: true })); b.position.set(-j * 13, -6 - j * 12, 0.5); return b; }); gr.add(ed, m, lab, ...lns);
      gr.position.set(250 + (k % 2) * 100 - 50, 200 - (k >> 1) * 90, 20); gr.rotation.x = -0.3; gs.add(gr); return gr; });
    const mold = new T.Group(); [[34, 2.4, 0, 17], [34, 2.4, 0, -17], [2.4, 34, -17, 0], [2.4, 34, 17, 0]].forEach((a) => { const m = new T.Mesh(new T.BoxGeometry(a[0], a[1], 1.5), new T.MeshBasicMaterial({ color: C.sec })); m.position.set(a[2], a[3], 0); mold.add(m); }); [0.785, -0.785].map((r) => { const m = new T.Mesh(new T.BoxGeometry(48, 3, 1.8), new T.MeshBasicMaterial({ color: C.pulso })); m.rotation.z = r; mold.add(m); }); mold.position.set(330, 30, 110); gs.add(mold);
    const checks = [1, 2, 3, 4, 5].map((k) => { const s = sp('✓ ' + k, hex(C.vital), 28, hex(C.vital)); s.position.set(X0 + W + 38, 8, Z0 + 14 + (k - 1) * 32); return s; });
    const pc = [10, 7, 6].map((s, j) => { const p = S.pino(j ? (j === 1 ? C.vital : C.pulso) : C.pulso); p.scale.setScalar(1.3); const [x, z, w, h] = rect[s]; p.position.set(x + w / 2, 0, z + h / 2); gs.add(p); const l = sp('C' + (j + 1), '#EEF3F1', 28, hex(C.sol)); l.position.set(x + w / 2, 44, z + h / 2); gs.add(l); return { p, l }; });
    const nm = ['caminhada', 'pedal', '10 km', '5 km', 'longa', 'prova', 'em pausa', 'estúdio', 'força', 'perdendo', 'em companhia'], gm = [...Array(11).keys()].map((q) => gS[q].length), fm = (v) => VTZ.fmtNum(v, { dec: 0 });
    const rl = (txt, x, z) => { const m = sp(txt, '#EEF3F1', 28); m.position.set(x, 6, z); return m; };
    const lB = Object.keys(LB).map((m) => { const n2 = +m === 5 ? gm[2] + gm[3] + gm[4] + gm[5] : gm[+m]; return { m: +m, s: rl((+m === 5 ? 'corrida' : nm[+m]) + ' · ' + fm(n2), LB[m][0], LB[m][1] + (rad(n2) > 35 ? 0 : rad(n2) + 16) + (+m === 8 ? -2 * rad(n2) - 32 : 0)) }; });
    const lC = Object.keys(LC).map((s2) => ({ s: rl(nm[+s2], LC[s2][0], LC[s2][1] + (rad(gm[+s2]) > 35 ? -rad(gm[+s2]) - 16 : rad(gm[+s2]) + 18)) }));
    const lM = [7, 6, 2].map((s2) => { const [x, z, w2, h2] = rect[s2]; return rl(nm[s2] + ' · ' + fm(gm[s2]), x + w2 / 2, z + h2 / 2); });
    const env = new T.Group(), eb = new T.Mesh(new T.BoxGeometry(34, 2, 22), new T.MeshStandardMaterial({ color: 0xeef3f1, emissive: 0x444444 })), ef = new T.Mesh(new T.ConeGeometry(17, 12, 3), new T.MeshStandardMaterial({ color: C.sol, emissive: 0x332a10 })); ef.rotation.set(Math.PI / 2, 0, Math.PI); ef.scale.set(1, 1, 0.5); ef.position.set(0, 1.6, -3); ef.rotation.x = 0; ef.rotation.set(-Math.PI / 2, 0, Math.PI / 6 * 0); env.add(eb); env.add(ef); env.scale.setScalar(2.2); gs.add(env);
    const reg = new T.Group(), rb = new T.Mesh(new T.BoxGeometry(70, 2, 7), new T.MeshStandardMaterial({ color: C.sol, emissive: 0x332a10 })), mk = new T.Mesh(new T.CylinderGeometry(0, 4, 8, 3), new T.MeshStandardMaterial({ color: C.pulso, emissive: 0x401a14 })); mk.position.y = 8; reg.add(rb, mk); for (let k = 0; k < 8; k++) { const tk = new T.Mesh(new T.BoxGeometry(0.8, 3, 2), new T.MeshBasicMaterial({ color: C.texto })); tk.position.set(-35 + k * 10, 2.4, 3); reg.add(tk); } reg.scale.setScalar(1.8); gs.add(reg);
    const lSeg = sp('segmento', '#EEF3F1', 28), lMod = sp('modelo', '#EEF3F1', 28), card = new T.Group(); const cm = new T.Mesh(new T.PlaneGeometry(110, 70), new T.MeshStandardMaterial({ color: 0xeef3f1, emissive: 0x555555, side: T.DoubleSide })); card.add(cm);
    for (let k = 0; k < 7; k++) { const b = new T.Mesh(new T.PlaneGeometry(k % 3 === 2 ? 50 : 86, 4), new T.MeshBasicMaterial({ color: k ? 0x7f93a3 : C.vital })); b.position.set(k % 3 === 2 ? -18 : 0, 24 - k * 8, 0.4); card.add(b); } const lCad = sp('texto livre do cadastro', '#EEF3F1', 18, hex(C.sol)); lCad.position.set(0, 46, 2); card.add(lCad); card.rotation.x = -0.5; gs.add(card);
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; tag.textContent = 'ilustração: 8 medidas projetadas em 2 eixos'; ctx.el.appendChild(tag);
    const cams = { a: { alvo: [cx, 0, cz], elev: 58, azim: -3, dist: 560, fov: 30 } }; passos.forEach((p) => (p.cam = cams.a));
    const BX = (x0, z0, x1, z1, y) => [x0, 0, z0, x1, y || 40, z1];
    const lista = [[0, BX(cx - 175, cz - 160, cx + 175, cz + 160)], [ini('espaco.2'), BX(cx - 250, cz - 200, cx + 250, cz + 175)], [ini('espaco.3'), BX(cx - 340, cz - 200, cx + 250, cz + 175)], [ini('centros.1'), BX(cx - 250, cz - 200, cx + 250, cz + 175)], [ini('centros.3'), BX(cx - 215, cz - 200, cx + 400, cz + 175)], [ini('centros.4'), BX(cx - 215, cz - 200, cx + 400, cz + 175)], [ini('centros.5'), BX(cx - 215, cz - 200, cx + 400, cz + 175)], [ini('centros.6'), BX(cx - 215, cz - 200, cx + 400, cz + 175)], [ini('centros.7'), BX(cx - 250, cz - 200, cx + 250, cz + 175)], [ini('personas.1'), BX(-190, -130, 160, 120)], [ini('personas.5'), BX(0, -60, 380, 120, 230)], [ini('arvore_segmentos.1'), BX(-190, -130, 160, 135)], [ini('arvore_segmentos.3'), BX(-170, -110, 210, 100)], [ini('arvore_segmentos.6'), BX(-170, -110, 210, 205, 80)], [ini('arvore_segmentos.7'), BX(-170, -120, 170, 130, 110)]];
    const boxDe = (t) => { let k = 0; lista.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = lista[k][1]; if (!k) return a; const f = ez.viagem(cl((t - lista[k][0]) / 1500)), b = lista[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const V3 = (a) => new T.Vector3(a[0], a[1], a[2]);
    return { id: 'clusters', prova: 'Os perfis saem do comportamento, sem churn; k-means, escolha de k e segmentos servem para escrever a mensagem.', passos, cam: () => cams.a, ordem: { carteira: ordem },
      caixa(t) { const a = boxDe(t); return new T.Box3(V3(a.slice(0, 3)).multiplyScalar(K), V3(a.slice(3)).multiplyScalar(K)); },
      seek(t) {
        const M = {}; passos.forEach((q) => (M[q.id] = q)); const w = (id) => t >= M[id].ini && t < M[id].fim;
        const e1 = u(t, 'espaco.1'), pE2 = u(t, 'espaco.2', 'linear'), pE3 = u(t, 'espaco.3', 'linear'), c1 = u(t, 'centros.1', 'linear'), c2 = u(t, 'centros.2', 'linear'), c3 = u(t, 'centros.3', 'linear'), c4 = u(t, 'centros.4', 'linear'), c5 = u(t, 'centros.5', 'linear'), c6 = u(t, 'centros.6', 'linear'), c7 = u(t, 'centros.7', 'linear');
        const p1 = u(t, 'personas.1', 'linear'), p2 = u(t, 'personas.2', 'linear'), p3 = u(t, 'personas.3', 'linear'), p4 = u(t, 'personas.4', 'linear'), p5 = u(t, 'personas.5', 'linear'), p6 = u(t, 'personas.6', 'linear');
        const s1 = u(t, 'arvore_segmentos.1', 'linear'), s2 = u(t, 'arvore_segmentos.2', 'linear'), s3 = u(t, 'arvore_segmentos.3', 'linear'), s4 = u(t, 'arvore_segmentos.4', 'linear'), s5 = u(t, 'arvore_segmentos.5', 'linear'), s6 = u(t, 'arvore_segmentos.6', 'linear'), s7 = u(t, 'arvore_segmentos.7', 'linear');
        const e = ez.viagem, E = ez.chegada, kI = c2 > 0 ? 4 * c2 : 0, k0 = Math.min(3, Math.floor(kI)), fk = e(cl(kI - k0));
        P.u.uSpread.value = 0.4; P.ordem(ordem); P.alfa(1 - 0.65 * ph(s7, 0, 0.5));
        if (u(t, 'arvore_segmentos.3', 'linear') > 0) P.par(qC, qM, e(ph(s3, 0, 0.85)), e(ph(s3, 0.1, 0.7)), 0);
        else if (s2 > 0) P.par(qB, qC, e(ph(s2, 0, 0.85)), e(ph(s2, 0.4, 0.9)), 0);
        else if (s1 > 0) P.par(qS[3], qB, e(ph(s1, 0, 0.85)), e(ph(s1, 0.45, 0.95)), 0);
        else if (p4 > 0) P.par(qS[2], qS[3], e(ph(p4, 0, 0.85)), 1, 0);
        else if (p3 > 0) P.par(qS[1], qS[2], e(ph(p3, 0, 0.85)), 1, 0);
        else if (p2 > 0) P.par(qS[0], qS[1], e(ph(p2, 0, 0.85)), 1, 0);
        else if (p1 > 0) P.par(qFus, qS[0], e(ph(p1, 0, 0.85)), e(ph(p1, 0, 0.5)), 0);
        else if (c6 > 0) P.par(qIt[4], qFus, 1, e(ph(c6, 0.5, 0.9)), 0);
        else if (c2 > 0 || c3 > 0 || c4 > 0 || c5 > 0) P.par(qIt[k0], qIt[k0 + 1], 1, c2 > 0 && c3 === 0 ? fk : 1, 0);
        else if (c1 > 0) P.par(qPCA, qIt[0], 1, e(ph(c1, 0.35, 1)), 0);
        else P.par(qBlob, qPCA, e1, e1, 0);
        // eixos e vidro "churn"
        const rA = u(t, 'centros.1', 'linear') > 0 ? 1 - ph(c1, 0, 0.5) : 1;
        eixos.forEach((x, i) => { const a = e(ph(pE2 * 1.15, i / 9, i / 9 + 0.18)); x.visible = a > 0.01 && rA > 0.01; x.scale.setScalar(Math.max(0.01, a * rA)); });
        const ccl = (t - ini('espaco.3')) % 2600 / 2600, cxm = ccl < 0.6 ? lp(cx - RX * 1.5 - 110, cx - RX * 1.5 - 14, e(ccl / 0.6)) : lp(cx - RX * 1.5 - 14, cx - RX * 1.5 - 110, e((ccl - 0.6) / 0.4));
        vid.visible = churn.visible = pE3 > 0 && c1 === 0; vid.position.z = cz; churn.position.set(cxm, 22, cz); churn.material.opacity = ph(pE3, 0, 0.06);
        // pinos: centros que caem e andam
        const ang = (j) => { if (c1 === 0) return c0[j]; const a = CC[k0][j], b = CC[k0 + 1][j]; return [lp(a[0], b[0], fk), lp(a[1], b[1], fk)]; };
        pins.forEach((p, j) => { let q = c1 > 0 ? ang(j) : c0[j]; const fu = c6 > 0 ? e(ph(c6, 0.55, 0.95)) : 0; if (j >= 2 && j <= 3 && fu > 0) q = [lp(CC[4][j][0], U[0], fu), lp(CC[4][j][1], U[1], fu)];
          const cai = c1 > 0 ? E(ph(c1, j * 0.07, j * 0.07 + 0.35)) : 0; p.visible = cai > 0.01 && p1 === 0; p.position.set(q[0], (1 - cai) * 120, q[1]); p.scale.setScalar(1.5 * (j === 3 ? 1 - fu * 0.85 : 1)); });
        itTxt.forEach((s, k) => (s.visible = c2 > 0 && c3 === 0 && k0 === k - 0 && kI < 4.001 && (k === 3 ? kI >= 3 : k === k0)));
        itTxt.forEach((s, k) => { s.visible = c2 > 0 && c3 === 0 && (kI >= 4 ? k === 3 : k === k0); });
        // gráfico de silhueta + ponto com duas distâncias
        const gA = w('centros.3') ? E(ph(c3, 0, 0.5)) : w('centros.4') ? 1 - ph(c4, 0, 0.12) : w('centros.5') ? E(ph(c5, 0, 0.3)) : w('centros.6') ? 1 - ph(c6, 0.9, 1) : 0, hold = 1;
        bars.forEach((b, k) => { const hh = b.v * 330 * (gA > 0 ? gA : 0) * hold; S.altura(b.m, hh); b.l.visible = gA * hold > 0.1; b.m.material.color.setHex(k === kMax - 3 ? (c5 > 0 ? C.sol : C.neutro) : k === kEsc - 3 && c6 > 0.3 ? C.vital : C.neutro); });
        pouco.visible = c5 > 0.15 && c6 === 0; kTag.visible = c6 > 0.5 && p1 === 0; kTag.position.y = 70 + 3 * Math.sin(t / 500);
        const dd = c3 > 0 && c4 === 0 ? ph(c3, 0.35, 0.9) : 0, o = CC[4][2], nv = CC[4][3]; lin(lp1, [px(pi), pz(pi)], [o[0], o[1]], e(dd)); lin(lp2, [px(pi), pz(pi)], [nv[0], nv[1]], e(ph(dd, 0.2, 1)));
        lp1.visible = lp2.visible = dd > 0.02; ptM.visible = pvM.visible = dd > 0.5; ptM.position.set((px(pi) + o[0]) / 2, 14, (pz(pi) + o[1]) / 2); pvM.position.set((px(pi) + nv[0]) / 2, 14, (pz(pi) + nv[1]) / 2 + 12);
        mini.forEach((m, r) => { const a = c4 > 0 ? E(ph(c4, r * 0.18, r * 0.18 + 0.3)) * (1 - ph(c4, 0.93, 1)) : 0; m.visible = a > 0.01; m.scale.setScalar(Math.max(0.01, a)); m.rotation.y = (1 - a) * 1.2; });
        // etiquetas em branco, glifos, cartão de seis caixas, moldura sem foto
        glifos.forEach((x, k) => { x.m.visible = x.c.visible = [p1, p2, p3, p4][k] > 0.3 && (k ? s3 === 0 : s1 === 0); });
        lB.forEach((x) => { x.s.visible = s1 > 0.55 && s2 === 0; }); lC.forEach((x) => { x.s.visible = s2 > 0.5 && s3 === 0; }); lM.forEach((x) => { x.visible = s3 > 0.7 && s7 < 0.3; });
        caixas.forEach((x, k) => { const a = p5 > 0 && s1 === 0 ? E(ph(p5, 0.08 + k * 0.13, 0.22 + k * 0.13)) : 0; x.visible = a > 0.01; x.scale.setScalar(Math.max(0.01, a)); x.children[0].material.opacity = a; x.children[1].material.opacity = a; });
        const fa = p6 > 0 && s1 === 0 ? E(ph(p6, 0, 0.3)) : 0; mold.visible = fa > 0.01; mold.scale.setScalar(Math.max(0.01, fa)); mold.children.slice(4).forEach((x, i) => { x.visible = p6 > 0.45; x.scale.x = e(ph(p6, 0.45 + i * 0.1, 0.7 + i * 0.1)); });
        checks.forEach((s, k) => { s.visible = s7 < 0.3 && (s4 > 0 && s5 === 0 && s4 > 0.05 + k * 0.17 || s5 > 0); s.position.y = 8 + 3 * Math.sin(t / 600 + k); });
        pc.forEach((x, j) => { const a = s5 > 0 ? E(ph(s5, j * 0.18, j * 0.18 + 0.4)) : 0; x.p.visible = a > 0.01 && s7 < 0.3; x.l.visible = x.p.visible; x.p.position.y = (1 - a) * 90; });
        const ea = s6 > 0 ? E(ph(s6, 0, 0.3)) * (1 - ph(s7, 0, 0.3)) : 0, ee = e(ph(s6, 0.1, 0.6));
        env.visible = reg.visible = lSeg.visible = lMod.visible = ea > 0.01; env.position.set(-80, 14 + 10 * ee + 2 * Math.sin(t / 500), 150); env.rotation.y = 0.2 * Math.sin(t / 900); reg.position.set(80, 8, 150); mk.position.x = lp(-30, 22, e(ph(s6, 0.4, 0.95))) + 0; lSeg.position.set(-80, 6, 188); lMod.position.set(80, 6, 188);
        card.visible = s7 > 0; const ca = E(ph(s7, 0, 0.5)); card.scale.setScalar(Math.max(0.01, ca) * 1.6); card.position.set(0, 40 + 20 * ca, 20 + 60 * (1 - ca));
        tag.style.opacity = 1;
      },
      ancoras() { return {}; },
    };
  };
})();
