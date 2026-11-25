/* Capa (palco): o pelotão em V à noite. 14.753 figuras, à frente quem tem mais risco. A luz é a explicação:
   a onda verde acende quem recebe o desafio; a ponta acende em Sol; os anuais parados apagam e ganham um anel coral. */
CENAS.capa = (() => {
  const N = D.n, S = P3.cena(.0044), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1400);
  P3.chao(S, .8);
  const contra = new THREE.DirectionalLight(0xbfd6ff, 3.6); contra.position.set(20, 110, -300); S.add(contra);
  const frente = new THREE.DirectionalLight(0xfff1dd, .55); frente.position.set(-80, 120, 200); S.add(frente);
  const I = P3.instancias(S, P3.figura(), P3.matEmissor({roughness: .3}, .42), N, {rev: true});
  // cunha: cada fileira tem largura proporcional à distância; na tela, um V que enche o quadro do primeiro plano ao horizonte
  const H = 30, PITCH = 4.3 * Math.PI / 180, D0 = 92, ESP = 1.5, TANH = Math.tan(15 * Math.PI / 180) * 16 / 9;
  const ordem = [...Array(N).keys()].sort((a, b) => D.score[b] - D.score[a]);
  const foco = new Float32Array(N), bx = new Float32Array(N), bz = new Float32Array(N), u = new Float32Array(N), rnd = new Float32Array(N), pos = new Int32Array(N);
  let k = 0, fila = 0;
  while (k < N) {
    const d = D0 + fila * ESP, meia = d * TANH * Math.min(.96, .2 + fila * .0062), nf = Math.min(N - k, Math.floor(2 * meia / ESP));
    for (let c = 0; c < nf; c++) { const i = ordem[k + ((c * 37 + fila * 11) % nf)], s = k + c; pos[s] = i; bx[i] = -meia + (c + .5) * (2 * meia / nf) + (hash(i) - .5) * .34; bz[i] = -d + (hash(i + 777) - .5) * .34; u[i] = k / N; rnd[i] = hash(i * 3 + 1);
      foco[i] = .34 + .66 * Math.exp(-(bx[i] * bx[i]) / (2 * 80 * 80) - Math.pow(d - 150, 2) / (2 * 95 * 95)); }
    k += nf; fila++;
  }
  const quietos = []; for (let i = 0; i < N; i++) if (D.cat[i] === 2) quietos.push(i);
  const AN = new THREE.InstancedMesh(new THREE.RingGeometry(1.0, 1.6, 32), new THREE.MeshBasicMaterial({color: 0xffffff, side: THREE.DoubleSide, transparent: true, depthWrite: false}), quietos.length);
  AN.frustumCulled = false; AN.renderOrder = 3; const corA = new Float32Array(quietos.length * 3); AN.instanceColor = new THREE.InstancedBufferAttribute(corA, 3); S.add(AN);
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0)), p4 = new THREE.Vector3(), s4v = new THREE.Vector3();
  const {mx, cor} = I, APAG = [.11, .15, .2], CINZA = [.08, .105, .14], VERDE = [.01, .7, .43], SOL = [1.0, .6, .05], CORAL = [1.0, .22, .14], PRETO = [.012, .016, .022];
  function quadro(t, c) {
    if (!c.ativo) return;
    const kc = E.io(clamp(t / 8600));
    cam.position.set(lerp(-9, 0, kc), lerp(H + 9, H, kc), lerp(26, 0, kc)); cam.rotation.set(-PITCH + lerp(-.012, 0, kc), lerp(-.02, 0, kc), 0); cam.updateMatrixWorld();
    const luzIn = seg(t, 200, 1800, E.io);
    for (let s = 0; s < N; s++) {   // s = posição na formação (0 = frente); a instância s guarda o assinante pos[s], para o 2D desenhar de trás para a frente
      const i = pos[s], ct = D.cat[i], o = s * 16, ui = u[i], j = s * 3, ent = E.out5(clamp((t - 300 - ui * 1500) / 900));
      let y = 0, sy = ent, lum = .5 * luzIn, r = APAG[0], g = APAG[1], b = APAG[2];
      if (ct <= 1) { const w = E.out(clamp((t - 2700 - ui * 1500) / 480)); r = lerp(r, VERDE[0], w); g = lerp(g, VERDE[1], w); b = lerp(b, VERDE[2], w); lum = lerp(lum, .95, w); }
      else if (ct !== 2) { const w = E.out(clamp((t - 2700 - ui * 1500) / 480)); r = lerp(r, CINZA[0], w); g = lerp(g, CINZA[1], w); b = lerp(b, CINZA[2], w); lum = lerp(lum, .42, w); }
      if (ct === 1) { const w = clamp((t - 4300 - rnd[i] * 620) / 760), e = E.out(w); r = lerp(r, SOL[0], e); g = lerp(g, SOL[1], e); b = lerp(b, SOL[2], e); lum = lerp(lum, 1.5, e); y = E.back(w) * .9; sy *= 1 + .12 * e; }
      if (ct === 2) { const w = clamp((t - 5900 - rnd[i] * 900) / 900), e = E.io(w); r = lerp(r, PRETO[0], e); g = lerp(g, PRETO[1], e); b = lerp(b, PRETO[2], e); lum = lerp(lum, 1, e); sy *= 1 - .3 * e; }
      mx[o] = 1; mx[o + 5] = Math.max(.0001, sy); mx[o + 10] = 1; mx[o + 12] = bx[i]; mx[o + 13] = y; mx[o + 14] = bz[i]; mx[o + 15] = 1;
      lum *= foco[i]; cor[j] = r * lum; cor[j + 1] = g * lum; cor[j + 2] = b * lum;
    }
    I.atualiza();
    quietos.forEach((i, q) => {
      const w = clamp((t - 6100 - rnd[i] * 900) / 700);
      p4.set(bx[i], 2.2, bz[i]); s4v.setScalar(Math.max(.0001, E.back(w))); m4.compose(p4, q4, s4v); AN.setMatrixAt(q, m4);
      const br = 2.2 * (1 - .15 * clamp((t - 6100 - rnd[i] * 900 - 700) / 900)); corA[q * 3] = CORAL[0] * br; corA[q * 3 + 1] = CORAL[1] * br; corA[q * 3 + 2] = CORAL[2] * br;
    });
    AN.instanceMatrix.needsUpdate = true; AN.instanceColor.needsUpdate = true;
    P3.render(S, cam, {bloom: .34, raio: .6, limiar: .9});
  }
  // sem WebGL: o anel dos parados vira um traço coral sobre a figura apagada
  S.userData.extra2d = (ctx, proj) => { ctx.strokeStyle = '#FF8A7A'; ctx.lineWidth = 2.4; const p = new THREE.Vector3(); ctx.beginPath();
    for (const i of quietos) { if (!AN.count) break; p.set(bx[i], 2.2, bz[i]); const [x, y] = proj(p), w = Math.max(3, 1200 / -bz[i]); ctx.moveTo(x - w, y); ctx.lineTo(x + w, y); } ctx.globalAlpha = S.userData.anel || 0; ctx.stroke(); ctx.globalAlpha = 1; };
  const q0 = quadro; return {quadro(t, c) { S.userData.anel = clamp((t - 6300) / 900); q0(t, c); }};
})();
