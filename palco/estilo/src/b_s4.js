/* B · Slide 4 — a régua em volume. Cada cubo é um assinante com score; as pilhas são o histograma real, em três raias.
   Corte 1: um vidro verde em p* e tudo à direita acende. Corte 2: o vidro Sol desliza só pelo mensal e a curva de lucro se desenha no ar, no mesmo eixo.
   Corte 3: a raia dos parados encolhe e fica coral: contexto, não score. */
const s4 = (() => {
  const S = B.cena(.0024), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1600), rot = $('#rot4');
  B.chao(S, {espelho: true, rug: .9, metal: 0, cor: 0x04070c, op: .88});
  const chave = new THREE.DirectionalLight(0xfff3e0, 2.6); chave.position.set(-70, 150, 130); S.add(chave);
  const contra = new THREE.DirectionalLight(0x9ec1ff, 1.8); contra.position.set(90, 70, -200); S.add(contra);
  const SM = .72, xw = s => -70 + Math.sqrt(Math.max(0, s) / SM) * 140, PC = .62, COL = 3, FUN = 2, ZL = [6, -2, 14];   // raias: mensal, anual ativo, anual parado (à frente)
  const idx = [[], [], []];
  for (let i = 0; i < D.n; i++) { const f = D.fila[i]; if (f === 2 || D.score[i] < 0) continue; idx[f === 3 ? 2 : f].push(i); }
  const n = idx[0].length + idx[1].length + idx[2].length;
  const I = B.instancias(S, new ADD.RoundedBoxGeometry(.52, .52, .52, 2, .09), B.matEmissor({roughness: .28}, .5), n, true);
  const px = new Float32Array(n), py = new Float32Array(n), pz = new Float32Array(n), dl = new Float32Array(n), sc = new Float32Array(n), ct = new Uint8Array(n), ln = new Uint8Array(n), fx = new Float32Array(n);
  let m = 0; const topo = [{}, {}, {}];
  idx.forEach((a, L) => { a.sort((i, j) => D.score[i] - D.score[j]); const h = topo[L];
    a.forEach((i, r) => { const b = Math.floor((xw(D.score[i]) + 70) / (PC * COL)), q = h[b] = (h[b] || 0) + 1, k = q - 1, c = k % COL, f = Math.floor(k / COL) % FUN, cam_ = Math.floor(k / (COL * FUN));
      px[m] = -70 + b * PC * COL + c * PC + PC / 2; py[m] = cam_ * PC + PC / 2; pz[m] = ZL[L] + (f - (FUN - 1) / 2) * PC;
      dl[m] = r / a.length; sc[m] = D.score[i]; ct[m] = D.cat[i]; ln[m] = L; fx[m] = (px[m] + 70) / 140; m++; }); });
  const alturaEm = (L, s) => Math.ceil((topo[L][Math.floor((xw(s) + 70) / (PC * COL))] || 0) / (COL * FUN)) * PC;
  // chão da régua e vidros
  const caixa = (w, h, d, x, y, z, cor, op = 1, ad = false) => { const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({color: cor, transparent: true, opacity: op, depthWrite: !ad && op === 1, blending: ad ? THREE.AdditiveBlending : THREE.NormalBlending})); me.position.set(x, y, z); me.renderOrder = 5; S.add(me); return me; };
  const eixo = caixa(142, .1, .16, 0, .06, 17.6, 0x9fb3c6);
  const marcas = [0, .02, .05, .1, .2, .3, .4, .6].map(s => { caixa(.14, .1, 1.1, xw(s), .06, 18.1, 0x9fb3c6); return {el: B.rotulo(rot, s === 0 ? '0' : fmt(s * 100) + '%', 'tick4'), p: new THREE.Vector3(xw(s), 0, 19.6)}; });
  const raias = [['Mensal', '6.107', 0, -34], ['Anual ativo', '5.787', 1, -62], ['Anual parado', '609', 2, -8]].map(a => ({el: B.rotulo(rot, `${a[0]} <small>${a[1]}</small>`, 'raia4'), p: new THREE.Vector3(-73.5, 0, ZL[a[2]]), dy: a[3]}));
  const xP = xw(D.k.p_star_P1), HV = 40;
  const v1 = caixa(.08, HV, 11, xP, HV / 2, 2, 0x1FD69B, .13, true), v1a = caixa(.16, .16, 11, xP, HV, 2, 0x7dffd6), v1b = caixa(.16, HV, .16, xP, HV / 2, 7.5, 0x7dffd6), v1c = caixa(.16, HV, .16, xP, HV / 2, -3.5, 0x7dffd6);
  const HS = 46, g2 = new THREE.Group(); S.add(g2);
  const mk = (w, h, d, y, z, cor, op, ad) => { const me = caixa(w, h, d, 0, y, z, cor, op, ad); S.remove(me); g2.add(me); return me; };
  mk(.08, HS, 2.6, HS / 2, ZL[0], 0xFFD25E, .22, true); mk(.2, .2, 2.6, HS, ZL[0], 0xffe9a8, 1); mk(.2, HS, .2, HS / 2, ZL[0] + 1.3, 0xffe9a8, 1); mk(.2, HS, .2, HS / 2, ZL[0] - 1.3, 0xffe9a8, 1);
  // curva de lucro no ar (mesmo eixo x do mensal)
  const Y0 = 42, KL = 1 / 620, TMIN = .15, cpts = D.curva.filter(c => c[0] >= TMIN && c[0] <= .62).reverse().map(c => new THREE.Vector3(xw(c[0]), Y0 + c[1] * KL, ZL[0]));
  const tubo = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(cpts), 260, .17, 8), new THREE.MeshBasicMaterial({color: 0xffffff})); S.add(tubo);
  const nTubo = tubo.geometry.index.count, zero = caixa(xw(.62) - xw(TMIN), .06, .06, (xw(.62) + xw(TMIN)) / 2, Y0, ZL[0], 0x7f93a6, .9);
  const bola = new THREE.Mesh(new THREE.SphereGeometry(.55, 20, 14), new THREE.MeshBasicMaterial({color: 0xFFD25E})); S.add(bola);
  const tCorte = t => t < 9500 ? lerp(.60, .10, E.io(clamp((t - 7500) / 2000))) : lerp(.10, D.k.t_star, E.out5(clamp((t - 9700) / 1300)));
  const lucroEm = s => { const c = D.curva; const k = Math.min(c.length - 2, Math.max(0, Math.floor((s - c[0][0]) / .005))), w = clamp((s - c[k][0]) / .005); return lerp(c[k][1], c[k + 1][1], w); };
  // rótulos
  const R1 = {el: B.rotulo(rot, `<span class="k">Corte 1 · score ≥ 1,7%</span><span class="n" style="color:var(--vital)" id="b1n">10.603</span><span class="d">recebem o desafio grátis</span><small>errar aqui custa R$ 0,51</small>`, 'rot4'), p: new THREE.Vector3(xP + 2.5, 41, -2)};
  const R2 = {el: B.rotulo(rot, `<span class="k">Corte 2 · t* = 0,30 · mensal</span><span class="n"><span class="sol" id="b2n">283</span></span><span class="d">entram no teste do cupom</span><small>errar aqui queima R$ 5,91</small>`, 'rot4'), p: new THREE.Vector3(xw(.30) + 3.5, 33, 6)};
  const R3 = {el: B.rotulo(rot, `<span class="k">Corte 3 · contexto</span><span class="n" style="color:var(--pulso)">549</span><span class="d">ficam em silêncio</span>`, 'rot4'), p: new THREE.Vector3(xw(.53), 2, 14)};
  R3.el.style.cssText = 'left:96px;top:600px;transform:none';
  const LE = {el: B.rotulo(rot, '', 'leit'), p: new THREE.Vector3()}, CT = {el: B.rotulo(rot, 'lucro do cupom por ciclo', 'eixo-r'), p: new THREE.Vector3(xw(.62), Y0 - 1.2, ZL[0])};
  const cl = D.clientes, pinos = [[cl[0], 0, 'C1 · 0,44', 'cupom', 0xFFD25E], [cl[1], 0, 'C2 · 0,27', 'só desafio', 0x1FD69B], [cl[2], 2, 'C3 · 0,32', 'quieto', 0xFF7563]].map((a, k) => {
    const y = alturaEm(a[1], a[0].score) + 1.3, p = new THREE.Vector3(xw(a[0].score), y, ZL[a[1]]);
    const e = new THREE.Mesh(new THREE.SphereGeometry(.6, 20, 14), new THREE.MeshBasicMaterial({color: a[4]})); e.position.copy(p); S.add(e);
    return {el: B.rotulo(rot, `<b>${a[2]}</b>${a[3]}`, 'pino4'), p, e, k}; });
  const b2n = $('#b2n');
  const {mx, cor} = I;
  const NEU = [.2, .25, .31], VERDE = [.02, .72, .45], SOL = [1.3, .78, .08], HOLD = [.085, .11, .15], CORAL = [.82, .2, .13];

  function quadro(t, c) {
    if (!B.ativo(c)) return;
    const kc = E.io(clamp(t / 16900)), ki = E.out5(clamp(t / 3600));
    cam.position.set(lerp(-62, -36, ki) + kc * 6, lerp(122, 102, ki) - kc * 2, lerp(284, 246, ki) - kc * 6); cam.lookAt(18, 41, 0); cam.updateMatrixWorld();
    const tc = tCorte(t), xc = xw(tc), on2 = t > 7300, o2 = seg(t, 7300, 500), s1 = seg(t, 4400, 800, E.out5);
    [v1, v1a, v1b, v1c].forEach(o => { o.scale.y = Math.max(.001, s1); o.position.y = (o === v1a ? HV : HV / 2) * s1; o.visible = t > 4400; });
    g2.position.x = xc; g2.visible = on2; g2.scale.y = Math.max(.001, E.out5(o2));
    const tmin = t < 9500 ? Math.max(TMIN, tc) : TMIN, fr = on2 ? clamp((.62 - tmin) / (.62 - TMIN)) : 0;
    tubo.geometry.setDrawRange(0, Math.floor(nTubo * fr / 6) * 6); tubo.visible = on2; zero.visible = on2; zero.material.opacity = o2 * .9;
    const lu = lucroEm(tc); bola.position.set(xc, Math.max(Y0 - 6.6, Y0 + lu * KL), ZL[0]); bola.visible = on2;
    let nCup = 0;
    for (let i = 0; i < n; i++) {
      const w = E.out5(clamp((t - 1900 - dl[i] * 1500) / 1000)), L = ln[i], cc = ct[i], o = i * 16, j = i * 3;
      let col = NEU, lum = 1, esc = w, y = py[i] + (1 - w) * (26 + (i % 7) * 3);
      if (L < 2) { const contat = cc <= 1;
        if (contat && t > 4600 + fx[i] * 1500) col = VERDE; if (!contat && t > 4600) col = HOLD;
        if (on2 && L === 0 && contat && sc[i] >= tc) { col = SOL; nCup++; } }
      else { const q = E.io(clamp((t - 11800 - dl[i] * 700) / 700)); if (q > 0) { col = cc === 2 ? CORAL : HOLD; esc *= 1 - .42 * q; } }
      mx[o] = esc; mx[o + 5] = esc; mx[o + 10] = esc; mx[o + 12] = px[i]; mx[o + 13] = y; mx[o + 14] = pz[i]; mx[o + 15] = 1;
      cor[j] = col[0] * lum; cor[j + 1] = col[1] * lum; cor[j + 2] = col[2] * lum;
    }
    I.atualiza();
    // rótulos presos
    const vis = seg(t, 2400, 800);
    marcas.forEach(q => { q.el.style.opacity = vis; B.ancora(q.el, q.p, cam, 0, 6, '-50%,0'); });
    raias.forEach((q, k) => { q.el.style.opacity = seg(t, 2400 + k * 200, 700); const xy = B.ancora(q.el, q.p, cam, 0, q.dy, '0,-50%'); q.el.style.transform = `translate(96px,${xy[1].toFixed(1)}px) translate(0,-50%)`; });
    R1.el.style.opacity = seg(t, 4700, 700); B.ancora(R1.el, R1.p, cam, 0, 0, '0,-100%');
    R2.el.style.opacity = seg(t, 7700, 700); B.ancora(R2.el, R2.p, cam, 0, 0, '0,0');
    R3.el.style.opacity = seg(t, 11900, 700);
    LE.el.style.opacity = o2; LE.p.set(xc, HS + 1.2, ZL[0]); B.ancora(LE.el, LE.p, cam, 10, -4, '0,-100%');
    LE.el.textContent = `t = ${fmt(tc, 2)} · ${lu < 0 ? '−' : '+'}R$ ${Math.abs(lu) >= 1000 ? fmt(Math.abs(lu) / 1000, 1) + ' mil' : fmt(Math.abs(lu))}`; LE.el.style.color = lu < 0 ? '#FF7563' : '#FFD25E';
    CT.el.style.opacity = seg(t, 10300, 500); B.ancora(CT.el, CT.p, cam, 0, 0, '-100%,0');
    pinos.forEach(q => { const o = seg(t, 12300 + q.k * 200, 500); q.el.style.opacity = o; q.e.visible = o > 0; q.e.scale.setScalar(Math.max(.001, E.back(o))); B.ancora(q.el, q.p, cam, q.k === 2 ? 14 : 0, q.k === 2 ? 6 : -14, q.k === 2 ? '0,-50%' : '-50%,-100%'); });
    if (on2) b2n.textContent = fmt(t > 10900 ? D.k.cupom : nCup);
    B.render(S, cam, {bloom: .34, raio: .55, limiar: .9, focoLonge: 420, focoPx: 3, focoPerto: 40});
  }
  return {quadro};
})();
