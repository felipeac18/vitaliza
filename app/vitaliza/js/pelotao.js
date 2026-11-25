// Pelotão 2D · "Quem recebe o quê neste ciclo?"
// Cada ponto é um assinante real da carteira de 30/09. Um painel, cinco passos: o movimento é a explicação
// (os mesmos pontos trocam de grupo conforme a regra da política v2 vai sendo aplicada).
// Contrato de dados (o mesmo do widget 3D do palco): model.dados = {n, score[], flags[], publico[]}, model.textos, model.passo.
// flags (bits): 1 contatar · 2 acima de t* · 4 cupom · 8 teste de canal (WhatsApp/CS) · 16 silêncio · 32 holdout · 64 R · 128 não contatar · 256 R contatado (e-mail de religamento, teste E4)

const BIT = { contatar: 1, acima_t: 2, cupom: 4, teste: 8, silencio: 16, holdout: 32, r: 64, nao: 128, r4: 256, pnc: 512, rc: 1024 };
const COR = {  // paleta do palco escuro (DIRECAO_DE_ARTE §2.2)
  fundo: "#0B1622", texto: "#EEF3F1", texto2: "#A9B8C4", vital: "#1FD69B", vitalClaro: "#9BE7D0", vitalEscuro: "#17936F", sol: "#FFD25E", solDim: "#C9A646",
  pulso: "#FF7563", neutro: "#7F93A3", apagado: "#4F6275", holdout: "#C9D6E0",
  rampa: ["#3F566A", "#58748B", "#7F93A3", "#C7A79F", "#FF9E8E", "#FF7563"],
};
const fmt = (v) => new Intl.NumberFormat("pt-BR").format(v);
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

// grupos de cada passo (predicados sobre os bits); a ordem define a posição, `dy` levanta (-) ou afunda (+) o bloco
const excl = (f) => (f & BIT.silencio ? "silencio" : f & BIT.holdout ? "holdout" : f & BIT.rc ? "rc" : f & BIT.r ? "r" : f & BIT.pnc ? "pnc" : f & BIT.nao ? "nao" : f & BIT.r4 ? "r4"
  : f & BIT.acima_t ? "e1" : f & BIT.teste ? "teste" : "padrao");
const PASSOS = {
  score: { grupos: [["todos", () => "todos", 0]] },
  cobertura: { grupos: [["contato", (f) => (f & BIT.r4 ? "r4" : f & BIT.contatar ? "contato" : "fora"), 0], ["r4", null, 0], ["fora", null, 0]] },
  cupom: { grupos: [["contato", (f) => (f & BIT.acima_t ? "e1" : f & BIT.r4 ? "r4" : f & BIT.contatar ? "contato" : "fora"), 0], ["e1", null, -16], ["r4", null, 0], ["fora", null, 0]] },
  testes: { grupos: [["contato", (f) => (f & BIT.teste ? "teste" : f & BIT.r4 ? "r4" : f & BIT.contatar ? "contato" : "fora"), 0], ["teste", null, -16], ["r4", null, 0], ["fora", null, 0]] },
  silencio: { grupos: [["padrao", excl, 0], ["e1", null, -16], ["teste", null, -16], ["r4", null, 0], ["holdout", null, 0], ["silencio", null, 18], ["rc", null, 0], ["r", null, 0], ["pnc", null, 0], ["nao", null, 0]] },
};

function corDe(passo, f, sc, q) {
  if (passo === "score") return sc < 0 ? COR.apagado : COR.rampa[q];
  const contato = f & BIT.contatar;
  const cv = f & BIT.r4 ? COR.vitalClaro : COR.vital;
  if (passo === "cobertura") return contato ? cv : COR.apagado;
  if (passo === "cupom") return f & BIT.cupom ? COR.sol : f & BIT.acima_t ? COR.solDim : contato ? cv : COR.apagado;
  if (passo === "testes") return f & BIT.teste ? COR.texto : f & BIT.cupom ? COR.sol : f & BIT.acima_t ? COR.solDim : contato ? (f & BIT.r4 ? COR.vitalClaro : COR.vitalEscuro) : COR.apagado;
  // silencio (repouso): cor por papel
  if (f & BIT.silencio) return COR.pulso;
  if (f & BIT.holdout) return COR.holdout;
  if (f & BIT.r4) return COR.vitalClaro;
  if (f & BIT.rc) return COR.neutro;
  if (f & (BIT.r | BIT.nao)) return COR.apagado;
  if (f & BIT.cupom) return COR.sol;
  if (f & BIT.acima_t) return COR.solDim;
  if (f & BIT.teste) return COR.texto;
  return COR.vital;
}

function render({ model, el }) {
  const d = model.get("dados");
  const T = model.get("textos");
  const N = d.n;
  const reduz = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.innerHTML = `
    <div class="vzp">
      <div class="vzp-top">
        <div class="vzp-eyebrow"><b>${fmt(N)}</b> assinantes de 30/09 · <span>cada ponto é uma pessoa</span></div>
        <div class="vzp-steps" role="group" aria-label="Passos"></div>
        <button class="vzp-play" type="button" aria-label="Reproduzir os cinco passos">▶ Reproduzir</button>
      </div>
      <div class="vzp-stage"><canvas></canvas><div class="vzp-labels"></div></div>
      <div class="vzp-bottom"><div class="vzp-cap"></div><div class="vzp-leg"></div></div>
    </div>`;
  const $ = (s) => el.querySelector(s);
  const stage = $(".vzp-stage"), cv = $("canvas"), ctx = cv.getContext("2d");
  const labelsEl = $(".vzp-labels"), stepsEl = $(".vzp-steps"), capEl = $(".vzp-cap"), legEl = $(".vzp-leg");
  const ids = T.passos.map((p) => p.id);
  ids.forEach((id, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.id = id;
    b.innerHTML = `<i>${i + 1}</i><span>${T.passos[i].curto}</span>`;
    b.onclick = () => { parar(); ir(id); };
    stepsEl.appendChild(b);
  });

  // ordem por escore (maior primeiro); sem escore (R) no fim. rank 0..1 define o atraso do movimento
  const ordem = Array.from({ length: N }, (_, i) => i).sort((a, b) => d.score[b] - d.score[a]);
  const rank = new Float32Array(N);
  ordem.forEach((idx, r) => (rank[idx] = r / N));
  const comScore = d.score.filter((s) => s >= 0).sort((a, b) => a - b);
  const quant = (s) => { // 6 faixas por quantil do escore
    if (s < 0) return 0;
    let lo = 0, hi = comScore.length;
    while (lo < hi) { const m = (lo + hi) >> 1; comScore[m] < s ? (lo = m + 1) : (hi = m); }
    return Math.min(5, Math.floor((lo / comScore.length) * 6));
  };
  const q = d.score.map(quant);

  let W = 0, H = 0, dpr = 1, pitch = 3.6, rows = 60;
  let X0 = new Float32Array(N), Y0 = new Float32Array(N), X1 = new Float32Array(N), Y1 = new Float32Array(N);
  let C0 = new Array(N).fill(COR.apagado), C1 = new Array(N).fill(COR.apagado);
  let grupo0 = new Array(N).fill(""), grupo1 = new Array(N).fill("");
  let atual = null, anim = null, labelsAtuais = [], timer = null;
  const GAP = 16, TOPO = 56, BASE = 14;

  function montar(id) { // posições e cores do passo `id`
    const cfg = PASSOS[id];
    const membros = {};
    const classif = cfg.grupos[0][1];
    for (let i = 0; i < N; i++) { const g = classif(d.flags[i]); (membros[g] = membros[g] || []).push(i); }
    const xs = new Float32Array(N), ys = new Float32Array(N), gr = new Array(N);
    let x = 0; const lab = [];
    const blocos = cfg.grupos.filter(([g]) => membros[g] && membros[g].length);
    blocos.forEach(([g, , dy], bi) => {
      const lista = membros[g].slice().sort((a, b) => rank[a] - rank[b]);
      const cols = Math.ceil(lista.length / rows);
      lista.forEach((i, k) => { xs[i] = x + Math.floor(k / rows) * pitch; ys[i] = TOPO + (k % rows) * pitch + dy; gr[i] = g; });
      lab.push({ g, x, n: lista.length, w: cols * pitch, dy });
      x += cols * pitch + GAP;
    });
    const total = x - GAP, off = Math.max(0, (W - total) / 2);
    for (let i = 0; i < N; i++) xs[i] += off;
    lab.forEach((l) => (l.x += off));
    const cores = new Array(N);
    for (let i = 0; i < N; i++) cores[i] = corDe(id, d.flags[i], d.score[i], q[i]);
    return { xs, ys, cores, gr, lab };
  }

  function medir() { // pitch único para todos os passos (nada muda de tamanho entre passos)
    W = stage.clientWidth || 900;
    H = Math.max(300, Math.min(380, Math.round(W * 0.36)));
    stage.style.height = H + "px";
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    cv.style.width = W + "px"; cv.style.height = H + "px";
    const util = H - TOPO - BASE - 24;
    for (const p of [4.4, 4.0, 3.7, 3.4, 3.2, 3.0, 2.8, 2.6, 2.4]) {
      const r = Math.floor(util / p);
      let ok = true;
      for (const id of ids) {
        const mem = {}; for (let i = 0; i < N; i++) { const g = PASSOS[id].grupos[0][1](d.flags[i]); mem[g] = (mem[g] || 0) + 1; }
        let w = -GAP; for (const [g] of PASSOS[id].grupos) if (mem[g]) w += Math.ceil(mem[g] / r) * p + GAP;
        if (w > W - 24) { ok = false; break; }
      }
      pitch = p; rows = r;
      if (ok) break;
    }
  }

  function pintar(t) { // t: 0..1 da transição em curso (ou 1 em repouso)
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const s = Math.max(1.6, pitch * 0.74);
    const porCor = new Map();
    for (let i = 0; i < N; i++) {
      const lt = anim ? Math.min(1, Math.max(0, (t - rank[i] * 0.42) / 0.58)) : 1; // atraso por escore
      const e = ease(lt);
      const x = X0[i] + (X1[i] - X0[i]) * e, y = Y0[i] + (Y1[i] - Y0[i]) * e - Math.sin(Math.PI * lt) * (anim ? 7 : 0);
      const cor = lt < 0.5 ? C0[i] : C1[i];
      let arr = porCor.get(cor); if (!arr) porCor.set(cor, (arr = []));
      arr.push(x, y, (lt >= 0.5 ? grupo1[i] : grupo0[i]) === "silencio" ? 1 : 0);
    }
    for (const [cor, arr] of porCor) {
      ctx.fillStyle = cor; ctx.strokeStyle = cor;
      for (let k = 0; k < arr.length; k += 3) {
        if (arr[k + 2]) { ctx.lineWidth = 1; ctx.strokeRect(arr[k] + 0.5, arr[k + 1] + 0.5, s - 1, s - 1); } // silêncio = anel vazado
        else ctx.fillRect(arr[k], arr[k + 1], s, s);
      }
    }
  }

  function rotulos(lab, id) {
    const nomes = { ...T.grupos, ...((T.grupos_por_passo || {})[id] || {}) };
    labelsEl.innerHTML = "";
    const fim = [0, 0, 0]; // borda direita ocupada em cada nível (rótulos estreitos sobem para não se sobrepor)
    lab.forEach((l) => {
      const largo = l.w >= 150;
      const txt = largo ? `<b>${fmt(l.n)}</b> ${nomes[l.g] || l.g}` : `<b>${fmt(l.n)}</b>`;
      const est = largo ? 7 * (String(l.n).length + 1 + (nomes[l.g] || l.g).length) : 9 * String(fmt(l.n)).length + 6;
      let nivel = 0;
      while (nivel < 2 && Math.max(2, l.x) < fim[nivel] + 6) nivel += 1;
      fim[nivel] = Math.max(2, l.x) + est;
      const n = document.createElement("div");
      n.className = "vzp-rot"; n.dataset.g = l.g;
      n.style.left = Math.max(2, l.x) + "px"; n.style.top = TOPO - 28 + l.dy - nivel * 17 + "px";
      n.innerHTML = txt;
      labelsEl.appendChild(n);
      requestAnimationFrame(() => n.classList.add("on"));
    });
    labelsAtuais = lab;
  }

  function legenda(lab, id) {
    const nomes = { ...T.grupos, ...((T.grupos_por_passo || {})[id] || {}) };
    legEl.innerHTML = "";
    if (id === "score") { // a cor é o risco: legenda em degradê, do menor ao maior score
      legEl.innerHTML = `<div class="vzp-grad"><i></i><span><em>${T.escala_menor || "menor risco"}</em><em>${T.escala_maior || "maior risco"}</em></span></div>`;
      return;
    }
    lab.forEach((l) => {
      const amostra = corDe(id, l.g === "todos" ? 0 : { contato: BIT.contatar, fora: 0, e1: BIT.contatar | BIT.acima_t, teste: BIT.contatar | BIT.teste,
        padrao: BIT.contatar, r4: BIT.contatar | BIT.r4, holdout: BIT.holdout, silencio: BIT.silencio, r: BIT.r, rc: BIT.r | BIT.rc, pnc: BIT.nao | BIT.pnc, nao: BIT.nao }[l.g] || 0, 100, 5);
      const it = document.createElement("div");
      it.className = "vzp-it";
      it.innerHTML = `<i class="${l.g === "silencio" ? "anel" : ""}" style="--c:${amostra}"></i><span>${nomes[l.g] || l.g}</span><b>${fmt(l.n)}</b>`;
      legEl.appendChild(it);
    });
  }

  function ir(id, imediato) {
    if (!PASSOS[id]) return;
    medirSeVazio();
    const alvo = montar(id);
    const i0 = ids.indexOf(atual);
    X0 = atual ? X1 : alvo.xs; Y0 = atual ? Y1 : alvo.ys; C0 = atual ? C1 : alvo.cores; grupo0 = atual ? grupo1 : alvo.gr;
    X1 = alvo.xs; Y1 = alvo.ys; C1 = alvo.cores; grupo1 = alvo.gr;
    atual = id;
    const p = T.passos[ids.indexOf(id)];
    capEl.innerHTML = `<div class="vzp-prova">${p.titulo}</div><p>${p.texto}</p>`;
    stepsEl.querySelectorAll("button").forEach((b) => { b.classList.toggle("on", b.dataset.id === id); b.setAttribute("aria-pressed", b.dataset.id === id); });
    rotulos(alvo.lab, id); legenda(alvo.lab, id);
    if (anim) cancelAnimationFrame(anim.raf);
    if (reduz || imediato || i0 < 0) { anim = null; X0 = X1; Y0 = Y1; C0 = C1; grupo0 = grupo1; pintar(1); return; }
    const t0 = performance.now(), dur = 1700;
    anim = { raf: 0 };
    const quadro = (agora) => {
      const t = Math.min(1, (agora - t0) / dur);
      pintar(t);
      if (t < 1) anim.raf = requestAnimationFrame(quadro);
      else { anim = null; X0 = X1; Y0 = Y1; C0 = C1; grupo0 = grupo1; pintar(1); }
    };
    anim.raf = requestAnimationFrame(quadro);
  }

  function medirSeVazio() { if (!W) medir(); }
  function parar() { if (timer) { clearInterval(timer); timer = null; $(".vzp-play").classList.remove("on"); } }
  function tocar() {
    parar();
    $(".vzp-play").classList.add("on");
    let k = 0; ir(ids[0]);
    timer = setInterval(() => { k += 1; if (k >= ids.length) { parar(); return; } ir(ids[k]); }, 3300);
  }
  $(".vzp-play").onclick = () => (timer ? parar() : tocar());

  const ro = new ResizeObserver(() => { if (!stage.clientWidth || Math.abs(stage.clientWidth - W) < 4) return; medir(); if (atual) { const a = atual; atual = null; ir(a, true); } });
  ro.observe(stage);
  medir();
  // abertura: começa no repouso (quem recebe o quê) e a pessoa aperta Reproduzir; com `autoplay`, conta a história uma vez
  ir(model.get("autoplay") ? ids[0] : ids[ids.length - 1], true);
  if (model.get("autoplay") && !reduz) setTimeout(tocar, 700);
  return () => { parar(); ro.disconnect(); };
}
export default { render };
