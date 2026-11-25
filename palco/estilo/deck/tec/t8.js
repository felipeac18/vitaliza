/* Slide 8 — os limites entram linha a linha; o selo de status de cada um carimba depois da linha (o status é a notícia). */
CENAS.t8 = (() => {
  const sel = $$('#t8 .st');
  function quadro(t) { sel.forEach((e, i) => { const p = clamp((t - 1900 - i * 150) / 420); e.style.transform = `scale(${(p > 0 ? .7 + .3 * E.back(p) : .7).toFixed(3)})`; e.style.opacity = E.out(p); }); }
  return {quadro};
})();
