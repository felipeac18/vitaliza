/* v_duas_portas.js · vídeo 1.1 e 3.6 (churn, custo, pergunta); 1.4/4.5 (planos, aniversário, portas) em v_duas_portas_b.js.
   O espectador entende: "de cada 100, quase 7 saem por mês; repor custa CAC; o LTV mal paga 2,3 CACs; a pergunta é em quem investir".
   Mapeamento: 1 pessoinha = 1 assinante em 100 · coral caindo = saída · grade fantasma = 2025 · pilha de moedas azuis = CAC
   (1 u = R$ 2,50) · barra azul deitada = LTV, cada gomo = 1 mês de margem · bloco do preço fatiado = taxa da loja e custo de servir saem,
   sobra a margem · LTV em pé ao lado do CAC = razão LTV/CAC (encaixe) · linha tracejada = referência 3× · pilar coral = reposição/mês,
   cofre verde = orçamento de CRM/mês · sombra que passa = o concorrente. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.duas_portas = function (ctx) {
    const I = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, E = VTZ.EST, rgb = VTZ.rgb;
    const L1 = [['churn.1', 2200], ['churn.2', 3600], ['churn.3', 2400], ['churn.4', 1600]].concat([...Array(12).keys()].map((k) => ['custo.' + (k + 1), 2400]), [['pergunta.1', 1600], ['pergunta.2', 3200]]);
    const L36 = [['churn@3.6.1', 3200], ['churn@3.6.2', 2600]];
    const B = VTZ.dp2 ? VTZ.dp2.passos : [];
    const passos = VTZ.mkPassos(L1.concat(L36, B)), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const ja = (t, id) => VTZ.ja(t, pp[id]), em = (a, b, t) => t >= pp[a].ini && t < pp[b].fim;
    const num = { ch: VTZ.num('deriv.churn_por_100', 6.6), ch25: VTZ.num('base.churn_medio_2025', 0.056) * 100, cac: VTZ.num('mercado.cac', 118), ltv: VTZ.num('mercado.ltv_mensal_loja', 274),
      preco: VTZ.num('mercado.preco_mensal', 39.9), taxa: VTZ.num('mercado.taxa_loja', 0.15), servir: VTZ.num('mercado.custo_servir_mes', 4.2), marg: VTZ.num('mercado.margem_mensal_loja', 29.7),
      ref: VTZ.num('ext.ltv_cac_ref.v', 3), repo: VTZ.num('deriv.reposicao_cac_mes_brl', 109000), crm: VTZ.num('politica_v2.carteira.resumo.orcamento_mes_brl', 40000), dev: VTZ.num('roi_v2.dimensionamento.pct_churn_devolvido_60d', 0.1) };
    // ---- pessoinhas: grade A (0–99), fantasma 2025 (100–199), recém-chegado (200), sombra do concorrente (201–219)
    const X0 = -110, Z0 = -46, PS = 7.2, nS = Math.ceil(num.ch), saem = [...Array(nS).keys()].map((j) => Math.round(j * (99 / nS) + 4));
    const q0 = VTZ.Q(I.n); AV.sumir(q0, 0, I.n); AV.grade(q0, 0, X0, Z0, PS, rgb(C.neutro), 5);
    const qG = q0.copia(); AV.grade(qG, 100, X0 + 10, Z0 - 95, PS, rgb(C.apagado), 5); const n25 = Math.ceil(num.ch25);
    for (let j = 0; j < n25; j++) qG.c(100 + Math.round(j * (99 / n25) + 4), rgb(C.pulso));
    const fora = (q, j, cor) => q.p(saem[j], X0 + j * 9, 0, 52).c(saem[j], cor || rgb(C.pulso)).t(saem[j], j === nS - 1 ? 5 * (num.ch - nS + 1) : 5, 2);
    const qF = q0.copia(); saem.forEach((i, j) => fora(qF, j)); const qFG = qF.copia(); for (let i = 100; i < 200; i++) qFG.p(i, qG.pos[i * 3], 0, qG.pos[i * 3 + 2]).c(i, qG.cor.slice(i * 3, i * 3 + 3)).t(i, 5, 2);
    const qM = qF.copia(); saem.forEach((i) => qM.t(i, 0, 2)); // viraram moedas
    const qN = qM.copia(); qN.p(200, -60, 0, 52).c(200, rgb(C.dinheiro)).t(200, 6, 2); const qN0 = qN.copia(); qN0.p(200, -240, 0, 52);
    const qSom = qM.copia(), qSom2 = qM.copia(); for (let k = 0; k < 19; k++) { qSom.p(201 + k, -320 + (k % 5) * 8, 0, -170 + Math.floor(k / 5) * 9).c(201 + k, rgb(C.apagado)).t(201 + k, 6, 2); qSom2.p(201 + k, 320 + (k % 5) * 8, 0, -170 + Math.floor(k / 5) * 9).c(201 + k, rgb(C.apagado)).t(201 + k, 6, 2); }
    // 3.6: dez saídas em fila; uma volta verde (de cada 10, devolve pct)
    const q36 = VTZ.Q(I.n); AV.sumir(q36, 0, I.n); AV.grade(q36, 0, X0, Z0, PS, rgb(C.neutro), 5); const dez = [...Array(10).keys()].map((j) => j * 10 + 5);
    dez.forEach((i, j) => q36.p(i, X0 + j * 7, 0, 56).c(i, rgb(C.pulso))); const q36b = q36.copia(); const nDev = Math.max(1, Math.round(num.dev * 10));
    for (let j = 0; j < nDev; j++) q36b.p(dez[j], q0.pos[dez[j] * 3], 0, q0.pos[dez[j] * 3 + 2]).c(dez[j], rgb(C.vital));
    VTZ.noMundo(ctx, q0, qG, qF, qFG, qM, qN, qN0, qSom, qSom2, q36, q36b);
    // ---- sólidos do custo (1 u = R$ 2,50)
    const U = 2.5, hCac = num.cac / U, lLtv = num.ltv / U, mat = (cor, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.14), roughness: 0.45, transparent: true, opacity: op == null ? 1 : op });
    const moedas = new T.Mesh(new T.CylinderGeometry(5, 5, 1, 28).translate(0, 0.5, 0), mat(C.dinheiro)); g.add(moedas); const sbM = S.sombra(8); g.add(sbM);
    const fuga = [...Array(nS).keys()].map(() => { const m = new T.Mesh(new T.CylinderGeometry(3, 3, 1.2, 20), mat(C.dinheiro)); g.add(m); return m; });
    const ltv = new T.Group(); g.add(ltv); ltv.position.set(-20, 0, 52); const barra = new T.Mesh(new T.BoxGeometry(1, 6, 8).translate(0.5, 3, 0), mat(C.dinheiro)); ltv.add(barra);
    const gomos = [...Array(Math.ceil(lLtv / (num.marg / U)) + 1).keys()].map((k) => { const m = new T.Mesh(new T.BoxGeometry(0.6, 6.4, 8.4), mat(C.fundo)); m.position.set((k + 1) * (num.marg / U), 3, 0); ltv.add(m); return m; });
    const preco = new T.Group(); preco.position.set(-8, 0, 22); g.add(preco);
    const fat = [['m', num.marg, C.vital], ['s', num.servir, C.apagado], ['t', num.preco * num.taxa, C.pulso]].map(([k, v, cor], j, arr) => { const h = v / U * 2.2, y0 = arr.slice(0, j).reduce((a, x) => a + x[1] / U * 2.2, 0);
      const m = new T.Mesh(new T.BoxGeometry(14, h, 14).translate(0, h / 2, 0), mat(cor)); m.position.y = y0; preco.add(m); return { m, y0, h }; });
    const marcas = [0, 1].map(() => { const m = new T.Mesh(new T.BoxGeometry(22, 0.7, 10), mat(C.sol)); g.add(m); return m; });
    const refL = new T.Mesh(new T.BoxGeometry(60, 0.8, 0.8), mat(C.sol)); g.add(refL); const gap = new T.Mesh(new T.BoxGeometry(8.2, 1, 8.2).translate(0, 0.5, 0), mat(C.pulso, 0.55)); g.add(gap);
    const repo = S.pilar(16, 16, C.pulso); repo.position.set(70, 0, 30); g.add(repo); const cofre = S.pilar(16, 16, C.vital); cofre.position.set(95, 0, 30); g.add(cofre);
    const piles = [...Array(nS).keys()].map(() => { const m = new T.Mesh(new T.CylinderGeometry(3.4, 3.4, 1, 20).translate(0, 0.5, 0), mat(C.dinheiro)); g.add(m); return m; });
    const D = VTZ.d2(ctx); const faixa = D.el('', { left: '114px', top: '330px', width: '1000px', textAlign: 'center', font: '800 64px/76px var(--fc)', padding: '34px 0', borderTop: '3px solid var(--sol)', borderBottom: '3px solid var(--sol)' });
    const xl = D.el('<b style="font:800 34px/40px var(--f)">planilha da conta</b><div style="display:flex;gap:8px;margin:14px 0 18px">' + ['Premissas', 'Conta', 'Cenários', 'Conferência'].map((a, i) => `<span style="padding:6px 14px;border-radius:8px 8px 0 0;font:600 24px/30px var(--f);background:${i === 3 ? '#1FD69B' : '#24364A'};color:${i === 3 ? '#07111C' : '#A9B8C4'}">${a}</span>`).join('') + '</div>' +
      ['lucro do ciclo', 'ROI', 'payback', 'P(lucro > 0)', 'cenários'].map((a) => `<div style="display:flex;justify-content:space-between;border-bottom:1px solid #24364A;padding:6px 0"><span>${a}</span><i class="ok" style="font-style:normal;color:#1FD69B">✓ Python = Excel</i></div>`).join(''),
      { left: '640px', top: '140px', width: '520px', rotate: '-4deg' }, 'a2d-card');
    const okEls = [...xl.querySelectorAll('.ok')];
    const pl = AV.placa(ctx, 'pl', 'sol');
    const BX = { grade: [X0 - 4, 0, Z0 - 6, X0 + 70, 12, 62], fant: [X0 - 4, 0, Z0 - 100, X0 + 84, 12, 62], custo: [-130, 0, -10, 130, 40, 70] };
    const c0 = { alvo: [0, 0, 0], elev: 34, azim: -4, dist: 400, fov: 30 };
    [['churn.1', BX.grade], ['churn.2', [X0 - 4, 0, Z0 - 6, X0 + 70, 12, 66]], ['churn.3', BX.fant], ['churn.4', BX.grade], ['custo.1', [X0 - 30, 0, Z0, X0 + 70, 12, 80]], ['custo.2', [-150, 0, 20, 0, 50, 70]],
      ['custo.3', [-90, 0, 30, -20, 56, 70]], ['custo.4', [-80, 0, 20, 100, 50, 70]], ['custo.5', [-40, 0, 4, 24, 30, 40]], ['custo.6', [-80, 0, 20, 100, 40, 70]], ['custo.7', [-80, 0, 20, 100, 40, 70]],
      ['custo.8', [-80, 0, 20, 20, 130, 70]], ['custo.9', [-80, 0, 20, 20, 150, 70]], ['custo.10', [-130, 0, 20, 110, 70, 70]], ['custo.11', [-40, 0, 20, 110, 70, 70]], ['custo.12', [-200, 0, -180, 130, 70, 70]],
      ['pergunta.1', BX.custo], ['churn@3.6.1', [X0 - 4, 0, Z0 - 6, X0 + 72, 12, 66]], ['churn@3.6.2', [X0 - 4, 0, Z0 - 6, X0 + 72, 12, 66]]].forEach(([id, b]) => { pp[id].bx = b; pp[id].cam = c0; });
    pp['custo.8'].cam = pp['custo.9'].cam = { alvo: [0, 0, 0], elev: 12, azim: -10, dist: 400, fov: 30 };
    pp['churn@3.6.2'].bx = [X0 - 4, 0, Z0 - 6, X0 + 200, 12, 66];
    const blk = (t) => (t < pp['churn@3.6.1'].ini ? 1 : t < (B.length ? pp[B[0][0]].ini : 1e12) ? 36 : 14);
    const cena = {
      id: 'duas_portas', prova: 'Perder gente é perder CAC; a pergunta é em quem investir.', passos,
      cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({ icones: q0 }),
      seek(t) {
        cena._t = t; const b = blk(t); I.alfa(1); I.u.uSpread.value = 0.3; I.u.uRespiro.value = 0.4; I.ordem(new Float32Array(I.n));
        const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, a); };
        [moedas, sbM, barra, refL, gap, repo, cofre, preco, ...fuga, ...piles, ...gomos, ...marcas].forEach((o) => vis(o, 0)); D.mostra(faixa, 0); D.mostra(xl, 0); pl.vis(0);
        if (b === 14) { if (VTZ.dp2) VTZ.dp2.seek(t, cena._b); return; }
        if (b === 36) { const k1 = u(t, 'churn@3.6.1'), k2 = u(t, 'churn@3.6.1') >= 1 ? 1 : 0; I.par(q0, q36, VTZ.clamp(k1 * 2), VTZ.clamp(k1 * 2), 0); if (k1 >= 0.5) I.par(q36, q36b, VTZ.clamp(k1 * 2 - 1), VTZ.clamp(k1 * 2 - 1), 30);
          void k2; const k = u(t, 'churn@3.6.2'); D.mostra(xl, k * 1.5); okEls.forEach((e, j) => (e.style.opacity = VTZ.clamp(k * 6 - 1 - j))); return; }
        // ---- 1.1
        const sai = u(t, 'churn.2', 'linear'), fan = u(t, 'churn.3'), dark = u(t, 'pergunta.1');
        if (t < pp['churn.2'].ini) { const k = u(t, 'churn.1'); I.par(q0, q0, 1, 1, 0); I.alfa(k); }
        else if (t < pp['churn.3'].ini) { I.ordem(Float32Array.from({ length: I.n }, (_, i) => { const j = saem.indexOf(i); return j < 0 ? 0 : j / nS * 0.9; })); I.u.uSpread.value = 0.12; I.par(q0, qF, sai, sai, 26); }
        else if (t < pp['custo.1'].ini) I.par(qF, qFG, fan * (1 - ja(t, 'churn.4') * 0.6), fan, 0);
        else if (t < pp['custo.2'].ini) I.par(qF, qM, u(t, 'custo.1'), u(t, 'custo.1'), 0);
        else if (t < pp['custo.3'].ini) I.par(qN0, qN, u(t, 'custo.2'), 1, 0);
        else if (t < pp['custo.12'].ini) I.parado(qN);
        else I.par(qSom, qSom2, u(t, 'custo.12', 'linear'), 1, 0);
        I.alfa(1 - 0.85 * dark);
        if (t >= pp['churn.4'].ini && t < pp['custo.1'].ini) pl.vis(VTZ.clamp(u(t, 'churn.4') * 3), 'churn');
        // moedas escorrendo (custo.1): uma por saída, para a frente e para fora
        const kf = u(t, 'custo.1', 'linear'); fuga.forEach((m, j) => { const x = X0 + j * 9 - kf * 120, z = 52 + kf * 40; m.position.set(x, 1 + 6 * Math.sin(kf * Math.PI), z); vis(m, t >= pp['custo.1'].ini && kf < 1 ? 1 - kf : 0); });
        // CAC: pilha empurrada (custo.2), etiqueta (custo.3); 1.1 até custo.9
        const kn = ja(t, 'custo.2'), xN = VTZ.lerp(-240, -60, VTZ.ease.viagem(kn)) + 10;
        moedas.position.set(xN, 0, 52); moedas.scale.y = hCac; sbM.position.set(xN, 0, 52); const vm = t >= pp['custo.2'].ini && t < pp['custo.10'].ini ? 1 : 0; vis(moedas, vm); vis(sbM, vm);
        if (t >= pp['custo.3'].ini && t < pp['custo.4'].ini) pl.vis(VTZ.clamp(u(t, 'custo.3') * 3), 'CAC ' + 'R$ ' + VTZ.fmtNum(num.cac * VTZ.ease.contagem(u(t, 'custo.3')), { dec: 0 }));
        // preço fatiado (custo.5): taxa e servir saem, sobra a margem
        const k5 = u(t, 'custo.5'); if (t >= pp['custo.5'].ini && t < pp['custo.8'].ini) { vis(preco, 1); fat[2].m.position.set(k5 * 30, fat[2].y0 - k5 * 4, 0); vis(fat[2].m, 1 - VTZ.clamp(k5 * 1.4 - 0.3)); fat[1].m.position.set(-k5 * 30, fat[1].y0, 0); vis(fat[1].m, 1 - VTZ.clamp(k5 * 1.4 - 0.4)); vis(fat[0].m, 1); }
        // LTV: barra deitada cresce gomo a gomo (custo.4), encolhe com churn maior (custo.6), assenta (custo.7); em pé ao lado do CAC (custo.8–9)
        const k4 = u(t, 'custo.4', 'linear'), enc = Math.sin(Math.PI * u(t, 'custo.6')) * 0.33, comp = lLtv * (t < pp['custo.5'].ini ? Math.floor(k4 * 10) / 10 + 0.02 : 1) * (1 - enc);
        const k8 = VTZ.ease.viagem(u(t, 'custo.8')); ltv.rotation.z = (Math.PI / 2) * k8; ltv.position.set(VTZ.lerp(-20, -36, k8), 0, 52); marcas.forEach((m, j) => { m.position.set(-41, hCac * (j + 1), 52); vis(m, t >= pp['custo.8'].ini && t < pp['custo.10'].ini ? VTZ.clamp(u(t, 'custo.8') * 2 - 1) : 0); });
        barra.scale.x = Math.max(0.01, comp); vis(barra, t >= pp['custo.4'].ini && t < pp['custo.10'].ini ? 1 : 0); gomos.forEach((m, k) => vis(m, barra.visible && (k + 1) * (num.marg / U) < comp - 0.5 ? 0.9 : 0));
        if (t >= pp['custo.7'].ini && t < pp['custo.8'].ini) pl.vis(VTZ.clamp(u(t, 'custo.7') * 3), 'LTV R$ ' + VTZ.fmtNum(num.ltv, { dec: 0 }));
        if (t >= pp['custo.8'].ini && t < pp['custo.10'].ini) pl.vis(VTZ.clamp(u(t, 'custo.8') * 2 - 1), VTZ.fmtNum(num.ltv / num.cac, { dec: 1 }) + ' CACs');
        // referência 3× e a falta em coral (custo.9)
        const k9 = u(t, 'custo.9'); refL.position.set(-42, hCac * num.ref, 52); vis(refL, t >= pp['custo.9'].ini && t < pp['custo.10'].ini ? k9 : 0);
        gap.position.set(-39, lLtv, 52); gap.scale.y = Math.max(0.01, (hCac * num.ref - lLtv) * k9); vis(gap, refL.visible ? 1 : 0);
        // reposição: as saídas viram pilhas de CAC que se somam num pilar coral (custo.10); cofre do CRM (custo.11)
        const k10 = u(t, 'custo.10'); piles.forEach((m, j) => { m.position.set(VTZ.lerp(X0 + j * 9, 70, VTZ.clamp(k10 * 2 - 1)), 0, VTZ.lerp(52, 30, VTZ.clamp(k10 * 2 - 1))); m.scale.y = hCac * 0.25; vis(m, t >= pp['custo.10'].ini && k10 < 0.98 ? 1 : 0); });
        const H = 70 / num.repo; S.altura(repo, num.repo * H * VTZ.clamp(k10 * 2 - 1)); vis(repo, t >= pp['custo.10'].ini && k10 > 0.5 ? 1 : 0);
        S.altura(cofre, num.crm * H * u(t, 'custo.11', 'chegada')); vis(cofre, t >= pp['custo.11'].ini ? 1 : 0); if (t >= pp['custo.10'].ini) { vis(repo, 1); }
        if (dark > 0) { [moedas, barra, repo, cofre].forEach((o) => o.visible && S.alfa(o, 1 - 0.85 * dark)); }
        // a pergunta (escrita palavra por palavra)
        const pal = 'Em quem investir? Quanto rende?'.split(' '), kq = u(t, 'pergunta.2', 'linear');
        D.mostra(faixa, dark); D.txt(faixa, pal.map((w, j) => `<span style="opacity:${VTZ.clamp(kq * pal.length * 1.3 - j).toFixed(2)}">${w}</span>`).join(' '));
      },
      ancoras() { const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        if (cena._t < pp['custo.1'].ini) return { pl: w(X0 + 30, 14, 52), p2: w(175, 40, 0) };
        return { p2: w(175, 40, 0), pl: ltv.rotation.z > 0.1 ? w(-36, lLtv + 8, 52) : barra.visible ? w(-20 + barra.scale.x / 2, 12, 52) : w(moedas.position.x, hCac + 6, 52) }; },
    };
    cena._b = { ctx, I, S, g, D, pp, u };
    // ---- Aula 0 (0.2, 0.3): apelidos para os passos acima + 4 provas novas (taxa × contagem, fio da receita, alavanca, cadeados)
    const X = [], mk = (o) => { g.add(o); X.push(o); return o; }, V = VTZ.ease.viagem, ch = VTZ.ease.chegada, cl = VTZ.clamp, tp = () => ctx.mundo.tempo.value;
    const B25 = VTZ.num('base.reconciliacao.0.ativos', 8540), B26 = VTZ.num('base.reconciliacao.2.ativos', 14319), r25 = VTZ.num('base.churn_medio_2025', 0.056), r26 = VTZ.num('base.churn_medio_2026', 0.066);
    // (a) taxa × contagem: pilar cinza = base (60 u = base de set/26); pilar coral = saídas do mês (40 u = as de 2026); faixa Sol = saídas de 2026 se a taxa fosse a de 2025
    const pb = [B25, B26].map((v, j) => { const m = mk(S.pilar(24, 24, C.neutro)); m.position.set(j ? 40 : -60, 0, 0); return m; }), ps = [B25 * r25, B26 * r26].map((v, j) => { const m = mk(S.pilar(14, 14, C.pulso)); m.position.set(j ? 70 : -30, 0, 0); return m; });
    const mesmo = mk(new T.Mesh(new T.BoxGeometry(22, 0.9, 22), new T.MeshBasicMaterial({ color: C.sol, transparent: true }))), anos = mk(AV.sprite('2025      2026', '#EEF3F1', 10)); anos.position.set(5, -2, 26); anos.scale.multiplyScalar(1.4);
    function taxa(t, f) { I.alfa(0); const k1 = ch(cl(f * 2.4)), k2 = ch(cl(f * 2.4 - 1)), sc = 60 / B26, se = 40 / (B26 * r26);
      S.altura(pb[0], B25 * sc * k1); S.altura(ps[0], B25 * r25 * se * k1); S.altura(pb[1], B26 * sc * k2); S.altura(ps[1], B26 * r26 * se * k2); [...pb, ...ps].forEach((m) => S.alfa(m, 1)); S.alfa(anos, k1);
      const km = cl(f * 3 - 2); mesmo.position.set(70, B26 * r25 * se, 0); S.alfa(mesmo, km); }
    // (b) fio da receita: 100 fios = as 100 pessoinhas; a cada mês (jan→set) se rompem os que saíram (taxa de 2026) e não voltam
    const fios = [...Array(100).keys()].map((k) => { const m = mk(new T.Mesh(new T.BoxGeometry(1, 0.7, 0.8).translate(0.5, 0, 0), new T.MeshStandardMaterial({ color: C.dinheiro, emissive: new T.Color(C.dinheiro).multiplyScalar(0.2), transparent: true }))); return m; });
    const corte = [...Array(100).keys()].map((k) => { const ord = k % 2 ? 99 - (k >> 1) : k >> 1; void ord; return k; }), mesCorte = new Float32Array(100);
    { const lado = [...Array(100).keys()].sort((a, b) => Math.abs(a - 49.5) - Math.abs(b - 49.5)).reverse(); let m = 0; lado.forEach((k, j) => { while (m < 9 && j >= 100 * (1 - Math.pow(1 - r26, m + 1))) m++; mesCorte[k] = j < 100 * (1 - Math.pow(1 - r26, 9)) ? m + 1 : 99; }); } void corte;
    const caps = fios.map(() => mk(new T.Mesh(new T.BoxGeometry(2.4, 1.4, 0.9), new T.MeshStandardMaterial({ color: C.pulso, emissive: new T.Color(C.pulso).multiplyScalar(0.3), transparent: true }))));
    const meses = mk(AV.sprite('jan  fev  mar  abr  mai  jun  jul  ago  set', '#A9B8C4', 7)); meses.scale.multiplyScalar(1.5);
    function fio(t, f) { I.alfa(0); const XM = (m) => -120 + m * 27, mm = f * 10.5; S.alfa(meses, cl(f * 4)); meses.position.set(0, 0, 50);
      fios.forEach((o, k) => { const c = mesCorte[k], fim = Math.min(9, c, mm); o.position.set(XM(0), 1.5, -40 + k * 0.8); o.scale.x = Math.max(0.01, XM(fim) - XM(0)); S.alfa(o, 1); const cp = caps[k]; if (c < 99 && mm > c) { const q = cl((mm - c) * 1.5); cp.position.set(XM(c) + 1.2 + q * 6, 1.5 - q * 1.2, -40 + k * 0.8); S.alfa(cp, 1 - 0.5 * q); } }); }
    // (c) alavanca: +5% de retenção (cubo verde) num braço longo levanta o bloco do lucro, que quase dobra
    const apoio = mk(new T.Mesh(new T.ConeGeometry(8, 14, 4), new T.MeshStandardMaterial({ color: C.neutro, transparent: true }))); apoio.position.set(0, 7, 0);
    const tabua = mk(new T.Group()); tabua.position.set(0, 14.6, 0); const tb = new T.Mesh(new T.BoxGeometry(150, 2, 12), new T.MeshStandardMaterial({ color: 0x8a6a3a, transparent: true })); tabua.add(tb);
    const peso = new T.Mesh(new T.BoxGeometry(8, 8, 8), new T.MeshStandardMaterial({ color: C.vital, emissive: new T.Color(C.vital).multiplyScalar(0.25), transparent: true })); peso.position.set(-66, 5, 0); tabua.add(peso);
    const lucro = new T.Mesh(new T.BoxGeometry(28, 1, 20).translate(0, 0.5, 0), new T.MeshStandardMaterial({ color: C.sol, emissive: new T.Color(C.sol).multiplyScalar(0.18), transparent: true })); lucro.position.set(54, 1, 0); tabua.add(lucro);
    function alavanca(t, f) { I.alfa(0); const k = V(cl((f - 0.15) / 0.6)); S.alfa(apoio, 1); S.alfa(tabua, ch(cl(f * 4))); tabua.rotation.z = 0.16 * k; peso.position.y = 5 + (1 - ch(cl(f * 3))) * 40; lucro.scale.y = 22 * (1 + 0.9 * k); }
    // (d) quatro cadeados descem sobre a grade com as saídas paradas
    const cads = [0, 1, 2, 3].map((j) => { const c = mk(AV.cadeado(j + 1)); c.scale.setScalar(1.3); return c; });
    function cadeados(t, f) { cads.forEach((c, j) => { const k = ch(cl(f * 2 - j * 0.18)); c.position.set(-78 + j * 52, (1 - k) * 120 + Math.abs(Math.sin(k * Math.PI)) * 4, 86); S.alfa(c, cl(k * 3)); }); }
    const ce = VTZ.apelidos(cena, [['churn@0.2.1', 'duas_portas', 'churn', 1, '0.2', ['churn.1', 'churn.1']], ['churn@0.2.2', 'duas_portas', 'churn', 2, '0.2', ['churn.2', 'churn.3']],
      ['churn@0.2.3', 'duas_portas', 'churn', 3, '0.2', ['churn@1.4.3', 'churn@1.4.3']], ['churn@0.2.4', 'duas_portas', 'churn', 4, '0.2', ['churn.1'], taxa],
      ['custo@0.2.1', 'duas_portas', 'custo', 1, '0.2', ['custo.2', 'custo.3']], ['custo@0.2.2', 'duas_portas', 'custo', 2, '0.2', ['custo.10', 'custo.10']], ['custo@0.2.3', 'duas_portas', 'custo', 3, '0.2', ['churn.1'], fio],
      ['custo@0.2.4', 'duas_portas', 'custo', 4, '0.2', ['churn.1'], alavanca], ['custo@0.2.5', 'duas_portas', 'custo', 5, '0.2', ['custo.12', 'custo.12'], () => { repo.visible = false; cofre.visible = false; }], ['custo@0.2.6', 'duas_portas', 'custo', 6, '0.2', ['churn.2', 'fim']],
      ['custo@0.2.7', 'duas_portas', 'custo', 7, '0.2', ['churn.2', 'fim'], cadeados], ['portas@0.3.1', 'duas_portas', 'portas', 1, '0.3', ['portas.3', 'portas.4']], ['portas@0.3.2', 'duas_portas', 'portas', 2, '0.3', ['portas.7', 'portas.8']],
      // Aula 1 depois dos cortes (§13.2): 1.1 só tem o CAC já conhecido e o LTV; 1.4.18 foi fundido no 1.4.19
      ['custo@1.1.1', 'duas_portas', 'custo', 1, '1.1', ['custo.2', 'custo.3']], ['custo@1.1.2', 'duas_portas', 'custo', 2, '1.1', ['custo.4', 'custo.4']], ['custo@1.1.3', 'duas_portas', 'custo', 3, '1.1', ['custo.5', 'custo.5']],
      ['custo@1.1.4', 'duas_portas', 'custo', 4, '1.1', ['custo.6', 'custo.6']], ['custo@1.1.5', 'duas_portas', 'custo', 5, '1.1', ['custo.7', 'custo.7']], ['custo@1.1.6', 'duas_portas', 'custo', 6, '1.1', ['custo.8', 'custo.8']],
      ['custo@1.1.7', 'duas_portas', 'custo', 7, '1.1', ['custo.9', 'custo.9']],
      ['portas@1.4.7', 'duas_portas', 'portas', 7, '1.4', ['portas.7', 'portas.8']], ['portas@1.4.8', 'duas_portas', 'portas', 8, '1.4', ['portas.9', 'portas.9']], ['portas@1.4.9', 'duas_portas', 'portas', 9, '1.4', ['portas.10', 'portas.10']]]);
    const ap = (id, bx) => { const a = ce.apelido && ce.apelido(id); if (a) { a.bx = bx; a.cam = c0; } };
    ap('churn@0.2.4', [-76, 0, -14, 86, 62, 30]); ap('custo@0.2.3', [-124, 0, -44, 132, 6, 50]); { const a = ce.apelido && ce.apelido('custo@0.2.3'); if (a) a.cam = { ...c0, elev: 60 }; } ap('custo@0.2.4', [-80, 0, -14, 84, 60, 14]); ap('custo@0.2.7', [X0 - 30, 0, Z0 - 6, X0 + 190, 30, 100]); [['portas@0.3.1', [-130, 0, -40, 110, 32, 40]], ['portas@0.3.2', [0, 0, -45, 205, 50, 45]]].forEach(([id, bx]) => { const a = ce.apelido && ce.apelido(id); if (a) { a.bx = bx; a.cam = { alvo: [0, 0, 0], elev: 30, azim: -8, dist: 400, fov: 30 }; } });
    const L2 = VTZ.dp2 ? VTZ.dp2.passos : [], noDp2 = ['churn@0.2.3', 'portas@0.3.1', 'portas@0.3.2', 'portas@1.4.7', 'portas@1.4.8', 'portas@1.4.9'].map((id) => ce.apelido && ce.apelido(id)).filter(Boolean);
    const dentro = (t) => (L2.length && t >= pp[L2[0][0]].ini && t < pp[L2[L2.length - 1][0]].fim) || noDp2.some((a) => t >= a.ini && t < a.fim);
    const s1 = ce.seek; ce.seek = (t) => { X.forEach((o) => { o.visible = false; }); if (VTZ.dp2 && !dentro(t)) VTZ.dp2.seek(-1, cena._b); s1(t); };
    return ce;
  };
})();
