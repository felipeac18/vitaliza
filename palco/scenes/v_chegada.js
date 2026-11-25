/* v_chegada.js · vídeo 4.6 (subir). O espectador entende: "o caminho do curso desenha o V da Vitaliza; os 3 clientes-fio têm agora a sua
   decisão: C1 cupom, C2 desafio, C3 silêncio; o mesmo score, três decisões".
   Mapeamento: tubo verde = a rota percorrida (o V do logo) · pino = cliente-fio; cor = decisão (Sol cupom, verde desafio, anel coral
   afundado = silêncio) · "?" caindo = decisão tomada · anel = chegada · assinatura = a marca. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.chegada = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR;
    const passos = VTZ.mkPassos([['subir.1', 2600], ['subir.2', 2600], ['subir.3', 2200], ['subir.4', 2400], ['subir.5', 2600]]), pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const u = VTZ.passos(passos), k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id));
    const pts = [[-220, -170], [-110, 10], [0, 190], [110, 10], [220, -170]].map(([x, z]) => new T.Vector3(x, 3, z));
    const curva = new T.CatmullRomCurve3(pts, false, 'catmullrom', 0.1), tubo = new T.Mesh(new T.TubeGeometry(curva, 240, 7, 12, false), new T.MeshStandardMaterial({ color: C.vital, emissive: new T.Color(C.vital).multiplyScalar(0.3), roughness: 0.45 }));
    g.add(tubo); const nIdx = tubo.geometry.index.count;
    const dec = [[C.sol, 'cupom', 0.22], [C.vital, 'desafio', 0.5], [C.pulso, 'silêncio', 0.74]].map(([cor, nm, f], j) => { const p = S.pino(C.pulso); p.scale.setScalar(4); p.position.copy(curva.getPointAt(f)); p.position.y = 0; g.add(p);
      const q = AV.sprite('?', '#FFD25E', 26); q.position.set(0, 60, 0); p.add(q); const nm2 = AV.sprite('C' + (j + 1), '#EEF3F1', 18); nm2.position.set(0, 78, 0); p.add(nm2); return { p, q, cor, f }; });
    const anel = S.anel(12, C.texto); anel.scale.setScalar(3); anel.position.copy(pts[4]); g.add(anel);
    const marca = AV.sprite('vitaliza', '#EEF3F1', 60); marca.position.set(0, 40, -240); g.add(marca);
    const c0 = { alvo: [0, 0, 0], elev: 46, azim: 0, dist: 600, fov: 30 }; passos.forEach((p) => { p.bx = [-240, 0, -260, 240, 60, 210]; p.cam = c0; });
    return {
      id: 'chegada', prova: 'O caminho desenha o V; o mesmo score, três decisões.', passos, cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); }, k1 = k('subir.1', t), k2 = k('subir.2', t), fim = k('subir.5', t);
        tubo.geometry.setDrawRange(0, Math.floor((nIdx * VTZ.ease.viagem(k1)) / 3) * 3); vis(tubo, 1 - fim);
        dec.forEach((o, j) => { const a = VTZ.clamp(k1 * 1.6 - o.f); vis(o.p, a * (1 - fim)); const cor = k2 > 0.3 + j * 0.15 ? o.cor : C.pulso; o.p.children.forEach((m) => { if (m.isMesh && m.geometry.type === 'SphereGeometry') { m.material.color.setHex(cor); m.material.emissive.setHex(cor).multiplyScalar(0.2); } });
          const cai = VTZ.clamp((k2 - j * 0.15) * 2); o.q.position.y = 60 - cai * 70; o.q.material.opacity = 1 - cai; o.q.visible = cai < 0.99 && a > 0.1; o.p.position.y = j === 2 ? -10 * VTZ.clamp(k2 * 2 - 1) : 0; });
        vis(anel, k('subir.3', t) * (1 - fim)); vis(marca, k('subir.4', t) * (1 - fim));
      },
    };
  };
})();
