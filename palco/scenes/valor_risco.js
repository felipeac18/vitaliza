/* valor_risco.js · Slide 2. O espectador entende: "os grupos têm riscos diferentes, e o mesmo risco pode pedir reações opostas:
   o contato reduz a saída do anual ativo e aumenta a do anual parado".
   Mapeamento 2a: 1 ponto = 1 assinante · disco = grupo (área = pessoas) · x = risco médio previsto · profundidade = valor em risco
   (R$) · linhas = médias (quadrantes). 2c: duas grades de 100 pessoinhas (1 = 1 em cada 100 do grupo, proporção medida em ago/26):
   coral = sai em 60 dias; verde = ficou por causa do contato; as que caem = saíram por causa do contato. Cerca coral = "Não acordar". */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.valor_risco = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, I = ctx.P.icones, S = VTZ.sol, g = ctx.grupo, E = VTZ.EST;
    const passos = [{ id: 'matriz', dur: 1800 }, { id: 'cartoes', dur: 1400 }, { id: 'onda', dur: 3000 }, { id: 'regra', dur: 700 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    // grupos = os 11 segmentos do Plano (segmentos.quadrante_canonico): x = lift de risco, profundidade = R$ em risco por pessoa
    const grupos = ctx.dados.series.segs_canon, nomes = grupos.map((x) => x.segmento), SEGN = ctx.dados.series.carteira.segmentos;
    const gIdx = (i) => { const k = nomes.indexOf(SEGN[d.segmento[i]]); return k < 0 ? 0 : k; };
    const cont = new Array(grupos.length).fill(0); for (let i = 0; i < d.n; i++) cont[gIdx(i)]++;
    grupos.forEach((x, k) => { x.n = cont[k]; x.p_medio = x.lift; x.vr_por_pessoa_brl = x.valor_em_risco_por_pessoa_brl; });
    const xr = (l) => -150 + ((l - 0.75) / 1.2) * 250, vmin = 10, vmax = 28;
    const zv = (v) => 60 - ((v - vmin) / (vmax - vmin)) * 120;
    const centros = grupos.map((x) => [xr(x.lift), 0, zv(x.valor_em_risco_por_pessoa_brl)]);
    // discos não se sobrepõem: afasta no eixo x (o rótulo traz o número exato)
    const raio = grupos.map((x) => 1.15 * 0.56 * Math.sqrt(x.n) + 3);
    for (let it = 0; it < 60; it++) for (let a = 0; a < centros.length; a++) for (let b = a + 1; b < centros.length; b++) {
      const dx = centros[b][0] - centros[a][0], dz = centros[b][2] - centros[a][2], dd = Math.hypot(dx, dz), m = raio[a] + raio[b];
      if (dd < m) { const k = (m - dd) / 2 / Math.max(dd, 0.01); centros[a][0] -= dx * k; centros[b][0] += dx * k; centros[a][2] -= dz * k; centros[b][2] += dz * k; }
    }
    const por = grupos.map(() => []); for (let i = 0; i < d.n; i++) por[gIdx(i)].push(i);
    const q0 = VTZ.Q(d.n), q1 = VTZ.Q(d.n);
    VTZ.formas.nuvem(q0, [...Array(d.n).keys()], [0, 18, 0], 170, 24, 110, 6);
    por.forEach((idx, k) => VTZ.formas.disco(q1, VTZ.ordenar(idx, (i) => -d.score[i]), centros[k], 1.15, 0.6));
    for (let i = 0; i < d.n; i++) { VTZ.pintar(q0, i, E.neutro); VTZ.pintar(q1, i, d.fila[i] === 3 ? E.silencio : d.score[i] < 0 ? E.sem_score : E.neutro); }
    const q2 = q1.copia(); for (let i = 0; i < d.n; i++) q2.c(i, E.apagado.c);
    VTZ.noMundo(ctx, q0, q1, q2);
    // linhas de média (quadrantes)
    const pb = 1, vb = ctx.dados.series.vpp_carteira || 14;
    const lx = S.faixa(1.2, 260, VTZ.COR.texto, 0.5); lx.position.set(xr(pb), 0.1, -15); g.add(lx);
    const lz = S.faixa(360, 1.2, VTZ.COR.texto, 0.5); lz.position.set(-10, 0.1, zv(vb)); g.add(lz);
    // 2c: grades de 100 (ativo × parado), à frente da matriz
    const A = { sem: VTZ.num('deriv.ativo_sem_contato_100', 8.7), com: VTZ.num('deriv.ativo_com_contato_100', 5.3) };
    const B = { sem: VTZ.num('deriv.parado_sem_contato_100', 8.4), com: VTZ.num('deriv.parado_com_contato_100', 30.4) };
    const ESP = 7, TAM = 4.6, OA = [-128, 0, 120], OB = [-14, 0, 120];
    const qi0 = VTZ.Q(I.n), qi1 = VTZ.Q(I.n), qi2 = VTZ.Q(I.n);
    for (let i = 0; i < I.n; i++) { for (const q of [qi0, qi1, qi2]) q.t(i, 0, 2); }
    const ordem = new Float32Array(I.n);
    for (let k = 0; k < 200; k++) {
      const lado = k < 100 ? A : B, o = k < 100 ? OA : OB, j = k % 100, x = o[0] + (j % 10) * ESP, z = o[2] - Math.floor(j / 10) * ESP;
      for (const q of [qi0, qi1, qi2]) q.p(k, x, 0, z);
      qi0.p(k, x, 30, z);
      const semSai = j < Math.round(lado.sem), comSai = j < Math.round(lado.com);
      qi1.c(k, semSai ? E.saiu.c : E.neutro.c).t(k, TAM, 2);
      if (k < 100) qi2.c(k, comSai ? E.saiu.c : semSai ? E.desafio.c : E.neutro.c).t(k, TAM, 2);
      else { qi2.c(k, comSai ? E.saiu.c : E.neutro.c).t(k, TAM, 2); if (comSai && !semSai) qi2.p(k, x, -16, z + 8); }
      ordem[k] = j / 100 * 0.6 + (k < 100 ? 0 : 0.4);
    }
    qi0.cor.set(qi1.cor);
    VTZ.noMundo(ctx, qi0, qi1, qi2);
    const cerca = S.cerca(10 * ESP + 8, 10 * ESP + 8, 5, VTZ.COR.pulso); cerca.position.set(OB[0] + 4.5 * ESP, 0, OB[2] - 4.5 * ESP); g.add(cerca);
    const onda = S.vidro(170, 30, VTZ.COR.vital); onda.rotation.y = Math.PI / 2; g.add(onda);
    const cams = {
      inicio: { alvo: [0, 10, 0], elev: 30, azim: -16, dist: 560, fov: 32, jx: 0.36, jy: 0.62 },
      zenital: { alvo: [-25, 0, 0], elev: 62, azim: 0, dist: 600, fov: 24, jx: 0.34, jy: 0.62 },
      grades: { alvo: [-38, 4, 86], elev: 40, azim: -4, dist: 380, fov: 32, jx: 0.29, jy: 0.62 },
    };
    passos[0].cam = cams.zenital; passos[2].cam = cams.grades;
    return {
      _c: { centros, grupos, raio, xr, zv }, // usado por v_valor_risco.js (vídeo)
      id: 'valor_risco', prova: 'Mesmo risco, reação oposta: o score sozinho não decide.', passos,
      cam: (t) => VTZ.camMix([cams.inicio], t, passos),
      entrada: () => ({ carteira: q0 }), saida: () => ({ carteira: q2, icones: qi2 }),
      seek(t) {
        P.ordem(P.ordemPadrao); P.alfa(VTZ.fala && VTZ.fala.cap === '5.4' ? (u(t, 'onda', 'linear') > 0 ? 0 : 1) : 1 - 0.8 * VTZ.clamp(u(t, 'onda', 'linear') * 2)); P.u.uSpread.value = 0.4; P.u.uAditivo.value = 0; // resumo plano: a matriz sai de vez
        const um = u(t, 'matriz'), uo = u(t, 'onda', 'linear');
        if (uo > 0) P.par(q1, q2, 1, VTZ.clamp(uo * 3)); else P.par(q0, q1, um, um, 20);
        const ul0 = VTZ.clamp(um * 2 - 1) * (1 - VTZ.clamp(uo * 3)); S.alfa(lx, ul0); S.alfa(lz, ul0);
        // ondas de contato: grades aparecem (0–30%), lâmina verde atravessa (30–80%), reação (atrás da lâmina)
        I.ordem(ordem); I.alfa(1); I.u.uSpread.value = 0.5; I.u.uRespiro.value = 0;
        if (uo <= 0) I.esconder();
        else if (uo < 0.3) I.par(qi0, qi1, uo / 0.3, uo / 0.3, 0);
        else { const m = VTZ.clamp((uo - 0.3) / 0.55); I.par(qi1, qi2, m, m, 0); }
        const ul = VTZ.clamp((uo - 0.3) / 0.5);
        S.alfa(onda, uo > 0.3 && ul < 1 ? 0.9 : 0); onda.position.set(0, 0, 150 - ul * 130 - 10); onda.position.x = -40;
        S.alfa(cerca, VTZ.clamp((uo - 0.85) / 0.15));
      },
      dom(tl, c) { const mostra = ['Perdendo o ritmo', 'Corredor de prova', 'Estúdio', 'Em pausa', 'Corredor de 10 km']; c.el.querySelectorAll('.raia.disco').forEach((e) => { const k = +e.dataset.ancora.slice(1), x = grupos[k]; if (x && mostra.includes(x.segmento)) e.textContent = x.segmento; else e.style.display = 'none'; }); },
      ancoras() {
        const o = ctx.origem, w = (x, y, z) => new T.Vector3(o.x + x, o.y + y, o.z + z);
        const X = xr(pb), Zm = zv(vb); const a = { qPri: w(X + 50, 0, Zm - 50), qPro: w(X - 50, 0, Zm - 50), qMon: w(X + 50, 0, Zm + 45), qMan: w(X - 50, 0, Zm + 45), gA: w(OA[0] + 44, 18, OA[2] + 6), gB: w(OB[0] + 32, 18, OB[2] + 6), eixoX: w(150, 0, 90), eixoZ: w(-175, 0, -90) };
        centros.forEach((c, k) => { a['d' + k] = w(c[0], 4, c[2] + Math.sqrt(grupos[k].n) * 0.66 + 10); });
        return a;
      },
    };
  };
})();
