/* Tecnologia · utilitários comuns às cenas (gente em SVG, cores da marca, base64 → arrays, régua em raiz). */
const T = D.tec;
const figSvg = (pai, sc = 1) => { const e = svg(pai, 'g'); svg(e, 'circle', {cx: 0, cy: -8.6 * sc, r: 4.6 * sc}); const b = 6.6 * sc;
  svg(e, 'path', {d: `M${-b} ${9.6 * sc}V${1.6 * sc}A${b} ${b} 0 0 1 ${b} ${1.6 * sc}V${9.6 * sc}Q${b} ${11 * sc} ${5.2 * sc} ${11 * sc}H${-5.2 * sc}Q${-b} ${11 * sc} ${-b} ${9.6 * sc}Z`}); return e; };
const mixRgb = (a, b, w) => `rgb(${Math.round(lerp(a[0], b[0], w))},${Math.round(lerp(a[1], b[1], w))},${Math.round(lerp(a[2], b[2], w))})`;
const COR = {tinta: '#0D1B2A', sec: '#4A5A68', fio: '#DCE3DF', fio2: '#C5CEC9', verde: '#00C389', verdeT: '#007653', sol: '#FFC83D', coral: '#FF5A47', coralT: '#C43B15', neutro: '#8A939C', azul: '#3A5BD9', papel: '#F5F8F6'};
const b64 = (s, T_) => { const u = Uint8Array.from(atob(s), c => c.charCodeAt(0)); return new T_(u.buffer); };
const RAIZ = .72, raiz = (s, x0, x1) => x0 + Math.sqrt(clamp(s / RAIZ)) * (x1 - x0);   // a mesma régua do score em raiz (0 a 72%) do Board e do app
const pct = (v, d = 0) => fmt(v * 100, d) + '%';
const brlS = v => `${v < 0 ? '−' : '+'}R$ ${Math.abs(v) >= 1000 ? fmt(Math.abs(v) / 1000, 1) + ' mil' : fmt(Math.abs(v))}`;
