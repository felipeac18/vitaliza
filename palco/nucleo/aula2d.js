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
  // (aditivo, Aula 0) duração de um passo tirada da própria fala: o n-ésimo trecho do capítulo que usa cena|passo dura D ms
  // (tempos reais quando existem); devolve a duração de cena que termina ~0,35 s antes do fim do trecho (o núcleo roda 1,25× mais
  // lento e começa 250 ms depois; com viagem, 1,6 s depois). Sem a aula no HTML (decks), devolve o valor-padrão.
  let _aula = null;
  VTZ.durFala = function (cena, passo, n, cap, def) {
    if (_aula === null) { const el = document.getElementById('dados-aula'); try { _aula = el ? JSON.parse(el.textContent) : false; } catch (e) { _aula = false; } }
    if (!_aula) return def;
    for (const c of _aula.caps) { if (cap && c.id !== cap) continue; let k = 0, ant = null;
      for (const t of c.trechos) { const viagem = ant != null && ant !== t.cena; ant = t.cena;
        if (t.cena !== cena || t.passo !== passo) continue; k++;
        if (k === n) return Math.max(900, ((t.fim_pausa - t.ini) * 1000 - (viagem ? 1600 : 0) - 600) / 1.25); }
      if (cap) break; }
    return def;
  };
  // (aditivo) apelidos de passo: reaproveitam um trecho da linha do tempo de uma cena pronta noutro capítulo, sem reescrevê-la.
  // lista = [[id, cena, passo, n, cap, [de, ate], extra?]]: o passo 'id' (ex.: 'voo@0.3.1') dura o trecho n de cap e toca, na sua
  // duração, o intervalo [início de 'de', fim de 'ate'] da cena ([de] = parado no início de 'de'; [de, 'fim'] = parado no fim; [de, f0, f1] = fração f0→f1 de 'de');
  // extra(t, f, tm) desenha por cima (f = fração do apelido).
  VTZ.apelidos = function (cena, lista) {
    const ps = cena.passos, pp = {}; ps.forEach((p) => (pp[p.id] = p)); let t0 = ps.length ? ps[ps.length - 1].fim : 0; const A = [];
    lista.forEach(([id, cid, passo, n, cap, ab, extra]) => { if (!pp[ab[0]] || (ab[1] && ab[1] !== 'fim' && typeof ab[1] !== 'number' && !pp[ab[1]])) return; const dur = VTZ.durFala(cid, passo, n, cap, 3000), p = { id, dur, ini: t0, fim: t0 + dur, ab, extra }; t0 += dur; ps.push(p); A.push(p); });
    if (!A.length) return cena;
    const lim = A[0].ini, mapa = (t) => { if (t < lim) return [t, null, 0]; const a = A.find((p) => t < p.fim) || A[A.length - 1], f = VTZ.clamp((t - a.ini) / a.dur), b0 = pp[a.ab[0]];
      const fr = typeof a.ab[1] === 'number', x = fr ? b0.ini + a.ab[1] * (b0.dur - 1) : a.ab[1] === 'fim' ? b0.fim - 1 : b0.ini, y = fr ? b0.ini + a.ab[2] * (b0.dur - 1) : a.ab.length === 1 || a.ab[1] === 'fim' ? x : pp[a.ab[1]].fim - 1; return [x + f * (y - x), a, f]; };
    const s0 = cena.seek.bind(cena), c0 = cena.caixa && cena.caixa.bind(cena), k0 = cena.cam.bind(cena), a0 = cena.ancoras && cena.ancoras.bind(cena);
    cena.seek = (t) => { const [tm, a, f] = mapa(t); s0(tm); if (a && a.extra) a.extra(t, f, tm); };
    // entre apelidos seguidos, caixa e câmera interpolam por até 1,4 s (sem corte seco); entrando por viagem, não
    const bxDe = (a, f) => { if (a.bx) return typeof a.bx === 'function' ? a.bx(f) : a.bx; const x = pp[a.ab[0]], tm = a.ab[1] === 'fim' ? x.fim - 1 : typeof a.ab[1] === 'number' ? x.ini + a.ab[2] * (x.dur - 1) : a.ab.length === 1 ? x.ini : pp[a.ab[1]].fim - 1;
      const b = c0 ? c0(tm) : null; return b ? [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z] : null; };
    const capDe = (id) => (id.split('@')[1] || '').replace(/\.\d+$/, ''), kIn = (t, a) => { const i = A.indexOf(a); return i > 0 && capDe(A[i - 1].id) === capDe(a.id) && !(VTZ.fala && VTZ.fala.viagem && VTZ.fala.passo === a.id) ? VTZ.ease.viagem(VTZ.clamp((t - a.ini) / Math.min(1400, a.dur))) : 1; };
    if (c0) cena.caixa = (t) => { const [tm, a, f] = mapa(t); if (!a) return c0(tm); const b = bxDe(a, f); if (!b) return c0(tm); const k = kIn(t, a); if (k >= 1) return AV.box(b);
      const p = bxDe(A[A.indexOf(a) - 1], 1); return AV.box(p ? b.map((v, q) => VTZ.lerp(p[q], v, k)) : b); };
    cena.cam = (t) => { const [tm, a] = mapa(t); const c = a && a.cam ? a.cam : k0(tm); if (!a) return c; const k = kIn(t, a); if (k >= 1) return c; const pa = A[A.indexOf(a) - 1];
      const pc = pa.cam || k0(pa.ab[1] === 'fim' ? pp[pa.ab[0]].fim - 1 : pp[pa.ab[0]].ini); return VTZ.mixSpec ? VTZ.mixSpec(pc, c, k) : c; };
    if (a0) cena.ancoras = (t) => a0(mapa(t)[0]);
    cena.apelido = (id) => A.find((p) => p.id === id); return cena;
  };
  // cadeado (lacuna = pergunta trancada): corpo + alça; .abre(k) levanta a alça; número gravado no corpo
  AV.cadeado = function (num, cor) {
    const g = new T.Group(), m = new T.MeshStandardMaterial({ color: cor || 0xa9b8c4, emissive: new T.Color(cor || 0xa9b8c4).multiplyScalar(0.2), roughness: 0.4, metalness: 0.1, transparent: true });
    const corpo = new T.Mesh(new T.BoxGeometry(20, 16, 7), m); corpo.position.y = 8; g.add(corpo);
    const alca = new T.Mesh(new T.TorusGeometry(6.4, 1.5, 12, 32, Math.PI), m); alca.position.y = 16; g.add(alca);
    const pe = [-6.4, 6.4].map((x) => { const p = new T.Mesh(new T.CylinderGeometry(1.5, 1.5, 4, 12), m); p.position.set(x, 16, 0); g.add(p); return p; });
    if (num != null) { const s = AV.sprite(String(num), '#0D1B2A', 9); s.position.set(0, 8, 3.8); g.add(s); }
    g.add(VTZ.sol.sombra(14)); g.abre = (k) => { alca.position.y = 16 + 6 * k; alca.rotation.y = -1.2 * Math.max(0, k - 0.5); pe.forEach((p) => (p.position.y = 16 + 6 * k)); }; g.mat = m; return g;
  };
  // painel em pé (plano XY) com textura de canvas; .pinta(k) redesenha só quando a chave muda
  AV.tela = function (w, h, px, pinta) {
    const c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(h * px);
    const tex = new T.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = T.SRGBColorSpace;
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false, side: T.DoubleSide }));
    let k0 = null; m.pinta = (k) => { if (k === k0) return; k0 = k; const x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height); pinta(x, c.width, c.height, k); tex.needsUpdate = true; };
    if (document.fonts) ['400', '600', '700', '800'].forEach((p) => document.fonts.load(p + ' 40px Archivo').then(() => { k0 = null; }));
    return m;
  };
  // (rodada 4 do resumo) etiqueta deitada no chão, legível de cima: texto (1–2 linhas) e, se 'caixa', placa clara com borda
  AV.etiqueta = function (linhas, o) {
    o = o || {}; const L = [].concat(linhas), alt = o.alt || 9, larg = o.larg || Math.max(...L.map((x) => x.length)) * alt * 0.56 + (o.caixa ? alt * 1.6 : 0), h = alt * (L.length * 1.25 + (o.caixa ? 0.9 : 0.2));
    const m = AV.tela(larg, h, 22, (x, W, H) => { const k = H / h;
      if (o.caixa) { x.fillStyle = o.fundo || '#EEF3F1'; x.strokeStyle = o.borda || '#1FD69B'; x.lineWidth = 0.5 * alt * k * 0.3; x.beginPath(); x.roundRect(4, 4, W - 8, H - 8, alt * k * 0.35); x.fill(); x.stroke(); }
      x.textAlign = o.esq ? 'left' : 'center'; x.textBaseline = 'middle';
      L.forEach((t, i) => { x.fillStyle = i ? (o.cor2 || (o.caixa ? '#3A4C5E' : '#A9B8C4')) : (o.cor || (o.caixa ? '#07111C' : '#EEF3F1')); x.font = `${i ? 600 : 800} ${Math.round(alt * k * (i ? 0.78 : 1))}px Archivo, sans-serif`;
        x.fillText(t, o.esq ? alt * k * 0.4 : W / 2, H / 2 + (i - (L.length - 1) / 2) * alt * k * 1.2); }); });
    m.rotation.x = -Math.PI / 2; m.position.y = 1; m.pinta(1); m.desenha = () => m.pinta(Math.random()); return m;
  };
  // população própria da cena (ex.: contas que não pagam): pelotão preso ao grupo da cena (coordenadas LOCAIS; some com a cena)
  AV.pelotao = function (ctx, n) {
    const P = VTZ.Pelotao(ctx.mundo, n, { ordem: 1 }); ctx.mundo.cena.remove(P.pts); ctx.grupo.add(P.pts); P.ordem(new Float32Array(n));
    P.pts.userData.P = P; // medir (aula.js) acha os pontos próprios da cena
    P.sync = (ref) => { if (ref) { P.u.uPx.value = ref.u.uPx.value; P.u.uFogD.value = ref.u.uFogD.value; } }; return P;
  };
})();
