/* B · Slide 2 — o quadrante vira palco. Cada segmento é um cilindro: base = pagantes, posição = (lift, R$ por pessoa), ALTURA = R$ em risco total.
   A câmera começa de cima (lê-se o quadrante) e desce: as alturas aparecem e mostram que o total segue o tamanho, não o risco.
   Depois viaja até o experimento: 100 anuais ativos de pé, 100 anuais parados deitados; a lâmina de luz (a mensagem) passa pelos dois. */
const s2 = (() => {
  const S = B.cena(.0022), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1600), rot = $('#rot2');
  B.chao(S, {espelho: true, rug: .9, metal: 0, cor: 0x04070c});
  const chave = new THREE.DirectionalLight(0xfff3e0, 2.4); chave.position.set(-90, 170, 120); chave.castShadow = true; chave.shadow.mapSize.set(4096, 4096); chave.shadow.radius = 6; chave.shadow.bias = -0.0005;
  Object.assign(chave.shadow.camera, {left: -130, right: 190, top: 110, bottom: -110, near: 10, far: 520}); S.add(chave);
  const contra = new THREE.DirectionalLight(0x9ec1ff, 1.6); contra.position.set(80, 60, -200); S.add(contra);
  // ---- quadrante no chão
  const lg = Math.log, LX = [.68, 2.0], VY = [9, 29.5], WX = 64, WZ = 40;
  const X = l => -WX + (lg(l) - lg(LX[0])) / (lg(LX[1]) - lg(LX[0])) * 2 * WX, Z = v => WZ - (lg(v) - lg(VY[0])) / (lg(VY[1]) - lg(VY[0])) * 2 * WZ;
  const xm = X(1), zm = Z(D.vpp_cart);
  const barra = (w, d, x, z, cor, op = 1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, .12, d), new THREE.MeshBasicMaterial({color: cor, transparent: true, opacity: op})); m.position.set(x, .08, z); S.add(m); return m; };
  const eixos = [barra(.35, 2 * WZ, xm, 0, 0xcfe0ea), barra(2 * WX, .35, 0, zm, 0xcfe0ea)];
  const moldura = [barra(2 * WX, .12, 0, -WZ, 0x3a4c5e), barra(2 * WX, .12, 0, WZ, 0x3a4c5e), barra(.12, 2 * WZ, -WX, 0, 0x3a4c5e), barra(.12, 2 * WZ, WX, 0, 0x3a4c5e)];
  const tap = new THREE.Mesh(new THREE.PlaneGeometry(WX - xm, WZ + zm), new THREE.MeshBasicMaterial({color: 0x1FD69B, transparent: true, opacity: .07, depthWrite: false}));
  tap.rotation.x = -Math.PI / 2; tap.position.set((WX + xm) / 2, .05, (zm - WZ) / 2); tap.renderOrder = 2; S.add(tap);
  // ---- cilindros (com afastamento mínimo para não se atravessarem)
  const segs = D.segs.map(s => ({s, x: X(s.lift), z: Z(s.vpp), r: .155 * Math.sqrt(s.n), h: 1 + s.vr / 46008 * 14}));
  for (let it = 0; it < 80; it++) for (const a of segs) for (const b of segs) if (a !== b) {
    const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz) || .01, falta = a.r + b.r + .9 - d;
    if (falta > 0) { const f = falta / d * .5, pa = b.r / (a.r + b.r), pb = 1 - pa; a.x -= dx * f * pa * 2; a.z -= dz * f * pa * 2; b.x += dx * f * pb * 2; b.z += dz * f * pb * 2; }
  }
  const DESL = {corrida_prova: [40, -34], perdendo: [-40, -40], pedal: [24, -74], corrida_longa: [92, -30], caminhada: [-30, -78], corrida_10k: [44, 88], corrida_5k: [-60, -34], estudio: [-100, -16], forca: [34, -64], companhia: [-70, 46], pausa: [50, 40]};
  segs.forEach((z, k) => {
    const s = z.s, pausa = s.quad === 'Não acordar', pri = s.quad === 'Priorizar';
    const cor = pausa ? 0xFF7563 : pri ? 0x12B886 : 0x51657a;
    const mat = new THREE.MeshPhysicalMaterial({color: cor, roughness: .22, metalness: 0, clearcoat: 1, clearcoatRoughness: .12, emissive: cor, emissiveIntensity: pausa ? .5 : pri ? .34 : .1,
      transparent: pausa || s.validar, opacity: pausa ? .2 : s.validar ? .62 : 1});
    z.m = new THREE.Mesh(new THREE.CylinderGeometry(z.r, z.r, 1, 72, 1), mat); z.m.castShadow = !pausa; z.m.receiveShadow = true; z.m.renderOrder = 3; S.add(z.m);
    z.aro = new THREE.Mesh(new THREE.TorusGeometry(z.r, pausa ? .34 : .16, 12, 96), new THREE.MeshBasicMaterial({color: pausa ? 0xFF7563 : pri ? 0x5dffc6 : 0x9fb3c6})); z.aro.rotation.x = Math.PI / 2; z.aro.renderOrder = 4; S.add(z.aro);
    if (pausa) { z.aro0 = new THREE.Mesh(new THREE.TorusGeometry(z.r, .34, 12, 96), z.aro.material); z.aro0.rotation.x = Math.PI / 2; z.aro0.position.set(z.x, .3, z.z); S.add(z.aro0); }
    z.ord = [...D.segs].sort((a, b) => a.lift - b.lift).indexOf(s);
    const dest = s.id === 'perdendo';
    z.el = B.rotulo(rot, dest ? `<span>${s.nome} · 1,62×</span><small>${fmt(s.n)} pagantes · R$ ${fmt(s.vr / 1000, 1)} mil</small>` : `${s.nome}${pausa ? ' · não acordar' : ''}<small>${fmt(s.n)} · ${fmt(s.lift, 2)}× · R$ ${fmt(s.vr / 1000, 1)} mil${s.validar ? ' · a validar' : ''}</small>`, 'seg-r' + (dest ? ' dest' : pausa ? ' pausa' : ''));
    z.topo = new THREE.Vector3(); z.d = DESL[s.id];
  });
  const qn = [['Priorizar', WX - 2, -WZ + 5, '-100%,-50%'], ['Proteger', -WX + 2, -WZ + 5, '0,-50%'], ['Manter', -WX + 2, WZ - 4, '0,-50%'], ['Monitorar', WX - 2, WZ - 4, '-100%,-50%']].map(a => ({el: B.rotulo(rot, a[0], 'q-nome'), p: new THREE.Vector3(a[1], 0, a[2]), al: a[3]}));
  const ex = [{el: B.rotulo(rot, 'lift de risco →', 'eixo-r'), p: new THREE.Vector3(26, 0, WZ + 5), al: '-50%,0'}, {el: B.rotulo(rot, '↑ R$ em risco por pessoa', 'eixo-r'), p: new THREE.Vector3(-WX, 0, -WZ - 4), al: '0,-100%'},
              {el: B.rotulo(rot, 'risco médio 1,0×', 'eixo-r'), p: new THREE.Vector3(xm + 1.5, 0, -WZ - 5), al: '0,-100%'}];

  // ---- o experimento: dois grupos de 100
  const GX = [112, 150], GZ = -6, PASSO = 2.5, NF = 200;
  const I = B.instancias(S, B.figura(), B.matEmissor({roughness: .3}, .5), NF, true); I.M.castShadow = true;
  const figs = [];
  for (let gI = 0; gI < 2; gI++) for (let j = 0; j < 100; j++) { const lin = Math.floor(j / 10), col = j % 10;       // lin 0 = fileira da frente (junto da saída)
    figs.push({gI, j, lin, col, x: GX[gI] + (col - 4.5) * PASSO, z: GZ + 11 - lin * PASSO, r: hash(gI * 100 + j)}); }
  const antes = [Math.round(D.k.ativo[0]), Math.round(D.k.parado[0])], depois = [Math.round(D.k.ativo[1]), Math.round(D.k.parado[1])];
  const tablado = GX.map((x, gI) => { const m = new THREE.Mesh(new ADD.RoundedBoxGeometry(29, .5, 29, 4, .25), new THREE.MeshStandardMaterial({color: 0x0d1722, roughness: .85, metalness: 0})); m.position.set(x, .25, GZ); m.receiveShadow = true; S.add(m);
    const b = new THREE.Mesh(new THREE.BoxGeometry(29, .1, .22), new THREE.MeshBasicMaterial({color: gI ? 0xFF7563 : 0x8fa5b8})); b.position.set(x, .56, GZ + 14.3); S.add(b); return m; });
  const lamina = new THREE.Mesh(new THREE.PlaneGeometry(40, 26), new THREE.MeshBasicMaterial({color: 0xdff6ff, transparent: true, opacity: .0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending}));
  lamina.rotation.y = Math.PI / 2; lamina.position.set(90, 13, GZ + 4); lamina.renderOrder = 6; S.add(lamina);
  const fio = new THREE.Mesh(new THREE.BoxGeometry(.3, .3, 40), new THREE.MeshBasicMaterial({color: 0xffffff})); S.add(fio);
  const cerca = new THREE.Mesh(new THREE.TorusGeometry(22.5, .32, 10, 160), new THREE.MeshBasicMaterial({color: 0xFF7563})); cerca.rotation.x = Math.PI / 2; cerca.position.set(GX[1], .7, GZ); S.add(cerca);
  const nCerca = cerca.geometry.index.count;
  const NEU = [.34, .4, .47], DORME = [.15, .19, .26], CORAL = [1.0, .26, .16], VERDE = [.02, .8, .5];
  const T_ON = 7300, D_ON = 1300, X_ON = [GX[0] - 18, GX[1] + 18];
  const {mx, cor} = I, m4 = new THREE.Matrix4(), e4 = new THREE.Euler(), q4 = new THREE.Quaternion(), p4 = new THREE.Vector3(), s4v = new THREE.Vector3(1, 1, 1);
  // câmeras: zenital → três quartos → travelling até o experimento
  const POSES = [{p: [6, 262, -18], a: [6, 0, -22]}, {p: [-50, 86, 172], a: [-17, 21, 0]}, {p: [107, 44, 100], a: [126, 4, -2]}];
  const va = new THREE.Vector3(), expA = $('#expA'), expB = $('#expB');
  function pose(t) {
    const k1 = E.io(clamp((t - 2300) / 2200)), k2 = E.io5(clamp((t - 5200) / 1900));
    const P = i => POSES[i].p, A = i => POSES[i].a, L = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
    let p = L(P(0), P(1), k1), a = L(A(0), A(1), k1); p = L(p, P(2), k2); a = L(a, A(2), k2);
    const d = clamp((t - 7000) / 6500) * 2.5; cam.position.set(p[0] + d, p[1], p[2] - d); cam.lookAt(a[0], a[1], a[2]); cam.updateMatrixWorld();
    return [k1, k2];
  }
  pose(99999); { const a = B.ancora(expA, va.set(GX[0] - 14.5, 0, GZ + 14.5), cam, 0, 0, '0,0'), b = B.ancora(expB, va.set(GX[1] - 14.5, 0, GZ + 14.5), cam, 0, 0, '0,0');
    expA.style.cssText += `;left:${Math.round(a[0])}px;top:852px;transform:none`; expB.style.cssText += `;left:${Math.round(b[0])}px;top:852px;transform:none`; }

  function quadro(t, c) {
    if (!B.ativo(c)) return;
    const [k1, k2] = pose(t);
    const vis = seg(t, 900, 900);
    eixos.forEach(e => e.material.opacity = vis); moldura.forEach(e => e.material.opacity = vis * .9); tap.material.opacity = .07 * vis;
    for (const z of segs) {
      const t0 = 1300 + z.ord * 120, cresce = E.back(clamp((t - t0) / 650)), sobe = E.out5(clamp((t - 2700 - z.ord * 90) / 1500));
      const h = lerp(.3, z.h, sobe), r = Math.max(.001, cresce);
      z.m.scale.set(r, h, r); z.m.position.set(z.x, h / 2, z.z); z.aro.scale.setScalar(r); z.aro.position.set(z.x, h, z.z); if (z.aro0) z.aro0.scale.setScalar(r);
      z.topo.set(z.x, h, z.z);
      const op = seg(t, 3900 + z.ord * 70, 500) * (1 - k2);
      z.el.style.opacity = op; if (op > 0) B.ancora(z.el, z.topo, cam, z.d[0], z.d[1], z.d[0] < -20 ? '-100%,-50%' : z.d[0] > 20 ? '0,-50%' : '-50%,-50%');
    }
    const oq = seg(t, 1200, 800) * (1 - k2);
    for (const q of qn) { q.el.style.opacity = oq; if (oq > 0) B.ancora(q.el, q.p, cam, 0, 0, q.al); }
    for (const q of ex) { const o = oq * (q === ex[0] ? k1 : 1); q.el.style.opacity = o; if (o > 0) B.ancora(q.el, q.p, cam, 0, 12, q.al); }
    // experimento
    const xo = lerp(X_ON[0], X_ON[1], E.io(clamp((t - T_ON) / D_ON))), on = seg(t, T_ON - 300, 300) * (1 - seg(t, T_ON + D_ON, 500));
    lamina.position.x = xo; lamina.material.opacity = .16 * on; fio.position.set(xo, .7, GZ + 4); fio.material.opacity = on; fio.visible = on > .01;
    for (let n = 0; n < NF; n++) {
      const f = figs[n], gI = f.gI, ent = E.out5(clamp((t - 5300 - f.lin * 60 - f.col * 25) / 700));
      const sai0 = f.j < antes[gI] ? E.io(clamp((t - 6500 - f.j * 45) / 700)) : 0;
      const tw = T_ON + D_ON * clamp((f.x - X_ON[0]) / (X_ON[1] - X_ON[0])), toque = clamp((t - tw) / 800);
      let fora = sai0, r, g, b, lum = 1, deit = gI === 1 ? 1 : 0;
      if (gI === 0) { const volta = f.j >= depois[0] && f.j < antes[0] ? E.io(toque) : 0; fora = sai0 - volta;
        if (f.j < antes[0]) { const a = volta > 0 ? CORAL : NEU, bb = volta > 0 ? VERDE : CORAL, w = volta > 0 ? volta : sai0; r = lerp(a[0], bb[0], w); g = lerp(a[1], bb[1], w); b = lerp(a[2], bb[2], w); lum = 1 + .25 * w; } else { r = NEU[0]; g = NEU[1]; b = NEU[2]; }
      } else { const novo = f.j >= antes[1] && f.j < depois[1] ? E.io(toque) : 0, w = Math.max(sai0, novo); fora = w; deit = 1 - E.out5(clamp(w * 2.2));
        r = lerp(DORME[0], CORAL[0], w); g = lerp(DORME[1], CORAL[1], w); b = lerp(DORME[2], CORAL[2], w); lum = 1 + .3 * w; }
      const zs = f.z + fora * (15.5 - f.lin * .4 + f.lin * PASSO * .0), zf = lerp(f.z, GZ + 17.5 + f.lin * PASSO, fora);
      const pulo = Math.sin(Math.PI * clamp((t - tw + 60) / 380)) * (gI === 0 || fora > 0 ? .5 : .18);
      e4.set(0, 0, deit * Math.PI / 2 * (f.r > .5 ? 1 : -1)); q4.setFromEuler(e4); p4.set(f.x, .5 + pulo * (1 - deit) + deit * .38, zf); s4v.setScalar(Math.max(.0001, ent));
      m4.compose(p4, q4, s4v); m4.toArray(mx, n * 16); cor[n * 3] = r * lum; cor[n * 3 + 1] = g * lum; cor[n * 3 + 2] = b * lum;
    }
    I.atualiza();
    cerca.geometry.setDrawRange(0, Math.floor(nCerca * E.io(clamp((t - 11000) / 1500)) / 6) * 6);
    B.render(S, cam, {bloom: .32, raio: .55, limiar: .9, focoLonge: lerp(200, 380, k2), focoPx: 3, focoPerto: 60});
  }
  return {quadro};
})();
