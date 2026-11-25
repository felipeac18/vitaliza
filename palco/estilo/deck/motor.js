/* Motor do deck (Papel e Palco): uma linha do tempo única, T em ms; cada quadro é função pura de T.
   → avança até a próxima parada · ← volta · 0–7 pula · a–f anexos · M mapa · N notas · ? origem dos números · Shift+F tela cheia.
   Marcação: <section class="slide" data-passos="4200,3000" data-rotulo="…" data-tecla="1">; elementos com data-t (ms no slide)
   ou data-p (passo, 1…) + data-t (atraso no passo); data-ate-p / data-ate: somem de vez quando o passo termina. */
(function () {
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const E = {
    lin: t => t, out: t => 1 - Math.pow(1 - t, 3), out5: t => 1 - Math.pow(1 - t, 5), in: t => t * t * t,
    io: t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    io5: t => (t < .5 ? 16 * t * t * t * t * t : 1 - Math.pow(-2 * t + 2, 5) / 2),
    expo: t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
    back: t => { const c = 1.4; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
  };
  const seg = (t, t0, d, e = E.out) => e(clamp((t - t0) / d));
  const fmt = (v, dec = 0) => (v < 0 ? '−' : '') + Math.abs(v).toLocaleString('pt-BR', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const hash = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const NS = 'http://www.w3.org/2000/svg';
  const svg = (pai, tag, at = {}, txt) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt != null) e.textContent = txt; pai.appendChild(e); return e; };
  const html = (pai, tag, cls, h) => { const e = document.createElement(tag); if (cls) e.className = cls; if (h != null) e.innerHTML = h; pai.appendChild(e); return e; };

  function dados() {
    const D = JSON.parse($('#dados').textContent);
    const bin = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
    const u16 = new Uint16Array(bin(D.score_u16).buffer), cf = bin(D.cat_fila);
    D.score = new Float32Array(D.n); D.cat = new Uint8Array(D.n); D.fila = new Uint8Array(D.n);
    for (let i = 0; i < D.n; i++) { D.score[i] = u16[i] === 65535 ? -1 : u16[i] / 65000; D.cat[i] = cf[i] & 7; D.fila[i] = cf[i] >> 3; }
    return D;
  }

  function Deck(cenas, opt = {}) {
    const W = 1920, H = 1080, palco = $('#palco'), TR = 900;
    const slides = $$('section.slide', palco).map((el, i) => {
      const passos = (el.dataset.passos || '3000').split(',').map(Number), c = cenas[el.id] || {};
      return { el, id: el.id, i, passos, rotulo: el.dataset.rotulo || el.id, tecla: el.dataset.tecla, atalho: el.dataset.atalho, escuro: el.classList.contains('escuro'), quadro: c.quadro, notas: $('aside.notas', el) };
    });
    let acc = 0; const stops = [];
    slides.forEach(s => { s.T0 = acc; s.ini = []; s.passos.forEach(d => { s.ini.push(acc - s.T0); acc += d; stops.push(acc); }); s.T1 = acc; });
    const total = acc, self = { T: 0, alvo: stops[0], stops, total, slides, capturando: false };
    slides.forEach(s => {
      s.itens = $$('[data-t],[data-p]', s.el).map(el => {
        const p = el.dataset.p ? +el.dataset.p - 1 : null, base = p != null ? s.ini[Math.min(p, s.ini.length - 1)] : 0;
        const ateP = el.dataset.ateP ? +el.dataset.ateP - 1 : null;
        return { el, t: base + +(el.dataset.t || 0), d: +(el.dataset.d || 700), ease: E[el.dataset.e || 'out5'],
          ate: ateP != null ? (ateP < s.ini.length ? s.ini[ateP] : 1e12) : el.dataset.ate ? +el.dataset.ate : null,
          conta: el.dataset.v != null && el.hasAttribute('data-conta') ? +el.dataset.v : null, dec: +(el.dataset.dec || 0), pre: (el.dataset.pre || '').replace('$ ', '$ '), suf: el.dataset.suf || '', div: +(el.dataset.div || 1) };
      });
    });
    slides.forEach(s => {   // contadores sem tempo próprio herdam o do bloco que os contém
      $$('[data-conta]', s.el).forEach(el => { if (s.itens.some(i => i.el === el)) return; const pai = el.closest('[data-t],[data-p]'), ip = pai && s.itens.find(i => i.el === pai); if (!ip) return;
        s.itens.push({ el, t: ip.t, d: 900, ease: E.out5, ate: null, soConta: true, conta: +el.dataset.v, dec: +(el.dataset.dec || 0), pre: (el.dataset.pre || '').replace('$ ', '$ '), suf: el.dataset.suf || '', div: +(el.dataset.div || 1) }); });
    });
    function escala() {
      const k = Math.min(innerWidth / W, innerHeight / H);
      palco.style.transform = `translate(${(innerWidth - W * k) / 2}px, ${(innerHeight - H * k) / 2}px) scale(${k})`; self.k = k;
    }
    addEventListener('resize', escala); escala();
    const atual = T => { let a = slides[0]; for (const s of slides) if (T >= s.T0 + (s.i ? 150 : 0)) a = s; return a; };

    function pinta(T) {
      slides.forEach((s, i) => {
        const prox = slides[i + 1], dentro = (i === 0 || T > s.T0) && (i === slides.length - 1 || T < s.T1 + TR);
        if (!dentro) { if (s.vis !== 0) { s.el.style.visibility = 'hidden'; s.vis = 0; } return; }
        const t = T - s.T0, ent = i === 0 ? 1 : clamp(t / TR), sai = prox ? clamp((T - s.T1) / TR) : 0;
        if (s.vis !== 1) { s.el.style.visibility = 'visible'; s.vis = 1; }
        s.el.style.setProperty('--ent', E.out5(ent).toFixed(4)); s.el.style.setProperty('--sai', E.io(sai).toFixed(4));
        s.el.style.zIndex = sai > 0 ? 1 : 2; const pr = ent >= 1 ? 1 : 0; if (s.pr !== pr) { s.pr = pr; s.el.style.setProperty('--pronta', pr); }
        for (const it of s.itens) {
          let p = it.ease(clamp((t - it.t) / it.d));
          if (it.ate != null) p *= 1 - E.io(clamp((t - it.ate) / 420));
          if (!it.soConta && it.p !== p) { it.p = p; it.el.style.setProperty('--p', p.toFixed(4)); const v = p > .002; if (it.v !== v) { it.v = v; it.el.style.visibility = v ? 'inherit' : 'hidden'; } }
          if (it.conta != null) { const x = it.conta / it.div * E.out5(clamp((t - it.t) / (it.d * 1.6))), c = it.pre + fmt(x, it.dec) + it.suf; if (c !== it.c) { it.c = c; it.el.textContent = c; } }
        }
        s.quadro && s.quadro(t, { ent, sai, T, ini: s.ini, ativo: ent >= .5 && sai < .5 });
      });
      const a = atual(T); if (a !== self.atual) { self.atual = a; hud(a); }
      opt.aoPintar && opt.aoPintar(T, self);
    }
    // ---------- HUD, mapa, notas, origem dos números
    const elHud = $('#hud'), elMapa = $('#mapa'), elNotas = $('#notas'), elOrigem = $('#origem');
    const principais = slides.filter(s => s.tecla != null);
    function hud(a) {
      palco.classList.toggle('escuro', a.escuro);
      const ip = principais.indexOf(a), frac = ip >= 0 && principais.length > 1 ? ip / (principais.length - 1) : 1;
      $('#hud-prog').setAttribute('d', `M6 11H${6 + 168 * frac}`);
      $('#hud-pag').textContent = ip >= 0 ? `${String(ip).padStart(2, '0')} / ${String(principais.length - 1).padStart(2, '0')}` : a.rotulo.split(/\s·\s/)[0];
      $$('.cartao-mapa', elMapa).forEach((c, i) => c.classList.toggle('on', i === a.i));
      notas(); if (palco.classList.contains('ver-origem')) origem();
    }
    function notas() { const a = self.atual, tem = a && a.notas && a.notas.textContent.trim(); elNotas.innerHTML = tem ? a.notas.innerHTML : ''; elNotas.classList.toggle('vazio', !tem); }
    function origem() {
      const vistos = new Map(); $$('.n[data-n]', self.atual.el).filter(e => !e.closest('aside')).forEach(e => { if (!vistos.has(e.dataset.n)) vistos.set(e.dataset.n, e.dataset.txt || e.textContent); });
      elOrigem.innerHTML = `<b>Origem dos números deste slide <small>${vistos.size} chaves · role para ver todas</small></b><div class="lista-o">` + ([...vistos].map(([k, v]) => `<span><code>${k}</code> ${v}</span>`).join('') || '<span>sem números por chave neste slide</span>') + '</div>'; elOrigem.scrollTop = 0;
    }
    const titulo = el => { const h = $('h1', el); if (!h) return ''; const ls = $$('.linha', h); return (ls.length ? ls.map(l => l.textContent.trim()).join(' ') : h.textContent).replace(/[ \t\r\n]+/g, ' ').trim(); };
    slides.forEach(s => { const c = html($('.grade', elMapa), 'button', 'cartao-mapa', `<small>${s.rotulo}</small><span>${titulo(s.el)}</span>`); c.onclick = e => { e.stopPropagation(); ir(s); alterna('ver-mapa', false); }; });
    const alterna = (c, v) => { palco.classList.toggle(c, v); if (c === 'ver-origem' && palco.classList.contains(c)) origem(); };
    function ir(s) { self.T = s.T0 + (s.i ? 1 : 0); self.alvo = s.T0 + s.passos[0]; }
    self.ir = id => { const s = slides.find(x => x.id === id); s && ir(s); };
    self.seek = T => { self.capturando = true; self.T = self.alvo = T; pinta(T); };
    self.avanca = () => { const n = stops.find(x => x > self.alvo + 1); self.alvo = n ?? total; if (self.T < self.alvo - 14000) self.T = self.alvo - 14000; };
    self.volta = () => { const ant = [...stops].reverse().find(x => x < self.T - 250); self.alvo = self.T = ant ?? 0; };
    addEventListener('keydown', e => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target && e.target.matches && e.target.matches('input,textarea,select') && e.key !== 'Escape') return;   // controle com foco (slider): as setas são dele; ao soltar, ele faz blur()
      const k = e.key;
      if (k === 'Escape') { ['ver-mapa', 'ver-origem'].forEach(c => palco.classList.remove(c)); return; }
      if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(k)) { self.avanca(); e.preventDefault(); }
      else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(k)) { self.volta(); e.preventDefault(); }
      else if (k === 'Home') { self.T = 0; self.alvo = stops[0]; }
      else if (k === 'End') { self.T = self.alvo = total; }
      else if (k === 'F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
      else if (k === 'm' || k === 'M') alterna('ver-mapa');
      else if (k === 'n' || k === 'N') alterna('ver-notas');
      else if (k === '?' || k === '/') alterna('ver-origem');
      else { const s = slides.find(x => x.tecla === k || (x.atalho && x.atalho === k)); if (s) ir(s); }
    });
    $$('[data-acao]', elHud).forEach(b => b.onclick = e => { e.stopPropagation(); const a = b.dataset.acao; a === 'volta' ? self.volta() : a === 'avanca' ? self.avanca() : alterna('ver-' + a); b.blur(); });
    elMapa.onclick = () => alterna('ver-mapa', false);
    palco.addEventListener('click', e => { if (e.target.closest('#hud,#mapa,#notas,#origem,a,button,input')) return; e.clientX > innerWidth * .3 ? self.avanca() : self.volta(); });
    let ultimo = performance.now();
    (function laco(agora) {
      const dt = Math.min(64, agora - ultimo); ultimo = agora;
      if (!self.capturando) { if (self.T < self.alvo) self.T = Math.min(self.alvo, self.T + dt * (self.alvo - self.T > 9000 ? 5 : 1)); else if (self.T > self.alvo) self.T = self.alvo; pinta(self.T); }
      requestAnimationFrame(laco);
    })(ultimo);
    pinta(0); document.body.classList.add('pronto');
    return self;
  }
  window.VZ = { clamp, lerp, E, seg, fmt, hash, dados, Deck, $, $$, svg, html };
})();
