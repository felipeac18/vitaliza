// widget3d.js · a carteira em 3D para o app (aba 1), mesmo contrato do painel 2D (`js/pelotao.js`):
// model.dados = {n, score[] (milésimos, -1 = sem score), flags[] (bits), publico[] (0 P1, 1 P2, 2 R)}, model.textos, model.passo, model.autoplay.
// O espectador entende: "um score ordena todo mundo; três cortes e o silêncio decidem quem recebe o quê".
// Mapeamento: 1 ponto = 1 assinante · x = score · altura da pilha = pessoas · raias = mensal (frente) e anual (atrás) · baia = sem score ·
// cor = decisão do passo (verde desafio, sol cupom, branco teste de canal, anel coral afundado = silêncio, contorno = holdout).
// Renderiza sob demanda (laço parado em repouso); se não houver WebGL, cai para o painel 2D (__painel2d).
const W3 = (function () {
  const VTZ = window.VTZ, T = window.THREE;
  const BIT = { contatar: 1, acima_t: 2, cupom: 4, teste: 8, silencio: 16, holdout: 32, r: 64, nao: 128, r4: 256, pnc: 512, rc: 1024 };
  const rgb = VTZ.rgb, C = VTZ.COR;
  const mesc = (a, b, k) => [a[0] * k + b[0] * (1 - k), a[1] * k + b[1] * (1 - k), a[2] * k + b[2] * (1 - k)];
  const F = rgb(C.fundo), CORES = {
    rampa: ["#3F566A", "#58748B", "#7F93A3", "#C7A79F", "#FF9E8E", "#FF7563"].map((h) => rgb(parseInt(h.slice(1), 16))),
    vital: rgb(C.vital), vitalClaro: rgb(0x9be7d0), sol: rgb(C.sol), solDim: rgb(0xc9a646), texto: rgb(C.texto), pulso: mesc(rgb(C.pulso), F, 0.8),
    apagado: mesc(rgb(C.apagado), F, 0.75), neutro: rgb(C.neutro),
  };
  const fmt = (v) => new Intl.NumberFormat('pt-BR').format(v);

  function webglOK() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; } }

  function render({ model, el }) {
    const d = model.get('dados'), TX = model.get('textos'), N = d.n;
    const reduz = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    el.innerHTML = `<div class="vzp vz3d"><div class="vzp-top"><div class="vzp-eyebrow"><b>${fmt(N)}</b> assinantes de 30/09 · <span>cada ponto é uma pessoa · x = score</span></div>
      <div class="vzp-steps" role="group" aria-label="Passos"></div><button class="vzp-play" type="button">▶ Reproduzir</button></div>
      <div class="vzp-stage" style="height:400px"><canvas style="width:100%;height:100%"></canvas><div class="vzp-labels"></div></div>
      <div class="vzp-bottom"><div class="vzp-cap"></div><div class="vzp-leg"></div></div></div>`;
    const $ = (s) => el.querySelector(s), stage = $('.vzp-stage'), cv = $('canvas'), lab = $('.vzp-labels');
    const mundo = VTZ.Mundo(cv, { paradas: 1, rota: false, grade: 0.16 });
    mundo.rota.visible = false;
    const P = VTZ.Pelotao(mundo, N, {});
    const ids = TX.passos.map((p) => p.id);
    // régua: x = score (0 → 0,6), pilhas 2 × 12 por 0,01; raias por público; sem score na baia
    const sc = d.score.map((s) => (s < 0 ? -1 : s / 1000)), f = d.flags, pub = d.publico;
    const X0 = -120, ESC = 380, Z = { 0: 22, 1: -22 };
    const base = VTZ.Q(N), por = {}, baia = [];
    for (let i = 0; i < N; i++) {
      if (sc[i] < 0 || pub[i] === 2) { baia.push(i); continue; }
      const k = (pub[i] === 0 ? 0 : 1) + ':' + Math.min(59, Math.floor(sc[i] * 100)); (por[k] || (por[k] = [])).push(i);
    }
    for (const k in por) {
      const [l, b] = k.split(':').map(Number);
      por[k].sort((a, c) => sc[a] - sc[c]).forEach((i, j) => {
        const cam = Math.floor(j / 24), r = j % 24;
        base.p(i, X0 + b * 3.8 + (r % 2) * 1.12, 0.6 + cam * 1.12, Z[l] + Math.floor(r / 2) * 1.12 - 6.2);
      });
    }
    VTZ.formas.bloco(base, baia, [X0 - 58, 0.6, -16], 14, 30, 1.12);
    const ordS = [...sc].map((s, i) => [s, i]).sort((a, b) => b[0] - a[0]), q6 = (s) => (s < 0 ? -1 : Math.min(5, Math.floor(s / 0.6 * 6)));
    const atraso = new Float32Array(N); ordS.forEach(([, i], k) => (atraso[i] = k / N));
    P.ordem(atraso);
    // um quadro por passo (posição + cor + forma): o movimento é a regra sendo aplicada
    const quadros = {};
    ids.forEach((id) => {
      const q = base.copia();
      for (let i = 0; i < N; i++) {
        const fl = f[i]; let c = CORES.apagado, t = 0.9, fo = 0, dy = 0;
        if (id === 'score') c = sc[i] < 0 ? CORES.apagado : CORES.rampa[q6(sc[i])];
        else if (id === 'cobertura') c = fl & BIT.contatar ? (fl & BIT.r4 ? CORES.vitalClaro : CORES.vital) : CORES.apagado;
        else if (id === 'cupom') { if (fl & BIT.acima_t) { c = fl & BIT.cupom ? CORES.sol : CORES.solDim; t = 1.15; dy = 8; } else c = fl & BIT.contatar ? CORES.vital : CORES.apagado; }
        else if (id === 'testes') { if (fl & BIT.teste) { c = CORES.texto; dy = 8; } else if (fl & BIT.acima_t) c = CORES.solDim; else c = fl & BIT.contatar ? CORES.vital : CORES.apagado; }
        else {
          if (fl & BIT.silencio) { c = CORES.pulso; fo = 1; dy = -10; t = 1.05; }
          else if (fl & BIT.holdout) { c = CORES.neutro; fo = 3; }
          else if (fl & BIT.r4) c = CORES.vitalClaro;
          else if (fl & (BIT.r | BIT.nao | BIT.rc | BIT.pnc)) c = CORES.apagado;
          else if (fl & BIT.cupom) { c = CORES.sol; t = 1.15; }
          else if (fl & BIT.acima_t) c = CORES.solDim;
          else if (fl & BIT.teste) c = CORES.texto;
          else c = CORES.vital;
        }
        q.c(i, c).t(i, t, fo); q.pos[i * 3 + 1] += dy;
      }
      quadros[id] = q;
    });
    // contagens da legenda (do próprio vetor: confere com os números do texto)
    const conta = (pred) => { let n = 0; for (let i = 0; i < N; i++) if (pred(f[i], i)) n++; return n; };
    const LEG = {
      score: [['todos', CORES.rampa[5], () => true]],
      cobertura: [['contato', CORES.vital, (x) => x & BIT.contatar && !(x & BIT.r4)], ['r4', CORES.vitalClaro, (x) => x & BIT.r4], ['fora', CORES.apagado, (x) => !(x & BIT.contatar)]],
      cupom: [['e1', CORES.sol, (x) => x & BIT.acima_t], ['contato', CORES.vital, (x) => x & BIT.contatar && !(x & BIT.acima_t)], ['fora', CORES.apagado, (x) => !(x & BIT.contatar)]],
      testes: [['teste', CORES.texto, (x) => x & BIT.teste], ['contato', CORES.vital, (x) => x & BIT.contatar && !(x & BIT.teste)], ['fora', CORES.apagado, (x) => !(x & BIT.contatar)]],
      silencio: [['padrao', CORES.vital, (x) => x & BIT.contatar && !(x & (BIT.acima_t | BIT.teste | BIT.r4))], ['e1', CORES.sol, (x) => x & BIT.acima_t], ['teste', CORES.texto, (x) => x & BIT.teste && !(x & BIT.acima_t)],
        ['r4', CORES.vitalClaro, (x) => x & BIT.r4], ['holdout', CORES.neutro, (x) => x & BIT.holdout], ['silencio', CORES.pulso, (x) => x & BIT.silencio],
        ['rc', CORES.apagado, (x) => x & BIT.rc], ['r', CORES.apagado, (x) => x & BIT.r && !(x & BIT.rc)], ['pnc', CORES.apagado, (x) => x & BIT.pnc], ['nao', CORES.apagado, (x) => x & BIT.nao && !(x & BIT.pnc)]],
    };
    const hex = (c) => '#' + c.map((v) => Math.round(v * 255).toString(16).padStart(2, '0')).join('');
    const legHTML = {}; for (const id in LEG) legHTML[id] = LEG[id].map(([g, c, p]) => `<div class="vzp-it"><i class="${g === 'silencio' ? 'anel' : ''}" style="--c:${hex(c)}"></i><span>${(['r', 'rc', 'pnc', 'nao'].includes(g) ? null : ((TX.grupos_por_passo || {})[id] || {})[g]) || (TX.grupos || {})[g] || g}</span><b>${fmt(conta(p))}</b></div>`).join('');
    const RG = TX.regua, ancoras = [['mensal', X0 - 7, 2, Z[0], 'mensal', 'fileira'], ['anual', X0 - 7, 2, Z[1], 'anual', 'fileira'], ['sem score', X0 - 50, 36, 0, 'sem score', ''],
      ['score', X0 + 0.45 * ESC, -1, Z[0] + 18, 'score →', 'eixo']].concat(RG ? [['tcob', X0 + RG.cob * ESC, -1, Z[0] + 9, RG.cob_txt + ' · desafio', 'marca cob'], ['tcup', X0 + RG.cup * ESC, -1, Z[0] + 9, RG.cup_txt + ' · cupom', 'marca cup']] : []);
    lab.innerHTML = ancoras.map((a) => `<div class="vzp-rot on ${a[5]}" data-a="${a[0]}">${a[4]}</div>`).join('');
    function rotular() {
      const w = stage.clientWidth, h = stage.clientHeight;
      ancoras.forEach((a) => { const e = lab.querySelector(`[data-a="${a[0]}"]`), p = mundo.projetar(new T.Vector3(a[1], a[2], a[3])); e.style.left = (p.x / 1920 * w).toFixed(0) + 'px'; e.style.top = (p.y / 1080 * h).toFixed(0) + 'px'; });
    }
    const cam = { alvo: [-28, 10, 0], elev: 22, azim: -6, dist: 250, fov: 32, jx: 0.5, jy: 0.5 };
    let atual = null, anim = null, timer = null, visivel = true;
    function tamanho() { const w = stage.clientWidth, h = stage.clientHeight; if (!w) return; mundo.resize(w, h, Math.min(window.devicePixelRatio || 1, 1.5)); P.atualizarPx(); const asp = w / h; cam.dist = 250 * Math.max(1, 2.4 / asp); }
    function desenhar(qA, qB, m) { P.par(qA, qB, m, m, 14); P.u.uSpread.value = 0.44; P.u.uRespiro.value = 0; P.alfa(1); mundo.porCam(mundo.posCam(cam, 0), 0); mundo.render(); rotular(); }
    function ir(id, imediato) {
      if (!quadros[id]) return;
      const de = atual ? quadros[atual] : quadros[id]; atual = id;
      const p = TX.passos[ids.indexOf(id)];
      $('.vzp-cap').innerHTML = `<div class="vzp-prova">${p.titulo}</div><p>${p.texto}</p>`; $('.vzp-leg').innerHTML = legHTML[id] || '';
      el.querySelectorAll('.vzp-steps button').forEach((b) => { b.classList.toggle('on', b.dataset.id === id); b.setAttribute('aria-pressed', b.dataset.id === id); });
      if (model.get('passo') !== id) { model.set('passo', id); model.save_changes(); }
      if (anim) cancelAnimationFrame(anim);
      if (reduz || imediato || !visivel) { desenhar(quadros[id], quadros[id], 1); return; }
      const t0 = performance.now(), dur = 1600;
      const q = (agora) => { const t = Math.min(1, (agora - t0) / dur); desenhar(de, quadros[id], t); anim = t < 1 ? requestAnimationFrame(q) : null; };
      anim = requestAnimationFrame(q);
    }
    ids.forEach((id, i) => { const b = document.createElement('button'); b.type = 'button'; b.dataset.id = id; b.innerHTML = `<i>${i + 1}</i><span>${TX.passos[i].curto}</span>`; b.onclick = () => { parar(); ir(id); }; $('.vzp-steps').appendChild(b); });
    function parar() { if (timer) { clearInterval(timer); timer = null; $('.vzp-play').classList.remove('on'); } }
    function tocar() { parar(); $('.vzp-play').classList.add('on'); let k = 0; ir(ids[0]); timer = setInterval(() => { k += 1; if (k >= ids.length) { parar(); return; } ir(ids[k]); }, 3300); }
    $('.vzp-play').onclick = () => (timer ? parar() : tocar());
    const ro = new ResizeObserver(() => { tamanho(); if (atual) desenhar(quadros[atual], quadros[atual], 1); }); ro.observe(stage);
    const io = new IntersectionObserver((es) => { visivel = es[0].isIntersecting; }); io.observe(stage);
    const mudou = () => { const id = model.get('passo'); if (id && id !== atual) ir(id); }; model.on('change:passo', mudou);
    tamanho();
    ir(model.get('autoplay') ? ids[0] : (ids.includes(model.get('passo')) ? model.get('passo') : ids[ids.length - 1]), true);
    if (model.get('autoplay') && !reduz) setTimeout(tocar, 700);
    cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); parar(); __painel2d.render({ model, el }); });
    return () => { parar(); ro.disconnect(); io.disconnect(); model.off('change:passo', mudou); mundo.renderer.dispose(); };
  }
  return { render, webglOK };
})();
export default {
  render(ctx) {
    if (!W3.webglOK()) return __painel2d.render(ctx);
    try { return W3.render(ctx); } catch (e) { console.warn('3D indisponível, usando o 2D:', e); return __painel2d.render(ctx); }
  },
};
