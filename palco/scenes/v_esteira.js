/* v_esteira.js · vídeo 1.2 (esteira, passo 1a). O espectador entende: "o curso segue uma esteira de 5 etapas: dado → extração →
   previsão → decisão → mensagem; nada que venha depois do corte volta para trás".
   Mapeamento: 1 ponto = 1 assinante (3.000 da carteira, em fluxo contínuo da esquerda para a direita) · portal aceso = etapa ativa ·
   tremor antes do 1º portal = dado bruto · cor azul depois do 2º = etiqueta extraída · altura depois do 3º = score · raias depois do
   4º = decisão (verde desafio, Sol cupom, anel coral silêncio, cinza sem contato) · envelopes depois do 5º = mensagem · muro de vidro com
   data = corte no tempo. */
(function () {
  const VTZ = window.VTZ, T = window.THREE, AV = VTZ.av;
  VTZ.cenasAula.esteira = function (ctx) {
    const d = ctx.dados.carteira, P = ctx.P.carteira, S = VTZ.sol, g = ctx.grupo, C = VTZ.COR, E = VTZ.EST, rgb = VTZ.rgb, n = d.n, M = 5000;
    const passos = VTZ.mkPassos([...Array(7).keys()].map((k) => ['1a.' + (k + 1), 2400])), pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos);
    const XP = [-180, -90, 0, 90, 180], o = ctx.origem;
    const sel = [...Array(n).keys()].filter((i) => d.score[i] >= 0).filter((_, k) => k % Math.ceil(n / M) === 0).slice(0, M);
    const q = VTZ.Q(n); for (let i = 0; i < n; i++) q.p(i, 0, -40, 0).t(i, 0, 0);
    const portais = XP.map((x, j) => { const gr = new T.Group(); gr.position.set(x, 0, 0); g.add(gr);
      const mat = new T.MeshStandardMaterial({ color: C.borda, emissive: new T.Color(C.vital), emissiveIntensity: 0, roughness: 0.4 });
      [-1, 1].forEach((s) => { const m = new T.Mesh(new T.BoxGeometry(3, 46, 3).translate(0, 23, 0), mat); m.position.z = s * 34; gr.add(m); });
      const top = new T.Mesh(new T.BoxGeometry(3, 3, 71), mat); top.position.y = 46; gr.add(top); const nm = AV.sprite(String(j + 1), '#EEF3F1', 12); nm.position.y = 58; gr.add(nm); return { gr, mat }; });
    const envs = [...Array(24).keys()].map(() => { const s = AV.sprite('✉', '#FFD25E', 7); g.add(s); return s; });
    const muro = S.vidro(80, 60, C.texto); muro.position.set(215, 0, 0); g.add(muro); const data = AV.sprite('30/09', '#FFD25E', 12); data.position.set(215, 70, 0); g.add(data);
    const dec = (i) => (d.acao[i] === 0 ? (d.acima_t[i] && d.fila[i] === 0 ? 1 : 0) : d.fila[i] === 3 && d.acao[i] === 2 ? 2 : 3);
    const LZ = [-22, 0, 22, 34], COR = [rgb(C.vital), rgb(C.sol), VTZ.EST.silencio.c, rgb(C.neutro)];
    const c0 = { alvo: [0, 0, 0], elev: 22, azim: -18, dist: 500, fov: 30 }; passos.forEach((p) => { p.bx = [-270, 0, -40, 250, 80, 40]; p.cam = c0; });
    return {
      id: 'esteira', prova: 'Cinco etapas, sempre na mesma ordem; o futuro não volta.', passos, cam: (t) => AV.cam(t, passos, c0), caixa: (t) => AV.caixa(t, passos), entrada: () => ({ carteira: q }),
      seek(t) {
        const vis = (ob, a) => { ob.visible = a > 0.01; S.alfa(ob, a); };
        let ip = passos.findIndex((p) => t < p.fim); if (ip < 0) ip = passos.length - 1; const kk = u(t, passos[ip].id);
        const lit = (j) => (j < ip - 1 ? 1 : j === ip - 1 ? VTZ.clamp(kk * 2.5) : 0);
        portais.forEach((p, j) => { p.mat.emissiveIntensity = 0.9 * lit(j); vis(p.gr, VTZ.clamp(u(t, '1a.1') * 3 - j * 0.3) || (t >= pp['1a.2'].ini ? 1 : 0)); });
        const tau = ctx.mundo.tempo.value / 1000, fluxo = t >= pp['1a.2'].ini ? 1 : 0.35;
        let e = 0;
        for (const i of sel) {
          const h = VTZ.hash(i, 1), h2 = VTZ.hash(i, 2), x = -270 + ((h * 520 + 26 * tau) % 520), j = (xp) => VTZ.clamp((x - xp) / 18);
          let y = 1.2, z = (h2 - 0.5) * 50, c = rgb(C.neutro), sz = 2.3, f = 0;
          if (x < XP[0] || lit(0) < 0.5) { y += Math.sin(tau * 9 + i) * 1.6; z += Math.cos(tau * 7 + i) * 2; }
          if (lit(1) > 0.5) { const a = j(XP[1]); c = c.map((v, q) => VTZ.lerp(v, rgb(C.p3)[q], a)); }
          if (lit(2) > 0.5) y = VTZ.lerp(y, 2 + d.score[i] * 110, j(XP[2]));
          if (lit(3) > 0.5) { const a = j(XP[3]), k = dec(i); z = VTZ.lerp(z, LZ[k] + (h2 - 0.5) * 10, a); if (a > 0.5) { c = COR[k]; f = k === 2 ? 1 : 0; } }
          q.p(i, o.x + x, o.y + y, o.z + z).c(i, c).t(i, sz * fluxo + (fluxo < 1 ? 0.3 : 0), f);
          if (lit(4) > 0.5 && x > XP[4] && dec(i) < 2 && e < envs.length && (i % 7 === 0)) { envs[e].position.set(x + 4, y + 8 + (x - XP[4]) * 0.15, z); vis(envs[e], 1); e++; }
        }
        for (; e < envs.length; e++) vis(envs[e], 0);
        P.alfa(1); P.u.uSpread.value = 0; P.ordem(P.ordemPadrao); P.parado(q); ['aPosA', 'aPosB', 'aCorA', 'aCorB', 'aTFA', 'aTFB'].forEach((nm) => { if (P.geo.attributes[nm]) P.geo.attributes[nm].needsUpdate = true; });
        const k7 = u(t, '1a.7'); vis(muro, k7); muro.position.y = (1 - VTZ.ease.chegada(k7)) * 60; vis(data, k7);
      },
    };
  };
})();
