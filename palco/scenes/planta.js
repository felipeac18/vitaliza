/* planta.js · vídeo 4.3 (blocos) e neblina.js (4.6, abaixo). 2D.
   planta: "a arquitetura: dados → lote noturno → cache de mensagens → app; a IA só roda na fila; o app é um contêiner (CPU, com queda
   para 2D); os dados ficam fora do repositório; módulos com testes e notebooks numerados; uma fonte de números alimenta tudo".
   Mapeamento: bloco = componente; pontinhos nos dutos = dados fluindo (sentido = ordem de execução) · cofre fora do bloco do repositório
   = dados privados (só o Space lê) · gavetas = módulos de src/ · fios = results.json alimentando app, deck, planilha e model card ·
   neblina: pino numerado = limite conhecido (nome na coluna); aceso = já tem um teste no plano; a rota sólida = até onde o projeto já provou. */
(function () {
  const VTZ = window.VTZ;
  VTZ.cenasAula.planta = function (ctx) {
    const passos = VTZ.mkPassos([...Array(6).keys()].map((k) => ['blocos.' + (k + 1), 2600])), pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const u = VTZ.passos(passos), k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id)), em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const D = VTZ.d2(ctx), sv = D.svg(), no = (tag, at, pai) => D.no(pai || sv, tag, at);
    const B = [['dados', 60, 300, '#7C96FF'], ['lote noturno', 300, 300, '#9B83F0'], ['cache de mensagens', 540, 300, '#E571A8'], ['app', 800, 300, '#1FD69B'], ['IA (fila)', 540, 80, '#FFD25E']];
    const blocos = B.map(([nm, x, y, cor]) => D.el(`<b>${nm}</b>`, { left: x + 'px', top: y + 'px', width: '200px', height: '110px', display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', border: `3px solid ${cor}`, background: cor + '22', borderRadius: '14px', font: '800 28px/32px var(--f)' }));
    const dutos = [[260, 355, 300, 355], [500, 355, 540, 355], [740, 355, 800, 355], [640, 190, 640, 300]].map(([x1, y1, x2, y2]) => no('line', { x1, y1, x2, y2, stroke: '#A9B8C4', 'stroke-width': 5 }));
    const flux = [...Array(16).keys()].map(() => no('circle', { r: 7, fill: '#1FD69B' }));
    const app = D.el('<b>dentro do app</b><div style="margin-top:8px;display:flex;gap:10px"><span class="a2d-card" style="padding:6px 12px">Docker</span><span class="a2d-card" style="padding:6px 12px">Space · CPU</span><span class="a2d-card" style="padding:6px 12px">navegador</span></div><div style="margin-top:10px;font:600 24px/28px var(--f)">3D <span class="sw" style="display:inline-block;width:56px;height:28px;border-radius:14px;background:#24364A;vertical-align:middle;position:relative"><i style="position:absolute;top:3px;width:22px;height:22px;border-radius:11px;background:#1FD69B"></i></span> versão plana</div>',
      { left: '780px', top: '450px', width: '420px' }, 'a2d-card'), sw = app.querySelector('.sw i');
    const repo = D.el('<b>repositório</b><small>código, notebooks, testes</small>', { left: '60px', top: '470px', width: '320px', height: '140px' }, 'a2d-card');
    const cofre = D.el('🔒 <b>dados</b><small>fora do repositório</small>', { left: '420px', top: '480px', width: '260px', border: '3px solid #FFD25E' }, 'a2d-card');
    const seta = no('path', { d: 'M680 540 C 740 540, 740 520, 780 520', stroke: '#FFD25E', 'stroke-width': 4, fill: 'none', 'marker-end': '' });
    const gav = D.el([...Array(6).keys()].map((j) => `<div class="g" style="height:30px;margin:6px 0;border-radius:6px;background:#24364A;padding-left:10px;font:600 20px/30px var(--f);color:#A9B8C4">módulo ${j + 1} · testes ✓</div>`).join('') + '<small>notebooks 01–19</small>', { left: '60px', top: '30px', width: '300px' }, 'a2d-card');
    const fonte = D.el('<b>results.json</b><small>uma fonte de números</small>', { left: '480px', top: '640px', width: '260px', border: '3px solid #1FD69B' }, 'a2d-card');
    const mins = ['app', 'deck', 'planilha', 'model card'].map((m, j) => D.el(m, { left: 120 + j * 260 + 'px', top: '760px', width: '200px', textAlign: 'center' }, 'a2d-card'));
    const fios = mins.map((_, j) => no('path', { d: `M610 700 C 610 730, ${220 + j * 260} 730, ${220 + j * 260} 760`, stroke: '#1FD69B', 'stroke-width': 3, fill: 'none' }));
    return {
      id: 'planta', prova: 'Uma planta só: lote noturno, IA na fila, uma fonte de números.', passos, cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 }),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        const k1 = k('blocos.1', t), tau = ctx.mundo.tempo.value / 1000;
        blocos.forEach((e, j) => D.mostra(e, VTZ.clamp(k1 * 6 - j)));
        dutos.forEach((e, j) => e.setAttribute('opacity', VTZ.clamp(k1 * 5 - j)));
        flux.forEach((c, j) => { const d = j % 4, [x1, y1, x2, y2] = [[260, 355, 300, 355], [500, 355, 540, 355], [740, 355, 800, 355], [640, 190, 640, 300]][d], f = (tau * 0.8 + j / 16) % 1;
          c.setAttribute('cx', x1 + (x2 - x1) * f); c.setAttribute('cy', y1 + (y2 - y1) * f); c.setAttribute('opacity', k1 > 0.8 ? 1 : 0); });
        D.mostra(app, em('blocos.2', t) ? u(t, 'blocos.2') * 2 : 0); sw.style.left = (em('blocos.2', t) && u(t, 'blocos.2') > 0.6 ? 31 : 3) + 'px';
        D.mostra(repo, em('blocos.3', t) ? u(t, 'blocos.3') * 2 : 0); D.mostra(cofre, em('blocos.3', t) ? VTZ.clamp(u(t, 'blocos.3') * 2 - 0.3) : 0); seta.setAttribute('opacity', em('blocos.3', t) ? VTZ.clamp(u(t, 'blocos.3') * 2 - 0.8) : 0);
        D.mostra(gav, em('blocos.4', t) ? 1 : 0); [...gav.querySelectorAll('.g')].forEach((e, j) => { e.style.background = VTZ.clamp(u(t, 'blocos.4') * 7 - j) > 0.5 ? '#1FD69B33' : '#24364A'; });
        const k5 = k('blocos.5', t); D.mostra(fonte, t >= pp['blocos.5'].ini ? 1 : 0); mins.forEach((e, j) => D.mostra(e, VTZ.clamp(k5 * 5 - j))); fios.forEach((e, j) => e.setAttribute('opacity', VTZ.clamp(k5 * 5 - j)));
        if (em('blocos.6', t)) { const k6 = u(t, 'blocos.6'); [...blocos, fonte, ...mins].forEach((e) => (e.style.opacity = (1 - k6 * 0.85).toFixed(2))); }
      },
    };
  };
  VTZ.cenasAula.neblina = function (ctx) {
    const passos = VTZ.mkPassos([...Array(5).keys()].map((k) => ['pinos.' + (k + 1), 2600])), pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const u = VTZ.passos(passos), k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id)), em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const D = VTZ.d2(ctx), sv = D.svg(), no = (tag, at, pai) => D.no(pai || sv, tag, at);
    const rota = no('path', { d: 'M40 700 C 300 640, 500 560, 1180 420', stroke: '#1FD69B', 'stroke-width': 8, fill: 'none', 'stroke-dasharray': '1400', 'stroke-dashoffset': 1400 });
    // pinos numerados: os nomes dos limites ficam na coluna de texto (rótulos do roteiro), sem repetir no palco
    const pins = [...Array(6).keys()].map((j) => { const x = 160 + j * 170, y = 640 - j * 46; return D.el(`<svg width="40" height="70"><line x1="20" y1="30" x2="20" y2="68" stroke="#EEF3F1" stroke-width="4"/><circle cx="20" cy="18" r="16" fill="#A9B8C4"/></svg><b style="display:block;width:40px;text-align:center;font:800 30px/34px var(--fc)">${j + 1}</b>`, { left: x + 'px', top: y - 120 + 'px' }); });
    const nev = D.el('', { left: '-80px', top: '-150px', width: '1400px', height: '1000px', background: 'radial-gradient(ellipse at 70% 50%, rgba(169,184,196,.32), rgba(169,184,196,.05) 70%)', pointerEvents: 'none' });
    const prancheta = D.el('📋 conferir rótulos da extração<br>❓ versão dos números: tutoria', { left: '40px', top: '40px', width: '520px', font: '600 26px/34px var(--f)' }, 'a2d-card');
    return {
      id: 'neblina', prova: 'Cada limite tem um teste que o resolve.', passos, cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 }),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        const tau = ctx.mundo.tempo.value / 1000; nev.style.translate = (Math.sin(tau / 3) * 30).toFixed(1) + 'px 0px'; nev.style.opacity = (1 - 0.5 * k('pinos.4', t)).toFixed(2);
        pins.forEach((e, j) => { D.mostra(e, VTZ.clamp(k('pinos.1', t) * 6 - j * 0.8)); const on = j < 3 ? k('pinos.2', t) * 3 - j : k('pinos.3', t) * 3 - (j - 3);
          e.querySelector('circle').setAttribute('fill', on > 0.5 ? '#FFD25E' : '#A9B8C4'); });
        rota.setAttribute('stroke-dashoffset', (1400 - 300 * k('pinos.4', t)).toFixed(0)); D.mostra(prancheta, em('pinos.5', t) ? u(t, 'pinos.5') * 2 : 0);
      },
    };
  };
})();
