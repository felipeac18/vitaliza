/* v_valor_risco.js · vídeo: valor_risco do deck (onda 3.1, regra 4.5) + matriz@4.1 (6 falas).
   O espectador entende: "os 11 segmentos numa matriz risco × valor; as linhas de média fazem 4 quadrantes; Perdendo o ritmo é prioridade;
   Estúdio é manter; Em pausa ganha a cerca 'não acordar'".
   Mapeamento: disco = segmento (área = pessoas) · x = lift de risco (linha Sol = 1, a média) · profundidade = R$ em risco por pessoa (linha Sol =
   o da carteira) · nome no piso = quadrante (Priorizar, Proteger, Monitorar, Manter) · anel pulsando = segmento citado · cerca coral = não acordar. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.valor_risco = function (ctx) {
    const base = VTZ.cenas.valor_risco(ctx), bp = base.passos, B = {}; bp.forEach((p) => (B[p.id] = p)), S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, K = base._c;
    let t0 = bp[bp.length - 1].fim; const ex = [...Array(6).keys()].map((k) => { const p = { id: 'matriz@4.1.' + (k + 1), dur: 2400, ini: t0 }; t0 += 2400; p.fim = t0; return p; });
    const passos = bp.concat(ex), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const vm = VTZ.num('segmentos.quadrante_canonico.criterio.valor_por_pessoa_carteira_brl', 14.06), x1 = K.xr(1), z1 = K.zv(vm);
    const xs = K.centros.map((c, k) => c[0] - K.raio[k]).concat(K.centros.map((c, k) => c[0] + K.raio[k])), zs = K.centros.map((c, k) => c[2] - K.raio[k]).concat(K.centros.map((c, k) => c[2] + K.raio[k]));
    const X0 = Math.min(...xs) - 20, X1 = Math.max(...xs) + 20, Z0 = Math.min(...zs) - 20, Z1 = Math.max(...zs) + 20;
    const linha = (w, d, cor) => { const m = new T.Mesh(new T.BoxGeometry(w, 0.6, d), new T.MeshBasicMaterial({ color: cor, transparent: true })); g.add(m); return m; };
    const eX = linha(X1 - X0, 1.2, C.texto), eZ = linha(1.2, Z1 - Z0, C.texto); eX.position.set((X0 + X1) / 2, 0.3, Z1); eZ.position.set(X0, 0.3, (Z0 + Z1) / 2);
    const mX = linha(1.6, Z1 - Z0, C.sol), mZ = linha(X1 - X0, 1.6, C.sol); mX.position.set(x1, 0.4, (Z0 + Z1) / 2); mZ.position.set((X0 + X1) / 2, 0.4, z1);
    const rx = AV.sprite('risco →', '#A9B8C4', 9), rz = AV.sprite('R$ por pessoa ↑', '#A9B8C4', 9); rx.position.set(X1 - 20, 6, Z1 + 12); rz.position.set(X0 - 10, 6, Z0 - 6); g.add(rx, rz);
    const Q = [['Priorizar', 1, 0], ['Proteger', 0, 0], ['Monitorar', 1, 1], ['Manter', 0, 1]].map(([nm, ax, az]) => { const s = AV.sprite(nm, '#FFD25E', 10); s.position.set(ax ? X1 - 50 : X0 + 50, 4, az ? Z1 - 12 : Z0 + 12); g.add(s); return s; });
    const formula = AV.sprite('R$ em risco = p × V', '#EEF3F1', 8); formula.position.set(X0 + 60, 10, Z0 - 14); g.add(formula);
    const idx = (nm) => K.grupos.findIndex((x) => x.segmento === nm), aneis = ['Perdendo o ritmo', 'Estúdio'].map((nm) => { const k = idx(nm), a = S.anel(K.raio[Math.max(0, k)] + 3, nm === 'Estúdio' ? C.vital : C.sol); if (k >= 0) a.position.set(K.centros[k][0], -6, K.centros[k][2]); g.add(a); return a; });
    const kp = idx('Em pausa'), cerca = S.cerca ? S.cerca(K.raio[Math.max(0, kp)] * 2 + 10, K.raio[Math.max(0, kp)] * 2 + 10, 8, C.pulso) : null; if (cerca && kp >= 0) { cerca.position.set(K.centros[kp][0], 0, K.centros[kp][2]); g.add(cerca); }
    const c0 = { alvo: [0, 0, 0], elev: 62, azim: -2, dist: 500, fov: 30 }; ex.forEach((p) => { p.bx = [X0 - 10, 0, Z0 - 20, X1 + 10, 20, Z1 + 20]; p.cam = c0; });
    return {
      id: 'valor_risco', prova: base.prova, passos, entrada: base.entrada, saida: base.saida,
      cam: (t) => (t < ex[0].ini ? base.cam(t) : AV.cam(t, passos, c0)), caixa: (t) => (t < ex[0].ini ? null : AV.caixa(t, passos)),
      seek(t) {
        const vis = (o, a) => { if (!o) return; o.visible = a > 0.01; S.alfa(o, a); };
        [eX, eZ, mX, mZ, rx, rz, formula, ...Q, ...aneis, cerca].forEach((o) => vis(o, 0));
        if (t < ex[0].ini) { base.seek(t); return; }
        const k = (n) => (t < pp['matriz@4.1.' + n].ini ? 0 : t >= pp['matriz@4.1.' + n].fim ? 1 : u(t, 'matriz@4.1.' + n));
        base.seek(em('matriz@4.1.1', t) ? B.matriz.ini + u(t, 'matriz@4.1.1', 'linear') * (B.matriz.dur - 1) : B.matriz.fim - 1);
        const a2 = k(2); [eX, eZ, rx, rz].forEach((o) => vis(o, a2)); eX.scale.x = Math.max(0.01, a2); eZ.scale.z = Math.max(0.01, a2);
        vis(formula, k(3)); const a4 = k(4); vis(mX, a4); vis(mZ, a4); Q.forEach((s, j) => vis(s, VTZ.clamp(a4 * 4 - j)));
        const pul = (n) => (em('matriz@4.1.' + n, t) ? 0.6 + 0.4 * Math.sin(ctx.mundo.tempo.value / 180) : 0); vis(aneis[0], pul(5)); aneis[0].position.y = 0; vis(aneis[1], pul(6)); aneis[1].position.y = 0;
        vis(cerca, em('matriz@4.1.6', t) ? u(t, 'matriz@4.1.6') : 0);
      },
      ancoras: base.ancoras,
    };
  };
})();
