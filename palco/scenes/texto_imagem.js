/* texto_imagem.js · Aula 1 (1.7). O espectador entende: "texto e imagem só entram no modelo se pagarem a conta, e a regra que decide é escrita antes do teste".
   Mapeamento: frase = objetivo de cadastro (exemplo ilustrativo) com o evento e a data marcados; linha do tempo coral depois do evento = risco · 5 raias = 5 formas de ler o texto
   (comprimento = acerto da linha inteira em 50 textos de referência; etiqueta = custo por mil textos); selo "empate" e custo R$ 0 do regex = a regra pré-registrada (vence o mais barato) ·
   cartão de C1 com as colunas que o texto gerou · mapa de calor (ilustração) → pixels caem em potes por intensidade → pontos = (treinos ao ar livre, intensidade): sobem juntos (ρ) →
   o ganho de AUC com a imagem é um intervalo que inclui zero: a imagem é barrada na entrada do modelo. */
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
  VTZ.cenas.texto_imagem = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, cartaz = VTZ.cartaz, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, e = VTZ.ease.chegada;
    const GR = [['frase', [3600, 5900, 4700]], ['placar', [6300, 7800, 8700, 6200]], ['coluna', [5200]], ['pixels', [6700, 5400, 8100, 7700, 8300]]];
    const passos = []; GR.forEach(([id, ds]) => ds.forEach((dur, i) => passos.push({ id: id + '.' + (i + 1), dur, gr: id, k: i + 1 }))); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const atual = (t) => { let r = passos[0], c = 1, f = 0; passos.forEach((p) => { if (t >= p.ini) { r = p; c = p.k; f = cl((t - p.ini) / p.dur); } }); return [r.gr, c, f]; };
    const MOT = [['regex', 'regex', 0, VTZ.num('extracao_torneio.acerto.regex.linha_inteira', 0.98)], ['gpt', 'modelo B', VTZ.num('extracao_torneio.custo.gpt.usd_por_mil', 0), VTZ.num('extracao_torneio.acerto.gpt.linha_inteira', 1)], ['jev', 'modelo A', VTZ.num('extracao_torneio.custo.jev.usd_por_mil', 0), VTZ.num('extracao_torneio.acerto.jev.linha_inteira', 0.86)],
      ['gemini', 'modelo C', VTZ.num('extracao_torneio.custo.gemini.usd_por_mil', 0), VTZ.num('extracao_torneio.acerto.gemini.linha_inteira', 0.9)],
      ['haiku', 'modelo D', VTZ.num('extracao_torneio.custo.haiku.usd_por_mil', 0), VTZ.num('extracao_torneio.acerto.haiku.linha_inteira', 0.82)]];
    const nTxt = VTZ.num('extracao_torneio.n', 50), dias = VTZ.num('deriv.c1.dias_ate_evento', 14), rho = VTZ.num('treino_final.heatmaps.spearman_intensidade.ar_livre_3m', 0.73), dAuc = VTZ.num('treino_final.regra_heatmaps.dif_auc', 0.0047);
    const ic0 = VTZ.num('treino_final.regra_heatmaps.dif_auc_ic.0', -0.0039), ic1 = VTZ.num('treino_final.regra_heatmaps.dif_auc_ic.1', 0.013), nImg = VTZ.num('treino_final.heatmaps.n_imagens.2026-09-30', 13047);
    const n0 = (v) => VTZ.fmtNum(v, { dec: 0 }), d1 = (v) => VTZ.fmtNum(v, { dec: 1 }), d3 = (v) => VTZ.fmtNum(v, { dec: 3 });
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const tx = (x, s, X, Y, px, c, w, al) => { x.font = F(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const chip = (x, s, cx, cy, col, px, fill) => { x.font = F(800, px); const w = x.measureText(s).width + 50; rr(x, cx - w / 2, cy - px * 0.8, w, px * 1.5, px * 0.4, fill || '#13212F'); x.strokeStyle = col; x.lineWidth = 5; x.beginPath(); x.roundRect(cx - w / 2, cy - px * 0.8, w, px * 1.5, px * 0.4); x.stroke(); tx(x, s, cx, cy + px * 0.3, px, fill ? '#0D1B2A' : col, 800, 'center'); };
    const heat = (u, v) => { let h = 0; for (let k = 0; k < 4; k++) { const cx = 0.15 + 0.7 * VTZ.hash(k, 1), cy = 0.15 + 0.7 * VTZ.hash(k, 2); h += Math.exp(-((u - cx) ** 2 + (v - cy) ** 2) / 0.02); } const r = Math.exp(-((v - (0.5 + 0.3 * Math.sin(u * 7))) ** 2) / 0.004); return cl(h * 0.8 + r * 0.9 + 0.12 * VTZ.hash(Math.floor(u * 40) * 50 + Math.floor(v * 22), 7)); };
    const HC = (h) => (h < 0.33 ? '#24364A' : h < 0.55 ? '#4FB3E0' : h < 0.75 ? '#FFD25E' : '#FF7563');
    const CEL = []; { const cnt = [0, 0, 0, 0]; for (let j = 0; j < 24; j++) for (let i = 0; i < 44; i++) { const h = heat(i / 44, j / 24), b = h < 0.33 ? 0 : h < 0.55 ? 1 : h < 0.75 ? 2 : 3; CEL.push([b, cnt[b]++, h]); } }
    const TEL = {
      frase(x, c, f) { const s1 = 'quero correr a meia maratona', s2 = 'em junho', n = Math.round((s1.length + s2.length) * (c === 1 ? V(f) : 1)), a = s1.slice(0, n), b = n > s1.length ? s2.slice(0, n - s1.length) : '';
        tx(x, a, 120, 230, 92, '#EEF3F1', 700); tx(x, b, 120, 350, 92, '#EEF3F1', 700);
        if (c >= 2) { const k = c === 2 ? V(cl(f * 2)) : 1; x.font = F(700, 92); const w1 = x.measureText('quero correr a ').width, w2 = x.measureText('meia maratona').width; x.fillStyle = 'rgba(255,210,94,' + 0.9 * k + ')'; x.fillRect(120 + w1, 150, w2 * k, 100); tx(x, 'meia maratona', 120 + w1, 230, 92, '#0D1B2A', 700); x.fillStyle = 'rgba(255,210,94,' + 0.9 * k + ')'; x.fillRect(120, 270, x.measureText('em junho').width * k, 100); tx(x, 'em junho', 120, 350, 92, '#0D1B2A', 700); chip(x, 'evento', 120 + w1 + w2 / 2, 120, '#FFD25E', 48); chip(x, 'data', 330, 410, '#FFD25E', 48); }
        if (c === 3) { const XJ = (m) => 140 + m * 190; x.fillStyle = '#3A5370'; x.fillRect(140, 600, 1200, 10); ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul'].forEach((m, i) => tx(x, m, XJ(i), 670, 46, '#A9B8C4', 600, 'center')); const pin = XJ(5), k = V(cl(f * 1.6));
          x.fillStyle = '#1FD69B'; x.fillRect(140, 596, (pin - 140) * k, 18); x.fillStyle = '#FF7563'; x.fillRect(pin, 596, (XJ(6.3) - pin) * cl((f - 0.5) * 2.4), 18); x.beginPath(); x.arc(pin, 520 - (1 - k) * 80, 26, 0, 7); x.fillStyle = '#FFD25E'; x.fill(); tx(x, 'exemplo ilustrativo', 1440, 790, 44, '#7F93A3', 600, 'right'); } },
      placar(x, c, f) { MOT.forEach(([id, nm, usd, ac], i) => { const y = 70 + i * 150, k = c === 1 ? e(cl(f * 4 - i * 0.5)) : 1, w = c === 1 ? 0 : (c === 2 ? V(cl(f * 1.5 - i * 0.12)) : 1) * ac * 600, emp = (c >= 3) && (i === 0 || i === 1), lbl = id === 'regex' ? 'regex' : nm;
          x.globalAlpha = k; tx(x, lbl, 60, y + 80, 62, '#EEF3F1', 800); rr(x, 360, y + 20, w, 80, 14, emp ? '#FFD25E' : '#4FB3E0'); if (c >= 2 && w > 40) tx(x, n0(ac * 100 * (c === 2 ? w / (ac * 600) : 1)) + '%', 360 + w + 20, y + 82, 60, emp ? '#FFD25E' : '#A9B8C4', 800);
          const cu = id === 'regex' ? 'R$ 0' : 'US$ ' + d1(usd) + ' /mil'; tx(x, cu, 1440, y + 82, 46, id === 'regex' && c >= 3 ? '#1FD69B' : '#7F93A3', 800, 'right'); x.globalAlpha = 1; });
        tx(x, nTxt + ' textos de referência', 360, 830, 44, '#7F93A3', 600);
        if (c >= 3) { const k = e(cl(f * 3)); x.globalAlpha = k; chip(x, 'empate', 210, 215, '#FFD25E', 56, '#FFD25E'); x.globalAlpha = 1; }
        if (c === 4) { x.save(); x.translate(760, 430); x.rotate(-0.12); const k = e(cl(f * 3)); x.globalAlpha = k; rr(x, -520, -90, 1040, 180, 24, 'rgba(7,17,28,0.94)'); x.strokeStyle = '#FF7563'; x.lineWidth = 10; x.beginPath(); x.roundRect(-520, -90, 1040, 180, 24); x.stroke(); tx(x, 'referência gerada por IA', 0, -10, 62, '#FF7563', 800, 'center'); tx(x, 'conferência humana pendente', 0, 62, 56, '#EEF3F1', 700, 'center'); x.restore(); x.globalAlpha = 1; } },
      coluna(x, c, f) { rr(x, 120, 120, 640, 640, 30, '#13212F'); x.strokeStyle = '#FF7563'; x.lineWidth = 8; x.beginPath(); x.roundRect(120, 120, 640, 640, 30); x.stroke(); tx(x, 'C1', 170, 230, 120, '#FF7563'); tx(x, 'cliente-fio', 170, 300, 52, '#A9B8C4', 600); x.fillStyle = '#EEF3F1'; x.fillRect(436, 520, 8, 160); x.fillStyle = '#FF7563'; x.beginPath(); x.arc(440, 470, 80, 0, 7); x.fill();
        const k1 = e(cl(f * 2.5)), k2 = e(cl(f * 2.5 - 0.7)); x.globalAlpha = k1; chip(x, 'evento marcado: sim', 760 + 360, 250, '#FFD25E', 64); x.globalAlpha = k2; chip(x, 'dias até o evento: ' + n0(dias), 760 + 360, 450, '#FFD25E', 64); x.globalAlpha = 1;
        x.strokeStyle = '#7F93A3'; x.lineWidth = 6; x.setLineDash([16, 12]); [250, 450].forEach((y, i) => { x.beginPath(); x.moveTo(760, 360 + (i ? 60 : -40)); x.lineTo(760 + 160 * (i ? k2 : k1), y); x.stroke(); }); x.setLineDash([]); },
      pixels(x, c, f) { const GW = 44, GH = 24, CS = 30, X0 = 90, Y0 = 60;
        if (c === 1 || c === 2) { const m = c === 1 ? 0 : V(cl(f * 1.3)); tx(x, n0(nImg) + ' mapas de calor · ilustração', 90, 836, 44, '#7F93A3', 600);
          for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) { const [band, rk, h] = CEL[j * GW + i], jx = 150 + band * 340 + (rk % 16) * 14, jy = 700 - Math.floor(rk / 16) * 14, d = cl(m * 1.6 - (j / GH) * 0.5);
              x.fillStyle = HC(h); const sz = lerp(CS - 3, 12, V(d)); x.fillRect(lerp(X0 + i * CS, jx, V(d)), lerp(Y0 + j * CS, jy, V(d)), sz, sz); }
          if (c === 2 && f > 0.6) ['pouca', 'média', 'muita', 'altíssima'].forEach((s, b) => tx(x, s, 150 + b * 340 + 110, 770, 46, '#A9B8C4', 600, 'center')); return; }
        if (c === 3) { tx(x, 'treinos ao ar livre (3 m) →', 750, 800, 50, '#A9B8C4', 600, 'center'); tx(x, '↑ intensidade', 80, 110, 50, '#A9B8C4', 600); for (let i = 0; i < 40; i++) { const k = cl(f * 1.4 - i / 40 * 0.8); if (k <= 0) continue; const u = VTZ.hash(i, 5), v = cl(0.12 + 0.76 * u + (VTZ.hash(i, 6) - 0.5) * 0.35); x.fillStyle = '#FFD25E'; x.beginPath(); x.arc(160 + u * 1180, 720 - v * 560 * k - (1 - k) * 0, 16 * k, 0, 7); x.fill(); }
          chip(x, 'correlação ' + VTZ.fmtNum(rho, { dec: 2 }), 1100, 150, '#1FD69B', 64); return; }
        const XA = 760, Y = (v) => 440 - v * 20000; ['dado', 'extração', 'previsão', 'decisão', 'mensagem'].forEach((s, i) => { const on = i < 2 || (i === 2 && c >= 4 && false); x.strokeStyle = on ? '#1FD69B' : '#3A5370'; x.lineWidth = 8; x.beginPath(); x.roundRect(80 + i * 290, 620, 250, 130, 20); x.stroke(); tx(x, s, 205 + i * 290, 700, 46, on ? '#1FD69B' : '#7F93A3', 800, 'center'); });
        const k = c === 4 ? V(cl(f * 1.4)) : 1, bx = lerp(260, 650, Math.min(k, 0.7) / 0.7) - (k > 0.7 ? 140 * (k - 0.7) / 0.3 : 0); rr(x, bx - 115, 500, 230, 90, 20, '#4FB3E0'); tx(x, 'imagens', bx, 560, 48, '#0D1B2A', 800, 'center');
        const ci = cl(f * 2 - 0.4) * (c === 4 ? 1 : 1); x.strokeStyle = '#EEF3F1'; x.lineWidth = 4; x.beginPath(); x.moveTo(80 + 560 * 0 + 0, 300); x.lineTo(80, 300); x.stroke();
        const L0 = 360, SC = 50000; x.fillStyle = '#FFD25E'; x.fillRect(L0 + ic0 * SC * 0 + 0, 200, 6, 120); tx(x, 'zero', L0, 180, 44, '#FFD25E', 800, 'center'); x.fillStyle = '#7F93A3'; x.fillRect(L0 + ic0 * SC, 255, (ic1 - ic0) * SC * ci, 14); x.beginPath(); x.arc(L0 + dAuc * SC, 262, 18, 0, 7); x.fillStyle = '#EEF3F1'; x.fill();
        tx(x, 'ganho de AUC ' + d3(dAuc) + ' · o intervalo inclui zero', 80, 360, 54, '#EEF3F1', 800); if (c >= 4 && f > 0.5) chip(x, 'regra escrita antes: fora do score', 750, 420, '#FF7563', 60); } };
    const painel = cartaz(300, 170, 5, (x, W, H, k) => { x.fillStyle = '#0F1D2B'; x.beginPath(); x.roundRect(0, 0, W, H, 40); x.fill(); const [t, c, f] = k.split(':'); TEL[t](x, +c, +f / 100); }); painel.position.y = 0.2; g.add(painel);
    const cam = { alvo: [0, 0, 0], elev: 62, azim: -2, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    return {
      id: 'texto_imagem', prova: 'Cada fonte entra no modelo só se pagar a conta; a regra é escrita antes do teste.', passos, cam: () => cam,
      seek(t) { const [gr, c, f] = atual(t); painel.pinta(gr + ':' + c + ':' + Math.round(f * 20) * 5); S.alfa(painel, 1); },
      caixa() { return new T.Box3(new T.Vector3(-150, 0, -85), new T.Vector3(150, 6, 85)); },
      ancoras() { return {}; },
    };
  };
})();
