/* hud.js · navegação para quem abre sozinho (§2.9): → / espaço / clique avança plano; ← volta; 1–9 pula ao slide;
   F tela cheia; M mapa; N notas; P reprodução automática; ? auditoria. Endereço com âncora (#s4.2). */
(function () {
  const VTZ = window.VTZ;
  VTZ.HUD = function (deck) {
    const $ = (s) => document.querySelector(s);
    const body = document.body;
    const reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let auto = false, desdeRepouso = 0;

    // mini-rota de progresso (rodapé à direita): um ponto por slide principal
    const mini = $('#mini-rota');
    const principais = deck.slides.filter((s) => !s.el.classList.contains('anexo'));
    if (mini) {
      const n = principais.length, w = 220, pts = principais.map((s, i) => {
        const u = i / Math.max(1, n - 1), x = 10 + u * (w - 20), k = Math.abs(u - 0.5) * 2; return [x, 8 + (1 - k) * 22];
      });
      mini.innerHTML = `<svg viewBox="0 0 ${w} 40" width="${w}" height="40" aria-hidden="true"><polyline points="${pts.map((p) => p.join(',')).join(' ')}" fill="none" stroke="#24364A" stroke-width="3" stroke-linecap="round"/>` +
        pts.map((p, i) => `<circle data-mi="${i}" cx="${p[0]}" cy="${p[1]}" r="5" fill="#24364A"/>`).join('') + '</svg>';
    }

    function aoRepouso() {
      const r = deck.atual(), s = deck.slides[r.s];
      const h = `#${s.id}.${r.p + 1}`; if (location.hash !== h) history.replaceState(null, '', h);
      if (mini) principais.forEach((x, i) => { const c = mini.querySelector(`[data-mi="${i}"]`); if (c) c.setAttribute('fill', x.i < r.s ? '#1FD69B' : x.i === r.s ? '#FFD25E' : '#24364A'); });
      const nb = $('#notas'); if (nb) { const a = s.el.querySelector('aside.notas'); nb.innerHTML = a ? a.innerHTML : ''; }
    }

    function go(f) { f(); if (reduz) { deck.T = deck.alvo; body.classList.add('corte'); setTimeout(() => body.classList.remove('corte'), 220); } desdeRepouso = 0; }
    window.addEventListener('keydown', (e) => {
      if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
      const k = e.key;
      if (k === 'ArrowRight' || k === ' ' || k === 'PageDown' || k === 'Enter') { e.preventDefault(); go(deck.avancar); }
      else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); go(deck.voltar); }
      else if (/^[0-9]$/.test(k)) { const i = deck.slides.findIndex((s) => s.el.dataset.tecla === k); if (i >= 0) go(() => deck.irSlide(i)); }
      else if (k === 'f' || k === 'F') { if (!document.fullscreenElement) document.documentElement.requestFullscreen && document.documentElement.requestFullscreen(); else document.exitFullscreen(); }
      else if (k === 'm' || k === 'M') body.classList.toggle('com-mapa');
      else if (k === 'n' || k === 'N') body.classList.toggle('com-notas');
      else if (k === 'p' || k === 'P') { auto = !auto; body.classList.toggle('auto', auto); }
      else if (k === '?') body.classList.toggle('auditoria');
      else if (k === 'Home') go(() => deck.irSlide(0));
      else if (k === 'End') go(() => deck.irSlide(deck.slides.length - 1, true));
      else if (k === 'Escape') body.classList.remove('com-mapa', 'com-notas', 'auditoria');
    });
    $('#palco').addEventListener('click', (e) => {
      if (e.target.closest('a,button,input,label,.interativo,[data-chip]')) return;
      go(e.clientX < window.innerWidth * 0.12 ? deck.voltar : deck.avancar);
    });
    document.querySelectorAll('[data-chip]').forEach((c) => c.addEventListener('click', () => {
      const s = deck.slides.find((x) => x.el.contains(c)); if (!s) return;
      const p = s.cena.passos.findIndex((x) => x.id === c.dataset.chip); if (p < 0) return;
      deck.T = s.T0 + s.cena.passos[p].ini; deck.alvo = s.repousos[p];
    }));
    const bt = (id, f) => { const b = $(id); if (b) b.addEventListener('click', (e) => { e.stopPropagation(); f(); }); };
    bt('#bt-volta', () => go(deck.voltar)); bt('#bt-avanca', () => go(deck.avancar));
    bt('#bt-mapa', () => body.classList.toggle('com-mapa')); bt('#bt-notas', () => body.classList.toggle('com-notas'));
    bt('#bt-tela', () => (!document.fullscreenElement ? document.documentElement.requestFullscreen() : document.exitFullscreen()));

    // mapa: o V com uma miniatura por parada
    const mapa = $('#mapa');
    if (mapa) {
      mapa.querySelectorAll('[data-ir]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); body.classList.remove('com-mapa'); go(() => deck.irSlide(+a.dataset.ir, true)); }));
      mapa.addEventListener('click', (e) => { if (e.target === mapa) body.classList.remove('com-mapa'); });
    }

    // âncora inicial
    const m = /^#([\w-]+)(?:\.(\d+))?$/.exec(location.hash || '');
    if (m) { const i = deck.slides.findIndex((s) => s.id === m[1]); if (i >= 0) { deck.irPara(i, m[2] ? +m[2] - 1 : null); } }
    else { deck.T = 0; deck.alvo = deck.repousos[0].T; }

    setTimeout(() => body.classList.add('sem-dica'), 4000);

    let ult = performance.now(), emRepouso = false;
    const q = VTZ.Queda(deck);
    function quadro(agora) {
      const dt = Math.min(100, agora - ult); ult = agora;
      if (!document.hidden) {
        deck.relogio += dt;
        const mov = Math.abs(deck.T - deck.alvo) > 0.5;
        if (mov) { const d = Math.sign(deck.alvo - deck.T) * dt; deck.T = Math.abs(deck.alvo - deck.T) <= Math.abs(d) ? deck.alvo : deck.T + d; }
        if (!mov && !emRepouso) { emRepouso = true; aoRepouso(); }
        if (mov) emRepouso = false;
        if (mov || deck.nivel < 2 || q.sujo) { deck.seek(deck.T); deck.render(); q.sujo = false; }
        q.medir(dt);
        if (auto && !mov) { desdeRepouso += dt; if (desdeRepouso > 4500) { desdeRepouso = 0; deck.avancar(); } }
      }
      requestAnimationFrame(quadro);
    }
    deck.seek(deck.T); deck.render(); aoRepouso();
    requestAnimationFrame(() => { body.classList.add('pronto'); window.__pronto = performance.now(); requestAnimationFrame(quadro); });
    window.addEventListener('resize', () => { deck.layout(); q.sujo = true; });
  };
})();
