/* Capa (palco): o relevo do risco. 14.753 colunas, uma por pagante, em espiral: no centro, o maior score; a altura é o risco
   previsto em raiz (azul = LightGBM). O movimento é a explicação: as colunas sobem conforme o modelo pontua cada pessoa
   (do mais arriscado para fora); depois, os anuais parados afundam e deixam no lugar um anel coral: o modelo os vê, a regra os cala. */
CENAS.capa = (() => {
  const N = D.n, S = P3.cena(.0021), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 2000);
  cam.setViewOffset(1920, 1080, 960 - 1330, 540 - 620, 1920, 1080);   // o relevo mora à direita; o texto, à esquerda
  P3.chao(S, .86);
  const chave = new THREE.DirectionalLight(0xdfe9ff, 2.4); chave.position.set(-120, 160, 120); S.add(chave);
  const contra = new THREE.DirectionalLight(0x8fb0ff, 2.2); contra.position.set(140, 90, -220); S.add(contra);
  const geo = new THREE.BoxGeometry(.5, 1, .5); geo.translate(0, .5, 0);
  // espiral de Vogel por posto de score (0 = maior risco, no centro); sem score (renovação desligada) fica na borda, rente ao chão
  const ordem = [...Array(N).keys()].sort((a, b) => D.score[b] - D.score[a]);
  const px = new Float32Array(N), pz = new Float32Array(N), h = new Float32Array(N), posto = new Float32Array(N), C = .62, GA = Math.PI * (3 - Math.sqrt(5));
  ordem.forEach((i, k) => { const r = C * Math.sqrt(k + .5), a = k * GA; px[i] = r * Math.cos(a); pz[i] = r * Math.sin(a); posto[i] = k / N;
    h[i] = D.score[i] < 0 ? .12 : .25 + 30 * Math.sqrt(clamp(D.score[i] / .72)); });
  const slot = [...Array(N).keys()].sort((a, b) => pz[a] - pz[b]);   // instâncias de trás para a frente (o 2D pinta nessa ordem)
  const I = P3.instancias(S, geo, P3.matEmissor({roughness: .34}, .45), N, {larg: .5, alt: 1});
  const quietos = []; for (let i = 0; i < N; i++) if (D.cat[i] === 2) quietos.push(i);
  const AN = new THREE.InstancedMesh(new THREE.RingGeometry(.62, .95, 28), new THREE.MeshBasicMaterial({color: 0xffffff, side: THREE.DoubleSide, transparent: true, depthWrite: false}), quietos.length);
  AN.frustumCulled = false; AN.renderOrder = 3; const corA = new Float32Array(quietos.length * 3); AN.instanceColor = new THREE.InstancedBufferAttribute(corA, 3); S.add(AN);
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0)), p4 = new THREE.Vector3(), s4v = new THREE.Vector3();
  const BAIXO = [.035, .06, .13], ALTO = [.42, .55, 1.05], SEM = [.05, .065, .085], PRETO = [.012, .016, .024], CORAL = [1.0, .26, .17];
  const {mx, cor} = I, rnd = i => hash(i * 7 + 3);
  let estado = {anel: 0};
  function quadro(t) {
    const kc = E.io(clamp(t / 7600)), ang = lerp(-.34, -.06, kc), dist = lerp(330, 300, kc), alt = lerp(205, 176, kc);
    cam.position.set(Math.sin(ang) * dist, alt, Math.cos(ang) * dist); cam.lookAt(0, 4, 0); cam.updateMatrixWorld();
    const luz = seg(t, 100, 1400, E.io);
    for (let s = 0; s < N; s++) {
      const i = slot[s], o = s * 16, j = s * 3, ct = D.cat[i];
      const sobe = E.out5(clamp((t - 900 - posto[i] * 2600) / 900));
      let sy = Math.max(.02, h[i] * sobe), w = clamp(h[i] / 30), r = lerp(BAIXO[0], ALTO[0], w), g = lerp(BAIXO[1], ALTO[1], w), b = lerp(BAIXO[2], ALTO[2], w), lum = .35 + .65 * luz;
      if (D.score[i] < 0) { r = SEM[0]; g = SEM[1]; b = SEM[2]; }
      if (ct === 2) { const q = E.io(clamp((t - 4500 - rnd(i) * 900) / 900)); sy = Math.max(.02, sy * (1 - .97 * q)); r = lerp(r, PRETO[0], q); g = lerp(g, PRETO[1], q); b = lerp(b, PRETO[2], q); }
      mx[o] = 1; mx[o + 5] = sy; mx[o + 10] = 1; mx[o + 12] = px[i]; mx[o + 13] = 0; mx[o + 14] = pz[i]; mx[o + 15] = 1;
      cor[j] = r * lum; cor[j + 1] = g * lum; cor[j + 2] = b * lum;
    }
    I.atualiza();
    quietos.forEach((i, q) => {   // o anel fica onde a coluna estava: no alto, vazado
      const w = clamp((t - 4700 - rnd(i) * 900) / 700);
      p4.set(px[i], h[i] + .2, pz[i]); s4v.setScalar(Math.max(.0001, E.back(w))); m4.compose(p4, q4, s4v); AN.setMatrixAt(q, m4);
      corA[q * 3] = CORAL[0] * 1.5; corA[q * 3 + 1] = CORAL[1] * 1.5; corA[q * 3 + 2] = CORAL[2] * 1.5;
    });
    AN.instanceMatrix.needsUpdate = true; AN.instanceColor.needsUpdate = true;
    estado.anel = clamp((t - 4700) / 1200);
    P3.render(S, cam, {bloom: .3, raio: .55, limiar: .92});
  }
  S.userData.extra2d = (ctx, proj) => { if (estado.anel <= 0) return; ctx.strokeStyle = '#FF7563'; ctx.lineWidth = 1.6; ctx.globalAlpha = estado.anel; const p = new THREE.Vector3();
    for (const i of quietos) { p.set(px[i], h[i] + .2, pz[i]); const [x, y] = proj(p); ctx.beginPath(); ctx.ellipse(x, y, 3.2, 1.8, 0, 0, 6.3); ctx.stroke(); } ctx.globalAlpha = 1; };
  return {quadro(t, c) { if (c.ativo) quadro(t); }};
})();
