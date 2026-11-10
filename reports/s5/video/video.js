/* Vídeos explicativos da S5 · motor de motion graphics da Vitaliza.
   Tudo é determinístico: window.seek(t) põe a página no instante t (s). Animações simples usam a Web Animations API
   (pausadas e posicionadas por currentTime); personagens, câmera, pontos e gráficos são procedurais (ganchos por quadro).
   Números: só de window.RES (recorte de outputs/results.json) e dos textos já resolvidos pelo gravar_video_s5.py.
   Personagens e celulares são ilustrativos; nenhum representa um cliente. */
'use strict';
(function () {
const RT = window.ROTEIRO, RES = window.RES, AS = window.ASSETS;
const stage = document.getElementById('stage');
const NS = 'http://www.w3.org/2000/svg';
const C = { surface: '#F5F8F6', raised: '#FFFFFF', line: '#DCE3DF', ink: '#0D1B2A', muted: '#4A5A68', asf: '#0D1B2A',
  asfR: '#16273A', asfL: '#24364A', onAsfM: '#A9B8C4', vital: '#00C389', vitalS: '#007653', vitalSoft: '#D6F6E9',
  pulso: '#FF5A47', sol: '#FFC83D', ret: '#00876A', risco: '#C43B15', valor: '#3A5BD9', neutro: '#8A939C',
  limb2: '#3B4C5E', park: '#E6EDE9' };
const PCOL = ['#C08000', '#6A4BC9', '#1C86B8', '#C2417F'];       // persona-1..4 (tokens da marca)
const PERS = RES.clusters.personas;                                // 0 Rotina firme, 1 Treina em companhia, 2 Perdendo o ritmo, 3 Em pausa

// ---------------- motor ----------------
const ANIMS = [], HOOKS = [];
function A(el, kf, t0, dur, o = {}) {
  const a = el.animate(kf, { duration: Math.max(1, dur * 1000), delay: t0 * 1000, fill: 'both',
    easing: o.ease || 'cubic-bezier(.22,.8,.24,1)', iterations: o.it || 1 });
  a.pause(); ANIMS.push(a); return a;
}
function H(fn, a, b) {  // com intervalo: roda dentro de [a, b] e, fora dele, assenta uma vez o estado da borda
  if (a == null) { HOOKS.push(fn); return; }
  let lado = null;
  HOOKS.push((t) => { if (t >= a && t <= b) { fn(t); lado = 0; } else { const s = t < a ? -1 : 1; if (lado !== s) { fn(s < 0 ? a : b); lado = s; } } });
}
window.seek = (t) => { for (const a of ANIMS) a.currentTime = t * 1000; for (const h of HOOKS) h(t); };
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, p) => a + (b - a) * p;
const eo = (p) => 1 - Math.pow(1 - p, 3);
const eio = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
const tw = (t, t0, d, e = eio) => e(cl((t - t0) / d));
function rng(seed) { return function () { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function gauss(r) { const u = Math.max(1e-6, r()), v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

// ---------------- DOM ----------------
function E(tag, cls, par, css, html) { const e = document.createElement(tag); if (cls) e.className = cls;
  if (css) Object.assign(e.style, css); if (html != null) e.innerHTML = html; if (par) par.appendChild(e); return e; }
function S(tag, at, par) { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]);
  if (par) par.appendChild(e); return e; }
function svgFull(par) { return S('svg', { width: 1920, height: 1080, viewBox: '0 0 1920 1080',
  style: 'position:absolute;left:0;top:0;overflow:visible' }, par); }
function T(par, x, y, txt, o = {}) { const e = S('text', { x, y, 'font-size': o.s || 30, 'font-weight': o.w || 400,
  fill: o.f || C.ink, 'text-anchor': o.a || 'start' }, par);
  if (o.fam) e.setAttribute('font-family', o.fam); if (o.it) e.setAttribute('font-style', 'italic'); e.textContent = txt; return e; }
function L(par, x1, y1, x2, y2, col, w, extra = {}) { return S('line', { x1, y1, x2, y2, stroke: col, 'stroke-width': w,
  'stroke-linecap': 'round', ...extra }, par); }
const at = (el, k, v) => el.setAttribute(k, v);

// ---------------- formato pt-BR ----------------
const nf = (x, d = 0) => x.toLocaleString('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d });
const sn = (v, d = 1) => (v < 0 ? '−' : '') + nf(Math.abs(v), d);
const sg = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + nf(Math.abs(v), d);
const pct = (x, d = 1) => nf(x * 100, d) + '%';
const ic = (lo, hi, d = 1) => '[' + sn(lo, d) + '; ' + sn(hi, d) + ']';
const hora = (h) => { let hh = Math.floor(h), mm = Math.round((h - hh) * 60); if (mm === 60) { hh++; mm = 0; } return hh + 'h' + String(mm).padStart(2, '0'); };

// ---------------- texto animado ----------------
function entra(el, t, o = {}) {
  A(el, [{ opacity: 0, transform: `translate(${o.dx || 0}px,${o.dy == null ? 26 : o.dy}px)` }, { opacity: 1, transform: 'translate(0,0)' }],
    t, o.d || 0.7);
}
function vida(el, t1, t2, o = {}) {  // entra em t1 e sai em t2
  const tot = Math.max(0.6, t2 - t1 + 0.6), k = 0.6 / tot;
  A(el, [{ opacity: 0, transform: `translate(${o.dx || 0}px,${o.dy == null ? 26 : o.dy}px)` },
    { opacity: 1, transform: 'translate(0,0)', offset: k }, { opacity: 1, transform: 'translate(0,0)', offset: Math.max(k, 1 - k) },
    { opacity: 0, transform: `translate(${o.ox || 0}px,${o.oy == null ? -30 : o.oy}px)` }], t1, tot, { ease: 'ease-in-out' });
}
function palavras(el, txt, t, o = {}) {  // manchete palavra por palavra; números ganham o marca-texto "sol"
  const ws = txt.split(' '), step = o.step || Math.min(0.14, 1.5 / ws.length);
  const hlFrom = o.hlLast ? ws.length - o.hlLast : 1e9;
  ws.forEach((w, i) => {
    const hl = /\d/.test(w) || i >= hlFrom;
    const s = E('span', 'w' + (hl ? ' hl' : ''), el, null, w + (i < ws.length - 1 ? ' ' : ''));
    const ti = t + i * step;
    A(s, [{ opacity: 0, transform: 'translateY(30px)', filter: 'blur(6px)' }, { opacity: 1, transform: 'translateY(0)', filter: 'blur(0px)' }], ti, 0.6);
    if (hl) {
      A(s, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], ti + 0.35, 0.5);
      if (o.escuro) A(s, [{ color: '#FFFFFF' }, { color: C.ink }], ti + 0.45, 0.3);
    }
  });
  return t + ws.length * step + 0.6;
}
function contar(el, t0, d, de, ate, f) { H((t) => { el.textContent = f(lerp(de, ate, tw(t, t0, d, eo))); }); }
function tracar(path, t0, d, e = eio) {  // rota/linha que se desenha (stroke-dashoffset)
  at(path, 'pathLength', 1); at(path, 'stroke-dasharray', '1 1');
  H((t) => at(path, 'stroke-dashoffset', 1 - tw(t, t0, d, e)));
}

// ---------------- personagens (ilustrativos) ----------------
const D2R = Math.PI / 180;
function ik(fx, fy) { const L1 = 46, L2 = 44; let d = Math.min(Math.hypot(fx, fy), L1 + L2 - 0.5);
  const base = Math.atan2(-fx, fy), al = Math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d));
  const be = Math.PI - Math.acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2)); return [(base - al) / D2R, be / D2R]; }
const knee = (q) => 10 + 75 * Math.pow(Math.max(0, Math.cos(q - 0.2)), 2);
const POSE = {
  run: (p) => ({ aF: -34 * Math.sin(p), kF: knee(p), aB: 34 * Math.sin(p), kB: knee(p + Math.PI), uF: 32 * Math.sin(p), eF: -88,
    uB: -32 * Math.sin(p), eB: -88, lean: 10, bob: -6 * (0.5 + 0.5 * Math.cos(2 * p)), dy: 0 }),
  walk: (p) => ({ aF: -22 * Math.sin(p), kF: 5 + 32 * Math.pow(Math.max(0, Math.cos(p - 0.3)), 2), aB: 22 * Math.sin(p),
    kB: 5 + 32 * Math.pow(Math.max(0, Math.cos(p + Math.PI - 0.3)), 2), uF: 16 * Math.sin(p), eF: -18, uB: -16 * Math.sin(p), eB: -18,
    lean: 3, bob: -2.5 * (0.5 + 0.5 * Math.cos(2 * p)), dy: 0 }),
  stand: () => ({ aF: -3, kF: 4, aB: 4, kB: 2, uF: 3, eF: -8, uB: -3, eB: -8, lean: 0, bob: 0, dy: 0 }),
  phone: () => ({ aF: -3, kF: 4, aB: 5, kB: 2, uF: -22, eF: -110, uB: 4, eB: -10, lean: 4, bob: 0, dy: 0 }),
  sit: () => ({ aF: -86, kF: 88, aB: -80, kB: 84, uF: -18, eF: -62, uB: -10, eB: -55, lean: -8, bob: 0, dy: 40 }),
  sitphone: () => ({ aF: -86, kF: 88, aB: -80, kB: 84, uF: -34, eF: -104, uB: -10, eB: -55, lean: -4, bob: 0, dy: 40 }),
  bike: (q) => { const cx = 14, cy = 74, R = 17; const [aF, kF] = ik(cx + R * Math.cos(q), cy + R * Math.sin(q));
    const [aB, kB] = ik(cx + R * Math.cos(q + Math.PI), cy + R * Math.sin(q + Math.PI));
    return { aF, kF, aB, kB, uF: -64, eF: -16, uB: -60, eB: -16, lean: 26, bob: 0, dy: -14 }; },
};
function mix(a, b, k) { const o = {}; for (const key in a) o[key] = lerp(a[key], b[key], k); return o; }
function pessoa(par, o = {}) {
  const cam = o.cam || C.vital, lim = o.lim || C.ink, lim2 = o.lim2 || C.limb2;
  const g = S('g', {}, par);
  const seg = (p, len, col, w) => { L(p, 0, 0, 0, len, col, w); };
  const arm = (p, col) => { const a = S('g', {}, p); seg(a, 30, col, 10); const b = S('g', {}, a); seg(b, 27, col, 9); return { a, b }; };
  const leg = (col) => { const a = S('g', {}, g); seg(a, 46, col, 13); const b = S('g', {}, a); seg(b, 44, col, 12);
    L(b, 0, 44, 13, 44, col, 9); return { a, b }; };
  const up1 = S('g', {}, g); const armB = arm(up1, lim2);
  const legB = leg(lim2);
  const up2 = S('g', {}, g);
  L(up2, 0, -86, 0, -131, cam, 27);
  if (o.short) L(up2, 0, -84, 0, -92, o.short, 25);
  S('circle', { cx: 3, cy: -155, r: 15, fill: lim }, up2);
  if (o.coque) S('circle', { cx: -11, cy: -163, r: 7, fill: lim }, up2);
  if (o.bone) S('path', { d: 'M -12 -163 Q 3 -178 18 -162 L 27 -160', stroke: o.bone, 'stroke-width': 7, fill: 'none', 'stroke-linecap': 'round' }, up2);
  const legF = leg(lim);
  const up3 = S('g', {}, g); const armF = arm(up3, lim);
  const fone = S('rect', { x: -7, y: 20, width: 15, height: 25, rx: 3, fill: C.ink, stroke: '#FFFFFF', 'stroke-width': 2, opacity: o.fone ? 1 : 0 }, armF.b);
  return {
    g, fone,
    set(x, y, s, P, dir = 1) {
      at(g, 'transform', `translate(${x.toFixed(1)},${(y + P.bob * s).toFixed(1)}) scale(${(s * dir).toFixed(3)},${s.toFixed(3)})`);
      const hy = -88 + P.dy;
      at(legF.a, 'transform', `translate(0,${hy}) rotate(${P.aF.toFixed(1)})`); at(legF.b, 'transform', `translate(0,46) rotate(${P.kF.toFixed(1)})`);
      at(legB.a, 'transform', `translate(0,${hy}) rotate(${P.aB.toFixed(1)})`); at(legB.b, 'transform', `translate(0,46) rotate(${P.kB.toFixed(1)})`);
      const up = `translate(0,${P.dy}) rotate(${P.lean.toFixed(1)},0,-88)`;
      at(up1, 'transform', up); at(up2, 'transform', up); at(up3, 'transform', up);
      at(armF.a, 'transform', `translate(1,-127) rotate(${P.uF.toFixed(1)})`); at(armF.b, 'transform', `translate(0,30) rotate(${P.eF.toFixed(1)})`);
      at(armB.a, 'transform', `translate(1,-127) rotate(${P.uB.toFixed(1)})`); at(armB.b, 'transform', `translate(0,30) rotate(${P.eB.toFixed(1)})`);
    },
  };
}
function bici(par, col = C.ink) {
  const g = S('g', {}, par), rods = [];
  const roda = (cx) => { S('circle', { cx, cy: -34, r: 33, fill: 'none', stroke: col, 'stroke-width': 6 }, g);
    const sp = S('g', {}, g); for (let i = 0; i < 3; i++) L(sp, 0, -30, 0, 30, col, 2.5, { transform: `rotate(${i * 60})` });
    rods.push([sp, cx]); };
  roda(-52); roda(60);
  const fr = { stroke: col, 'stroke-width': 6, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' };
  S('path', { d: 'M -52 -34 L 14 -30 L -2 -98 Z M -2 -98 L 46 -96 L 14 -30 M 46 -96 L 60 -34 M 46 -96 L 50 -112 L 62 -112', ...fr }, g);
  L(g, -16, -102, 8, -102, col, 7);
  const crank = L(g, 14, -30, 14, -13, col, 5);
  return { g, set(x, y, s, q) { at(g, 'transform', `translate(${x},${y}) scale(${s})`);
    for (const [sp, cx] of rods) at(sp, 'transform', `translate(${cx},-34) rotate(${(q / D2R * 0.9).toFixed(1)})`);
    at(crank, 'transform', `rotate(${(q / D2R).toFixed(1)},14,-30)`); } };
}
function banco(par, x, y, s = 1, col = '#B9C4BE') { const g = S('g', { transform: `translate(${x},${y}) scale(${s})` }, par);
  S('rect', { x: -60, y: -52, width: 120, height: 12, rx: 6, fill: col }, g); S('rect', { x: -60, y: -96, width: 120, height: 10, rx: 5, fill: col }, g);
  L(g, -48, -40, -48, 0, col, 7); L(g, 48, -40, 48, 0, col, 7); L(g, -52, -86, -52, -52, col, 6); L(g, 52, -86, 52, -52, col, 6); return g; }
function sofa(par, x, y, s = 1) { const g = S('g', { transform: `translate(${x},${y}) scale(${s})` }, par);
  S('rect', { x: -95, y: -118, width: 170, height: 78, rx: 26, fill: '#C9D3CE' }, g);
  S('rect', { x: -100, y: -58, width: 210, height: 46, rx: 18, fill: '#DCE3DF' }, g);
  S('rect', { x: -112, y: -80, width: 34, height: 70, rx: 15, fill: '#C9D3CE' }, g); S('rect', { x: 92, y: -80, width: 34, height: 70, rx: 15, fill: '#C9D3CE' }, g);
  L(g, -90, -12, -90, 0, C.muted, 6); L(g, 105, -12, 105, 0, C.muted, 6); return g; }
function glyph(k, r) {
  if (k === 0) return `M${-r},0a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`;
  if (k === 1) return `M0,${-r * 1.2}L${r * 1.1},${r * 0.8}L${-r * 1.1},${r * 0.8}Z`;
  if (k === 2) return `M${-r * 0.9},${-r * 0.9}h${r * 1.8}v${r * 1.8}h${-r * 1.8}Z`;
  return `M0,${-r * 1.25}L${r * 1.25},0L0,${r * 1.25}L${-r * 1.25},0Z`;
}
const GL = ['●', '▲', '■', '◆'];

// cidade/parque com parallax (camadas em loop de 1920 px)
function cidade(par, o = {}) {
  const r = rng(o.seed || 3), esc = !!o.escuro, y = o.y || 820, g = S('g', {}, par), camadas = [];
  const camada = (fator, fn) => { const c = S('g', {}, g); for (const off of [-1920, 0, 1920, 3840]) { const t = S('g', { transform: `translate(${off},0)` }, c); fn(t); } camadas.push([c, fator]); };
  const blds = (yb, hmin, hmax, col, jan) => (t) => { const rr = rng(o.seed * 7 + hmin); let x = -20; while (x < 1920) { const w = 70 + rr() * 120, h = hmin + rr() * (hmax - hmin);
    S('rect', { x, y: yb - h, width: w - 8, height: h, rx: 6, fill: col }, t);
    if (jan) for (let jy = yb - h + 18; jy < yb - 24; jy += 30) for (let jx = x + 12; jx < x + w - 28; jx += 24) if (rr() < 0.55) S('rect', { x: jx, y: jy, width: 10, height: 14, rx: 2, fill: jan, opacity: esc ? 0.5 : 0.9 }, t);
    x += w; } };
  camada(0.12, blds(y - 40, 140, 330, esc ? '#13243A' : '#E4EAE7', null));
  camada(0.3, blds(y - 10, 90, 230, esc ? C.asfR : '#D7DFDB', esc ? C.sol : '#FFFFFF'));
  camada(0.65, (t) => { const rr = rng(o.seed * 13); let x = 40; while (x < 1920) { const h = 70 + rr() * 50, rad = 30 + rr() * 22;
    L(t, x, y, x, y - h, esc ? '#2A3D52' : '#9AA8A0', 8); S('circle', { cx: x, cy: y - h - rad * 0.6, r: rad, fill: esc ? '#173A33' : '#BFE9D6' }, t);
    x += 170 + rr() * 220; } });
  S('rect', { x: -2000, y, width: 6000, height: o.chao || 90, fill: esc ? '#122233' : C.park }, g);
  camada(1, (t) => { for (let x = 0; x < 1920; x += 120) L(t, x, y + 40, x + 54, y + 40, esc ? '#24364A' : '#FFFFFF', 6); });
  return { g, set(dist) { for (const [c, f] of camadas) at(c, 'transform', `translate(${(-((dist * f) % 1920)).toFixed(1)},0)`); } };
}

// celular vetorial (sem texto pequeno; a mensagem aparece em balão ≥ 28 px)
function celular(par, x, y, w, h, o = {}) {
  const g = S('g', { transform: `translate(${x},${y})` }, par);
  S('rect', { x: 0, y: 0, width: w, height: h, rx: w * 0.15, fill: C.ink }, g);
  const id = 'cel' + Math.floor(Math.random() * 1e9);
  const cp = S('clipPath', { id }, g); S('rect', { x: w * 0.05, y: w * 0.05, width: w * 0.9, height: h - w * 0.1, rx: w * 0.11 }, cp);
  const tela = S('g', { 'clip-path': `url(#${id})` }, g);
  S('rect', { x: 0, y: 0, width: w, height: h, fill: o.fundo || '#FFFFFF' }, tela);
  S('rect', { x: w * 0.36, y: w * 0.08, width: w * 0.28, height: w * 0.05, rx: w * 0.025, fill: C.ink }, g);
  return { g, tela, w, h };
}
function mapaApp(cel, t0, d, o = {}) {  // tela do app: mapa, rota que se desenha, pino e anel, rede de amigos
  const { tela, w, h } = cel, s = w / 300;
  S('rect', { x: 0, y: 0, width: w, height: 70 * s, fill: C.asf }, tela);
  const img = S('image', { href: AS['mark-color'], x: 18 * s, y: 18 * s, width: 40 * s, height: 37 * s }, tela);
  S('rect', { x: 0, y: 70 * s, width: w, height: h * 0.62, fill: '#EAF1ED' }, tela);
  for (const [x1, y1, x2, y2] of [[0, 180, 300, 140], [0, 300, 300, 330], [90, 70, 120, 470], [210, 70, 190, 470], [0, 420, 300, 400]])
    L(tela, x1 * s, y1 * s, x2 * s, y2 * s, '#FFFFFF', 14 * s);
  const rota = S('path', { d: `M ${60 * s} ${400 * s} C ${40 * s} ${300 * s}, ${150 * s} ${330 * s}, ${140 * s} ${240 * s} S ${230 * s} ${150 * s}, ${245 * s} ${120 * s}`,
    stroke: C.vital, 'stroke-width': 11 * s, fill: 'none', 'stroke-linecap': 'round' }, tela);
  tracar(rota, t0, d, (p) => p);
  S('circle', { cx: 60 * s, cy: 400 * s, r: 11 * s, fill: C.pulso }, tela);
  const anel = S('circle', { cx: 245 * s, cy: 120 * s, r: 9 * s, fill: '#FFFFFF', stroke: C.ink, 'stroke-width': 5 * s, opacity: 0 }, tela);
  A(anel, [{ opacity: 0 }, { opacity: 1 }], t0 + d, 0.3);
  const head = S('circle', { r: 9 * s, fill: '#FFFFFF', stroke: C.vitalS, 'stroke-width': 4 * s }, tela);
  const LEN = rota.getTotalLength();
  H((t) => { const p = cl((t - t0) / d); const pt = rota.getPointAtLength(p * LEN); at(head, 'cx', pt.x); at(head, 'cy', pt.y); at(head, 'opacity', p > 0 && p < 1 ? 1 : 0); });
  // rede: amigos se conectando no feed
  const yb = h * 0.62 + 70 * s + 26 * s, cols = [C.vital, C.sol, C.pulso, PCOL[1]], pos = [[60, 0], [130, 50], [205, 0], [265, 55]];
  pos.forEach(([px, py], i) => { if (i) { const ln = L(tela, pos[i - 1][0] * s, yb + pos[i - 1][1] * s, px * s, yb + py * s, C.line, 5 * s);
      A(ln, [{ opacity: 0 }, { opacity: 1 }], (o.rede || t0) + i * 0.5, 0.4); }
    const c = S('circle', { cx: px * s, cy: yb + py * s, r: 20 * s, fill: cols[i] }, tela); A(c, [{ opacity: 0, transform: 'scale(0.4)' }, { opacity: 1, transform: 'scale(1)' }], (o.rede || t0) + i * 0.5 - 0.2, 0.5); c.style.transformBox = 'fill-box'; c.style.transformOrigin = 'center'; });
  return img;
}
function balao(par, x, y, w, titulo, texto, t, o = {}) {  // notificação/mensagem (HTML, ≥ 28 px)
  const b = E('div', 'card', par, { left: x + 'px', top: y + 'px', width: w + 'px', padding: '18px 22px', borderRadius: '22px',
    boxShadow: '0 12px 32px rgba(13,27,42,.18)', display: 'flex', gap: '16px', alignItems: 'flex-start' });
  E('img', '', b, { width: '44px', height: '42px', flex: '0 0 auto', marginTop: '4px' }).src = AS['mark-color'];
  const tx = E('div', '', b); if (titulo) E('div', 't28 b', tx, null, titulo); E('div', 't28', tx, { color: C.ink }, texto);
  if (o.ate) vida(b, t, o.ate, { dy: -30, oy: -20 }); else entra(b, t, { dy: -30 });
  return b;
}
function lupa(par, r = 70, col = C.ink) { const g = S('g', {}, par); S('circle', { cx: 0, cy: 0, r, fill: 'rgba(255,255,255,.18)', stroke: col, 'stroke-width': 12 }, g);
  L(g, r * 0.72, r * 0.72, r * 1.55, r * 1.55, col, 20); return g; }
function sino(par, x, y, s, col, cortado) { const g = S('g', { transform: `translate(${x},${y}) scale(${s})` }, par);
  S('path', { d: 'M -30 18 L 30 18 L 24 8 L 22 -14 Q 20 -40 0 -42 Q -20 -40 -22 -14 L -24 8 Z', fill: col }, g);
  S('circle', { cx: 0, cy: 26, r: 8, fill: col }, g);
  if (cortado) L(g, -40, -46, 40, 40, C.pulso, 9); return g; }
function check(par, x, y, s, col, t) { const p = S('path', { d: `M ${x - 14 * s} ${y} L ${x - 4 * s} ${y + 11 * s} L ${x + 16 * s} ${y - 12 * s}`, stroke: col, 'stroke-width': 7 * s, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, par);
  if (t != null) tracar(p, t, 0.45); return p; }

// ---------------- cena: casca, cabeçalho, rodapé, câmera ----------------
const N = RT.cenas.length, TOTAL = RT.total;
function casca(c, i) {
  const el = E('div', 'cena' + (c.escuro ? ' escuro' : ''), stage), inner = E('div', 'inner', el);
  const t0 = c.inicio, D = c.dur, X = 0.55;
  H((t) => {
    const a = t - t0, b = t - (t0 + D);
    let op = 1, tx = 0, sc = 1;
    if (i > 0) { const p = eio(cl((a + X) / (2 * X))); op = p; tx += (1 - p) * 320; sc *= 1 + (1 - p) * 0.05; }
    if (i < N - 1) { const p = eio(cl((b + X) / (2 * X))); op = Math.min(op, 1 - p); tx -= p * 320; sc *= 1 - p * 0.05; }
    el.style.opacity = op.toFixed(3); el.style.display = op <= 0.002 ? 'none' : 'block';
    el.style.transform = `translate(${tx.toFixed(1)}px,0) scale(${sc.toFixed(4)})`;
    inner.style.transform = `scale(${(1 + 0.014 * cl(a / D)).toFixed(4)})`;
  });
  return { el, inner, t0, D, bt: (k, f) => t0 + ((c.marcas && c.marcas[k] != null) ? c.marcas[k] : f * D) };
}
function cabecalho(c, R, t, o = {}) {
  const leg = E('div', 'leg', R, null, c.legenda); entra(leg, R.__t0 + 0.05, { dx: -40, dy: 0 });
  if (o.semTitulo) return;
  const h = E('h1', 'tit', R); const fim = palavras(h, c.titulo, t, { escuro: c.escuro });
  if (c.sub && !o.semSub) { const s = E('div', 'sub', R, { top: (o.subTop || 196) + 'px' }, c.sub); entra(s, fim - 0.2, { dy: 14 }); }
}
function rodape(c, R, t0) {
  if (c.fonte) { const f = E('div', 'fonte', R, null, c.fonte); entra(f, t0 + 0.8, { dy: 10 }); }
  if (!c.escuro) { const m = E('img', 'marca', R); m.src = AS['mark-color']; entra(m, t0 + 0.8, { dy: 0 }); }
}

// ---------------- HUD: a rota-câmera que atravessa o vídeo ----------------
function hud() {
  const box = E('div', '', stage, { position: 'absolute', inset: 0, pointerEvents: 'none' });
  const svg = svgFull(box);
  // varredura de transição: um trecho de rota cruza a tela em cada troca de cena
  const sw = S('path', { d: 'M -260 860 C 300 600, 760 1020, 1180 700 S 1760 330, 2240 260', stroke: C.vital, 'stroke-width': 30,
    fill: 'none', 'stroke-linecap': 'round', opacity: 0.95 }, svg);
  const swp = S('circle', { r: 20, fill: C.pulso }, svg);
  const SWL = sw.getTotalLength(); at(sw, 'pathLength', 1); at(sw, 'stroke-dasharray', '0.34 3');
  const bordas = RT.cenas.slice(1).map((c) => c.inicio);
  H((t) => {
    let on = false;
    for (const b of bordas) { const p = (t - (b - 0.6)) / 1.2; if (p > 0 && p < 1) { const head = eio(p) * 1.36;
        at(sw, 'stroke-dashoffset', -(head - 0.34)); const pt = sw.getPointAtLength(Math.min(1, head) * SWL);
        at(swp, 'cx', pt.x); at(swp, 'cy', pt.y); at(swp, 'opacity', head < 1 ? 1 : 0); on = true; } }
    at(sw, 'display', on ? 'inline' : 'none'); at(swp, 'display', on ? 'inline' : 'none');
  });
  // trilho inferior: pino na largada, anel na chegada, uma parada por cena, corredor na ponta
  const Y = 1052, X0 = 96, X1 = 1824, xOf = (tt) => lerp(X0, X1, cl(tt / TOTAL));
  L(svg, X0, Y, X1, Y, '#C3CDC8', 5);
  const prog = L(svg, X0, Y, X0, Y, C.vital, 8);
  const paradas = RT.cenas.map((c) => { const x = xOf(c.inicio); return [S('circle', { cx: x, cy: Y, r: 7, fill: '#C3CDC8' }, svg), c.inicio]; });
  S('circle', { cx: X0, cy: Y, r: 11, fill: C.pulso }, svg);
  const anel = S('circle', { cx: X1, cy: Y, r: 10, fill: 'none', stroke: '#7F909E', 'stroke-width': 5 }, svg);
  const corre = pessoa(svg, { cam: C.vital, lim: '#7F909E', lim2: '#A3B0BA' });
  // rótulo de IA: discreto e legível na abertura e no fechamento (política: narração sintética sempre identificada)
  const ia = E('div', '', box, { position: 'absolute', left: '96px', top: '976px', padding: '6px 20px', borderRadius: '9999px',
    background: 'rgba(13,27,42,.78)', border: '2px solid #3B4C5E', color: '#DDE5EA', font: '400 28px/1.25 Archivo', whiteSpace: 'nowrap' },
    '<span style="color:#00C389">●</span> ' + (RT.rotulo_ia || 'Narração gerada por IA (voz sintética)'));
  const c1 = RT.cenas[0], cN = RT.cenas[N - 1];
  H((t) => { const op = Math.max(cl((c1.inicio + c1.dur - 0.4 - t) / 0.4) * cl((t - 0.2) / 0.4), cl((t - cN.inicio - 0.6) / 0.5));
    ia.style.opacity = op.toFixed(3); });
  const split = E('div', '', box, { position: 'absolute' }); split.id = 'split';
  const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  H((t) => {
    const x = xOf(t); at(prog, 'x2', x.toFixed(1));
    for (const [c, ti] of paradas) at(c, 'fill', t >= ti ? C.vital : '#C3CDC8');
    const fim = t >= TOTAL - 0.25;
    at(anel, 'stroke', fim ? C.vital : '#7F909E');
    corre.set(Math.min(x, X1 - 14), Y - 3, 0.2, fim ? POSE.stand() : POSE.run(t * 10));
    let k = 0; for (let j = 0; j < N; j++) if (t >= RT.cenas[j].inicio) k = j;
    stage.classList.toggle('escuro', !!RT.cenas[k].escuro);
    split.innerHTML = `<b>${mmss(t)}</b> · split ${mmss(Math.max(0, t - RT.cenas[k].inicio))}`;
  });
}

// autoria do grupo no fechamento (o rótulo de IA fica no HUD)
function autoria(c, R, top, t) {
  if (!c.autoria) return;
  const a = E('div', 'abs', R, { left: '96px', top: top + 'px', width: '1728px', textAlign: 'center', font: '700 36px/1.2 Archivo', color: '#fff', letterSpacing: '.02em' }, c.autoria);
  entra(a, t - 0.3, { dy: 16 });
}

// ---------------- cenas ----------------
const B = {};

B.capa = (c, R, t0, D, bt) => {
  const svg = svgFull(R), g1 = bt('gancho', 0.45), g2 = bt('gancho2', 0.62), fr = bt('frase', 0.78);
  if (RT.video === 'negocios') {
    const cid = cidade(svg, { y: 900, escuro: true, seed: 5, chao: 200 });
    const trail = L(svg, 0, 905, 1500, 905, C.vital, 12);
    const pino = S('circle', { cy: 905, r: 15, fill: C.pulso }, svg);
    const run = pessoa(svg, { cam: C.vital, lim: '#E8EEF0', lim2: '#93A5B4', bone: C.sol });
    H((t) => { const a = t - t0, v = 330; cid.set(a * v); run.set(1540, 900, 1.35, POSE.run(a * 8.6));
      const px = 1540 - Math.max(0, a - 0.8) * v; at(pino, 'cx', px.toFixed(1)); at(trail, 'x1', Math.max(px, -40).toFixed(1));
      at(trail, 'x2', 1530); at(trail, 'opacity', a > 0.8 ? 1 : 0); at(pino, 'opacity', a > 0.8 ? 1 : 0); }, t0 - 1, t0 + D + 1);
  } else {
    // "laboratório": linhas de dados e uma lupa que encontra as anomalias
    const r = rng(11), cells = [];
    for (let i = 0; i < 13; i++) for (let j = 0; j < 6; j++) {
      const w = 50 + r() * 50, x = 1310 + j * 92, y = 250 + i * 54;
      cells.push([S('rect', { x, y, width: w, height: 22, rx: 11, fill: C.asfL }, svg), x + w / 2, y + 11, r() < 0.17]);
    }
    const lp = lupa(svg, 92, '#FFFFFF');
    H((t) => { const a = t - t0, lx = 1580 + 200 * Math.sin(a * 0.55), ly = 560 + 240 * Math.sin(a * 0.83 + 1);
      at(lp, 'transform', `translate(${lx.toFixed(1)},${ly.toFixed(1)})`);
      for (const [el, x, y, an] of cells) { const dd = Math.hypot(x - lx, y - ly); at(el, 'fill', dd < 95 ? (an ? C.pulso : C.vital) : C.asfL); } }, t0 - 1, t0 + D + 1);
  }
  // identificação neutra
  const id = E('div', 'abs', R, { left: '96px', top: '236px', width: '1150px' });
  const lk = E('img', '', id, { height: '76px', display: 'block', marginBottom: '34px' }); lk.src = AS['lockup-reverse'];
  E('div', 'sb', id, { font: '600 32px/1.3 Archivo', color: C.vital, letterSpacing: '.03em', textTransform: 'uppercase' }, c.ident[0]);
  E('div', 'b', id, { font: '800 58px/1.15 Archivo', color: '#fff', margin: '10px 0 18px' }, c.ident[1]);
  E('div', '', id, { font: '400 32px/1.3 Archivo', color: C.onAsfM }, c.ident[2]);
  vida(id, t0 + 0.15, g1 - 0.45, { dy: 30, oy: -60 });
  const leg = E('div', 'leg', R, null, c.legenda); entra(leg, t0 + 0.05, { dx: -40, dy: 0 });
  // gancho em tipografia cinética
  const q = E('div', 'abs', R, { left: '96px', top: '226px', width: (RT.video === 'negocios' ? 1260 : 1180) + 'px' });
  const h = E('div', '', q, { font: 'italic 800 92px/1.04 Archivo', color: '#fff', letterSpacing: '-.01em' });
  palavras(h, c.titulo, g1, { step: 0.11 });
  if (c.titulo2) { const h2 = E('div', '', q, { font: '600 44px/1.2 Archivo', color: C.onAsfM, marginTop: '26px' }); palavras(h2, c.titulo2, g2, { step: 0.07 }); }
  A(q, [{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0.22, transform: 'translateY(-36px)' }], fr - 0.2, 0.8);
  const f = E('div', 'abs', R, { left: '96px', top: '668px', width: '1300px', font: 'italic 800 64px/1.12 Archivo', color: '#fff' });
  palavras(f, c.sub, fr, { step: 0.09, hlLast: 2, escuro: true });
};

B.base = (c, R, t0, D, bt) => {
  const dd = bt('dados', 0.17), svg = svgFull(R);
  const gI = S('g', {}, svg);
  const cid = cidade(gI, { y: 820, seed: 9, chao: 90 });
  const trilhas = [[C.vital, 860], [C.sol, 840], [C.pulso, 880]].map(([col]) => L(gI, 0, 0, 0, 0, col, 9));
  const pinos = [0, 1, 2].map(() => S('circle', { r: 11, fill: C.pulso }, gI));
  const bk = bici(gI, C.ink);
  const ciclista = pessoa(gI, { cam: C.sol, bone: C.ink });
  const corredor = pessoa(gI, { cam: C.vital, coque: true });
  const andante = pessoa(gI, { cam: C.pulso });
  const cel = celular(svg, 1430, 236, 300, 600);
  mapaApp(cel, t0 + 0.6, 5.0, { rede: t0 + 2.4 });
  const celG = cel.g;
  const intro = E('h1', 'tit', R); palavras(intro, c.intro, t0 + 0.4, { step: 0.12 });
  A(intro, [{ opacity: 1 }, { opacity: 0 }], dd - 0.3, 0.4);
  const b1 = balao(R, 1210, 330, 420, 'Desafio do mês', 'Bora fechar a semana?', t0 + 2.0, { ate: dd - 0.5 });
  const b2 = balao(R, 1240, 690, 400, 'Feed', 'Nova conexão: treino em dupla?', t0 + 3.2, { ate: dd - 0.4 });
  H((t) => {
    const a = t - t0, v = 230;
    cid.set(a * v);
    const xs = [700, 1060, 420], ys = [860, 840, 880], sc = [1.05, 0.95, 1.0];
    corredor.set(xs[0], ys[0], sc[0], POSE.run(a * 8.2));
    bk.set(xs[1], ys[1], sc[1], a * 7); ciclista.set(xs[1], ys[1], sc[1], POSE.bike(a * 7));
    andante.set(xs[2], ys[2], sc[2], POSE.walk(a * 5));
    // a rota de cada um se desenha atrás, a partir de um pino que fica para trás
    [0, 1, 2].forEach((k) => { const sp = [v, v, v * 0.55][k]; const px = xs[k] - Math.max(0, a - 0.5 - k * 0.4) * sp;
      at(trilhas[k], 'x1', px.toFixed(1)); at(trilhas[k], 'x2', xs[k] - 10); at(trilhas[k], 'y1', ys[k] + 4); at(trilhas[k], 'y2', ys[k] + 4);
      at(pinos[k], 'cx', px.toFixed(1)); at(pinos[k], 'cy', ys[k] + 4); const vis = a > 0.5 + k * 0.4 ? 1 : 0; at(trilhas[k], 'opacity', vis); at(pinos[k], 'opacity', vis); });
    // zoom contínuo: a cena vira a faixa de cima e os dados nascem embaixo
    const k = tw(t, dd - 0.2, 1.4); const s = lerp(1, 0.56, k);
    at(gI, 'transform', `translate(${lerp(0, 960 - 960 * 0.56, k).toFixed(1)},${lerp(0, 600 - 860 * 0.56 - 18, k).toFixed(1)}) scale(${s.toFixed(4)})`);
    at(celG, 'transform', `translate(${lerp(1430, 2200, k).toFixed(1)},236)`);
  }, t0 - 1, t0 + D + 1);
  // máscara suave nas bordas da faixa
  cabecalho(c, R, dd + 0.2, { semSub: true });
  // dados
  const b = RES.base, tot = b.ativos_30_09;
  const lab = E('div', 'abs t30 mut', R, { left: '96px', top: '640px' }, 'pagantes em 30/09'); entra(lab, dd + 0.6);
  const num = E('div', 'abs num hl', R, { left: '90px', top: '676px', fontSize: '150px', lineHeight: '1' }, '0');
  entra(num, dd + 0.6); contar(num, dd + 0.7, 2.2, 0, tot, (x) => nf(Math.round(x)));
  A(num, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], dd + 2.9, 0.6);
  const c84 = E('div', 'abs t28', R, { left: '96px', top: '860px', width: '640px' });
  c84.innerHTML = `<span class="hl b" style="font-size:34px">${pct(b.anual_rotulo_60d_vazio_pct, 0)}</span> dos anuais não podem “sair em 60 dias”: só ${nf(b.P2_renova_ate_29_11)} renovam até 29/11`;
  entra(c84, bt('c84', 0.85)); A(c84.querySelector('.hl'), [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], bt('c84', 0.85) + 0.4, 0.5);
  const pubs = [['P1 · mensal, renovação ligada', b.publico_P1, C.vital, 'p1'], ['P2 · anual, renovação ligada', b.publico_P2, C.valor, 'p2'],
    ['R · renovação desligada', b.publico_R, C.neutro, 'r']];
  const mx = Math.max(...pubs.map((p) => p[1]));
  pubs.forEach(([nome, n, col, mk], i) => {
    const y = 640 + i * 100, tb = bt(mk, 0.45 + i * 0.12);
    const l = E('div', 'abs t32 b', R, { left: '820px', top: y + 'px' }, nome); entra(l, tb - 0.2);
    const bar = E('div', 'abs', R, { left: '820px', top: (y + 46) + 'px', height: '34px', borderRadius: '17px', background: col, width: (n / mx * 820) + 'px', transformOrigin: 'left center' });
    A(bar, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], tb, 1.2);
    const v = E('div', 'abs num', R, { left: (820 + n / mx * 820 + 18) + 'px', top: (y + 34) + 'px', fontSize: '50px' }, '0');
    entra(v, tb + 0.2, { dy: 0 }); contar(v, tb, 1.2, 0, n, (x) => nf(Math.round(x)));
    // os pontos (pessoas) saem da cena e caem na barra
    const r = rng(40 + i);
    for (let j = 0; j < 22; j++) { const d = S('circle', { r: 7, fill: col }, svg); const sx = 300 + r() * 1300, sy = 380 + r() * 180, ex = 830 + r() * (n / mx * 780), ey = y + 63, tj = tb - 0.6 + j * 0.035;
      H((t) => { const p = cl((t - tj) / 0.9); if (p <= 0 || p >= 1) { at(d, 'opacity', 0); return; } const e = eio(p);
        at(d, 'cx', lerp(sx, ex, e).toFixed(1)); at(d, 'cy', (lerp(sy, ey, e) - Math.sin(e * Math.PI) * 120).toFixed(1)); at(d, 'opacity', p < 0.85 ? 1 : (1 - p) / 0.15); }, t0, t0 + D); }
  });
};

B.churn = (c, R, t0, D, bt) => {
  const svg = svgFull(R), s = RES.churn.serie_mensal, n = s.length;
  const X0 = 220, X1 = 1150, Y0 = 880, Y1 = 380, lo = 0.03, hi = 0.09;
  const xOf = (i) => lerp(X0, X1, i / (n - 1)), yOf = (v) => lerp(Y0, Y1, (v - lo) / (hi - lo));
  for (const v of [0.04, 0.06, 0.08]) { L(svg, X0, yOf(v), X1, yOf(v), C.line, 2); T(svg, X0 - 18, yOf(v) + 10, pct(v, 0), { s: 28, f: C.muted, a: 'end' }); }
  const meses = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  [0, 6, 12, n - 1].forEach((i) => { const [yy, mm] = s[i].mes.split('-'); T(svg, xOf(i), Y0 + 44, `${meses[+mm - 1]}/${yy.slice(2)}`, { s: 28, f: C.muted, a: 'middle' }); });
  const tA = t0 + 0.7, tD = Math.max(8, bt('reaj', 0.7) - tA - 0.5);
  const iRe = s.findIndex((r) => r.mes === '2026-03'), iPk = s.reduce((m, r, i) => (r.churn > s[m].churn ? i : m), 0);
  const tOf = (i) => tA + (i / (n - 1)) * tD;
  // médias tracejadas
  const m25 = RES.churn.media_2025, m26 = RES.churn.media_2026_jan_set, i26 = s.findIndex((r) => r.mes === '2026-01');
  const d1 = L(svg, xOf(0), yOf(m25), xOf(i26 - 1), yOf(m25), C.muted, 3, { 'stroke-dasharray': '10 9' }); A(d1, [{ opacity: 0 }, { opacity: 1 }], tOf(i26 - 1), 0.6);
  const d2 = L(svg, xOf(i26), yOf(m26), xOf(n - 1), yOf(m26), C.ink, 3, { 'stroke-dasharray': '10 9' }); A(d2, [{ opacity: 0 }, { opacity: 1 }], tOf(n - 1), 0.6);
  const l1 = T(svg, X0, 330, `tracejado: média 2025 ${pct(m25)}`, { s: 28, f: C.muted }); A(l1, [{ opacity: 0 }, { opacity: 1 }], tOf(i26 - 1) + 0.4, 0.5);
  const l2 = T(svg, X0 + 365, 330, `· jan–set/26 ${pct(m26)}`, { s: 28, f: C.ink, w: 700 }); A(l2, [{ opacity: 0 }, { opacity: 1 }], tOf(n - 1) + 0.4, 0.5);
  // marco do reajuste (bandeira)
  const xr = (xOf(iRe - 1) + xOf(iRe)) / 2, fl = S('g', {}, svg);
  L(fl, xr, Y0, xr, Y1 - 10, C.pulso, 4, { 'stroke-dasharray': '8 8' });
  const pen = S('path', { d: `M ${xr} ${Y1 - 10} l 46 14 l -46 14 Z`, fill: C.pulso }, fl);
  T(fl, xr - 14, Y1 + 14, 'reajuste 01/03 [H]', { s: 28, f: C.pulso, w: 700, a: 'end' });
  A(fl, [{ opacity: 0 }, { opacity: 1 }], tOf(iRe), 0.5);
  H((t) => { const w = Math.sin((t - t0) * 6) * 3 * cl((t - tOf(iRe)) / 0.5); at(pen, 'transform', `rotate(${w.toFixed(2)},${xr},${Y1 - 3})`); });
  // pico de abril em "sol"
  const pk = S('circle', { cx: xOf(iPk), cy: yOf(s[iPk].churn), r: 22, fill: C.sol }, svg);
  A(pk, [{ opacity: 0 }, { opacity: 1 }], tOf(iPk), 0.4);
  // a linha é uma rota: pino na largada, corredor na ponta, anel na chegada
  const d = s.map((r, i) => `${i ? 'L' : 'M'} ${xOf(i).toFixed(1)} ${yOf(r.churn).toFixed(1)}`).join(' ');
  const rota = S('path', { d, stroke: C.vital, 'stroke-width': 10, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, svg);
  tracar(rota, tA, tD, (p) => p);
  const pkl = E('div', 'abs t30 b', R, { left: (xOf(iPk) + 26) + 'px', top: (yOf(s[iPk].churn) - 30) + 'px' });
  pkl.innerHTML = `<span class="hl" style="background-size:100% 82%">${s[iPk].mes === '2026-04' ? 'abr/26' : s[iPk].mes}: ${pct(s[iPk].churn)}</span>`;
  entra(pkl, tOf(iPk) + 0.2, { dy: 10 });
  S('circle', { cx: xOf(0), cy: yOf(s[0].churn), r: 13, fill: C.pulso }, svg);
  const anel = S('circle', { cx: xOf(n - 1), cy: yOf(s[n - 1].churn), r: 12, fill: '#fff', stroke: C.ink, 'stroke-width': 5 }, svg);
  A(anel, [{ opacity: 0 }, { opacity: 1 }], tA + tD, 0.3);
  const rr = pessoa(svg, { cam: C.vital, coque: true });
  H((t) => { const p = cl((t - tA) / tD), fi = p * (n - 1), i = Math.min(n - 2, Math.floor(fi)), f = fi - i;
    const x = lerp(xOf(i), xOf(i + 1), f), y = lerp(yOf(s[i].churn), yOf(s[i + 1].churn), f);
    rr.set(x, y - 6, 0.38, p >= 1 ? POSE.stand() : POSE.run((t - t0) * 10)); at(rr.g, 'opacity', t > tA - 0.2 ? 1 : 0); }, t0 - 1, t0 + D + 1);
  // cartões à direita
  const ch = RES.churn, did = ch.did[3];
  const cards = [['vol', pct(ch.composicao_perdas_share['2026']['voluntário'], 0), 'das perdas de 2026 são renovação desligada, não falha de cobrança'],
    ['mens', `${pct(ch.media_por_plano.mensal_2025)} → ${pct(ch.media_por_plano.mensal_2026)}`, 'churn mensal do plano mensal, 2025 → 2026'],
    ['reaj', `${sg(did.coef * 100)} p.p. [H]`, `desligamento do mensal × anual depois de 01/03, IC ${ic(did.ic95_lo * 100, did.ic95_hi * 100)}`]];
  cards.forEach(([mk, big, txt], i) => { const cd = E('div', 'card', R, { left: '1250px', top: (350 + i * 192) + 'px', width: '574px', height: '172px' });
    E('div', 'num', cd, { fontSize: '64px', lineHeight: '1', color: i === 2 ? C.risco : C.ink }, big); E('div', 't28 mut', cd, { marginTop: '10px' }, txt);
    entra(cd, bt(mk, 0.3 + i * 0.2) - 0.2, { dx: 80, dy: 0 }); });
  // contexto de mercado (revisão do Grupo 12): LTV do mensal ≈ 2,3× o CAC
  const mk = RES.mercado;
  if (mk && c.marcas && c.marcas.ltv != null) {
    const lt = E('div', 'abs t28', R, { left: '1250px', top: '918px', padding: '4px 18px', borderRadius: '12px', background: C.vitalSoft, color: C.ink, whiteSpace: 'nowrap' },
      `<b>LTV do mensal ≈ ${nf(mk.ltv_sobre_cac, 1)}× o CAC</b> (R$ ${nf(mk.cac, 0)})`);
    entra(lt, bt('ltv', 0.67) - 0.2, { dy: 14 });
  }
};

B.personas = (c, R, t0, D, bt) => {
  const svg = svgFull(R), tC = bt('cl', 0.22), tL = bt('p0', 0.4) - 0.6, tps = [bt('p0', 0.4), bt('p1', 0.57), bt('p2', 0.69), bt('p3', 0.84)];
  const G = 840, tA = t0 + 0.3, lenA = tC - tA;
  // fase A: o parque, quatro jeitos de treinar; cada passo deixa um ponto (o rastro)
  const parque = S('g', {}, svg);
  S('rect', { x: -100, y: G - 4, width: 2120, height: 120, fill: C.park }, parque);
  const r0 = rng(5); for (let i = 0; i < 9; i++) { const x = 120 + i * 220 + r0() * 60; L(parque, x, G, x, G - 90, '#9AA8A0', 8); S('circle', { cx: x, cy: G - 120, r: 40 + r0() * 14, fill: '#BFE9D6' }, parque); }
  banco(parque, 1560, G + 6, 1.0);
  A(parque, [{ opacity: 1 }, { opacity: 0 }], tC + 0.2, 0.8);
  const atores = [
    { p: pessoa(svg, { cam: PCOL[0], coque: true }), x0: 80, v: 210, mode: 'run', s: 0.95 },
    { p: pessoa(svg, { cam: PCOL[1] }), x0: -60, v: 190, mode: 'run', s: 0.9 },
    { p: pessoa(svg, { cam: PCOL[1], coque: true }), x0: -130, v: 190, mode: 'run', s: 0.92 },
    { p: pessoa(svg, { cam: PCOL[2] }), x0: 460, v: 200, mode: 'slow', s: 0.95 },
    { p: pessoa(svg, { cam: PCOL[3], bone: C.ink }), x0: 1300, v: 75, mode: 'sit', s: 1.0 },
  ];
  const posA = (ac, a) => { // posição x e pose no instante a (s desde tA)
    if (ac.mode === 'run') return [ac.x0 + ac.v * a, POSE.run(a * 8.4)];
    if (ac.mode === 'slow') { const k = cl(a / lenA); const vv = lerp(ac.v, 50, k); const x = ac.x0 + ac.v * a - (ac.v - 50) * a * k / 2;
      return [x, k < 0.5 ? POSE.run(a * 8) : mix(POSE.run(a * 8), POSE.walk(a * 5), cl((k - 0.5) / 0.2))]; }
    const tsit = lenA * 0.7, xs = 1540; const x = Math.min(xs, ac.x0 + ac.v * a);
    if (a < tsit) return [x, POSE.walk(a * 4.5)];
    return [xs, mix(POSE.walk(a * 4.5), POSE.sit(), cl((a - tsit) / 0.5))];
  };
  const pYs = [G, G - 26, G - 26, G + 10, G + 6], quem = [0, 1, 1, 2, 3];
  atores.forEach((ac, i) => H((t) => { const a = Math.max(0, t - tA); const [x, P] = posA(ac, a); ac.p.set(x, pYs[i], ac.s, P);
    at(ac.p.g, 'opacity', (1 - tw(t, tC, 0.7)).toFixed(3)); }, t0 - 1, tC + 1.5));
  // pontos: proporcionais ao tamanho de cada persona em 30/09
  const NTOT = 220, nP = PERS.map((p) => Math.max(10, Math.round(p.pct_0930 * NTOT)));
  const r = rng(77), pts = [];
  const centros = [[960, 560], [1430, 470], [600, 520], [1180, 760]];
  const lanesY = [450, 570, 690, 810], LX0 = 680, LX1 = 1820, LL = LX1 - LX0;
  const vel = PERS.map((p) => 24 * p.medias_features_0731.dias_ativos_mes);
  nP.forEach((nk, k) => { for (let j = 0; j < nk; j++) {
    const atorIdx = k === 1 ? (j % 2 ? 2 : 1) : [0, 1, 3, 4][k];
    const ts = k === 3 ? (j / nk) * lenA * 0.7 : (j / nk) * lenA;
    const el = S('path', { d: glyph(0, 5), fill: C.neutro, opacity: 0 }, svg);
    const ang = r() * Math.PI * 2, rad = Math.sqrt(r());
    pts.push({ el, k, ts, ator: atorIdx, cx: 960 + Math.cos(ang) * rad * 420, cy: 620 + Math.sin(ang) * rad * 230,
      kx: centros[k][0] + gauss(r) * 34 * Math.sqrt(nk / 30), ky: centros[k][1] + gauss(r) * 26 * Math.sqrt(nk / 30),
      u: r(), jy: (r() - 0.5) * 56, gl: false });
  } });
  // fase B: k-means (centróides) e fase C: pista com quatro raias
  const cents = centros.map(() => S('circle', { r: 26, fill: 'none', stroke: C.ink, 'stroke-width': 5, opacity: 0 }, svg));
  const cIni = centros.map(() => [600 + r() * 720, 420 + r() * 380]);
  const pista = S('g', {}, svg);
  lanesY.forEach((y) => { S('rect', { x: LX0 - 20, y: y - 52, width: LL + 40, height: 104, rx: 52, fill: '#EDF2EF' }, pista); });
  svg.insertBefore(pista, parque.nextSibling);
  A(pista, [{ opacity: 0 }, { opacity: 1 }], tL - 0.2, 0.8);
  H((t) => {
    const a = t - tA;
    for (const q of pts) {
      let x, y, op = 1;
      if (t < tC) { if (a < q.ts) { at(q.el, 'opacity', 0); continue; }
        const ac = atores[q.ator]; const [fx] = posA(ac, q.ts); x = fx - 8; y = pYs[q.ator] + 6; }
      else {
        const ac = atores[q.ator]; const [fx] = posA(ac, q.ts); const ax = fx - 8, ay = pYs[q.ator] + 6;
        const k1 = tw(t, tC, 1.1), k2 = tw(t, tC + 1.2, 1.3), k3 = tw(t, tL, 1.2);
        x = lerp(lerp(ax, q.cx, k1), q.kx, k2); y = lerp(lerp(ay, q.cy, k1), q.ky, k2);
        if (k3 > 0) { const lx = LX0 + (((q.u * LL - (t - tL) * vel[q.k]) % LL) + LL) % LL, ly = lanesY[q.k] + q.jy;
          x = lerp(x, lx, k3); y = lerp(y, ly, k3); }
        if (k2 > 0.5 && !q.gl) { at(q.el, 'd', glyph(q.k, 7)); at(q.el, 'fill', PCOL[q.k]); q.gl = true; }
        if (k2 <= 0.5 && q.gl) { at(q.el, 'd', glyph(0, 5)); at(q.el, 'fill', C.neutro); q.gl = false; }
      }
      at(q.el, 'transform', `translate(${x.toFixed(1)},${y.toFixed(1)})`); at(q.el, 'opacity', op);
    }
    cents.forEach((ce, k) => { const kk = tw(t, tC + 1.0, 1.5); at(ce, 'cx', lerp(cIni[k][0], centros[k][0], kk).toFixed(1));
      at(ce, 'cy', lerp(cIni[k][1], centros[k][1], kk).toFixed(1)); at(ce, 'opacity', (tw(t, tC + 0.9, 0.4) * (1 - tw(t, tL, 0.6))).toFixed(3)); });
  }, t0 - 1, t0 + D + 1);
  // personagens nas raias e rótulos
  const raia = [
    { p: [pessoa(svg, { cam: PCOL[0], coque: true })], pose: (a) => POSE.run(a * 9) },
    { p: [pessoa(svg, { cam: PCOL[1] }), pessoa(svg, { cam: PCOL[1], coque: true })], pose: (a) => POSE.run(a * 9.4) },
    { p: [pessoa(svg, { cam: PCOL[2] })], pose: (a) => POSE.walk(a * 3.6) },
    { p: [pessoa(svg, { cam: PCOL[3], bone: C.ink })], pose: () => POSE.sit() },
  ];
  banco(svg, 1660, lanesY[3] + 36, 0.48).setAttribute('opacity', 0);
  const bq = svg.lastChild; A(bq, [{ opacity: 0 }, { opacity: 1 }], tps[3] - 0.3, 0.5);
  raia.forEach((ra, k) => ra.p.forEach((pp, j) => H((t) => { const a = t - t0, vis = tw(t, tps[k] - 0.4, 0.6);
    pp.set(1660 + j * 46, lanesY[k] + 38 - (k === 3 ? 4 : 0), 0.5, ra.pose(a + j * 0.35)); at(pp.g, 'opacity', vis.toFixed(3)); }, t0 - 1, t0 + D + 1)));
  PERS.forEach((p, k) => { const y = lanesY[k];
    const l = E('div', 'abs', R, { left: '96px', top: (y - 48) + 'px', width: '560px' });
    E('div', 't36 b', l, null, `<span style="color:${PCOL[k]}">${GL[k]}</span> ${p.nome}`);
    E('div', 't28 mut', l, null, `${pct(p.pct_0930, 0)} · ${nf(p.n_0930)} · ${nf(p.medias_features_0731.dias_ativos_mes, 1)} dias ativos/mês`);
    entra(l, tps[k] - 0.3, { dx: -40, dy: 0 }); });
  // quadro de segmento útil (revisão do Grupo 12): critérios atendidos por persona, de 5
  const su = RES.clusters.segmento_util;
  if (su && c.marcas && c.marcas.util != null) {
    const tu = bt('util', 0.75);
    const q = E('div', 'abs', R, { left: '96px', top: '282px', width: '1728px', display: 'flex', gap: '14px', alignItems: 'center' });
    E('div', 't28 b', q, { marginRight: '6px' }, 'Segmento útil:');
    PERS.forEach((p, k) => { const r = su[p.nome]; if (!r) return; const ok = r.n_ok === 5;
      E('div', 'pill', q, { background: ok ? C.vitalSoft : '#FBE5DF', color: C.ink, fontWeight: 600 },
        `<span style="color:${PCOL[k]}">${GL[k]}</span> ${p.nome} <b>${r.n_ok}/5</b>`); });
    entra(q, tu - 0.2, { dy: 16 });
  }
};

B.virada = (c, R, t0, D, bt) => {
  const tS = bt('split', 0.24), tDn = bt('desce', 0.34), tUp = bt('sobe', 0.55), tW = bt('uau', 0.9);
  const svg = svgFull(R);
  const div = L(svg, 960, 300, 960, 950, C.line, 4); tracar(div, tS + 0.2, 0.8);
  // dois celulares sobrepostos (parecem um só) que se separam no split
  const mkPhone = (dx) => {
    const box = E('div', 'abs', R, { left: '810px', top: '330px', width: '300px', height: '600px' });
    const vib = E('div', '', box, { position: 'absolute', inset: 0 });
    const s2 = S('svg', { width: 300, height: 600, viewBox: '0 0 300 600', style: 'position:absolute;left:0;top:0;overflow:visible' }, vib);
    const cel = celular(s2, 0, 0, 300, 600, { fundo: '#EEF3F0' });
    mapaApp(cel, t0 + 0.4, 4.0, { rede: t0 + 2.0 });
    const bub = E('div', 'card', vib, { left: '-30px', top: '96px', width: '360px', padding: '16px 20px', borderRadius: '20px', boxShadow: '0 10px 28px rgba(13,27,42,.2)' });
    E('div', 't28 b', bub, null, 'Vitaliza'); E('div', 't28', bub, null, c.mensagem || '');
    entra(bub, t0 + 1.1, { dy: -24 });
    A(box, [{ transform: 'translate(0,0)' }, { transform: `translate(${dx}px,0)` }], tS, 1.1, { ease: 'cubic-bezier(.65,0,.35,1)' });
    H((t) => { const a = t - (tS + 1.0); const env = a > 0 && a < 0.9 ? Math.sin(a * 70) * 3 * (1 - a / 0.9) : 0;
      vib.style.transform = `rotate(${env.toFixed(2)}deg) translateX(${(env * 1.5).toFixed(1)}px)`; });
    return { box, vib, bub };
  };
  const L1 = mkPhone(110 - 810), R1 = mkPhone(1070 - 810);
  const lab = E('div', 'abs t28 mut', R, { left: '560px', top: '276px', width: '800px', textAlign: 'center' }, 'mensagem da campanha (ilustrativa)');
  vida(lab, t0 + 1.2, tS, {});
  // interruptor da renovação no celular do anual parado
  const tg = E('div', 'card', R1.vib, { left: '16px', top: '300px', width: '268px', padding: '14px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' });
  E('div', 't28 b', tg, { lineHeight: '1.15' }, 'Renovação<br>automática');
  const pill = E('div', '', tg, { width: '78px', height: '44px', borderRadius: '22px', background: C.vital, position: 'relative', flex: '0 0 auto' });
  const knob = E('div', '', pill, { position: 'absolute', top: '5px', left: '39px', width: '34px', height: '34px', borderRadius: '17px', background: '#fff' });
  entra(tg, tUp - 1.0, { dy: 20 });
  A(knob, [{ left: '39px' }, { left: '5px' }], tUp, 0.4); A(pill, [{ background: C.vital }, { background: C.neutro }], tUp, 0.4);
  // pessoas: o mensal volta a correr; o anual parado, no sofá, desliga
  const sf = sofa(svg, 1470, 935, 0.9); A(sf, [{ opacity: 0 }, { opacity: 1 }], tS + 0.6, 0.5);
  const pL = pessoa(svg, { cam: C.vital, coque: true, fone: true }), pR = pessoa(svg, { cam: C.sol, fone: true });
  const chaoL = S('g', {}, svg); L(chaoL, 420, 938, 600, 938, C.line, 6);
  const trail = L(svg, 520, 940, 520, 940, C.vital, 9); const pin = S('circle', { cx: 520, cy: 940, r: 11, fill: C.pulso, opacity: 0 }, svg);
  H((t) => { const a = t - t0, k = tw(t, tDn, 0.7);
    pL.set(510, 936, 1.0, k <= 0 ? POSE.phone() : mix(POSE.phone(), POSE.run(a * 8.5), k)); at(pL.fone, 'opacity', k < 0.5 ? 1 : 0);
    const run = Math.max(0, t - tDn - 0.4); at(trail, 'x1', Math.max(440, 500 - run * 120).toFixed(1)); at(pin, 'cx', Math.max(440, 500 - run * 120).toFixed(1));
    at(pin, 'opacity', run > 0 ? 1 : 0); at(trail, 'opacity', run > 0 ? 1 : 0);
    pR.set(1450, 935, 0.95, POSE.sitphone()); at(pL.g, 'opacity', tw(t, tS + 0.6, 0.5).toFixed(3)); at(pR.g, 'opacity', tw(t, tS + 0.6, 0.5).toFixed(3));
    at(chaoL, 'opacity', tw(t, tS + 0.6, 0.5).toFixed(3)); }, t0 - 1, t0 + D + 1);
  // barras: controle × mensagem
  const cm = RES.campanha.mensal_cupom, cp = RES.campanha.anual_ligado_parado_qualquer, BASE = 930, SC = 330 / 0.35;
  const barras = (x0, ctrl, trat, tAnim, col, nomeTrat) => {
    const g = S('g', {}, svg); A(g, [{ opacity: 0 }, { opacity: 1 }], tS + 0.8, 0.6);
    S('rect', { x: x0, y: BASE - ctrl * SC, width: 80, height: ctrl * SC, rx: 10, fill: C.neutro }, g);
    const b2 = S('rect', { x: x0 + 160, width: 80, rx: 10, fill: col }, g);
    T(g, x0 + 40, BASE + 34, 'controle', { s: 28, f: C.muted, a: 'middle' }); T(g, x0 + 200, BASE + 34, nomeTrat, { s: 28, f: C.muted, a: 'middle' });
    T(g, x0 + 40, BASE - ctrl * SC - 14, pct(ctrl, 0), { s: 30, w: 700, a: 'middle' });
    const vt = T(g, x0 + 200, 0, '', { s: 30, w: 700, a: 'middle' });
    H((t) => { const v = lerp(ctrl, trat, tw(t, tAnim, 1.4)); at(b2, 'y', (BASE - v * SC).toFixed(1)); at(b2, 'height', (v * SC).toFixed(1));
      at(vt, 'y', (BASE - v * SC - 14).toFixed(1)); vt.textContent = pct(v, 0); });
  };
  barras(600, cm.p_c, cm.p_t, tDn, C.ret, 'cupom');
  barras(1540, cp.p_c, cp.p_t, tUp, C.risco, 'mensagem');
  const hL = E('div', 'abs t32 b', R, { left: '96px', top: '290px' }, 'MENSAL · cupom'); entra(hL, tS + 0.6);
  const hR = E('div', 'abs t32 b', R, { left: '1056px', top: '290px' }, 'ANUAL PARADO · qualquer mensagem'); entra(hR, tS + 0.6);
  const dL = E('div', 'abs', R, { left: '600px', top: '360px', width: '340px' });
  E('div', 'num', dL, { fontSize: '68px', lineHeight: '1', color: C.ret }, `${sg(cm.efeito * 100)} p.p.`);
  E('div', 't28 mut', dL, { marginTop: '8px' }, `saída do mensal, IC ${ic(cm.ic_lo * 100, cm.ic_hi * 100)}`);
  entra(dL, tDn + 0.9, { dy: 16 });
  const dR = E('div', 'abs', R, { left: '1530px', top: '350px', width: '360px' });
  const big = E('div', 'num hl', dR, { fontSize: '84px', lineHeight: '1', display: 'inline-block' }, `${sg(cp.efeito * 100)} p.p.`);
  E('div', 't28 mut', dR, { marginTop: '8px' }, `desligamento, IC ${ic(cp.ic_lo * 100, cp.ic_hi * 100)} · z = ${nf(cp.z, 1)}`);
  A(dR, [{ opacity: 0, transform: 'scale(0.6)' }, { opacity: 1, transform: 'scale(1.08)', offset: 0.7 }, { opacity: 1, transform: 'scale(1)' }], tW - 0.4, 0.8);
  dR.style.transformOrigin = 'left center';
  A(big, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], tW, 0.5);
};

B.reacao = (c, R, t0, D, bt) => {
  const svg = svgFull(R), rev = RES.clusters.revisao, ys = [390, 500, 610, 720];
  const linhas = [[0, 'anual · desafio', 'anual ligado|desafio', 'desafio'], [1, 'anual · qualquer mensagem', 'anual ligado|qualquer', 'qualquer'],
    [2, 'anual · qualquer mensagem', 'anual ligado|qualquer', 'qualquer'], [3, 'anual · qualquer mensagem', 'anual ligado|qualquer', 'qualquer']];
  const X0 = 860, X1 = 1640, lo = -10, hi = 30, xOf = (v) => lerp(X0, X1, (v - lo) / (hi - lo));
  for (const v of [-10, 0, 10, 20, 30]) { L(svg, xOf(v), 330, xOf(v), 780, v === 0 ? C.ink : C.line, v === 0 ? 3 : 2); T(svg, xOf(v), 815, (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v), { s: 28, f: C.muted, a: 'middle' }); }
  const tp = [bt('p0', 0.12), bt('p23', 0.22), bt('p23', 0.22) + 0.5, bt('p23', 0.22) + 1.0];
  const mini = [pessoa(svg, { cam: PCOL[0], coque: true }), pessoa(svg, { cam: PCOL[1] }), pessoa(svg, { cam: PCOL[1], coque: true }), pessoa(svg, { cam: PCOL[2] }), pessoa(svg, { cam: PCOL[3], bone: C.ink })];
  banco(svg, 168, ys[3] + 48, 0.5);
  H((t) => { const a = t - t0;
    mini[0].set(150, ys[0] + 44, 0.5, POSE.run(a * 9)); mini[1].set(132, ys[1] + 44, 0.5, POSE.run(a * 9.4)); mini[2].set(176, ys[1] + 44, 0.5, POSE.run(a * 9.4 + 0.4));
    mini[3].set(150, ys[2] + 44, 0.5, POSE.walk(a * 3.5)); mini[4].set(168, ys[3] + 48, 0.5, POSE.sit()); }, t0 - 1, t0 + D + 1);
  linhas.forEach(([k, sub, hk, ck], i) => {
    const d = PERS[k].campanha['anual ligado'][ck], sig = rev[PERS[k].nome].holm[hk].sig_holm, y = ys[i];
    const col = !sig ? C.neutro : d.dif_pp < 0 ? C.ret : C.risco;
    const l = E('div', 'abs', R, { left: '240px', top: (y - 30) + 'px', width: '600px' });
    E('div', 't32 b', l, null, PERS[k].nome); E('div', 't28 mut', l, null, sub + (d.n_braco < 100 || d.n_controle < 100 ? ' · n < 100 [H]' : ''));
    entra(l, tp[i] - 0.2, { dx: -30, dy: 0 });
    const x0 = xOf(0), x1 = xOf(d.dif_pp);
    const bar = S('rect', { x: Math.min(x0, x1), y: y - 24, width: Math.abs(x1 - x0), height: 48, rx: 8, fill: col }, svg);
    bar.style.transformBox = 'fill-box'; bar.style.transformOrigin = d.dif_pp < 0 ? 'right center' : 'left center';
    A(bar, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], tp[i], 1.0);
    const ci = L(svg, xOf(d.ic_lo_pp), y, xOf(d.ic_hi_pp), y, C.ink, 4); A(ci, [{ opacity: 0 }, { opacity: 1 }], tp[i] + 0.8, 0.4);
    const v = E('div', 'abs t32 b', R, { left: '1660px', top: (y - 22) + 'px' }, `<span class="${i === 3 ? 'hl' : ''}">${sg(d.dif_pp)} p.p.</span>${sig ? ' ✓' : ' n.s.'}`);
    entra(v, tp[i] + 0.6, { dx: 20, dy: 0 });
    if (i === 3) A(v.querySelector('.hl'), [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], tp[i] + 1.1, 0.5);
  });
  T(svg, X0, 330, '← menos saída', { s: 28, f: C.ret, w: 600 }).setAttribute('opacity', 0.9);
  T(svg, X1, 330, 'mais saída →', { s: 28, f: C.risco, w: 600, a: 'end' }).setAttribute('opacity', 0.9);
  const ts = bt('siegel', 0.5), sn1 = sino(svg, 140, 888, 0.62, C.risco, true);
  A(sn1, [{ opacity: 0 }, { opacity: 1 }], ts + 0.2, 0.4);
  H((t) => { const w = Math.sin((t - ts) * 9) * 14 * Math.exp(-Math.max(0, t - ts - 0.3) * 0.8) * (t > ts ? 1 : 0); at(sn1, 'transform', `translate(140,888) scale(0.62) rotate(${w.toFixed(1)})`); });
  const p1 = E('div', 'abs card t28', R, { left: '96px', top: '858px', width: '840px', padding: '10px 22px 10px 92px', borderRadius: '9999px', background: '#FBE5DF', borderColor: '#F3C4B6', whiteSpace: 'nowrap' },
    '“Não perturbe”: a mensagem lembra quem paga e não usa'); entra(p1, ts + 0.2); R.appendChild(svg);
  const bc = RES.campanha.base_toda_cupom;
  const p2 = E('div', 'abs card t28', R, { left: '970px', top: '858px', width: '854px', padding: '10px 22px', borderRadius: '9999px', whiteSpace: 'nowrap' },
    `Na média, cupom <b>${sg(bc.efeito * 100)} p.p.</b>${bc.sig_holm ? '' : ' (n.s.)'}: esconde os dois sinais`);
  entra(p2, bt('media', 0.75));
};

B.prioridade = (c, R, t0, D, bt) => {
  const svg = svgFull(R), de = RES.politica.dano_evitado, pn = de.ponte_n;
  // ilustração: o anual parado no sofá, celular em silêncio
  sofa(svg, 300, 560, 0.85); const p = pessoa(svg, { cam: C.sol, fone: true });
  const sn = sino(svg, 560, 420, 1.0, C.ink, true);
  H((t) => { p.set(285, 560, 0.85, POSE.sitphone()); const a = t - t0; at(sn, 'transform', `translate(560,${(420 + Math.sin(a * 1.6) * 6).toFixed(1)}) scale(1)`); }, t0 - 1, t0 + D + 1);
  const ill = S('g', {}, svg); // aparece com "quieto"
  A(svg, [{ opacity: 0 }, { opacity: 1 }], bt('quieto', 0.05) - 0.3, 0.6);
  // funil 721 → 609 → 549
  const tf = bt('funil', 0.24);
  [[pn.parados_S5_uso_mensal, 'anuais ligados sem treino no app (ago–set)', C.neutro], [pn.parados_todas_origens, 'parados em todas as origens (relógio incluso)', C.ink],
    [pn.fora_do_holdout_deixar_quieto, 'fora do holdout: ficam quietos', C.vitalS]].forEach(([n, txt, col], i) => {
    const y = 600 + i * 76, w = n / pn.parados_S5_uso_mensal * 660;
    const bar = E('div', 'abs', R, { left: '96px', top: (y + 36) + 'px', width: w + 'px', height: '26px', borderRadius: '13px', background: col, transformOrigin: 'left center' });
    A(bar, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], tf + i * 0.6, 0.9);
    const l = E('div', 'abs t28', R, { left: '96px', top: y + 'px', width: '800px' }, `<b>${nf(n)}</b> ${txt}`); entra(l, tf + i * 0.6, { dy: 10 });
  });
  const tr = bt('rs', 0.5), rs = E('div', 'abs', R, { left: '96px', top: '836px', width: '800px' });
  const v = E('div', 'num hl', rs, { fontSize: '76px', lineHeight: '1', display: 'inline-block' }, '');
  contar(v, tr, 1.2, 0, de.dano_evitado_brl / 1000, (x) => `≈ R$ ${nf(x, 1)} mil`);
  E('div', 't28 mut', rs, { marginTop: '6px' }, `dano evitado por ficar quieto, faixa ${nf(de.faixa_brl.baixa / 1000, 1)}–${nf(de.faixa_brl.alta / 1000, 1)} mil (prelim.)`);
  entra(rs, tr - 0.1); A(v, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], tr + 0.9, 0.5);
  // cartões de prioridade
  const cmp = RES.campanha, aa = cmp.anual_ligado_ativo_desafio, cp = cmp.anual_ligado_parado_qualquer, md = cmp.mensal_desafio, mc = cmp.mensal_cupom, tx = RES.texto;
  const cards = [['IMEDIATO', C.vital, C.ink, 'Deixar quieto o anual parado', `fora do push e do e-mail; qualquer mensagem: ${sg(cp.efeito * 100)} p.p.`, bt('quieto', 0.05)],
    ['IMEDIATO', C.vital, C.ink, 'Desafio no anual ativo', `${sg(aa.efeito * 100)} p.p. ${ic(aa.ic_lo * 100, aa.ic_hi * 100)}; nunca cupom`, bt('desafio', 0.66)],
    ['TESTE [H]', C.sol, C.ink, 'Mensal: desafio × cupom opcional', `cupom ${sg(mc.efeito * 100)} p.p. com custo; desafio ${sg(md.efeito * 100)} p.p., n.s. após Holm`, bt('desafio', 0.66) + 0.8],
    ['MONITORAR', '#E4E9E6', C.ink, 'Perdendo o ritmo e posts de lesão', `lesão: ${pct(tx.posts_lesao_sai_90d, 0)} saem em 90 dias, contra ${pct(tx.posts_demais_sai_90d, 0)}`, bt('monitorar', 0.86)]];
  cards.forEach(([tag, bg, fg, tit, desc, tc], i) => { const cd = E('div', 'card', R, { left: '960px', top: (296 + i * 164) + 'px', width: '864px', height: '148px', padding: '16px 26px' });
    E('span', 'pill', cd, { background: bg, color: fg }, tag); E('div', 't32 b', cd, { marginTop: '8px' }, tit); E('div', 't28 mut', cd, null, desc);
    entra(cd, tc, { dx: 90, dy: 0 }); });
};

B.fecho = (c, R, t0, D, bt) => {
  const svg = svgFull(R), tf = bt('fim', 0.68), tq = [bt('q1', 0.13), bt('q2', 0.33), bt('q3', 0.5)];
  const rota = S('path', { d: 'M 130 860 C 420 760, 560 940, 860 840 S 1300 720, 1500 820 S 1700 860, 1790 800', stroke: C.vital, 'stroke-width': 14, fill: 'none', 'stroke-linecap': 'round' }, svg);
  const LEN = rota.getTotalLength();
  S('circle', { cx: 130, cy: 860, r: 16, fill: C.pulso }, svg);
  const anel = S('circle', { cx: 1790, cy: 800, r: 16, fill: 'none', stroke: '#fff', 'stroke-width': 7 }, svg);
  const paradas = [0.22, 0.5, 0.76];
  const marcos = paradas.map((f) => { const pt = rota.getPointAtLength(f * LEN); return S('circle', { cx: pt.x, cy: pt.y, r: 11, fill: C.asf, stroke: C.onAsfM, 'stroke-width': 4 }, svg); });
  const run = pessoa(svg, { cam: C.vital, lim: '#E8EEF0', lim2: '#93A5B4', bone: C.sol });
  const fimRun = tf + 2.4, kf = [[t0, 0.02], [tq[0], paradas[0]], [tq[1], paradas[1]], [tq[2], paradas[2]], [fimRun, 1]];
  const prog = (t) => { for (let i = 0; i < kf.length - 1; i++) { const [ta, fa] = kf[i], [tb, fb] = kf[i + 1]; if (t <= tb) return lerp(fa, fb, tw(t, ta, tb - ta)); } return 1; };
  at(rota, 'pathLength', 1); at(rota, 'stroke-dasharray', '1 1');
  H((t) => { const f = prog(t), pt = rota.getPointAtLength(f * LEN), pt2 = rota.getPointAtLength(Math.min(1, f + 0.01) * LEN);
    at(rota, 'stroke-dashoffset', 1 - f); const moving = Math.abs(prog(t + 0.05) - f) > 0.0004;
    run.set(pt.x, pt.y - 4, 0.62, moving ? POSE.run((t - t0) * 9) : POSE.stand(), pt2.x >= pt.x ? 1 : -1);
    marcos.forEach((m, i) => at(m, 'fill', f >= paradas[i] - 0.005 ? C.vital : C.asf));
    const ch = f >= 0.999; at(anel, 'stroke', ch ? C.vital : '#fff'); at(anel, 'r', ch ? 16 + 6 * Math.max(0, Math.sin((t - fimRun) * 5)) * Math.exp(-(t - fimRun)) : 16); }, t0 - 1, t0 + D + 1);
  const leg = E('div', 'leg', R, null, c.legenda); entra(leg, t0 + 0.05, { dx: -40, dy: 0 });
  const h = E('h1', 'tit', R, { color: '#fff' }); palavras(h, c.titulo, t0 + 0.3, { escuro: true });
  A(h, [{ opacity: 1 }, { opacity: 0 }], tf - 0.3, 0.5);
  c.perguntas.forEach((q, i) => { const cd = E('div', 'card', R, { left: (96 + i * 592) + 'px', top: '300px', width: '552px', height: '300px' });
    E('div', 'num', cd, { width: '60px', height: '60px', borderRadius: '30px', background: C.vital, color: C.ink, fontSize: '38px', lineHeight: '60px', textAlign: 'center', marginBottom: '16px' }, String(i + 1));
    E('div', 't32', cd, { color: '#fff' }, q); vida(cd, tq[i] - 0.2, tf - 0.2, { dy: 40, oy: -50 }); });
  const fr = E('div', 'abs', R, { left: '96px', top: '300px', width: '1728px', textAlign: 'center', font: 'italic 800 70px/1.12 Archivo', color: '#fff', textWrap: 'balance' });
  palavras(fr, c.sub, tf + 0.3, { step: 0.09, hlLast: 2, escuro: true });
  const lk = E('img', 'abs', R, { left: '760px', top: '500px', height: '84px' }); lk.src = AS['lockup-reverse']; entra(lk, tf + 1.2);
  const s10 = E('div', 'abs t32', R, { left: '96px', top: '632px', width: '1728px', textAlign: 'center', color: C.onAsfM }, 'Semana 10: o diagnóstico vira decisão, com o app e o plano de intervenção');
  entra(s10, tf + 1.6);
  autoria(c, R, 708, bt('grupo', 0.85));
};

// ---------- Tecnologia ----------
B.fusos = (c, R, t0, D, bt) => {
  const svg = svgFull(R), q = RES.qualidade, tR = bt('relogios', 0.24), tE = bt('ev44', 0.41), tG = bt('garmin', 0.66);
  q.inventario.forEach((f, i) => { const x = 96 + i * 56, y = 296; const sq = S('rect', { x, y, width: 44, height: 44, rx: 10, fill: C.raised, stroke: C.line, 'stroke-width': 3 }, svg);
    const ti = t0 + 0.5 + i * 0.13; A(sq, [{ fill: C.raised }, { fill: f.bate ? C.vitalSoft : '#FBE5DF' }], ti, 0.3); check(svg, x + 22, y + 22, 0.8, C.vitalS, ti); });
  const ok = q.inventario.filter((f) => f.bate).length;
  const it = E('div', 'abs t30', R, { left: (96 + q.inventario.length * 56 + 20) + 'px', top: '298px' }, `<b>${ok} de ${q.inventario.length}</b> arquivos batem com o dicionário`);
  entra(it, t0 + 0.6, { dx: 30, dy: 0 });
  // dedup app × relógio (revisão do Grupo 12): só possível depois de pôr o Garmin em horário de Brasília
  const dd = q.dedup_atividades;
  if (dd && c.marcas && c.marcas.dedup != null) {
    const tDd = bt('dedup', 0.78);
    A(it, [{ opacity: 1 }, { opacity: 0 }], tDd - 0.3, 0.3);
    const dl = E('div', 'abs t30', R, { left: (96 + q.inventario.length * 56 + 20) + 'px', top: '298px', whiteSpace: 'nowrap' },
      `<span class="hl" style="background-size:100% 82%"><b>${nf(dd.pares)}</b></span> treinos em dobro (app × relógio) removidos`);
    entra(dl, tDd, { dx: 30, dy: 0 });
  }
  const hm = q.hora_media_treino;
  const rel = [
    { x: 420, nome: 'App Store · Google Play', sub: 'UTC com “Z”', sub2: `${nf(q.eventos_30_09_viram_01_10_crus)} eventos voltam a 30/09`, ini: 1 + 10 / 60, fim: 22 + 10 / 60, tf: tE, dev: 'cel' },
    { x: 960, nome: 'Site', sub: 'horário de Brasília', sub2: null, ini: 22 + 10 / 60, fim: 22 + 10 / 60, tf: tE, dev: 'web' },
    { x: 1500, nome: 'Garmin', sub: 'UTC sem “Z”', sub2: `${hora(hm.hora_crua.garmin)} → ${hora(hm.hora_brt.garmin)} (app: ${hora(hm.hora_brt.app)})`, ini: hm.hora_crua.garmin, fim: hm.hora_brt.garmin, tf: tG, dev: 'rel' },
  ];
  rel.forEach((r, i) => {
    const cx = r.x, cy = 610, g = S('g', {}, svg);
    if (r.dev === 'rel') { S('rect', { x: cx - 70, y: cy - 205, width: 140, height: 410, rx: 40, fill: C.ink }, g); }
    const ring = S('circle', { cx, cy, r: 158, fill: C.raised, stroke: r.dev === 'rel' ? C.ink : C.line, 'stroke-width': r.dev === 'rel' ? 22 : 6 }, g);
    for (let k = 0; k < 12; k++) { const a = k * 30 * D2R; L(g, cx + Math.sin(a) * 128, cy - Math.cos(a) * 128, cx + Math.sin(a) * 144, cy - Math.cos(a) * 144, C.muted, k % 3 ? 3 : 6); }
    const hH = L(g, cx, cy, cx, cy - 78, C.ink, 11), hM = L(g, cx, cy, cx, cy - 116, C.ink, 7), hS = L(g, cx, cy + 18, cx, cy - 126, C.pulso, 3);
    S('circle', { cx, cy, r: 10, fill: C.ink }, g);
    if (r.dev === 'cel') { const p = S('g', { transform: `translate(${cx + 120},${cy - 240})` }, g); S('rect', { x: 0, y: 0, width: 56, height: 100, rx: 12, fill: C.ink }, p); S('rect', { x: 6, y: 8, width: 44, height: 82, rx: 7, fill: C.vitalSoft }, p); }
    if (r.dev === 'web') { const p = S('g', { transform: `translate(${cx + 110},${cy - 225})` }, g); S('rect', { x: 0, y: 0, width: 110, height: 78, rx: 10, fill: C.ink }, p); S('rect', { x: 6, y: 20, width: 98, height: 52, rx: 4, fill: C.vitalSoft }, p); [14, 28, 42].forEach((x) => S('circle', { cx: x, cy: 10, r: 4, fill: C.sol }, p)); }
    A(g, [{ opacity: 0, transform: 'translateY(40px)' }, { opacity: 1, transform: 'translateY(0)' }], t0 + 0.8 + i * 0.25, 0.8);
    const ang = (hh) => { const h12 = ((hh % 12) + 12) % 12; return [h12 * 30, (hh % 1) * 360]; };
    H((t) => { const a = t - t0; let hh;
      const fimA = r.fim - r.ini > 12 ? r.fim - 24 : r.ini - r.fim > 12 ? r.fim + 24 : r.fim;  // caminho mais curto
      if (t < tR) hh = r.ini - Math.max(0, tR - t) * 1.6;          // time-lapse até "relógios"
      else hh = lerp(r.ini, fimA, tw(t, r.tf, 1.6));
      const [ah, am] = ang(hh);
      at(hH, 'transform', `rotate(${ah.toFixed(2)},${cx},${cy})`); at(hM, 'transform', `rotate(${am.toFixed(2)},${cx},${cy})`);
      at(hS, 'transform', `rotate(${((a * 120) % 360).toFixed(1)},${cx},${cy})`);
      if (r.dev === 'rel') at(ring, 'stroke', t > tG + 1.6 ? C.vital : C.ink); }, t0 - 1, t0 + D + 1);
    const l = E('div', 'abs', R, { left: (cx - 300) + 'px', top: '830px', width: '600px', textAlign: 'center' });
    E('div', 't32 b', l, null, r.nome); const s1 = E('div', 't28 mono mut', l, null, r.sub); entra(l, t0 + 1.0 + i * 0.25);
    if (r.sub2) { const s2 = E('div', 't28 b', l, { color: i === 0 ? C.risco : C.vitalS, marginTop: '-35px' }, r.sub2);
      A(s1, [{ opacity: 1 }, { opacity: 0 }], r.tf + 0.3, 0.4); A(s2, [{ opacity: 0 }, { opacity: 1 }], r.tf + 0.6, 0.4); }
  });
  // calendário que vira: 01/10 → 30/09
  const cal = E('div', 'card', R, { left: '96px', top: '420px', width: '150px', padding: '0', overflow: 'hidden', textAlign: 'center' });
  E('div', 't28 b', cal, { background: C.pulso, color: '#fff', padding: '4px 0' }, 'corte');
  const dt = E('div', 'num', cal, { fontSize: '50px', padding: '10px 0', position: 'relative', height: '76px' });
  const d1 = E('div', '', dt, { position: 'absolute', left: 0, right: 0 }, '01/10'), d2 = E('div', '', dt, { position: 'absolute', left: 0, right: 0 }, '30/09');
  entra(cal, tE - 0.4, { dy: 20 });
  A(d1, [{ opacity: 1, transform: 'rotateX(0deg)' }, { opacity: 0, transform: 'rotateX(90deg)' }], tE + 0.6, 0.4);
  A(d2, [{ opacity: 0, transform: 'rotateX(-90deg)' }, { opacity: 1, transform: 'rotateX(0deg)' }], tE + 1.0, 0.4);
};

B.formatos = (c, R, t0, D, bt) => {
  const svg = svgFull(R), q = RES.qualidade, tS = bt('sexo', 0.43), tI = bt('internas', 0.55), tB = bt('bate', 0.92);
  const vd = q.valores_distintos, br = (v) => 'R$ ' + nf(v, 2), dot = (v) => v.toFixed(2).replace(/0$/, '');
  const rows = [[br(vd[0]), 'Fem', 'app_store', 0], [vd[1].toFixed(2), 'masculino', 'web_pix', 0], [br(vd[2]), 'F', 'interno', 1],
    [vd[0].toFixed(2), 'Masc', 'google_play', 0], [br(vd[3]), 'feminino', 'web_cartao', 0], [br(vd[1]), 'M', 'interno', 1]];
  const limpo = { Fem: 'F', masculino: 'M', F: 'F', Masc: 'M', feminino: 'F', M: 'M' };
  const valNum = [vd[0], vd[1], vd[2], vd[0], vd[3], vd[1]];
  const TX = 96, TY = 300, CW = [330, 270, 300], RH = 78;
  const tab = E('div', 'abs', R, { left: TX + 'px', top: TY + 'px', width: (CW[0] + CW[1] + CW[2]) + 'px', height: (64 + RH * 6) + 'px' });
  entra(tab, t0 + 0.4);
  const hd = E('div', '', tab, { position: 'absolute', left: 0, top: 0, right: 0, height: '60px', background: C.asf, borderRadius: '14px 14px 0 0', display: 'flex' });
  ['valor', 'sexo', 'canal'].forEach((h, i) => E('div', 't30 b', hd, { width: CW[i] + 'px', padding: '12px 22px', color: '#fff' }, h));
  const scan = E('div', '', tab, { position: 'absolute', left: 0, right: 0, height: RH + 'px', background: 'rgba(0,195,137,.16)', borderTop: `3px solid ${C.vital}` });
  const tScan = t0 + 1.2, step = (tS - tScan - 0.3) / 6;
  const rEls = rows.map((r, i) => {
    const row = E('div', '', tab, { position: 'absolute', left: 0, right: 0, height: RH + 'px', background: C.raised, borderBottom: `2px solid ${C.line}`, display: 'flex', alignItems: 'center', overflow: 'hidden' });
    const cells = r.slice(0, 3).map((v, j) => { const cc = E('div', 'mono', row, { width: CW[j] + 'px', padding: '0 22px', fontSize: '30px', position: 'relative', height: RH + 'px' });
      const a = E('div', '', cc, { position: 'absolute', top: '20px', left: '22px' }, v); return [cc, a]; });
    const ti = tScan + i * step;
    // valor: "R$ 34,90" → 34.9
    const nv = E('div', '', cells[0][0], { position: 'absolute', top: '20px', left: '22px', color: C.vitalS }, dot(valNum[i]));
    A(cells[0][1], [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(-26px)' }], ti + 0.25, 0.35);
    A(nv, [{ opacity: 0, transform: 'translateY(26px)' }, { opacity: 1, transform: 'none' }], ti + 0.4, 0.35);
    if (/R\$/.test(r[0])) A(cells[0][0], [{ background: '#FBE5DF' }, { background: 'rgba(0,0,0,0)' }], ti, 0.6);
    // sexo: 6 grafias → 2
    const ns = E('div', '', cells[1][0], { position: 'absolute', top: '20px', left: '22px', color: C.vitalS }, limpo[r[1]]);
    A(cells[1][1], [{ opacity: 1 }, { opacity: 0 }], tS + 0.2 + i * 0.12, 0.3); A(ns, [{ opacity: 0 }, { opacity: 1 }], tS + 0.4 + i * 0.12, 0.3);
    if (r[3]) A(cells[2][0], [{ color: C.ink, background: 'rgba(0,0,0,0)' }, { color: C.risco, background: '#FBE5DF' }], tI - 0.2, 0.3);
    return row;
  });
  H((t) => { let y = 60; const sp = cl((t - tScan) / (6 * step));
    scan.style.top = (60 + sp * 6 * RH - RH / 2 * 0).toFixed(1) + 'px'; scan.style.opacity = (t > tScan && sp < 1 ? 1 : 0);
    rows.forEach((r, i) => { const k = r[3] ? tw(t, tI + 0.3, 0.9) : 0; const h = RH * (1 - k);
      rEls[i].style.top = y + 'px'; rEls[i].style.height = h.toFixed(1) + 'px'; rEls[i].style.transform = `translateX(${(k * 160).toFixed(1)}px)`; rEls[i].style.opacity = (1 - k).toFixed(2); y += h; }); }, t0 - 1, t0 + D + 1);
  const nota = E('div', 'abs t28', R, { left: TX + 'px', top: '840px', width: '900px' }, `<b>${nf(q.cobrancas_formato_rs)}</b> cobranças em texto viraram número; ${Object.keys(q.sexo_grafias).filter((k) => k !== 'nan').length} grafias de sexo viraram 2`);
  entra(nota, tS + 0.8);
  // direita: a base perde as contas internas
  const bx = E('div', 'card', R, { left: '1090px', top: '300px', width: '734px', height: '560px' }); entra(bx, t0 + 0.6, { dx: 60, dy: 0 });
  E('div', 't30 mut', bx, null, 'assinaturas ativas no retrato');
  const cnt = E('div', 'num hl', bx, { fontSize: '120px', lineHeight: '1.05', display: 'inline-block', marginTop: '6px' }, nf(q.ativas_retrato));
  H((t) => { const k = tw(t, tI + 0.4, 2.0, (p) => p); cnt.textContent = nf(Math.round(lerp(q.ativas_retrato, q.base_ativa, k))); });
  A(cnt, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], tB, 0.5);
  const okc = E('div', 't30 b', bx, { color: C.vitalS, marginTop: '4px' }, `= enunciado (${nf(RES.base.ativos_30_09)})`); entra(okc, tB + 0.2, { dy: 10 });
  const bin = E('div', '', bx, { position: 'absolute', right: '28px', bottom: '28px', width: '230px', height: '150px', border: `3px dashed ${C.risco}`, borderRadius: '16px' });
  E('div', 't28 b', bin, { color: C.risco, textAlign: 'center', marginTop: '-46px' }, 'canal interno');
  const r2 = rng(4);
  for (let j = 0; j < q.ativas_internas; j++) {  // um ponto por conta interna
    const dd = E('div', '', bx, { position: 'absolute', width: '20px', height: '20px', borderRadius: '10px', background: C.pulso });
    const sx = 30 + (j % 15) * 26, sy = 340 + Math.floor(j / 15) * 30, ex = 494 + (j % 10) * 20, ey = 398 + Math.floor(j / 10) * 20 + r2() * 2, tj = tI + 0.3 + j * 0.03;
    H((t) => { const k = tw(t, tj, 0.8); dd.style.left = lerp(sx, ex, k).toFixed(1) + 'px'; dd.style.top = (lerp(sy, ey, k) - Math.sin(k * Math.PI) * 90).toFixed(1) + 'px'; }, t0 - 1, t0 + D + 1);
    A(dd, [{ opacity: 0 }, { opacity: 1 }], t0 + 1.0 + j * 0.01, 0.3);
  }
  const lg = E('div', 'abs t28 mut', bx, { left: '28px', top: '480px', width: '420px' }, `1 ponto = 1 conta interna (${q.ativas_internas})`); entra(lg, t0 + 1.4);
};

B.status = (c, R, t0, D, bt) => {
  const svg = svgFull(R), tRg = bt('regra', 0.34), tRc = bt('recon', 0.5), tC = bt('cad', 0.68), tP = bt('passa', 0.91);
  const X0 = 130, X1 = 1060, NM = 22, xOf = (m) => lerp(X0, X1, m / NM);
  L(svg, X0, 770, X1, 770, C.muted, 3);
  [['jan/25', 0], ['jan/26', 12], ['out/26', 21]].forEach(([s, m]) => { L(svg, xOf(m), 762, xOf(m), 778, C.muted, 3); T(svg, xOf(m), 812, s, { s: 28, f: C.muted, a: 'middle' }); });
  const subs = [[0, 8], [2, 22], [4, 13], [6, 22], [9, 16.5], [11, 22], [14, 19], [17, 22], [19.5, 22]], Dm = 20.97;
  const bars = subs.map(([a, b], i) => { const y = 316 + i * 48; const r = S('rect', { x: xOf(a), y, width: Math.max(2, xOf(b) - xOf(a)), height: 28, rx: 14, fill: C.neutro }, svg);
    r.style.transformBox = 'fill-box'; r.style.transformOrigin = 'left center'; A(r, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], t0 + 0.5 + i * 0.18, 0.8);
    if (b >= 22) { const ar = S('path', { d: `M ${xOf(22) + 4} ${y + 2} l 18 12 l -18 12 Z`, fill: C.neutro }, svg); A(ar, [{ opacity: 0 }, { opacity: 1 }], t0 + 1.2 + i * 0.18, 0.3); }
    return [r, a, b]; });
  const cut = S('g', {}, svg); L(cut, 0, 290, 0, 770, C.ink, 4, { 'stroke-dasharray': '10 8' });
  S('rect', { x: -24, y: 252, width: 48, height: 40, rx: 10, fill: C.ink }, cut); T(cut, 0, 282, 'D', { s: 30, w: 800, f: '#fff', a: 'middle' });
  const Dt = 16.97;  // teste: corte em 31/05/2026, um dos cortes de tests/test_leakage.py
  const hatch = S('rect', { y: 296, height: 470, fill: 'rgba(245,248,246,.85)', stroke: C.risco, 'stroke-dasharray': '8 8', 'stroke-width': 2 }, svg);
  const hl = T(svg, 0, 318, 'apagado', { s: 28, w: 700, f: C.risco, a: 'middle' });
  H((t) => { const k = tw(t, t0 + 2.4, Math.max(1, tRg - t0 - 2.4)), kc = tw(t, tC - 0.2, 1.0);
    const m = lerp(lerp(1, Dm, k), Dt, kc); at(cut, 'transform', `translate(${xOf(m).toFixed(1)},0)`);
    const on = t > tRg; for (const [r, a, b] of bars) at(r, 'fill', on && a < m && m <= b ? C.vital : C.neutro);
    const kh = tw(t, tC + 0.6, 0.6); at(hatch, 'x', xOf(m)); at(hatch, 'width', Math.max(0, X1 + 40 - xOf(m))); at(hatch, 'opacity', kh);
    at(hl, 'x', (xOf(m) + X1 + 40) / 2); at(hl, 'opacity', kh); }, t0 - 1, t0 + D + 1);
  A(cut, [{ opacity: 0 }, { opacity: 1 }], t0 + 2.2, 0.4);
  const fm = E('div', 'abs mono', R, { left: '130px', top: '850px', fontSize: '32px' }, 'ativo em D: início &lt; D ≤ data_fim'); entra(fm, tRg);
  // reconciliação
  const tb = E('div', 'abs', R, { left: '1150px', top: '296px', width: '674px' });
  E('div', 't28 mut', tb, { display: 'grid', gridTemplateColumns: '220px 180px 180px 60px', paddingBottom: '8px', borderBottom: `2px solid ${C.line}` }, '<span>data</span><span>reconstruído</span><span>enunciado</span><span></span>');
  entra(tb, tRc - 0.3);
  RES.base.reconciliacao.forEach((r, i) => { const [y, m, d] = r.data.split('-');
    const row = E('div', 't30', tb, { display: 'grid', gridTemplateColumns: '220px 180px 180px 60px', padding: '10px 0', borderBottom: `2px solid ${C.line}` },
      `<span class="mono">${d}/${m}/${y}</span><span class="b">${nf(r.ativos)}</span><span>${nf(r.enunciado)}</span><span style="color:${C.vitalS}" class="b">${r.bate ? '✓' : '✗'}</span>`);
    entra(row, tRc + i * 0.35, { dx: 30, dy: 0 }); });
  // cadeado do leakage
  const lk = S('g', {}, svg), LX = 1290, LY = 810;
  const arco = S('path', { d: `M ${LX - 46} ${LY - 40} L ${LX - 46} ${LY - 92} A 46 46 0 0 1 ${LX + 46} ${LY - 92} L ${LX + 46} ${LY - 40}`, stroke: C.muted, 'stroke-width': 18, fill: 'none', 'stroke-linecap': 'round' }, lk);
  const corpo = S('rect', { x: LX - 80, y: LY - 50, width: 160, height: 130, rx: 22, fill: C.ink }, lk);
  S('circle', { cx: LX, cy: LY + 5, r: 13, fill: '#fff' }, lk); L(lk, LX, LY + 10, LX, LY + 40, '#fff', 9);
  A(lk, [{ opacity: 0 }, { opacity: 1 }], tC - 0.4, 0.5);
  H((t) => { const k = tw(t, tP, 0.5, eo); at(arco, 'transform', `translate(0,${(lerp(-42, 0, k)).toFixed(1)})`); at(arco, 'stroke', k >= 1 ? C.vital : C.muted); at(corpo, 'fill', k >= 1 ? C.vitalS : C.ink); }, t0 - 1, t0 + D + 1);
  const lt = E('div', 'abs', R, { left: '1410px', top: '740px', width: '420px' });
  E('div', 't28 mono', lt, null, 'tests/test_leakage.py'); const st = E('div', 't30 b', lt, { color: C.vitalS }, 'resultado idêntico: passou');
  entra(lt, tC); A(st, [{ opacity: 0 }, { opacity: 1 }], tP + 0.3, 0.4);
};

B.churn_tec = (c, R, t0, D, bt) => {
  const svg = svgFull(R), ch = RES.churn, tPl = bt('plano', 0.18), tCa = bt('canal', 0.53), tDe = bt('decomp', 0.66);
  const X0 = 450, X1 = 1060, xOf = (v) => lerp(X0, X1, v / 0.12);
  for (const v of [0, 0.04, 0.08, 0.12]) { L(svg, xOf(v), 330, xOf(v), 800, C.line, 2); T(svg, xOf(v), 840, pct(v, 0), { s: 28, f: C.muted, a: 'middle' }); }
  const rows = [['Mensal', ch.media_por_plano.mensal_2025, ch.media_por_plano.mensal_2026, tPl, 370], ['Anual', ch.media_por_plano.anual_2025, ch.media_por_plano.anual_2026, tPl + 0.5, 440],
    ['App Store', ch.media_por_canal.app_store_2025, ch.media_por_canal.app_store_2026, tCa, 560], ['Google Play', ch.media_por_canal.google_play_2025, ch.media_por_canal.google_play_2026, tCa + 0.3, 630],
    ['Site · cartão', ch.media_por_canal.web_cartao_2025, ch.media_por_canal.web_cartao_2026, tCa + 0.6, 700], ['Site · Pix', ch.media_por_canal.web_pix_2025, ch.media_por_canal.web_pix_2026, tCa + 0.9, 770]];
  const g1 = E('div', 'abs t28 mut', R, { left: '96px', top: '310px' }, 'por plano'); entra(g1, tPl - 0.3);
  const g2 = E('div', 'abs t28 mut', R, { left: '96px', top: '500px' }, 'por canal de cobrança'); entra(g2, tCa - 0.3);
  rows.forEach(([nome, a, b, tt, y]) => {
    const l = T(svg, 96, y + 10, nome, { s: 30, w: 700 }); A(l, [{ opacity: 0 }, { opacity: 1 }], tt - 0.2, 0.4);
    const ln = L(svg, xOf(a), y, xOf(b), y, C.vital, 9); tracar(ln, tt + 0.2, 0.8);
    const p = S('circle', { cx: xOf(a), cy: y, r: 11, fill: C.pulso }, svg); A(p, [{ opacity: 0 }, { opacity: 1 }], tt, 0.3);
    const an = S('circle', { cx: xOf(b), cy: y, r: 11, fill: '#fff', stroke: C.ink, 'stroke-width': 5 }, svg); A(an, [{ opacity: 0 }, { opacity: 1 }], tt + 0.9, 0.3);
    const va = T(svg, xOf(a) - 22, y + 10, pct(a), { s: 28, f: C.muted, a: 'end' }); A(va, [{ opacity: 0 }, { opacity: 1 }], tt + 0.2, 0.3);
    const vb = T(svg, xOf(b) + 22, y + 10, pct(b), { s: 28, w: 700 }); A(vb, [{ opacity: 0 }, { opacity: 1 }], tt + 1.0, 0.3);
  });
  const lg = E('div', 'abs t28 mut', R, { left: '96px', top: '880px' }, `<span style="color:${C.pulso}">●</span> 2025 &nbsp;→&nbsp; <span style="color:${C.ink}">○</span> jan–set/2026`); entra(lg, tPl + 1);
  // cascata da decomposição
  const dp = ch.decomposicao_plano_pp, B0 = 780, SC = 400 / 0.012;
  const hd = E('div', 'abs t28 mut', R, { left: '1200px', top: '310px' }, 'de onde vem a alta (p.p.)'); entra(hd, tDe - 0.3);
  const passos = [['dentro do mensal', 0, dp.dentro_mensal, C.risco], ['dentro do anual', dp.dentro_mensal, dp.dentro_mensal + dp.dentro_anual, '#E0876A'],
    ['mix de planos', dp.dentro_mensal + dp.dentro_anual, dp.total, C.ret], ['total', 0, dp.total, C.ink]];
  passos.forEach(([nome, a, b, col], i) => { const x = 1210 + i * 152, lo = Math.min(a, b), hi = Math.max(a, b), tt = tDe + i * 0.5;
    const r = S('rect', { x, y: B0 - hi * SC, width: 112, height: (hi - lo) * SC, rx: 8, fill: col }, svg);
    r.style.transformBox = 'fill-box'; r.style.transformOrigin = b >= a ? 'center bottom' : 'center top';
    A(r, [{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }], tt, 0.7);
    const v = T(svg, x + 56, B0 - hi * SC - 14, sg((b - a) * 100, 2), { s: 30, w: 700, a: 'middle' }); A(v, [{ opacity: 0 }, { opacity: 1 }], tt + 0.5, 0.3);
    const l = E('div', 'abs t28', R, { left: (x - 20) + 'px', top: (B0 + 12) + 'px', width: '152px', textAlign: 'center', lineHeight: '1.15' }, nome); entra(l, tt, { dy: 10 });
    if (i === 0) { const hlb = S('rect', { x: x - 10, y: B0 - hi * SC - 50, width: 132, height: 48, rx: 6, fill: C.sol }, svg); svg.insertBefore(hlb, v); A(hlb, [{ opacity: 0 }, { opacity: 1 }], tt + 1.4, 0.4); }
  });
  const bl = L(svg, 1196, B0, 1824, B0, C.ink, 3); tracar(bl, tDe - 0.4, 0.6);
};

B.clusters = (c, R, t0, D, bt) => {
  const svg = svgFull(R), cl5 = RES.clusters, tK = bt('k', 0.3), tE = bt('est', 0.37), tF = bt('fusao', 0.67), tA = bt('arvore', 0.79);
  const mapa = cl5.mapa_cluster_persona, sub = cl5.v2.subgrupos_rotina_firme;
  // tamanhos dos 5 grupos em 31/07
  const kRot = Object.keys(mapa).filter((k) => mapa[k] === 0).map(Number);
  const tam = {}; Object.keys(mapa).forEach((k) => { const p = mapa[k]; tam[k] = p === 0 ? sub[kRot.indexOf(+k)].n_0731 : PERS[p].n_0731; });
  const totN = Object.values(tam).reduce((a, b) => a + b, 0), NP = 200;
  const cent5 = { 0: [760, 430], 1: [380, 540], 2: [800, 720], 3: [480, 780], 4: [260, 450] };
  const merged = [[440, 640]];
  const cor5 = { 0: PCOL[1], 1: PCOL[0], 2: PCOL[2], 3: C.muted, 4: PCOL[3] };
  const r = rng(21), pts = [];
  Object.keys(tam).forEach((k) => { const n = Math.max(8, Math.round(tam[k] / totN * NP)); for (let j = 0; j < n; j++) {
    const el = S('path', { d: glyph(0, 6), fill: C.neutro, opacity: 0 }, svg);
    pts.push({ el, k: +k, p: mapa[k], x0: 548 + gauss(r) * 190, y0: 630 + gauss(r) * 130, dx: gauss(r), dy: gauss(r), app: t0 + 0.3 + r() * 1.2 }); } });
  const sc = (k) => Math.sqrt(tam[k] / totN) * 120 + 18;
  const cIni = Object.keys(tam).map(() => [300 + r() * 500, 400 + r() * 400]);
  const cents = Object.keys(tam).map(() => S('circle', { r: 24, fill: 'none', stroke: C.ink, 'stroke-width': 5, opacity: 0 }, svg));
  H((t) => {
    const it = [tw(t, t0 + 2.0, 1.0), tw(t, t0 + 3.2, 1.0), tw(t, t0 + 4.4, 1.0)], kM = it[0] * 0.45 + it[1] * 0.35 + it[2] * 0.2, kF = tw(t, tF, 1.3);
    for (const q of pts) {
      let [cx, cy] = cent5[q.k]; if (q.p === 0) { cx = lerp(cx, merged[0][0], kF); cy = lerp(cy, merged[0][1], kF); }
      const s = q.p === 0 ? lerp(sc(q.k), Math.sqrt((tam[kRot[0]] + tam[kRot[1]]) / totN) * 120 + 18, kF) : sc(q.k);
      const x = lerp(q.x0, cx + q.dx * s * 0.5, kM), y = lerp(q.y0, cy + q.dy * s * 0.4, kM);
      at(q.el, 'transform', `translate(${x.toFixed(1)},${y.toFixed(1)})`); at(q.el, 'opacity', tw(t, q.app, 0.4).toFixed(2));
      const col = kM > 0.35 ? (q.p === 0 && kF > 0.5 ? PCOL[0] : cor5[q.k]) : C.neutro; at(q.el, 'fill', col);
      at(q.el, 'd', glyph(kM > 0.35 ? q.p : 0, 6));
    }
    Object.keys(tam).forEach((k, i) => { const kk = tw(t, t0 + 1.8, 3.4); let [ex, ey] = cent5[k]; if (mapa[k] === 0) { ex = lerp(ex, merged[0][0], kF); ey = lerp(ey, merged[0][1], kF); }
      at(cents[i], 'cx', lerp(cIni[i][0], ex, kk).toFixed(1)); at(cents[i], 'cy', lerp(cIni[i][1], ey, kk).toFixed(1));
      at(cents[i], 'opacity', (tw(t, t0 + 1.7, 0.4) * (mapa[k] === 0 && +k === kRot[1] ? 1 - kF : 1)).toFixed(2)); });
  }, t0 - 1, t0 + D + 1);
  const kc = E('div', 'abs t28 mut', R, { left: '96px', top: '300px' }, 'k-means: centróides (anéis) e pontos'); entra(kc, t0 + 1.6);
  const nomes = [[0, merged[0]], [1, cent5[0]], [2, cent5[2]], [3, cent5[4]]];
  nomes.forEach(([p, [x, y]]) => { const l = E('div', 'abs t28 b', R, { left: (x - 140) + 'px', top: (y + (p === 0 ? 120 : 60)) + 'px', width: '280px', textAlign: 'center', color: PCOL[p] }, `${GL[p]} ${PERS[p].nome}`); entra(l, tF + 1.2 + p * 0.15, { dy: 10 }); });
  // cotovelo + silhueta por k (revisão do Grupo 12): barras = silhueta; linha = inércia (cotovelo)
  const cv = cl5.cotovelo, est = cl5.v2.estabilidade.por_k, ks = cv ? cv.k : cl5.k_testados, BY = cv ? 620 : 600, SCs = (cv ? 180 : 230) / 0.35;
  const sil = (k) => (cv ? cv.silhueta[k] : cl5.silhuetas[k]), PX = cv ? 100 : 115, BW = cv ? 72 : 80;
  const hd = E('div', 'abs t28 mut', R, { left: '1110px', top: '290px' }, cv ? 'silhueta (barras) e inércia (linha) por k' : 'silhueta por k'); entra(hd, tK - 0.3);
  ks.forEach((k, i) => { const x = 1130 + i * PX, sv = sil(k), tt = tK + i * 0.12, chosen = k === cl5.k_escolhido, poucos = k < 4;
    const ok = est[k] ? est[k].estavel : true;
    const bar = S('rect', { x, y: BY - sv * SCs, width: BW, height: sv * SCs, rx: 8, fill: C.muted }, svg); bar.style.transformBox = 'fill-box'; bar.style.transformOrigin = 'center bottom';
    A(bar, [{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }], tt, 0.6);
    A(bar, [{ fill: C.muted }, { fill: chosen ? C.sol : poucos ? '#E6EBE8' : ok ? '#B8C3BD' : '#E6EBE8' }], tE, 0.5);
    T(svg, x + BW / 2, BY + 36, 'k=' + k, { s: 28, f: C.muted, a: 'middle' });
    const v = T(svg, x + BW / 2, BY - sv * SCs - 12, nf(sv, 2), { s: 28, w: chosen ? 800 : 400, a: 'middle' }); A(v, [{ opacity: 0 }, { opacity: 1 }], tt + 0.4, 0.3);
    if (!ok && !poucos) { const x1 = L(svg, x + 6, BY - sv * SCs + 6, x + BW - 6, BY - 6, C.risco, 5); A(x1, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3);
      if (!cv) { const lt = T(svg, x + BW / 2, BY + 80, 'instável', { s: 28, f: C.risco, w: 700, a: 'middle' }); A(lt, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3); } }
    if (chosen) { const lt = T(svg, x + BW / 2, BY + 80, 'escolhido', { s: 28, f: C.vitalS, w: 700, a: 'middle' }); A(lt, [{ opacity: 0 }, { opacity: 1 }], tE + 0.4, 0.3); }
  });
  if (cv) {
    // k < 4 não chega às quatro personas: chave sob k=2 e k=3
    const x2 = 1130 + PX + BW; const br = L(svg, 1130, BY + 52, x2, BY + 52, C.muted, 4); A(br, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3);
    const lb = T(svg, (1130 + x2) / 2, BY + 84, '< 4 grupos', { s: 28, f: C.muted, w: 700, a: 'middle' }); A(lb, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3);
    // instáveis (k ≥ 4): um rótulo só, com chave
    const inst = ks.map((k, i) => [k, i]).filter(([k]) => k >= 4 && est[k] && !est[k].estavel);
    if (inst.length) { const xa = 1130 + inst[0][1] * PX, xb = 1130 + inst[inst.length - 1][1] * PX + BW;
      const bi = L(svg, xa, BY + 52, xb, BY + 52, C.risco, 4); A(bi, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3);
      const li = T(svg, (xa + xb) / 2, BY + 84, 'instáveis', { s: 28, f: C.risco, w: 700, a: 'middle' }); A(li, [{ opacity: 0 }, { opacity: 1 }], tE + 0.3, 0.3); }
    // inércia normalizada no mesmo quadro (topo = k=2), traçada como uma rota
    const ins = ks.map((k) => cv.inercia[k]), iMax = Math.max(...ins), iMin = Math.min(...ins);
    const yI = (v) => 342 + ((iMax - v) / (iMax - iMin)) * 80;
    const d = ks.map((k, i) => `${i ? 'L' : 'M'} ${(1130 + i * PX + BW / 2).toFixed(1)} ${yI(cv.inercia[k]).toFixed(1)}`).join(' ');
    const ln = S('path', { d, stroke: C.valor, 'stroke-width': 6, fill: 'none', 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, svg);
    tracar(ln, tK + 0.2, 1.2);
    ks.forEach((k, i) => { const dt = S('circle', { cx: 1130 + i * PX + BW / 2, cy: yI(cv.inercia[k]), r: 8, fill: C.valor }, svg); A(dt, [{ opacity: 0 }, { opacity: 1 }], tK + 0.2 + i * 0.17, 0.2); });
  }
  // árvore que cresce
  const nd = [[1560, 720], [1400, 810], [1720, 810], [1330, 900], [1470, 900], [1650, 900], [1790, 900]], ed = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]];
  ed.forEach(([a, b], i) => { const ln = L(svg, nd[a][0], nd[a][1], nd[b][0], nd[b][1], C.ink, 5); tracar(ln, tA + 0.1 + (i < 2 ? 0 : 0.5), 0.5); });
  const folhas = [3, 2, 1, 0];
  nd.forEach(([x, y], i) => { const n = i < 3 ? S('circle', { cx: x, cy: y, r: 16, fill: C.ink }, svg) : S('path', { d: glyph(folhas[i - 3], 14), transform: `translate(${x},${y})`, fill: PCOL[folhas[i - 3]] }, svg);
    A(n, [{ opacity: 0 }, { opacity: 1 }], tA + (i === 0 ? 0 : i < 3 ? 0.4 : 0.9), 0.3); });
  const av = cl5.v2.arvore_validacao;
  const ta = E('div', 'abs', R, { left: '1100px', top: (cv ? 740 : 700) + 'px', width: '240px' });
  E('div', 't28 b', ta, null, `árvore de ${cl5.arvore.max_depth} níveis`); E('div', 't28', ta, null, `holdout: <b>${pct(av.acuracia_holdout_30, 0)}</b>`); E('div', 't28', ta, null, `CV-5: <b>${pct(av.cv5_media, 0)}</b>`);
  entra(ta, tA + 0.6, { dx: -20, dy: 0 });
};

B.campanha_tec = (c, R, t0, D, bt) => {
  const svg = svgFull(R), cp = RES.campanha, tSr = bt('srm', 0.2), tFo = bt('forest', 0.38), tHo = bt('holm', 0.57), tPa = bt('parado', 0.88);
  const g = cp.n_por_grupo, nomes = { controle: 'controle', desafio: 'desafio', cupom: 'cupom', conteudo: 'conteúdo' };
  const hd = E('div', 'abs t28 mut', R, { left: '96px', top: '300px' }, `${nf(cp.n_sorteados)} sorteados em 10/08`); entra(hd, t0 + 0.4);
  Object.keys(g).forEach((k, i) => { const y = 352 + i * 70, w = g[k] / 3600 * 230;
    const l = E('div', 'abs t28', R, { left: '96px', top: y + 'px' }, nomes[k]); entra(l, t0 + 0.6 + i * 0.15, { dx: -20, dy: 0 });
    const b = E('div', 'abs', R, { left: '250px', top: (y + 4) + 'px', width: w + 'px', height: '32px', borderRadius: '8px', background: k === 'controle' ? C.neutro : C.valor, transformOrigin: 'left center' });
    A(b, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], t0 + 0.7 + i * 0.15, 0.8);
    const v = E('div', 'abs t28 b', R, { left: (262 + w) + 'px', top: y + 'px' }, nf(g[k])); entra(v, t0 + 1.2 + i * 0.15, { dy: 0 }); });
  const srm = E('div', 'abs card t30', R, { left: '96px', top: '650px', padding: '12px 22px', background: C.vitalSoft, borderColor: '#A8E6CE', whiteSpace: 'nowrap' }, `SRM: p = <b>${nf(cp.srm_p, 2)}</b> · equilibrado`);
  entra(srm, tSr);
  const ho = E('div', 'abs card t30', R, { left: '96px', top: '740px', padding: '12px 22px', whiteSpace: 'nowrap' }, `Holm: <b>${cp.n_testes_holm}</b> testes de uma vez`); entra(ho, tHo - 0.2);
  // forest plot, IC por IC
  const linhas = [['Mensal · cupom', 'mensal_cupom'], ['Mensal · desafio', 'mensal_desafio'], ['Mensal · conteúdo', 'mensal_conteudo'],
    ['Anual ativo · desafio', 'anual_ligado_ativo_desafio'], ['Anual ativo · cupom', 'anual_ligado_ativo_cupom'], ['Anual ativo · conteúdo', 'anual_ligado_ativo_conteudo'],
    ['Anual parado · desafio', 'anual_ligado_parado_desafio'], ['Anual parado · cupom', 'anual_ligado_parado_cupom'], ['Anual parado · conteúdo', 'anual_ligado_parado_conteudo']];
  const X0 = 1010, X1 = 1590, lo = -10, hi = 30, xOf = (v) => lerp(X0, X1, (v - lo) / (hi - lo)), yOf = (i) => 336 + i * 58 + Math.floor(i / 3) * 14;
  const band = S('rect', { x: 640, y: yOf(6) - 28, width: 1184, height: yOf(8) - yOf(6) + 56, rx: 12, fill: C.sol, opacity: 0 }, svg);
  A(band, [{ opacity: 0 }, { opacity: 0.35 }], tPa, 0.5);
  for (const v of [-10, 0, 10, 20, 30]) { L(svg, xOf(v), 310, xOf(v), yOf(8) + 30, v === 0 ? C.ink : C.line, v === 0 ? 3 : 2); T(svg, xOf(v), yOf(8) + 66, (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v), { s: 28, f: C.muted, a: 'middle' }); }
  const lp = lupa(svg, 38, C.ink); at(lp, 'opacity', 0);
  const rowsEl = linhas.map(([nome, k], i) => {
    const d = cp[k], y = yOf(i), tt = tFo + i * Math.min(0.42, (tHo - tFo - 0.6) / 9);
    const ef = d.efeito * 100, lo_ = d.ic_lo * 100, hi_ = d.ic_hi * 100, cru = d.p < 0.05, sig = d.sig_holm;
    const colS = ef < 0 ? C.ret : C.risco;
    const l = T(svg, 640, y + 10, nome, { s: 28 }); A(l, [{ opacity: 0 }, { opacity: 1 }], tt, 0.3);
    const ci = L(svg, xOf(ef), y, xOf(ef), y, cru ? colS : C.neutro, 5); A(ci, [{ opacity: 0 }, { opacity: 1 }], tt, 0.2);
    H((t) => { const k2 = tw(t, tt + 0.15, 0.6); at(ci, 'x1', lerp(xOf(ef), xOf(lo_), k2).toFixed(1)); at(ci, 'x2', lerp(xOf(ef), xOf(hi_), k2).toFixed(1)); });
    const pt = S('circle', { cx: xOf(ef), cy: y, r: 11, fill: cru ? colS : '#fff', stroke: cru ? colS : C.neutro, 'stroke-width': 4 }, svg);
    A(pt, [{ opacity: 0 }, { opacity: 1 }], tt, 0.25);
    const v = E('div', 'abs t28 b', R, { left: '1610px', top: (y - 19) + 'px', width: '214px' }, `${sg(ef)} p.p.`); entra(v, tt + 0.3, { dx: 16, dy: 0 });
    return { d, y, ci, pt, v, cru, sig, colS };
  });
  // Holm passa a lupa e apaga as falsas descobertas
  const tL0 = tHo + 0.2, tL1 = Math.min(tPa - 0.4, tHo + 3.0);
  H((t) => { const k = tw(t, tL0, tL1 - tL0, (p) => p), y = lerp(yOf(0) - 10, yOf(8) + 10, k);
    at(lp, 'transform', `translate(${(xOf(5) + 30 * Math.sin(t * 3)).toFixed(1)},${y.toFixed(1)})`); at(lp, 'opacity', t > tL0 && t < tL1 + 0.3 ? 1 : 0);
    for (const r of rowsEl) { const passed = t > tL0 && y > r.y; if (r.cru && !r.sig) {
        at(r.pt, 'fill', passed ? '#fff' : r.colS); at(r.pt, 'stroke', passed ? C.neutro : r.colS); at(r.ci, 'stroke', passed ? C.neutro : r.colS);
        r.v.innerHTML = `${sg(r.d.efeito * 100)} p.p.` + (passed ? ` <span style="color:${C.risco}">n.s.*</span>` : ''); }
      else if (r.sig) r.v.innerHTML = `${sg(r.d.efeito * 100)} p.p.` + (passed ? ` <span style="color:${C.vitalS}">✓</span>` : '');
      else r.v.innerHTML = `${sg(r.d.efeito * 100)} p.p.` + (passed ? ' <span style="color:#8A939C">n.s.</span>' : ''); } }, t0 - 1, t0 + D + 1);
  const z = E('div', 'abs t28 b', R, { left: '96px', top: '840px', width: '480px' }, `anual parado, qualquer mensagem: z = ${nf(cp.anual_ligado_parado_qualquer.z, 1)}`);
  entra(z, tPa + 0.2);
};

B.texto = (c, R, t0, D, bt) => {
  const svg = svgFull(R), tx = RES.texto, ex = RES.extracao, tLe = bt('lesao', 0.1), tIn = bt('intencao', 0.31), tPi = bt('piloto', 0.55), tCu = bt('custo', 0.7);
  // feed rolando, com o regex marcando os sinais
  const feed = E('div', 'abs', R, { left: '96px', top: '296px', width: '800px', height: '330px', overflow: 'hidden', borderRadius: '20px', background: '#EDF2EF' });
  const trilho = E('div', '', feed, { position: 'absolute', left: '18px', right: '18px', top: 0 });
  const tags = [null, 'lesão', null, 'intenção de sair', null, 'lesão', null, null, 'lesão', null];
  const cards = tags.map((tg, i) => { const cd = E('div', 'card', trilho, { position: 'absolute', left: 0, right: 0, top: (i * 118) + 'px', height: '104px', padding: '18px 20px', display: 'flex', gap: '18px', alignItems: 'center' });
    E('div', '', cd, { width: '60px', height: '60px', borderRadius: '30px', background: [C.vital, C.sol, PCOL[1], C.pulso, PCOL[2]][i % 5], flex: '0 0 auto' });
    const lines = E('div', '', cd, { flex: '1' }); E('div', '', lines, { height: '14px', borderRadius: '7px', background: C.line, width: (60 + (i * 37) % 35) + '%', marginBottom: '12px' });
    E('div', '', lines, { height: '14px', borderRadius: '7px', background: C.line, width: (40 + (i * 53) % 40) + '%' });
    let pill = null; if (tg) pill = E('span', 'pill', cd, { background: tg === 'lesão' ? '#FBE5DF' : '#E4E9E6', color: tg === 'lesão' ? C.risco : C.muted, flex: '0 0 auto' }, tg);
    return [cd, pill]; });
  H((t) => { const a = t - t0, off = (a * 46) % (118 * 5); trilho.style.transform = `translateY(${(-off).toFixed(1)}px)`;
    cards.forEach(([cd, pill], i) => { if (!pill) return; const y = i * 118 - off; pill.style.opacity = (y < 210 && y > -60 && a > 0.8) ? 1 : 0.0; }); }, t0 - 1, t0 + D + 1);
  entra(feed, t0 + 0.3);
  const bar = (y, txt, v, col, tt) => { const l = E('div', 'abs t28', R, { left: '96px', top: y + 'px', width: '800px' }, txt); entra(l, tt, { dy: 10 });
    const b = E('div', 'abs', R, { left: '96px', top: (y + 38) + 'px', width: (v * 1200) + 'px', height: '26px', borderRadius: '13px', background: col, transformOrigin: 'left center' });
    A(b, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], tt + 0.1, 0.9); };
  bar(652, `<b>${pct(tx.posts_lesao_sai_90d, 0)}</b> dos autores de posts de lesão saem em 90 dias`, tx.posts_lesao_sai_90d, C.risco, tLe);
  bar(732, `<b>${pct(tx.posts_demais_sai_90d, 0)}</b> dos demais autores`, tx.posts_demais_sai_90d, C.neutro, tLe + 0.6);
  const li = E('div', 'abs t28', R, { left: '96px', top: '812px', width: '800px' }, `<b>${pct(tx.posts_intencao_depois_desligar_pct, 0)}</b> dos posts de intenção de sair vêm depois de desligar`);
  entra(li, tIn, { dy: 10 });
  const st = E('div', 'abs', R, { left: '96px', top: '850px', width: '800px', height: '26px', borderRadius: '13px', overflow: 'hidden', background: C.vital, display: 'flex' });
  const dep = E('div', '', st, { width: (tx.posts_intencao_depois_desligar_pct * 100) + '%', background: C.neutro, transformOrigin: 'left center' });
  entra(st, tIn + 0.1, { dy: 0 }); A(dep, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], tIn + 0.3, 1.0);
  // piloto: de 63.929 respostas, 50 sorteadas para rotular
  const hd = E('div', 'abs t30 b', R, { left: '1000px', top: '296px' }, 'Piloto de extração do onboarding'); entra(hd, tPi - 1.0);
  const sub = E('div', 'abs t28 mut', R, { left: '1000px', top: '340px' }, `${nf(ex.cobertura_regex_base.respostas)} respostas · amostra estratificada`); entra(sub, tPi - 0.8);
  const r = rng(8), est = ex.amostra_estratos, nEv = est.regex_evento, nTot = ex.amostra_n;
  for (let j = 0; j < 140; j++) { const d = S('circle', { r: 5, fill: C.neutro, opacity: 0 }, svg); const bx = 1020 + r() * 800, by = 400 + r() * 200, ph = r() * 6;
    H((t) => { const a = t - t0; at(d, 'cx', (bx + Math.sin(a * 0.7 + ph) * 12).toFixed(1)); at(d, 'cy', (by + Math.cos(a * 0.5 + ph) * 10).toFixed(1));
      at(d, 'opacity', (0.35 * tw(t, tPi - 1.0, 0.6) * (1 - 0.6 * tw(t, tPi + 0.5, 1))).toFixed(2)); }, t0 - 1, t0 + D + 1); }
  for (let j = 0; j < nTot; j++) { const ev = j < nEv, d = S('circle', { r: 15, fill: ev ? C.vital : C.ink }, svg);
    const sx = 1020 + r() * 800, sy = 400 + r() * 200, ex2 = 1030 + (j % 10) * 46, ey = 420 + Math.floor(j / 10) * 40, tj = tPi + j * 0.04;
    H((t) => { const k = tw(t, tj, 0.9); at(d, 'cx', lerp(sx, ex2, k).toFixed(1)); at(d, 'cy', lerp(sy, ey, k).toFixed(1)); at(d, 'opacity', tw(t, tj - 0.2, 0.3).toFixed(2)); }, t0 - 1, t0 + D + 1); }
  const lg = E('div', 'abs t28', R, { left: '1500px', top: '420px', width: '330px' }, `<span style="color:${C.vitalS}" class="b">● ${nEv}</span> com evento (regex)<br><span class="b">● ${nTot - nEv}</span> sem evento`);
  entra(lg, tPi + 1.0, { dx: 20, dy: 0 });
  const cu = E('div', 'abs', R, { left: '1000px', top: '660px', width: '824px' });
  const v = E('div', 'num hl', cu, { fontSize: '96px', lineHeight: '1', display: 'inline-block' }, '');
  contar(v, tCu, 1.2, 0, ex.custo.base_inteira_batch.usd, (x) => 'US$ ' + nf(x, 2));
  E('div', 't28', cu, { marginTop: '8px' }, `extrair a base inteira (${nf(ex.custo.base_inteira_batch.n_textos)} textos), em lote · ativas: US$ ${nf(ex.custo.ativas_14753_batch.usd, 2)}`);
  E('div', 't28 mut', cu, null, 'estimativa; rótulos manuais e comparação: Semana 10');
  entra(cu, tCu - 0.1); A(v, [{ backgroundSize: '0% 82%' }, { backgroundSize: '100% 82%' }], tCu + 1.0, 0.5);
};

B.repro = (c, R, t0, D, bt) => {
  const svg = svgFull(R), tN = bt('nb', 0.1), tDc = bt('docs', 0.3), tCi = bt('ci', 0.52), tF = bt('fim', 0.68);
  const cena = S('g', {}, svg);
  const rota = S('path', { d: 'M 150 560 C 300 520, 420 600, 560 560 S 800 520, 900 560 S 1120 600, 1240 560 C 1360 520, 1440 420, 1600 400 M 1240 560 L 1600 560 M 1240 560 C 1360 600, 1440 700, 1600 720', stroke: C.vital, 'stroke-width': 12, fill: 'none', 'stroke-linecap': 'round' }, cena);
  tracar(rota, tN - 0.3, tDc - tN + 1.0, (p) => p);
  S('circle', { cx: 150, cy: 560, r: 16, fill: C.pulso }, cena);
  const nos = [[230, 560, 'dados brutos', `${RES.qualidade.inventario.length} arquivos`, tN - 0.2, false], [560, 560, 'src/vitaliza', 'regras de limpeza', tN + 0.3, false],
    [900, 560, 'notebooks', '01 a 07', tN + 0.8, false], [1240, 560, 'results.json', 'fonte única', tN + 1.4, true],
    [1640, 400, 'report', '', tDc, false], [1640, 560, 'mini deck', '', tDc + 0.3, false], [1640, 720, 'este vídeo', '', tDc + 0.6, false]];
  const boxes = nos.map(([x, y, a, b, tt, sol]) => { const w = sol ? 280 : 250, h = b ? 112 : 76;
    const bx = E('div', 'card', R, { left: (x - w / 2) + 'px', top: (y - h / 2) + 'px', width: w + 'px', height: h + 'px', padding: '12px 18px', textAlign: 'center', background: sol ? C.sol : C.asfR, borderColor: sol ? C.sol : C.asfL });
    E('div', 't30 b' + (sol ? ' mono' : ''), bx, { color: sol ? C.ink : '#fff' }, a); if (b) E('div', 't28', bx, { color: sol ? C.ink : C.onAsfM }, b);
    A(bx, [{ opacity: 0, transform: 'scale(.7)' }, { opacity: 1, transform: 'scale(1.06)', offset: 0.7 }, { opacity: 1, transform: 'scale(1)' }], tt, 0.6); return bx; });
  // pacotes de dados correndo pela rota
  const LEN = 1100;
  for (let j = 0; j < 14; j++) { const d = S('circle', { r: 7, fill: '#fff' }, cena); const seg = j % 3;
    H((t) => { const a = t - tDc; if (a < 0) { at(d, 'opacity', 0); return; } const f = ((a * 0.22 + j / 14) % 1);
      const x = lerp(150, 1600, f); let y = 560 + Math.sin(f * 14) * 14; if (x > 1240) { const k = (x - 1240) / 360; y = lerp(560, [400, 560, 720][seg], eio(k)); }
      at(d, 'cx', x.toFixed(1)); at(d, 'cy', y.toFixed(1)); at(d, 'opacity', 0.9); }, t0 - 1, t0 + D + 1); }
  // CI
  const ci = E('div', 'abs card', R, { left: '600px', top: '800px', width: '720px', padding: '16px 24px', display: 'flex', alignItems: 'center', gap: '18px' });
  const ck = E('div', '', ci, { width: '52px', height: '52px', borderRadius: '26px', background: C.vital, color: C.ink, fontSize: '34px', textAlign: 'center', lineHeight: '52px', fontWeight: 800 }, '✓');
  E('div', 't30', ci, { color: '#fff' }, '<b>GitHub Actions</b> · pytest a cada push');
  entra(ci, tCi, { dy: 30 }); A(ck, [{ transform: 'scale(0)' }, { transform: 'scale(1.2)', offset: 0.7 }, { transform: 'scale(1)' }], tCi + 0.5, 0.5);
  // chegada
  A(cena, [{ opacity: 1 }, { opacity: 0 }], tF - 0.2, 0.8);
  boxes.forEach((b) => A(b, [{ filter: 'opacity(1)' }, { filter: 'opacity(0)' }], tF - 0.2, 0.8));
  A(ci, [{ filter: 'opacity(1)' }, { filter: 'opacity(0)' }], tF - 0.2, 0.6);
  const ch = S('path', { d: 'M 120 900 C 520 820, 900 980, 1300 880 S 1700 820, 1790 860', stroke: C.vital, 'stroke-width': 14, fill: 'none', 'stroke-linecap': 'round' }, svg);
  tracar(ch, tF, 2.6); const p0 = S('circle', { cx: 120, cy: 900, r: 16, fill: C.pulso }, svg); A(p0, [{ opacity: 0 }, { opacity: 1 }], tF, 0.3);
  const an = S('circle', { cx: 1790, cy: 860, r: 16, fill: 'none', stroke: C.vital, 'stroke-width': 7 }, svg); A(an, [{ opacity: 0 }, { opacity: 1 }], tF + 2.5, 0.3);
  const fr = E('div', 'abs', R, { left: '96px', top: '290px', width: '1728px', textAlign: 'center', font: 'italic 800 70px/1.12 Archivo', color: '#fff', textWrap: 'balance' });
  palavras(fr, RT.cenas[0].sub, tF + 0.3, { step: 0.09, hlLast: 3, escuro: true });
  const lk = E('img', 'abs', R, { left: '760px', top: '510px', height: '84px' }); lk.src = AS['lockup-reverse']; entra(lk, tF + 1.2);
  const s10 = E('div', 'abs t32', R, { left: '96px', top: '640px', width: '1728px', textAlign: 'center', color: C.onAsfM }, 'Semana 10: o diagnóstico vira decisão, com o app e o plano de intervenção');
  entra(s10, tF + 1.6);
  autoria(c, R, 716, bt('grupo', 0.85));
  const leg = E('div', 'leg', R, null, c.legenda); entra(leg, t0 + 0.05, { dx: -40, dy: 0 });
  const h = E('h1', 'tit', R, { color: '#fff' }); palavras(h, c.titulo, t0 + 0.3, { escuro: true }); A(h, [{ opacity: 1 }, { opacity: 0 }], tF - 0.3, 0.5);
  const sb = E('div', 'sub', R, null, c.sub ? 'Do dado bruto ao vídeo, sem número digitado à mão' : ''); entra(sb, t0 + 1.2, { dy: 14 }); A(sb, [{ opacity: 1 }, { opacity: 0 }], tF - 0.3, 0.5);
};

// ---------------- montagem ----------------
const PROPRIO = { capa: true, fecho: true, repro: true, base: true };
RT.cenas.forEach((c, i) => {
  const { inner, t0, D, bt } = casca(c, i);
  inner.__t0 = t0;
  if (!PROPRIO[c.tipo]) cabecalho(c, inner, t0 + 0.3);
  if (B[c.tipo]) B[c.tipo](c, inner, t0, D, bt);
  rodape(c, inner, t0);
});
hud();
window.seek(0);
})();
