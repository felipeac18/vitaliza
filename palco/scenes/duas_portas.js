/* duas_portas.js · Slide 1. O espectador entende: "de cada 100 assinantes, 6,6 saem por mês; de cada 100 que saem,
   67 saem pela loja, onde a Vitaliza não tem tela para reagir".
   Mapeamento: 1a · 1 pessoinha = 1 assinante em cada 100 (grade 10 × 10); coral = sai no mês; contorno coral = a fração (0,6).
   1b · zoom em quem sai: 1 pessoinha = 1% das saídas de jun–set; porta acesa = site (a tela de cancelar vê);
   porta escura = loja (passam apagadas e só ficam coral depois: o aviso chega depois). Blocos finais: comprimento = quantos. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.duas_portas = function (ctx) {
    const P = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, n = P.n, E = VTZ.EST;
    const passos = [{ id: 'churn', dur: 2400 }, { id: 'portas', dur: 3000 }, { id: 'custo', dur: 900 }, { id: 'pergunta', dur: 700 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const churn = VTZ.num('deriv.churn_por_100', 6.6), nSite = Math.round(VTZ.num('deriv.saidas_icones_site', 33));
    const inteiros = Math.floor(churn), frac = churn - inteiros > 0.25;
    const TAM = 5.2, ESP = 7.5, X0 = -150, Z0 = -34;
    // multidão 10 × 10 (slots 0–99); quem sai = os primeiros da frente à direita
    const ordemMult = []; for (let r = 9; r >= 0; r--) for (let c = 9; c >= 0; c--) ordemMult.push(r * 10 + c);
    const sai = ordemMult.slice(0, inteiros + (frac ? 1 : 0));
    const posM = (k) => [X0 + (k % 10) * ESP, 0, Z0 + Math.floor(k / 10) * ESP];
    const mk = () => { const q = VTZ.Q(n); for (let i = 0; i < n; i++) { q.t(i, 0, 2); q.c(i, E.neutro.c); } return q; };
    const q0 = mk(), q1 = mk(), q2 = mk(), q3 = mk(), q4 = mk(), q5 = mk(), q6 = mk();
    for (let k = 0; k < 100; k++) {
      const p = posM(k);
      for (const q of [q0, q1, q2, q3, q4, q5, q6]) q.p(k, p[0], p[1], p[2]);
      q0.t(k, 0, 2); q1.t(k, TAM, 2); q2.t(k, TAM, 2); q3.t(k, TAM, 2);
      const j = sai.indexOf(k);
      if (j >= 0) {
        const parcial = frac && j === sai.length - 1;
        q2.c(k, E.saiu.c).t(k, TAM, parcial ? 4 : 2); q3.c(k, E.saiu.c).t(k, TAM, parcial ? 4 : 2);
        q3.p(k, p[0] + 22, p[1], p[2]);
        q4.p(k, p[0] + 22, p[1], p[2]).c(k, E.saiu.c).t(k, 0, 2);
      }
    }
    // saídas (slots 100–199): nascem em quem saiu, fazem fila diante das portas e passam
    const PS = { site: [-10, -36], loja: [-10, 30] };
    for (let k = 0; k < 100; k++) {
      const i = 100 + k, site = k < nSite, origem = posM(sai[k % sai.length]);
      const kk = site ? k : k - nSite, porta = site ? PS.site : PS.loja;
      for (const q of [q0, q1, q2, q3]) q.p(i, origem[0] + 22, 0, origem[2]).t(i, 0, 2);
      q4.p(i, origem[0] + 22, 0, origem[2]).c(i, site ? E.saiu.c : E.apagado.c).t(i, TAM * 0.8, 2);
      // fila: 5 colunas paralelas antes da porta
      q5.p(i, porta[0] - 18 - Math.floor(kk / 5) * 5.2, 0, porta[1] - 10 + (kk % 5) * 5).c(i, site ? E.saiu.c : E.apagado.c).t(i, TAM * 0.8, 2);
      // bloco depois da porta: 10 por fileira (comprimento = quantos)
      q6.p(i, porta[0] + 22 + (kk % 10) * 6.2, 0, porta[1] - 14 + Math.floor(kk / 10) * 6.2).c(i, E.saiu.c).t(i, TAM * 0.8, 2);
    }
    VTZ.noMundo(ctx, q0, q1, q2, q3, q4, q5, q6);
    const ord = new Float32Array(n); for (let i = 0; i < n; i++) ord[i] = i < 100 ? ordemMult.indexOf(i) / 100 : ((i - 100) % 67) / 67;
    // portas: site acesa (moldura clara), loja escura
    const pSite = S.vidro(26, 26, VTZ.COR.texto), pLoja = S.vidro(46, 26, VTZ.COR.apagado);
    pSite.position.set(PS.site[0] + 2, 0, PS.site[1] + 0); pLoja.position.set(PS.loja[0] + 2, 0, PS.loja[1] + 0); g.add(pSite, pLoja);
    const cams = {
      multidao: { alvo: [X0 + 40, 4, Z0 + 32], elev: 30, azim: -6, dist: 300, fov: 32, jx: 0.34, jy: 0.62 },
      portas: { alvo: [20, 4, 0], elev: 30, azim: -34, dist: 330, fov: 32, jx: 0.33, jy: 0.64 },
    };
    passos[0].cam = cams.multidao; passos[1].cam = cams.portas;
    const ordem = { icones: ord };
    return {
      id: 'duas_portas', prova: '2 em cada 3 saídas passam por uma porta onde não há tela para reagir.', passos, ordem,
      cam: (t) => VTZ.camMix([cams.multidao], t, passos),
      entrada: () => ({ icones: q0 }), saida: () => ({ icones: q6 }),
      seek(t) {
        P.ordem(ord); P.alfa(1); P.u.uAditivo.value = 0; P.u.uRespiro.value = 0;
        const c = u(t, 'churn', 'linear'), p = u(t, 'portas', 'linear');
        if (p > 0) {
          if (p < 0.22) { P.u.uSpread.value = 0.3; P.par(q3, q4, VTZ.ease.viagem(p / 0.22), p / 0.22, 0); }
          else if (p < 0.5) { P.u.uSpread.value = 0.4; const m = (p - 0.22) / 0.28; P.par(q4, q5, m, m, 6); }
          else { P.u.uSpread.value = 0.5; const m = (p - 0.5) / 0.5; P.par(q5, q6, m, VTZ.clamp((m - 0.35) / 0.65), 0); }
        } else if (c < 0.3) { P.u.uSpread.value = 0.5; P.par(q0, q1, 1, c / 0.3, 0); }
        else if (c < 0.65) { P.u.uSpread.value = 0.2; const m = (c - 0.3) / 0.35; P.par(q1, q2, 1, m, 0); }
        else { P.u.uSpread.value = 0.3; const m = (c - 0.65) / 0.35; P.par(q2, q3, m, 1, 4); }
        const a = VTZ.clamp((p - 0.3) / 0.2);
        S.alfa(pSite, a); S.alfa(pLoja, a);
      },
      ancoras(t) {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        return { mult: w(X0 + 34, 14, Z0 - 6), site: w(PS.site[0] + 2, 34, PS.site[1]), loja: w(PS.loja[0] + 2, 34, PS.loja[1] + 6),
          bSite: w(PS.site[0] + 82, 10, PS.site[1] - 2), bLoja: w(PS.loja[0] + 82, 10, PS.loja[1] + 10) };
      },
      dom(tl, c) {
        // linha do churn (2D) desenhada a partir da série mensal
        const svg = c.el.querySelector('#churn-linha'); if (!svg) return;
        const s = c.dados.series.churn, W = 600, H = 210, mx = (i) => 20 + (i / (s.length - 1)) * (W - 40);
        const lo = 0.03, hi = 0.09, my = (v) => H - 20 - ((v - lo) / (hi - lo)) * (H - 40);
        const pth = svg.querySelector('[data-l]');
        pth.setAttribute('d', s.map((x, i) => (i ? 'L' : 'M') + mx(i).toFixed(1) + ' ' + my(x.churn).toFixed(1)).join(' '));
        const m25 = VTZ.num('base.churn_medio_2025'), m26 = VTZ.num('base.churn_medio_2026');
        const i25 = s.filter((x) => x.mes < '2026').length;
        const l25 = svg.querySelector('[data-m25]'), l26 = svg.querySelector('[data-m26]'), pk = svg.querySelector('[data-pico]');
        l25.setAttribute('x1', mx(0)); l25.setAttribute('x2', mx(i25 - 1)); l25.setAttribute('y1', my(m25)); l25.setAttribute('y2', my(m25));
        l26.setAttribute('x1', mx(i25)); l26.setAttribute('x2', mx(s.length - 1)); l26.setAttribute('y1', my(m26)); l26.setAttribute('y2', my(m26));
        let ip = 0; s.forEach((x, i) => { if (x.churn > s[ip].churn) ip = i; });
        pk.setAttribute('cx', mx(ip)); pk.setAttribute('cy', my(s[ip].churn));
        const tp = svg.querySelector('[data-pico-t]'); tp.setAttribute('x', mx(ip) - 8); tp.setAttribute('y', my(s[ip].churn) - 16);
      },
    };
  };
})();
