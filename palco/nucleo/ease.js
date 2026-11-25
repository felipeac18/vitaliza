/* ease.js · curvas de movimento da direção (§2.6). Script clássico: registra em window.VTZ. */
(function () {
  const VTZ = (window.VTZ = window.VTZ || { cenas: {} });
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = (t) => ((ax * t + bx) * t + cx) * t, sy = (t) => ((ay * t + by) * t + cy) * t;
    const dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
    return function (x) {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 6; i++) { const e = sx(t) - x, d = dx(t); if (Math.abs(e) < 1e-5 || Math.abs(d) < 1e-6) break; t -= e / d; }
      return sy(Math.min(1, Math.max(0, t)));
    };
  }
  const c = (v) => Math.min(1, Math.max(0, v));
  VTZ.ease = {
    viagem: bezier(0.65, 0, 0.35, 1),
    chegada: bezier(0.16, 1, 0.3, 1),
    saida: bezier(0.7, 0, 0.84, 0),
    linear: (t) => c(t),
    varredura: (t) => c(t),
    contagem: (t) => 1 - Math.pow(1 - c(t), 3),
  };
  VTZ.clamp = c;
  VTZ.lerp = (a, b, t) => a + (b - a) * t;
  /* progresso de um trecho [em, em+dur] dentro de t, com curva */
  VTZ.trecho = (t, em, dur, ease) => (ease ? VTZ.ease[ease] : VTZ.ease.viagem)(c((t - em) / Math.max(1, dur)));
  /* ruído determinístico (sem Math.random) */
  VTZ.hash = function (i, s) { let x = Math.sin(i * 12.9898 + (s || 0) * 78.233) * 43758.5453; return x - Math.floor(x); };
})();
