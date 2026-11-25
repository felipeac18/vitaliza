/* app_ao_vivo.js · vídeo 4.3 (2D). O espectador entende: "o sistema inteiro cabe numa tela para quem não é técnico: carteira, ficha
   com o porquê e a mensagem, o corte com o trade-off, o modelo e o ROI".
   Mapeamento: moldura = o app real (capturas do app local, s10/tools/capturar_app.py; nada é chamado ao vivo no vídeo) · zoom/pan = o
   bloco que a fala cita · cursor = a ação do usuário · faixa que se revela = a mensagem sendo gerada · dois quadros lado a lado = o
   mesmo controle em dois cortes. */
(function () {
  const VTZ = window.VTZ;
  VTZ.cenas.app_ao_vivo = function (ctx) {
    const IMG = JSON.parse((document.getElementById('dados-app') || {}).textContent || '{}'), R = (IMG._regioes || {}).ficha || {};
    const passos = VTZ.mkPassos([['carteira.1', 2600], ['carteira.2', 2600], ['carteira.3', 2400], ['ficha', 3000], ['prompt', 3000], ['mensagem', 4200], ['corte.1', 3600], ['corte.2', 2600], ['modelo', 2600], ['roi', 2600]]),
      pp = {}; passos.forEach((p) => (pp[p.id] = p)); const u = VTZ.passos(passos), em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const D = VTZ.d2(ctx), FW = 1180, FH = 738, esc = FW / 1440;
    // moldura de navegador com a captura (fundo = imagem; pan/zoom por background-size/position)
    const mold = D.el('<div class="bar" style="height:34px;background:#1c2b3a;border-radius:14px 14px 0 0;display:flex;align-items:center;gap:8px;padding-left:14px"><i style="width:12px;height:12px;border-radius:6px;background:#FF7563"></i><i style="width:12px;height:12px;border-radius:6px;background:#FFD25E"></i><i style="width:12px;height:12px;border-radius:6px;background:#1FD69B"></i><span style="margin-left:18px;font:500 20px/24px var(--fm);color:#A9B8C4">localhost · app Vitaliza</span></div><div class="tela" style="position:relative;overflow:hidden;background:#f4f6f5 no-repeat"></div>',
      { left: '24px', top: '30px', width: FW + 'px', borderRadius: '14px', boxShadow: '0 20px 60px rgba(0,0,0,.55)', border: '2px solid #24364A' });
    const tela = mold.querySelector('.tela'); tela.style.height = FH + 'px';
    const dois = ['corte_020', 'corte_030'].map((k, j) => D.el(`<div style="height:${(FH / 2).toFixed(0)}px;background:url(${IMG[k] || ''}) 0 0 / 100% auto no-repeat;border-radius:10px;border:2px solid #24364A"></div><b style="display:block;margin-top:8px;text-align:center;font:800 34px/40px var(--fc)">corte ${j ? '0,30' : '0,20'}</b>`,
      { left: 24 + j * 600 + 'px', top: '120px', width: '580px' }));
    const cursor = D.el('<svg width="38" height="46" viewBox="0 0 38 46"><path d="M2 2 L2 38 L12 29 L19 44 L26 41 L19 27 L32 27 Z" fill="#fff" stroke="#07111C" stroke-width="3"/></svg>', { left: '0px', top: '0px', filter: 'drop-shadow(0 4px 8px rgba(0,0,0,.6))' });
    const real = D.el('', { border: '5px solid #FFD25E', borderRadius: '12px', boxShadow: '0 0 0 4000px rgba(7,17,28,.35)' });
    const veu = D.el('', { background: '#f4f6f5' });
    const vista = (img, x, y, z) => { tela.style.backgroundImage = `url(${IMG[img] || ''})`; tela.style.backgroundSize = (1440 * esc * z).toFixed(1) + 'px auto'; tela.style.backgroundPosition = (-x * esc * z).toFixed(1) + 'px ' + (-y * esc * z).toFixed(1) + 'px'; };
    const L = VTZ.lerp, E = VTZ.ease.viagem, P2S = (x, y, v) => [24 + (x - v.x) * esc * v.z, 30 + 34 + (y - v.y) * esc * v.z]; // ponto da captura → palco
    const yP = R.prompt && R.prompt > 900 ? R.prompt : 1850, yM = R.mensagem || 3000;
    return {
      id: 'app_ao_vivo', prova: 'O sistema inteiro cabe numa tela para não técnicos.', passos, cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 }),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        D.mostra(mold, 1, 0); dois.forEach((e) => D.mostra(e, 0)); D.mostra(cursor, 0, 0); D.mostra(real, 0, 0); D.mostra(veu, 0, 0);
        let v = { x: 0, y: 0, z: 1 }, img = 'carteira';
        if (t < pp.ficha.ini) {
          const k2 = u(t, 'carteira.2'); v = { x: L(0, 140, E(k2)), y: L(0, 300, E(k2)), z: L(1, 1.7, E(k2)) };
          if (em('carteira.1', t)) { const [x, y] = P2S(0, 140, v); D.pos(real, x, y); real.style.width = 1440 * esc * v.z + 'px'; real.style.height = 50 * esc * v.z + 'px'; D.mostra(real, Math.sin(Math.PI * u(t, 'carteira.1')), 0); }
          if (em('carteira.3', t)) { const k3 = u(t, 'carteira.3', 'linear'), [x, y] = P2S(L(900, 520, E(Math.min(1, k3 * 1.5))), L(800, 470, E(Math.min(1, k3 * 1.5))), v); D.pos(cursor, x, y); D.mostra(cursor, 1, 0);
            cursor.style.scale = k3 > 0.7 && k3 < 0.8 ? '0.85' : '1'; if (k3 > 0.8) { img = 'ficha_topo'; v = { x: 0, y: 0, z: 1 }; } }
        } else if (t < pp.mensagem.ini) {
          img = 'ficha_inteira'; const kf = u(t, 'ficha', 'linear'), kp = u(t, 'prompt');
          v = t < pp.prompt.ini ? { x: 0, y: L(0, 260, E(kf)), z: 1 } : { x: 0, y: L(260, yP - 80, E(kp)), z: 1 };
          if (t < pp.prompt.ini) { const blocos = [[60, 760, 470, 460], [495, 760, 470, 460], [960, 760, 420, 460]], j = Math.min(2, Math.floor(kf * 3)), b = blocos[j], [x, y] = P2S(b[0], b[1], v);
            D.pos(real, x, y); real.style.width = b[2] * esc + 'px'; real.style.height = b[3] * esc + 'px'; D.mostra(real, VTZ.clamp(kf * 9 - j * 3), 0); }
        } else if (t < pp['corte.1'].ini) {
          img = 'ficha_inteira'; const km = u(t, 'mensagem', 'linear'); v = { x: 0, y: L(yP - 80, yM - 120, E(Math.min(1, km * 3))), z: 1 };
          const [bx, by] = P2S(40, yM - 70, v); D.pos(cursor, bx + 40, by + 10); D.mostra(cursor, km < 0.4 ? 1 : 0, 0);
          const [rx, ry] = P2S(140, yM + 70, v); D.pos(veu, rx, ry); veu.style.width = 1000 * esc + 'px'; veu.style.height = (1 - VTZ.clamp((km - 0.35) / 0.55)) * 430 * esc + 'px'; veu.style.translate = '0px ' + (VTZ.clamp((km - 0.35) / 0.55) * 430 * esc).toFixed(1) + 'px'; D.mostra(veu, km > 0.3 ? 1 : 0, 0);
          if (km > 0.8) { const [x, y] = P2S(30, yM + 520, v); D.pos(real, x, y); real.style.width = 1380 * esc + 'px'; real.style.height = 140 * esc + 'px'; D.mostra(real, (km - 0.8) * 5, 0); }
        } else if (em('corte.1', t)) {
          const kc = u(t, 'corte.1', 'linear'), c = kc < 0.5 ? L(0.3, 0.2, E(kc * 2)) : L(0.2, 0.3, E(kc * 2 - 1)); img = c < 0.25 ? 'corte_020' : 'corte_030';
          const [x, y] = P2S(L(480, 300, (0.3 - c) / 0.1), 200, v); D.pos(cursor, x, y); D.mostra(cursor, 1, 0);
        } else if (em('corte.2', t)) { D.mostra(mold, 0, 0); dois.forEach((e, j) => D.mostra(e, VTZ.clamp(u(t, 'corte.2') * 3 - j))); }
        else if (em('modelo', t)) { img = 'modelo'; v = { x: 0, y: L(0, 120, E(u(t, 'modelo'))), z: 1 }; }
        else { img = 'roi'; v = { x: 0, y: L(0, 120, E(u(t, 'roi'))), z: 1 }; }
        vista(img, v.x, v.y, v.z);
      },
    };
  };
})();
