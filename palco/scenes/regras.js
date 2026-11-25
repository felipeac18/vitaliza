/* regras.js · Aula 0 (0.5). O espectador entende: "há um orçamento mensal de CRM, e a IA sai dele; cada canal tem custo e teto (o
   push e o e-mail chegam a todos; WhatsApp e ligação são estreitos); cada oferta tem preço; e só conta a receita de quem ficou POR
   CAUSA do contato".
   Mapeamento: cofre = orçamento de CRM do mês; pilha Sol = o dinheiro (altura = orçamento); chip tinta = a IA, sobre o mesmo dinheiro
   · duto = canal; seção do duto = quantas pessoas ele alcança no mês (área ∝ capacidade: todos / teto do WhatsApp / teto do CS, pelas
   chaves); válvula = 1 push por semana; bolinhas = mensagens passando · pessoinha cinza no duto fino = quem não precisava; coral do
   lado de fora = quem precisava e ficou sem · etiqueta de papel = oferta e custo (chaves) · moeda Sol = oferta dada; balde = custo sem
   retorno; cinza firme = ficaria de qualquer jeito; coral que sai = sairia de qualquer jeito; verde = ficou por causa do contato. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.regras = function (ctx) {
    const S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, rgb = VTZ.rgb, cl = VTZ.clamp, lerp = VTZ.lerp, V = VTZ.ease.viagem, ch = VTZ.ease.chegada, I = ctx.P.icones;
    const L = [['cofre', 2], ['canais', 4], ['ofertas', 2], ['incremental', 3]], lst = []; L.forEach(([p, m]) => { for (let k = 1; k <= m; k++) lst.push([p + '.' + k, VTZ.durFala('regras', p, k, '0.5', 5000)]); });
    const passos = VTZ.mkPassos(lst), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim, ja = (t, id) => t >= pp[id].ini;
    const N = { orc: VTZ.num('premissas.orcamento_crm_mes.valor', 40000), base: VTZ.num('base.ativos_30_09', 14753), tW: VTZ.num('premissas.teto_whatsapp_mes.valor', 1500), tC: VTZ.num('premissas.teto_cs_mes.valor', 300),
      cm: VTZ.num('premissas.custo_cupom_mensal.valor', 35.91), ca: VTZ.num('premissas.custo_cupom_anual.valor', 25), pausa: VTZ.num('ext.enun.pausa_dias', 60) };
    const brl = (v) => 'R$ ' + VTZ.fmtNum(v, { dec: 2 }), FT = (w, px) => w + ' ' + px + 'px Archivo, sans-serif';
    const tx = (x, s, X, Y, px, c, w, al) => { x.font = FT(w || 800, px); x.fillStyle = c; x.textAlign = al || 'left'; x.fillText(s, X, Y); };
    const rr = (x, a, b, w, h, r, c) => { x.fillStyle = c; x.beginPath(); x.roundRect(a, b, w, h, r); x.fill(); };
    const mat = (cor, e, op) => new T.MeshStandardMaterial({ color: cor, emissive: new T.Color(cor).multiplyScalar(e == null ? 0.14 : e), roughness: 0.4, metalness: 0.15, transparent: true, opacity: op == null ? 1 : op });
    const vis = (o, a) => { o.visible = a > 0.01; S.alfa(o, cl(a)); };
    // ---- cofre com a pilha do orçamento (1 u = R$ 800) e o chip da IA em cima
    const cofre = new T.Group(); g.add(cofre); cofre.position.set(-120, 0, 0); const CW = 56, CH = 64, CD = 44;
    const parede = (w, h, d, x, y, z) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat(0x2b3d50, 0.06)); m.position.set(x, y, z); cofre.add(m); return m; };
    parede(CW, 3, CD, 0, 1.5, 0); parede(CW, 3, CD, 0, CH - 1.5, 0); parede(3, CH, CD, -CW / 2 + 1.5, CH / 2, 0); parede(3, CH, CD, CW / 2 - 1.5, CH / 2, 0); parede(CW, CH, 3, 0, CH / 2, -CD / 2 + 1.5);
    const porta = new T.Group(); porta.position.set(-CW / 2, 0, CD / 2); cofre.add(porta); const pm = new T.Mesh(new T.BoxGeometry(CW, CH, 3), mat(0x3a5068, 0.08)); pm.position.set(CW / 2, CH / 2, 1.5); porta.add(pm);
    const roda = new T.Mesh(new T.TorusGeometry(8, 1.4, 10, 32), mat(0xa9b8c4, 0.2)); roda.position.set(CW / 2, CH / 2, 3.6); porta.add(roda); cofre.add(S.sombra(44));
    const hO = N.orc / 1000, pilha = S.pilar(40, 30, C.sol); pilha.position.set(0, 3, 0); cofre.add(pilha);
    const chip = new T.Group(); cofre.add(chip); const cb = new T.Mesh(new T.BoxGeometry(20, 4, 20), mat(0x0d1b2a, 0.05)); chip.add(cb); for (let k = 0; k < 5; k++) [-1, 1].forEach((sg) => { const p = new T.Mesh(new T.BoxGeometry(1.8, 1.4, 5), mat(0xa9b8c4, 0.2)); p.position.set(-7.2 + k * 3.6, 0, sg * 12); chip.add(p); });
    const sIA = AV.sprite('IA', '#EEF3F1', 10); sIA.position.set(0, 5, 0); chip.add(sIA);
    // ---- 4 dutos saindo do cofre: seção ∝ capacidade (todos, todos, teto WA, teto CS)
    const RM = 15, CAP = [1, 1, N.tW / N.base, N.tC / N.base], ZD = [-56, -14, 22, 46], X0 = -92, X1 = 70, LEN = X1 - X0;
    const dutos = CAP.map((c, j) => { const r = Math.max(1.2, RM * Math.sqrt(c)), m = new T.Mesh(new T.CylinderGeometry(r, r, LEN, 32, 1, true), new T.MeshStandardMaterial({ color: 0x8fb6d2, transparent: true, opacity: 0.42, side: T.DoubleSide, depthWrite: false, roughness: 0.2 }));
      m.rotation.z = Math.PI / 2; m.position.set((X0 + X1) / 2, r + 1, ZD[j]); g.add(m); const aro = new T.Mesh(new T.TorusGeometry(r, Math.max(0.4, r * 0.08), 8, 32), mat(0xa9b8c4, 0.2)); aro.rotation.y = Math.PI / 2; aro.position.set(X1, r + 1, ZD[j]); g.add(aro);
      const bol = [...Array(7).keys()].map(() => { const b = new T.Mesh(new T.SphereGeometry(Math.min(2.6, r * 0.55), 12, 8), mat(j === 3 ? C.texto : C.texto, 0.5)); g.add(b); return b; }); return { m, aro, r, bol }; });
    const valv = new T.Mesh(new T.TorusGeometry(RM + 2.5, 1.4, 8, 6), mat(C.sol, 0.25)); valv.rotation.y = Math.PI / 2; valv.position.set(-10, RM + 1, ZD[0]); g.add(valv);
    const nomes = AV.tela(70, 120, 6, (x, W, H) => ['push', 'e-mail', 'WhatsApp', 'ligação'].forEach((s, j) => tx(x, s, 20, (ZD[j] + 60) * 6 + 22, 66, '#EEF3F1', 800, 'left'))); nomes.rotation.x = -Math.PI / 2; nomes.position.set(X1 + 52, 0.3, 0); g.add(nomes); nomes.pinta('1');
    // ---- etiquetas de oferta (papel), caem na mesa à frente
    const etq = (a, b, c) => { const m = AV.tela(60, 32, 10, (x, W, H) => { rr(x, 0, 0, W, H, 16, '#F5F8F6'); x.fillStyle = '#0D1B2A'; x.fillRect(26, 22, W - 52, 5); tx(x, a, 26, 110, 60, '#4A5A68', 700); x.font = FT(800, 108); const px2 = Math.min(108, Math.floor(108 * (W - 52) / x.measureText(b).width)); tx(x, b, 26, 250, px2, '#0D1B2A', 800); void c; }); m.pinta('1'); m.rotation.x = -Math.PI / 2 + 0.75; g.add(m); return m; };
    const ofertas = [etq('MENSAL · 3 MESES', brl(N.cm)), etq('ANUAL · 1 MÊS', brl(N.ca)), etq('PAUSA', VTZ.fmtNum(N.pausa, { dec: 0 }) + ' dias'), etq('PLANO DE TREINO', 'sem custo')];
    const XO = [-99, -33, 33, 99];
    // ---- incremental: 3 pessoas, 3 moedas, 1 balde
    const moedas = [0, 1, 2].map(() => { const m = new T.Mesh(new T.CylinderGeometry(4, 4, 1.2, 28), mat(C.sol, 0.25)); g.add(m); return m; });
    const balde = new T.Mesh(new T.CylinderGeometry(11, 8, 14, 32, 1, true), new T.MeshStandardMaterial({ color: 0x5c7183, side: T.DoubleSide, transparent: true, roughness: 0.6 })); balde.position.set(30, 7, 118); g.add(balde); const sbB = S.sombra(12); sbB.position.set(30, 0.05, 118); g.add(sbB);
    const rotB = AV.tela(110, 14, 6, (x, W, H) => tx(x, 'custo sem retorno', W / 2, 62, 56, '#FF7563', 800, 'center')); rotB.rotation.x = -Math.PI / 2; rotB.position.set(30, 0.3, 138); g.add(rotB); rotB.pinta('1');
    const pessoas = [-40, 30, 100], qI0 = AV.sumir(VTZ.Q(I.n), 0, I.n), qI1 = AV.sumir(VTZ.Q(I.n), 0, I.n), qC0 = AV.sumir(VTZ.Q(I.n), 0, I.n), qC1 = AV.sumir(VTZ.Q(I.n), 0, I.n);
    pessoas.forEach((x, k) => { qI0.p(k, x, 0, 90).c(k, rgb(k === 1 ? C.pulso : C.neutro)).t(k, 18, 2); qI1.p(k, k === 1 ? x + 60 : x, 0, k === 1 ? 150 : 90).c(k, rgb(k === 2 ? C.vital : k === 1 ? C.pulso : C.neutro)).t(k, 18, 2); });
    qC0.p(0, X1 + 30, 0, ZD[3] + 6).c(0, rgb(C.neutro)).t(0, 14, 2); qC0.p(1, X1 + 30, 0, ZD[3] + 20).c(1, rgb(C.pulso)).t(1, 14, 2); qC1.p(0, X1 + 4, 0, ZD[3]).c(0, rgb(C.neutro)).t(0, 14, 2); qC1.p(1, X1 + 34, 0, ZD[3] + 22).c(1, rgb(C.pulso)).t(1, 14, 2);
    VTZ.noMundo(ctx, qI0, qI1, qC0, qC1);
    const estante = new T.Group(); g.add(estante); estante.position.set(0, 0, -150); [0, 1, 2].forEach((k) => { const m = new T.Mesh(new T.BoxGeometry(240, 3, 30), mat(0x1a2836, 0.04)); m.position.y = 10 + k * 28; estante.add(m); }); [-120, 120].forEach((x) => { const m = new T.Mesh(new T.BoxGeometry(4, 84, 30), mat(0x1a2836, 0.04)); m.position.set(x, 42, 0); estante.add(m); });
    // ---- câmera e caixas
    const c0 = { alvo: [0, 0, 0], elev: 26, azim: -4, dist: 400, fov: 30 }, set = (id, bx, cam) => { pp[id].bx = bx; pp[id].cam = cam || c0; };
    set('cofre.1', [-160, 0, -26, -80, 66, 40], { ...c0, elev: 14, azim: -14 }); set('cofre.2', [-160, 0, -26, -80, 70, 40], { ...c0, elev: 30, azim: -14 });
    ['canais.1', 'canais.2', 'canais.3'].forEach((id) => set(id, [-150, 0, -74, 130, 30, 64], { ...c0, elev: 54 })); set('canais.4', [0, 0, 10, 110, 30, 76], { ...c0, elev: 36 });
    set('ofertas.1', [-130, 0, 62, 130, 26, 82], { ...c0, elev: 26 }); set('ofertas.2', [-130, 0, 62, 130, 26, 82], { ...c0, elev: 26 });
    set('incremental.1', [-60, 0, 76, 120, 30, 152], { ...c0, elev: 30 }); set('incremental.2', [-160, 0, -60, 150, 60, 150], { ...c0, elev: 34 }); set('incremental.3', [-160, 0, -170, 150, 80, 60], { ...c0, elev: 30 });
    return {
      id: 'regras', prova: 'Toda ação tem custo e teto; só conta o incremental.', passos, cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({}),
      seek(t) {
        const tp = ctx.mundo.tempo.value / 1000;
        // cofre: abre, a pilha sobe; o chip pousa sobre o mesmo dinheiro
        const ab = ch(cl(u(t, 'cofre.1', 'linear') * 2)); porta.rotation.y = -1.9 * ab; S.altura(pilha, hO * ch(cl(u(t, 'cofre.1', 'linear') * 2 - 0.6))); vis(cofre, 1);
        const kc = ja(t, 'cofre.2') ? ch(cl(u(t, 'cofre.2', 'linear') * 2)) : 0; chip.position.set(0, 3 + hO + 1.5 + (1 - kc) * 30, 0); chip.rotation.y = 0.3 * Math.sin(tp); vis(chip, kc);
        // dutos: aparecem (push largo com válvula; e-mail largo; WA e CS finos); bolinhas passam
        const kd = [ch(cl(u(t, 'canais.1', 'linear') * 3)), ch(cl(u(t, 'canais.2', 'linear') * 3)), ch(cl(u(t, 'canais.3', 'linear') * 3)), ch(cl(u(t, 'canais.3', 'linear') * 3 - 0.8))];
        const fim = ja(t, 'incremental.1') && !ja(t, 'incremental.2') ? 0.25 : ja(t, 'ofertas.1') && !ja(t, 'incremental.1') ? 0.5 : 1;
        dutos.forEach((o, j) => { const a = kd[j] * fim; o.m.scale.y = Math.max(0.01, kd[j]); o.m.position.x = X0 + LEN * kd[j] / 2; vis(o.m, a); vis(o.aro, a * (kd[j] > 0.95 ? 1 : 0));
          o.bol.forEach((b, k) => { let f = (tp * (j < 2 ? 0.35 : 0.12) + k / 7) % 1; if (j === 0) { const sem = (tp % 4) / 4; f = sem < 0.35 ? (sem / 0.35 + k * 0.03) % 1 : -1; } b.position.set(X0 + LEN * f, o.r + 1, ZD[j]); vis(b, f >= 0 && f <= kd[j] ? a * (j === 3 && k > 1 ? 0 : j === 2 && k > 3 ? 0 : 1) : 0); }); });
        valv.rotation.x = tp * 1.6 * ((tp % 4) / 4 < 0.35 ? 1 : 0.05); vis(valv, kd[0] * fim); vis(nomes, Math.max(kd[0], kd[3]) * fim * (ja(t, 'ofertas.1') && !ja(t, 'incremental.2') ? 0 : 1));
        // a ligação: quem não precisava entra; quem precisava fica de fora
        I.alfa(1); I.u.uSpread.value = 0.2; I.ordem(new Float32Array(I.n));
        if (em('canais.4', t)) { const k = V(cl(u(t, 'canais.4', 'linear') * 1.6 - 0.2)); I.par(qC0, qC1, k, 1, 4); }
        else if (ja(t, 'incremental.1') && !ja(t, 'incremental.2')) { const k = V(cl((u(t, 'incremental.1', 'linear') - 0.55) / 0.4)); I.par(qI0, qI1, k, k, 0); I.alfa(ch(cl(u(t, 'incremental.1', 'linear') * 4))); }
        else I.esconder();
        // ofertas
        ofertas.forEach((m, j) => { const k = j === 0 ? ch(cl(u(t, 'ofertas.1', 'linear') * 2.2)) : ch(cl(u(t, 'ofertas.2', 'linear') * 3 - (j - 1) * 0.7)); m.position.set(XO[j], 10 + (1 - k) * 50, 72); vis(m, (ja(t, 'ofertas.1') ? k : 0) * (ja(t, 'incremental.1') && !ja(t, 'incremental.2') ? 0 : 1)); });
        // incremental: moeda para cada um; as de quem ficaria e de quem sairia caem no balde; a do persuadível fica (ele fica verde)
        const ki = u(t, 'incremental.1', 'linear'), inc = ja(t, 'incremental.1') && !ja(t, 'incremental.2') ? 1 : 0;
        moedas.forEach((m, k) => { const ida = V(cl(ki * 3 - 0.3 - k * 0.25)), cai = k < 2 ? V(cl((ki - 0.55 - k * 0.1) / 0.25)) : 0, px = pessoas[k], x = lerp(-120, px, ida), y = lerp(70, 26, ida) + 16 * Math.sin(Math.PI * ida);
          m.position.set(lerp(x, 30, cai), lerp(y, 4, cai) + 10 * Math.sin(Math.PI * cai), lerp(lerp(0, 90, ida), 118, cai)); m.rotation.x = Math.PI / 2 * (1 - cai) + tp; vis(m, inc * cl(ida * 4) * (k === 2 && ki > 0.85 ? 1 - (ki - 0.85) * 6 : 1)); });
        vis(balde, inc); vis(sbB, inc); vis(rotB, inc * cl(ki * 4 - 1.6));
        vis(estante, ja(t, 'incremental.3') ? u(t, 'incremental.3') : 0);
      },
    };
  };
})();
