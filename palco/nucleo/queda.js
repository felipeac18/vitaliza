/* queda.js · escada de queda automática (§7.5). N1: proporção 1,25 e sem halo · N2: proporção 1, sem respiro, sob demanda ·
   N3: pôsteres (sem WebGL ou contexto perdido 2×): imagem do repouso de cada slide; texto e números seguem vivos em DOM. */
(function () {
  const VTZ = window.VTZ;
  VTZ.Queda = function (deck) {
    let soma = 0, n = 0, perdas = 0, aquec = 0;
    const body = document.body;
    const q = {
      sujo: false,
      medir(dt) {
        if (deck.nivel >= 2 || dt <= 0 || deck.travado) return;
        if (++aquec < 120) return; // ignora a compilação dos shaders na abertura
        soma += dt; n++;
        if (n >= 60) {
          const m = soma / n; soma = 0; n = 0;
          if (deck.nivel === 0 && m > 24) q.nivel(1); else if (deck.nivel === 1 && m > 33) q.nivel(2);
        }
      },
      nivel(k) {
        deck.nivel = k; body.dataset.nivel = k;
        if (deck.mundo) {
          if (k >= 1) { deck.dprMax = k >= 2 ? 1 : 1.25; for (const p in deck.P) deck.P[p].u.uHalo.value = 0; deck.layout(); }
        }
        if (k >= 3) estatico();
        q.sujo = true;
      },
    };
    function estatico() {
      body.classList.add('estatico');
      const P = window.VTZ_POSTERS || {};
      deck.slides.forEach((s) => { const src = P[s.id]; if (src) s.el.style.setProperty('--poster', `url(${src})`); });
    }
    if (!deck.mundo) q.nivel(3);
    else {
      const c = deck.mundo.renderer.domElement;
      c.addEventListener('webglcontextlost', (e) => { e.preventDefault(); perdas++; if (perdas >= 2) q.nivel(3); });
      c.addEventListener('webglcontextrestored', () => { q.sujo = true; });
    }
    const nf = new URLSearchParams(location.search).get('nivel'); if (nf) q.nivel(+nf);
    return q;
  };
})();
