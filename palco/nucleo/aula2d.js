/* aula2d.js · peças 2D para cenas de vídeo-aula (só no build de aula). Tudo função pura de t: a cena calcula u ∈ [0,1] por passo
   e chama D.mostra/D.pos/D.txt. O palco 2D ocupa a área do palco do quadro (x 72–1300, y 150–980); a coluna e o topo são do núcleo. */
(function () {
  const VTZ = window.VTZ;
  VTZ.d2 = function (ctx, opt) {
    opt = opt || {};
    const raiz = document.createElement('div'); raiz.className = 'a2d' + (opt.cls ? ' ' + opt.cls : ''); ctx.el.appendChild(raiz);
    const NS = 'http://www.w3.org/2000/svg';
    const D = {
      raiz, W: 1228, H: 830,
      el(html, css, cls) { const e = document.createElement('div'); e.className = 'a2d-el ' + (cls || ''); e.innerHTML = html || ''; Object.assign(e.style, css || {}); raiz.appendChild(e); return e; },
      svg(css) { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 1228 830'); s.setAttribute('class', 'a2d-svg'); Object.assign(s.style, css || {}); raiz.appendChild(s); return s; },
      no(pai, tag, at) { const e = document.createElementNS(NS, tag); for (const k in at || {}) e.setAttribute(k, at[k]); pai.appendChild(e); return e; },
      // entrada: opacidade + deslize (dy px) com 'chegada'; a = 0 some (visibility hidden para não pesar na QA)
      mostra(e, a, dy, dx) { a = VTZ.clamp(a); e.style.opacity = a.toFixed(3); e.style.visibility = a > 0.005 ? 'inherit' : 'hidden';
        const k = 1 - VTZ.ease.chegada(a); e.style.translate = ((dx || 0) * k).toFixed(1) + 'px ' + ((dy == null ? 16 : dy) * k).toFixed(1) + 'px'; },
      pos(e, x, y) { e.style.left = x.toFixed(1) + 'px'; e.style.top = y.toFixed(1) + 'px'; },
      txt(e, s) { if (e.__t !== s) { e.__t = s; e.innerHTML = s; } },
      // contagem de um número até v com fmt(v)
      conta(e, v, u, fmt) { D.txt(e, fmt(v * VTZ.ease.contagem(u))); },
      // grade de pessoinhas (n×m) em DOM: devolve a lista de spans para colorir
      grade(n, cols, x, y, passo, cls) { const g = D.el('', { left: x + 'px', top: y + 'px' }, 'a2d-grade ' + (cls || '')); const ps = [];
        for (let i = 0; i < n; i++) { const p = document.createElement('i'); p.style.left = (i % cols) * passo + 'px'; p.style.top = Math.floor(i / cols) * passo * 1.25 + 'px'; g.appendChild(p); ps.push(p); }
        g.ps = ps; return g; },
    };
    return D;
  };
  // passos com duração: [['id', ms], ...] → lista no formato do núcleo
  VTZ.mkPassos = function (lista) { let t0 = 0; return lista.map(([id, dur]) => { const p = { id, dur, ini: t0 }; t0 += dur; p.fim = t0; return p; }); };
  // fase de um passo: devolve u do passo atual e se já passou (útil para 'acumular, não esconder')
  VTZ.ja = (t, p) => (p ? VTZ.clamp((t - p.ini) / Math.max(1, p.dur)) : 0);
})();
/* VTZ.av · ajudas para cenas 3D de vídeo (VTZ.cenasAula.<id>, arquivos scenes/v_<id>.js) */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenasAula = VTZ.cenasAula || {};
  const AV = (VTZ.av = {});
  AV.box = (a) => new T.Box3(new T.Vector3(a[0], a[1], a[2]), new T.Vector3(a[3], a[4], a[5]));
  // caixa do passo atual (p.bx = [x0,y0,z0,x1,y1,z1] local), interpolada da anterior no início do passo (não ao entrar por viagem)
  AV.caixa = function (t, passos) {
    let i = 0; for (let j = 0; j < passos.length; j++) if (t >= passos[j].ini) i = j;
    const bx = (j) => { for (let q = j; q >= 0; q--) if (passos[q].bx) return typeof passos[q].bx === 'function' ? passos[q].bx(t) : passos[q].bx; return null; };
    const b = bx(i); if (!b) return null;
    const a = i > 0 ? bx(i - 1) : null, p = passos[i];
    if (!a || a === b || (VTZ.fala && VTZ.fala.viagem && VTZ.fala.passo === p.id)) return AV.box(b);
    const k = VTZ.ease.viagem(VTZ.clamp((t - p.ini) / Math.min(1400, p.dur)));
    return AV.box(b.map((v, q) => VTZ.lerp(a[q], v, k)));
  };
  // spec de câmera do passo atual (p.cam), misturada como camMix
  AV.cam = (t, passos, base) => VTZ.camMix([base], t, passos);
  // texto 3D (sprite) para marcas que fazem parte do objeto ("?", números de pino); não é rótulo
  AV.sprite = function (txt, cor, alt) {
    const L = Math.max(1, txt.length), Wc = L <= 2 ? 256 : 128 * L; const c = document.createElement('canvas'); c.width = Wc; c.height = 256; const x = c.getContext('2d');
    x.fillStyle = cor || '#EEF3F1'; x.font = '800 190px Archivo, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(txt, Wc / 2, 136);
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace;
    const s = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, fog: false })); s.scale.set((alt || 10) * Wc / 256, alt || 10, 1);
    if (document.fonts) document.fonts.ready.then(() => { x.clearRect(0, 0, Wc, 256); x.fillText(txt, Wc / 2, 136); tex.needsUpdate = true; });
    return s;
  };
  // rótulo DOM preso ao 3D (≤ 2 por passo): devolve {e, vis(a, texto)}
  AV.placa = function (ctx, nome, cls) {
    const e = document.createElement('div'); e.className = 'placa ' + (cls || ''); e.dataset.ancora = nome; ctx.el.appendChild(e);
    return { e, vis(a, txt) { e.style.opacity = a; e.style.visibility = a > 0.01 ? 'inherit' : 'hidden'; if (txt != null) VTZ.txt(e, txt); } };
  };
  // 100 pessoinhas em grade 10×10 no quadro q (índices base..base+99), canto (x0,z0), passo p
  AV.grade = function (q, base, x0, z0, p, cor, tam) { for (let k = 0; k < 100; k++) q.p(base + k, x0 + (k % 10) * p, 0, z0 + Math.floor(k / 10) * p * 1.15).c(base + k, cor).t(base + k, tam || 5, 2); return q; };
  AV.sumir = function (q, de, ate) { for (let i = de; i < ate; i++) q.t(i, 0, 2); return q; };
})();
