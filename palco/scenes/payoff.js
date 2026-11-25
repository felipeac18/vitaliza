/* payoff.js · vídeo 3.4. O espectador entende: "não sabemos resgate, persistência e efeito extra; cada corte dá um lucro em cada cenário;
   cada critério lê a mesma grade de um jeito e escolhe um corte diferente; o 0,30 é argumento (Laplace e arrependimento no platô), e
   com a opção 'sem cupom' o pessimista não usaria cupom".
   Mapeamento: grade de pilares = matriz de payoff (linha = corte, coluna = cenário; altura = lucro do cupom sobre o desafio por ciclo,
   verde acima do zero, coral abaixo; 1 u = R$ 300) · dados girando = as 3 incertezas · lâmpada acesa = critério ativo; pilar aceso =
   o que o critério olha em cada linha; moldura Sol = linha escolhida · Laplace: a linha achata na média · arrependimento: altura vira
   distância até o melhor corte daquele cenário (seta) · mini-curva = lucro × corte com o platô sombreado. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenas.payoff = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, M = ctx.dados.series.payoff_matriz || { cortes: [0.2, 0.25, 0.3, 0.4], estados: [], v: [[], [], [], []] };
    const passos = VTZ.mkPassos([['matriz.1', 2600], ['matriz.2', 3200], ['matriz.3', 1800], ['maximin', 3000], ['maximax', 3000], ['laplace', 3000], ['regret.1', 3000], ['regret.2', 2600],
      ['regret.3', 2800], ['recomendacao', 2400], ['sem_cupom.1', 2800], ['sem_cupom.2', 2400]]), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const nc = M.estados.length || 27, nr = M.cortes.length, H = 1 / 300, Y0 = 40, XC = (j) => -117 + j * 9, ZR = (r) => -45 + r * 30;
    const esc = { maximin: VTZ.num('payoff.criterios.maximin.escolha', 0.4), maximax: VTZ.num('payoff.criterios.maximax.escolha', 0.2), laplace: VTZ.num('payoff.criterios.laplace.escolha', 0.3),
      regret: VTZ.num('payoff.criterios.minimax_regret.escolha', 0.25), rec: VTZ.num('payoff.recomendacao.corte', 0.3), lo: VTZ.num('threshold.cupom.faixa.lo', 0.255), hi: VTZ.num('threshold.cupom.faixa.hi', 0.38) };
    const rowOf = (c) => M.cortes.findIndex((x) => Math.abs(x - c) < 1e-6);
    const melhor = [...Array(nc).keys()].map((j) => Math.max(0, ...M.v.map((r) => r[j])));
    const media = M.v.map((r) => r.reduce((a, b) => a + b, 0) / r.length);
    const mat = (cor) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.12), roughness: 0.45, transparent: true });
    const mesa = new T.Group(); mesa.position.y = Y0; g.add(mesa);
    const zero = new T.Mesh(new T.BoxGeometry(260, 0.4, 150), new T.MeshStandardMaterial({ color: C.borda, transparent: true, opacity: 0.55 })); zero.position.set(0, 0, 15); mesa.add(zero);
    const pil = M.v.map((r, i) => r.map((v, j) => { const m = new T.Mesh(new T.BoxGeometry(6, 1, 6).translate(0, 0.5, 0), mat(C.vital)); m.position.set(XC(j), 0, ZR(i)); mesa.add(m); return m; }));
    const semC = [...Array(nc).keys()].map((j) => { const m = new T.Mesh(new T.BoxGeometry(6, 0.8, 6), mat(C.apagado)); m.position.set(XC(j), 0.4, ZR(nr)); mesa.add(m); return m; });
    const moldura = new T.Mesh(new T.BoxGeometry(256, 2, 22), new T.MeshBasicMaterial({ color: C.sol, transparent: true, opacity: 0.35, depthWrite: false })); mesa.add(moldura);
    const rot = M.cortes.map((c, i) => { const s = AV.sprite(VTZ.fmtNum(c, { dec: 2 }), '#EEF3F1', 9); s.position.set(-136, 4, ZR(i)); mesa.add(s); return s; });
    const rotS = AV.sprite('sem cupom', '#A9B8C4', 8); rotS.position.set(-150, 4, ZR(nr)); mesa.add(rotS);
    const crit = ['maximin', 'maximax', 'laplace', 'regret'], nomes = ['Maximin', 'Maximax', 'Laplace', 'Arrep.'];
    const lamp = crit.map((k, j) => { const gr = new T.Group(); gr.position.set(-90 + j * 60, 75, -70); mesa.add(gr); const b = new T.Mesh(new T.SphereGeometry(5, 18, 12), new T.MeshStandardMaterial({ color: C.sol, emissive: new T.Color(C.sol), emissiveIntensity: 0 }));
      gr.add(b); const s = AV.sprite(nomes[j], '#EEF3F1', 7); s.position.y = 12; gr.add(s); return { gr, b }; });
    const dados = [0, 1, 2].map((j) => { const m = new T.Mesh(new T.BoxGeometry(14, 14, 14), mat([C.p1, C.p2, C.p3][j])); m.position.set(-40 + j * 40, 30, 15); mesa.add(m); return m; });
    const setas = [0, 1].map(() => { const m = new T.Mesh(new T.BoxGeometry(1.6, 1, 1.6).translate(0, 0.5, 0), new T.MeshBasicMaterial({ color: C.sol })); mesa.add(m); return m; });
    const D = VTZ.d2(ctx), curva = ctx.dados.series.cupom_curva, CX = (c) => 20 + (c / 0.6) * 440, ly = curva.map((c) => c.lucro_brl), mn = Math.min(...ly), mx = Math.max(...ly), CY = (v) => 170 - ((v - mn) / (mx - mn)) * 150;
    const card = D.el('<small>as quatro escolhas na curva de lucro</small><svg width="480" height="190"><rect x="' + CX(esc.lo).toFixed(1) + '" width="' + (CX(esc.hi) - CX(esc.lo)).toFixed(1) + '" y="10" height="170" fill="rgba(255,210,94,.16)"/><path d="' +
      curva.map((c, j) => (j ? 'L' : 'M') + CX(c.t).toFixed(1) + ' ' + CY(c.lucro_brl).toFixed(1)).join(' ') + '" fill="none" stroke="#FFD25E" stroke-width="4"/>' +
      crit.map((k, j) => { const c = esc[k], y = CY(VTZ.interp(curva, 't', 'lucro_brl', c)); return `<g class="ch" opacity="0"><circle cx="${CX(c).toFixed(1)}" cy="${y.toFixed(1)}" r="9" fill="#EEF3F1"/><text x="${CX(c).toFixed(1)}" y="${(y + (j % 2 ? 34 : -16)).toFixed(1)}" fill="#EEF3F1" font-size="22" font-weight="700" text-anchor="middle">${nomes[j]}</text></g>`; }).join('') + '</svg>',
      { left: '0px', top: '0px', width: '520px' }, 'a2d-card');
    const chs = [...card.querySelectorAll('.ch')];
    const bx = [-140, -36, -60, 130, 100, 100], c0 = { alvo: [0, 0, 0], elev: 30, azim: -6, dist: 400, fov: 30 };
    passos.forEach((p) => { p.bx = bx; p.cam = c0; }); pp['matriz.1'].bx = [-80, 20, -10, 80, 60, 40]; pp['sem_cupom.2'].bx = [-200, -36, -110, 200, 110, 140];
    return {
      id: 'payoff', prova: 'Quatro critérios leem a mesma grade e escolhem cortes diferentes; o 0,30 é argumento.', passos,
      cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos),
      seek(t) {
        for (const k in ctx.P) ctx.P[k].esconder();
        const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        const sobe = u(t, 'matriz.2'), fl = u(t, 'laplace'), rg = t >= pp.recomendacao.ini ? 1 - u(t, 'recomendacao') : t >= pp['regret.1'].ini ? u(t, 'regret.1') : 0;
        const ativo = em('maximin', t) ? 'maximin' : em('maximax', t) ? 'maximax' : em('laplace', t) ? 'laplace' : t >= pp['regret.1'].ini && t < pp['regret.3'].fim ? 'regret' : t >= pp['sem_cupom.1'].ini ? 'maximin' : null;
        const linhaEsc = t >= pp.recomendacao.ini && t < pp['sem_cupom.1'].ini ? rowOf(esc.rec) : t >= pp['sem_cupom.1'].ini ? (u(t, 'sem_cupom.1') > 0.5 ? nr : rowOf(esc.maximin)) : ativo ? rowOf(esc[ativo]) : -1;
        const kSel = ativo ? VTZ.clamp((t - pp[ativo === 'regret' ? 'regret.1' : ativo].ini) / 1600) : 0;
        for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) {
          const m = pil[i][j], v = M.v[i][j], ondas = VTZ.clamp(sobe * 2.2 - j / nc - i * 0.15);
          let h = v * H * ondas; if (t >= pp.laplace.ini && t < pp['regret.1'].ini) h = VTZ.lerp(v, media[i], fl) * H;
          if (rg > 0) h = VTZ.lerp(v, melhor[j] - v, rg) * H;
          m.scale.y = Math.max(0.05, Math.abs(h)); m.position.y = h < 0 ? h : 0;
          let cor = rg > 0.5 ? C.pulso : h >= 0 ? C.vital : C.pulso, a = t >= pp['matriz.2'].ini ? (ondas > 0 ? 1 : 0) : 0;
          if (ativo === 'maximin' || ativo === 'maximax') { const r = M.v[i], alvo = ativo === 'maximin' ? Math.min(...r) : Math.max(...r); if (v === alvo) cor = C.sol; else a *= 1 - 0.6 * kSel; }
          if (linhaEsc >= 0 && linhaEsc < nr && i !== linhaEsc && (t >= pp.recomendacao.ini)) a *= 0.35;
          if (t >= pp.recomendacao.ini && t < pp['sem_cupom.1'].ini && i === linhaEsc) cor = C.sol;
          m.material.color.setHex(cor); m.material.emissive.setHex(cor).multiplyScalar(0.12); vis(m, a);
        }
        semC.forEach((m) => vis(m, t >= pp['sem_cupom.1'].ini ? VTZ.clamp(u(t, 'sem_cupom.1') * 2) : 0)); vis(rotS, semC[0].visible ? 1 : 0);
        rot.forEach((s) => vis(s, t >= pp['matriz.2'].ini ? 1 : 0)); vis(zero, t >= pp['matriz.2'].ini ? 1 : VTZ.clamp(u(t, 'matriz.1') * 2) * 0.6);
        moldura.position.set(-2, 0.5, ZR(Math.max(0, linhaEsc))); vis(moldura, linhaEsc >= 0 ? kSel || 1 : 0);
        lamp.forEach((l, j) => { vis(l.gr, t >= pp['matriz.3'].ini ? VTZ.clamp(u(t, 'matriz.3') * 3 - j * 0.4) : 0); l.b.material.emissiveIntensity = crit[j] === ativo ? 1 : 0.05; });
        dados.forEach((m, j) => { const k = u(t, 'matriz.1'); vis(m, em('matriz.1', t) || em('matriz.2', t) ? (em('matriz.2', t) ? 1 - u(t, 'matriz.2') * 2 : VTZ.clamp(k * 3 - j * 0.3)) : 0);
          m.rotation.set(ctx.mundo.tempo.value / 400 + j, ctx.mundo.tempo.value / 530 + j * 2, 0); m.position.y = 30 + 4 * Math.sin(ctx.mundo.tempo.value / 300 + j); });
        // regret.2: duas colunas com a seta até o melhor
        const r2 = em('regret.2', t) ? u(t, 'regret.2') : 0, ie = rowOf(esc.regret), cols = [0, Math.floor(nc / 2) + 2];
        setas.forEach((m, k) => { const j = cols[k]; m.position.set(XC(j) + 4.5, 0, ZR(ie)); m.scale.y = Math.max(0.05, (melhor[j] - M.v[ie][j]) * H * r2); vis(m, r2 > 0 ? 1 : 0); });
        D.mostra(card, t >= pp['regret.3'].ini && t < pp.recomendacao.fim ? 1 : 0); chs.forEach((e, j) => e.setAttribute('opacity', VTZ.clamp(u(t, 'regret.3') * 5 - j).toFixed(2)));
      },
    };
  };
})();
