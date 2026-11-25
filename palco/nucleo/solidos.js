/* solidos.js · vidro (corte), pilar, pino, anel, tijolos e sombra de contato (§2.8). Sem mapa de sombra. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const S = (VTZ.sol = {});
  const std = (cor, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.28), roughness: 0.55, metalness: 0, transparent: op != null, opacity: op == null ? 1 : op });
  const basic = (cor, op) => new T.MeshBasicMaterial({ color: cor, transparent: true, opacity: op, depthWrite: false, side: T.DoubleSide, fog: true });

  /* opacidade de um grupo inteiro (guarda a opacidade-base de cada material) */
  S.alfa = function (g, a) {
    g.visible = a > 0.002;
    g.traverse((o) => { const m = o.material; if (!m) return; if (m.__base == null) m.__base = m.opacity; m.transparent = true; m.opacity = m.__base * a; });
  };

  /* vidro: lâmina vertical (plano YZ) de largura prof × altura alt, cor do corte; aresta 3 px */
  S.vidro = function (prof, alt, cor) {
    const g = new T.Group();
    const lam = new T.Mesh(new T.PlaneGeometry(prof, alt), basic(cor, 0.14)); lam.rotation.y = Math.PI / 2; lam.position.y = alt / 2; g.add(lam);
    const e = 1.1, ar = basic(cor, 0.9);
    const mk = (w, h, y, z) => { const m = new T.Mesh(new T.BoxGeometry(e, h, w), ar); m.position.set(0, y, z); g.add(m); };
    mk(prof, e, alt, 0); mk(prof, e, 0.2, 0); mk(e, alt, alt / 2, -prof / 2); mk(e, alt, alt / 2, prof / 2);
    g.userData.alt = alt;
    return g;
  };

  /* pilar com base no chão (escala y = altura) */
  S.pilar = function (w, d, cor, op) {
    const geo = new T.BoxGeometry(w, 1, d); geo.translate(0, 0.5, 0);
    const m = new T.Mesh(geo, std(cor, op)); m.scale.y = 0.001; return m;
  };
  S.altura = (m, h) => { m.scale.y = Math.max(0.001, h); m.visible = h > 0.01; };

  /* pino do logo: esfera coral r 5 numa haste de 14 u */
  S.pino = function (cor) {
    const g = new T.Group();
    const haste = new T.Mesh(new T.CylinderGeometry(0.5, 0.5, 14, 10), std(VTZ.COR.texto)); haste.position.y = 7; g.add(haste);
    const bola = new T.Mesh(new T.SphereGeometry(5, 28, 18), std(cor || VTZ.COR.pulso)); bola.position.y = 19; g.add(bola);
    g.add(S.sombra(7));
    return g;
  };
  /* anel do logo (chegada) */
  S.anel = function (r, cor) {
    const g = new T.Group();
    const m = new T.Mesh(new T.TorusGeometry(r || 8, 1.8, 16, 48), std(cor || VTZ.COR.texto)); m.position.y = (r || 8) + 3; g.add(m);
    g.add(S.sombra((r || 8) * 0.9)); return g;
  };

  let texSombra = null;
  S.sombra = function (r) {
    if (!texSombra) {
      const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
      const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
      x.fillStyle = gr; x.fillRect(0, 0, 64, 64); texSombra = new T.CanvasTexture(c);
    }
    const m = new T.Mesh(new T.PlaneGeometry(r * 2, r * 2), new T.MeshBasicMaterial({ map: texSombra, transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.y = 0.05; return m;
  };

  /* tijolos: InstancedMesh; .count anima quantos já assentaram */
  S.tijolos = function (n, w, h, d, cor) {
    const geo = new T.BoxGeometry(w * 0.94, h * 0.9, d * 0.94);
    const m = new T.InstancedMesh(geo, std(cor), n); m.count = 0; m.frustumCulled = false; return m;
  };

  /* faixa plana no chão (marcador de raia, zona cercada) */
  S.faixa = function (w, d, cor, op) {
    const m = new T.Mesh(new T.PlaneGeometry(w, d), basic(cor, op == null ? 0.12 : op)); m.rotation.x = -Math.PI / 2; m.position.y = 0.1; return m;
  };
  /* cerca: contorno retangular em pé (zona "Não acordar") */
  S.cerca = function (w, d, h, cor) {
    const g = new T.Group(), mat = basic(cor, 0.85), e = 0.6;
    const lado = (lw, x, z, rot) => { const m = new T.Mesh(new T.BoxGeometry(lw, h, e), mat); m.position.set(x, h / 2, z); m.rotation.y = rot; g.add(m); };
    lado(w, 0, -d / 2, 0); lado(w, 0, d / 2, 0); lado(d, -w / 2, 0, Math.PI / 2); lado(d, w / 2, 0, Math.PI / 2);
    const piso = S.faixa(w, d, cor, 0.08); g.add(piso); return g;
  };
})();
