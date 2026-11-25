/* formula.js · Aula 3 (3.2, 3.3). O espectador entende: "agir se paga quando o ganho esperado empata com o custo (break-even);
   no desafio o custo é uma moeda e o erro caro é deixar passar; no cupom o custo pesa e o erro caro é o alarme falso".
   Mapeamento: balança = a conta do ganho; prato da esquerda = custo (coral), da direita = ganho (verde); altura da pilha = R$
   (1 u = R$ 0,50); inclinação = qual lado pesa mais; mostrador = o risco (ou a precisão) que equilibra os pratos ·
   régua curta = score, vidro Sol = corte do cupom, pinos = clientes C1 e C2 · pessoinhas = 100 saídas; as que passam pela fresta
   = as que o modelo deixa escapar (1 − recall); pilha de moedas = perda por falso negativo (1 moeda = R$ 5 mil). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.formula = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, I = ctx.P.icones, E = VTZ.EST, C = VTZ.COR;
    const P_ = (id, dur) => ({ id, dur });
    const passos = [P_('balanca_cob.1', 2600), P_('balanca_cob.2', 1800), P_('balanca_cob.3', 1600), P_('balanca_cob.4', 1800), P_('balanca_cob.5', 1600),
      P_('balanca_cupom.1', 1800), P_('balanca_cupom.2', 1800), P_('balanca_cupom.3', 1600), P_('balanca_cupom.4', 1800), P_('balanca_cupom.5', 2200),
      P_('c1_c2.1', 1600), P_('c1_c2.2', 1600), P_('perda_fn.1', 2600), P_('perda_fn.2', 2400), P_('perda_fn.3', 1800), P_('perda_fn.4', 1800), P_('perda_fn.5', 2000)];
    if (VTZ.f32) VTZ.f32.passos.forEach(([id, dur]) => passos.push(P_(id, dur))); // cap. 3.2 (v_formula32.js)
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const n = (k, d) => VTZ.num(k, d);
    const pstar = VTZ.num('threshold.cobertura.p_star_P1', 0.017), fp = VTZ.num('threshold.cobertura.custo_falso_positivo_brl', 0.51), fn = VTZ.num('threshold.cobertura.custo_falso_negativo_P1_brl', 30.7);
    const cup = VTZ.num('threshold.cupom.custo_cupom_brl', 35.91), r = VTZ.num('threshold.cupom.resgate_r', 0.16), fpc = VTZ.num('threshold.cupom.custo_falso_positivo_brl', 5.9);
    const extra = VTZ.num('threshold.cupom.ganho_extra_acerto_brl', 19.4), pbe = VTZ.num('threshold.cupom.precisao_break_even', 0.3), tst = VTZ.num('threshold.cupom.t_operacional', 0.3);
    const rec = VTZ.num('threshold.tabela_cortes.1.recall', 0.31), bruta = VTZ.num('threshold.tabela_cortes.1.perda_fn_bruta_brl', 228000), liq = VTZ.num('threshold.tabela_cortes.1.perda_fn_liquida_brl', 34000);
    const c1 = ctx.dados.series.clientes[0] || { score: 0.44 }, c2 = ctx.dados.series.clientes[1] || { score: 0.27 };
    const H = 0.5, mat = (cor, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(0.14), roughness: 0.42, transparent: op != null, opacity: op == null ? 1 : op });
    // ---- balança: poste, travessão, dois pratos pendurados e uma pilha (cilindro) em cada prato
    function balanca(x) {
      const b = new T.Group(); b.position.x = x; g.add(b);
      b.add(S.sombra(16));
      const poste = new T.Mesh(new T.CylinderGeometry(1.4, 2.4, 46, 16), mat(C.texto)); poste.position.y = 23; b.add(poste);
      const trav = new T.Mesh(new T.BoxGeometry(84, 1.6, 2.4), mat(C.texto)); trav.position.y = 46; b.add(trav);
      const lados = [-1, 1].map((s) => {
        const pr = new T.Group(); b.add(pr);
        const prato = new T.Mesh(new T.CylinderGeometry(13, 11, 1.4, 32), mat(0xa9b8c4)); pr.add(prato);
        const fio = new T.Mesh(new T.CylinderGeometry(0.25, 0.25, 18, 6), mat(C.sec)); fio.position.y = 9; pr.add(fio);
        const geo = new T.CylinderGeometry(7, 7, 1, 32); geo.translate(0, 0.5, 0);
        const pilha = new T.Mesh(geo, mat(s < 0 ? C.pulso : C.vital)); pilha.position.y = 0.7; pr.add(pilha);
        const fant = new T.Mesh(geo, mat(C.sec, 0.35)); fant.position.set(s * 17, 0.7, 0); fant.visible = false; pr.add(fant);
        const sb = S.sombra(14); b.add(sb);
        return { pr, pilha, fant, s, sb };
      });
      return { b, trav, lados,
        por(L, R, ang) { // alturas em R$ e ângulo
          ang += 0.025 * Math.sin((2 * Math.PI * ctx.mundo.tempo.value) / 3200 + x); // a balança nunca para: oscila em torno do equilíbrio
          trav.rotation.z = ang;
          lados.forEach((l) => { const ex = 42 * l.s, y = 46 + Math.sin(ang) * ex; l.pr.position.set(Math.cos(ang) * ex, y - 18, 0); l.sb.position.x = l.pr.position.x;
            const v = l.s < 0 ? L : R; l.pilha.scale.y = Math.max(0.01, v / H); l.pilha.visible = v > 0.005; });
        } };
    }
    // ângulo do travessão (rotation.z > 0 levanta o prato da DIREITA): o lado mais pesado desce → sinal negativo quando R > L
    const inclina = (L, R) => -(VTZ.clamp((R - L) / Math.max(1, Math.max(L, R)) * 0.5 + 0.5) * 0.7 - 0.35);
    const B1 = balanca(-110), B2 = balanca(110);
    // ---- régua curta (c1_c2) e portão com fresta (perda_fn)
    const XR = (s) => -80 + s * 280, ZR = 120;
    const barra = new T.Mesh(new T.BoxGeometry(200, 1.2, 3), mat(C.borda)); barra.position.set(XR(0.36), 0.6, ZR); g.add(barra);
    const vSol = S.vidro(18, 30, C.sol); vSol.position.set(XR(tst), 0, ZR); g.add(vSol);
    const pinos = [c1, c2].map((c, j) => { const p = S.pino(j ? C.pulso : C.coral); p.position.set(XR(c.score), 1, ZR); g.add(p); return p; });
    const portao = new T.Group(); portao.position.set(0, 0, -150); g.add(portao);
    const muroA = new T.Mesh(new T.BoxGeometry(5, 26, 30), mat(C.sec)), muroB = muroA.clone(); portao.add(muroA, muroB);
    const sbM = S.sombra(16); sbM.position.set(106, 0, -150); g.add(sbM);
    const moedas = S.tijolos(60, 7, 1.4, 7, C.dinheiro); moedas.position.set(106, 0, -150); g.add(moedas);
    const m4 = new T.Matrix4(); for (let k = 0; k < 60; k++) { m4.makeTranslation((k % 3) * 8 - 8, Math.floor(k / 9) * 1.5 + 0.7, (Math.floor(k / 3) % 3) * 8 - 8); moedas.setMatrixAt(k, m4); }
    moedas.instanceMatrix.needsUpdate = true;
    // 100 pessoinhas (saídas) que atravessam o portão: as de trás da fila passam pela fresta
    const qA = VTZ.Q(I.n), qB = VTZ.Q(I.n), qC = VTZ.Q(I.n), ordem = new Float32Array(I.n);
    for (let i = 0; i < I.n; i++) { qA.t(i, 0, 2); qB.t(i, 0, 2); qC.t(i, 0, 2); }
    for (let k = 0; k < 100; k++) {
      const col = k % 10, lin = Math.floor(k / 10), x = -112 + col * 7.4, z = -150 - 25 + lin * 5.6;
      qA.p(k, x, 0, z).c(k, E.saiu.c).t(k, 6.5, 2);
      const escapa = k >= Math.round(100 * rec);
      qB.p(k, escapa ? 14 + col * 7.4 : x + 30, 0, z).c(k, escapa ? E.saiu.c : E.desafio.c).t(k, 6.5, 2);
      qC.p(k, x + 30, 0, z).c(k, E.desafio.c).t(k, 6.5, 2);
      ordem[k] = col / 10 * 0.8;
    }
    VTZ.noMundo(ctx, qA, qB, qC);
    // ---- textos presos à cena (DOM próprio da cena; função pura de t)
    const mk = (cls) => { const e = document.createElement('div'); e.className = cls; ctx.el.appendChild(e); return e; };
    // só 2 rótulos presos ao 3D por passo (os pratos, ou os dois pinos); o resto da fala vai para a coluna de texto (rótulos do roteiro)
    const L = { b1e: mk('placa coral'), b1d: mk('placa verde'), b2e: mk('placa coral'), b2d: mk('placa verde'), c1: mk('placa verde'), c2: mk('placa coral'), f: mk('formula-cin') };
    L.f.innerHTML = '<i data-t="perda">perda</i> = <i data-t="N">N</i> × <i data-t="churn">churn</i> × <i data-t="rec">(1 − recall)</i> × <i data-t="ltv">LTV</i>';
    const termos = { perda: /perda/gi, N: /pessoas|número de/gi, churn: /churn/gi, rec: /recall|escapar/gi, ltv: /LTV|L T V/g }, spans = {};
    L.f.querySelectorAll('i').forEach((e) => (spans[e.dataset.t] = e));
    let falaTxt = null, marcas = [];
    function destacar() { // o termo que está sendo falado: última menção já dita (posição na fala ≈ fração do tempo da fala)
      const F = VTZ.fala || { texto: '', u: 0 };
      if (F.texto !== falaTxt) { falaTxt = F.texto; marcas = []; for (const k in termos) { termos[k].lastIndex = 0; let m; while ((m = termos[k].exec(falaTxt))) marcas.push([m.index, k]); } marcas.sort((a, b) => a[0] - b[0]); }
      const c = F.u * falaTxt.length + 2; let on = null; for (const [i, k] of marcas) if (i <= c && c - i < 60) on = k;
      for (const k in spans) spans[k].classList.toggle('on', k === on);
    }
    const vis = (e, on, txt) => { e.style.opacity = on; e.style.visibility = on > 0.01 ? 'inherit' : 'hidden'; if (txt != null) VTZ.txt(e, txt); };
    const R$ = (v, d) => 'R$ ' + VTZ.fmtNum(v, { dec: d == null ? 2 : d });
    const pc = (v, d) => VTZ.fmtNum(v * 100, { dec: d == null ? 1 : d }) + '%';
    const cams = {
      b1: { alvo: [-110, 34, 0], elev: 12, azim: -10, dist: 210, fov: 32, jx: 0.42, jy: 0.5 },
      b2: { alvo: [110, 40, 0], elev: 12, azim: -10, dist: 250, fov: 32, jx: 0.42, jy: 0.5 },
      reg: { alvo: [XR(0.36), 10, ZR], elev: 22, azim: -6, dist: 230, fov: 32, jx: 0.42, jy: 0.55 },
      fn: { alvo: [-20, 6, -150], elev: 34, azim: -8, dist: 230, fov: 32, jx: 0.42, jy: 0.58 },
    };
    passos[0].cam = cams.b1; passos[5].cam = cams.b2; passos[10].cam = cams.reg; passos[12].cam = cams.fn;
    const i32 = passos.findIndex((p) => p.id === 'termos.1');
    const fase = (t) => (i32 >= 0 && t >= passos[i32].ini ? 0 : t < passos[5].ini ? 1 : t < passos[10].ini ? 2 : t < passos[12].ini ? 3 : 4);
    return {
      id: 'formula', prova: 'Uma fórmula decide; o corte sai do break-even e o erro tem preço.', passos, ordem: { icones: ordem },
      cam: (t) => (fase(t) === 0 ? VTZ.f32.cam(t, passos) : VTZ.camMix([cams.b1], t, passos)),
      seek(t) {
        const f = fase(t);
        // balança 1: custo × ganho → falso positivo × falso negativo
        const a1 = u(t, 'balanca_cob.1', 'linear'), a2 = u(t, 'balanca_cob.2'), a3 = u(t, 'balanca_cob.3', 'chegada'), a4 = u(t, 'balanca_cob.4', 'chegada'), a5 = u(t, 'balanca_cob.5');
        const p = VTZ.lerp(0, pstar, VTZ.ease.viagem(VTZ.clamp(a1 * 1.2))) ;
        let L1 = fp * VTZ.clamp(a1 * 4), R1 = p / pstar * fp;
        if (a3 > 0) { L1 = fp * a3 + fp * (1 - a3) * 0; R1 = (1 - VTZ.clamp(a3 * 2)) * fp; L1 = fp; }
        if (a4 > 0) R1 = fn * a4;
        B1.por(L1, R1, a3 > 0 ? inclina(L1, R1) * (a4 > 0 ? 1 : 0.2) * (0.4 + 0.6 * a5) : inclina(L1, R1));
        S.alfa(B1.b, f === 1 ? VTZ.clamp(a1 * 5) : f === 2 ? 1 - VTZ.clamp(u(t, 'balanca_cupom.1', 'linear') * 3) : 0);
        const fpn = a3 > 0;
        vis(L.b1e, f === 1 ? 1 : 0, fpn ? 'falso positivo · ' + R$(fp) : 'custo · ' + R$(fp));
        vis(L.b1d, f === 1 ? VTZ.clamp(a1 * 3) : 0, fpn ? 'falso negativo · ' + (a4 > 0 ? R$(fn) : '—') : 'p × u × V · ' + R$(R1));
        // balança 2: o cupom
        const b1 = u(t, 'balanca_cupom.1', 'chegada'), b2 = u(t, 'balanca_cupom.2'), b3 = u(t, 'balanca_cupom.3'), b4 = u(t, 'balanca_cupom.4'), b5 = u(t, 'balanca_cupom.5');
        const L2 = cup * b1 * (1 - (1 - r) * b2), cheio = extra / (1 - 0.6 * (1 - b4)), prec = VTZ.lerp(1, pbe, b5);
        const R2 = b4 > 0 ? (b5 > 0 ? extra * prec : extra / (1 + 1.2 * (1 - b4))) : 0;
        B2.por(L2, R2, b5 > 0 ? inclina(L2, R2) * (1 - b5) : inclina(L2, R2) * VTZ.clamp(b1 * 2));
        B2.lados[0].fant.visible = b3 > 0; B2.lados[0].fant.scale.y = Math.max(0.01, fp / H);
        S.alfa(B2.b, f === 2 ? VTZ.clamp(b1 * 5) : 0);
        void cheio;
        vis(L.b2e, f === 2 ? 1 : 0, b3 > 0 ? 'alarme falso · ' + R$(fpc) + ' (' + VTZ.fmtNum(fpc / fp, { dec: 0 }) + '× o do desafio)' : b2 > 0 ? 'resgate ' + pc(r, 0) + ' → ' + R$(L2) : 'cupom · ' + R$(L2));
        vis(L.b2d, f === 2 && b4 > 0 ? 1 : 0, b5 > 0 ? 'precisão × ' + R$(extra) + ' = ' + R$(R2) : 'ganho extra do acerto · ' + R$(extra));
        // régua curta: C1 e C2
        const k1 = u(t, 'c1_c2.1', 'chegada'), k2 = u(t, 'c1_c2.2', 'chegada');
        S.alfa(barra, f === 3 ? 1 : 0); S.alfa(vSol, f === 3 || f === 4 ? 1 : 0);
        S.alfa(pinos[0], f === 3 ? k1 : 0); S.alfa(pinos[1], f === 3 ? k2 : 0);
        pinos[0].position.y = 1 + (1 - k1) * 40; pinos[1].position.y = 1 + (1 - k2) * 40;
        vis(L.c1, f === 3 ? k1 : 0, 'C1 · score ' + VTZ.fmtNum(c1.score, { dec: 2 }));
        vis(L.c2, f === 3 ? k2 : 0, 'C2 · score ' + VTZ.fmtNum(c2.score, { dec: 2 }));
        // perda por falso negativo: a fila passa pelo portão; a fresta = 1 − recall
        const e1 = u(t, 'perda_fn.1'), e2 = u(t, 'perda_fn.2'), e3 = u(t, 'perda_fn.3'), e4 = u(t, 'perda_fn.4'), e5 = u(t, 'perda_fn.5', 'linear');
        I.ordem(ordem); I.u.uSpread.value = 0.4; I.u.uRespiro.value = 0;
        if (f === 4) {
          I.alfa(1);
          if (e4 > 0) I.par(qB, qC, e4, e4, 0); else if (e2 > 0) I.par(qA, qB, e2, e2, 0); else I.par(qA, qA, 1, VTZ.clamp(e1 * 2), 0);
        } else I.esconder();
        const fresta = f === 4 ? (e4 > 0 ? (1 - e4) : e2) * 24 : 0;
        muroA.position.set(0, 13, -15 - fresta / 2 - 2); muroB.position.set(0, 13, 15 + fresta / 2 + 2);
        S.alfa(portao, f === 4 ? 1 : 0);
        const nM = Math.round((e3 > 0 ? VTZ.lerp(bruta, liq, e3) : bruta * e2) / 5000 * (1 - e4));
        moedas.count = f === 4 ? Math.min(60, Math.max(0, nM)) : 0; moedas.visible = moedas.count > 0;
        vSol.position.x = XR(f === 4 && e5 > 0 ? VTZ.lerp(tst, 0.55, Math.sin(e5 * Math.PI) * 0.6) : tst); if (f === 4) vSol.position.z = ZR - 100 * 0 ; S.alfa(vSol, f === 3 || (f === 4 && e5 > 0) ? 1 : 0);
        vis(L.f, f === 4 ? VTZ.clamp(e1 * 3) : 0); if (f === 4) destacar();
        S.alfa(sbM, moedas.visible ? 1 : 0);
        if (f === 0 && VTZ.f32) VTZ.f32.seek(t, ctx, passos, u);
      },
      caixa(t) {
        if (fase(t) === 0) return VTZ.f32.caixa(t, passos);
        const f = fase(t), bx = (ff) => {
          if (ff === 1 || ff === 2) { const B = ff === 1 ? B1 : B2, x = B.b.position.x; let top = 54;
            B.lados.forEach((l) => (top = Math.max(top, l.pr.position.y + (l.pilha.visible ? l.pilha.scale.y : 0) + 8)));
            return [x - 58, 0, -14, x + 58, top, 14]; }
          if (ff === 3) return [XR(0.12), 0, ZR - 12, XR(0.56), 40, ZR + 12];
          return [-118, 0, -180, VTZ.lerp(6, 120, VTZ.clamp(u(t, 'perda_fn.2') * 2)), 30, -120];
        };
        let a = bx(f); const ini = [0, 0, passos[5].ini, passos[10].ini, passos[12].ini][f];
        if (f > 1 && !(VTZ.fala && VTZ.fala.viagem)) { const k = VTZ.ease.viagem(VTZ.clamp((t - ini) / (passos[[0, 0, 5, 10, 12][f]].dur * 0.6))); if (k < 1) { const b = bx(f - 1); a = a.map((v, i) => VTZ.lerp(b[i], v, k)); } }
        return new T.Box3(new T.Vector3(a[0], a[1], a[2]), new T.Vector3(a[3], a[4], a[5]));
      },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        const pp = (B, i) => { const l = B.lados[i]; return w(B.b.position.x + l.pr.position.x, l.pr.position.y + Math.max(2, l.pilha.visible ? l.pilha.scale.y : 0) + 5, 0); };
        const a = { b1e: pp(B1, 0), b1d: pp(B1, 1), b2e: pp(B2, 0), b2d: pp(B2, 1), c1: w(XR(c1.score), 34, ZR), c2: w(XR(c2.score), 34, ZR) };
        return a;
      },
      dom() {
        for (const k in L) if (k !== 'f') L[k].setAttribute('data-ancora', k);
      },
    };
  };
})();
