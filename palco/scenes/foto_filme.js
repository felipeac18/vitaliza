/* foto_filme.js · Slide 6. O espectador entende: "a premissa que mais mexe no resultado é a persistência do efeito; se ele não
   durar, o ganho encolhe, mas não vira prejuízo, e o holdout mostra isso antes de escalar".
   Mapeamento 6a (2D): barra = quanto o lucro da onda varia quando a premissa vai de uma ponta à outra (ordem = peso); a ponta diz
   o que a recomendação vira (segue / encolhe / para). 6b: 1 pessoinha = 1% das saídas evitadas; acesa = continua 12 meses
   (persistência φ). O controle desliza φ de 1 a 0,25 e o lucro conta junto (pontos medidos na sensibilidade). */
(function () {
  const VTZ = window.VTZ, T = window.THREE;
  VTZ.cenas.foto_filme = function (ctx) {
    const I = ctx.P.icones, E = VTZ.EST;
    const passos = [{ id: 'tornado', dur: 1800 }, { id: 'persistencia', dur: 3000 }, { id: 'tabela', dur: 1000 }];
    let t0 = 0; passos.forEach((p) => { p.ini = t0; t0 += p.dur; p.fim = t0; });
    const u = VTZ.passos(passos);
    const tor = (ctx.dados.series.tornado || []).slice(0, 6), phi0 = VTZ.num('threshold.valor_reter.phi', 0.5), base = VTZ.num('roi_v2.ciclo.lucro_ciclo_brl', 0);
    const fphi = tor.find((x) => /Persist/.test(x.premissa)) || { baixo: 0.25, alto: 1, lucro_baixo_brl: 0, lucro_alto_brl: 0 };
    const pts = [[fphi.baixo, fphi.lucro_baixo_brl], [phi0, base], [fphi.alto, fphi.lucro_alto_brl]].sort((a, b) => a[0] - b[0]);
    const lucroPhi = (p) => VTZ.interp(pts.map((x) => ({ x: x[0], y: x[1] })), 'x', 'y', p);
    // φ ao longo do passo: 1,0 → 0,25 → φ base
    const phiDe = (k) => (k < 0.5 ? VTZ.lerp(fphi.alto, fphi.baixo, VTZ.ease.viagem(k / 0.5)) : VTZ.lerp(fphi.baixo, phi0, VTZ.ease.viagem((k - 0.5) / 0.5)));
    const ESP = 7, TAM = 4.6, O = [-40, 0, 0];
    const qOn = VTZ.Q(I.n), qOff = VTZ.Q(I.n), q0 = VTZ.Q(I.n);
    const ordem = new Float32Array(I.n);
    for (let i = 0; i < I.n; i++) { for (const q of [qOn, qOff, q0]) q.t(i, 0, 2); }
    for (let k = 0; k < 100; k++) {
      const x = O[0] + (k % 20) * ESP, z = O[2] + Math.floor(k / 20) * ESP;
      qOn.p(k, x, 0, z).c(k, E.desafio.c).t(k, TAM, 2); qOff.p(k, x, 0, z).c(k, E.apagado.c).t(k, TAM * 0.9, 4); q0.p(k, x, 30, z).c(k, E.desafio.c).t(k, 0, 2);
      ordem[k] = 1 - k / 100; // os de trás apagam primeiro
    }
    VTZ.noMundo(ctx, qOn, qOff, q0);
    const cam = { alvo: [26, 0, 14], elev: 40, azim: 0, dist: 330, fov: 32, jx: 0.27, jy: 0.81 };
    const $ = (s) => ctx.el.querySelector(s);
    const lPhi = $('[data-v-phi]'), lLucro = $('[data-v-lucro6]'), lN = $('[data-v-n6]');
    return {
      id: 'foto_filme', prova: 'Se o efeito não persistir, o ganho encolhe; o holdout mostra isso antes de escalar.', passos, ordem: { icones: ordem },
      cam: () => cam,
      entrada: () => ({ icones: q0 }), saida: () => ({ icones: qOn }),
      seek(t) {
        I.ordem(ordem); I.alfa(1); I.u.uRespiro.value = 0;
        const k = u(t, 'persistencia', 'linear'), a = u(t, 'tornado');
        if (k <= 0) { I.u.uSpread.value = 0.5; I.par(q0, qOn, a, a, 0); }
        else {
          const phi = phiDe(k);
          // fração apagada = 1 − φ: com spread, cada ponto apaga no seu tempo
          I.u.uSpread.value = 0.98; I.par(qOn, qOff, 1, VTZ.clamp((1 - phi) * 1.0), 0);
          VTZ.txt(lPhi, VTZ.fmtNum(phi, { dec: 2 })); VTZ.txt(lLucro, 'R$ ' + VTZ.fmtNum(lucroPhi(phi) / 1000, { dec: 1 }) + ' mil');
          VTZ.txt(lN, VTZ.fmtNum(Math.round(phi * 100), { dec: 0 }));
        }
        if (k <= 0) { VTZ.txt(lPhi, VTZ.fmtNum(fphi.alto, { dec: 2 })); VTZ.txt(lLucro, 'R$ ' + VTZ.fmtNum(fphi.lucro_alto_brl / 1000, { dec: 1 }) + ' mil'); VTZ.txt(lN, '100'); }
      },
      ancoras() { const o = ctx.origem; return { grade: new T.Vector3(o.x + O[0] + 66, o.y + 12, o.z + O[2] - 6) }; },
      dom(tl, c) {
        const svg = c.el.querySelector('#tornado'); if (!svg || !tor.length) return;
        const max = Math.max(...tor.map((x) => Math.max(x.lucro_alto_brl, x.lucro_baixo_brl)));
        const X = (v) => 360 + (v / max) * 420, H = 42, ini = c.inicio('tornado');
        let h = `<line x1="${X(base)}" x2="${X(base)}" y1="0" y2="${tor.length * H}" stroke="#FFD25E" stroke-width="3" stroke-dasharray="6 6"/>`;
        tor.forEach((x, i) => {
          const y = i * H, lo = Math.min(x.lucro_baixo_brl, x.lucro_alto_brl), hi = Math.max(x.lucro_baixo_brl, x.lucro_alto_brl);
          const vb = x.lucro_baixo_brl <= x.lucro_alto_brl ? x.ver_baixo : x.ver_alto, va = x.lucro_baixo_brl <= x.lucro_alto_brl ? x.ver_alto : x.ver_baixo;
          const cor = (v) => (v === 'para' ? '#FF7563' : v === 'encolhe' ? '#FFD25E' : '#1FD69B');
          h += `<g data-tb="${i}"><text x="348" y="${y + 28}" fill="#EEF3F1" font-size="22" text-anchor="end">${x.premissa.replace(/ \[H\]| \(IC95%\)/g, '')}</text>
            <rect x="${X(lo)}" y="${y + 8}" width="${Math.max(2, X(hi) - X(lo))}" height="${H - 16}" rx="4" fill="#7C96FF" fill-opacity=".85"/>
            <circle cx="${X(lo)}" cy="${y + H / 2}" r="7" fill="${cor(vb)}"/><circle cx="${X(hi)}" cy="${y + H / 2}" r="7" fill="${cor(va)}"/></g>`;
        });
        h += `<text x="${X(base)}" y="${tor.length * H + 30}" fill="#FFD25E" font-size="22" text-anchor="middle">base ${VTZ.fmtNum(base / 1000, { dec: 1 })} mil</text>`;
        svg.innerHTML = h; svg.setAttribute('viewBox', `0 0 820 ${tor.length * H + 40}`);
        svg.querySelectorAll('[data-tb]').forEach((e, i) => tl.de(e, 'opacidade', 0, 1, { em: ini + i * 140, dur: 500 }).de(e, 'x', -30, 0, { em: ini + i * 140, dur: 600 }));
      },
    };
  };
})();
