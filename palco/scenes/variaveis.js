/* variaveis.js · Aula 2 (2.2). O espectador entende: "o modelo vê uma ficha de variáveis por pessoa, em quatro famílias; só o comportamento o CRM
   move; sexo, idade e lesão ficam de fora (lesão = dado de saúde, LGPD art. 11) e os posts de 'vou sair' chegam depois do fato".
   Mapeamento: pino = cliente C1 · cartão alto = a ficha, 1 casinha = 1 variável (26) · bandeja = família (cor: azul = calendário, verde = comportamento,
   sol = texto, roxo = pagamento) · 1 ficha caída = 1 variável · vidro = a regra de entrada · ficha cinza = informação que nunca entra · barra = treinos por mês. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.variaveis = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, ez = VTZ.ease, cl = VTZ.clamp, lp = VTZ.lerp, K = 0.5, gs = new T.Group(), ph = (a, a0, a1) => cl((a - a0) / (a1 - a0));
    g.add(gs); gs.scale.setScalar(K); // escala K: câmera mais perto, menos névoa
    const ids = ['ficha.1', 'familias.1', 'familias.2', 'familias.3', 'familias.4', 'familias.5', 'familias.6', 'familias.7', 'familias.8', 'c1.1', 'c1.2', 'fora.1', 'fora.2', 'fora.3', 'fora.4', 'fora.5', 'fora.6', 'fora.7'];
    const D = [4471, 2522, 5617, 8801, 10512, 9619, 4575, 6078, 7090, 7179, 10959, 1852, 4888, 13414, 5527, 6703, 3534, 8236];
    const passos = ids.map((id, i) => ({ id, dur: D[i] })); let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos), M = {}; passos.forEach((p) => (M[p.id] = p));
    const nF = VTZ.num('deriv.n_features_producao', 26), diasAt = Math.round(VTZ.num('clientes.lista.0.dias_ativos_mes', 14));
    const hex = (h) => '#' + h.toString(16).padStart(6, '0'), FC = [C.p3, C.vital, C.sol, C.p2], FN = ['calendário', 'comportamento', 'texto', 'pagamento'], CNT = [4, 14, 3, 5];
    const regs = []; const sp = (s, cor, h, bg) => { const c = document.createElement('canvas'), x = c.getContext('2d'), tx = new T.CanvasTexture(c), m = new T.Sprite(new T.SpriteMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false })); m.renderOrder = 20;
      const dr = () => { x.font = '700 64px Archivo, sans-serif'; const w = Math.ceil(x.measureText(s).width) + 44; c.width = w; c.height = 96; x.font = '700 64px Archivo, sans-serif'; if (bg) { x.fillStyle = 'rgba(19,33,47,.92)'; x.fillRect(0, 0, w, 96); x.strokeStyle = bg; x.lineWidth = 7; x.strokeRect(3, 3, w - 6, 90); }
        x.fillStyle = cor; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(s, w / 2, 52); tx.needsUpdate = true; m.scale.set(h * w / 96, h, 1); }; dr(); regs.push(dr); gs.add(m); return m; };
    if (document.fonts) document.fonts.ready.then(() => regs.forEach((f) => f()));
    const mat = (cor, em) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(em == null ? 0.18 : em), roughness: 0.5 });
    const box = (w, h, d2, cor, par) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d2), mat(cor)); (par || gs).add(m); return m; };
    const icone = (f) => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); x.fillStyle = hex(FC[f]); x.fillRect(0, 0, 64, 64); x.fillStyle = '#0D1B2A'; x.strokeStyle = '#0D1B2A'; x.lineWidth = 5;
      if (f === 0) { x.strokeRect(10, 14, 44, 40); x.fillRect(10, 14, 44, 10); for (let k = 0; k < 6; k++) x.fillRect(16 + (k % 3) * 14, 32 + (k >> 1 & 1) * 12 - (k > 2 ? 0 : 0), 8, 6); }
      else if (f === 1) { [18, 30, 22, 40].forEach((h, k) => x.fillRect(10 + k * 12, 54 - h, 9, h)); }
      else if (f === 2) { x.font = '700 38px Archivo, sans-serif'; x.textAlign = 'center'; x.fillText('Aa', 32, 44); } else { x.strokeRect(8, 16, 48, 32); x.fillRect(8, 24, 48, 8); }
      return new T.CanvasTexture(c); };
    // ---- ficha (26 casinhas), pino C1, bandejas, fichas-variável
    const FX = 10, FY = 100, FZ = -60, pino = S.pino(C.pulso); pino.position.set(-122, 0, FZ); gs.add(pino); const lC1 = sp('C1', '#EEF3F1', 15, hex(C.pulso)); lC1.position.set(-122, 52, FZ);
    const ficha = new T.Group(); ficha.position.set(FX, FY, FZ); gs.add(ficha); const fm = box(206, 64, 2, 0x2b4259, ficha); fm.material.transparent = true; const fb = box(210, 68, 1.4, C.borda, ficha); fb.position.z = -1.4;
    const slots = []; for (let k = 0; k < nF; k++) { const s = box(11, 11, 1.2, C.borda, ficha); s.position.set(-90 + (k % 13) * 15, 11 - Math.floor(k / 13) * 17, 1.4); s.material.transparent = true; slots.push(s); }
    const trays = [-105, -35, 35, 105].map((x, f) => { const gr = new T.Group(); gr.position.set(x, 0, 42); gs.add(gr); const w = f === 1 ? 76 : 56, b = box(w, 2, 50, 0x35506a, gr); b.position.y = 1; const lip = box(w + 2, 4, 2, FC[f], gr); lip.position.set(0, 2, 26); const l = sp(FN[f], hex(FC[f]), 15); l.position.set(0, 14, 46); gr.add(l); gr.userData.w = w; return gr; });
    const tex = [0, 1, 2, 3].map(icone), tok = []; let fi = [0, 0, 0, 0];
    for (let f = 0; f < 4; f++) for (let k = 0; k < CNT[f]; k++) { const m = new T.Mesh(new T.BoxGeometry(11, 3, 11), [mat(FC[f]), mat(FC[f]), new T.MeshStandardMaterial({ map: tex[f] }), mat(FC[f]), mat(FC[f]), mat(FC[f])]);
      const cols = f === 1 ? 4 : 3, w = trays[f].userData.w; m.userData = { f, k, x: trays[f].position.x + ((k % cols) - (cols - 1) / 2) * 13.5, z: 42 + (Math.floor(k / cols) - 1.2) * 13 }; gs.add(m); tok.push(m); fi[f]++; }
    const janela = [null, null, 'familias.2', 'familias.3', null, null, 'familias.6', 'familias.7']; void janela;
    const jan = (f) => [M['familias.2'], M['familias.3'], M['familias.6'], M['familias.7']][f];
    const quica = (x) => (x < 0.7 ? (x / 0.7) ** 2 : 1 - 0.12 * Math.sin(((x - 0.7) / 0.3) * Math.PI));
    // mini-gráfico (tendência), interruptor + calendário de 31 dias
    const gx = -10, bars = [9, 10, 8, 9, 4].map((v, k) => { const m = S.pilar(13, 13, k === 4 ? C.pulso : 0xa9b8c4); m.position.set(gx - 28 + k * 16, 0, -15); gs.add(m); return { m, v }; });
    const media = []; for (let k = 0; k < 9; k++) { const m = box(5, 1, 1.6, C.sol); m.position.set(gx - 36 + k * 9.5, 9 * 5.5 + 1, -15); media.push(m); }
    const lT = sp('último mês', '#EEF3F1', 14), lM = sp('média', hex(C.sol), 14); lT.position.set(gx + 58, 24, -15); lM.position.set(gx - 46, 62, -15);
    const sw = new T.Group(); sw.position.set(-80, 0, -15); gs.add(sw); box(26, 4, 16, C.painel, sw).position.y = 2; const lev = box(3, 20, 3, C.vital, sw); lev.geometry.translate(0, 10, 0); lev.position.y = 4;
    const dias = []; for (let k = 0; k < 31; k++) { const m = box(6.5, 1.6, 6.5, C.borda); m.position.set(-50 + (k % 7) * 8.4, 1, -38 + Math.floor(k / 7) * 8.4); dias.push(m); }
    const frac = S.pilar(40, 6, C.vital); frac.position.set(30, 0, -15); gs.add(frac); const fraBg = box(40, 0.6, 6, C.borda); fraBg.position.set(50, 0.3, -15);
    // vidro da regra, selo de ganho, cadeado, seta "CRM move"
    const vReg = S.vidro(60, 40, C.vital); vReg.position.set(135, 0, 42); gs.add(vReg); const selo = new T.Mesh(new T.CylinderGeometry(7, 7, 1.6, 32), mat(C.sol)); selo.rotation.x = Math.PI / 2; selo.position.set(135, 52, 42); gs.add(selo); const lSelo = sp('+ AUC', hex(C.sol), 13); lSelo.position.set(135, 68, 42);
    const cad = new T.Group(); box(14, 11, 6, C.sol, cad).position.y = 5.5; const arco = new T.Mesh(new T.TorusGeometry(4.6, 1.2, 8, 20, Math.PI), mat(C.sol)); arco.position.y = 11; cad.add(arco); cad.position.set(-105, 36, 42); gs.add(cad);
    const seta = new T.Group(); const sh = new T.Mesh(new T.CylinderGeometry(2.6, 2.6, 16, 12), mat(C.vital)); sh.position.y = 8; const sc = new T.Mesh(new T.ConeGeometry(7, 10, 16), mat(C.vital)); sc.position.y = 21; seta.add(sh, sc); seta.position.set(-35, 28, 42); gs.add(seta); const lCrm = sp('CRM move', hex(C.vital), 15, hex(C.vital)); lCrm.position.set(-35, 58, 42);
    // o que nunca entra: sexo, idade, lesão
    const NE = ['sexo', 'idade', 'lesão'], ne = NE.map((s, k) => { const m = box(14, 4, 14, C.neutro); const l = sp(s, '#EEF3F1', 14); return { m, l, k }; });
    const vNo = S.vidro(70, 50, C.pulso); vNo.position.set(125, 0, 10); gs.add(vNo); const lgpd = sp('LGPD art. 11', hex(C.pulso), 15, hex(C.pulso)); const med = new T.Group(); const arc = new T.Mesh(new T.TorusGeometry(16, 2, 8, 30, Math.PI), mat(C.neutro)); med.add(arc); const agu = box(1.6, 15, 1.6, C.sol, med); agu.geometry.translate(0, 7, 0); med.position.set(-85, 8, -10); gs.add(med); const lMed = sp('AUC', '#EEF3F1', 13); lMed.position.set(-85, 38, -10);
    const lin = box(170, 1, 2, C.neutro); lin.position.set(-5, 14, -15); const des = new T.Mesh(new T.CylinderGeometry(3, 0.2, 14, 8), mat(C.pulso)); des.position.set(-60, 22, -15); gs.add(des); const lDes = sp('desligou', hex(C.pulso), 14); lDes.position.set(-60, 46, -15);
    const posts = []; for (let k = 0; k < 14; k++) { const x = k === 0 ? -72 : -46 + ((k - 1) % 13) * 9.4, m = new T.Mesh(new T.SphereGeometry(3.6, 12, 8), mat(C.p4)); m.position.set(x, 18 + ((k % 3) - 1) * 5, -15); gs.add(m); posts.push(m); }
    const lPost = sp('vou sair', hex(C.p4), 14); lPost.position.set(30, 46, -15);
    const deg = [0, 1, 2, 3].map((k) => { const m = box(40, 8 + k * 8, 24, C.vital); m.position.set(-72 + k * 44, (8 + k * 8) / 2, 30); return m; });
    const L = (lo, hi, t) => [lo, hi, t];
    const bxs = [[0, [-142, 0, -75, 142, 135, 75]], [M['familias.4'].ini, [-142, 0, -75, 142, 135, 75]], [M['fora.1'].ini, [-142, 0, -75, 150, 135, 75]], [M['fora.7'].ini, [-100, 0, -10, 105, 70, 70]]];
    const boxDe = (t) => { let k = 0; bxs.forEach((e, i) => { if (t >= e[0]) k = i; }); const a = bxs[k][1]; if (!k) return a; const f = ez.viagem(cl((t - bxs[k][0]) / 1500)), b = bxs[k - 1][1]; return a.map((v, i) => lp(b[i], v, f)); };
    const cam = { alvo: [0, 40, 20], elev: 30, azim: -6, dist: 360, fov: 30 }; passos.forEach((p) => (p.cam = cam)); void L;
    const tag = document.createElement('div'); tag.className = 'placa'; tag.style.cssText = 'position:absolute;left:72px;top:140px;font-size:26px;line-height:32px;visibility:inherit;color:#A9B8C4'; tag.textContent = 'ilustração: ficha com ' + nF + ' variáveis'; ctx.el.appendChild(tag);
    return { id: 'variaveis', prova: 'O modelo vê quatro famílias de variáveis; só o comportamento se move; o que é proibido ou chega tarde fica fora.', passos, cam: () => cam,
      caixa(t) { const a = boxDe(t); return new T.Box3(new T.Vector3(a[0], a[1], a[2]).multiplyScalar(K), new T.Vector3(a[3], a[4], a[5]).multiplyScalar(K)); },
      seek(t) {
        const e = ez.viagem, E = ez.chegada, p = (id) => u(t, id, 'linear'), w = (id) => t >= M[id].ini && t < M[id].fim, vis = (o, on) => { o.visible = !!on; };
        const f1 = p('ficha.1'), fa1 = p('familias.1'), fo1 = p('fora.1'), fo7 = p('fora.7');
        ficha.scale.set(1, Math.max(0.01, E(ph(f1, 0, 0.5))), 1); ficha.position.y = FY + 3 * Math.sin(t / 900); ficha.visible = true; vis(pino, true); vis(lC1, f1 > 0.3); lC1.position.y = 52;
        slots.forEach((s, k) => { const c1 = p('c1.1'), lit = k === 0 || k === 1 ? 0 : k === 2 ? 2 : -1; const idx = [0, 1, 4].indexOf(k); const on = idx >= 0 && c1 > idx * 0.2; s.material.color.setHex(on ? (k === 4 ? C.sol : C.p3) : C.borda); s.material.emissive.setHex(on ? (k === 4 ? 0x665520 : 0x1d4a60) : 0x000000); s.scale.setScalar(on ? 1.25 : 1); void lit; });
        trays.forEach((tr, f) => { const a = E(ph(fa1 + (t > M['familias.1'].fim ? 1 : 0), f * 0.12, f * 0.12 + 0.5)); tr.scale.setScalar(Math.max(0.01, a)); tr.children.forEach((c) => { if (c.isSprite) c.visible = a > 0.5; }); });
        tok.forEach((m) => { const d = m.userData, J = jan(d.f), a = cl((t - J.ini - d.k * J.dur * 0.7 / CNT[d.f]) / 700), q = quica(a); m.visible = t >= J.ini && a > 0.001; m.position.set(d.x, lp(140, 2.5, q) + 0, lp(FZ + 10, d.z, e(a)));
          let ex = 0; if (d.f === 3 && d.k === 4 && t >= M['familias.8'].ini) { const c8 = p('familias.8'); m.position.set(lp(d.x, 135, e(ph(c8, 0.1, 0.6))), 2.5 + 12 * Math.sin(ph(c8, 0.1, 0.6) * Math.PI), d.z + (42 - d.z) * ph(c8, 0.1, 0.6)); ex = c8; void ex; if (ph(c8, 0.6, 1) > 0 && ph(c8, 0.6, 1) < 1) m.position.x = lp(135, 135, 0); if (ph(c8, 0.8, 1) > 0) m.position.x = lp(135, d.x, ph(c8, 0.85, 1)); } });
        // mini-gráfico e interruptor
        const g4 = w('familias.4') ? E(ph(p('familias.4'), 0, 0.2)) : 0, g5 = w('familias.5') ? E(ph(p('familias.5'), 0, 0.15)) : 0, c4 = p('familias.4');
        bars.forEach((b, k) => { S.altura(b.m, b.v * 5.5 * E(ph(c4, k * 0.08, 0.3 + k * 0.08)) * (w('familias.4') ? 1 : 0)); }); media.forEach((m) => vis(m, w('familias.4') && c4 > 0.45)); vis(lT, w('familias.4') && c4 > 0.5); vis(lM, w('familias.4') && c4 > 0.45); void g4;
        const c5 = p('familias.5'); vis(sw, w('familias.5')); lev.rotation.z = lp(0.7, -0.7, e(ph(c5, 0.1, 0.4))); lev.material.color.setHex(c5 > 0.3 ? C.vital : C.neutro);
        dias.forEach((m, k) => { vis(m, w('familias.5') && c5 > 0.35); const on = k < diasAt && c5 > 0.5 + k * 0.012; m.material.color.setHex(on ? C.vital : C.borda); }); const fr = w('familias.5') ? e(ph(c5, 0.75, 1)) : 0; S.altura(frac, 0.1); frac.scale.x = Math.max(0.01, fr * diasAt / 31); frac.scale.y = 1; frac.visible = fr > 0.01; vis(fraBg, fr > 0.01);
        // vidro da regra + selo
        const c8 = p('familias.8'); vis(vReg, w('familias.8') || (t > M['familias.8'].ini && t < M['c1.1'].ini)); vis(selo, c8 > 0.55 && t < M['c1.1'].ini); vis(lSelo, c8 > 0.55 && t < M['c1.1'].ini); selo.rotation.z = t / 600; selo.scale.setScalar(E(ph(c8, 0.55, 0.8)));
        // calendário trancado, comportamento "CRM move"
        const k2 = p('c1.2'), on2 = t >= M['c1.2'].ini && t < M['fora.1'].ini; vis(cad, on2); cad.scale.setScalar(Math.max(0.01, E(ph(k2, 0, 0.3)))); vis(seta, on2 && k2 > 0.3); vis(lCrm, on2 && k2 > 0.4); seta.position.y = 28 + 4 * Math.sin(t / 300); seta.scale.setScalar(Math.max(0.01, E(ph(k2, 0.3, 0.6))));
        // o que nunca entra
        const f1p = p('fora.1'), f2 = p('fora.2'), f3 = p('fora.3'), f4 = p('fora.4'), f5 = p('fora.5'), f6 = p('fora.6'), onF = t >= M['fora.1'].ini && t < M['fora.5'].ini;
        vis(vNo, onF); ne.forEach((o, k) => { const ap = E(ph(f1p, k * 0.2, 0.7 + k * 0.1)); let x = lp(250, 140, ap), y = 10 + 4 * k, z = -10 + k * 20;
          if (k < 2 && f2 > 0) { const c = ph(f2, 0.2 + k * 0.25, 0.9); x = 140 + 6 * c; y = lp(10 + 4 * k, 2, quica(c) * (c > 0 ? 1 : 0)); }
          if (k === 2 && f3 > 0) { y = 10 + 8 + 2 * Math.sin(t / 300); } if (k === 2 && f4 > 0) { x = lp(140, 250, e(ph(f4, 0, 0.5))); y = 18 + 30 * ph(f4, 0, 0.6); }
          o.m.position.set(x, y, z); o.l.position.set(x, y + 14 + k * 11, z); o.m.visible = onF || (k === 2 && f4 > 0 && f4 < 1 && t < M['fora.5'].ini); o.l.visible = o.m.visible && ap > 0.4; o.m.material.color.setHex(k === 2 && f3 > 0.1 ? C.pulso : C.neutro); });
        vis(lgpd, t >= M['fora.3'].ini && t < M['fora.4'].ini + 2000); lgpd.position.set(125, 56 + 2 * Math.sin(t / 400), 20);
        vis(med, t >= M['fora.4'].ini && t < M['fora.5'].ini + 500); vis(lMed, med.visible); agu.rotation.z = 0.04 * Math.sin(t / 700) - 0.03 * ez.chegada(ph(f4, 0, 0.7));
        const onP = t >= M['fora.5'].ini && t < M['fora.7'].ini; vis(lin, onP); vis(des, onP); vis(lDes, onP && f5 > 0.2);
        posts.forEach((m, k) => { const a = onP ? E(ph(f5, 0.15 + k * 0.045, 0.3 + k * 0.045)) * (1 - e(ph(f6, k * 0.03, 0.5 + k * 0.03))) : 0; vis(m, a > 0.01); m.scale.setScalar(Math.max(0.01, a)); }); vis(lPost, onP && f5 > 0.4 && f6 < 0.3);
        // ponte: a ficha fecha e vira um ponto; quatro degraus
        const sh2 = e(ph(fo7, 0, 0.45)); ficha.scale.y = Math.max(0.01, ficha.scale.y * (1 - sh2)); ficha.visible = !(sh2 >= 1); trays.forEach((tr) => (tr.visible = fo7 < 0.2)); tok.forEach((m) => { if (fo7 > 0.2) m.visible = false; });
        deg.forEach((m, k) => { vis(m, fo7 > 0.2); const a = E(ph(fo7, 0.3 + k * 0.12, 0.55 + k * 0.12)); m.scale.y = Math.max(0.01, a); m.position.y = (8 + k * 8) / 2 * a; }); void E; void fa1; void fo1;
      },
      ancoras() { return {}; },
    };
  };
})();
