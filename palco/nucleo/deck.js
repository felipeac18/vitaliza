/* deck.js · linha do tempo global (slides + viagens), navegação por planos e consumidores do mesmo seek (§2.6, §7.3).
   Segmentos: [pré-rolagem do slide 0][slide 0][viagem 0→1][slide 1]…  VTZ.seek(T) define tudo. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const VIAGEM = 1600;

  function b64(id) {
    const el = document.getElementById(id); if (!el) return null;
    const s = atob(el.textContent.trim()), u = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
    return u.buffer;
  }
  VTZ.carregarDados = function () {
    const series = JSON.parse(document.getElementById('dados-series').textContent);
    const N = JSON.parse(document.getElementById('dados-numeros').textContent);
    const d = { series, N };
    const bc = b64('dados-carteira');
    if (bc) {
      const n = series.carteira.n, c = { n, score: new Float32Array(bc, 0, n) };
      series.carteira.campos.forEach((k, j) => { c[k] = new Uint8Array(bc, 4 * n + j * n, n); });
      d.carteira = c;
    }
    const bt = b64('dados-teste');
    if (bt) {
      const n = series.teste.n;
      d.teste = { n, score: new Float32Array(bt, 0, n), peso: new Float32Array(bt, 4 * n, n), shap: new Float32Array(bt, 8 * n, n),
        rotulo: new Uint8Array(bt, 12 * n, n), publico: new Uint8Array(bt, 13 * n, n), grupo: new Uint8Array(bt, 14 * n, n) };
    }
    return d;
  };
  /* número com fallback visível (o build já lista as chaves faltantes) */
  VTZ.num = (k, def) => { const v = VTZ.dados && VTZ.dados.N[k]; return v == null ? def : v; };

  VTZ.Deck = function (raiz, canvas, opt) {
    const dados = (VTZ.dados = VTZ.carregarDados());
    const secoes = [...raiz.querySelectorAll('section.slide')];
    let mundo = null, P = {};
    try {
      mundo = VTZ.Mundo(canvas, { paradas: opt.paradas, vertice: opt.vertice, extras: opt.extras, grade: opt.grade, passo: opt.passo });
      if (dados.carteira) P.carteira = VTZ.Pelotao(mundo, dados.carteira.n, { ordem: 2 });
      if (dados.teste) P.teste = VTZ.Pelotao(mundo, dados.teste.n, { ordem: 3 });
      P.icones = VTZ.Pelotao(mundo, 220, { ordem: 4 });
      const rank = (sc, n) => { const ix = [...Array(n).keys()].sort((a, b) => sc[b] - sc[a]); const o = new Float32Array(n); ix.forEach((i, k) => { o[i] = k / n; }); return o; };
      if (P.carteira) P.carteira.ordemPadrao = rank(dados.carteira.score, dados.carteira.n);
      if (P.teste) P.teste.ordemPadrao = rank(dados.teste.score, dados.teste.n);
      P.icones.ordemPadrao = Float32Array.from({ length: 220 }, (_, i) => (i % 100) / 100);
    } catch (e) { console.warn('sem WebGL', e); mundo = null; }

    // monta slides e cenas
    const slides = secoes.map((el, i) => {
      const nomeCena = el.dataset.cena || 'plano2d';
      const ctx = { mundo, P, dados, N: dados.N, el, parada: +(el.dataset.parada || i), i, grupo: mundo ? new T.Group() : null };
      if (mundo) { const o = mundo.paradas[ctx.parada] || mundo.paradas[0]; ctx.grupo.position.copy(o); ctx.origem = o; mundo.cena.add(ctx.grupo); }
      let cena;
      const fab = (document.body.classList.contains('aula') && VTZ.cenasAula && VTZ.cenasAula[nomeCena]) || VTZ.cenas[nomeCena] || VTZ.cenas.plano2d;
      try { cena = fab(ctx); } catch (e) { console.error('cena', nomeCena, e); cena = VTZ.cenas.plano2d(ctx); }
      // durações vindas do HTML (data-passos="a:900,b:1200") sobrescrevem
      if (el.dataset.passos) {
        const pp = el.dataset.passos.split(',').map((s) => { const [id, d] = s.split(':'); return { id: id.trim(), dur: +d }; });
        if (!cena.passos || cena.generico) cena.passos = pp;
      }
      let t = 0; const ini = {};
      cena.passos.forEach((p) => { ini[p.id] = t; p.ini = t; t += p.dur; p.fim = t; });
      ctx.inicio = (id) => (ini[id] == null ? 0 : ini[id]);
      ctx.fim = (id) => { const p = cena.passos.find((x) => x.id === id); return p ? p.fim : 0; };
      const s = { i, el, ctx, cena, dur: t, tl: VTZ.tl(), id: el.id || 's' + i, rotulo: el.dataset.rotulo || el.id };
      montarDOM(s);
      if (cena.dom) cena.dom(s.tl, ctx);
      return s;
    });

    // linha do tempo global
    const seg = []; let Tt = 0;
    seg.push({ tipo: 'pre', s: 0, ini: Tt, dur: 900 }); Tt += 900;
    slides.forEach((s, i) => {
      if (i > 0) { seg.push({ tipo: 'viagem', a: i - 1, b: i, ini: Tt, dur: VIAGEM }); Tt += VIAGEM; }
      s.T0 = Tt; seg.push({ tipo: 'slide', s: i, ini: Tt, dur: s.dur }); Tt += s.dur;
      s.repousos = s.cena.passos.map((p) => s.T0 + p.fim);
    });
    const repousos = []; slides.forEach((s, i) => s.repousos.forEach((r, j) => repousos.push({ T: r, s: i, p: j })));
    const Ttotal = Tt;

    function montarDOM(s) {
      const tl = s.tl, el = s.el, ctx = s.ctx;
      [...el.querySelectorAll('.cab > *')].forEach((e, k) => { tl.de(e, 'opacidade', 0, 1, { em: -700 + k * 90, dur: 700 }).de(e, 'y', 18, 0, { em: -700 + k * 90, dur: 700 }); });
      el.querySelectorAll('.rodape').forEach((e) => tl.de(e, 'opacidade', 0, 1, { em: -250, dur: 300, ease: 'linear' }));
      el.querySelectorAll('[data-passo]').forEach((e) => {
        const em = ctx.inicio(e.dataset.passo) + +(e.dataset.atraso || 0), dur = +(e.dataset.dur || 700), fx = e.dataset.fx || 'sobe';
        if (fx === 'clip') tl.de(e, 'clip', 0, 1, { em, dur, ease: 'varredura' });
        else if (fx === 'clipY') tl.de(e, 'clipY', 0, 1, { em, dur, ease: 'chegada' });
        else if (fx === 'traco') tl.de(e, 'traco', 0, 1, { em, dur, ease: 'varredura' });
        else if (fx === 'escala') tl.de(e, 'escala', 0.9, 1, { em, dur }).de(e, 'opacidade', 0, 1, { em, dur: dur * 0.6 });
        else if (fx === 'fade') tl.de(e, 'opacidade', 0, 1, { em, dur, ease: 'linear' });
        else tl.de(e, 'opacidade', 0, 1, { em, dur }).de(e, 'y', 16, 0, { em, dur });
        if (fx !== 'traco' && fx !== 'escala' && fx !== 'sobe' && fx !== 'fade') tl.de(e, 'opacidade', 0, 1, { em, dur: 200, ease: 'linear' });
      });
      el.querySelectorAll('[data-esmaece]').forEach((e) => {
        tl.de(e, 'opacidade', 1, 0.3, { em: ctx.inicio(e.dataset.esmaece), dur: 400, ease: 'linear' });
      });
      el.querySelectorAll('[data-ate]').forEach((e) => {
        const em = ctx.inicio(e.dataset.ate); tl.de(e, 'opacidade', 1, 0, { em, dur: 300, ease: 'saida' });
      });
      el.querySelectorAll('[data-conta]').forEach((e) => {
        const dono = e.closest('[data-passo]'); let em = dono ? ctx.inicio(dono.dataset.passo) + +(dono.dataset.atraso || 0) : -500;
        if (e.dataset.passo) em = ctx.inicio(e.dataset.passo) + +(e.dataset.atraso || 0);
        em += +(e.dataset.contaAtraso || 0);
        const fmt = { dec: +(e.dataset.dec || 0), pre: e.dataset.pre || '', suf: e.dataset.suf || '', div: e.dataset.div ? +e.dataset.div : 0 };
        const v = +e.dataset.v; if (!isFinite(v)) return;
        const passo = e.dataset.passo || (dono && dono.dataset.passo), lim = passo ? ctx.fim(passo) - em : 900;
        tl.de(e, 'num', e.dataset.de != null ? +e.dataset.de : 0, v, { em, dur: Math.max(150, Math.min(+(e.dataset.contaDur || 900), lim)), ease: 'contagem', fmt });
      });
    }

    // estado de tela
    let W = 1920, H = 1080, esc = 1;
    const palco = raiz;
    function layout() {
      const vw = window.innerWidth, vh = window.innerHeight;
      esc = Math.min(vw / 1920, vh / 1080); W = 1920 * esc; H = 1080 * esc;
      const ox = (vw - W) / 2, oy = (vh - H) / 2;
      palco.style.transform = `translate(${ox}px,${oy}px) scale(${esc})`;
      canvas.style.left = ox + 'px'; canvas.style.top = oy + 'px'; canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
      const poster = document.getElementById('poster-fundo'); if (poster) Object.assign(poster.style, { left: ox + 'px', top: oy + 'px', width: W + 'px', height: H + 'px' });
      if (mundo) { mundo.resize(W, H, Math.min(window.devicePixelRatio || 1, deck.dprMax)); for (const k in P) P[k].atualizarPx(); }
    }

    const deck = {
      slides, seg, repousos, Ttotal, mundo, P, dados, dprMax: 2, relogio: 0, relogioFixo: null, T: 0, alvo: 0, nivel: mundo ? 0 : 3,
      layout,
      seek(Tg) {
        Tg = Math.max(0, Math.min(Ttotal, Tg)); deck.T = Tg;
        let sg = seg[seg.length - 1];
        for (const x of seg) if (x.tipo === 'viagem' ? Tg < x.ini + x.dur : Tg <= x.ini + x.dur) { sg = x; break; }
        const u = Tg - sg.ini, rel = deck.relogioFixo != null ? deck.relogioFixo : deck.relogio;
        if (mundo) { mundo.cena.fog.density = 0.0011; if (mundo.cam.far !== 4000) { mundo.cam.far = 4000; mundo.cam.updateProjectionMatrix(); } mundo.tempo.value = rel; for (const k in P) P[k].u.uRespiro.value = deck.nivel >= 2 ? 0 : 1; }
        const ativos = new Set();
        if (sg.tipo === 'pre' || sg.tipo === 'slide') ativos.add(sg.s); else { ativos.add(sg.a); ativos.add(sg.b); }
        slides.forEach((s, i) => {
          const on = ativos.has(i);
          s.el.classList.toggle('ativo', on);
          if (s.ctx.grupo) s.ctx.grupo.visible = on;
        });
        if (mundo) for (const k in P) P[k].esconder();
        if (sg.tipo === 'pre' || sg.tipo === 'slide') {
          const s = slides[sg.s], t = sg.tipo === 'pre' ? 0 : u;
          s.tl.seek(sg.tipo === 'pre' ? u - sg.dur : t);
          s.el.style.opacity = 1; s.el.style.transform = '';
          if (mundo) {
            for (const k in P) P[k].semCortes();
            s.cena.seek(t);
            const c = mundo.posCam(s.cena.cam(t), s.ctx.parada);
            mundo.porCam(c, deck.nivel >= 2 ? 0 : 3 * Math.sin((2 * Math.PI * rel) / 47000));
            progresso(sg.s, 0); mundo.uRota.uAlfa.value = s.el.dataset.rota ? +s.el.dataset.rota : 0.22;
          }
          ancorar(s, t);
        } else {
          const A = slides[sg.a], B = slides[sg.b];
          A.tl.seek(A.dur); B.tl.seek(u - VIAGEM);
          const fa = VTZ.clamp(u / 300);
          A.el.style.opacity = (1 - VTZ.ease.saida(fa)).toFixed(3); A.el.style.transform = `translateX(${(-24 * fa).toFixed(1)}px)`;
          B.el.style.opacity = 1; B.el.style.transform = '';
          if (mundo) {
            for (const k in P) P[k].semCortes();
            A.cena.seek(A.dur); B.cena.seek(0);
            const fadeA = 1 - VTZ.clamp((u - 300) / 600), fadeB = VTZ.clamp((u - 700) / 700);
            if (A.cena.alfaGrupo) A.cena.alfaGrupo(fadeA); else VTZ.sol.alfa(A.ctx.grupo, fadeA);
            if (B.cena.alfaGrupo) B.cena.alfaGrupo(fadeB); else VTZ.sol.alfa(B.ctx.grupo, fadeB);
            for (const k in P) { P[k].esconder(); P[k].semCortes(); }
            const sa = A.cena.saida ? A.cena.saida() : {}, eb = B.cena.entrada ? B.cena.entrada() : {};
            const mix = VTZ.clamp(u / VIAGEM);
            for (const k in P) {
              const qa = sa[k], qb = eb[k], p = P[k];
              p.u.uSpread.value = 0.44;
              if (qa && qb) { p.ordem((A.cena.ordem && A.cena.ordem[k]) || p.ordemPadrao); p.par(qa, qb, mix, mix, 60); p.alfa(1); }
              else if (qa) { p.parado(qa); p.alfa(1 - VTZ.clamp(u / 700)); }
              else if (qb) { p.parado(qb); p.alfa(VTZ.clamp((u - 800) / 800)); }
            }
            const ca = mundo.posCam(A.cena.cam(A.dur), A.ctx.parada), cb = mundo.posCam(B.cena.cam(0), B.ctx.parada);
            const uc = VTZ.ease.viagem(VTZ.clamp((u - 150) / (VIAGEM - 400)));
            const c = mundo.interpCam(ca, cb, uc, A.ctx.parada !== B.ctx.parada);
            mundo.porCam(c, 0);
            progresso(sg.a, uc); mundo.uRota.uAlfa.value = 0.22 + 0.6 * Math.sin(Math.PI * uc);
          }
          ancorar(A, A.dur); ancorar(B, 0);
        }
        if (deck.aoSeek) deck.aoSeek(sg);
      },
      render() { if (mundo && deck.nivel < 3) mundo.render(); },
      /* navegação */
      indiceRepouso(Tg) { let k = -1; repousos.forEach((r, i) => { if (r.T <= Tg + 0.5) k = i; }); return k; },
      avancar() {
        if (Math.abs(deck.T - deck.alvo) > 1) { deck.T = deck.alvo; return; }
        const k = deck.indiceRepouso(deck.T); if (k < repousos.length - 1) deck.alvo = repousos[k + 1].T;
      },
      voltar() {
        if (Math.abs(deck.T - deck.alvo) > 1) { deck.T = deck.alvo; return; }
        const k = deck.indiceRepouso(deck.T - 1); deck.alvo = k >= 0 ? repousos[k].T : 0;
      },
      irSlide(i, ultimo) {
        const s = slides[Math.max(0, Math.min(slides.length - 1, i))];
        if (ultimo) { deck.T = deck.alvo = s.repousos[s.repousos.length - 1]; }
        else { deck.T = s.T0; deck.alvo = s.repousos[0]; }
      },
      irPara(i, p) { const s = slides[i]; deck.T = deck.alvo = p == null ? s.repousos[s.repousos.length - 1] : s.repousos[Math.min(p, s.repousos.length - 1)]; deck.seek(deck.T); },
      atual() { const k = Math.max(0, deck.indiceRepouso(deck.T)); return repousos[k] || { s: 0, p: 0 }; },
    };

    function progresso(i, u) {
      if (!mundo) return;
      const n = mundo.nPrincipais; const pi = Math.min(slides[i].ctx.parada, n - 1);
      mundo.uRota.uProg.value = Math.min(1, (pi + u) / Math.max(1, n - 1)) + 0.001;
    }
    function ancorar(s, t) {
      const els = s.el.querySelectorAll('[data-ancora]'); if (!els.length || !mundo || !s.cena.ancoras) return;
      const a = s.cena.ancoras(t) || {};
      els.forEach((e) => {
        const v = a[e.dataset.ancora]; if (!v) return;
        const p = mundo.projetar(v); const dx = +(e.dataset.dx || 0), dy = +(e.dataset.dy || 0);
        e.style.left = (p.x + dx).toFixed(1) + 'px'; e.style.top = (p.y + dy).toFixed(1) + 'px';
      });
    }
    VTZ.deck = deck;
    VTZ.seek = (Tg) => { deck.seek(Tg); deck.render(); };
    return deck;
  };

  /* cena genérica para slides 2D: pelotão estacionado ao fundo, câmera parada na parada */
  VTZ.cenas.plano2d = function (ctx) {
    return {
      id: 'plano2d', generico: true, prova: '', passos: [{ id: 'repouso', dur: 600 }],
      cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -18, dist: 700, fov: 32 }),
      seek() {},
    };
  };
})();
