/* Slide 4 — precisão × recall na régua do score (raiz, 0 a 72%). Com o score calibrado, a precisão esperada acima de um corte
   é a média do score de quem está acima; o recall é a parte do risco total que fica acima. O corte do cupom anda sozinho
   (sobe, a precisão sobe e o recall cai; desce, o contrário) e para em t*; no último passo, o slider é do público.
   Desafio, cupom e CS na MESMA unidade: score em %. Depois de arrastar, o slider faz blur() e as setas voltam ao deck. */
CENAS.t4 = (() => {
  const g = $('#g4t'), K = T.cortes, PX0 = 166, PX1 = 1170, PY0 = 506, PY1 = 762, HY0 = 784, HY1 = 852;
  const x = s => raiz(s, PX0, PX1), y = v => PY1 - v * (PY1 - PY0);
  // histograma do mensal (1 barra = uma faixa da régua; altura = pessoas)
  const sc = []; for (let i = 0; i < D.n; i++) if (D.fila[i] === 0 && D.score[i] >= 0) sc.push(D.score[i]);
  const NB = 64, cont = new Array(NB).fill(0); sc.forEach(s => cont[Math.min(NB - 1, Math.floor(Math.sqrt(clamp(s / RAIZ)) * NB))]++);
  const mxc = Math.max(...cont), bw = (PX1 - PX0) / NB, gh = svg(g, 'g');
  const barras = cont.map((c, b) => ({r: svg(gh, 'rect', {x: PX0 + b * bw + 1, y: HY1, width: bw - 2, height: 0, fill: '#C5CEC9'}), h: c / mxc * (HY1 - HY0), b}));
  // eixos
  const ge = svg(g, 'g');
  [0, .25, .5, .75, 1].forEach(v => { svg(ge, 'path', {d: `M${PX0} ${y(v)}H${PX1}`, stroke: v ? '#DCE3DF' : COR.tinta, 'stroke-width': v ? 1 : 1.5}); svg(ge, 'text', {class: 'tick', x: PX0 - 12, y: y(v) + 6, 'text-anchor': 'end'}, fmt(v * 100) + '%'); });
  svg(ge, 'path', {d: `M${PX0} ${HY1}H${PX1}`, stroke: COR.tinta, 'stroke-width': 1.5});
  [0, .02, .05, .1, .2, .3, .4, .6].forEach(s => { svg(ge, 'path', {d: `M${x(s)} ${HY1}v8`, stroke: COR.tinta, 'stroke-width': 1.5}); svg(ge, 'text', {class: 'tick', x: x(s), y: HY1 + 32, 'text-anchor': 'middle'}, s ? fmt(s * 100) + '%' : '0'); });
  svg(ge, 'text', {class: 'eixo-t', x: PX1, y: HY1 + 64, 'text-anchor': 'end'}, 'score = risco de sair em 60 dias →');
  svg(ge, 'text', {class: 'eixo-t', x: PX0, y: HY1 + 64}, 'pessoas por faixa');
  // curvas (precisão e recall esperados)
  const pr = T.pr.filter(p => p[1] != null), linha = k => 'M' + pr.map(p => `${x(p[0]).toFixed(1)} ${y(p[k]).toFixed(1)}`).join('L');
  const cP = svg(g, 'path', {d: linha(1), stroke: COR.tinta, 'stroke-width': 4, fill: 'none', pathLength: 1, 'stroke-dasharray': 1, 'stroke-linejoin': 'round'});
  const cR = svg(g, 'path', {d: linha(2), stroke: COR.azul, 'stroke-width': 4, fill: 'none', pathLength: 1, 'stroke-dasharray': 1, 'stroke-linejoin': 'round'});
  const ult = pr[pr.length - 1], tP = svg(g, 'text', {class: 'rot', x: x(ult[0]) - 4, y: y(ult[1]) - 16, 'text-anchor': 'end'}, 'precisão');
  const pR = pr.find(p => p[0] >= .05), tR = svg(g, 'text', {class: 'rot', x: x(pR[0]) + 12, y: y(pR[2]) - 14, style: 'fill:#3A5BD9'}, 'recall');
  // equilíbrios (linhas horizontais) e cortes (verticais), na mesma unidade
  const be = (v, cor, txt) => { const gg = svg(g, 'g'); svg(gg, 'path', {d: `M${PX0} ${y(v)}H${PX1}`, stroke: cor, 'stroke-width': 2, 'stroke-dasharray': '7 6'}); svg(gg, 'text', {class: 'rot-s', x: PX0 + 10, y: y(v) - 10, style: `fill:${cor === COR.sol ? '#7A5A00' : COR.coralT}`}, txt); return gg; };
  const beC = be(K.be_cupom, COR.sol, `equilíbrio do cupom ${pct(K.be_cupom)}`), beS = be(K.be_cs, COR.coral, `equilíbrio da ligação do CS ${pct(K.be_cs)}`);
  const vert = (s, cor, w) => svg(g, 'path', {d: `M${x(s)} ${PY0 - 14}V${HY1}`, stroke: cor, 'stroke-width': w});
  const vD = vert(K.desafio, COR.verde, 3), vS = vert(K.cs, COR.coral, 2);
  const tD = svg(g, 'text', {class: 'rot-s', x: x(K.desafio) + 8, y: 426, style: 'fill:#007653'}, `desafio ≥ ${pct(K.desafio, 1)}`);
  const tS = svg(g, 'text', {class: 'rot-s', x: x(K.cs) + 8, y: 482, style: 'fill:#C43B15'}, `ligação do CS ≥ ${pct(K.cs)}`);
  const gC = svg(g, 'g'); svg(gC, 'rect', {x: -2, y: 0, width: 4, height: HY1 - PY0 + 14, fill: '#E0A400'});
  const faixa = svg(g, 'rect', {x: 0, y: HY0 - 6, width: 0, height: HY1 - HY0 + 6, fill: COR.sol, opacity: .28});
  const tC = svg(g, 'text', {class: 'rot-s', x: 0, y: 454, style: 'fill:#0D1B2A;font-weight:700'}, '');
  // precisão medida fora do tempo (dobra 01/08), com IC95%
  const gM = svg(g, 'g');
  T.medidos.forEach(m => { svg(gM, 'path', {d: `M${x(m.t)} ${y(m.lo)}V${y(m.hi)}`, stroke: COR.tinta, 'stroke-width': 2}); svg(gM, 'rect', {x: x(m.t) - 7, y: y(m.p) - 7, width: 14, height: 14, fill: COR.papel, stroke: COR.tinta, 'stroke-width': 3, transform: `rotate(45 ${x(m.t)} ${y(m.p)})`}); });
  const mU = T.medidos[T.medidos.length - 1]; svg(gM, 'text', {class: 'rot-s', x: x(mU.t) + 18, y: y(mU.hi) + 4}, 'medido fora do tempo (01/08)');
  // leitura
  const inp = $('#corte4'), el = id => $(id), curva = D.curva;
  const naCurva = s => curva.reduce((a, c) => Math.abs(c[0] - s) < Math.abs(a[0] - s) ? c : a, curva[0]);
  const noPR = s => T.pr.reduce((a, c) => Math.abs(c[0] - s) < Math.abs(a[0] - s) ? c : a, T.pr[0]);
  let manual = null, arrastou = false, txt = '';
  const solta = () => { inp.blur(); };
  inp.addEventListener('input', () => { manual = +inp.value; });
  inp.addEventListener('change', solta); inp.addEventListener('pointerup', solta);
  inp.addEventListener('pointerdown', () => { arrastou = true; });
  addEventListener('click', e => { if (arrastou) { arrastou = false; e.stopPropagation(); } }, true);   // soltar fora do slider não vira "avançar"
  function leitura(s) {
    const c = naCurva(s), p = noPR(s), t = `${fmt(s * 100)}%|${c[2]}|${c[1]}|${p[1]}|${p[2]}`; if (t === txt) return; txt = t;
    el('#ctl4-v').textContent = `score ≥ ${fmt(s * 100)}%`; el('#l4-n').textContent = fmt(c[2]); el('#l4-luc').textContent = brlS(c[1]);
    el('#l4-luc').style.color = c[1] < 0 ? COR.coralT : COR.tinta; el('#l4-p').textContent = pct(p[1]); el('#l4-r').textContent = pct(p[2]);
  }
  function quadro(t, c) {
    const [, t2, t3, t4] = c.ini, p2 = t - t2;
    ge.style.opacity = seg(t, 200, 500);
    barras.forEach(b => b.r.setAttribute('height', b.h * seg(t, 500 + b.b * 14, 500)) || b.r.setAttribute('y', HY1 - b.h * seg(t, 500 + b.b * 14, 500)));
    cP.style.strokeDashoffset = 1 - seg(t, 1600, 1500, E.io); cR.style.strokeDashoffset = 1 - seg(t, 1900, 1500, E.io);
    tP.style.opacity = seg(t, 3000, 400); tR.style.opacity = seg(t, 3300, 400);
    // passo 2: desafio, equilíbrios, CS e o corte do cupom que anda
    const oD = seg(p2, 100, 500); vD.style.opacity = oD; tD.style.opacity = oD;
    beC.style.opacity = seg(p2, 600, 500); beS.style.opacity = vS.style.opacity = tS.style.opacity = seg(p2, 900, 500);
    let s = p2 < 1600 ? .1 : p2 < 3400 ? lerp(.1, .6, E.io(clamp((p2 - 1600) / 1800))) : lerp(.6, K.cupom, E.io(clamp((p2 - 3600) / 1600)));
    const livre = t >= t4 - 1;
    if (livre && manual != null) s = manual; if (!livre) manual = null;
    if (!livre || manual == null) inp.value = s;
    inp.tabIndex = livre ? 0 : -1; inp.disabled = !livre;
    const oc = seg(p2, 1300, 400); gC.style.opacity = tC.style.opacity = faixa.style.opacity = oc;
    gC.setAttribute('transform', `translate(${x(s).toFixed(1)} ${PY0 - 14})`); faixa.setAttribute('x', x(s)); faixa.setAttribute('width', Math.max(0, PX1 - x(s)));
    tC.setAttribute('x', (x(s) + 8).toFixed(1)); tC.textContent = `cupom ≥ ${fmt(s * 100)}%`;
    if (p2 > 0) leitura(s);
    gM.style.opacity = seg(t - t3, 300, 600);
    el('#ctl4-k').textContent = livre ? 'Arraste o corte do cupom' : 'O corte do cupom anda sozinho';
    $('#ctl4').classList.toggle('livre', livre);
  }
  return {quadro};
})();
