/* chegada.js · Contracapa. O espectador entende: "este foi o caminho: seis perguntas do Conselho, uma decisão; a chegada é o gate
   da semana 10". Mapeamento: cada pino = uma parada (slide) onde o pelotão respondeu a uma pergunta; a rota = a ordem do argumento;
   o anel = o gate da semana 10 (chegada). A câmera sobe até o mapa e o V da marca aparece. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.chegada = function (ctx) {
    const m = ctx.mundo, S = VTZ.sol, g = ctx.grupo, n = m.nPrincipais;
    const passos = [{ id: 'subir', dur: 2400 }];
    passos[0].ini = 0; passos[0].fim = 2400;
    // rota grossa para o mapa (no referencial da parada desta cena)
    const o = ctx.origem;
    const pts = m.paradas.slice(0, n).map((p) => new T.Vector3(p.x - o.x, 2, p.z - o.z));
    const curva = new T.CatmullRomCurve3(pts, false, 'centripetal');
    const tubo = new T.Mesh(new T.TubeGeometry(curva, 300, 16, 12, false), new T.MeshStandardMaterial({ color: VTZ.COR.vital, emissive: new T.Color(VTZ.COR.vital).multiplyScalar(0.35), roughness: 0.5 }));
    tubo.geometry.setDrawRange(0, 0); g.add(tubo);
    const nIdx = tubo.geometry.index.count;
    const pinos = pts.slice(0, n - 1).map((p, i) => { const q = S.pino(i === 0 ? VTZ.COR.coral : VTZ.COR.pulso); q.scale.setScalar(5); q.position.copy(p); g.add(q); return q; });
    const anel = S.anel(10, VTZ.COR.texto); anel.scale.setScalar(6); anel.position.copy(pts[n - 1]); g.add(anel);
    const c = pts.reduce((a, p) => a.add(p), new T.Vector3()).multiplyScalar(1 / n);
    const camIni = { alvo: [pts[n - 1].x, 10, pts[n - 1].z], elev: 30, azim: -18, dist: 700, fov: 32, jx: 0.5, jy: 0.55 };
    const camMapa = { alvo: [c.x, 0, c.z + 350], elev: 72, azim: 0, dist: 6400, fov: 30, jx: 0.6, jy: 0.52 };
    return {
      id: 'chegada', prova: 'O caminho percorrido desenha o V; a chegada é o gate da semana 10.', passos,
      cam: (t) => VTZ.mixSpec(camIni, camMapa, VTZ.ease.viagem(VTZ.clamp(t / 2200))),
      seek(t) {
        const k = VTZ.clamp(t / 2400);
        m.cena.fog.density = 0.0011 * (1 - VTZ.ease.viagem(k)) + 0.00002;
        m.cam.far = 20000; m.cam.updateProjectionMatrix();
        tubo.geometry.setDrawRange(0, Math.floor(nIdx * VTZ.clamp((k - 0.2) / 0.7) / 3) * 3);
        pinos.forEach((p, i) => S.alfa(p, VTZ.clamp((k - 0.2 - (i / n) * 0.7) * 6)));
        S.alfa(anel, VTZ.clamp((k - 0.85) * 8));
      },
      ancoras() {
        const a = {}; pts.forEach((p, i) => { a['p' + i] = new T.Vector3(o.x + p.x, o.y + 140, o.z + p.z); }); return a;
      },
    };
  };
})();
