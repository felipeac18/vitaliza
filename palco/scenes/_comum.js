/* _comum.js · peças compartilhadas pelas cenas: cores de estado (cor + forma), grupos da carteira, a régua do score. */
(function () {
  const VTZ = window.VTZ, C = VTZ.COR, rgb = VTZ.rgb;
  const mesc = (a, b, k) => [a[0] * k + b[0] * (1 - k), a[1] * k + b[1] * (1 - k), a[2] * k + b[2] * (1 - k)];
  const FUNDO = rgb(C.fundo);
  /* estados do ponto (§2.2): sempre cor + forma */
  VTZ.EST = {
    neutro: { c: rgb(C.neutro), f: 0, t: 0.9 },
    desafio: { c: rgb(C.vital), f: 0, t: 0.9 },
    cupom: { c: rgb(C.sol), f: 0, t: 1.15 },
    silencio: { c: mesc(rgb(C.pulso), FUNDO, 0.75), f: 1, t: 1.05 },
    holdout: { c: rgb(C.neutro), f: 3, t: 0.95 },
    saiu: { c: rgb(C.pulso), f: 0, t: 0.9 },
    apagado: { c: mesc(rgb(C.apagado), FUNDO, 0.7), f: 0, t: 0.8 },
    sem_score: { c: mesc(rgb(C.neutro), FUNDO, 0.7), f: 0, t: 0.85 },
  };
  /* quadro local → mundo (soma a posição da parada) */
  VTZ.noMundo = function (ctx, ...qs) { const o = ctx.origem; for (const q of qs) for (let i = 0; i < q.n; i++) { q.pos[i * 3] += o.x; q.pos[i * 3 + 1] += o.y; q.pos[i * 3 + 2] += o.z; } };
  VTZ.pintar = (q, i, e) => { q.c(i, e.c); q.t(i, e.t, e.f); };

  /* grupos (bits da máscara de corte): 0 P1 contatado · 1 P2 contatado · 2 quieto · 3 R · 4 holdout · 5 não contatar */
  VTZ.grupoCart = function (d) {
    const n = d.n, g = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const a = d.acao[i];
      g[i] = a === 1 ? 4 : a === 2 ? 2 : a === 3 ? 3 : a === 4 ? 5 : d.fila[i] === 0 ? 0 : 1;
      if (d.fila[i] === 3) g[i] = a === 1 ? 4 : 2;
    }
    return g;
  };
  /* estado final de cada assinante pela política (cor = decisão) */
  VTZ.estadoPolitica = function (d, i) {
    const a = d.acao[i];
    if (a === 0) return d.acima_t[i] && d.fila[i] === 0 ? VTZ.EST.cupom : VTZ.EST.desafio;
    if (d.fila[i] === 3 && a === 2) return VTZ.EST.silencio;
    if (a === 1) return VTZ.EST.holdout;
    return VTZ.EST.neutro;
  };

  /* régua do score: x = score (0→0,80, linear); pilha 4 × 6 por 0,01 (altura = pessoas); raias: mensal (frente), anual ativo, parados (atrás); R sem score na baia */
  VTZ.REGUA = { X0: -90, ESC: 380, Z: { 0: 40, 1: 0, 3: -40 }, PASSO: 1.12 };
  VTZ.xScore = (s) => VTZ.REGUA.X0 + s * VTZ.REGUA.ESC;
  VTZ.montarRegua = function (d, afundar) {
    const R = VTZ.REGUA, q = VTZ.Q(d.n), topo = new Float32Array(d.n), raia = new Uint8Array(d.n);
    const por = {}; const baia = [];
    for (let i = 0; i < d.n; i++) {
      const f = d.fila[i];
      if (f === 2 || d.score[i] < 0) { baia.push(i); continue; }
      const b = Math.min(59, Math.floor(d.score[i] * 100)), k = f + ':' + b;
      (por[k] || (por[k] = [])).push(i); raia[i] = f;
    }
    for (const k in por) {
      const [f, b] = k.split(':').map(Number), idx = por[k].sort((a, c) => d.score[a] - d.score[c]);
      idx.forEach((i, j) => {
        const cam = Math.floor(j / 24), r = j % 24;
        const y = 0.6 + cam * R.PASSO - (afundar && f === 3 ? 10 : 0);
        q.p(i, R.X0 + b * 3.8 + (r % 2) * R.PASSO + 0.6, y, R.Z[f] + Math.floor(r / 2) * R.PASSO - 6.2);
        topo[i] = 0.6 + Math.floor((idx.length - 1) / 24) * R.PASSO;
      });
    }
    VTZ.formas.bloco(q, baia, [R.X0 - 58, 0.6, -16], 14, 30, R.PASSO);
    return { q, topo, baia };
  };
  /* contagem acima de um corte, por máscara de grupo (lista ordenada; busca binária) */
  VTZ.contador = function (score, grupo, mask) {
    const v = []; for (let i = 0; i < score.length; i++) if (score[i] >= 0 && (mask >> grupo[i]) & 1) v.push(score[i]);
    v.sort((a, b) => a - b);
    return (c) => { let lo = 0, hi = v.length; while (lo < hi) { const m = (lo + hi) >> 1; if (v[m] < c) lo = m + 1; else hi = m; } return v.length - lo; };
  };
  /* interpolação linear numa série [{x,y}] */
  VTZ.interp = function (arr, kx, ky, x) {
    if (x <= arr[0][kx]) return arr[0][ky];
    for (let i = 1; i < arr.length; i++) if (x <= arr[i][kx]) { const a = arr[i - 1], b = arr[i], u = (x - a[kx]) / (b[kx] - a[kx]); return a[ky] + (b[ky] - a[ky]) * u; }
    return arr[arr.length - 1][ky];
  };
  /* texto de um elemento como função pura do estado */
  VTZ.txt = (el, s) => { if (el && el.__t !== s) { el.__t = s; el.textContent = s; } };
  VTZ.brl = (v) => (v < 0 ? '−' : '+') + 'R$ ' + VTZ.fmtNum(Math.abs(v), { dec: 0 });
  /* progresso de cada passo: u(id) ∈ [0,1] */
  VTZ.passos = function (passos) {
    const m = {}; passos.forEach((p) => (m[p.id] = p));
    return (t, id, ease) => { const p = m[id]; return p ? VTZ.trecho(t, p.ini, p.dur, ease) : 0; };
  };
  VTZ.camMix = function (specs, t, passos) {
    // câmera: em cada passo com .cam, viaja do anterior até o seu em 'viagem' (até 1.400 ms)
    let atual = specs[0], ant = specs[0];
    for (const p of passos) {
      if (!p.cam) continue;
      if (t < p.ini) break;
      ant = atual; atual = p.cam;
      const u = VTZ.trecho(t, p.ini, Math.min(p.dur, 1400), 'viagem');
      if (u < 1) return mixSpec(ant, atual, u);
    }
    return atual;
  };
  function mixSpec(a, b, u) {
    const o = {}; for (const k of ['elev', 'azim', 'dist', 'fov', 'jx', 'jy']) o[k] = VTZ.lerp(a[k] == null ? (k[0] === 'j' ? 0.5 : 32) : a[k], b[k] == null ? (k[0] === 'j' ? 0.5 : 32) : b[k], u);
    o.alvo = [0, 1, 2].map((j) => VTZ.lerp(a.alvo[j], b.alvo[j], u)); return o;
  }
  VTZ.mixSpec = mixSpec;
})();
