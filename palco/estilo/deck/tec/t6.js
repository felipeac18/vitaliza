/* Slide 6 — prompt em blocos (uma cor por bloco) e a mensagem real: cada trecho que veio de um bloco ganha um sublinhado
   na cor dele, um de cada vez, e o bloco de origem acende junto. O bloco do score é o único sem sublinhado: entra como
   contexto e fica fora do texto. Depois, as checagens passam uma a uma (todas a 100% na versão final). */
CENAS.t6 = (() => {
  const grs = $$('#t6 .gr'), blocos = {az: $('#t6 .bl.az'), vd: $('#t6 .bl.vd'), sl: $('#t6 .bl.sl')}, chk = $$('#t6 .chk6');
  function quadro(t, c) {
    const [, t2, t3] = c.ini, p2 = t - t2, p3 = t - t3;
    const acesa = {az: 0, vd: 0, sl: 0};
    grs.forEach((g, i) => { const p = seg(p2, 1400 + i * 500, 600, E.io); g.style.setProperty('--g', p.toFixed(3)); const cl = g.dataset.gr; acesa[cl] = Math.max(acesa[cl], p * (1 - seg(p2, 1400 + i * 500 + 900, 600))); });
    for (const k in blocos) blocos[k].style.setProperty('--luz', acesa[k].toFixed(3));
    chk.forEach((e, i) => { const p = seg(p3, 200 + i * 55, 300); e.style.opacity = p; e.style.transform = `scale(${(.6 + .4 * E.back(p)).toFixed(3)})`; });
  }
  return {quadro};
})();
