/* v_conta.js · vídeo: a conta do deck (conta.js, passo 'conta' = as 5 linhas) + 3.6 cenários (2D) + 4.5 kpis (abas de anexo).
   O espectador entende: "o lucro do ciclo é positivo em ~9 de 10 sorteios das premissas; o mês em regime é metade do ciclo; reter
   custa uma fração do CAC; com implantação, equipe e revisão o projeto se paga no mês 8; no pessimista não se paga em 12 meses".
   Mapeamento: pontinhos = lucro do ciclo em sorteios das premissas (quantis da normal ajustada ao IC90 do bootstrap; coral < 0) ·
   pilar que se parte = ciclo → mês · barras lado a lado = custo por retido × CAC · pilha coral = custo de caixa por mês (IA destacada) ·
   linha do tempo de 12 meses: bloco coral = implantação, blocos pequenos = equipe/mês; curva = caixa acumulado (pino = payback) ·
   3 pilares = pessimista, base, otimista · bandeira = ponto de parada. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.conta = function (ctx) {
    const base = VTZ.cenas.conta(ctx), bp = base.passos, B = {}; bp.forEach((p) => (B[p.id] = p));
    const ex = [...Array(11).keys()].map((k) => ['cenarios@3.6.' + (k + 1), 2400]).concat([...Array(5).keys()].map((k) => ['kpis@4.5.' + (k + 1), 2400]));
    let t0 = bp[bp.length - 1].fim; const exs = ex.map(([id, dur]) => { const p = { id, dur, ini: t0 }; t0 += dur; p.fim = t0; return p; });
    const passos = bp.concat(exs), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const em = (id, t) => t >= pp[id].ini && t < pp[id].fim, k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id));
    const N = { m: VTZ.num('roi_v2.bootstrap.integrado.media_brl', 33600), lo: VTZ.num('roi_v2.bootstrap.integrado.ic90_brl.0', -6600), hi: VTZ.num('roi_v2.bootstrap.integrado.ic90_brl.1', 79700),
      ciclo: VTZ.num('roi_v2.ciclo.lucro_ciclo_brl', 34000), mes: VTZ.num('roi_v2.regime.lucro_mes_brl', 17000), cpr: VTZ.num('roi_v2.ciclo.custo_por_retido_caixa_brl', 25), cac: VTZ.num('mercado.cac', 118),
      imp: VTZ.num('roi_v2.payback_projeto.premissas.implantacao_brl', 26400), rev: VTZ.num('roi_v2.payback_projeto.premissas.revisao_humana_mes_brl', 2100), mlo: VTZ.num('roi_v2.payback_projeto.premissas.mlops_mes_brl', 1900),
      pb: VTZ.num('roi_v2.payback_projeto.com_implantacao_revisao_mlops.payback_meses', 8), pb0: VTZ.num('roi_v2.payback_ciclo_meses', 1), cxP: VTZ.num('roi_v2.payback_projeto.pessimista_com_custos.caixa_mensal_regime_brl', 360),
      pes: VTZ.num('roi_v2.cenarios.pessimista.lucro_mes_regime_brl', 1300), bas: VTZ.num('roi_v2.cenarios.base.lucro_mes_regime_brl', 17000), oti: VTZ.num('roi_v2.cenarios.otimista.lucro_mes_regime_brl', 32700),
      c: [VTZ.num('roi_v2.regime.custos_caixa_mes_brl.email_push', 57), VTZ.num('roi_v2.regime.custos_caixa_mes_brl.whatsapp', 150), VTZ.num('roi_v2.regime.custos_caixa_mes_brl.ligacao_cs', 1296), VTZ.num('roi_v2.regime.custos_caixa_mes_brl.cupom', 416), VTZ.num('roi_v2.regime.custos_caixa_mes_brl.ia', 500)] };
    const D = VTZ.d2(ctx), sv = D.svg(), no = (tag, at, pai) => D.no(pai || sv, tag, at), txt = (s, at, pai) => { const e = no('text', Object.assign({ fill: '#EEF3F1', 'font-size': 28, 'font-family': 'Archivo' }, at), pai); e.textContent = s; return e; };
    const brl = (v) => (v < 0 ? '−' : '') + 'R$ ' + VTZ.fmtNum(Math.abs(v) / 1000, { dec: 1 }) + ' mil';
    // nuvem do bootstrap: 300 quantis da normal ajustada ao IC90
    const sd = (N.hi - N.lo) / 3.29, inv = (p) => { const a = [-39.6968, 220.9461, -275.9285, 138.3578, -30.6648, 2.5066], b = [-54.4761, 161.5858, -155.6990, 66.8013, -13.2807], c = [-0.00778, -0.32240, -2.40076, -2.54973, 4.37466, 2.93816], d = [0.00778, 0.32247, 2.44513, 3.75440];
      const q = p - 0.5; if (Math.abs(q) < 0.425) { const r = q * q; return (q * (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5])) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
      const r = Math.sqrt(-Math.log(p < 0.5 ? p : 1 - p)), x = (((((c[0] * r + c[1]) * r + c[2]) * r + c[3]) * r + c[4]) * r + c[5]) / ((((d[0] * r + d[1]) * r + d[2]) * r + d[3]) * r + 1); return p < 0.5 ? x : -x; };
    const gB = no('g', {}), XB = (v) => 614 + (v / 120000) * 1000; no('line', { x1: XB(0), x2: XB(0), y1: 120, y2: 700, stroke: '#EEF3F1', 'stroke-width': 3 }, gB); txt('lucro = 0', { x: XB(0) + 10, y: 140, fill: '#A9B8C4', 'font-size': 24 }, gB);
    const bols = [...Array(300).keys()].map((i) => { const v = N.m + sd * inv((i + 0.5) / 300), col = Math.floor(v / 4000); return no('rect', { x: XB(col * 4000), y: 0, width: 16, height: 6, rx: 2, fill: v < 0 ? '#FF7563' : '#1FD69B' }, gB); });
    const pilha = {}; bols.forEach((r, i) => { const x = r.getAttribute('x'); pilha[x] = (pilha[x] || 0) + 1; r.setAttribute('y', 690 - pilha[x] * 8); });
    // barras: ciclo→mês, custo por retido × CAC, custos do mês (IA), cenários
    const bar = (x, w, cor, pai) => no('rect', { x, width: w, rx: 6, fill: cor }, pai), YB = 700, HB = (v, esc) => v * esc;
    const gC = no('g', {}), bCiclo = bar(200, 120, '#4F6BFF', gC), bMes = bar(340, 120, '#4F6BFF', gC), tCiclo = txt('ciclo', { x: 260, y: 740, 'text-anchor': 'middle', fill: '#A9B8C4' }, gC), tMes = txt('mês', { x: 400, y: 740, 'text-anchor': 'middle', fill: '#A9B8C4' }, gC);
    const bCpr = bar(620, 120, '#1FD69B', gC), bCac = bar(780, 120, '#7C96FF', gC); txt('custo por retido', { x: 680, y: 740, 'text-anchor': 'middle', fill: '#A9B8C4', 'font-size': 24 }, gC); txt('CAC', { x: 840, y: 740, 'text-anchor': 'middle', fill: '#A9B8C4', 'font-size': 24 }, gC);
    const segC = N.c.map((v, j) => bar(1000, 120, j === 4 ? '#E571A8' : '#FF7563', gC)); const tIA = txt('IA', { x: 1135, y: 0, fill: '#E571A8', 'font-weight': 800 }, gC);
    // linha do tempo de 12 meses, implantação, equipe, curvas de caixa
    const gT = no('g', {}), XM = (m) => 100 + m * 85, YC = (v) => 420 - v / 300; no('line', { x1: XM(0), x2: XM(12), y1: YC(0), y2: YC(0), stroke: '#A9B8C4', 'stroke-width': 3 }, gT);
    for (let m = 0; m <= 12; m += 2) txt(String(m), { x: XM(m), y: YC(0) + 36, 'text-anchor': 'middle', fill: '#A9B8C4', 'font-size': 22 }, gT); txt('meses', { x: XM(12) + 10, y: YC(0) + 36, fill: '#A9B8C4', 'font-size': 22 }, gT);
    const bImp = bar(XM(0) + 4, 60, '#FF7563', gT), eq = [...Array(12).keys()].map((m) => bar(XM(m + 1) - 20, 24, '#FF7563', gT)), hEq = (N.rev + N.mlo) / 300;
    const curva = (pb) => [...Array(13).keys()].map((m) => [XM(m), YC(-N.imp + (N.imp / pb) * m)]), cv = no('path', { fill: 'none', stroke: '#1FD69B', 'stroke-width': 5 }, gT), cv0 = no('path', { fill: 'none', stroke: '#4FB3E0', 'stroke-width': 4, 'stroke-dasharray': '10 8' }, gT);
    const cvP = no('path', { fill: 'none', stroke: '#FF7563', 'stroke-width': 5 }, gT), pino = no('circle', { r: 12, fill: '#FFD25E' }, gT), band = txt('⚑', { x: XM(6), y: YC(-N.imp) - 20, 'font-size': 48, fill: '#FF7563' }, gT);
    const path = (pts, a) => { const n = Math.max(1, Math.round(a * (pts.length - 1))), ok = pts.findIndex(([, y]) => y < 80); return pts.slice(0, Math.min(n + 1, ok < 0 ? 99 : ok + 1)).map(([x, y], j) => (j ? 'L' : 'M') + x.toFixed(1) + ' ' + Math.max(80, Math.min(780, y)).toFixed(1)).join(' '); };
    const gS = no('g', {}), cen = [['pessimista', N.pes, '#FF7563'], ['base', N.bas, '#4F6BFF'], ['otimista', N.oti, '#1FD69B']].map(([nm, v, cor], j) => { const r = bar(300 + j * 220, 140, cor, gS); txt(nm, { x: 370 + j * 220, y: 740, 'text-anchor': 'middle', fill: '#A9B8C4' }, gS); return { r, v }; });
    // 4.5: abas de anexo A–F; duas fichas
    const abas = ['A', 'B', 'C', 'D', 'E', 'F'].map((a, j) => D.el(`<b>Anexo ${a}</b><small></small>`, { left: 60 + j * 190 + 'px', top: '300px', width: '170px' }, 'a2d-card'));
    const fichas = [['enunciado e dados', ''], ['case v2', 'não se reproduz']].map(([a, s], j) => D.el(`<b style="font:800 34px/40px var(--f)">${a}</b>` + (s ? `<div style="margin-top:12px;display:inline-block;background:#FF7563;color:#07111C;padding:4px 12px;border-radius:8px;font:800 26px/30px var(--f);rotate:-4deg">${s}</div>` : ''), { left: 200 + j * 440 + 'px', top: '260px', width: '380px', height: '200px' }, 'a2d-card'));
    const c0 = { alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 };
    return {
      id: 'conta', prova: base.prova, passos, entrada: base.entrada, saida: base.saida,
      cam: (t) => (t < exs[0].ini ? base.cam(t) : c0), caixa: base.caixa ? (t) => (t < exs[0].ini ? base.caixa(t) : null) : undefined,
      seek(t) {
        const A = (e, a) => e.setAttribute('opacity', VTZ.clamp(a).toFixed(3));
        [gB, gC, gT, gS].forEach((e) => A(e, 0)); abas.forEach((e) => D.mostra(e, 0)); fichas.forEach((e) => D.mostra(e, 0));
        if (t < exs[0].ini) { base.seek(t); return; }
        base.seek(B.conta ? B.conta.fim - 1 : 0); for (const p in ctx.P) ctx.P[p].alfa(0); VTZ.sol.alfa(ctx.grupo, 0);
        const c = (n) => k('cenarios@3.6.' + n, t), e = (n) => em('cenarios@3.6.' + n, t);
        if (t < pp['kpis@4.5.1'].ini) {
          if (e(1)) { A(gB, 1); bols.forEach((r, i) => A(r, VTZ.clamp(c(1) * 1.6 - (i % 37) / 60))); }
          if (e(2) || e(3) || e(4)) { A(gC, 1); const esc = 0.012; const s2 = c(2);
            bCiclo.setAttribute('height', HB(N.ciclo, esc)); bCiclo.setAttribute('y', YB - HB(N.ciclo, esc)); A(bCiclo, e(2) ? 1 : 0.25); A(tCiclo, e(2) ? 1 : 0.25);
            bMes.setAttribute('height', HB(N.mes, esc) * s2); bMes.setAttribute('y', YB - HB(N.mes, esc) * s2); A(bMes, e(2) ? 1 : 0.25); A(tMes, e(2) ? 1 : 0.25);
            const e3 = 2.4; bCpr.setAttribute('height', N.cpr * e3 * c(3)); bCpr.setAttribute('y', YB - N.cpr * e3 * c(3)); bCac.setAttribute('height', N.cac * e3 * c(3)); bCac.setAttribute('y', YB - N.cac * e3 * c(3)); A(bCpr, e(3) || e(4) ? (e(4) ? 0.25 : 1) : 0); A(bCac, bCpr.getAttribute('opacity'));
            let y = YB; segC.forEach((r, j) => { const h = N.c[j] * 0.2 * c(4); y -= h; r.setAttribute('y', y); r.setAttribute('height', h); A(r, e(4) ? (j === 4 ? 1 : 0.55) : 0); if (j === 4) tIA.setAttribute('y', y + h / 2 + 10); }); A(tIA, e(4) ? c(4) : 0); }
          if (t >= pp['cenarios@3.6.5'].ini && t < pp['cenarios@3.6.10'].ini || e(11)) { A(gT, 1);
            bImp.setAttribute('height', N.imp / 300 * c(5)); bImp.setAttribute('y', YC(0)); eq.forEach((r, m) => { const a = VTZ.clamp(c(6) * 12 - m); r.setAttribute('height', hEq * a); r.setAttribute('y', YC(0)); A(r, a > 0 ? 1 : 0); });
            cv.setAttribute('d', path(curva(N.pb), c(7))); A(cv, c(7) > 0 && !e(11) ? 1 : 0.3); pino.setAttribute('cx', XM(N.pb)); pino.setAttribute('cy', YC(0)); A(pino, c(7) > 0.95 ? 1 : 0);
            cv0.setAttribute('d', path(curva(Math.max(0.5, N.pb0)).map(([x, y]) => [x, y]), c(8))); A(cv0, e(8) || e(9) ? 1 : 0);
            cvP.setAttribute('d', path([...Array(13).keys()].map((m) => [XM(m), YC(-N.imp + N.cxP * m)]), c(11))); A(cvP, e(11) ? 1 : 0); A(band, e(11) ? c(11) : 0);
            if (e(9)) { const f = 1 + 0.35 * Math.sin(u(t, 'cenarios@3.6.9', 'linear') * Math.PI * 2); cv.setAttribute('d', path(curva(N.pb / f), 1)); } }
          if (e(10)) { A(gS, 1); cen.forEach((o, j) => { const h = o.v / 100 * VTZ.clamp(c(10) * 3 - j); o.r.setAttribute('height', h); o.r.setAttribute('y', 700 - h); }); }
        } else {
          const q = (n) => k('kpis@4.5.' + n, t), eq_ = (n) => em('kpis@4.5.' + n, t);
          if (eq_(1)) { base.seek(B.kpis ? B.kpis.fim - 1 : 0); for (const p in ctx.P) ctx.P[p].alfa(1); VTZ.sol.alfa(ctx.grupo, 1); }
          if (t >= pp['kpis@4.5.2'].ini && t < pp['kpis@4.5.5'].ini) abas.forEach((e, j) => { D.mostra(e, j === 0 ? q(2) * 2 : VTZ.clamp(q(4) * 6 - (j - 1))); e.style.translate = '0px ' + (j === 0 && eq_(3) ? -80 * q(3) : 0) + 'px'; });
          // aba A: linha do tempo de pinos datados que se acendem ao longo da fala; um fica coral (decisão mudada)
          if (eq_(3)) { const kq = u(t, 'kpis@4.5.3', 'linear'); abas[0].querySelector('small').innerHTML = [...Array(6).keys()].map((j) => `<i style="display:inline-block;width:14px;height:14px;margin:6px 4px 0 0;border-radius:7px;background:${kq * 7 > j + 1 ? (j === 3 ? '#FF7563' : '#1FD69B') : '#24364A'}"></i>`).join('') + (kq > 0.65 ? '<br><span style="color:#FF7563">decisão mudada</span>' : ''); }
          const tau = ctx.mundo.tempo.value / 1000; abas.forEach((e, j) => { e.style.rotate = (Math.sin(tau * 0.9 + j) * 1.2).toFixed(2) + 'deg'; }); fichas.forEach((e, j) => { e.style.rotate = (Math.sin(tau * 0.8 + j * 2) * 1.5).toFixed(2) + 'deg'; });
          if (eq_(5)) fichas.forEach((e, j) => D.mostra(e, VTZ.clamp(q(5) * 3 - j)));
        }
      },
      ancoras: base.ancoras,
    };
  };
})();
