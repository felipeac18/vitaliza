/* poder.js · Aula 4 (4.4). O espectador entende: "um teste pequeno demais não decide; acumular ciclos estreita as curvas e dá poder; cada teste tem
   tamanho, data e regra de decisão escritos antes; poucos indicadores têm meta e gatilho".
   Mapeamento: curvas = onde cai o efeito medido (cinza = sem efeito, verde = com o efeito esperado); largura = erro-padrão (encolhe com os ciclos); linha tracejada Sol =
   linha de decisão; área verde = poder (chance de enxergar o efeito); régua = MDE (efeito mínimo detectável) × seta = efeito esperado · pontos Sol/verde = as 283
   pessoas do E1 por ciclo · cartões E1–E5 · holdout (3D): 1 ponto = 1 assinante, contorno branco = os 10% sem nada, verde = o resto · portões = adota / abandona /
   continua (barra = estimativa com intervalo × break-even) · painel de KPIs: barra entre gatilho (coral) e meta (verde), ponto = valor esperado, semáforo = onde ele cai. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const F = (w, px) => w + ' ' + px + 'px Archivo, sans-serif';
  VTZ.cartaz = VTZ.cartaz || function (w, d, px, pinta) {
    const c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(d * px);
    const tex = new T.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = T.SRGBColorSpace;
    const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
    m.rotation.x = -Math.PI / 2; let k0 = null;
    m.pinta = (k) => { if (k === k0) return; k0 = k; const x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height); pinta(x, c.width, c.height, k); tex.needsUpdate = true; };
    if (document.fonts) ['400', '600', '800'].forEach((p) => document.fonts.load(p + ' 40px Archivo').then(() => { k0 = null; }));
    return m;
  };
  VTZ.cenas.poder = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, d = ctx.dados.carteira, P = ctx.P.carteira, cartaz = VTZ.cartaz, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, n = d.n, E = VTZ.EST;
    const D = { 'distribuicoes.1': 5800, 'distribuicoes.2': 5600, 'distribuicoes.3': 11900, 'distribuicoes.4': 7800, 'distribuicoes.5': 6100, 'ciclos.1': 9100, 'cartoes_E.1': 9000, 'cartoes_E.2': 6000, 'cartoes_E.3': 10900,
      'cartoes_E.4': 8300, 'cartoes_E.5': 10400, 'holdout.1': 11800, 'gates.1': 9300, 'gates.2': 12900, 'kpis.1': 5300, 'kpis.2': 6400, 'kpis.3': 9900, 'kpis.4': 10600, 'kpis.5': 5900 };
    const passos = Object.keys(D).map((id) => ({ id, dur: D[id] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; }); const u = VTZ.passos(passos);
    const iniDe = (id) => passos.find((p) => p.id === id).ini;
    const mdes = [VTZ.num('experimentos_v2.e1.por_ciclo.0.mde_pp', 14.6), VTZ.num('experimentos_v2.e1.por_ciclo.1.mde_pp', 10.6), VTZ.num('experimentos_v2.e1.por_ciclo.2.mde_pp', 8.7), VTZ.num('experimentos_v2.e1.por_ciclo.3.mde_pp', 7.6), VTZ.num('experimentos_v2.e1.por_ciclo.4.mde_pp', 6.8)];
    const dEsp = VTZ.num('experimentos_v2.e1.delta_esperado', 0.065) * 100, be = VTZ.num('experimentos_v2.e1.break_even_reducao', 0.045) * 100, nT = VTZ.num('experimentos_v2.e1.n_t_por_ciclo', 141), nC = VTZ.num('experimentos_v2.e1.n_c_por_ciclo', 142);
    const sem = [VTZ.num('experimentos_v2.e1.semana_conclusao', 49), VTZ.num('experimentos_v2.e2.semana_conclusao', 23), VTZ.num('experimentos_v2.e3.semana_conclusao', 14), 0, VTZ.num('experimentos_v2.e5.semana_conclusao', 14)];
    const pAd = VTZ.num('experimentos_v2.e3.p_adotar_se_esperado_na_conclusao', 0.33), mde5 = VTZ.num('experimentos_v2.e5.mde_pp_1_ciclo', 1.9);
    const KP = [['uplift do contato', 'uplift', VTZ.num('deriv.kpi.uplift.meta', 0.026), VTZ.num('deriv.kpi.uplift.gatilho', 0.0086), VTZ.num('deriv.kpi.uplift.valor_esperado', 0.035), (v) => VTZ.fmtNum(v * 100, { dec: 1 }) + '%'],
      ['retenção', 'retencao', VTZ.num('deriv.kpi.retencao.meta', 0.914), VTZ.num('deriv.kpi.retencao.gatilho', 0.898), VTZ.num('deriv.kpi.retencao.valor_esperado', 0.923), (v) => VTZ.fmtNum(v * 100, { dec: 1 }) + '%'],
      ['custo por retido', 'custo', VTZ.num('deriv.kpi.custo_caixa.meta', 34.5), VTZ.num('deriv.kpi.custo_caixa.gatilho', 118), VTZ.num('deriv.kpi.custo_caixa.valor_esperado', 25.2), (v) => 'R$ ' + VTZ.fmtNum(v, { dec: 0 })],
      ['precisão do cupom', 'prec', VTZ.num('deriv.kpi.precisao.meta', 0.454), VTZ.num('deriv.kpi.precisao.gatilho', 0.303), VTZ.num('deriv.kpi.precisao.valor_esperado', 0.437), (v) => VTZ.fmtNum(v * 100, { dec: 0 }) + '%'] ];
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const tx = (x, s, X, Y, px, c, w, al) => { x.font = F(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const phi = (z) => { const t = 1 / (1 + 0.2316419 * Math.abs(z)), p = 0.3989423 * Math.exp(-z * z / 2) * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };
    const seC = (c) => { const i = Math.min(3, Math.floor(c)); return lerp(mdes[i], mdes[i + 1], c - i) / 2.8; };
    const XB = (v) => 750 + v * 21, YB = 600;
    function telaA(x, k) { const [c, f, r, e, gr, a] = k.split(':').map(Number).map((v) => v / 100), s = seC(c * 4), K = 2400 * 5.2 / 5.2, pdf = (v, mu) => Math.exp(-0.5 * ((v - mu) / s) ** 2) / (s * 2.5066);
      const curva = (mu, fill, line, lim) => { x.beginPath(); x.moveTo(XB(-30), YB); for (let v = -30; v <= 30.01; v += 0.5) { if (lim != null && v < lim) { x.lineTo(XB(v), YB); continue; } x.lineTo(XB(v), YB - K * pdf(v, mu) * a); } x.lineTo(XB(30), YB); x.closePath(); x.fillStyle = fill; x.fill(); x.strokeStyle = line; x.lineWidth = 8; x.stroke(); };
      x.fillStyle = '#24364A'; x.fillRect(100, YB, 1300, 5); [-20, -10, 0, 10, 20].forEach((v) => tx(x, (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + (v === 20 ? ' p.p.' : ''), XB(v) + (v === 20 ? 30 : 0), YB + 62, 48, '#7F93A3', 600, 'center'));
      curva(0, 'rgba(127,147,163,0.25)', '#A9B8C4'); const crit = 1.96 * s; curva(dEsp, 'rgba(31,214,155,0.10)', '#1FD69B');
      if (f > 0) { const lim = lerp(crit, 30, cl(f)); x.save(); x.beginPath(); x.rect(XB(crit), 0, XB(lim) - XB(crit), 900); x.clip(); curva(dEsp, 'rgba(31,214,155,0.65)', 'rgba(0,0,0,0)', crit); x.restore(); }
      if (f > 0 || c > 0) { x.strokeStyle = '#FFD25E'; x.lineWidth = 7; x.setLineDash([22, 14]); x.beginPath(); x.moveTo(XB(crit), 150); x.lineTo(XB(crit), YB); x.stroke(); x.setLineDash([]); tx(x, 'decisão', XB(crit) - 14, 230, 52, '#FFD25E', 800, 'right'); }
      if (f > 0 || c > 0) { const pw = 1 - phi((crit - dEsp) / s); rr(x, 960, 70, 440, 90, 14, '#FFD25E'); tx(x, 'poder ' + Math.round(pw * 100 * (c > 0 ? 1 : cl(f))) + '%', 982, 138, 66, '#0D1B2A'); }
      if (r > 0) { const m = 2.8 * s, y = YB + 120, w = cl(r * 2); x.fillStyle = '#EEF3F1'; x.fillRect(XB(0), y, (XB(m) - XB(0)) * w, 14); tx(x, 'MDE ' + VTZ.fmtNum(m, { dec: 1 }) + ' p.p.', XB(0) + 20, y + 76, 56, '#EEF3F1', 800);
        if (r > 0.5) { const w2 = cl((r - 0.5) * 2), y2 = y + 150; x.fillStyle = '#1FD69B'; x.fillRect(XB(0), y2, (XB(dEsp) - XB(0)) * w2, 14); tx(x, 'efeito esperado ' + VTZ.fmtNum(dEsp, { dec: 1 }) + ' p.p.', XB(0) + 20, y2 + 66, 52, '#1FD69B', 800); } }
      if (c > 0) tx(x, 'ciclo ' + (Math.floor(c * 4 + 0.001) + 1), 100, 130, 84, '#EEF3F1');
      if (gr > 0) { for (let q = 0; q < nT + nC; q++) { const col = q < nT ? '#FFD25E' : '#1FD69B', qq = q < nT ? q : q - nT, bx = q < nT ? 100 : 100, by = q < nT ? 190 : 190; x.globalAlpha = cl(gr * 3 - q / (nT + nC) * 2); x.fillStyle = col; x.beginPath(); x.arc(bx + (qq % 12) * 14 + (q < nT ? 0 : 200), by + Math.floor(qq / 12) * 14, 5.5, 0, 7); x.fill(); } x.globalAlpha = 1; tx(x, 'cupom', 100, 190 + 12 * 14 + 40, 48, '#FFD25E', 800); tx(x, 'desafio', 300, 190 + 12 * 14 + 40, 48, '#1FD69B', 800); } }
    function telaB(x, k) { const fs = k.split(':').map(Number).map((v) => v / 100), bar = fs[5];
      const L = [['E1', 'cupom × desafio', 'semana ' + VTZ.fmtNum(sem[0], { dec: 0 })], ['E2', 'WhatsApp × só e-mail', 'semana ' + VTZ.fmtNum(sem[1], { dec: 0 })], ['E3', 'ligação do CS × só e-mail', 'semana ' + VTZ.fmtNum(sem[2], { dec: 0 })], ['E4', 'e-mail de religamento', 'segurança'], ['E5', 'texto da IA × template', 'MDE ' + VTZ.fmtNum(mde5, { dec: 1 }) + ' p.p.']];
      L.forEach((row, j) => { const f = j === 0 ? 1 : fs[j - 1], sq = Math.max(0.05, Math.abs(Math.cos(Math.PI * f))), y = 40 + j * 155, h = 130, up = f > 0.5; x.save(); x.translate(0, y + h / 2); x.scale(1, sq); x.translate(0, -h / 2);
        rr(x, 60, 0, 1380, h, 24, '#13212F'); x.strokeStyle = up ? (j === 3 ? '#1FD69B' : '#FFD25E') : '#3A5370'; x.lineWidth = 6; x.beginPath(); x.roundRect(60, 0, 1380, h, 24); x.stroke();
        if (!up) tx(x, row[0] + ' ?', 750, 92, 76, '#A9B8C4', 800, 'center'); else { tx(x, row[0], 100, 92, 80, '#FFD25E'); tx(x, row[1], 270, j === 2 && bar > 0 ? 62 : 88, 60, '#EEF3F1', 700); tx(x, row[2], 1400, j === 2 && bar > 0 ? 62 : 88, 58, j === 3 ? '#1FD69B' : '#FFD25E', 800, 'right');
          if (j === 2 && bar > 0) { rr(x, 270, 92, 420, 16, 8, '#3A5370'); rr(x, 270, 92, 420 * pAd * bar * 1, 16, 8, '#FF7563'); tx(x, 'chance de adotar ' + Math.round(pAd * 100 * bar) + '%', 710, 112, 46, '#FF7563', 800); } } x.restore(); }); }
    const SC = [[8, 5.5, 10.5], [1.5, -0.5, 3.5], [5, 2, 8]], XG = (v) => 300 + v * 80, GN = [['adota', '#1FD69B'], ['abandona', '#FF7563'], ['continua', '#A9B8C4']];
    function telaC(x, k) { const [g1, g2] = k.split(':').map(Number).map((v) => v / 100);
      const bar = (y, est, lo, hi, col, w) => { x.fillStyle = col; x.fillRect(XG(lo), y - 6, (XG(hi) - XG(lo)) * w, 12); x.fillRect(XG(lo) - 3, y - 22, 6, 44); x.beginPath(); x.arc(XG(est), y, 20 * w, 0, 7); x.fill(); };
      x.strokeStyle = '#FFD25E'; x.lineWidth = 7; x.setLineDash([20, 14]); x.beginPath(); x.moveTo(XG(be), 70); x.lineTo(XG(be), 520); x.stroke(); x.setLineDash([]); tx(x, 'break-even', XG(be), 52, 52, '#FFD25E', 800, 'center');
      if (g2 <= 0) { const s = Math.min(2, Math.floor(g1 * 3)), p = g1 * 3 - s, [est, lo, hi] = SC[s], w = V(cl(p * 3)); bar(240, est, lo, hi, GN[s][1], w); tx(x, 'estimativa com intervalo', 1400, 330, 48, '#A9B8C4', 600, 'right');
        GN.forEach(([nm, col], j) => { const on = g1 > 0 && (s > j || (s === j && p > 0.55)), X = 80 + j * 470; rr(x, X, 560, 420, 200, 26, on ? col : '#13212F'); x.strokeStyle = col; x.lineWidth = 6; x.beginPath(); x.roundRect(X, 560, 420, 200, 26); x.stroke(); tx(x, nm, X + 210, 690, 70, on ? '#0D1B2A' : col, 800, 'center'); }); }
      else { const w = V(cl(g2 * 2)); bar(260, 7, 7 - 0.84 * 2, 12, '#1FD69B', w); tx(x, 'teste · IC80%', 100, 275, 56, '#1FD69B', 800); bar(520, 7, 7 - 1.96 * 2, 7 + 1.96 * 2, '#A9B8C4', cl(g2 * 2 - 0.5)); tx(x, 'holdout · IC95%', 100, 535, 56, '#A9B8C4', 800);
        if (g2 > 0.55) { tx(x, 'passa', XG(12) + 30, 275, 56, '#1FD69B', 800); tx(x, 'ainda não', XG(11) + 30, 535, 56, '#A9B8C4', 800); } } }
    function telaD(x, k) { const [k1, k2, hi] = k.split(':').map(Number).map((v) => v / 100);
      KP.forEach(([nome, id, meta, gat, esp, fmt], j) => { const a = cl(k1 * 4 - j * 0.8), y = 40 + j * 170, lo = Math.min(meta, gat, esp), hiV = Math.max(meta, gat, esp), pad = (hiV - lo) * 0.18, X = (v) => 800 + (v - lo + pad) / (hiV - lo + 2 * pad) * 560;
        if (a <= 0) return; x.globalAlpha = a; const on = (hi >= 1 && j === 2) || (hi >= 2 && j === 3); rr(x, 40, y, 1420, 150, 22, '#13212F'); if (on) { x.strokeStyle = '#FFD25E'; x.lineWidth = 7; x.beginPath(); x.roundRect(40, y, 1420, 150, 22); x.stroke(); }
        const verde = id === 'custo' ? esp <= meta : esp >= meta, vermelho = id === 'custo' ? esp >= gat : esp <= gat; x.fillStyle = verde ? '#1FD69B' : vermelho ? '#FF7563' : '#FFD25E'; x.beginPath(); x.arc(110, y + 75, 32, 0, 7); x.fill();
        tx(x, nome, 170, y + 90, 56, '#EEF3F1', 700); rr(x, 780, y + 72, 600, 12, 6, '#3A5370');
        if (k2 > 0) { const m = cl(k2 * 2); x.globalAlpha = a * m; x.fillStyle = '#1FD69B'; x.fillRect(X(meta) - 4, y + 44, 8, 66); x.fillStyle = '#FF7563'; x.fillRect(X(gat) - 4, y + 44, 8, 66); tx(x, 'meta ' + fmt(meta), X(meta), y + 34, 40, '#1FD69B', 800, 'center'); tx(x, (on && j === 2 ? 'CAC ' : 'gatilho ') + fmt(gat), X(gat), y + 140, 40, '#FF7563', 800, 'center'); x.globalAlpha = a; }
        x.fillStyle = '#EEF3F1'; x.beginPath(); x.arc(lerp(X(lo - pad), X(esp), V(cl(k2 * 1.6))), y + 78, 17, 0, 7); x.fill(); x.globalAlpha = 1; });
      if (hi >= 2) { const q = hi - 2; [0, 1].forEach((c) => { x.strokeStyle = q > c * 0.4 + 0.2 ? '#FF7563' : '#3A5370'; x.lineWidth = 8; x.beginPath(); x.arc(110 + c * 80, 790, 30, 0, 7); x.stroke(); }); tx(x, 'abaixo do gatilho por 2 ciclos → recalibrar', 280, 802, 48, '#FFD25E', 800); } }
    const painel = cartaz(300, 170, 5, (x, W, H, k) => { rr(x, 0, 0, W, H, 40, '#0F1D2B'); const t = k[0], r = k.slice(2); (t === 'A' ? telaA : t === 'B' ? telaB : t === 'C' ? telaC : telaD)(x, r); }); painel.position.y = 0.2; g.add(painel);
    // holdout (3D): 1 ponto = 1 assinante; contorno branco = 10% sem nada; verde = o resto
    const todos = [...Array(n).keys()], ho = todos.filter((i) => d.acao[i] === 1), tr = todos.filter((i) => d.acao[i] !== 1), q0 = VTZ.Q(n), q1 = VTZ.Q(n);
    VTZ.formas.nuvem(q0, todos, [0, 8, 0], 80, 12, 50, 5); VTZ.formas.bloco(q1, ho, [-95, 0.6, -10], 14, 14, 1.5); VTZ.formas.bloco(q1, tr, [-30, 0.6, -32], 40, 42, 1.5);
    for (let i = 0; i < n; i++) { const h = d.acao[i] === 1; VTZ.pintar(q0, i, h ? E.holdout : E.desafio); VTZ.pintar(q1, i, h ? E.holdout : E.desafio); }
    VTZ.noMundo(ctx, q0, q1);
    const regua = new T.Mesh(new T.BoxGeometry(1, 1.2, 1.2), new T.MeshBasicMaterial({ color: VTZ.COR.sol, fog: false })); regua.position.set(-60, 8, 1); g.add(regua);
    const L = document.createElement('div'); L.className = 'placa sol'; L.dataset.ancora = 'efeito'; ctx.el.appendChild(L); L.textContent = 'efeito da política';
    const cam = { alvo: [0, 0, 0], elev: 62, azim: -2, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    const H0 = iniDe('holdout.1'), H1 = iniDe('gates.1'), BP = [-150, 0, -85, 150, 6, 85], BH = [-110, 0, -38, 50, 20, 36];
    const q = (v) => Math.round(cl(v) * 100);
    return {
      id: 'poder', prova: 'Teste sem poder é teatro; acumular ciclos estreita as curvas e dá poder, e cada decisão tem regra escrita antes.', passos, cam: () => cam,
      seek(t) {
        const dd = (i) => u(t, 'distribuicoes.' + i, 'linear'), cic = u(t, 'ciclos.1', 'linear'), tela = t >= H1 ? (t >= iniDe('kpis.1') ? 'D' : 'C') : t >= iniDe('cartoes_E.1') ? 'B' : 'A', hol = t >= H0 && t < H1;
        const U = (id) => q(u(t, id, 'linear')); let key;
        if (tela === 'A') key = 'A:' + (cic > 0 ? [q(cic), 100, 100, 0, 0, 100] : [0, U('distribuicoes.2'), U('distribuicoes.3'), 0, U('distribuicoes.4'), q(dd(1) * 1.2)]).join(':');
        else if (tela === 'B') key = 'B:' + [U('cartoes_E.1'), U('cartoes_E.2'), U('cartoes_E.4'), U('cartoes_E.5'), 0, U('cartoes_E.3')].join(':');
        else if (tela === 'C') key = 'C:' + [U('gates.1'), U('gates.2')].join(':');
        else key = 'D:' + [U('kpis.1'), U('kpis.2'), Math.round(100 * (u(t, 'kpis.4', 'linear') > 0 ? 2 + u(t, 'kpis.4', 'linear') : u(t, 'kpis.3', 'linear') > 0 ? 1 : 0))].join(':');
        painel.pinta(key); S.alfa(painel, hol ? 0 : 1);
        const h = u(t, 'holdout.1', 'linear'), m = V(cl(h * 1.6)); P.alfa(1); P.u.uSpread.value = 0.5; P.u.uAditivo.value = 0; P.u.uRespiro.value = 0.5; P.ordem(P.ordemPadrao);
        if (hol) { P.par(q0, q1, m, m, 14); } else P.esconder();
        const rl = hol ? cl((h - 0.55) * 3) : 0; regua.scale.x = Math.max(0.01, 40 * rl); regua.visible = rl > 0.01; regua.position.x = -74 + 20 * rl;
        const lb = rl > 0.5 ? 1 : 0; L.style.opacity = lb; L.style.visibility = lb ? 'inherit' : 'hidden';
      },
      caixa(t) { const k = V(cl((t - H0) / 1500)) * (t < H1 ? 1 : 1 - V(cl((t - H1) / 1500))), a = BP.map((v, i) => lerp(v, BH[i], k)); return new T.Box3(new T.Vector3(a[0], a[1], a[2]), new T.Vector3(a[3], a[4], a[5])); },
      ancoras() { const o = ctx.origem; return { efeito: new T.Vector3(o.x - 60, o.y + 16, o.z + 1) }; },
    };
  };
})();
