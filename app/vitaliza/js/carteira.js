// A carteira inteira num gráfico plano: cada quadradinho é um assinante. Da esquerda para a direita cresce o score
// (chance de sair em 60 dias); a altura da coluna é quantos assinantes têm aquele score; a cor é a decisão da regra;
// as duas linhas tracejadas são os cortes (desafio e cupom). Desenha uma vez e só redesenha quando algo muda:
// nada gira nem pisca. Passar o mouse numa coluna mostra a faixa de score e quantos estão nela.
// model: dados {s: [score em milésimos, -1 = sem score], g: [grupo]}, grupos [{id, rotulo, cor, n}], cortes [{v, rotulo, cor}],
//        destaque (índice do assinante escolhido, -1 = nenhum), rotulo_destaque, altura (px), titulo, sub.
const BINS = 120, TETO = 0.6;
const ease = (t) => 1 - Math.pow(1 - Math.min(Math.max(t, 0), 1), 3);
const br = (v, c = 2) => v.toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const binDe = (s) => (s < 0 ? BINS : Math.min(Math.floor(s / (TETO * 1000 / BINS)), BINS - 1));

function montar(D, grupos) {
  const ordem = new Map(grupos.map((g, i) => [g.id, i]));
  const bins = Array.from({ length: BINS + 1 }, () => []);  // o último balde é "sem score"
  for (let i = 0; i < D.s.length; i++) bins[binDe(D.s[i])].push(i);
  bins.forEach((l) => l.sort((a, c) => ordem.get(D.g[a]) - ordem.get(D.g[c])));
  return { bins, max: Math.max(...bins.slice(0, BINS).map((l) => l.length), 1) };
}

function render({ model, el }) {
  const D = model.get("dados"), grupos = model.get("grupos"), cortes = model.get("cortes");
  const cor = new Map(grupos.map((g) => [g.id, g.cor]));
  const P = montar(D, grupos);
  const altura = model.get("altura") || 420;
  el.innerHTML = `<div class="vzc"><div class="vzc-t"><b>${model.get("titulo") || ""}</b><span>${model.get("sub") || ""}</span></div>
    <div class="vzc-c" style="height:${altura}px"><canvas role="img" aria-label="Carteira de assinantes: colunas pelo score, cor pela decisão da regra"></canvas><div class="vzc-dica" hidden></div></div>
    <div class="vzc-l">${grupos.map((g) => `<button type="button" data-g="${g.id}"><i style="background:${g.cor}"></i>${g.rotulo}<small>${g.n.toLocaleString("pt-BR")}</small></button>`).join("")}</div></div>`;
  const cv = el.querySelector("canvas"), caixa = el.querySelector(".vzc-c"), dica = el.querySelector(".vzc-dica"), ctx = cv.getContext("2d");
  const reduz = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let W = 0, H = 0, dpr = 1, foco = null, binFoco = -1, t0 = null, quadro = 0, G = null;

  function medir() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = caixa.clientWidth; H = caixa.clientHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + "px"; cv.style.height = H + "px";
    // geometria: um bloco estreito "sem score" à esquerda, depois a régua do score
    const esq = 8, blocoSem = Math.max(34, Math.round(W * 0.045)), vao = 44, dir = 10, topo = 46, base = H - 44;
    const x0 = esq + blocoSem + vao, passo = Math.max(3, Math.floor((W - x0 - dir) / BINS)), hPlot = base - topo;
    let K = 1;  // quadradinhos por linha em cada coluna: o menor número que faz a coluna mais alta caber
    while (K < passo && Math.ceil(P.max / K) * (passo / K) > hPlot) K++;
    const lado = passo / K, colSem = Math.max(1, Math.round(blocoSem / lado));
    G = { esq, blocoSem, x0, passo, base, topo, hPlot, K, lado, colSem, fim: x0 + passo * BINS };
  }
  const xScore = (v) => G.x0 + (v / TETO) * G.passo * BINS;

  function coluna(lista, x, larguraCols, prog) {
    const s = G.lado, mostra = Math.ceil(lista.length * prog), t = Math.max(1, s - (s >= 3 ? 1 : 0.5));
    let ultima = "";
    for (let k = 0; k < mostra; k++) {
      const g = D.g[lista[k]], c = cor.get(g);
      if (c !== ultima) { ctx.fillStyle = c; ctx.globalAlpha = foco && foco !== g ? 0.12 : 1; ultima = c; }
      ctx.fillRect(x + (k % larguraCols) * s, G.base - (Math.floor(k / larguraCols) + 1) * s, t, t);
    }
    ctx.globalAlpha = 1;
  }

  function desenhar(agora) {
    if (t0 === null) t0 = agora;
    const prog = reduz ? 1 : ease((agora - t0) / 900);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    // régua
    ctx.strokeStyle = "#D5DDE3"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(G.x0, G.base + 0.5); ctx.lineTo(G.fim, G.base + 0.5); ctx.moveTo(G.esq, G.base + 0.5); ctx.lineTo(G.esq + G.blocoSem, G.base + 0.5); ctx.stroke();
    ctx.font = "400 11.5px 'JetBrains Mono', ui-monospace, monospace"; ctx.fillStyle = "#5C6B78"; ctx.textAlign = "center";
    for (let v = 0; v <= TETO + 1e-9; v += 0.1) { const x = Math.round(xScore(v)) + 0.5; ctx.beginPath(); ctx.moveTo(x, G.base); ctx.lineTo(x, G.base + 5); ctx.stroke(); ctx.fillText(br(v, 1), x, G.base + 19); }
    ctx.fillText("sem score", G.esq + G.blocoSem / 2 + 8, G.base + 19);
    ctx.textAlign = "right"; ctx.font = "500 12px Archivo, sans-serif"; ctx.fillText("score: chance de sair em 60 dias →", G.fim, G.base + 38);
    // faixa em destaque (mouse)
    if (binFoco >= 0) { ctx.fillStyle = "rgba(13,27,42,.06)"; const bx = binFoco === BINS ? G.esq : G.x0 + binFoco * G.passo; ctx.fillRect(bx, G.topo - 6, binFoco === BINS ? G.blocoSem : G.passo, G.base - G.topo + 6); }
    // colunas
    for (let b = 0; b < BINS; b++) if (P.bins[b].length) coluna(P.bins[b], G.x0 + b * G.passo, G.K, prog);
    coluna(P.bins[BINS], G.esq, G.colSem, prog);
    // cortes
    cortes.forEach((c, i) => {
      const x = Math.round(xScore(c.v)) + 0.5;
      ctx.strokeStyle = c.borda || c.cor; ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]); ctx.beginPath(); ctx.moveTo(x, G.topo - 14 + i * 20); ctx.lineTo(x, G.base); ctx.stroke(); ctx.setLineDash([]);
      ctx.font = "700 12.5px Archivo, sans-serif"; ctx.fillStyle = c.texto || c.cor; ctx.textAlign = "left"; ctx.fillText(c.rotulo, x + 7, G.topo - 6 + i * 20);
    });
    // o cliente escolhido
    const dest = model.get("destaque");
    if (dest >= 0 && dest < D.s.length) {
      const b = binDe(D.s[dest]), lista = P.bins[b], k = Math.max(lista.indexOf(dest), 0), cols = b === BINS ? G.colSem : G.K;
      const px = (b === BINS ? G.esq : G.x0 + b * G.passo) + (k % cols + 0.5) * G.lado, py = G.base - (Math.floor(k / cols) + 0.5) * G.lado;
      const rot = model.get("rotulo_destaque") || "este cliente"; ctx.font = "700 13px Archivo, sans-serif";
      const lw = ctx.measureText(rot).width + 22, ly = Math.max(py - 44, 4), lx = Math.min(Math.max(px - lw / 2, 4), W - lw - 4);
      ctx.strokeStyle = "#0D1B2A"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(px, py - 8); ctx.lineTo(px, ly + 24); ctx.stroke();
      ctx.beginPath(); ctx.arc(px, py, 7, 0, 6.3); ctx.fillStyle = "#fff"; ctx.fill(); ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = "#0D1B2A"; ctx.beginPath(); ctx.roundRect(lx, ly, lw, 25, 12.5); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.textAlign = "left"; ctx.fillText(rot, lx + 11, ly + 17);
    }
    return prog < 1;
  }
  function laco(agora) { quadro = 0; if (!el.isConnected || !W) return; if (desenhar(agora)) quadro = requestAnimationFrame(laco); }
  const pintar = () => { if (!quadro) quadro = requestAnimationFrame(laco); };
  medir(); pintar();
  new ResizeObserver(() => { medir(); pintar(); }).observe(caixa);
  cv.addEventListener("pointermove", (e) => {
    const r = cv.getBoundingClientRect(), x = e.clientX - r.left;
    const b = x >= G.esq && x <= G.esq + G.blocoSem ? BINS : x >= G.x0 && x < G.fim ? Math.floor((x - G.x0) / G.passo) : -1;
    if (b !== binFoco) { binFoco = b; pintar(); }
    if (b < 0) { dica.hidden = true; return; }
    const n = P.bins[b].length, larg = TETO / BINS;
    dica.innerHTML = b === BINS ? `<b>${n.toLocaleString("pt-BR")}</b> sem score (renovação já desligada)` : `score ${br(b * larg, 3)} a ${br((b + 1) * larg, 3)} · <b>${n.toLocaleString("pt-BR")}</b> ${n === 1 ? "assinante" : "assinantes"}`;
    dica.hidden = false; dica.style.left = Math.min(Math.max(x + 12, 4), W - 250) + "px"; dica.style.top = Math.max(e.clientY - r.top - 34, 2) + "px";
  });
  cv.addEventListener("pointerleave", () => { binFoco = -1; dica.hidden = true; pintar(); });
  el.querySelectorAll(".vzc-l button").forEach((b) => {
    b.onmouseenter = b.onfocus = () => { foco = b.dataset.g; pintar(); };
    b.onmouseleave = b.onblur = () => { foco = null; pintar(); };
  });
  model.on("change:destaque", pintar); model.on("change:rotulo_destaque", pintar);
}
export default { render };
