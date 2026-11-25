/* mesa.js · Aula 0 (0.4), 2D em papel. O espectador entende: "o grupo trabalha para a VP, que leva a decisão ao Conselho; a pergunta
   vira 8 objetivos em escada (cada degrau usa o anterior) e 5 peças; há entregas com data por trilha; a nota vem de 3 critérios por
   trilha e de escolhas defendidas com número; a versão 'v2' do case não se reproduz com os dados".
   Mapeamento: folha de papel = a mesa de trabalho · bloco aceso = quem fala com quem (cadeia) · pessoinha com pasta Sol = a VP levando
   a proposta · balão = o registro de cada público (glifo: número + incerteza + marcos; regra + mensagem) · degrau = objetivo (altura =
   ordem; aceso = em exame); patamar = tipo de análise · bloco na rota = peça do sistema (os degraus se fundem nelas) · linha do tempo =
   semanas 5 e 10; faixa = trilha; cartão = entrega · altura da barra = peso do critério (pela chave) · selo Sol = o que leva à nota
   máxima · ficha = versão dos números (carimbo coral = não se reproduz). */
(function () {
  const VTZ = window.VTZ;
  VTZ.cenasAula.mesa = function (ctx) {
    const cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, ch = VTZ.ease.chegada;
    const L = [['papel', 4], ['escada', 5], ['entregas', 3], ['rubrica', 6]], lst = []; L.forEach(([p, m]) => { for (let k = 1; k <= m; k++) lst.push([p + '.' + k, VTZ.durFala('mesa', p, k, '0.4', 5000)]); });
    const passos = VTZ.mkPassos(lst), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = (t, id, e) => VTZ.trecho(t, pp[id].ini, pp[id].dur, e || 'viagem'), ja = (t, id) => t >= pp[id].ini;
    const N = { p40: VTZ.num('ext.guia.peso_40', 0.4), p20: VTZ.num('ext.guia.peso_20', 0.2), v2p: VTZ.num('ext.case_v2.pagantes', 0), v2c: VTZ.num('ext.case_v2.churn', 0), p: VTZ.num('base.ativos_30_09', 0), c: VTZ.num('base.churn_medio_2026', 0) };
    const int = (v) => VTZ.fmtNum(v, { dec: 0 }), pct = (v, d) => VTZ.fmtNum(v * 100, { dec: d == null ? 1 : d }) + '%';
    const TI = '#0D1B2A', SE = '#4A5A68', FI = '#C5CEC9', VT = '#007653', CT = '#C43B15', SOL = '#FFC83D', VE = '#00C389';
    const D = VTZ.d2(ctx, { cls: 'mesa2d' }), NS = 'http://www.w3.org/2000/svg';
    D.el('', { left: '0px', top: '0px', width: '1228px', height: '830px', background: '#F5F8F6', borderRadius: '28px', boxShadow: '0 30px 80px rgba(0,0,0,.45)' });
    const sv = D.svg(); const no = (tag, at, pai) => D.no(pai || sv, tag, at);
    const E = (html, x, y, css) => D.el(html, Object.assign({ left: x + 'px', top: y + 'px', color: TI }, css || {}));
    const olho = (s) => `<div style="font:400 28px/34px var(--fm);letter-spacing:.08em;color:${SE}">${s}</div>`;
    const bloco = (o, s, w) => `<div style="width:${w}px;border-top:3px solid ${TI};padding-top:12px">${olho(o)}<div style="font:800 44px/50px var(--f);margin-top:6px">${s}</div></div>`;
    const op = (e, a, dy) => D.mostra(e, a, dy == null ? 14 : dy);
    // ---- A · papel: a cadeia, a VP com a pasta, os dois registros, a pergunta
    const nos = [['NÓS', 'Grupo 12'], ['QUEM LEVA', 'VP de Crescimento e Retenção'], ['QUEM DECIDE', 'Conselho de Administração']].map(([o, s], j) => E(bloco(o, s, 330), 50 + j * 392, 56));
    const setas = [0, 1].map((j) => no('path', { d: `M${392 + j * 392} 150 L${432 + j * 392} 150 M${420 + j * 392} 138 L${432 + j * 392} 150 L${420 + j * 392} 162`, stroke: TI, 'stroke-width': 5, fill: 'none', 'stroke-linecap': 'round' }));
    const vp = no('g', {}); no('circle', { cx: 0, cy: -58, r: 17, fill: TI }, vp); no('rect', { x: -18, y: -38, width: 36, height: 54, rx: 12, fill: TI }, vp); no('rect', { x: 14, y: -20, width: 34, height: 26, rx: 4, fill: SOL, stroke: TI, 'stroke-width': 3 }, vp);
    const mesa = no('g', {}); no('rect', { x: 340, y: 500, width: 548, height: 22, rx: 6, fill: '#B5BFBA' }, mesa); [370, 840].forEach((x) => no('rect', { x, y: 522, width: 16, height: 56, fill: '#B5BFBA' }, mesa));
    const balao = (x, ttl, glifo) => E(`<div style="background:#FFFFFF;border-radius:18px;padding:16px 22px;box-shadow:0 1px 2px #0D1B2A14,0 8px 24px #0D1B2A1f;width:380px">${olho(ttl)}<svg viewBox="0 0 380 120" width="380" height="120" style="display:block;margin-top:8px">${glifo}</svg></div>`, x, 280);
    const bC = balao(700, 'PARA O CONSELHO', `<rect x="0" y="30" width="230" height="44" rx="6" fill="${TI}"/><path d="M230 52 L300 52 M300 34 L300 70 M230 34 L230 70" stroke="${CT}" stroke-width="5"/><text x="246" y="26" font-family="Archivo" font-weight="800" font-size="30" fill="${CT}">±</text>` + [0, 1, 2].map((k) => `<circle cx="${40 + k * 110}" cy="104" r="12" fill="${VE}"/>`).join('') + `<path d="M40 104 L260 104" stroke="${VE}" stroke-width="5"/>`);
    const bR = balao(150, 'PARA O CRM E A TECNOLOGIA', `<text x="0" y="40" font-family="JetBrains Mono" font-size="30" fill="${TI}">se segmento = X</text><text x="0" y="84" font-family="JetBrains Mono" font-size="30" fill="${TI}">então regra + </text><rect x="250" y="58" width="70" height="46" rx="6" fill="#FFFFFF" stroke="${TI}" stroke-width="4"/><path d="M250 60 L285 86 L320 60" stroke="${TI}" stroke-width="4" fill="none"/>`);
    const PER = 'Em quem vale a pena investir para que fique, com qual mensagem, e quanto isso rende?'.split(' ');
    const faixa = E(PER.map((w, j) => `<span${j >= PER.length - 4 ? ` style="background:${SOL};border-radius:6px;padding:0 4px"` : ''}>${w}</span>`).join(' '), 50, 600, { width: '1128px', font: '800 46px/58px var(--f)', borderTop: `3px solid ${TI}`, paddingTop: '14px' });
    const palavras = [...faixa.querySelectorAll('span')];
    // ---- B · escada de 8 degraus em 4 patamares; depois os degraus se fundem nas 5 peças
    const GL = ['M-22 14 L22 14 M-22 14 L-22 -14 M-8 14 L-8 0 M6 14 L6 -8', 'M-22 14 L-6 -2 L4 6 L22 -14 M10 -14 L22 -14 L22 -2', 'M-12 4 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0 M12 -4 m-9 0 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0', 'M-22 0 Q0 -22 22 0 Q0 22 -22 0 M-6 0 a6 6 0 1 0 12 0 a6 6 0 1 0 -12 0',
      'M-22 -14 L4 -14 M-22 -2 L4 -2 M-22 10 L-4 10 M10 -14 L22 -14 L22 14 L10 14 Z', 'M0 0 m-20 0 a20 20 0 1 0 40 0 a20 20 0 1 0 -40 0 M0 0 m-8 0 a8 8 0 1 0 16 0 a8 8 0 1 0 -16 0', 'M0 0 m-18 0 a18 18 0 1 0 36 0 a18 18 0 1 0 -36 0 M-6 -8 L6 -8 M-6 0 L6 0 M0 -12 L0 12', 'M-22 -14 L22 -14 L22 14 L-22 14 Z M-22 -14 L0 4 L22 -14'];
    const SX = (i) => 70 + i * 136, SY = (i) => 636 - i * 56, PECA = [0, 0, 0, 2, 1, 3, 3, 4], PX = (k) => 62 + k * 226;
    const degraus = GL.map((d, i) => { const g = no('g', {}); const r = no('rect', { rx: 6 }, g), num = no('text', { 'font-family': 'Archivo', 'font-weight': 800, 'font-size': 38 }, g), ic = no('path', { d, fill: 'none', 'stroke-width': 4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g); num.textContent = String(i + 1); return { g, r, num, ic }; });
    const PAT = [['descritiva', 0, 0], ['diagnóstica', 1, 2], ['preditiva', 3, 4], ['prescritiva', 5, 7]].map(([s, a, b]) => { const x0 = SX(a), x1 = SX(b) + 128; const g = no('g', {}); no('path', { d: `M${x0} 720 L${x0} 730 L${x1} 730 L${x1} 720`, stroke: SE, 'stroke-width': 3, fill: 'none' }, g);
      const tx = no('text', { x: (x0 + x1) / 2, y: 770, 'text-anchor': 'middle', 'font-family': 'Archivo', 'font-weight': 700, 'font-size': 30, fill: TI }, g); tx.textContent = s; return g; });
    const rota = no('path', { d: `M${PX(0) + 40} 520 L${PX(4) + 150} 520`, stroke: VE, 'stroke-width': 12, 'stroke-linecap': 'round', fill: 'none' }), pinoR = no('circle', { cx: PX(0) + 40, cy: 520, r: 16, fill: '#FF5A47' }), anelR = no('circle', { cx: PX(4) + 150, cy: 520, r: 15, fill: '#F5F8F6', stroke: TI, 'stroke-width': 6 });
    const pecas = ['dados', 'extração', 'previsão', 'decisão', 'mensagem'].map((s, k) => E(`<div style="width:190px;text-align:center;font:800 36px/42px var(--f)">${s}</div>`, PX(k), 556));
    // ---- C · entregas: semanas 5 e 10, duas trilhas
    const tl = no('path', { d: 'M230 120 L1180 120', stroke: TI, 'stroke-width': 4 });
    const marco = (x, s, tag, sol) => E(`<div style="font:800 34px/40px var(--f)">${s}</div><div style="display:inline-block;margin-top:8px;padding:2px 14px;border-radius:999px;font:600 28px/36px var(--f);${sol ? `background:${SOL}` : `border:2px solid ${SE};color:${SE}`}">${tag}</div>`, x, 140);
    const mk5 = marco(260, 'semana 5', 'sem nota'), mk10 = marco(700, 'semana 10', 'vale nota', true), dots = [270, 710].map((x) => no('circle', { cx: x, cy: 120, r: 12, fill: TI }));
    const trilhas = [['NEGÓCIOS', 300], ['TECNOLOGIA', 590]].map(([s, y]) => E(olho(s), 40, y, { width: '200px' }));
    const card = (s, sub, x, y, w) => E(`<div style="width:${w || 400}px;border-top:3px solid ${TI};padding-top:10px"><div style="font:800 34px/40px var(--f)">${s}</div>${sub ? `<div style="font:400 28px/34px var(--f);color:${SE};margin-top:4px">${sub}</div>` : ''}</div>`, x, y);
    const c5 = [card('Relatório de segmentação', null, 260, 300, 380), card('Análise exploratória', null, 260, 590, 380)];
    const c10 = [card('Plano de Intervenção de Risco', 'segmentos do modelo, oferta, retorno', 700, 260, 470), card('Board Deck', 'o pedido ao Conselho', 700, 400, 470), card('App web', 'modelo de churn em Python + IA generativa', 700, 590, 470)];
    // ---- D · rubrica: 3 critérios por trilha (altura = peso), selos da nota máxima, versão dos números
    const W = [N.p40, N.p40, N.p20], BX = [[110, 270, 430], [700, 860, 1020]], CAP = [[['segmento', '+ teste'], ['ROI', 'com IA'], ['alinha-', 'mento']], [['modelo', 'crítico'], ['prompt', 'dinâmico'], ['app', 'navegável']]];
    const barras = BX.map((xs, a) => xs.map((x, j) => { const r = no('rect', { x, width: 120, fill: a ? '#3A5BD9' : TI, rx: 4 }), tp = no('text', { x: x + 60, 'text-anchor': 'middle', 'font-family': 'Archivo Cond', 'font-weight': 800, 'font-size': 44, fill: TI }); tp.textContent = pct(W[j], 0);
      const cp = E(`<div style="width:150px;text-align:center;font:700 28px/32px var(--f)">${CAP[a][j][0]}<br>${CAP[a][j][1]}</div>`, x - 15, 660); return { r, tp, cp, w: W[j] }; }));
    const grupos = [['NEGÓCIOS', 110], ['TECNOLOGIA', 700]].map(([s, x]) => E(olho(s), x, 150, { width: '440px', borderTop: `3px solid ${TI}`, paddingTop: '8px' }));
    const SG = ['M-12 18 L-12 -20 M-12 -20 L16 -12 L-12 -2', 'M-18 -6 Q-18 -20 0 -20 Q18 -20 18 -6 Q18 6 0 8 L0 14 M0 22 L0 23', 'M-20 0 a8 8 0 0 1 8 -8 L4 -8 M20 0 a8 8 0 0 1 -8 8 L-4 8 M-8 0 L8 0', 'M-18 2 L-6 14 L18 -14'];
    const selos = SG.map((d, k) => { const g = no('g', {}); no('circle', { r: 46, fill: SOL, stroke: '#E5A823', 'stroke-width': 6 }, g); no('path', { d, fill: 'none', stroke: TI, 'stroke-width': 6, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g); return g; });
    const ficha = (o, a, b, x) => E(`<div style="width:420px;background:#FFFFFF;border-radius:16px;padding:20px 26px;box-shadow:0 1px 2px #0D1B2A14,0 8px 24px #0D1B2A1f">${olho(o)}<div style="font:800 54px/60px var(--fc);margin-top:10px">${a}</div><div style="font:600 32px/40px var(--f);color:${SE}">${b}</div></div>`, x, 250);
    const fV2 = ficha('CASE V2 · AULA 7', int(N.v2p) + ' pagantes', 'churn de ' + pct(N.v2c), 130), fOk = ficha('ENUNCIADO + DADOS', int(N.p) + ' pagantes', 'churn de ' + pct(N.c) + ' em 2026', 660);
    const carimbo = E(`<div style="border:5px solid ${CT};color:${CT};border-radius:10px;padding:6px 16px;font:800 30px/36px var(--f);transform:rotate(-8deg)">não se reproduz com os dados</div>`, 150, 470), usado = E(`<div style="color:${VT};font:800 34px/40px var(--f)">usado no trabalho</div>`, 700, 480);
    const cofre = E(`<svg viewBox="0 0 170 170" width="170" height="170"><rect x="6" y="6" width="158" height="158" rx="18" fill="#4A5A68" stroke="${TI}" stroke-width="6"/><circle cx="85" cy="85" r="40" fill="none" stroke="#F5F8F6" stroke-width="8"/><path d="M85 52 L85 64 M85 106 L85 118 M52 85 L64 85 M106 85 L118 85" stroke="#F5F8F6" stroke-width="7"/></svg>`, 1010, 600);
    return {
      id: 'mesa', prova: 'O trabalho é um pedido de decisão ao Conselho, com regra de avaliação.', passos, cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: 0, dist: 400, fov: 30 }),
      caixa: () => VTZ.av.box([-60, 0, -40, 60, 10, 40]),
      seek(t) {
        const tp = ctx.mundo ? ctx.mundo.tempo.value / 1000 : 0, sec = ja(t, 'rubrica.1') ? 3 : ja(t, 'entregas.1') ? 2 : ja(t, 'escada.1') ? 1 : 0;
        const fade = (id) => cl((t - pp[id].ini) / 600), sA = sec === 0 ? 1 : 0, sB = sec === 1 ? fade('escada.1') : 0, sC = sec === 2 ? fade('entregas.1') : 0, sD = sec === 3 ? fade('rubrica.1') : 0;
        // A
        nos.forEach((e, j) => { const k = ch(cl(u(t, 'papel.1', 'linear') * 2.6 - j * 0.7)); op(e, sA * k); e.style.opacity = (sA * k * (j === 1 && ja(t, 'papel.2') && !ja(t, 'papel.3') ? 1 : 1)).toFixed(3); });
        setas.forEach((s, j) => s.setAttribute('opacity', (sA * cl(u(t, 'papel.1', 'linear') * 2.6 - j * 0.7 - 0.6)).toFixed(3)));
        const kv = V(u(t, 'papel.2')); vp.setAttribute('transform', `translate(${lerp(610, 1010, kv).toFixed(1)} ${(300 + Math.abs(Math.sin(kv * 14)) * -6).toFixed(1)})`); vp.setAttribute('opacity', (sA * (ja(t, 'papel.2') ? cl(u(t, 'papel.2', 'linear') * 5) : 0)).toFixed(3));
        mesa.setAttribute('opacity', (sA * (ja(t, 'papel.2') ? cl(u(t, 'papel.2', 'linear') * 3) : 0)).toFixed(3));
        [bR, bC].forEach((e, j) => op(e, sA * ch(cl(u(t, 'papel.3', 'linear') * 2.4 - j * 0.5)), 40));
        // a faixa da pergunta: escreve palavra a palavra (papel.4) e sobe para o topo como título da escada (escada.1)
        const kq = u(t, 'papel.4', 'linear'), sob = V(cl(u(t, 'escada.1', 'linear') * 2.2)); op(faixa, (sA + (sec === 1 ? 1 : 0)) * (ja(t, 'papel.4') ? 1 : 0), 0);
        palavras.forEach((w, j) => (w.style.opacity = cl(kq * PER.length * 1.25 - j).toFixed(2))); faixa.style.top = lerp(600, 24, sob).toFixed(1) + 'px'; faixa.style.fontSize = lerp(46, 32, sob).toFixed(1) + 'px'; faixa.style.lineHeight = lerp(58, 40, sob).toFixed(1) + 'px';
        // B
        const kf = V(u(t, 'escada.5')), aceso = (i) => (i < 3 ? cl(u(t, 'escada.2', 'linear') * 4 - i) : i < 5 ? cl(u(t, 'escada.3', 'linear') * 3 - (i - 3)) : cl(u(t, 'escada.4', 'linear') * 4 - (i - 5)));
        degraus.forEach((o, i) => { const ent = ch(cl(u(t, 'escada.1', 'linear') * 2.2 - i * 0.14)), a = aceso(i), x0 = SX(i), y0 = SY(i), h0 = 700 - y0, k = PECA[i], x1 = PX(k) + 2 + (i % 3) * 2, y1 = 440, w1 = 186, h1 = 70;
          const x = lerp(x0, x1, kf), y = lerp(y0, y1, kf) + (1 - ent) * 30, w = lerp(128, w1, kf), h = lerp(h0, h1, kf); o.r.setAttribute('x', x.toFixed(1)); o.r.setAttribute('y', y.toFixed(1)); o.r.setAttribute('width', w.toFixed(1)); o.r.setAttribute('height', h.toFixed(1));
          const cor = a > 0.5 || kf > 0 ? TI : '#DCE3DF', fg = a > 0.5 || kf > 0 ? '#F5F8F6' : SE; const topo = i === 7 && a > 0.5 && kf === 0; o.r.setAttribute('fill', topo ? SOL : cor); o.num.setAttribute('fill', topo ? TI : fg); o.ic.setAttribute('stroke', topo ? TI : fg);
          o.num.setAttribute('x', (x + 14).toFixed(1)); o.num.setAttribute('y', (y + 44).toFixed(1)); o.ic.setAttribute('transform', `translate(${(x + w / 2 + 18).toFixed(1)} ${(y + 38).toFixed(1)})`);
          o.g.setAttribute('opacity', (sB * ent * (kf > 0.6 ? 1 - cl((kf - 0.6) / 0.3) * 0.0 : 1)).toFixed(3)); o.num.setAttribute('opacity', (1 - kf).toFixed(2)); o.ic.setAttribute('opacity', (1 - kf).toFixed(2)); });
        if (ja(t, 'escada.4') && !ja(t, 'escada.5')) degraus[7].r.setAttribute('filter', '');
        PAT.forEach((g, j) => g.setAttribute('opacity', (sB * cl(u(t, 'escada.1', 'linear') * 3 - 1 - j * 0.3) * (1 - kf)).toFixed(3)));
        const kr = cl((u(t, 'escada.5', 'linear') - 0.45) / 0.4); rota.setAttribute('opacity', (sB * kr).toFixed(2)); pinoR.setAttribute('opacity', (sB * kr).toFixed(2)); anelR.setAttribute('opacity', (sB * kr).toFixed(2)); pecas.forEach((e, k) => op(e, sB * cl(kr * 2.5 - k * 0.3)));
        // C
        tl.setAttribute('opacity', sC.toFixed(2)); trilhas.forEach((e) => op(e, sC)); const k10 = cl(u(t, 'entregas.2', 'linear') * 3), kT = ch(cl(u(t, 'entregas.3', 'linear') * 2));
        op(mk5, sC * ch(cl(u(t, 'entregas.1', 'linear') * 3))); dots[0].setAttribute('opacity', (sC * cl(u(t, 'entregas.1', 'linear') * 3)).toFixed(2)); c5.forEach((e, j) => op(e, sC * ch(cl(u(t, 'entregas.1', 'linear') * 2.6 - 0.6 - j * 0.5)), 30));
        op(mk10, sC * k10); dots[1].setAttribute('opacity', (sC * k10).toFixed(2)); c10.forEach((e, j) => op(e, sC * (j < 2 ? ch(cl(u(t, 'entregas.2', 'linear') * 2.6 - 0.7 - j * 0.6)) : kT), 30));
        // D
        const kb = (a) => ch(cl(u(t, a ? 'rubrica.3' : 'rubrica.2', 'linear') * 1.0 + (ja(t, 'rubrica.1') ? cl(u(t, 'rubrica.1', 'linear') * 1.6) : 0))), kfi = V(cl(u(t, 'rubrica.5', 'linear') * 2.5)), apag = 1 - 0.96 * kfi;
        barras.forEach((xs, a) => xs.forEach((o, j) => { const k = ch(cl(u(t, 'rubrica.1', 'linear') * 2 - j * 0.25)), h = o.w / N.p40 * 360 * k; o.r.setAttribute('y', (640 - h).toFixed(1)); o.r.setAttribute('height', Math.max(0, h).toFixed(1)); o.r.setAttribute('opacity', (sD * apag).toFixed(2));
          o.tp.setAttribute('y', (630 - h).toFixed(1)); o.tp.setAttribute('opacity', (sD * k * apag).toFixed(2)); op(o.cp, sD * apag * cl(u(t, a ? 'rubrica.3' : 'rubrica.2', 'linear') * 3 - j * 0.5)); })); void kb;
        grupos.forEach((e) => op(e, sD * apag));
        selos.forEach((g, k) => { const s = ch(cl(u(t, 'rubrica.4', 'linear') * 2.4 - k * 0.35)), y = lerp(-120, 92, s); g.setAttribute('transform', `translate(${250 + k * 240} ${y.toFixed(1)}) rotate(${(Math.sin(tp + k) * 4).toFixed(1)})`); g.setAttribute('opacity', (sD * cl(s * 3) * (1 - 0.92 * kfi)).toFixed(2)); });
        op(fV2, sD * ch(cl(u(t, 'rubrica.5', 'linear') * 2.5)), 30); op(fOk, sD * ch(cl(u(t, 'rubrica.5', 'linear') * 2.5 - 0.4)), 30); op(carimbo, sD * ch(cl(u(t, 'rubrica.5', 'linear') * 2.5 - 1.2)), -40); op(usado, sD * cl(u(t, 'rubrica.5', 'linear') * 2.5 - 1.5));
        const kc = V(u(t, 'rubrica.6')); op(cofre, sD * cl(kc * 3), 0); cofre.style.top = lerp(-220, 610, kc).toFixed(1) + 'px';
      },
    };
  };
})();
