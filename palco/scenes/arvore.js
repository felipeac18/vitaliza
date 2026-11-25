/* arvore.js · Aula 2 (2.3, degrau 2). O espectador entende: "a árvore separa as pessoas por perguntas de sim ou não, escolhendo a que menos deixa
   misturado; a nota de cada folha é a fração de quem saiu ali; combina variáveis nos galhos; funda demais, decora o passado e erra o futuro".
   Mapeamento: 1 ponto = 1 cliente do teste (coral = saiu, cinza = ficou) · plataforma = um nó da árvore (largura ∝ pessoas) · vidro = a pergunta ·
   barra de mistura = 2·p·(1−p) do nó · cor da folha = taxa de saída (verde → coral) · esfera sol = cliente do futuro (ilustração: 4 variáveis, profundidade 3). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.arvore = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, P = ctx.P.teste, d = ctx.dados.teste, n = d.n, rgb = VTZ.rgb, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp, ph = (a, a0, a1) => cl((a - a0) / (a1 - a0));
    const K = 0.5, gs = new T.Group(); g.add(gs); gs.scale.setScalar(K);
    const ids = ['raiz.1', 'raiz.2', 'raiz.3', 'nivel3.1', 'folhas.1', 'folhas.2', 'sobreajuste.1'], D = [3727, 9411, 11226, 5989, 4560, 6197, 11747];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), M = {}; passos.forEach((p) => (M[p.id] = p));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), all = [...Array(n).keys()], mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
    const nos = ctx.dados.series.didaticos.arvore.nos, VAR = { tempo_casa_meses: 1, dias_ate_renovacao: 2, dias_ativos_mes: 0, tendencia: 3 };
    const s64 = atob(document.getElementById('dados-feat').textContent.trim()), by = new Uint8Array(s64.length); for (let i = 0; i < by.length; i++) by[i] = s64.charCodeAt(i);
    const F = new Float32Array(by.buffer, 0, 4 * n), val = (i, v) => F[VAR[v] * n + i];
    // layout da árvore: profundidade, posição x (folhas em ordem), plataforma com largura ∝ pessoas
    const dep = [], xs = []; let nf = 0; (function rec(k, dd) { dep[k] = dd; if (nos[k].var) { rec(nos[k].esq, dd + 1); rec(nos[k].dir, dd + 1); xs[k] = (xs[nos[k].esq] + xs[nos[k].dir]) / 2; } else xs[k] = (nf++ - 3) * 46; })(0, 0);
    const py = (k) => (3 - dep[k]) * 56, wd = (k) => Math.max(24, Math.sqrt(nos[k].n) * 1.9), nodeOf = (i, L) => { let k = 0, dd = 0; while (nos[k].var && dd < L) { k = val(i, nos[k].var) <= nos[k].lim ? nos[k].esq : nos[k].dir; dd++; } return k; };
    const qL = [0, 1, 2, 3].map((L) => { const q = VTZ.Q(n), by2 = {}; for (let i = 0; i < n; i++) { const k = nodeOf(i, L); (by2[k] || (by2[k] = [])).push(i); }
      for (const k in by2) { const ix = by2[k], w = wd(+k) - 4, h = 24, cols = Math.max(1, Math.ceil(Math.sqrt(ix.length * w / h))), rows = Math.ceil(ix.length / cols); ix.forEach((i, j) => q.p(i, xs[k] - w / 2 + (j % cols + 0.5) * w / cols, py(+k) + 3, -h / 2 + (Math.floor(j / cols) + 0.5) * h / rows)); }
      for (let i = 0; i < n; i++) q.c(i, rgb(d.rotulo[i] ? C.pulso : C.neutro)).t(i, 1.9, 0); return q; });
    const qLeaf = qL[3].copia(); for (let i = 0; i < n; i++) { const tx = nos[nodeOf(i, 3)].taxa; qLeaf.c(i, mix(rgb(C.vital), rgb(C.pulso), cl((tx - 0.03) / 0.17))); }
    // sobreajuste: cada folha vira várias folhas minúsculas (cortes extras por hash), em duas fileiras abaixo
    const tiny = {}, qO = qL[3].copia(), cor3 = new Map(); let nt = 0;
    for (let i = 0; i < n; i++) { const k = nodeOf(i, 3), key = k + ':' + Math.floor(VTZ.hash(Math.floor(val(i, 'tendencia') * 40) + 7 * Math.floor(val(i, 'dias_ativos_mes')), k) * 9); (tiny[key] || (tiny[key] = [])).push(i); }
    const keys = Object.keys(tiny).sort(); keys.forEach((kk, j) => { const ix = tiny[kk], col = j % 20, fila = Math.floor(j / 20), m = ix.reduce((a, i) => a + d.rotulo[i], 0) / ix.length; cor3.set(kk, m); const x = -150 + col * 15.8, z = -34 + fila * 26 * 0 + (j % 2) * 0, cols = 6;
      ix.forEach((i, r) => qO.p(i, x + ((r % cols) - 2.5) * 2, -62 + Math.floor(r / cols) * 2, -30 + fila * 24)); nt++; });
    [...qL, qLeaf, qO].forEach((q) => { for (let k = 0; k < q.pos.length; k++) q.pos[k] *= K; for (let i = 0; i < n; i++) q.tf[2 * i] *= K; });
    const qBlob = VTZ.Q(n).todos(rgb(C.neutro), 1.9 * K, 0); VTZ.formas.nuvem(qBlob, all, [0, 170, 0], 50, 12, 20, 3); qBlob.todos(rgb(C.neutro), 1.9 * K, 0); for (let k = 0; k < qBlob.pos.length; k++) qBlob.pos[k] *= K; VTZ.noMundo(ctx, qBlob, ...qL, qLeaf, qO);
    const ordem = new Float32Array(n); for (let i = 0; i < n; i++) ordem[i] = cl(VTZ.hash(i, 2));
    const regs = []; const sp = (s, cor, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); gs.add(m); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const mat = (cor, em) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(em == null ? 0.2 : em), roughness: 0.5 });
    const plat = nos.map((o, k) => { const m = new T.Mesh(new T.BoxGeometry(wd(k), 2, 26), mat(0x35506a)); m.position.set(xs[k], py(k), 0); gs.add(m); return m; });
    const arest = []; nos.forEach((o, k) => { if (o.var) [o.esq, o.dir].forEach((c) => { const m = new T.Mesh(new T.BoxGeometry(1, 1.4, 1.4), mat(C.sec, 0.1)); const a = new T.Vector3(xs[k], py(k), 0), b = new T.Vector3(xs[c], py(c), 0), v = b.clone().sub(a); m.scale.x = v.length(); m.position.copy(a.clone().add(b).multiplyScalar(0.5)); m.rotation.z = Math.atan2(v.y, v.x); gs.add(m); arest.push({ m, k, c }); }); });
    const vid = S.vidro(48, 44, C.sol); vid.position.set(0, py(0) + 1, 0); gs.add(vid); const lq = sp(String(VTZ.num('deriv.arvore.raiz.pergunta', 'tempo de casa ≤ 12')), hex(C.sol), 12, hex(C.sol)); lq.position.set(0, py(0) + 48, 0);
    const mis = [0, 1, 8].map((k) => { const m = S.pilar(8, 8, C.sol); m.position.set(xs[k] + wd(k) / 2 + 8, py(k), 0); gs.add(m); const p = nos[k].taxa; return { m, k, h: 2 * p * (1 - p) * 220 }; }); const lMis = sp('mistura', hex(C.sol), 13); lMis.position.set(xs[0] + wd(0) / 2 + 8, py(0) + 70, 0);
    const lf = nos.map((o, k) => (o.var ? null : (() => { const l = sp(VTZ.fmtNum(o.taxa * 100, { dec: 0 }) + '%', '#EEF3F1', 15); l.position.set(xs[k], py(k) + 22, 0); return l; })()));
    const tp = keys.map((kk, j) => { const m = new T.Mesh(new T.BoxGeometry(13, 1.5, 22 * 0.9), mat(cor3.get(kk) > 0.5 ? C.pulso : cor3.get(kk) > 0.08 ? C.sol : C.neutro, 0.12)); m.position.set(-150 + (j % 20) * 15.8, -64, -30 + Math.floor(j / 20) * 24); gs.add(m); return m; });
    const fut = [...Array(28).keys()].map((k) => { const m = new T.Mesh(new T.SphereGeometry(3, 12, 8), mat(0xffffff, 0.3)); gs.add(m); const j = Math.floor(VTZ.hash(k, 11) * keys.length); return { m, j, ruim: VTZ.hash(k, 12) < 0.45 }; });
    const lPas = sp('passado: decorado', hex(C.neutro), 14), lFut = sp('futuro: erra', hex(C.pulso), 14, hex(C.pulso));
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; tag.textContent = 'ilustração com 4 variáveis, profundidade 3'; ctx.el.appendChild(tag);
    const BX = (x0, y0, x1, y1) => [x0, y0, -30, x1, y1, 30];
    const bxs = [[0, BX(-110, 100, 110, 190)], [M['raiz.2'].ini, BX(-135, 40, 135, 200)], [M['nivel3.1'].ini, BX(-165, -10, 165, 215)], [M['sobreajuste.1'].ini, BX(-165, -75, 165, 190)]];
    const boxDe = (t) => { let k = 0; bxs.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = bxs[k][1]; if (!k) return a; const f = ez.viagem(cl((t - bxs[k][0]) / 1500)), b = bxs[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const cam = { alvo: [0, 100, 0], elev: 14, azim: -4, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    return { id: 'arvore', prova: 'A árvore pergunta, separa e combina variáveis; funda demais, decora o passado e erra o futuro.', passos, cam: () => cam, ordem: { teste: ordem },
      caixa(t) { const a = boxDe(t); return new T.Box3(new T.Vector3(a[0], a[1], a[2]).multiplyScalar(K), new T.Vector3(a[3], a[4], a[5]).multiplyScalar(K)); },
      seek(t) {
        const p = (id) => u(t, id, 'linear'), e = ez.viagem, E = ez.chegada, vis = (o, on) => { o.visible = !!on; };
        const r1 = p('raiz.1'), r2 = p('raiz.2'), r3 = p('raiz.3'), n3 = p('nivel3.1'), f1 = p('folhas.1'), f2 = p('folhas.2'), so = p('sobreajuste.1');
        P.u.uSpread.value = 0.4; P.ordem(ordem); P.alfa(1);
        if (so > 0) P.par(qL[3], qO, e(ph(so, 0.05, 0.5)), 1, 0); else if (f1 > 0) P.par(qL[3], qLeaf, 1, e(ph(f1, 0, 0.6)), 0); else if (n3 > 0) P.par(n3 < 0.5 ? qL[1] : qL[2], n3 < 0.5 ? qL[2] : qL[3], 1, 1, 0);
        else if (r2 > 0) P.par(qL[0], qL[1], e(ph(r2, 0.15, 0.7)), 1, 0); else P.par(qBlob, qL[0], e(ph(r1, 0, 0.8)), 1, 0);
        if (n3 > 0 && so === 0 && f1 === 0) { const a = e(ph(n3, 0, 0.45)), b = e(ph(n3, 0.5, 0.95)); P.par(a < 1 ? qL[1] : qL[2], a < 1 ? qL[2] : qL[3], a < 1 ? a : b, 1, 0); }
        const lvl = (L) => (L === 0 ? 1 : L === 1 ? E(ph(r1, 0.6, 1)) * 0 + (r2 > 0 ? E(ph(r2, 0, 0.3)) : 0) : L === 2 ? (n3 > 0 ? E(ph(n3, 0, 0.3)) : 0) : (n3 > 0 ? E(ph(n3, 0.45, 0.8)) : 0));
        nos.forEach((o, k) => { const a = lvl(Math.min(3, dep[k])); plat[k].visible = a > 0.02 || k === 0; plat[k].scale.set(Math.max(0.01, k ? a : 1), 1, Math.max(0.01, k ? a : 1)); });
        arest.forEach((a) => { const l = lvl(dep[a.c]); a.m.visible = l > 0.05; a.m.scale.y = a.m.scale.z = 1; });
        vis(vid, r1 > 0 && t < M['nivel3.1'].ini); vid.scale.y = Math.max(0.01, E(ph(r1, 0.4, 0.9))); vis(lq, r1 > 0.5 && t < M['nivel3.1'].ini);
        const mA = t >= M['raiz.3'].ini && t < M['nivel3.1'].ini; mis.forEach((m, j) => { const a = mA ? E(ph(r3, 0.08 + j * 0.15, 0.4 + j * 0.15)) : 0; S.altura(m.m, m.h * a); m.m.material.color.setHex(j === 0 ? C.neutro : j === 1 ? C.pulso : C.vital); }); vis(lMis, mA && r3 > 0.1);
        nos.forEach((o, k) => { if (lf[k]) { vis(lf[k], f1 > 0.3 && so === 0); lf[k].position.y = py(k) + 22 + 2 * Math.sin(t / 400 + k); } });
        const cam3 = f2 > 0 && so === 0; [0, 1, 2, 3].forEach((k, j) => { const on = cam3 ? E(ph(f2, j * 0.15, 0.3 + j * 0.15)) : 0; plat[k].material.color.setHex(on > 0.5 ? C.sol : 0x35506a); plat[k].material.emissive.setHex(on > 0.5 ? 0x665520 : 0x070d14); });
        arest.forEach((a) => { const on = cam3 && [[0, 1], [1, 2], [2, 3]].some((q) => q[0] === a.k && q[1] === a.c) && f2 > 0.2; a.m.material.color.setHex(on ? C.sol : C.sec); a.m.scale.y = a.m.scale.z = on ? 2.4 : 1; });
        // sobreajuste: folhas minúsculas, o futuro cai e erra
        const sA = E(ph(so, 0.1, 0.45)); tp.forEach((m, j) => { vis(m, so > 0.1); m.scale.set(1, Math.max(0.01, sA), Math.max(0.01, sA)); }); vis(lPas, so > 0.4); lPas.position.set(-100, -48, 0); vis(lFut, so > 0.6); lFut.position.set(95, 4, 0);
        fut.forEach((o, k) => { const a = ph(so, 0.5 + k * 0.012, 0.75 + k * 0.012), x = -150 + (o.j % 20) * 15.8, tz = -30 + Math.floor(o.j / 20) * 24; o.m.visible = so > 0.5 && a > 0; o.m.position.set(x, lp(30, -58, e(a)) + 4 * Math.abs(Math.sin(a * 6)) * (1 - a), tz); o.m.material.color.setHex(o.ruim && a >= 1 ? C.pulso : 0xffffff); o.m.scale.setScalar(o.ruim && a >= 1 ? 1.5 : 1); });
        nos.forEach((o, k) => { if (so > 0.15) { plat[k].visible = plat[k].visible && so < 0.15; } }); if (so > 0.15) arest.forEach((a) => (a.m.visible = false)); mis.forEach((m) => { if (so > 0) m.m.visible = false; });
      },
      ancoras() { return {}; },
    };
  };
})();
