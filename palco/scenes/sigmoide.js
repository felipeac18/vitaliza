/* sigmoide.js · Aula 2 (2.3, degrau 1). O espectador entende: "a regressão logística soma pesos (efeitos em linha reta) e passa a soma por uma curva S, que
   a converte em probabilidade; os pesos são legíveis, mas uma única curva não capta o 'depende' entre grupos".
   Mapeamento: 1 ponto = 1 cliente do teste de 01/08 · x = dias ativos no mês · altura = saiu (alto, coral) ou ficou (baixo, cinza) · curva S = probabilidade de sair
   (0 a 1) · barra de peso = empurrão de uma variável na soma · marcador = a soma de um cliente · azul = recém-chegados, rosa = veteranos (ilustração, 1–2 variáveis). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.sigmoide = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, P = ctx.P.teste, d = ctx.dados.teste, n = d.n, rgb = VTZ.rgb, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp, ph = (a, a0, a1) => cl((a - a0) / (a1 - a0));
    const K = 0.5, gs = new T.Group(); g.add(gs); gs.scale.setScalar(K);
    const ids = ['pontos.1', 'pontos.2', 'pontos.3', 'pesos.1', 'pesos.2', 'limite.1', 'limite.2'], D = [5007, 5260, 7506, 9977, 9858, 8429, 9590];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), M = {}; passos.forEach((p) => (M[p.id] = p));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), all = [...Array(n).keys()];
    const s64 = atob(document.getElementById('dados-feat').textContent.trim()), by = new Uint8Array(s64.length); for (let i = 0; i < by.length; i++) by[i] = s64.charCodeAt(i);
    const F = new Float32Array(by.buffer, 0, 4 * n), dias = (i) => F[i], casa = (i) => F[n + i], xm = (v) => -140 + cl(v / 30) * 280, sig = (x) => 1 / (1 + Math.exp(-x));
    const sinal = Math.sign(ctx.dados.series.didaticos.sigmoide.coef || -1) || -1; // coeficiente negativo: mais dias ativos, menos risco
    const novo = (i) => casa(i) < 6, jx = (i, a) => (VTZ.hash(i, a) - 0.5) * 2;
    const base = () => VTZ.Q(n).todos(rgb(C.neutro), 2.4, 0);
    const qBlob = base(), qA = base(), qB = base(), qG = base(), qC = base(); VTZ.formas.nuvem(qBlob, all, [0, 30, 0], 110, 20, 40, 3);
    for (let i = 0; i < n; i++) { const x = xm(dias(i)), z = jx(i, 3) * 38, s = d.rotulo[i], gc = novo(i) ? C.p3 : C.p4;
      qA.p(i, x, 32 + jx(i, 4) * 14, z); qB.p(i, x, (s ? 62 : 7) + jx(i, 5) * 3, z).c(i, rgb(s ? C.pulso : C.neutro)); qG.p(i, x, (s ? 62 : 7) + jx(i, 5) * 3, z).c(i, rgb(gc)); qC.p(i, x, (s ? 62 : 7) + jx(i, 5) * 3, (novo(i) ? 30 : -30) + jx(i, 6) * 12).c(i, rgb(gc)); }
    [qBlob, qA, qB, qG, qC].forEach((q) => { for (let k = 0; k < q.pos.length; k++) q.pos[k] *= K; for (let i = 0; i < n; i++) q.tf[2 * i] *= K; }); VTZ.noMundo(ctx, qBlob, qA, qB, qG, qC);
    const ordem = new Float32Array(n); for (let i = 0; i < n; i++) ordem[i] = cl(dias(i) / 30);
    const regs = []; const sp = (s, cor, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); gs.add(m); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const mat = (cor) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.22), roughness: 0.5 });
    const tubo = (f, cor, rad) => { const pts = []; for (let k = 0; k <= 80; k++) { const x = -140 + k * 3.5; pts.push(new T.Vector3(x, f(x), 0)); } const m = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 100, rad || 1.5, 8), new T.MeshBasicMaterial({ color: cor })); m.userData.n = m.geometry.index.count; gs.add(m); return m; };
    const prog = (m, a) => { m.geometry.setDrawRange(0, Math.floor(m.userData.n * a / 6) * 6); m.visible = a > 0.005; };
    const yA = (x) => 7 + 55 * sig(-x / 32), yB = (x) => 7 + 55 * sig(x / 32), yN = (x) => 7 + 55 * sig(-(x + 40) / 22), yV = (x) => 7 + 55 * sig((x - 5) / 50) * 0.55;
    const cA = tubo(yA, C.texto), cB = tubo(yB, C.texto), cN = tubo(yN, C.p3, 1.2), cV = tubo(yV, C.p4, 1.2), cU = tubo((x) => 7 + 55 * sig(-(x + 15) / 34), C.texto, 1.6);
    const eixo = new T.Mesh(new T.BoxGeometry(290, 0.8, 1.6), new T.MeshBasicMaterial({ color: C.sec })); eixo.position.set(0, 0.5, 52); gs.add(eixo);
    const lEx = sp('dias ativos no mês →', hex(C.sec), 15), lSom = sp('soma dos pesos →', hex(C.sec), 15), lP1 = sp('1 = saiu', hex(C.pulso), 14), lP0 = sp('0 = ficou', '#A9B8C4', 14), lS = sp('probabilidade', hex(C.texto), 14);
    lEx.position.set(0, 4, 68); lSom.position.set(0, 4, 52); lP1.position.set(-165, 62, 0); lP0.position.set(-165, 7, 0); lS.position.set(-165, 34, 0);
    const WN = ['dias ativos', 'tempo de casa', 'dias até cobrança', 'tendência'], WV = [-0.9, 1.0, 1.6, 0.8], barras = WV.map((w, k) => { const m = new T.Mesh(new T.BoxGeometry(1, 6, 6), mat(w < 0 ? C.vital : C.pulso)); m.geometry.translate(0.5, 0, 0); m.position.set(0, 3, 62 + k * 16); gs.add(m); const l = sp(WN[k], '#EEF3F1', 12); l.position.set(-112, 8, 62 + k * 16); return { m, l, w }; });
    const marc = new T.Mesh(new T.SphereGeometry(5, 20, 14), mat(C.sol)); gs.add(marc); const vlin = new T.Mesh(new T.BoxGeometry(0.8, 1, 0.8), new T.MeshBasicMaterial({ color: C.sol })); gs.add(vlin);
    const lNov = sp('recém-chegados', hex(C.p3), 15, hex(C.p3)), lVet = sp('veteranos', hex(C.p4), 15, hex(C.p4)), lUni = sp('curva única', '#EEF3F1', 15), lEq = sp('mesmo passo a cada dia', hex(C.sol), 14, hex(C.sol));
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; ctx.el.appendChild(tag);
    const BX = (x0, z0, x1, z1) => [x0, 0, z0, x1, 78, z1];
    const bxs = [[0, BX(-170, -50, 150, 70)], [M['pesos.1'].ini, BX(-170, -50, 150, 130)], [M['limite.1'].ini, BX(-170, -50, 150, 75)], [M['limite.2'].ini, BX(-170, -55, 150, 75)]];
    const boxDe = (t) => { let k = 0; bxs.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = bxs[k][1]; if (!k) return a; const f = ez.viagem(cl((t - bxs[k][0]) / 1500)), b = bxs[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const cam = { alvo: [0, 30, 0], elev: 24, azim: -5, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    return { id: 'sigmoide', prova: 'A logística soma pesos e a curva S transforma a soma em probabilidade; só vê linha reta.', passos, cam: () => cam, ordem: { teste: ordem },
      caixa(t) { const a = boxDe(t); return new T.Box3(new T.Vector3(a[0], a[1], a[2]).multiplyScalar(K), new T.Vector3(a[3], a[4], a[5]).multiplyScalar(K)); },
      seek(t) {
        const p = (id) => u(t, id, 'linear'), e = ez.viagem, E = ez.chegada, w = (id) => t >= M[id].ini && t < M[id].fim, vis = (o, on) => { o.visible = !!on; };
        const a1 = p('pontos.1'), a2 = p('pontos.2'), a3 = p('pontos.3'), b1 = p('pesos.1'), b2 = p('pesos.2'), c1 = p('limite.1'), c2 = p('limite.2');
        const emP = t >= M['pesos.1'].ini && t < M['limite.1'].ini;
        P.u.uSpread.value = 0.35; P.ordem(ordem); P.alfa(emP ? 0.18 : 1);
        if (c2 > 0) P.par(qG, qC, e(ph(c2, 0, 0.7)), 1, 0); else if (c1 > 0) P.par(qB, qG, 1, e(ph(c1, 0, 0.35)), 0); else if (a2 > 0) P.par(qA, qB, e(ph(a2, 0, 0.8)), e(ph(a2, 0.3, 0.9)), 0); else P.par(qBlob, qA, e(ph(a1, 0, 0.8)), 1, 0);
        vis(eixo, true); vis(lEx, !emP && c2 === 0 && a1 > 0.3); vis(lSom, emP); vis(lP1, a2 > 0.4); vis(lP0, a2 > 0.4); vis(lS, a3 > 0.3 && !emP);
        // curvas: S da probabilidade (dias), S da soma (pesos), dois padrões e a curva única (limite)
        prog(cA, w('pontos.3') ? E(ph(a3, 0, 0.7)) : (t >= M['pontos.3'].fim && !emP && c1 === 0 ? 1 : 0)); prog(cB, emP ? E(ph(b1, 0, 0.12)) : 0);
        prog(cU, c1 > 0 ? E(ph(c1, 0, 0.3)) : 0); prog(cN, c1 > 0 ? E(ph(c1, 0.35, 0.65)) : 0); prog(cV, c1 > 0 ? E(ph(c1, 0.5, 0.8)) : 0);
        // pesos: as barras empurram o marcador; depois cada dia a mais move o mesmo passo
        let sx = 0; barras.forEach((b, k) => { const a = emP ? E(ph(b1, 0.15 + k * 0.17, 0.3 + k * 0.17)) : 0; b.m.scale.x = Math.max(0.01, Math.abs(b.w) * 30 * a); b.m.position.x = b.w < 0 ? -Math.abs(b.w) * 30 * a : 0; b.m.visible = emP && a > 0.01; b.l.visible = emP && a > 0.2; sx += b.w * 30 * a; });
        const pulso = w('pesos.2') ? ph(b2, 0.05, 0.3) * (1 - ph(b2, 0.85, 1)) : 0, pas = w('pesos.2') ? [0, 1, 2, 1, 0].map((_, i) => 0).length : 0; void pas;
        const passo = w('pesos.2') ? Math.floor(e(ph(b2, 0.25, 0.8)) * 3.999) : 0, sm = (w('pesos.2') || b2 > 0) && t < M['limite.1'].ini ? sx - 24 * (b2 >= 1 ? 3 : passo + 0.5 * (Math.sin(ph(b2, 0.25, 0.8) * 3 * Math.PI - Math.PI / 2) * 0.5 + 0.5)) : sx;
        const mx = Math.max(-140, Math.min(140, sm)); marc.position.set(mx, yB(mx) + 7, 0); vis(marc, emP); vlin.visible = emP; vlin.scale.y = yB(mx); vlin.position.set(mx, yB(mx) / 2, 0); barras[0].m.scale.y = 1 + 0.6 * pulso; marc.scale.setScalar(1 + 0.2 * Math.sin(t / 250));
        vis(lEq, w('pesos.2') && b2 > 0.3); lEq.position.set(mx, yB(mx) + 22, 0);
        vis(lNov, c2 > 0.4); lNov.position.set(-75, 88, 34); vis(lVet, c2 > 0.4); lVet.position.set(75, 88, -34); vis(lUni, c1 > 0.4 && c2 === 0); lUni.position.set(40, 82, 0);
        VTZ.txt(tag, 'ilustração com ' + (c1 > 0 ? '2 variáveis' : emP ? '4 variáveis' : '1 variável'));
      },
      ancoras() { return {}; },
    };
  };
})();
