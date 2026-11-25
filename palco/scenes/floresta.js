/* floresta.js · Aula 2 (2.3, degrau 3). O espectador entende: "uma floresta são muitas árvores pequenas, cada uma com seu saco sorteado de pessoas e seu leque sorteado
   de variáveis; na hora de prever todas votam e a nota é a média, que é mais estável que a de uma árvore só".
   Mapeamento: 1 árvore pequena = 1 das 30 árvores da floresta (ilustração) · pilha de pontos ao pé = o saco de pessoas sorteadas daquela árvore (1 ponto = 1 cliente do teste) ·
   leque de fichas = as poucas variáveis sorteadas · esfera = a nota que a árvore dá a C1 · coluna de esferas = quantas árvores deram essa nota · marcador sol = a média. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.floresta = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, P = ctx.P.teste, d = ctx.dados.teste, n = d.n, rgb = VTZ.rgb, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp, ph = (a, a0, a1) => cl((a - a0) / (a1 - a0));
    const K = 0.5, gs = new T.Group(); g.add(gs); gs.scale.setScalar(K);
    const ids = ['amostras.1', 'amostras.2', 'amostras.3', 'voto_c1.1', 'voto_c1.2'], D = [3340, 5691, 10572, 8459, 5557];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), M = {}; passos.forEach((p) => (M[p.id] = p));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), NT = 30, notas = ctx.dados.series.didaticos.floresta.c1_notas.slice(0, NT), all = [...Array(n).keys()];
    const gx = (k) => -125 + (k % 6) * 50, gz = (k) => -85 + Math.floor(k / 6) * 40, cor = (k) => new T.Color().setHSL((k * 0.137) % 1, 0.62, 0.58);
    // sacos de pessoas: cada cliente cai no primeiro saco que o sorteou; o resto fica fora da cena
    const dono = new Int8Array(n).fill(-1), cont = new Array(NT).fill(0); for (let i = 0; i < n; i++) for (let k = 0; k < NT; k++) if (VTZ.hash(i, 50 + k) < 0.034) { dono[i] = k; break; }
    const qBlob = VTZ.Q(n).todos(rgb(C.neutro), 0, 0), qBag = VTZ.Q(n); for (let i = 0; i < n; i++) { const k = dono[i]; if (k < 0) { qBag.p(i, 0, 0, 0).t(i, 0, 0); qBlob.p(i, 0, 0, 0); continue; } const j = cont[k]++;
      qBag.p(i, gx(k) + ((j % 8) - 3.5) * 2.6, 1 + Math.floor(j / 8) * 2.6, gz(k) + 14 + (VTZ.hash(i, 3) - 0.5) * 3).c(i, rgb(d.rotulo[i] ? C.pulso : C.neutro)).t(i, 2.2, 0); qBlob.p(i, gx(k), 14, gz(k)); }
    [qBlob, qBag].forEach((q) => { for (let k = 0; k < q.pos.length; k++) q.pos[k] *= K; for (let i = 0; i < n; i++) q.tf[2 * i] *= K; }); VTZ.noMundo(ctx, qBlob, qBag);
    const ordem = new Float32Array(n); for (let i = 0; i < n; i++) ordem[i] = dono[i] < 0 ? 0 : dono[i] / NT;
    const regs = []; const sp = (s, cor2, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor2; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); gs.add(m); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const mat = (c2, em) => new T.MeshStandardMaterial({ color: c2, emissive: new T.Color(c2).multiplyScalar(em == null ? 0.22 : em), roughness: 0.5 });
    const arvores = [...Array(NT).keys()].map((k) => { const gr = new T.Group(), c2 = cor(k); const tr = new T.Mesh(new T.CylinderGeometry(1.4, 1.8, 9, 8), mat(0x8a6a4a)); tr.position.y = 4.5; const co = new T.Mesh(new T.ConeGeometry(8, 18, 10), mat(c2.getHex())); co.position.y = 17; gr.add(tr, co, S.sombra(10)); gs.add(gr); return gr; });
    const sacos = [...Array(NT).keys()].map((k) => { const m = new T.Mesh(new T.SphereGeometry(12, 14, 10), new T.MeshStandardMaterial({ color: 0xc9a46a, transparent: true, opacity: 0.35, roughness: 0.8 })); m.scale.set(1, 0.55, 0.8); m.position.set(gx(k), 6, gz(k) + 14); gs.add(m); return m; });
    const fichas = []; for (let k = 0; k < NT; k++) for (let j = 0; j < 3; j++) { const m = new T.Mesh(new T.BoxGeometry(2.6, 6, 0.8), mat([C.p3, C.vital, C.sol, C.p2][(k + j * 3) % 4])); gs.add(m); fichas.push({ m, k, j }); }
    const pino = S.pino(C.pulso); pino.position.set(0, 0, 118); pino.scale.setScalar(1.5); gs.add(pino); const lC1 = sp('C1', '#EEF3F1', 15, hex(C.pulso)); lC1.position.set(-40, 24, 118);
    const lo = Math.min(...notas), hi = Math.max(...notas), NB = 10, bw = (hi - lo + 1e-9) / NB, bin = (v) => Math.min(NB - 1, Math.floor((v - lo) / bw)), bx = (b) => (b - (NB - 1) / 2) * 17, media = notas.reduce((a, b) => a + b, 0) / notas.length;
    const pos = {}, alt = notas.map((v, k) => { const b = bin(v); pos[b] = (pos[b] || 0) + 1; return { b, h: pos[b] }; });
    const bolas = notas.map((v, k) => { const m = new T.Mesh(new T.SphereGeometry(3.8, 12, 8), mat(cor(k).getHex(), 0.3)); gs.add(m); return m; });
    const mk = new T.Mesh(new T.ConeGeometry(4, 9, 3), mat(C.sol, 0.5)); mk.rotation.x = Math.PI; gs.add(mk); const mkl = new T.Mesh(new T.BoxGeometry(1, 46, 1), new T.MeshBasicMaterial({ color: C.sol })); gs.add(mkl); const lMed = sp('média', hex(C.sol), 13, hex(C.sol));
    const eixo = new T.Mesh(new T.BoxGeometry(NB * 17 + 10, 0.8, 1.6), new T.MeshBasicMaterial({ color: C.sec })); eixo.position.set(0, 0.5, 118); gs.add(eixo); const lN = sp('nota de cada árvore →', hex(C.sec), 13); lN.position.set(0, 3, 134);
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; tag.textContent = 'ilustração: 30 árvores, 4 variáveis'; ctx.el.appendChild(tag);
    const BX = (x0, z0, x1, z1, y) => [x0, 0, z0, x1, y || 40, z1];
    const bxs = [[0, BX(-70, -30, 70, 40)], [M['amostras.2'].ini, BX(-150, -100, 150, 60)], [M['amostras.3'].ini, BX(-150, -100, 60, 0)], [M['voto_c1.1'].ini, BX(-150, -40, 150, 140, 80)]];
    const boxDe = (t) => { let k = 0; bxs.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = bxs[k][1]; if (!k) return a; const f = ez.viagem(cl((t - bxs[k][0]) / 1500)), b = bxs[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const cam = { alvo: [0, 10, 0], elev: 42, azim: -4, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    return { id: 'floresta', prova: 'A média de muitas árvores, cada uma com seu sorteio, é mais estável que uma árvore só.', passos, cam: () => cam, ordem: { teste: ordem },
      caixa(t) { const a = boxDe(t); return new T.Box3(new T.Vector3(a[0], a[1], a[2]).multiplyScalar(K), new T.Vector3(a[3], a[4], a[5]).multiplyScalar(K)); },
      seek(t) {
        const p = (id) => u(t, id, 'linear'), e = ez.viagem, E = ez.chegada, vis = (o, on) => { o.visible = !!on; };
        const a1 = p('amostras.1'), a2 = p('amostras.2'), a3 = p('amostras.3'), v1 = p('voto_c1.1'), v2 = p('voto_c1.2');
        arvores.forEach((a, k) => { const m = e(ph(a1, 0.05 + (k % 7) * 0.02, 0.85)), cx2 = lp(0, gx(k), m), cz2 = lp(0, gz(k), m); a.position.set(cx2, 0, cz2); a.scale.setScalar(lp(2.4, 1, m) * (1 + 0.04 * Math.sin(t / 500 + k))); a.rotation.y = 0.15 * Math.sin(t / 900 + k); S.alfa(a, 1 - 0.65 * ph(v1, 0, 0.25)); a.visible = k === 0 || a1 > 0.1; });
        P.u.uSpread.value = 0.4; P.ordem(ordem); P.alfa(a2 > 0 ? (v1 > 0 ? 0.55 : 1) : 0); P.par(qBlob, qBag, e(ph(a2, 0.1, 0.9)), 1, 0);
        sacos.forEach((m, k) => { const a = E(ph(a3, k * 0.012, 0.25 + k * 0.012)) * (a3 > 0 ? 1 : 0); vis(m, a > 0.01); m.scale.set(a, 0.55 * a, 0.8 * a); });
        fichas.forEach((o) => { const a = E(ph(a2 > 0 ? a2 : 0, 0.5 + o.j * 0.1, 0.9)), ang = (o.j - 1) * 0.5 + 0.1 * Math.sin(t / 700 + o.k) * (a3 > 0 ? 1 : 0); vis(o.m, a > 0.01); o.m.scale.setScalar(Math.max(0.01, a)); o.m.position.set(gx(o.k) + 14 + Math.sin(ang) * 6, 4 + Math.cos(ang) * 2, gz(o.k) + 14 - o.j * 2.4); o.m.rotation.z = -ang; });
        // voto: cada árvore lança sua nota sobre C1; as notas assentam num histograma e a média aparece
        vis(pino, v1 > 0); vis(lC1, v1 > 0.1); vis(eixo, v1 > 0); vis(lN, v1 > 0.3);
        bolas.forEach((m, k) => { const a = v1 > 0 ? ph(v1, k * 0.026, k * 0.026 + 0.2) : 0, ba = alt[k], tx = bx(ba.b), ty = 5 + (ba.h - 1) * 8; vis(m, a > 0.001);
          const sx = gx(k), sz = gz(k); m.position.set(lp(sx, tx, e(a)), lp(34, ty, a * a) + 40 * Math.sin(a * Math.PI), lp(sz, 112, e(a))); });
        const mm = v2 > 0 ? e(ph(v2, 0.15, 0.7)) : 0, mxp = (media - lo) / bw - 0.5; mk.position.set(bx(0) + mxp * 17, lp(80, 52, mm), 112); mkl.position.set(mk.position.x, 24, 112); vis(mk, v2 > 0.05); vis(mkl, mm > 0.5); mkl.scale.y = Math.max(0.01, mm); vis(lMed, mm > 0.6); lMed.position.set(mk.position.x, 74, 112);
      },
      ancoras() { return {}; },
    };
  };
})();
