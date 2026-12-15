/* aula.js · linha do tempo dos vídeos-aula sobre o deck (ARQUITETURA §3.1). Tudo é função pura de T (ms):
   capítulo = cartão (2,5 s) + trechos com os tempos reais da narração (tempos\<cap>.json; áudio começa no fim do cartão).
   Trecho: se a cena muda, viagem de 1.600 ms (pelotão migra, câmera voa); o passo da cena começa 250 ms depois, 1,25× mais
   lento que no slide, e segura no fim (respiro + deriva: nunca parado). Rótulos entram 200 ms após o trecho; no máximo 3 na
   tela, os antigos esmaecem. 'edai' = cartão de 5 s; 'ponte' = cartão do próximo capítulo. */
(function () {
  const VTZ = window.VTZ;
  const CARTAO = 2500, VIAGEM = 1600, LENTO = 1.25;
  VTZ.Aula = function (deck, A) {
    const slides = deck.slides, idx = {}; slides.forEach((s, i) => (idx[s.el.dataset.cena] = i));
    const raiz = document.getElementById('palco');
    const ov = document.createElement('div'); ov.className = 'aula-ov';
    ov.innerHTML = '<div class="aula-topo"><small></small><b></b></div><div class="aula-col"><div class="aula-rot"></div><div class="aula-zona"></div></div><div class="aula-chave"></div><div class="aula-edai"><small>e daí?</small><b></b></div><div class="aula-cartao"><small></small><b></b></div>';
    raiz.appendChild(ov);
    const elC = ov.querySelector('.aula-cartao'), elR = ov.querySelector('.aula-rot'), elE = ov.querySelector('.aula-edai'), elK = ov.querySelector('.aula-chave'), elT = ov.querySelector('.aula-topo');
    VTZ.aulaZona = ov.querySelector('.aula-zona');
    // plano: capítulos em sequência; cada trecho sabe sua cena, o passo resolvido e se começa com viagem
    let T0 = 0; const caps = A.caps.map((c) => {
      const cap = { ...c, T0 }; let ant = null; const cont = {}, tot = {};
      c.trechos.forEach((t) => { const ch = t.cena + '|' + t.passo; tot[ch] = (tot[ch] || 0) + 1; });
      cap.trechos = c.trechos.map((t, k) => {
        const s = slides[idx[t.cena]], chave = t.cena + '|' + t.passo; cont[chave] = (cont[chave] || 0) + 1;
        const ids = s ? s.cena.passos.map((p) => p.id) : [];
        // resolução do passo: 'passo@cap.n' → 'passo@cap' (fatiado) → 'passo.n' → 'passo' (fatiado) → último
        const n = cont[chave], pc = t.passo + '@' + c.id, cands = [pc + '.' + n, pc, t.passo + '.' + n, t.passo];
        const pid = cands.find((x) => ids.includes(x)) || ids[ids.length - 1];
        const P = s ? s.cena.passos.find((p) => p.id === pid) : null;
        // passo único usado em m trechos (sem variantes .n): cada trecho toca a sua fatia, em ordem (nunca repete do zero)
        const sub = P && (pid === t.passo || pid === pc) && tot[chave] > 1 ? [(cont[chave] - 1) / tot[chave], cont[chave] / tot[chave]] : null;
        const tr = { ...t, k, s: idx[t.cena], P, sub, viagem: ant != null && ant !== t.cena, ini: t.ini * 1000 + CARTAO, fim: t.fim_pausa * 1000 + CARTAO, falaDur: (t.fim - t.ini) * 1000 };
        ant = t.cena; return tr;
      });
      cap.dur = CARTAO + c.dur_s * 1000; T0 += cap.dur; return cap;
    });
    const total = T0; let aulaPiso = null;
    const rotEls = []; caps.forEach((c) => c.trechos.forEach((t) => { t.rotEls = (t.rotulos || []).map((h) => { const e = document.createElement('div'); e.className = 'placa aula-p'; e.innerHTML = h; elR.appendChild(e); rotEls.push(e); return e; }); }));

    function tCena(tr, tl) { // tempo local da cena para o trecho tr no instante tl (ms desde o início do trecho)
      if (!tr.P) return 0;
      const d0 = (tr.viagem ? VIAGEM : 0) + 250;
      if (tr.sub) { const a = tr.P.ini + tr.sub[0] * (tr.P.dur - 1), b = tr.P.ini + tr.sub[1] * (tr.P.dur - 1);
        return a + VTZ.ease.viagem(VTZ.clamp((tl - d0) / Math.max(1200, Math.min(4000, (tr.fim - tr.ini) * 0.6)))) * (b - a); }
      return tr.P.ini + VTZ.clamp((tl - d0) / LENTO / Math.max(1, tr.P.dur)) * (tr.P.dur - 1);
    }
    // auto-fit: projeta os 8 cantos da caixa do que importa no passo e acha a distância em que ela ocupa ~70% do palco
    // (palco = 1.320 px à esquerda da coluna de texto, de y 140 a 1.000; centro em jx 0,345 / jy 0,53)
    const V = THREE.Vector3, D2R = Math.PI / 180, FX = 0.69 * 0.78, FY = 0.80 * 0.78;
    const camT = new THREE.PerspectiveCamera(32, 16 / 9, 1, 8000);
    function enquadrar(b, o, c) { // itera: projeta os cantos, corrige distância (tamanho) e alvo (centro) até a caixa caber no palco
      const az = c.azim * D2R, el = c.elev * D2R, f = new V(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az));
      const x = new V().crossVectors(new V(0, 1, 0), f).normalize(), y = new V().crossVectors(f, x), tH = Math.tan((c.fov * D2R) / 2);
      const cs = []; for (let i = 0; i < 8; i++) cs.push(new V(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).add(o));
      const alvo = b.getCenter(new V()).add(o), sz = b.getSize(new V()); let D = Math.max(sz.x, sz.y, sz.z) / tH;
      camT.fov = c.fov; camT.updateProjectionMatrix();
      for (let it = 0; it < 5; it++) {
        camT.position.copy(alvo).addScaledVector(f, D); camT.up.set(0, 1, 0); camT.lookAt(alvo); camT.updateMatrixWorld();
        let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const p of cs) { const q = p.clone().project(camT); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); }
        alvo.addScaledVector(x, ((x0 + x1) / 2) * D * tH * (16 / 9)).addScaledVector(y, ((y0 + y1) / 2) * D * tH);
        D *= Math.max((x1 - x0) / 2 / FX, (y1 - y0) / 2 / FY);
      }
      c.alvo = alvo; c.dist = D; c.jx = 0.345; c.jy = 0.53;
    }
    // rótulos ancorados: no máximo 2 por cena; se colidem, o de baixo desce/o de cima sobe; nunca entram na coluna nem no topo
    function semColisao(els) {
      const rs = els.map((e) => ({ e, r: e.getBoundingClientRect() })).filter((o) => o.r.width > 0);
      const k = raiz.getBoundingClientRect().width / 1920 || 1;
      rs.forEach((o) => { const dx = Math.min(0, 1300 - o.r.right / k) + Math.max(0, 40 - o.r.left / k), dy = Math.max(0, 150 - o.r.top / k);
        if (dx || dy) { o.e.style.left = (parseFloat(o.e.style.left) + dx).toFixed(1) + 'px'; o.e.style.top = (parseFloat(o.e.style.top) + dy).toFixed(1) + 'px'; o.r = o.e.getBoundingClientRect(); } });
      rs.sort((a, b) => a.r.top - b.r.top);
      for (let i = 1; i < rs.length; i++) for (let j = 0; j < i; j++) {
        const A = rs[j].r, B = rs[i].r, sx = Math.min(A.right, B.right) - Math.max(A.left, B.left), sy = A.bottom + 10 * k - B.top;
        if (sx > 0 && sy > 0) { rs[i].e.style.top = (parseFloat(rs[i].e.style.top) + sy / k).toFixed(1) + 'px'; rs[i].r = rs[i].e.getBoundingClientRect(); }
      }
    }
    // acabamento: luz com volume (chave quente de lado + contraluz frio) e um 'piso' discreto mais claro sob o palco
    (function () {
      const m = deck.mundo, cena = m.cena; cena.children.forEach((o) => { if (o.isHemisphereLight) o.intensity = 0.55; if (o.isDirectionalLight) { o.intensity = 1.35; o.position.set(-0.6, 1, 0.8); } });
      const rim = new THREE.DirectionalLight(0x9fd8ff, 0.55); rim.position.set(0.8, 0.5, -1); cena.add(rim);
      const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
      gr.addColorStop(0, 'rgba(46,70,92,0.55)'); gr.addColorStop(0.55, 'rgba(30,48,66,0.28)'); gr.addColorStop(1, 'rgba(20,34,48,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
      const piso = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: false }));
      piso.rotation.x = -Math.PI / 2; piso.position.y = -0.7; piso.renderOrder = -11; cena.add(piso); aulaPiso = piso;
    })();
    // cenas do deck sem caixa(t): mede o que está visível no FIM de cada passo (pontos + sólidos) e interpola entre passos
    const autoCache = new Map();
    function medir(s) {
      const box = new THREE.Box3(), o = s.ctx.origem, v = new V();
      for (const k in deck.P) { const P = deck.P[k], q = P.pts.visible && P.u.uAlfa.value > 0.05 ? P.estado() : null; if (!q) continue;
        for (let i = 0; i < q.n; i += 2) { if (q.tf[i * 2] <= 0.01) continue; v.set(q.pos[i * 3] - o.x, q.pos[i * 3 + 1] - o.y, q.pos[i * 3 + 2] - o.z); box.expandByPoint(v); } }
      s.ctx.grupo.updateMatrixWorld(true);
      s.ctx.grupo.traverse((m) => { if (!m.isMesh || !m.visible || m.isSprite) return; let vis = true; for (let p = m; p; p = p.parent) if (!p.visible) vis = false;
        const op = m.material && m.material.opacity != null ? m.material.opacity : 1; if (!vis || op < 0.05 || (m.geometry && m.geometry.parameters && m.geometry.parameters.width > 2000)) return;
        const b = new THREE.Box3().setFromObject(m); b.min.sub(o); b.max.sub(o); box.union(b); });
      return box.isEmpty() ? null : [box.min.x, box.min.y, box.min.z, box.max.x, box.max.y, box.max.z];
    }
    function caixaAuto(s, t) {
      const ps = s.cena.passos; if (!ps || !ps.length) return null; let i = 0; for (let j = 0; j < ps.length; j++) if (t >= ps[j].ini) i = j;
      const get = (j) => { const key = s.el.dataset.cena + '|' + j; if (!autoCache.has(key)) { for (const k in deck.P) { deck.P[k].esconder(); deck.P[k].semCortes(); } s.cena.seek(ps[j].fim - 1); autoCache.set(key, medir(s)); } return autoCache.get(key); };
      const b = get(i); if (!b) return null; const a = i > 0 ? get(i - 1) : null;
      for (const k in deck.P) { deck.P[k].esconder(); deck.P[k].semCortes(); } s.cena.seek(t); // volta ao instante pedido
      const k = VTZ.ease.viagem(VTZ.clamp((t - ps[i].ini) / Math.min(1400, ps[i].dur)));
      const r = !a || (VTZ.fala && VTZ.fala.viagem && VTZ.fala.passo === ps[i].id) ? b : b.map((x, q) => VTZ.lerp(a[q], x, k));
      return new THREE.Box3(new V(r[0], r[1], r[2]), new V(r[3], r[4], r[5]));
    }
    function rodarCena(s, t) {
      const m = deck.mundo; for (const k in deck.P) { deck.P[k].esconder(); deck.P[k].semCortes(); }
      s.cena.seek(t); const c = m.posCam(s.cena.cam(t), s.ctx.parada);
      const bx = s.cena.caixa ? s.cena.caixa(t) : caixaAuto(s, t); if (bx) enquadrar(bx, s.ctx.origem, c);
      return c;
    }
    function seek(T) {
      T = Math.max(0, Math.min(total - 1, T));
      const cap = caps.find((c) => T < c.T0 + c.dur) || caps[caps.length - 1], tau = T - cap.T0;
      let k = cap.trechos.findIndex((t) => tau < t.fim); if (k < 0) k = cap.trechos.length - 1;
      const tr = cap.trechos[Math.max(0, tau < CARTAO ? 0 : k)], tl = Math.max(0, tau - tr.ini);
      const m = deck.mundo, rel = T;
      m.cena.fog.density = 0.0011; if (m.cam.far !== 4000) { m.cam.far = 4000; m.cam.updateProjectionMatrix(); }
      m.tempo.value = rel; for (const p in deck.P) deck.P[p].u.uRespiro.value = 1;
      slides.forEach((s, i) => { const on = i === tr.s || (tr.viagem && tl < VIAGEM && k > 0 && i === cap.trechos[k - 1].s); s.el.classList.toggle('ativo', on); if (s.ctx.grupo) { s.ctx.grupo.visible = on; VTZ.sol.alfa(s.ctx.grupo, on ? 1 : 0); } s.el.style.opacity = 1; });
      const B = slides[tr.s];
      if (VTZ.aulaZona) for (const e of VTZ.aulaZona.children) e.style.display = 'none'; // a zona da coluna é da cena ativa; ela reacende o que for seu
      VTZ.fala = { texto: tr.texto || '', u: VTZ.clamp(tl / Math.max(1, tr.falaDur)), passo: tr.P ? tr.P.id : '', viagem: !!tr.viagem, cap: cap.id };
      if (tr.viagem && tl < VIAGEM && k > 0) {
        const ta = cap.trechos[k - 1], A_ = slides[ta.s], u = tl / VIAGEM;
        const ca = rodarCena(A_, tCena(ta, ta.fim - ta.ini)); const sa = {}; for (const p in deck.P) sa[p] = deck.P[p].estado();
        const cb = rodarCena(B, tCena(tr, VIAGEM + 250)); const sb = {}; for (const p in deck.P) sb[p] = deck.P[p].estado();
        for (const p in deck.P) {
          const P = deck.P[p], qa = sa[p], qb = sb[p]; P.esconder(); P.semCortes(); P.u.uSpread.value = 0.44; P.ordem(P.ordemPadrao);
          if (qa && qb) { P.par(qa, qb, u, u, 40); P.alfa(1); } else if (qa) { P.parado(qa); P.alfa(1 - VTZ.clamp((u - 0.3) * 2)); } else if (qb) { P.parado(qb); P.alfa(VTZ.clamp((u - 0.15) * 2)); }
        }
        VTZ.sol.alfa(A_.ctx.grupo, 1 - VTZ.clamp((u - 0.35) * 2.5)); VTZ.sol.alfa(B.ctx.grupo, VTZ.clamp((u - 0.25) * 2.5));
        m.porCam(m.interpCam(ca, cb, VTZ.ease.viagem(VTZ.clamp((u * VIAGEM - 150) / (VIAGEM - 400))), A_.ctx.parada !== B.ctx.parada), 0);
        A_.el.style.opacity = 1 - VTZ.clamp(u * 3); m.uRota.uAlfa.value = 0.06 + 0.5 * Math.sin(Math.PI * u);
        B.el.style.opacity = VTZ.clamp((u - 0.6) / 0.4).toFixed(3); // rótulos/2D da cena nova só quando a câmera chega (no voo, ficavam sobre a cena velha)
      } else {
        const c = rodarCena(B, tCena(tr, tl)); m.uRota.uAlfa.value = 0.06;
        m.porCam(c, 3 * Math.sin((2 * Math.PI * rel) / 47000) + 1.2 * Math.sin((2 * Math.PI * rel) / 9000)); // deriva: nunca parado > 4 s
      }
      // âncoras da cena ativa
      B.el.querySelectorAll('.a2d').forEach((e) => { e.style.transform = `translate(${(4 * Math.sin(rel / 2300)).toFixed(2)}px, ${(3 * Math.cos(rel / 2900)).toFixed(2)}px)`; }); // o palco 2D respira (nunca parado > 4 s)
      m.cam.updateMatrixWorld(); // projeta com a câmera DESTE quadro (sem isso as âncoras usam a do quadro anterior)
      const tB = tCena(tr, tl); B.tl.seek(tB); const an = B.cena.ancoras ? B.cena.ancoras(tB) : {};
      const ancs = []; B.el.querySelectorAll('[data-ancora]').forEach((e) => { const v = an[e.dataset.ancora]; if (!v) return; const p = m.projetar(v); e.style.left = p.x.toFixed(1) + 'px'; e.style.top = p.y.toFixed(1) + 'px';
        if (e.style.visibility !== 'hidden' && +(e.style.opacity || 1) > 0.05) ancs.push(e); });
      semColisao(ancs);
      if (aulaPiso) { const a = m.camAtual.alvo, r = Math.max(260, m.camAtual.dist * 1.1); aulaPiso.position.x = a.x; aulaPiso.position.z = a.z; aulaPiso.scale.set(r, r, 1); }
      // cartão do capítulo, rótulos e e-daí
      const fc = tau < CARTAO ? 1 - VTZ.clamp((tau - CARTAO + 300) / 300) : 0; // fundo sai nos últimos 300 ms, depois do texto
      const eti = A.rotulo ? A.rotulo + ' · ' + cap.id.split('.')[1] + ' de ' + (A.n_caps || caps.length) : 'Aula ' + A.aula + ' · ' + cap.id; // rotulo: vídeo-resumo (aula5.json)
      elC.style.opacity = fc.toFixed(3); elC.querySelector('small').textContent = eti; elC.querySelector('b').textContent = cap.titulo;
      const ft = tau < CARTAO ? (1 - VTZ.clamp((tau - CARTAO + 520) / 220)).toFixed(3) : 0; elC.querySelector('small').style.opacity = ft; elC.querySelector('b').style.opacity = ft; // o texto do cartão sai antes do fundo: nunca texto sobre a cena
      elT.querySelector('small').textContent = eti; elT.querySelector('b').textContent = cap.titulo; elT.style.opacity = (1 - fc).toFixed(3);
      const chave = tau >= CARTAO && tr.direcao === 'LENTO' && tr.tipo !== 'edai' && tr.tipo !== 'ponte' ? tr.entende || '' : '';
      VTZ.txt(elK, chave); elK.style.opacity = chave ? (VTZ.ease.chegada(VTZ.clamp((tl - 400) / 600)) * (1 - VTZ.clamp((tl - (tr.fim - tr.ini) + 500) / 400))).toFixed(3) : 0;
      let ini = k; while (ini > 0 && cap.trechos[ini - 1].cena === tr.cena) ini--;
      const vis = []; if (tau >= CARTAO) for (let j = ini; j <= k; j++) cap.trechos[j].rotEls.forEach((e) => vis.push([e, cap.trechos[j]]));
      rotEls.forEach((e) => { e.style.display = 'none'; });
      vis.slice(-3).forEach(([e, t], j, arr) => {
        const dt = tau - t.ini - 200, a = VTZ.ease.chegada(VTZ.clamp(dt / 700));
        e.style.display = 'block'; e.style.opacity = (a * (j < arr.length - 1 ? 0.45 : 1)).toFixed(3);
        e.style.transform = `translateY(${((1 - a) * 18).toFixed(1)}px)`;
      });
      const ed = tr.tipo === 'edai' ? VTZ.clamp(tl / 500) * (1 - VTZ.clamp((tl - 5000) / 400)) : tr.tipo === 'ponte' ? VTZ.clamp(tl / 500) : 0;
      elE.style.opacity = ed.toFixed(3); elE.querySelector('b').textContent = tr.tipo === 'ponte' ? (cap.proximo || '') : cap.cartao_e_dai;
      elE.querySelector('small').textContent = tr.tipo === 'ponte' ? 'a seguir' : 'e daí?';
    }
    const aula = { caps, total, seek, CARTAO, deck };
    VTZ.aula = aula;
    VTZ.seek = (T) => { seek(T); deck.render(); };
    return aula;
  };
})();
