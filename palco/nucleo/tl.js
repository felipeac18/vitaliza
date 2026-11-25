/* tl.js · linha do tempo única (no lugar de GSAP). Tudo é função pura de t: seek(t) define o estado inteiro.
   tl.de(alvo, prop, a, b, {em, dur, ease, fmt})
   alvo DOM: props opacidade | x | y | escala | clip (0..1, revela da esquerda) | clipY (revela de baixo) | traco (0..1) | num | largura | altura
   alvo objeto: alvo[prop] = v ; alvo função: alvo(v) */
(function () {
  const VTZ = window.VTZ;
  const NF = {};
  function fmtNum(v, f) {
    // f: {dec, pre, suf, mil(÷1000)}
    const d = f.dec || 0, x = f.div ? v / f.div : v;
    const k = d + '|' + (f.sep === false);
    const nf = NF[k] || (NF[k] = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: f.sep !== false }));
    let s = nf.format(Math.abs(x) < 1e-12 ? 0 : x);
    if (x < 0 && !s.startsWith('-')) s = '−' + s; else s = s.replace('-', '−');
    return (f.pre || '') + s + (f.suf || '');
  }
  VTZ.fmtNum = fmtNum;

  VTZ.tl = function () {
    let tw = [], ordenado = true;
    const api = {
      tweens: tw,
      de(alvo, prop, a, b, o) {
        o = o || {};
        if (!alvo) return api;
        tw.push({ alvo, prop, a, b, em: o.em || 0, dur: o.dur == null ? 700 : o.dur, ease: VTZ.ease[o.ease || 'chegada'], fmt: o.fmt, i: tw.length });
        ordenado = false; return api;
      },
      fim() { let m = 0; for (const w of tw) m = Math.max(m, w.em + w.dur); return m; },
      seek(t) {
        if (!ordenado) { tw.sort((x, y) => x.em - y.em || x.i - y.i); ordenado = true; }
        const est = new Map();
        for (const w of tw) {
          let m = est.get(w.alvo); if (!m) { m = {}; est.set(w.alvo, m); }
          if (t < w.em && w.prop in m) continue;
          const u = w.dur <= 0 ? (t >= w.em ? 1 : 0) : VTZ.clamp((t - w.em) / w.dur);
          m[w.prop] = { v: w.a + (w.b - w.a) * w.ease(u), fmt: w.fmt };
        }
        for (const [alvo, m] of est) aplicar(alvo, m);
      },
    };
    return api;
  };

  function aplicar(alvo, m) {
    if (typeof alvo === 'function') { for (const k in m) alvo(m[k].v, k); return; }
    if (!(alvo instanceof Element)) { for (const k in m) alvo[k] = m[k].v; return; }
    const st = alvo.style, c = alvo.__vtz || (alvo.__vtz = {});
    const set = (k, val) => { if (c[k] !== val) { c[k] = val; st.setProperty(k, val); } };
    if (m.opacidade) { const o = m.opacidade.v; set('opacity', o.toFixed(3)); set('visibility', o <= 0.001 ? 'hidden' : 'inherit'); }
    if (m.x || m.y || m.escala) {
      const x = m.x ? m.x.v : 0, y = m.y ? m.y.v : 0, s = m.escala ? m.escala.v : 1;
      set('translate', `${x.toFixed(1)}px ${y.toFixed(1)}px`); set('scale', s.toFixed(4));
    }
    if (m.clip) set('clip-path', `inset(-20px ${((1 - m.clip.v) * 100).toFixed(2)}% -20px -20px)`);
    if (m.clipY) set('clip-path', `inset(${((1 - m.clipY.v) * 100).toFixed(2)}% -20px -20px -20px)`);
    if (m.traco) { set('stroke-dasharray', '1 1'); set('stroke-dashoffset', (1 - m.traco.v).toFixed(4)); }
    if (m.largura) set('width', (m.largura.v * 100).toFixed(2) + '%');
    if (m.altura) set('height', (m.altura.v * 100).toFixed(2) + '%');
    if (m.num) { const s = fmtNum(m.num.v, m.num.fmt || {}); if (c.txt !== s) { c.txt = s; alvo.textContent = s; } }
  }
  VTZ.aplicarDOM = aplicar;
})();
