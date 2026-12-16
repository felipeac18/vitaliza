/* entregaveis.js · Aula 1 (1.2) e Aula 4 (4.5). O espectador entende: "o trabalho vira oito entregas em duas trilhas; cada ideia tem um dono único e
   todo número vem de um só arquivo; a apresentação técnica tem oito telas, cada uma ligada ao capítulo que a explica".
   Mapeamento: 1 cartão = 1 entrega (arquivo) · faixa = trilha (Negócios azul, Tecnologia verde) · fio fino com seta = "só cita" (aponta para o dono)
   · bloco central = results.json (fonte única; pontos que correm pelos fios = o número descendo até cada entrega) · 4.5: a Apresentação abre em T1–T8,
   cada tela com o capítulo do curso que a explica. */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  const F = (w, px) => w + ' ' + px + 'px Archivo, sans-serif';
  VTZ.cartaz = VTZ.cartaz || function (w, d, px, pinta) { // plano deitado com textura de canvas; m.pinta(chave) só redesenha se a chave mudar
    const c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(d * px);
    const tex = new T.CanvasTexture(c); tex.anisotropy = 8; tex.colorSpace = T.SRGBColorSpace;
    const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
    m.rotation.x = -Math.PI / 2; let k0 = null;
    m.pinta = (k) => { if (k === k0) return; k0 = k; const x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height); pinta(x, c.width, c.height, k); tex.needsUpdate = true; };
    if (document.fonts) ['400', '600', '800'].forEach((p) => document.fonts.load(p + ' 40px Archivo').then(() => { k0 = null; }));
    return m;
  };
  VTZ.cenas.entregaveis = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, cartaz = VTZ.cartaz;
    const passos = [['trilhas.1', 3400], ['trilhas.2', 9700], ['trilhas.3', 9000], ['dono.1', 6200], ['dono.2', 5500], ['dono.3', 8400], ['cartoes.1', 12500]].map(([id, dur]) => ({ id, dur }));
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; }); const u = VTZ.passos(passos);
    const std = (c, o) => new T.MeshStandardMaterial({ color: c, emissive: new T.Color(c).multiplyScalar(0.2), roughness: 0.5, fog: false, transparent: o != null, opacity: o == null ? 1 : o });
    const K = [['Board Deck', 'a decisão', 'deck', 0], ['Plano de Intervenção', 'como executar', 'doc', 0], ['Modelo de ROI', 'a conta', 'sheet', 0], ['App', 'ao vivo', 'app', 1],
      ['Apresentação', '8 telas', 'deck', 1], ['Model card', 'os limites', 'doc', 1], ['Notebooks', 'os números', 'code', 1], ['Código', 'o sistema', 'code', 1]];
    const POS = [[-170, -100], [0, -100], [170, -100], [-170, 60], [0, 60], [170, 60], [-85, 140], [85, 140]], COR = [C.dinheiro, C.vital], BLOCO = [0, -20];
    const TELAS = [['T1', 'O sistema', '1.2'], ['T2', 'Validação no tempo', '2.4'], ['T3', 'Matriz e AUC', '2.4 · 2.6'], ['T4', 'Precisão e recall', '2.6'], ['T5', 'SHAP e erros', '2.7'], ['T6', 'O prompt', '4.2'], ['T7', 'A arquitetura', '4.3'], ['T8', 'Os limites', '4.6']];
    const rr = (x, a, b, w, h, r, cor) => { x.fillStyle = cor; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    function icone(x, k, cx, cy, s, cor) {
      x.strokeStyle = cor; x.fillStyle = cor; x.lineWidth = s * 0.07; x.lineJoin = 'round';
      if (k === 'deck') { x.strokeRect(cx - s / 2, cy - s * 0.35, s, s * 0.7); [0.2, 0.5].forEach((f, i) => x.fillRect(cx - s * 0.32 + i * s * 0.34, cy + s * 0.08 - i * s * 0.18, s * 0.16, s * 0.2 + i * s * 0.18)); }
      else if (k === 'doc') { x.strokeRect(cx - s * 0.36, cy - s / 2, s * 0.72, s); for (let i = 0; i < 4; i++) x.fillRect(cx - s * 0.22, cy - s * 0.3 + i * s * 0.2, s * (i === 3 ? 0.25 : 0.44), s * 0.07); }
      else if (k === 'sheet') { x.strokeRect(cx - s / 2, cy - s * 0.4, s, s * 0.8); for (let i = 1; i < 3; i++) { x.fillRect(cx - s / 2, cy - s * 0.4 + i * s * 0.267, s, s * 0.05); x.fillRect(cx - s / 2 + i * s * 0.33, cy - s * 0.4, s * 0.05, s * 0.8); } }
      else if (k === 'app') { x.strokeRect(cx - s * 0.32, cy - s / 2, s * 0.64, s); x.fillRect(cx - s * 0.32, cy - s / 2, s * 0.64, s * 0.14); x.beginPath(); x.arc(cx, cy + s * 0.15, s * 0.16, 0, 7); x.fill(); }
      else { x.font = F(800, s * 0.8); x.textAlign = 'center'; x.fillText('</>', cx, cy + s * 0.27); }
    }
    function pintaCard(i) {
      const [nome, papel, ic, tr] = K[i]; return (x, W, H, kk) => {
        rr(x, 0, 0, W, H, 26, '#13212F'); rr(x, 0, 0, 22, H, 10, '#' + COR[tr].toString(16).padStart(6, '0'));
        if (kk !== 1) icone(x, ic, 112, H / 2, 112, '#EEF3F1'); x.textAlign = 'left'; x.fillStyle = '#EEF3F1'; // resumo 5.8: sem ícone, letra maior
        const k = nome.lastIndexOf(' '), duas = nome.length > 11 && k > 0, X = kk === 1 ? 56 : 200, fit = (tx, y) => { let px = kk === 1 ? 104 : 78; x.font = F(800, px); while (x.measureText(tx).width > W - X - 24) x.font = F(800, --px); x.fillText(tx, X, y); };
        if (duas) { fit(nome.slice(0, k), 142); fit(nome.slice(k + 1), 226); } else fit(nome, 176);
        x.fillStyle = '#A9B8C4'; x.font = F(600, kk === 1 ? 64 : 56); x.fillText(papel, X, duas ? 312 : 252);
      };
    }
    const cards = K.map((k, i) => { const m = new T.Group(); g.add(m);
      const slab = new T.Mesh(new T.BoxGeometry(150, 3, 70), std(C.painel)); slab.position.y = 1.5; m.add(slab);
      const top = cartaz(150, 70, 5, pintaCard(i)); top.position.y = 3.2; top.pinta(0); m.add(top); m.top = top;
      const sb = S.sombra(80); sb.scale.set(1.0, 0.5, 1); m.add(sb); return m; });
    const faixa = (z0, z1, cor) => { const f = S.faixa(540, z1 - z0, cor, 0.13); f.position.set(0, 0.1, (z0 + z1) / 2); g.add(f); return f; };
    const rails = [faixa(-142, -58, C.dinheiro), faixa(18, 182, C.vital)];
    const nomes = [['NEGÓCIOS', C.dinheiro, -154], ['TECNOLOGIA', C.vital, 6]].map(([nm, cor, z]) => { const m = cartaz(200, 20, 6, (x) => { x.fillStyle = '#' + cor.toString(16).padStart(6, '0'); x.font = F(800, 96); x.fillText(nm, 8, 100); }); m.position.set(-165, 0.3, z + 6); m.pinta(0); g.add(m); return m; });
    const bloco = new T.Group(); bloco.position.set(BLOCO[0], 0, BLOCO[1]); g.add(bloco);
    const laje = new T.Mesh(new T.BoxGeometry(170, 4, 40), new T.MeshBasicMaterial({ color: C.sol, fog: false })); laje.position.y = 2; bloco.add(laje);
    const bt = cartaz(170, 40, 5, (x, W, H) => { x.fillStyle = '#0D1B2A'; x.font = F(800, 92); x.textAlign = 'center'; x.fillText('results.json', W / 2, 96); x.font = F(600, 50); x.fillText('fonte única dos números', W / 2, 160); }); bt.position.y = 4.2; bt.pinta(0); bloco.add(bt); bloco.add(S.sombra(90));
    const halo = new T.Mesh(new T.PlaneGeometry(168, 88), new T.MeshBasicMaterial({ color: C.sol, transparent: true, opacity: 0.4, depthWrite: false })); halo.rotation.x = -Math.PI / 2; halo.position.set(POS[1][0], 0.15, POS[1][1]); g.add(halo);
    const fio = (cor) => { const f = new T.Group(), l = new T.Mesh(new T.BoxGeometry(1, 0.9, 1.8), new T.MeshBasicMaterial({ color: cor, fog: false })), p = new T.Mesh(new T.ConeGeometry(3.6, 9, 12), new T.MeshBasicMaterial({ color: cor, fog: false })); p.rotation.z = -Math.PI / 2; f.add(l, p); f.l = l; f.p = p; g.add(f); return f; };
    function poeFio(f, a, b, p) { const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz); f.position.set(a[0], 3.6, a[1]); f.rotation.y = -Math.atan2(dz, dx); f.l.scale.x = Math.max(0.01, L * p); f.l.position.x = L * p / 2; f.p.position.x = L * p; f.p.visible = p > 0.05; f.visible = p > 0.01; }
    const dono = POS.map((_, i) => (i === 1 ? null : fio(C.sol))), res = POS.map(() => fio(C.vital)), pulsos = POS.map(() => new T.Mesh(new T.SphereGeometry(3.2, 14, 10), new T.MeshBasicMaterial({ color: 0xbbffe6, fog: false }))); pulsos.forEach((p) => g.add(p));
    const fim = (i) => { const [x, z] = POS[i], ax = Math.max(-85, Math.min(85, x)); return [[x, z + (z < BLOCO[1] ? 35 : -35)], [ax, BLOCO[1] + (z < BLOCO[1] ? -20 : 20)]]; };
    const lado = (i) => { const [x, z] = POS[i], [ox, oz] = POS[1], dx = ox - x, dz = oz - z, L = Math.hypot(dx, dz) || 1; return [[x + dx / L * 77, z + dz / L * 38], [ox - dx / L * 80, oz - dz / L * 40]]; };
    const tiles = TELAS.map((tl, i) => { const m = cartaz(200, 64, 5, (x, W, H, k) => { rr(x, 0, 0, W, H, 26, '#13212F'); x.fillStyle = k ? '#FFD25E' : '#A9B8C4'; x.fillRect(0, 0, 20, H); x.textAlign = 'left';
        x.font = F(800, 110); x.fillStyle = k ? '#FFD25E' : '#EEF3F1'; x.fillText(tl[0], 56, 130); x.font = F(700, 72); x.fillStyle = '#EEF3F1'; x.fillText(tl[1], 250, 128); x.font = F(800, 72); x.fillStyle = '#1FD69B'; x.fillText('cap. ' + tl[2], 56, 262); });
      m.pinta(0); g.add(m); return m; });
    const L = document.createElement('div'); L.className = 'placa sol'; L.dataset.ancora = 'dono'; ctx.el.appendChild(L); L.textContent = 'threshold';
    const cam = { alvo: [0, 0, 20], elev: 62, azim: -2, dist: 300, fov: 30 }; passos.forEach((p) => (p.cam = cam));
    const e = VTZ.ease.chegada, V = VTZ.ease.viagem, cl = VTZ.clamp, lerp = VTZ.lerp, X0 = passos[6].ini;
    return {
      id: 'entregaveis', prova: 'O trabalho vira oito entregas com dono único, ligadas a uma fonte única de números.', passos, cam: () => cam,
      seek(t) {
        const tr1 = u(t, 'trilhas.1', 'linear'), tr2 = u(t, 'trilhas.2', 'linear'), tr3 = u(t, 'trilhas.3', 'linear'), d1 = u(t, 'dono.1', 'linear'), d2 = u(t, 'dono.2', 'linear'), ct = u(t, 'cartoes.1', 'linear');
        const emD = t >= passos[3].ini && t < X0, emB = t >= passos[4].ini && t < X0, tp = ctx.mundo.tempo.value / 1000;
        const sai = 1 - cl((ct - 0.12) / 0.1) * (t >= X0 ? 1 : 0), r58 = VTZ.fala && VTZ.fala.cap === '5.8', t1 = r58 ? 1 : tr1; // resumo 5.8: as duas trilhas (= duas pastas) inteiras já no 1º segundo da fala, mais visíveis
        // rodada 4 do resumo: duas fileiras alinhadas de cartões iguais (Negócios 3, Tecnologia 5); results.json entre elas; cada faixa acende com o 1º cartão
        if (r58 && !POS.r58) { [[-160, -78], [0, -78], [160, -78], [-320, 78], [-160, 78], [0, 78], [160, 78], [320, 78]].forEach((q, i) => { POS[i] = q; }); POS.r58 = 1; cards.forEach((c) => c.top.pinta(1)); BLOCO[1] = 0; bloco.position.z = 0;
          rails.forEach((r, i) => { r.geometry.dispose(); r.geometry = new T.PlaneGeometry(i ? 820 : 500, 96); r.position.z = i ? 78 : -78; });
          nomes.forEach((n, i) => { n.position.set(i ? -315 : -155, 0.3, i ? 18 : -138); }); halo.position.set(POS[1][0], 0.15, POS[1][1]); }
        const kRow = (i) => (i ? cl(tr3 / 0.5) : cl(tr2 / 0.6));
        rails.forEach((r, i) => { const k = V(cl(t1 * 2 - i * 0.7)); r.scale.x = Math.max(0.001, k); r.visible = k * sai > 0.01; r.material.opacity = r58 ? 0.2 + 0.12 * e(kRow(i)) : 0.13; }); nomes.forEach((n, i) => S.alfa(n, V(cl(t1 * 2 - i * 0.7)) * sai));
        cards.forEach((c, i) => {
          const k = i < 3 ? cl((tr2 - 0.12 * i) / 0.6) : cl((tr3 - 0.1 * (i - 3)) / 0.5), q = e(k), [x, z] = POS[i];
          let px = x, pz = z, a = q > 0 ? 1 : 0, esc = 1;
          if (ct > 0 || t >= X0) { if (i === 4) { const m = V(cl(ct / 0.16)); px = lerp(x, 0, m); pz = lerp(z, 0, m); esc = lerp(1, 1.25, m); a = 1 - cl((ct - 0.2) / 0.08); } else a = (1 - 0.78 * V(cl(ct / 0.14))) * (1 - cl((ct - 0.16) / 0.1)); }
          if (r58) { c.position.set(px, 0, pz); a *= q; } else c.position.set(lerp(0, px, q), 62 * (1 - q) + 70 * Math.sin(Math.PI * k) * (1 - q) * 0.4 + 0.1 * Math.sin(tp * 1.7 + i), lerp(-20, pz, q)); c.scale.setScalar(esc); S.alfa(c, a);
        });
        S.alfa(halo, emD ? cl(d1 * 3) * (0.55 + 0.45 * Math.sin(tp * 4)) * (1 - cl(d2 * 4)) : 0);
        dono.forEach((f, i) => { if (!f) return; const [a, b] = lado(i); poeFio(f, a, b, emD ? V(cl((d1 - 0.25 - 0.06 * i) / 0.4)) : 0); S.alfa(f, emD ? 1 - cl(d2 * 4) : 0); });
        const lb = emD ? cl(d1 * 4) * (1 - cl(d2 * 5)) : 0; L.style.opacity = lb; L.style.visibility = lb > 0.01 ? 'inherit' : 'hidden';
        S.alfa(bloco, emB ? e(cl(d2 * 2.5)) : 0);
        res.forEach((f, i) => { const [a, b] = fim(i), k = emB ? V(cl((d2 - 0.2 - 0.04 * i) / 0.4)) : 0; poeFio(f, a, b, k); S.alfa(f, k > 0 ? 1 : 0);
          const ph = (tp * 0.55 + i * 0.137) % 1, w = V(ph); pulsos[i].visible = k > 0.95; pulsos[i].position.set(lerp(b[0], a[0], w), 4.5, lerp(b[1], a[1], w)); });
        tiles.forEach((m, i) => { const k = ct > 0.2 ? e(cl((ct - 0.2 - 0.02 * i) / 0.18)) : 0, col = i % 2, ln = Math.floor(i / 2), on = ct > 0.42 + i * 0.065;
          m.pinta(on ? 1 : 0); m.position.set(lerp(0, -108 + col * 216, k), 4 + 34 * Math.sin(Math.PI * k), lerp(0, -114 + ln * 76, k)); S.alfa(m, k > 0 ? 0.35 + 0.65 * (on ? 1 : 0.62) : 0); });
      },
      caixa(t) {
        const k = V(cl(u(t, 'cartoes.1', 'linear') / 0.4)), a = [-262, 0, -160, 262, 34, 184], b = [-226, 0, -150, 226, 30, 150];
        const m = a.map((v, i) => lerp(v, b[i], t >= X0 ? k : 0)); return new T.Box3(new T.Vector3(m[0], m[1], m[2]), new T.Vector3(m[3], m[4], m[5]));
      },
      ancoras() { const o = ctx.origem; return { dono: new T.Vector3(o.x + POS[1][0], o.y + 14, o.z + POS[1][1] - 38) }; },
    };
  };
})();
