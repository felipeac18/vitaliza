/* v_formula32.js · parte de VTZ.cenas.formula = (cap. 3.2: termos, c2_conta, c3_conta). O espectador entende: "ganho de contatar =
   p × u × V − custo: p vem do score, u do experimento (fração evitada), V do LTV de 12 meses vezes a persistência; para C2 dá positivo
   (desafio), para C3 o u é negativo (silêncio)".
   Mapeamento: equação no alto (termo aceso = o que a fala explica) · régua = de onde vem p · duas grades de 100 que encolhem = u
   (controle × desafio; verdes = saídas evitadas) · 12 tijolos = margem de cada mês do LTV (encolhem com o churn k); parte translúcida =
   o que a persistência φ [H] não garante · pilares sólidos = V do mensal e do anual · moedas = custo (canal + fadiga) · pino = cliente;
   100 pessoinhas como C2, verdes = p × u (o incremental). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const L = [...Array(13).keys()].map((k) => ['termos.' + (k + 1), k === 1 ? 3200 : 2400]).concat([['c2_conta.1', 2600], ['c2_conta.2', 2400], ['c2_conta.3', 2600], ['c3_conta.1', 2600], ['c3_conta.2', 2000], ['c3_conta.3', 2200]]);
  let st = null;
  VTZ.f32 = { passos: L, seek(t, ctx, passos, u) { (st || (st = init(ctx, passos, u))).seek(t); }, caixa(t, passos) { return VTZ.av.caixa(t, passos); },
    cam(t, passos) { return VTZ.av.cam(t, passos, { alvo: [0, 0, 0], elev: 26, azim: -4, dist: 400, fov: 30 }); } };
  function init(ctx, passos, u) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, I = ctx.P.icones, AV = VTZ.av, rgb = VTZ.rgb, pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ja = (id, t) => (t >= pp[id].ini ? 1 : 0);
    const N = { u: VTZ.num('deriv.u_rel_desafio_mensal', 0.24), ltv: VTZ.num('threshold.ltv.mensal_mix_brl', 259), lta: VTZ.num('threshold.ltv.anual_mix_brl', 207), k: VTZ.num('threshold.ltv.k_mensal', 0.07),
      phi: VTZ.num('threshold.valor_reter.phi', 0.5), V1: VTZ.num('threshold.valor_reter.P1_mix_brl', 130), V2: VTZ.num('threshold.valor_reter.P2_mix_brl', 104), cu: VTZ.num('threshold.cobertura.custo_falso_positivo_brl', 0.51),
      p2: VTZ.num('clientes.lista.1.score', 0.27), v2: VTZ.num('clientes.lista.1.valor_reter_brl', 124), g2: VTZ.num('clientes.lista.1.ganho_esperado_brl', 7.4), p3: VTZ.num('clientes.lista.2.score', 0.32), v3: VTZ.num('clientes.lista.2.valor_reter_brl', 119),
      s0: VTZ.num('deriv.mensal_sem_contato_100', 14.6), s1: VTZ.num('deriv.mensal_com_contato_100', 11.1) };
    const Z = 260, mat = (cor, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.14), roughness: 0.45, transparent: true, opacity: op == null ? 1 : op });
    // equação (DOM, alto do palco)
    const D = VTZ.d2(ctx), eq = D.el('', { left: '0px', top: '0px', width: '1228px', textAlign: 'center', font: '800 64px/76px var(--fm)', color: 'var(--sec)' });
    const termos = ['p', 'u', 'V', 'custo', 'ganho'];
    eq.innerHTML = '<span data-t="ganho">ganho</span> = <span data-t="p">p</span> × <span data-t="u">u</span> × <span data-t="V">V</span> − <span data-t="custo">custo</span>';
    const sp = {}; eq.querySelectorAll('span').forEach((e) => { sp[e.dataset.t] = e; e.style.cssText = 'display:inline-block;padding:0 12px;border-radius:12px;position:relative'; const v = document.createElement('small'); v.style.cssText = 'position:absolute;left:50%;transform:translateX(-50%);white-space:nowrap;top:78px;font:700 30px/36px var(--f);color:var(--texto)'; e.appendChild(v); e._v = v; });
    const H = D.el('[H]', { left: '0px', top: '0px', font: '800 30px/34px var(--f)', color: '#07111C', background: '#FFD25E', padding: '2px 10px', borderRadius: '8px' });
    // 3D (z = 260): régua de p, grades de u, tijolos do LTV, pilares de V, moedas do custo, pinos
    const barra = new T.Mesh(new T.BoxGeometry(160, 2, 6), mat(C.borda)); barra.position.set(0, 1, Z); g.add(barra); const mk = S.vidro(10, 20, C.sol); g.add(mk);
    const tk = [0, 0.2, 0.4, 0.6].map((v) => { const s = AV.sprite(VTZ.fmtNum(v, { dec: 1 }), '#A9B8C4', 7); s.position.set(-80 + v / 0.6 * 160, 8, Z + 8); g.add(s); return s; });
    const qA = AV.sumir(VTZ.Q(I.n), 0, I.n); AV.grade(qA, 0, -90, Z - 30, 7, rgb(C.neutro), 5); AV.grade(qA, 100, 20, Z - 30, 7, rgb(C.neutro), 5);
    const pz = (k, n0) => Math.round(k * (99 / n0) + 2), n0 = Math.ceil(N.s0); for (let k = 0; k < n0; k++) { qA.c(pz(k, n0), rgb(C.pulso)); qA.c(100 + pz(k, n0), k < Math.round(N.s1) ? rgb(C.pulso) : rgb(C.vital)); }
    const qU = qA.copia(); for (let i = 0; i < 200; i++) { const x = qA.pos[i * 3], z = qA.pos[i * 3 + 2]; qU.p(i, x * 0.4 + (i < 100 ? -30 : 30), 0, Z + (z - Z) * 0.4); }
    const qC2 = AV.sumir(VTZ.Q(I.n), 0, I.n); AV.grade(qC2, 0, -36, Z - 30, 8, rgb(C.neutro), 6); const nG = Math.round(N.p2 * N.u * 100); for (let k = 0; k < Math.max(1, nG); k++) qC2.c(pz(k, Math.max(1, nG)), rgb(C.vital));
    VTZ.noMundo(ctx, qA, qU, qC2);
    const U = 1.6, soma = [...Array(12).keys()].reduce((a, m) => a + Math.pow(1 - N.k, m), 0), m0 = N.ltv / soma;
    const tij = [...Array(12).keys()].map((m) => { const h = (m0 * Math.pow(1 - N.k, m)) / U, gr = new T.Group(); gr.position.set(-90 + m * 10, 0, Z); g.add(gr);
      const so = new T.Mesh(new T.BoxGeometry(8, h * N.phi, 8).translate(0, h * N.phi / 2, 0), mat(C.dinheiro)); const tr = new T.Mesh(new T.BoxGeometry(8, h * (1 - N.phi), 8).translate(0, h * N.phi + h * (1 - N.phi) / 2, 0), mat(C.dinheiro));
      gr.add(so, tr); return { gr, so, tr }; });
    const anual = S.pilar(12, 12, C.p3); anual.position.set(60, 0, Z); g.add(anual); const pV1 = S.pilar(16, 16, C.dinheiro), pV2 = S.pilar(16, 16, C.p3); pV1.position.set(-20, 0, Z + 30); pV2.position.set(20, 0, Z + 30); g.add(pV1, pV2);
    const moedas = ['canal', 'fadiga'].map((s, j) => { const gr = new T.Group(); const m = new T.Mesh(new T.CylinderGeometry(6, 6, 2, 24), mat(C.pulso)); gr.add(m); const l = AV.sprite(s, '#EEF3F1', 7); l.position.y = 10; gr.add(l); gr.position.set(-14 + j * 28, 2, Z); g.add(gr); return gr; });
    const pinos = [C.pulso, C.pulso, C.pulso].map((cor, j) => { const p = S.pino(cor); p.scale.setScalar(1.2); g.add(p); const s = AV.sprite('C' + (j + 1), '#EEF3F1', 10); s.position.y = 36; p.add(s); return p; });
    const tro = AV.sprite('desafio ✓', '#1FD69B', 12); g.add(tro); const sil = AV.sprite('silêncio', '#FF7563', 12); g.add(sil);
    const c0 = { alvo: [0, 0, 0], elev: 26, azim: -4, dist: 400, fov: 30 }, set = (id, b) => { pp[id].bx = b; pp[id].cam = c0; };
    for (let k = 1; k <= 13; k++) set('termos.' + k, [-100, 0, Z - 40, 100, 30, Z + 40]); set('termos.3', [-90, 0, Z - 20, 90, 20, Z + 20]); set('termos.4', [-95, 0, Z - 36, 95, 10, Z + 50]);
    ['termos.6', 'termos.7', 'termos.8', 'termos.9', 'termos.10', 'termos.11'].forEach((id) => set(id, [-100, 0, Z - 10, 80, 140, Z + 40])); set('termos.12', [-60, 0, Z - 20, 60, 30, Z + 20]); set('termos.13', [-60, 0, Z - 20, 60, 30, Z + 20]);
    ['c2_conta.1', 'c2_conta.2', 'c3_conta.1', 'c3_conta.2', 'c3_conta.3'].forEach((id) => set(id, [-80, 0, Z - 30, 80, 50, Z + 30])); set('c2_conta.3', [-45, 0, Z - 36, 45, 10, Z + 70]);
    return { seek(t) {
      const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
      [barra, mk, anual, pV1, pV2, tro, sil, ...tk, ...moedas, ...pinos, ...tij.map((x) => x.gr)].forEach((o) => vis(o, 0)); I.alfa(0);
      // equação: escreve termo a termo (termos.2), acende o termo da fala
      const ke = u(t, 'termos.1'), kw = u(t, 'termos.2', 'linear'); D.mostra(eq, ke);
      const ordem = ['ganho', 'p', 'u', 'V', 'custo'], vale = (k) => (t >= pp['termos.3'].ini ? 1 : t >= pp['termos.2'].ini ? VTZ.clamp(kw * 5 - ordem.indexOf(k)) : 0.25);
      const on = em('termos.3', t) ? 'p' : em('termos.4', t) || em('termos.13', t) ? 'u' : ['termos.5', 'termos.6', 'termos.7', 'termos.8', 'termos.9', 'termos.10', 'termos.11'].some((id) => em(id, t)) ? 'V' : em('termos.12', t) ? 'custo' : t >= pp['c2_conta.2'].ini ? 'ganho' : null;
      const neg = t >= pp['c3_conta.1'].ini;
      for (const k of termos) { const e = sp[k]; e.style.opacity = vale(k).toFixed(2); const acesa = k === on || (neg && k === 'u'); e.style.background = acesa ? (neg && (k === 'u' || k === 'ganho') ? '#FF7563' : '#FFD25E') : 'transparent'; e.style.color = acesa ? '#07111C' : '#A9B8C4'; }
      // valores do cliente nos termos
      const c2 = t >= pp['c2_conta.1'].ini && t < pp['c3_conta.1'].ini, c3 = neg && t < pp['c3_conta.3'].ini, kv = c2 ? u(t, 'c2_conta.1') : c3 ? u(t, 'c3_conta.1') : 0;
      const vals = c2 ? { p: VTZ.fmtNum(N.p2, { dec: 2 }), u: VTZ.fmtNum(N.u * 100, { dec: 0 }) + '%', V: 'R$ ' + VTZ.fmtNum(N.v2, { dec: 0 }), custo: 'R$ ' + VTZ.fmtNum(N.cu, { dec: 2 }), ganho: 'R$ ' + VTZ.fmtNum(N.g2 * VTZ.ease.contagem(u(t, 'c2_conta.2')), { dec: 2 }) }
        : c3 ? { p: VTZ.fmtNum(N.p3, { dec: 2 }), u: 'u < 0', V: 'R$ ' + VTZ.fmtNum(N.v3, { dec: 0 }), custo: 'R$ ' + VTZ.fmtNum(N.cu, { dec: 2 }), ganho: '< 0' } : {};
      for (const k of termos) { sp[k]._v.textContent = vals[k] || ''; sp[k]._v.style.opacity = (k === 'ganho' && c2 ? (t >= pp['c2_conta.2'].ini ? 1 : 0) : kv).toFixed(2); }
      if (em('c3_conta.3', t)) { const k = u(t, 'c3_conta.3'); sp.ganho.style.background = '#1FD69B'; sp.ganho._v.textContent = '= 0'; sp.ganho._v.style.opacity = k; }
      const rH = sp.u.getBoundingClientRect(), rP = D.raiz.getBoundingClientRect(), esc = rP.width / 1228 || 1; D.pos(H, (rH.right - rP.left) / esc - 20, (rH.top - rP.top) / esc - 26); D.mostra(H, t >= pp['termos.13'].ini && t < pp['c2_conta.1'].ini ? u(t, 'termos.13') * 2 : 0, 0);
      // p: régua
      if (em('termos.3', t)) { const k = u(t, 'termos.3'); vis(barra, k * 2); tk.forEach((s) => vis(s, k * 2)); mk.position.set(-80 + (0.6 * k * 0.5) / 0.6 * 160, 0, Z); vis(mk, k); }
      // u: duas grades → fração
      if (em('termos.4', t)) { I.alfa(1); I.u.uSpread.value = 0.3; const k = u(t, 'termos.4'); I.par(qA, qU, VTZ.clamp(k * 1.6 - 0.6), VTZ.clamp(k * 2), 0); }
      // V: 12 tijolos do LTV, o anual, a persistência, os pilares de V
      if (t >= pp['termos.6'].ini && t < pp['termos.12'].ini) { const k6 = u(t, 'termos.6', 'linear'), k9 = ja('termos.9', t) ? u(t, 'termos.9') : 0;
        tij.forEach((o, m) => { const a = VTZ.clamp(k6 * 13 - m); vis(o.gr, a); o.gr.position.y = (1 - VTZ.ease.chegada(a)) * 30; S.alfa(o.tr, a * (1 - 0.75 * k9)); });
        if (t >= pp['termos.8'].ini) { S.altura(anual, (N.lta / U) * u(t, 'termos.8', 'chegada')); vis(anual, 1); }
        if (t >= pp['termos.10'].ini) { S.altura(pV1, (N.V1 / U) * u(t, 'termos.10', 'chegada')); vis(pV1, 1); } if (t >= pp['termos.11'].ini) { S.altura(pV2, (N.V2 / U) * u(t, 'termos.11', 'chegada')); vis(pV2, 1); } }
      if (em('termos.12', t)) moedas.forEach((m, j) => { vis(m, VTZ.clamp(u(t, 'termos.12') * 3 - j)); m.position.y = 2 + (1 - VTZ.clamp(u(t, 'termos.12') * 3 - j)) * 20; });
      // clientes
      const xp = (k) => VTZ.lerp(-70, -30, VTZ.ease.viagem(k));
      if (c2) { pinos[1].position.set(xp(u(t, 'c2_conta.1')), 0, Z); vis(pinos[1], em('c2_conta.3', t) ? 1 - u(t, 'c2_conta.3') : 1); tro.position.set(-30, 52, Z); vis(tro, t >= pp['c2_conta.2'].ini ? u(t, 'c2_conta.2') : 0); }
      if (em('c2_conta.3', t)) { I.alfa(1); I.par(qC2, qC2, 1, 1, 0); vis(tro, 0); }
      if (c3 || em('c3_conta.3', t)) { pinos[2].position.set(xp(u(t, 'c3_conta.1')) + 60, 0, Z); vis(pinos[2], 0.6); sil.position.set(30, 52, Z); vis(sil, em('c3_conta.1', t) ? u(t, 'c3_conta.1') : 1); }
      if (t >= pp['c3_conta.2'].ini) { [[-60, 0], [0, 1], [60, 2]].forEach(([x, j]) => { pinos[j].position.set(x, 0, Z); vis(pinos[j], 1 - (em('c3_conta.3', t) ? u(t, 'c3_conta.3') : 0)); }); vis(sil, 0); }
    } };
  }
})();
