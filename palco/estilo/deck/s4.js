/* Slide 4 — janela de palco: a régua em volume. Cada cubo é um assinante com score; as pilhas são o histograma real, em três raias.
   Corte 1: vidro verde em p* e tudo à direita acende. Corte 2: o vidro Sol desliza só pelo mensal e a curva de lucro se desenha no ar, no mesmo eixo.
   Corte 3: a raia dos parados encolhe e fica coral (contexto, não score). Sem WebGL, a mesma cena sai em Canvas 2D. */
function reguaPalco(idRot, OX, OY, JW, JH, o = {}) {
  const S = P3.cena(.0022), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1600), rot = $(idRot), k = D.k;
  cam.setViewOffset(1920, 1080, 960 - (OX + JW / 2), 540 - (OY + JH / 2), 1920, 1080);
  P3.chao(S, .95);   // reflexo discreto: não passa por baixo dos ticks
  const chave = new THREE.DirectionalLight(0xfff3e0, 2.6); chave.position.set(-70, 150, 130); S.add(chave);
  const contra = new THREE.DirectionalLight(0x9ec1ff, 1.8); contra.position.set(90, 70, -200); S.add(contra);
  const SM = .72, xw = s => -70 + Math.sqrt(Math.max(0, s) / SM) * 140, PC = .62, COL = 3, FUN = 2, ZL = [6, -2, 14];   // raias: mensal, anual ativo, anual parado (à frente)
  const idx = [[], [], []];
  for (let i = 0; i < D.n; i++) { const f = D.fila[i]; if (f === 2 || D.score[i] < 0) continue; idx[f === 3 ? 2 : f].push(i); }
  const n = idx[0].length + idx[1].length + idx[2].length;
  const I = P3.instancias(S, new ADD.RoundedBoxGeometry(.52, .52, .52, 2, .09), P3.matEmissor({roughness: .28}, .5), n, {larg: .6, alt: .6});
  const px = new Float32Array(n), py = new Float32Array(n), pz = new Float32Array(n), dl = new Float32Array(n), sc = new Float32Array(n), ct = new Uint8Array(n), ln = new Uint8Array(n), fx = new Float32Array(n);
  let m = 0; const topo = [{}, {}, {}];
  [1, 0, 2].forEach(L => { const a = idx[L]; a.sort((i, j) => D.score[i] - D.score[j]); const h = topo[L];        // ordem de desenho: fundo → frente
    a.forEach((i, r) => { const b = Math.floor((xw(D.score[i]) + 70) / (PC * COL)), q = h[b] = (h[b] || 0) + 1, kk = q - 1, c = kk % COL, f = Math.floor(kk / COL) % FUN, cam_ = Math.floor(kk / (COL * FUN));
      px[m] = -70 + b * PC * COL + c * PC + PC / 2; py[m] = cam_ * PC + PC / 2; pz[m] = ZL[L] + (f - (FUN - 1) / 2) * PC;
      dl[m] = r / a.length; sc[m] = D.score[i]; ct[m] = D.cat[i]; ln[m] = L; fx[m] = (px[m] + 70) / 140; m++; }); });
  const alturaEm = (L, s) => Math.ceil((topo[L][Math.floor((xw(s) + 70) / (PC * COL))] || 0) / (COL * FUN)) * PC;
  const caixa = (w, h, d, x, y, z, cor, op = 1, ad = false) => { const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({color: cor, transparent: true, opacity: op, depthWrite: !ad && op === 1, blending: ad ? THREE.AdditiveBlending : THREE.NormalBlending})); me.position.set(x, y, z); me.renderOrder = 5; S.add(me); return me; };
  caixa(142, .1, .16, 0, .06, 17.6, 0x9fb3c6);
  const R = (h, cls) => P3.rotulo(rot, h, cls);
  const marcas = [0, .02, .05, .1, .2, .3, .4, .6].map(s => { caixa(.14, .1, 1.1, xw(s), .06, 18.1, 0x9fb3c6); return {el: R(s === 0 ? '0' : fmt(s * 100) + '%', 'tick4'), p: new THREE.Vector3(xw(s), 0, 19.6)}; });
  const eixoT = {el: R('score = risco de sair em 60 dias →', 'eixo-r')}; eixoT.el.style.cssText = 'left:auto;top:auto;right:36px;bottom:22px;transform:none';
  const raias = [['Mensal', 0, -30], ['Anual ativo', 1, -60], ['Anual parado', 2, -26]].map(a => ({el: R(`${a[0]}<small>${fmt(idx[a[1]].length)}</small>`, 'raia4'), p: new THREE.Vector3(-73.5, 0, ZL[a[1]]), dy: a[2]}));
  const xP = xw(k.p_star_P1), HV = 40, HS = 46;
  const v1 = [caixa(.08, HV, 11, xP, HV / 2, 2, 0x1FD69B, .13, true), caixa(.16, .16, 11, xP, HV, 2, 0x7dffd6), caixa(.16, HV, .16, xP, HV / 2, 7.5, 0x7dffd6), caixa(.16, HV, .16, xP, HV / 2, -3.5, 0x7dffd6)];
  const g2 = new THREE.Group(); S.add(g2);
  const mk = (w, h, d, y, z, cor, op, ad) => { const me = caixa(w, h, d, 0, y, z, cor, op, ad); S.remove(me); g2.add(me); return me; };
  mk(.08, HS, 2.6, HS / 2, ZL[0], 0xFFD25E, .22, true); mk(.2, .2, 2.6, HS, ZL[0], 0xffe9a8, 1); mk(.2, HS, .2, HS / 2, ZL[0] + 1.3, 0xffe9a8, 1); mk(.2, HS, .2, HS / 2, ZL[0] - 1.3, 0xffe9a8, 1);
  const Y0 = 42, KL = 1 / 620, TMIN = .15, cdat = D.curva.filter(c => c[0] >= TMIN && c[0] <= .62).reverse(), cpts = cdat.map(c => new THREE.Vector3(xw(c[0]), Y0 + c[1] * KL, ZL[0]));
  const tubo = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(cpts), 260, .17, 8), new THREE.MeshBasicMaterial({color: 0xffffff})); S.add(tubo);
  const nTubo = tubo.geometry.index.count, zero = caixa(xw(.62) - xw(TMIN), .06, .06, (xw(.62) + xw(TMIN)) / 2, Y0, ZL[0], 0x7f93a6, .9);
  const bola = new THREE.Mesh(new THREE.SphereGeometry(.55, 20, 14), new THREE.MeshBasicMaterial({color: 0xFFD25E})); S.add(bola);
  const tCorte = t => t < 2200 ? lerp(.60, .10, E.io(clamp((t - 200) / 2000))) : lerp(.10, k.t_star, E.out5(clamp((t - 2400) / 1300)));   // t no relógio do passo do cupom
  const lucroEm = s => { const c = D.curva, i = Math.min(c.length - 2, Math.max(0, Math.floor((s - c[0][0]) / .005))), w = clamp((s - c[i][0]) / .005); return lerp(c[i][1], c[i + 1][1], w); };
  const brl = v => `${v < 0 ? '−' : '+'}R$ ${Math.abs(v) >= 1000 ? fmt(Math.abs(v) / 1000, 1) + ' mil' : fmt(Math.abs(v))}`;
  // rótulos: os dois cortes fixos no canto livre da janela; o do cupom acompanha o vidro
  const R1 = R(`<span class="kk">Corte 1 · score ≥ ${fmt(k.p_star_P1 * 100, 1)}%</span><span class="nn" style="color:var(--p-vital)">${fmt(k.desafio)}</span><span class="d">recebem o desafio grátis</span><small>errar aqui custa R$ ${fmt(k.fp_cob, 2)}</small>`, 'rot4');
  const R3 = R(`<span class="kk">Corte 3 · contexto</span><span class="nn" style="color:var(--p-pulso)">${fmt(k.quietos)}</span><span class="d">anuais parados em silêncio</span><small>da raia de ${fmt(k.quietos + k.parado_hold)}, ${fmt(k.parado_hold)} estão no holdout</small>`, 'rot4');
  R1.style.transform = 'translate(36px,26px)'; R3.style.transform = 'translate(36px,184px)';
  const R2 = {el: R(`<span class="kk">Corte 2 · t* = ${fmt(k.t_star, 2)}</span><span class="nn"><span class="sol" data-cup>${fmt(k.cupom)}</span></span><span class="d">do mensal entram<br>no teste do cupom</span><small>errar aqui queima R$ ${fmt(k.fp_cupom, 2)}</small>`, 'rot4'), p: new THREE.Vector3(xw(k.t_star) + 3.5, 33, 6)};
  const LE = {el: R('', 'leit'), p: new THREE.Vector3()}, CT = {el: R('lucro do cupom por ciclo', 'eixo-r'), p: new THREE.Vector3(xw(.62), Y0 + 2.6, ZL[0])}, ZT = {el: R('lucro = 0', 'eixo-r'), p: new THREE.Vector3(xw(TMIN), Y0, ZL[0])};
  const cl = D.clientes, pinos = [[cl[0], 0, 'C1', 'cupom', 0xFFD25E, 1], [cl[1], 0, 'C2', 'só desafio', 0x1FD69B, -1], [cl[2], 2, 'C3', 'quieto', 0xFF7563, 1]].map((a, i) => {
    const y = alturaEm(a[1], a[0].score) + 1.3, p = new THREE.Vector3(xw(a[0].score), y, ZL[a[1]]);
    const e = new THREE.Mesh(new THREE.SphereGeometry(.6, 20, 14), new THREE.MeshBasicMaterial({color: a[4]})); e.position.copy(p); S.add(e);
    return {el: R(`<b>${a[2]} · ${fmt(a[0].score, 2)}</b>${a[3]}`, 'pino4'), p, e, i, lado: a[5], cor: a[4]}; });
  const cupEl = $('[data-cup]', rot), {mx, cor} = I, A = (el, p, dx, dy, al) => P3.ancora(el, p, cam, dx, dy, al, OX, OY);
  const NEU = [.2, .25, .31], VERDE = [.02, .72, .45], SOL = [1.3, .78, .08], HOLD = [.085, .11, .15], CORAL = [.82, .2, .13];
  let estado = {};
  function quadro(t, c) {
    if (!c.ativo) return;
    const [, t1, t2, t3] = o.final ? [0, -1e5, -1e5, -1e5] : c.ini, T = c.ini[c.ini.length - 1] + 3000, DZ = o.dist || 1, AY = o.alvoY ?? 21;
    const kc = E.io(clamp(t / T)), ki = E.out5(clamp(t / 3600));
    cam.position.set(-16 + (lerp(-66, -40, ki) + kc * 6 + 11) * DZ, AY + (lerp(120, 98, ki) - kc * 2 - 21) * DZ, 4 + (lerp(294, 262, ki) - kc * 6 - 4) * DZ); cam.lookAt(-16, AY, 4); cam.updateMatrixWorld();
    const p2 = t - t2, tc = tCorte(p2), xc = xw(tc), on2 = p2 > 0, o2 = seg(p2, 0, 500), s1 = seg(t, t1 + 100, 800, E.out5);
    v1.forEach((v, i) => { v.scale.y = Math.max(.001, s1); v.position.y = (i === 1 ? HV : HV / 2) * s1; v.visible = t > t1 + 100; });
    g2.position.x = xc; g2.visible = on2; g2.scale.y = Math.max(.001, E.out5(o2));
    const tmin = p2 < 2200 ? Math.max(TMIN, tc) : TMIN, fr = on2 ? clamp((.62 - tmin) / (.62 - TMIN)) : 0;
    tubo.geometry.setDrawRange(0, Math.floor(nTubo * fr / 6) * 6); tubo.visible = on2; zero.visible = on2; zero.material.opacity = o2 * .9;
    const lu = lucroEm(tc); bola.position.set(xc, Math.max(Y0 - 6.6, Y0 + lu * KL), ZL[0]); bola.visible = on2;
    let nCup = 0;
    for (let i = 0; i < n; i++) {
      const w = E.out5(clamp((t - 1900 - dl[i] * 1500) / 1000)), L = ln[i], cc = ct[i], q = i * 16, j = i * 3;
      let col = NEU, esc = w; const y = py[i] + (1 - w) * (26 + (i % 7) * 3);
      if (L < 2) { const contat = cc <= 1; if (contat && t > t1 + 300 + fx[i] * 1500) col = VERDE; if (!contat && t > t1 + 300) col = HOLD;
        if (on2 && L === 0 && contat && sc[i] >= tc) { col = SOL; nCup++; } }
      else { const qq = E.io(clamp((t - t3 - 100 - dl[i] * 700) / 700)); if (qq > 0) { col = cc === 2 ? CORAL : HOLD; esc *= 1 - .42 * qq; } }
      mx[q] = esc; mx[q + 5] = esc; mx[q + 10] = esc; mx[q + 12] = px[i]; mx[q + 13] = y; mx[q + 14] = pz[i]; mx[q + 15] = 1;
      cor[j] = col[0]; cor[j + 1] = col[1]; cor[j + 2] = col[2];
    }
    I.atualiza(); estado = {s1, on2, xc, fr, lu, tc, t, t3};
    const vis = seg(t, 2400, 800);
    marcas.forEach((q, i) => { q.el.style.opacity = vis; A(q.el, q.p, i ? 0 : 16, 6, '-50%,0'); }); eixoT.el.style.opacity = vis;
    raias.forEach((q, i) => { q.el.style.opacity = seg(t, 2400 + i * 200, 700); const xy = A(q.el, q.p, 0, q.dy, '0,-50%'); q.el.style.transform = `translate(36px,${xy[1].toFixed(1)}px) translate(0,-50%)`; });
    if (o.final) { [R1, R3, R2.el, LE.el, CT.el, ZT.el].forEach(e => e.style.visibility = 'hidden'); }
    R1.style.opacity = seg(t, t1 + 400, 700); R3.style.opacity = seg(t, t3 + 200, 700);
    R2.el.style.opacity = seg(p2, 400, 700); { const xy = A(R2.el, R2.p, 0, 0, '0,0'), lim = JW - R2.el.offsetWidth - 24; if (xy[0] > lim) R2.el.style.transform = `translate(${lim.toFixed(1)}px,${xy[1].toFixed(1)}px)`; }
    LE.el.style.opacity = o2; LE.p.set(xc, HS + 1.2, ZL[0]); A(LE.el, LE.p, 10, -18, '0,-100%'); LE.el.textContent = `t = ${fmt(tc, 2)} · ${brl(lu)}`; LE.el.style.color = lu < 0 ? '#FF7563' : '#FFD25E';
    CT.el.style.opacity = ZT.el.style.opacity = seg(p2, 3000, 500); A(CT.el, CT.p, 0, 0, '-100%,-100%'); A(ZT.el, ZT.p, 0, -8, '0,-100%');
    pinos.forEach(q => { const op = o.final ? seg(t, c.ini[q.i] + 700, 500) : seg(t, t3 + 500 + q.i * 200, 500); q.el.style.opacity = op; q.e.visible = op > 0; q.e.scale.setScalar(Math.max(.001, E.back(op))); A(q.el, q.p, q.i === 1 ? -14 : q.i === 2 ? 16 : 0, q.i === 0 ? -14 : 2, q.i === 1 ? '-100%,-50%' : q.i === 2 ? '0,-50%' : '-50%,-100%'); });
    if (on2) cupEl.textContent = fmt(p2 > 3400 ? k.cupom : nCup);
    P3.render(S, cam, {bloom: .34, raio: .55, limiar: .9});
  }
  // sem WebGL: vidros, curva e pinos em traço
  S.userData.extra2d = (ctx, proj) => { const e = estado, P = (x, y, z) => proj(new THREE.Vector3(x, y, z)), L = (a, b, cor, w) => { ctx.strokeStyle = cor; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); };
    if (e.s1 > 0) L(P(xP, 0, 2), P(xP, HV * e.s1, 2), '#1FD69B', 3);
    if (e.on2) { L(P(e.xc, 0, ZL[0]), P(e.xc, HS, ZL[0]), '#FFD25E', 3); L(P(xw(TMIN), Y0, ZL[0]), P(xw(.62), Y0, ZL[0]), '#7f93a6', 1.5);
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.beginPath(); const nn = Math.floor(cpts.length * e.fr); for (let i = 0; i < nn; i++) { const p = proj(cpts[i]); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); } ctx.stroke(); }
    for (const q of pinos) if (q.e.visible) { const p = proj(q.p); ctx.fillStyle = '#' + q.cor.toString(16).padStart(6, '0'); ctx.beginPath(); ctx.arc(p[0], p[1], 6, 0, 6.3); ctx.fill(); } };
  return {quadro};
}
CENAS.s4 = reguaPalco('#rot4', 96, 338, 1196, 580);
