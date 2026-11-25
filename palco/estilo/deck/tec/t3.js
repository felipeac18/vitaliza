/* Slide 3 — janela de palco (a cena-herói): a matriz de confusão montada por gente. 1 figura = 1 assinante do mensal operado.
   Passo 1: a multidão, e o tempo revela quem saiu em 60 dias (coral). Passo 2: o modelo julga e cada pessoa anda para a sua
   célula: colunas = o que o modelo apontou (score ≥ corte do cupom), linhas = o que aconteceu. Passo 3: cada célula ganha a sua cor
   e o seu preço; o erro que dói (deixou passar) fica em coral. À direita, a curva ROC das três dobras, em SVG (não depende de WebGL). */
CENAS.t3 = (() => {
  const OX = 96, OY = 340, JW = 1150, JH = 600, rot = $('#rot3');
  const S = P3.cena(.0016), cam = new THREE.PerspectiveCamera(30, 16 / 9, 2, 1600);
  cam.setViewOffset(1920, 1080, 960 - (OX + JW / 2), 540 - (OY + JH / 2), 1920, 1080);
  P3.chao(S, .9);
  const chave = new THREE.DirectionalLight(0xfff3e0, 2.4); chave.position.set(-80, 160, 120); S.add(chave);
  const contra = new THREE.DirectionalLight(0x9ec1ff, 1.6); contra.position.set(90, 80, -200); S.add(contra);
  const cf = T.conf, n = cf.vp + cf.fp + cf.fn + cf.vn;
  // geometria da matriz (unidades de mundo; 1 figura por unidade): colunas não aponta (larga, à esquerda) | aponta (estreita, à direita);
  // linhas ficou (fundo) | saiu (frente)
  const W2 = 70, W1 = 12, G = 5, xL = -(W2 + G + W1) / 2, x2 = xL, x1 = xL + W2 + G;
  const R1 = Math.max(Math.ceil(cf.vp / W1), Math.ceil(cf.fn / W2)), R2 = Math.max(Math.ceil(cf.fp / W1), Math.ceil(cf.vn / W2));
  const zF = -(R1 + G + R2) / 2, zS = zF + R2 + G;   // início da linha "ficou" (fundo) e da linha "saiu" (frente)
  const celula = {vp: [x1, zS, W1], fn: [x2, zS, W2], fp: [x1, zF, W1], vn: [x2, zF, W2]};
  const fim = [], papel = [];
  for (const c of ['fp', 'vn', 'vp', 'fn']) { const [x0, z0, w] = celula[c]; for (let k = 0; k < cf[c]; k++) { fim.push([x0 + (k % w) + .5, z0 + Math.floor(k / w) + .5]); papel.push(c); } }
  // multidão inicial: grade quadrada embaralhada
  const L = Math.ceil(Math.sqrt(n)), ini = [], perm = [...Array(L * L).keys()].sort((a, b) => hash(a * 3.1) - hash(b * 3.1));
  for (let i = 0; i < n; i++) { const q = perm[i]; ini.push([(q % L) - L / 2 + .5 + 16, Math.floor(q / L) - L / 2 + .5]); }   // a multidão fica à direita: o canto esquerdo é dos rótulos
  const slot = [...Array(n).keys()].sort((a, b) => fim[a][1] - fim[b][1]);   // de trás para a frente (o 2D pinta nessa ordem)
  const I = P3.instancias(S, P3.figura(), P3.matEmissor({roughness: .3}, .42), n, {larg: .55 * .8, alt: 1.7 * .8});
  const NEU = [.36, .41, .47], CORAL = [.95, .24, .16], VERDE = [.02, .74, .46], SOL = [1.25, .78, .1], VN = [.2, .25, .3];
  const corFim = {vp: VERDE, fp: SOL, fn: CORAL, vn: VN}, {mx, cor} = I, SC = .8;
  const atraso = Float32Array.from({length: n}, (_, i) => hash(i * 5 + 1));
  // rótulos
  const A = (el, x, y, z, al) => { const v = new THREE.Vector3(x, y, z); P3.ancora(el, v, cam, 0, 0, al, OX, OY); };
  const fixo = (id, x, y) => { const e = $(id); e.style.transform = `translate(${x}px,${y}px)`; return e; };
  fixo('#l3-topo', 30, 24); fixo('#l3-saiu', 30, 64);
  const camEm = k => { const a = lerp(-.36, 0, k), d = lerp(300, 385, k), p = lerp(.78, 1.0, k), lx = lerp(14, 4, k), lz = lerp(4, 12, k); cam.position.set(Math.sin(a) * d * Math.cos(p) + lx, Math.sin(p) * d, Math.cos(a) * d * Math.cos(p) + lz); cam.lookAt(lx, 0, lz); cam.updateMatrixWorld(); };
  let ancorado = false;
  function quadro(t, c) {
    if (!c.ativo) return;
    const [, t2, t3] = c.ini;
    camEm(E.io(clamp(t / t2)));
    const rev = seg(t, 1500, 900, E.io);
    for (let s = 0; s < n; s++) {
      const i = slot[s], o = s * 16, j = s * 3, pp = papel[i], saiu = pp === 'vp' || pp === 'fn';
      const ent = E.out5(clamp((t - 200 - atraso[i] * 900) / 700)), anda = E.io(clamp((t - t2 - 300 - atraso[i] * 1400) / 1500));
      const x = lerp(ini[i][0], fim[i][0], anda), z = lerp(ini[i][1], fim[i][1], anda), pulo = Math.sin(anda * Math.PI) * 1.2;
      let col = saiu ? [lerp(NEU[0], CORAL[0], rev), lerp(NEU[1], CORAL[1], rev), lerp(NEU[2], CORAL[2], rev)] : NEU;
      const pc = E.out(clamp((t - t3 - 200 - atraso[i] * 600) / 500)), cfin = corFim[pp];
      if (pc > 0) col = [lerp(col[0], cfin[0], pc), lerp(col[1], cfin[1], pc), lerp(col[2], cfin[2], pc)];
      const e = SC * Math.max(.001, ent);
      mx[o] = e; mx[o + 5] = e; mx[o + 10] = e; mx[o + 12] = x; mx[o + 13] = pulo; mx[o + 14] = z; mx[o + 15] = 1;
      cor[j] = col[0]; cor[j + 1] = col[1]; cor[j + 2] = col[2];
    }
    I.atualiza();
    if (t >= t2 && !ancorado || t < t2) {   // a câmera para no fim do passo 1: daí em diante os rótulos presos ficam fixos
      ancorado = t >= t2;
      const cx2 = x2 + W2 / 2, cx1 = x1 + W1 / 2;
      A($('#h-nao'), cx2, 0, zF - 2.5, '-50%,-100%'); A($('#h-sim'), cx1, 0, zF - 2.5, '-50%,-100%');
      A($('#r-ficou'), x2 - 2.5, 0, zF + R2 / 2, '-100%,-50%'); A($('#r-saiu'), x2 - 2.5, 0, zS + R1 / 2, '-100%,-50%');
      A($('#c-vp'), x1 + W1 + 2.5, 0, zS + R1 / 2, '0,-50%'); A($('#c-fp'), x1 + W1 + 2.5, 0, zF + R1 + 10, '0,-50%');
      A($('#c-fn'), cx2, 0, zS + R1 + 2.5, '-50%,0'); A($('#c-vn'), x2 - 2.5, 0, zF + R2 / 2 + 5, '-100%,0');   // fora do bloco: a placa não cobre a prova
    }
    P3.render(S, cam, {bloom: .3, raio: .55, limiar: .9});
  }
  // ROC das três dobras (papel, SVG): funciona igual com ou sem WebGL
  const g = $('#g3t'), RX = 1404, RY = 548, RS = 330, rx = v => RX + v * RS, ry = v => RY + RS - v * RS;
  const gr = svg(g, 'g');
  svg(gr, 'path', {d: `M${RX} ${RY}V${RY + RS}H${RX + RS}`, stroke: COR.tinta, 'stroke-width': 1.5, fill: 'none'});
  [0, .5, 1].forEach(v => { svg(gr, 'text', {class: 'tick', x: rx(v), y: RY + RS + 28, 'text-anchor': 'middle'}, fmt(v, v % 1 ? 1 : 0)); if (v) svg(gr, 'text', {class: 'tick', x: RX - 10, y: ry(v) + 6, 'text-anchor': 'end'}, fmt(v, v % 1 ? 1 : 0)); });
  svg(gr, 'text', {class: 'eixo-t', x: RX + RS, y: RY + RS + 58, 'text-anchor': 'end'}, 'alarme falso (FPR) →');
  svg(gr, 'text', {class: 'eixo-t', x: RX - 44, y: RY - 14}, '↑ acerto (TPR)');
  const acaso = svg(gr, 'path', {d: `M${rx(0)} ${ry(0)}L${rx(1)} ${ry(1)}`, stroke: '#8A939C', 'stroke-width': 2, 'stroke-dasharray': '6 7', fill: 'none'});
  const OP = {A: .35, B: .6, C: 1}, curvas = T.roc.map(r => svg(gr, 'path', {d: 'M' + r.fpr.map((f, i) => `${rx(f).toFixed(1)} ${ry(r.tpr[i]).toFixed(1)}`).join('L'), stroke: COR.azul, 'stroke-opacity': OP[r.d], 'stroke-width': r.d === 'C' ? 4 : 3, fill: 'none', pathLength: 1, 'stroke-dasharray': 1, 'stroke-linejoin': 'round'}));
  const leg = svg(g, 'g');
  T.roc.forEach((r, i) => { const y = RY + RS - 98 + i * 30; svg(leg, 'path', {d: `M${rx(.5)} ${y - 6}h30`, stroke: COR.azul, 'stroke-opacity': OP[r.d], 'stroke-width': r.d === 'C' ? 4 : 3});
    svg(leg, 'text', {class: 'rot-s', x: rx(.5) + 40, y}, `${T.dobras[r.d].nome} · ${fmt(T.dobras[r.d].auc.lgbm, 3)}`); });
  function papelQ(t) {
    gr.style.opacity = seg(t, 300, 400);
    curvas.forEach((p, i) => p.style.strokeDashoffset = 1 - seg(t, 600 + i * 350, 1300, E.io));
    leg.style.opacity = seg(t, 1900, 500);
  }
  return {quadro(t, c) { papelQ(t); quadro(t, c); }};
})();
