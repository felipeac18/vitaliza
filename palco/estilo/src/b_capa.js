/* B · Capa — o pelotão à noite. 14.753 figuras num palco escuro, em cunha (enche o quadro da frente ao horizonte), à frente quem tem mais risco.
   A luz é a explicação: a onda verde acende quem recebe o desafio; a ponta sobe e acende em Sol; os parados apagam e sobra um anel coral no chão. */
const capa = (() => {
  const N = D.n, S = B.cena(.0044), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1400);
  B.chao(S, {espelho: true, rug: .92, metal: 0, cor: 0x04070c}); S.environmentIntensity = .16;
  const contra = new THREE.DirectionalLight(0xbfd6ff, 3.6); contra.position.set(20, 110, -300); S.add(contra);
  const frente = new THREE.DirectionalLight(0xfff1dd, .55); frente.position.set(-80, 120, 200); S.add(frente);
  const I = B.instancias(S, B.figura(), B.matEmissor({roughness: .3}, .42), N, true);
  // cunha: cada fileira tem largura proporcional à distância → na tela, a multidão ocupa a mesma faixa do primeiro ao último plano
  const H = 30, PITCH = 5.7 * Math.PI / 180, D0 = 92, ESP = 1.5, TANH = Math.tan(15 * Math.PI / 180) * 16 / 9;
  const ordem = [...Array(N).keys()].sort((a, b) => D.score[b] - D.score[a]);
  const foco = new Float32Array(N), bx = new Float32Array(N), bz = new Float32Array(N), u = new Float32Array(N), rnd = new Float32Array(N);
  let k = 0, fila = 0;
  while (k < N) {
    const d = D0 + fila * ESP, meia = d * TANH * Math.min(.96, .2 + fila * .0062), nf = Math.min(N - k, Math.floor(2 * meia / ESP));
    for (let c = 0; c < nf; c++) { const i = ordem[k + ((c * 37 + fila * 11) % nf)]; bx[i] = -meia + (c + .5) * (2 * meia / nf) + (hash(i) - .5) * .34; bz[i] = -d + (hash(i + 777) - .5) * .34; u[i] = k / N; rnd[i] = hash(i * 3 + 1); foco[i] = .34 + .66 * Math.exp(-(bx[i] * bx[i]) / (2 * 80 * 80) - Math.pow(d - 150, 2) / (2 * 95 * 95)); }
    k += nf; fila++;
  }
  const DMAX = D0 + fila * ESP;
  // anéis de silêncio (um por anual parado)
  const quietos = []; for (let i = 0; i < N; i++) if (D.cat[i] === 2) quietos.push(i);
  const AN = new THREE.InstancedMesh(new THREE.RingGeometry(.5, .8, 28), new THREE.MeshBasicMaterial({color: 0xffffff, side: THREE.DoubleSide, transparent: true, depthWrite: false}), quietos.length);
  AN.frustumCulled = false; AN.renderOrder = 3; const corA = new Float32Array(quietos.length * 3); AN.instanceColor = new THREE.InstancedBufferAttribute(corA, 3); S.add(AN);
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0)), p4 = new THREE.Vector3(), s4v = new THREE.Vector3();
  // feixes: três focos coloridos que acendem com as três orações
  const luz = (cor, x, z) => { const l = new THREE.PointLight(cor, 0, 220, 1.6); l.position.set(x, 26, z); S.add(l); return l; };
  const lV = luz(0x1FD69B, 0, -150), lS = luz(0xFFD25E, 0, -78), lC = luz(0xFF7563, 30, -120);
  const {mx, cor} = I;
  const APAG = [.11, .15, .2], CINZA = [.08, .105, .14], VERDE = [.01, .7, .43], SOL = [1.0, .6, .05], CORAL = [1.0, .22, .14], PRETO = [.012, .016, .022];

  function quadro(t, c) {
    if (!B.ativo(c)) return;
    const kc = E.io(clamp(t / 8600));
    cam.position.set(lerp(-9, 0, kc), lerp(H + 9, H, kc), lerp(26, 0, kc)); cam.rotation.set(-PITCH + lerp(-.012, 0, kc), lerp(-.02, 0, kc), 0); cam.updateMatrixWorld();
    const luzIn = seg(t, 200, 1800, E.io);
    for (let i = 0; i < N; i++) {
      const ct = D.cat[i], o = i * 16, ui = u[i], j = i * 3;
      const ent = E.out5(clamp((t - 300 - ui * 1500) / 900));
      let x = bx[i], y = 0, z = bz[i], sy = ent, sxz = 1, lum = .5 * luzIn;
      let r = APAG[0], g = APAG[1], b = APAG[2];
      if (ct <= 1) { const w = E.out(clamp((t - 2700 - ui * 1500) / 480)); r = lerp(r, VERDE[0], w); g = lerp(g, VERDE[1], w); b = lerp(b, VERDE[2], w); lum = lerp(lum, .95, w); }
      else if (ct !== 2) { const w = E.out(clamp((t - 2700 - ui * 1500) / 480)); r = lerp(r, CINZA[0], w); g = lerp(g, CINZA[1], w); b = lerp(b, CINZA[2], w); lum = lerp(lum, .42, w); }
      if (ct === 1) { const w = clamp((t - 4300 - rnd[i] * 620) / 760), e = E.out(w); r = lerp(r, SOL[0], e); g = lerp(g, SOL[1], e); b = lerp(b, SOL[2], e); lum = lerp(lum, 1.5, e); y = E.back(w) * .9; sy *= 1 + .12 * e; }
      if (ct === 2) { const w = clamp((t - 5900 - rnd[i] * 900) / 900), e = E.io(w); r = lerp(r, PRETO[0], e); g = lerp(g, PRETO[1], e); b = lerp(b, PRETO[2], e); lum = lerp(lum, 1, e); sy *= 1 - .3 * e; }
      mx[o] = sxz; mx[o + 5] = Math.max(.0001, sy); mx[o + 10] = sxz; mx[o + 12] = x; mx[o + 13] = y; mx[o + 14] = z; mx[o + 15] = 1;
      lum *= foco[i]; cor[j] = r * lum; cor[j + 1] = g * lum; cor[j + 2] = b * lum;
    }
    I.atualiza();
    quietos.forEach((i, q) => {
      const w = clamp((t - 6100 - rnd[i] * 900) / 700), e = E.back(w);
      p4.set(bx[i], 2.2, bz[i]); s4v.setScalar(Math.max(.0001, e)); m4.compose(p4, q4, s4v); AN.setMatrixAt(q, m4);
      const br = 1.6 * (1 - .2 * clamp((t - 6100 - rnd[i] * 900 - 700) / 900)); corA[q * 3] = CORAL[0] * br; corA[q * 3 + 1] = CORAL[1] * br; corA[q * 3 + 2] = CORAL[2] * br;
    });
    AN.instanceMatrix.needsUpdate = true; AN.instanceColor.needsUpdate = true;
    const pv = clamp((t - 2700) / 2000); lV.position.z = lerp(-D0, -DMAX * .6, pv); lV.intensity = 0; lS.intensity = 0; lC.intensity = 0;
    B.render(S, cam, {bloom: .34, raio: .6, limiar: .9, focoLonge: 640, focoPx: 3, focoPerto: 90});
  }
  return {quadro};
})();
