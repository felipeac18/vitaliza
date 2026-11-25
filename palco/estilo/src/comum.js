/* Motor comum dos frames de estilo: uma linha do tempo única (T em ms), tudo é função pura de T.
   → avança até a próxima parada · ← volta · Home/End · R reinicia. window.DECK.seek(T) serve a captura quadro a quadro. */
(function () {
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const E = {
    lin: t => t,
    out: t => 1 - Math.pow(1 - t, 3),
    out5: t => 1 - Math.pow(1 - t, 5),
    in: t => t * t * t,
    io: t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    io5: t => (t < .5 ? 16 * t * t * t * t * t : 1 - Math.pow(-2 * t + 2, 5) / 2),
    expo: t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
    back: t => { const c = 1.4; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
    spring: t => 1 - Math.exp(-6 * t) * Math.cos(9 * t),
  };
  // progresso 0..1 de um intervalo [t0, t0+d] com easing
  const seg = (t, t0, d, e = E.out) => e(clamp((t - t0) / d));
  const fmt = (v, dec = 0) => v.toLocaleString('pt-BR', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const hash = i => { let x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

  function dados() {
    const D = JSON.parse(document.getElementById('dados').textContent);
    const bin = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
    const u16 = new Uint16Array(bin(D.score_u16).buffer), cf = bin(D.cat_fila);
    D.score = new Float32Array(D.n); D.cat = new Uint8Array(D.n); D.fila = new Uint8Array(D.n);
    for (let i = 0; i < D.n; i++) { D.score[i] = u16[i] === 65535 ? -1 : u16[i] / 65000; D.cat[i] = cf[i] & 7; D.fila[i] = cf[i] >> 3; }
    return D;
  }

  /* slides: [{id, el, paradas:[ms...] (durações de cada passo), quadro(t, ativo)}]  */
  function Deck(slides, opt = {}) {
    const W = 1920, H = 1080, palco = document.getElementById('palco');
    const TR = opt.transicao ?? 900;
    let acc = 0; const stops = [];
    slides.forEach(s => { s.T0 = acc; s.paradas.forEach(d => { acc += d; stops.push(acc); }); s.T1 = acc; });
    const total = acc;
    const self = { T: 0, alvo: stops[0], stops, total, slides, capturando: false };
    // elementos animados por atributo: data-t (ms no relógio do slide), data-d, data-fx, data-ate
    slides.forEach(s => {
      s.itens = [...s.el.querySelectorAll('[data-t]')].map(el => ({
        el, t: +el.dataset.t, d: +(el.dataset.d || 700), ate: el.dataset.ate ? +el.dataset.ate : null,
        ease: E[el.dataset.e || 'out5'], conta: el.dataset.conta != null ? +el.dataset.conta : null, dec: +(el.dataset.dec || 0),
        pre: el.dataset.pre || '', pos: el.dataset.pos || '',
      }));
    });
    function escala() {
      const k = Math.min(innerWidth / W, innerHeight / H);
      palco.style.transform = `translate(${(innerWidth - W * k) / 2}px, ${(innerHeight - H * k) / 2}px) scale(${k})`;
      self.k = k; opt.aoEscalar && opt.aoEscalar(k);
    }
    addEventListener('resize', escala); escala();

    function pinta(T) {
      slides.forEach((s, i) => {
        const prox = slides[i + 1];
        const dentro = (i === 0 || T > s.T0) && (i === slides.length - 1 || T < s.T1 + TR);
        if (!dentro) { if (s.vis !== 0) { s.el.style.visibility = 'hidden'; s.vis = 0; s.aoSair && s.aoSair(); } return; }
        const t = T - s.T0;
        const ent = i === 0 ? 1 : clamp(t / TR), sai = prox ? clamp((T - s.T1) / TR) : 0;
        if (s.vis !== 1) { s.el.style.visibility = 'visible'; s.vis = 1; }
        s.el.style.setProperty('--ent', E.out5(ent).toFixed(4)); s.el.style.setProperty('--sai', E.io(sai).toFixed(4));
        s.el.style.setProperty('--entl', ent.toFixed(4)); s.el.style.setProperty('--sail', sai.toFixed(4));
        s.el.style.zIndex = sai > 0 ? 1 : 2;
        for (const it of s.itens) {
          let p = it.ease(clamp((t - it.t) / it.d));
          if (it.ate != null) p *= 1 - E.io(clamp((t - it.ate) / 500));
          if (it.p !== p) { it.p = p; it.el.style.setProperty('--p', p.toFixed(4)); }
          if (it.conta != null) { const c = fmt(it.conta * E.out5(clamp((t - it.t) / (it.d * 1.6))), it.dec); if (c !== it.c) { it.c = c; it.el.textContent = it.pre + c + it.pos; } }
        }
        s.quadro && s.quadro(t, { ent, sai, T });
      });
      opt.aoPintar && opt.aoPintar(T, self);
    }
    let ultimo = performance.now();
    function laco(agora) {
      const dt = Math.min(64, agora - ultimo); ultimo = agora;
      if (!self.capturando) {
        if (self.T < self.alvo) self.T = Math.min(self.alvo, self.T + dt * (self.alvo - self.T > 9000 ? 5 : 1));
        else if (self.T > self.alvo) self.T = self.alvo;
        pinta(self.T);
      }
      requestAnimationFrame(laco);
    }
    self.seek = T => { self.capturando = true; self.T = self.alvo = T; pinta(T); };
    self.avanca = () => { const n = stops.find(x => x > self.alvo + 1); self.alvo = n ?? total; if (self.T < self.alvo - 12000) self.T = self.alvo - 12000; };
    self.volta = () => { const ant = [...stops].reverse().find(x => x < self.T - 250); self.alvo = self.T = ant ?? 0; };
    addEventListener('keydown', e => {
      if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(e.key)) { self.avanca(); e.preventDefault(); }
      else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(e.key)) { self.volta(); e.preventDefault(); }
      else if (e.key === 'Home' || e.key === 'r' || e.key === 'R') { self.T = 0; self.alvo = stops[0]; }
      else if (e.key === 'End') { self.T = self.alvo = total; }
      else if (e.key === 'f' || e.key === 'F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
    });
    addEventListener('click', e => { if (e.clientX > innerWidth * .35) self.avanca(); else self.volta(); });
    requestAnimationFrame(laco);
    document.body.classList.add('pronto');
    return self;
  }
  window.VZ = { clamp, lerp, E, seg, fmt, hash, dados, Deck };
})();
