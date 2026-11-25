/* A · Capa — a maquete: 14.753 figuras foscas pousadas no próprio papel, em fila pelo risco.
   O movimento é o subtítulo: verde varre a fila (agir antes) · a ponta sobe em Sol (gastar onde se paga) · os parados saem da fila e sentam (calar). */
const capa = (() => {
  const N = D.n, cv = $('#c3d');
  const R = new THREE.WebGLRenderer({canvas: cv, antialias: true, powerPreference: 'high-performance'});
  R.setPixelRatio(2); R.setSize(1920, 1080, false);
  R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  R.toneMapping = THREE.NeutralToneMapping; R.toneMappingExposure = 1.05;
  const S = new THREE.Scene(); S.background = new THREE.Color('#F5F8F6');
  const pm = new THREE.PMREMGenerator(R);
  S.environment = pm.fromScene(new ADD.RoomEnvironment(), 0.04).texture; S.environmentIntensity = .62;
  const cam = new THREE.PerspectiveCamera(28, 16 / 9, 20, 2400);

  const sol = new THREE.DirectionalLight(0xfff4e6, 2.6); sol.position.set(-150, 260, 90); sol.castShadow = true;
  sol.shadow.mapSize.set(4096, 4096); sol.shadow.radius = 5; sol.shadow.blurSamples = 16; sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.04;
  Object.assign(sol.shadow.camera, {left: -300, right: 300, top: 300, bottom: -300, near: 10, far: 900}); S.add(sol); S.add(sol.target);
  const chao = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000), new THREE.ShadowMaterial({color: 0x13283b, opacity: .34}));
  chao.rotation.x = -Math.PI / 2; chao.receiveShadow = true; S.add(chao);

  // figura: tronco arredondado + cabeça solta (lê como pessoa, não como peão)
  function figura() {
    const a = new THREE.CapsuleGeometry(.36, .36, 5, 14); a.translate(0, .54, 0);
    const b = new THREE.SphereGeometry(.255, 16, 12); b.translate(0, 1.43, 0);
    const g = new THREE.BufferGeometry(), pa = a.attributes, pb = b.attributes, na = pa.position.count;
    const cat = k => { const o = new Float32Array(pa[k].array.length + pb[k].array.length); o.set(pa[k].array); o.set(pb[k].array, pa[k].array.length); return o; };
    g.setAttribute('position', new THREE.BufferAttribute(cat('position'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(cat('normal'), 3));
    const ia = a.index.array, ib = b.index.array, idx = new Uint32Array(ia.length + ib.length); idx.set(ia); for (let i = 0; i < ib.length; i++) idx[ia.length + i] = ib[i] + na;
    g.setIndex(new THREE.BufferAttribute(idx, 1)); return g;
  }
  const mat = new THREE.MeshStandardMaterial({roughness: .78, metalness: 0});
  const M = new THREE.InstancedMesh(figura(), mat, N); M.castShadow = true; M.receiveShadow = true; M.frustumCulled = false; S.add(M);
  const cor = new Float32Array(N * 3); M.instanceColor = new THREE.InstancedBufferAttribute(cor, 3);

  // composição desenhada na TELA (pose final da câmera) e desprojetada no chão: a rota entra pela frente e some no horizonte
  const POSE = {a: [-14, 92, 30], b: [0, 80, 0]}, PITCH = 15.9 * Math.PI / 180;
  const mira = p => { cam.position.set(p[0], p[1], p[2]); cam.rotation.set(-PITCH, 0, 0); cam.updateMatrixWorld(); cam.updateProjectionMatrix(); };
  mira(POSE.b);
  const ray = new THREE.Raycaster(), chaoP = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const noChao = (xs, ys) => { ray.setFromCamera(new THREE.Vector2(xs / 960 - 1, 1 - ys / 540), cam); const o = new THREE.Vector3(); ray.ray.intersectPlane(chaoP, o); return o; };
  const curva = new THREE.CatmullRomCurve3([[1230, 1000], [1196, 880], [1190, 760], [1222, 640], [1300, 520], [1420, 410], [1550, 320], [1650, 250], [1712, 200], [1740, 168]].map(p => noChao(p[0], p[1])), false, 'centripetal');
  const ordem = [...Array(N).keys()].sort((a, b) => D.score[b] - D.score[a]);
  const comp = curva.getLength(), LARG = Math.max(14, Math.round(N * .9 / comp)), linhas = Math.ceil(N / LARG), passo = comp / linhas;
  const bx = new Float32Array(N), bz = new Float32Array(N), ix = new Float32Array(N), iz = new Float32Array(N), u = new Float32Array(N), rnd = new Float32Array(N);
  const P = new THREE.Vector3(), Tg = new THREE.Vector3();
  let nq = 0; const ILHA = noChao(1640, 820), CI = .52;
  for (let k = 0; k < N; k++) {
    const i = ordem[k], lin = Math.floor(k / LARG), col = (k % LARG * 7 + lin * 5) % LARG;
    const s = (lin + .5) / linhas; curva.getPointAt(s, P); curva.getTangentAt(s, Tg);
    const d = (col - (LARG - 1) / 2) * 1.0, j = hash(i) - .5, j2 = hash(i + 9999) - .5;
    bx[i] = P.x + Tg.z * d + j * .2; bz[i] = P.z - Tg.x * d + j2 * .2; u[i] = k / N; rnd[i] = hash(i * 3 + 1);
    if (D.cat[i] === 2) { const r = CI * Math.sqrt(nq + .5), a = nq * 2.39996; ix[i] = ILHA.x + r * Math.cos(a); iz[i] = ILHA.z + r * Math.sin(a); nq++; }
  }
  const raioIlha = CI * Math.sqrt(nq) + 2.2;
  const anel = new THREE.Mesh(new THREE.RingGeometry(raioIlha, raioIlha + .7, 160, 1), new THREE.MeshBasicMaterial({color: 0xFF5A47, side: THREE.DoubleSide, toneMapped: false}));
  anel.rotation.x = -Math.PI / 2; anel.rotation.z = Math.PI * .5; anel.position.set(ILHA.x, .06, ILHA.z); S.add(anel);
  const nAnel = anel.geometry.index.count;
  { const c = new THREE.Vector3(); curva.getPointAt(.45, c); sol.target.position.copy(c); sol.position.set(c.x - 230, 230, c.z + 150); const h = comp * .62;
    Object.assign(sol.shadow.camera, {left: -h, right: h, top: h, bottom: -h, near: 10, far: 900}); sol.shadow.camera.updateProjectionMatrix(); }

  const C = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
  const CLAY = C('#D5DBD7'), CINZA = C('#B4BEB9'), VERDE = C('#00B880'), SOL = C('#FFC02E'), CORAL = C('#FF5A47');
  const mx = M.instanceMatrix.array;
  // âncoras das anotações (ponto 3D -> fio até o rótulo)
  // anotações: rótulo fixo na página, fio até um ponto do chão (acompanha a câmera)
  const anc = [{el: $('#an1'), p: curva.getPointAt(.55), t0: 3000, de: [1292, 252], cot: [1340, 252]},
               {el: $('#an2'), p: curva.getPointAt(.012), t0: 4600, de: [1052, 902], cot: [1090, 902]},
               {el: $('#an3'), p: new THREE.Vector3(ILHA.x - raioIlha * .2, 0, ILHA.z - raioIlha), t0: 6200, de: [1576, 700], cot: [1576, 716]}];
  const fios = $('#fios-capa'); fios.setAttribute('viewBox', '0 0 1920 1080');
  anc.forEach(a => { a.path = svg(fios, 'path'); a.dot = svg(fios, 'circle', {r: 5}); });
  const v = new THREE.Vector3();

  function quadro(t) {
    // câmera: travelling lento (a maquete respira), função pura do tempo
    const k = E.io(clamp(t / 8600));
    mira([lerp(POSE.a[0], POSE.b[0], k), lerp(POSE.a[1], POSE.b[1], k), lerp(POSE.a[2], POSE.b[2], k)]);
    for (let i = 0; i < N; i++) {
      const c = D.cat[i], o = i * 16, ui = u[i];
      const sobe = E.back(clamp((t - 350 - (1 - ui) * 1500 - rnd[i] * 260) / 620));
      let x = bx[i], z = bz[i], y = 0, sy = sobe, sxz = Math.min(1, sobe * 1.15), r = CLAY[0], g = CLAY[1], b = CLAY[2];
      if (c <= 1) { const w = E.out(clamp((t - 2700 - ui * 1500) / 520)); r = lerp(r, VERDE[0], w); g = lerp(g, VERDE[1], w); b = lerp(b, VERDE[2], w); }
      else if (c !== 2) { const w = E.out(clamp((t - 2700 - ui * 1500) / 520)); r = lerp(r, CINZA[0], w); g = lerp(g, CINZA[1], w); b = lerp(b, CINZA[2], w); }
      if (c === 1) { const w = clamp((t - 4300 - rnd[i] * 620) / 720), e = E.out(w); r = lerp(r, SOL[0], e); g = lerp(g, SOL[1], e); b = lerp(b, SOL[2], e); y = Math.sin(Math.PI * w) * 2.4; sy *= 1 + .22 * E.back(w); sxz *= 1 + .12 * e; }
      if (c === 2) { const w = clamp((t - 5900 - rnd[i] * 900) / 1300), e = E.io(w); x = lerp(x, ix[i], e); z = lerp(z, iz[i], e); y = Math.sin(Math.PI * w) * 5 * (1 - .4 * rnd[i]);
        r = lerp(r, CORAL[0], e); g = lerp(g, CORAL[1], e); b = lerp(b, CORAL[2], e); sy *= 1 - .34 * E.out(clamp(w * 1.6 - .6)); }
      mx[o] = sxz; mx[o + 5] = sy; mx[o + 10] = sxz; mx[o + 12] = x; mx[o + 13] = y; mx[o + 14] = z; mx[o + 15] = 1;
      cor[i * 3] = r; cor[i * 3 + 1] = g; cor[i * 3 + 2] = b;
    }
    M.instanceMatrix.needsUpdate = true; M.instanceColor.needsUpdate = true;
    anel.geometry.setDrawRange(0, Math.floor(nAnel * E.io(clamp((t - 6500) / 1300)) / 6) * 6);
    R.render(S, cam);
    for (const a of anc) {
      v.copy(a.p).project(cam); const px = (v.x * .5 + .5) * 1920, py = (-v.y * .5 + .5) * 1080, p = E.io(clamp((t - a.t0 - 200) / 800));
      a.path.setAttribute('d', `M${a.de[0]} ${a.de[1]}L${a.cot[0]} ${a.cot[1]}L${px.toFixed(1)} ${py.toFixed(1)}`);
      a.path.setAttribute('pathLength', 1); a.path.style.strokeDasharray = 1; a.path.style.strokeDashoffset = 1 - p;
      a.dot.setAttribute('cx', px); a.dot.setAttribute('cy', py); a.dot.style.opacity = clamp((t - a.t0 - 800) / 300);
    }
  }
  return {quadro};
})();
