/* dobras.js · vídeo 2.1, 2.4, 2.7 (2D). O espectador entende: "a pergunta é 'sai nos próximos 60 dias?', feita numa data de corte; o
   que vem depois do corte não entra no treino (o vazamento dá um acerto falso); 5 cortes mensais viram a tabela de treino; julho fica
   fora (campanha); a validação treina no passado e testa no futuro em 3 dobras; a AUC é estável e bate os baselines e os LLMs".
   Mapeamento: linha horizontal = tempo (fev → set/2026) · janela coral = 60 dias de rótulo · muro de vidro = data de corte ·
   blocos verdes = variáveis (só passado) · ponto que tenta cruzar = vazamento · placar = acerto medido · vistos = testes automáticos ·
   faixas de treino (verde) / teste (Sol) = dobras · pinos com bigode = AUC por dobra e IC95% · barras = baselines (altura = AUC;
   0,5 = moeda) · barras baixas de PR-AUC; linha = acaso (taxa de saída) · pinos do desafiante ao lado = empate → "mantém". */
(function () {
  const VTZ = window.VTZ;
  VTZ.cenasAula.dobras = function (ctx) {
    const lt21 = [...Array(13).keys()].map((k) => ['linha_tempo@2.1.' + (k + 1), 2400]), ct = [1, 2, 3].map((k) => ['cortes.' + k, 2400]);
    const lt24 = [...Array(5).keys()].map((k) => ['linha_tempo@2.4.' + (k + 1), 2400]), auc = [...Array(12).keys()].map((k) => ['auc.' + (k + 1), 2200]), a27 = [['auc@2.7.1', 2400], ['auc@2.7.2', 2400]], a53 = [['auc@5.3.1', 2400]]; // a53: vídeo-resumo, estado do auc.8 (barras + topo 10%) sem PR-AUC nem acaso, sob o e-daí
    const passos = VTZ.mkPassos(lt21.slice(0, 9).concat(ct, lt21.slice(9), lt24, auc, a27, a53)), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ate = (a, z, t) => t >= pp[a].ini && t < pp[z].fim, k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id));
    const D = VTZ.d2(ctx), sv = D.svg(), no = (tag, at, pai) => D.no(pai || sv, tag, at), txt = (s, at, pai) => { const e = no('text', Object.assign({ fill: '#EEF3F1', 'font-size': 28, 'font-family': 'Archivo' }, at), pai); e.textContent = s; return e; };
    const X = (m) => 60 + (m / 9) * 1100, YL = 470, MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set'];
    // ---- 2.1: linha do tempo, janela, muro, variáveis × rótulo, vazamento, placar, borracha, vistos
    const g21 = no('g', {}); no('line', { x1: X(0), x2: X(9), y1: YL, y2: YL, stroke: '#A9B8C4', 'stroke-width': 4 }, g21);
    MES.forEach((m, i) => txt(m, { x: X(i) + 61, y: YL + 44, fill: '#A9B8C4', 'font-size': 24, 'text-anchor': 'middle' }, g21));
    const HOJE = 5, jan = no('rect', { x: X(HOJE), y: YL - 90, height: 90, width: X(2) - X(0), fill: 'rgba(255,117,99,.22)', stroke: '#FF7563', 'stroke-width': 3 }, g21);
    const ciclos = [0, 1, 2, 3].map((j) => no('rect', { x: X(1 + j * 2), y: YL - 60, height: 60, width: X(2) - X(0) - 6, fill: 'none', stroke: '#FF7563', 'stroke-width': 2, 'stroke-dasharray': '6 6' }, g21));
    const env = [0, 1, 2, 3].map((j) => txt('✉', { x: X(1 + j * 2) - 6, y: YL - 66, 'font-size': 30, fill: '#FFD25E' }, g21));
    const pts = [...Array(14).keys()].map((j) => no('circle', { cx: X(HOJE) + 20 + (j % 7) * 34, cy: YL - 66 + Math.floor(j / 7) * 34, r: 10, fill: j % 4 === 0 ? '#FF7563' : '#7F93A3' }, g21));
    const muro = no('rect', { x: X(HOJE) - 6, width: 12, y: YL - 300, height: 300, fill: 'rgba(238,243,241,.25)', stroke: '#EEF3F1', 'stroke-width': 3 }, g21), muroT = txt('01/06', { x: X(HOJE), y: YL - 312, 'text-anchor': 'middle', fill: '#FFD25E' }, g21);
    const vars = [0, 1, 2, 3, 4].map((j) => no('rect', { x: X(HOJE) - 80 - j * 70, y: YL - 140, width: 60, height: 50, rx: 8, fill: '#1FD69B' }, g21));
    const varsT = txt('variáveis', { x: X(HOJE) - 200, y: YL - 160, 'text-anchor': 'middle', fill: '#1FD69B' }, g21), rotT = txt('rótulo', { x: X(HOJE) + 120, y: YL - 110, 'text-anchor': 'middle', fill: '#FF7563' }, g21);
    const intruso = no('circle', { r: 14, fill: '#FF7563', stroke: '#EEF3F1', 'stroke-width': 3 }, g21);
    const plac = D.el('<small>acerto</small><b class="a2d-big"></b><b class="selo" style="display:none;margin-top:6px;background:#FF7563;color:#07111C;padding:2px 12px;border-radius:8px;font:800 28px/34px var(--f)">trapaça</b>', { left: '40px', top: '20px', width: '260px' }, 'a2d-card');
    const placV = plac.querySelector('.a2d-big'), seloT = plac.querySelector('.selo');
    const borr = no('rect', { y: YL - 110, width: 70, height: 110, rx: 10, fill: '#A9B8C4' }, g21), visto = txt('✓', { x: X(HOJE) - 200, y: YL - 190, 'font-size': 48, fill: '#1FD69B', 'text-anchor': 'middle' }, g21);
    const vistos = [...Array(10).keys()].map((j) => txt('✓', { x: X(HOJE) + 30, y: YL - 20 - j * 30, 'font-size': 30, fill: '#1FD69B' }, g21)), nT = VTZ.num('deriv.n_testes', 347), cnt = txt('', { x: X(HOJE) + 70, y: YL - 300, fill: '#1FD69B', 'font-size': 34, 'font-weight': 800 }, g21);
    // cortes mensais (fev → jun), pelotões, tabela; 30/09 vazio; julho hachurado
    const CT = [1, 2, 3, 4, 5], mur = CT.map((m) => no('rect', { x: X(m) - 4, width: 8, y: YL - 220, height: 220, fill: 'rgba(238,243,241,.3)', stroke: '#EEF3F1', 'stroke-width': 2 }, g21));
    const pel = CT.map((m) => no('rect', { x: X(m) - 70, y: YL - 200, width: 60, height: 40, rx: 6, fill: '#7F93A3' }, g21)), janC = CT.map((m) => no('rect', { x: X(m) + 8, y: YL - 200, width: X(2) - X(0) - 16, height: 40, fill: 'rgba(255,117,99,.25)' }, g21));
    const tab = D.el('<small>tabela de treino</small><b class="a2d-big"></b><small class="us"></small>', { left: '820px', top: '40px', width: '360px' }, 'a2d-card'), tabV = tab.querySelector('.a2d-big'), tabU = tab.querySelector('.us');
    const nTr = VTZ.num('backtest.n_treino', 60326), nUs = VTZ.num('backtest.n_usuarios_treino', 16298);
    const set30 = no('rect', { x: X(9) - 6, width: 12, y: YL - 220, height: 220, fill: 'rgba(238,243,241,.3)', stroke: '#EEF3F1', 'stroke-width': 2 }, g21), jan30 = no('rect', { x: X(9) + 8, y: YL - 200, width: 150, height: 40, fill: 'none', stroke: '#FF7563', 'stroke-width': 3, 'stroke-dasharray': '8 8' }, g21);
    const pat = no('pattern', { id: 'hach', width: 12, height: 12, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, no('defs', {})); no('rect', { width: 6, height: 12, fill: 'rgba(255,210,94,.6)' }, pat);
    const jul = no('rect', { x: X(6) - 6, width: 12, y: YL - 220, height: 220, fill: 'url(#hach)', stroke: '#FFD25E', 'stroke-width': 2 }, g21), camp = no('rect', { x: X(7) + 10, y: YL - 30, width: 50, height: 30, fill: 'rgba(255,210,94,.5)' }, g21);
    const campT = txt('campanha', { x: X(7) + 35, y: YL - 40, 'text-anchor': 'middle', fill: '#FFD25E', 'font-size': 22 }, g21);
    // ---- 2.4: três faixas de dobra (treino verde, muro, teste Sol), sorteio aleatório, controle com pesos, envelope de regras
    const g24 = no('g', {}), DB = [['A', 4, 'mai'], ['B', 5, 'jun'], ['C', 7, 'ago']];
    const fx = DB.map(([nm, m], j) => { const y = 260 + j * 110, gr = no('g', {}, g24); txt('dobra ' + nm, { x: 20, y: y + 40, fill: '#A9B8C4', 'font-size': 26 }, gr);
      const tr = no('rect', { x: X(1), y, width: X(m) - X(1), height: 56, rx: 8, fill: '#1FD69B' }, gr), wl = no('rect', { x: X(m) - 4, y: y - 10, width: 8, height: 76, fill: '#EEF3F1' }, gr), te = no('rect', { x: X(m) + 8, y, width: X(2) - X(0) - 16, height: 56, rx: 8, fill: '#FFD25E' }, gr);
      return { gr, tr, wl, te, m, y }; });
    const mist = [...Array(10).keys()].map((j) => no('rect', { width: 50, height: 40, rx: 6, fill: j % 3 ? '#1FD69B' : '#FFD25E' }, g24));
    const ipw = [...Array(16).keys()].map((j) => no('circle', { cx: X(7) + 20 + (j % 8) * 16, cy: 260 + 220 + 10 + Math.floor(j / 8) * 20, r: 4 + (j * 7 % 5) * 1.6, fill: '#7F93A3' }, g24));
    const envR = D.el('✉ <b>regras</b><small>pré-registro: média das 3 dobras</small>', { left: '0px', top: '20px', width: '300px', font: '800 40px/48px var(--f)' }, 'a2d-card');
    // ---- AUC: pinos por dobra (IC), baselines, LLMs, topo 10%, PR-AUC, acaso; desafiante
    const g3 = no('g', {}), YA = (v) => 680 - (v - 0.4) / 0.35 * 560, XA = (j) => 130 + j * 140; // dobra C (410) não encosta no rótulo LightGBM (520)
    const eixoA = no('g', {}, g3); [0.5, 0.6, 0.7].forEach((v) => { no('line', { x1: 80, x2: 1180, y1: YA(v), y2: YA(v), stroke: '#24364A', 'stroke-width': 2 }, eixoA); txt(VTZ.fmtNum(v, { dec: 1 }), { x: 70, y: YA(v) + 9, 'text-anchor': 'end', fill: '#A9B8C4', 'font-size': 24 }, eixoA); });
    const moeda = no('line', { x1: 80, x2: 1180, y1: YA(0.5), y2: YA(0.5), stroke: '#A9B8C4', 'stroke-width': 3, 'stroke-dasharray': '10 8' }, g3); txt('moeda', { x: 1180, y: YA(0.5) - 10, 'text-anchor': 'end', fill: '#A9B8C4', 'font-size': 24 }, g3);
    const lg = [[VTZ.num('validacao.metricas.lgbm.A.auc', 0.66), VTZ.num('validacao.metricas.lgbm.A.auc_ic.0', 0.64), VTZ.num('validacao.metricas.lgbm.A.auc_ic.1', 0.68), VTZ.num('validacao.metricas.lgbm.A.pr_auc', 0.28)],
      [VTZ.num('validacao.metricas.lgbm.B.auc', 0.66), VTZ.num('validacao.metricas.lgbm.B.auc_ic.0', 0.64), VTZ.num('validacao.metricas.lgbm.B.auc_ic.1', 0.68), VTZ.num('validacao.metricas.lgbm.B.pr_auc', 0.28)],
      [VTZ.num('validacao.metricas.lgbm.C.auc', 0.66), VTZ.num('validacao.metricas.lgbm.C.auc_ic.0', 0.64), VTZ.num('validacao.metricas.lgbm.C.auc_ic.1', 0.68), VTZ.num('validacao.metricas.lgbm.C.pr_auc', 0.28)]];
    const pinA = lg.map(([a, lo, hi], j) => { const gr = no('g', {}, g3); no('line', { x1: XA(j), x2: XA(j), y1: YA(lo), y2: YA(hi), stroke: '#EEF3F1', 'stroke-width': 4 }, gr); no('circle', { cx: XA(j), cy: YA(a), r: 14, fill: '#1FD69B' }, gr); txt('dobra ' + 'ABC'[j], { x: XA(j), y: 812, 'text-anchor': 'middle', fill: '#A9B8C4', 'font-size': 24 }, gr); return gr; });
    const desaf = ['A', 'B', 'C'].map((f, j) => { const gr = no('g', {}, g3); no('circle', { cx: XA(j) + 40, cy: YA([VTZ.num('desafiante.metricas.auc_por_dobra.A.desafiante', 0.66), VTZ.num('desafiante.metricas.auc_por_dobra.B.desafiante', 0.66), VTZ.num('desafiante.metricas.auc_por_dobra.C.desafiante', 0.66)][j]), r: 12, fill: '#4FB3E0' }, gr); return gr; });
    const selo = D.el('mantém o modelo de produção', { left: '760px', top: '40px', font: '800 36px/44px var(--f)', color: '#07111C', background: '#1FD69B', padding: '8px 20px', borderRadius: '10px', rotate: '-4deg' });
    const barra = (x, v, cor, rot) => { const gr = no('g', {}, g3); const r = no('rect', { x: x - 34, width: 68, fill: cor, rx: 6 }, gr); txt(rot, { x, y: 812, 'text-anchor': 'middle', fill: '#A9B8C4', 'font-size': 22 }, gr); return { gr, r, v }; };
    const bLog = barra(620, VTZ.num('validacao.agregado.logistica.auc', 0.63), '#4FB3E0', 'logística'), bCal = barra(720, VTZ.num('validacao.agregado.calendario.auc', 0.6), '#7F93A3', 'calendário');
    const bLgbm = barra(520, VTZ.num('validacao.agregado.lgbm.auc', 0.66), '#1FD69B', 'LightGBM');
    const llm = ['gemini', 'jev', 'gpt', 'haiku'].map((m, j) => barra(860 + j * 80, [VTZ.num('torneio_risco.placar.gemini.auc_cru', 0.53), VTZ.num('torneio_risco.placar.jev.auc_cru', 0.54), VTZ.num('torneio_risco.placar.gpt.auc_cru', 0.55), VTZ.num('torneio_risco.placar.haiku.auc_cru', 0.56)][j], '#E571A8', m));
    const dif = no('rect', { x: 486, width: 68, fill: 'rgba(31,214,155,.35)', stroke: '#1FD69B', 'stroke-width': 3 }, g3);
    const top10 = D.el('<small>topo 10% da régua</small><b class="a2d-big"></b><small>a saída da média</small>', { left: '880px', top: '40px', width: '300px' }, 'a2d-card'), t10V = top10.querySelector('.a2d-big'), lift = VTZ.num('validacao.agregado.lgbm.lift_top10', 2.2);
    const YP = (v) => 780 - v * 300, pr = lg.map(([, , , p], j) => no('rect', { x: XA(j) - 20, width: 40, fill: '#FFD25E', rx: 4 }, g3)), acaso = no('line', { x1: 80, x2: 520, stroke: '#FF7563', 'stroke-width': 3, 'stroke-dasharray': '8 6' }, g3);
    const tb = VTZ.num('validacao.agregado.lgbm.taxa_base_media', 0.15);
    const B21 = (t) => ate('linha_tempo@2.1.1', 'linha_tempo@2.1.13', t), B24 = (t) => ate('linha_tempo@2.4.1', 'linha_tempo@2.4.5', t);
    return {
      id: 'dobras', prova: 'Treinar como se vai usar: passado → futuro, três dobras, AUC estável.', passos,
      cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 }),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        const A = (e, a) => { e.setAttribute('opacity', VTZ.clamp(a).toFixed(3)); };
        g21.setAttribute('opacity', B21(t) ? 1 : 0); g24.setAttribute('opacity', B24(t) ? 1 : 0); g3.setAttribute('opacity', t >= pp['auc.1'].ini ? 1 : 0);
        [plac, tab, envR, selo, top10].forEach((e) => D.mostra(e, 0));
        if (B21(t)) {
          const L = (n) => 'linha_tempo@2.1.' + n, c = (n) => k(L(n), t), cc = (n) => k('cortes.' + n, t), finais = t >= pp[L(10)].ini;
          A(jan, c(1) * (1 - cc(1))); ciclos.forEach((e, j) => A(e, VTZ.clamp(c(2) * 4 - j) * (1 - c(4)))); env.forEach((e, j) => A(e, VTZ.clamp(c(2) * 4 - j) * (1 - c(4))));
          pts.forEach((e) => A(e, c(3) * (1 - c(5)) * (1 - cc(1))));
          A(muro, c(4) * (1 - cc(1))); muro.setAttribute('y', YL - 300 * c(4)); muro.setAttribute('height', 300 * c(4)); A(muroT, c(4) * (1 - cc(1)));
          vars.forEach((e, j) => A(e, VTZ.clamp(c(5) * 5 - j) * (1 - cc(1)))); A(varsT, c(5) * (1 - cc(1))); A(rotT, c(5) * (1 - cc(1)));
          const k6 = em(L(6), t) ? u(t, L(6), 'linear') : 0, xi = X(HOJE) + 80 - Math.min(0.5, k6) * 160 + Math.max(0, k6 - 0.5) * 200; intruso.setAttribute('cx', xi); intruso.setAttribute('cy', YL - 115); A(intruso, em(L(6), t) ? 1 - Math.max(0, k6 - 0.6) * 2.5 : 0);
          if (em(L(6), t) && k6 > 0.45 && k6 < 0.6) muro.setAttribute('fill', 'rgba(255,117,99,.6)'); else muro.setAttribute('fill', 'rgba(238,243,241,.25)');
          if (em(L(7), t)) { D.mostra(plac, 1); const k7 = u(t, L(7), 'linear'), v = k7 < 0.5 ? VTZ.ease.chegada(k7 * 2) * 0.98 : 0.98 - VTZ.ease.viagem((k7 - 0.6) / 0.4) * 0.3; D.txt(placV, VTZ.fmtNum(Math.max(0.68, v) * 100, { dec: 0 }) + '%'); seloT.style.display = k7 > 0.4 ? 'inline-block' : 'none'; }
          const k8 = em(L(8), t) ? u(t, L(8), 'linear') : 0; borr.setAttribute('x', X(HOJE) + 10 + k8 * 220); A(borr, em(L(8), t) ? 1 : 0); A(visto, c(8) > 0.6 ? 1 - cc(1) : 0);
          vistos.forEach((e, j) => A(e, em(L(9), t) ? VTZ.clamp(u(t, L(9)) * 10 - j) : 0)); A(cnt, em(L(9), t) ? 1 : 0); cnt.textContent = VTZ.fmtNum(Math.round(nT * VTZ.ease.contagem(k(L(9), t))), { dec: 0 }) + ' testes';
          mur.forEach((e, j) => A(e, VTZ.clamp(cc(1) * 5 - j))); pel.forEach((e, j) => { A(e, VTZ.clamp(cc(2) * 5 - j) * (1 - cc(3))); e.setAttribute('y', YL - 200 - cc(3) * 120); }); janC.forEach((e, j) => A(e, VTZ.clamp(cc(2) * 5 - j) * (1 - cc(3))));
          if (em('cortes.3', t) || finais) { D.mostra(tab, em('cortes.3', t) ? u(t, 'cortes.3') * 2 : 0); D.txt(tabV, VTZ.fmtNum(Math.round(nTr * VTZ.ease.contagem(u(t, 'cortes.3'))), { dec: 0 }) + ' linhas'); D.txt(tabU, VTZ.fmtNum(nUs, { dec: 0 }) + ' pessoas'); }
          A(set30, c(10)); A(jan30, c(10)); A(jul, c(11) * (1 - Math.max(0, k(L(11), t) - 0.6) * 1.5)); A(camp, c(11)); A(campT, c(11));
          A(g21, 1 - (em(L(13), t) ? u(t, L(13)) * 0.7 : 0));
        }
        if (B24(t)) {
          const L = (n) => 'linha_tempo@2.4.' + n, c = (n) => k(L(n), t);
          fx.forEach((f, j) => { const a = VTZ.clamp(c(1) * 3 - j); f.gr.setAttribute('opacity', (em(L(1), t) || t > pp[L(1)].fim ? a : 0.35).toFixed(2)); f.tr.setAttribute('fill', '#1FD69B'); });
          const k2 = em(L(2), t) ? u(t, L(2)) : 0; mist.forEach((e, j) => { const x0 = X(1) + (j % 5) * 120, x1 = X(4) + ((j * 7) % 5) * 60 - 200; e.setAttribute('x', VTZ.lerp(x0, x1, Math.sin(Math.PI * k2))); e.setAttribute('y', 260 + Math.floor(j / 5) * 50 + Math.sin(k2 * 9 + j) * 20); e.setAttribute('fill', k2 > 0.5 && j % 3 === 0 ? '#FF7563' : j % 3 ? '#1FD69B' : '#FFD25E'); A(e, k2 > 0 && k2 < 1 ? 1 : 0); });
          ipw.forEach((e) => A(e, em(L(4), t) ? 1 : 0)); if (em(L(4), t)) fx[2].gr.setAttribute('opacity', 1);
          D.mostra(envR, em(L(5), t) ? u(t, L(5)) * 2 : 0); envR.querySelector('b').textContent = em(L(5), t) && u(t, L(5)) > 0.7 ? 'aberto' : 'regras';
        }
        if (t >= pp['auc.1'].ini) {
          const c = (n) => k('auc.' + n, t), c27 = (n) => k('auc@2.7.' + n, t), em53 = t >= pp['auc@5.3.1'].ini, em27 = t >= pp['auc@2.7.1'].ini && !em53;
          pinA.forEach((e, j) => A(e, em27 ? 1 : VTZ.clamp(c(1) * 3 - j)));
          const bar = (b, a) => { const h = Math.max(0, YA(0.4) - YA(b.v)) * a; b.r.setAttribute('y', YA(0.4) - h); b.r.setAttribute('height', h); A(b.gr, a > 0 ? 1 : 0); };
          bar(bLgbm, em27 ? 0 : c(3)); bar(bLog, em27 ? 0 : c(3)); bar(bCal, em27 ? 0 : c(4));
          const d5 = em27 ? 0 : c(5); dif.setAttribute('y', YA(bLgbm.v)); dif.setAttribute('height', Math.max(0, YA(bCal.v) - YA(bLgbm.v))); A(dif, d5 * (1 - c(7)));
          const voa = c(7); llm.forEach((b, j) => { bar(b, em27 ? 0 : c(6) * (1 - voa)); b.gr.setAttribute('transform', `translate(${voa * 300},${-voa * 400})`); });
          A(moeda, em27 ? 0.4 : 1);
          if (em('auc.8', t)) { D.mostra(top10, u(t, 'auc.8') * 2); D.txt(t10V, VTZ.fmtNum(lift * VTZ.ease.contagem(u(t, 'auc.8')), { dec: 1 }) + '×'); } else if (em53) { D.mostra(top10, 1); D.txt(t10V, VTZ.fmtNum(lift, { dec: 1 }) + '×'); }
          pr.forEach((r, j) => { const a = em27 || em53 ? 0 : c(9), v = lg[j][3]; r.setAttribute('y', YP(v * a)); r.setAttribute('height', v * a * 300); A(r, a > 0 ? 1 : 0); });
          acaso.setAttribute('y1', YP(tb)); acaso.setAttribute('y2', YP(tb)); A(acaso, em27 || em53 ? 0 : c(10));
          desaf.forEach((e) => A(e, em27 ? c27(1) : 0)); D.mostra(selo, t >= pp['auc@2.7.2'].ini && !em53 ? u(t, 'auc@2.7.2') * 2 : 0);
          A(g3, em('auc.12', t) ? 1 - u(t, 'auc.12') * 0.7 : 1);
        }
      },
    };
  };
})();
