/* mundo.js · um mundo só: renderizador, câmera contínua, chão, paradas sobre o V e a rota (§2.7–2.8). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const D2R = Math.PI / 180;
  VTZ.COR = {
    fundo: 0x0b1622, profundo: 0x07111c, painel: 0x13212f, borda: 0x24364a, texto: 0xeef3f1, sec: 0xa9b8c4,
    vital: 0x1fd69b, sol: 0xffd25e, pulso: 0xff7563, dinheiro: 0x7c96ff, neutro: 0x7f93a3, apagado: 0x5c7183,
    p1: 0xe5a823, p2: 0x9b83f0, p3: 0x4fb3e0, p4: 0xe571a8, coral: 0xff5a47, verdeMarca: 0x00b87f,
  };
  VTZ.rgb = (hex) => [((hex >> 16) & 255) / 255, ((hex >> 8) & 255) / 255, (hex & 255) / 255];

  VTZ.Mundo = function (canvas, opt) {
    opt = opt || {};
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!opt.preservar });
    renderer.outputColorSpace = T.SRGBColorSpace;
    renderer.toneMapping = T.NoToneMapping;
    renderer.setClearColor(0x000000, 0);
    const cena = new T.Scene();
    cena.fog = new T.FogExp2(VTZ.COR.fundo, 0.0011);
    const cam = new T.PerspectiveCamera(32, 16 / 9, 1, 4000);
    cena.add(new T.HemisphereLight(0xbfd8e6, VTZ.COR.profundo, 0.9));
    const sol = new T.DirectionalLight(0xffffff, 1.1); sol.position.set(-0.4, 1, 0.6); cena.add(sol);

    // paradas sobre o V: braço esquerdo desce até o vértice, braço direito sobe
    const n = opt.paradas || 9, k = opt.vertice == null ? Math.floor((n - 1) / 2) : opt.vertice, passo = opt.passo || 900, ang = 32 * D2R;
    const paradas = [];
    for (let i = 0; i < n; i++) {
      const d = i - k, s = d < 0 ? -1 : 1, m = Math.abs(d) * passo;
      paradas.push(new T.Vector3(s * Math.sin(ang) * m, 0, -Math.cos(ang) * m));
    }
    const extras = opt.extras || 0; // anexos: seguem a reta além do fim, sem rota
    for (let j = 1; j <= extras; j++) {
      const u = paradas[n - 1], dir = new T.Vector3(Math.sin(ang), 0, -Math.cos(ang));
      paradas.push(u.clone().addScaledVector(dir, 1100 * j).add(new T.Vector3(0, 0, 0)));
    }

    // chão: grade de 20 u, esmaece em raio a partir do alvo da câmera
    const uChao = { uCentro: { value: new T.Vector3() }, uGrade: { value: opt.grade || 0.12 }, uCor: { value: new T.Color(VTZ.COR.borda) }, uRaio: { value: 900 } };
    const chao = new T.Mesh(new T.PlaneGeometry(12000, 12000), new T.ShaderMaterial({
      uniforms: uChao, transparent: true, depthWrite: false,
      vertexShader: 'varying vec3 vP; void main(){ vec4 w = modelMatrix*vec4(position,1.); vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
      fragmentShader: `varying vec3 vP; uniform vec3 uCentro; uniform float uGrade; uniform vec3 uCor; uniform float uRaio;
        void main(){ vec2 g = vP.xz/20.; vec2 f = abs(fract(g-0.5)-0.5)/fwidth(g); float l = 1.-min(min(f.x,f.y),1.);
        float r = length(vP.xz-uCentro.xz)/uRaio; float a = l*uGrade*(1.-smoothstep(0.35,1.,r));
        gl_FragColor = vec4(uCor*a, a); }`,
    }));
    chao.material.blending = T.CustomBlending; chao.material.blendSrc = T.OneFactor; chao.material.blendDst = T.OneMinusSrcAlphaFactor;
    chao.rotation.x = -Math.PI / 2; chao.position.y = -0.6; chao.renderOrder = -10; cena.add(chao);

    // rota: tubo verde pelas paradas principais; trecho futuro tracejado a 40%
    const ptsRota = paradas.slice(0, n).map((p) => p.clone().add(new T.Vector3(0, 0.4, -150))); if (ptsRota.length < 2) ptsRota.push(ptsRota[0].clone().add(new T.Vector3(1, 0, 0)));
    const curva = new T.CatmullRomCurve3(ptsRota, false, 'centripetal');
    const uRota = { uProg: { value: 0 }, uCor: { value: new T.Color(VTZ.COR.vital) }, uAlfa: { value: 1 }, uTr: { value: (n - 1) * 30 } };
    const rota = new T.Mesh(new T.TubeGeometry(curva, 400, 1.6, 10, false), new T.ShaderMaterial({
      uniforms: uRota, transparent: true, depthWrite: false,
      vertexShader: 'varying vec2 vU; varying vec3 vN; void main(){ vU=uv; vN=normalMatrix*normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec2 vU; varying vec3 vN; uniform float uProg; uniform vec3 uCor; uniform float uAlfa; uniform float uTr;
        void main(){ float fut = step(uProg, vU.x); float tr = step(0.5, fract(vU.x*uTr)); float a = mix(1., 0.4*tr, fut)*uAlfa;
        float l = 0.75+0.25*clamp(normalize(vN).y,0.,1.); gl_FragColor = vec4(uCor*l*a, a); }`,
    }));
    rota.material.blending = T.CustomBlending; rota.material.blendSrc = T.OneFactor; rota.material.blendDst = T.OneMinusSrcAlphaFactor;
    rota.visible = opt.rota !== false; cena.add(rota);

    let W = 1920, H = 1080, dpr = 1;
    const mundo = {
      T, renderer, cena, cam, paradas, chao, uChao, rota, uRota, curva, nPrincipais: n,
      tempo: { value: 0 },
      resize(w, h, r) { W = w; H = h; dpr = r; renderer.setPixelRatio(r); renderer.setSize(w, h, false); cam.aspect = w / h; mundo.aplicarJanela(); },
      tamanho() { return { W, H, dpr }; },
      pxPorUnidade() { return (H * dpr) / (2 * Math.tan((cam.fov * D2R) / 2)); },
      _jan: [0.5, 0.5],
      aplicarJanela() {
        const [jx, jy] = mundo._jan;
        cam.setViewOffset(W, H, (0.5 - jx) * W, (0.5 - jy) * H, W, H);
        cam.updateProjectionMatrix();
      },
      /* spec de câmera: {alvo:[x,y,z], elev, azim, dist, fov, jx, jy} relativo à parada */
      posCam(spec, parada) {
        const o = paradas[parada] || paradas[0], a = spec.alvo || [0, 0, 0];
        const alvo = new T.Vector3(o.x + a[0], o.y + a[1], o.z + a[2]);
        return { alvo, elev: spec.elev, azim: spec.azim, dist: spec.dist, fov: spec.fov || 32, jx: spec.jx == null ? 0.5 : spec.jx, jy: spec.jy == null ? 0.5 : spec.jy };
      },
      interpCam(A, B, u, voo) {
        const m = (k) => A[k] + (B[k] - A[k]) * u, b = Math.sin(Math.PI * u);
        return { alvo: A.alvo.clone().lerp(B.alvo, u), elev: m('elev') + (voo ? 14 * b : 0), azim: m('azim'), dist: m('dist') * (voo ? 1 + 0.25 * b : 1),
          fov: m('fov') + (voo ? 4 * b : 0), jx: m('jx'), jy: m('jy') };
      },
      porCam(c, deriva) {
        const az = (c.azim + (deriva || 0)) * D2R, el = c.elev * D2R;
        cam.position.set(c.alvo.x + c.dist * Math.cos(el) * Math.sin(az), c.alvo.y + c.dist * Math.sin(el), c.alvo.z + c.dist * Math.cos(el) * Math.cos(az));
        cam.up.set(0, 1, 0); cam.lookAt(c.alvo);
        if (cam.fov !== c.fov) cam.fov = c.fov;
        mundo._jan = [c.jx, c.jy]; mundo.aplicarJanela();
        uChao.uCentro.value.copy(c.alvo); uChao.uRaio.value = Math.max(500, c.dist * 1.25);
        mundo.camAtual = c;
      },
      /* posição de tela (palco 1920×1080) de um ponto do mundo */
      projetar(v) {
        const p = v.clone().project(cam);
        return { x: (p.x + 1) * 960, y: (1 - p.y) * 540, atras: p.z > 1 };
      },
      render() { renderer.render(cena, cam); },
    };
    return mundo;
  };
})();
