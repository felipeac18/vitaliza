// A carteira em 3D: cada ponto é um assinante. A posição no chão é o score, a pilha é quantos têm aquele score,
// a cor é a decisão da regra e as duas paredes são os cortes (desafio e cupom). Canvas 2D com projeção em perspectiva
// (sem biblioteca): leve no hardware gratuito. Gira devagar sozinho, aceita arrastar e para quando sai da tela.
// model: dados {s: [score em milésimos, -1 = sem score], g: [grupo]}, grupos [{id, rotulo, cor, n}], cortes [{v, rotulo, cor}],
//        destaque (índice do assinante escolhido, -1 = nenhum), rotulo_destaque, altura (px), titulo, sub.
const BINS = 120, FUNDO = 12, LARG = 2.2, PROF = 0.5, TETO = 0.6;
const ease = (t) => 1 - Math.pow(1 - Math.min(Math.max(t, 0), 1), 3);
const br = (v, c = 2) => v.toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });

function montar(D, grupos) {
  const n = D.s.length, ordem = new Map(grupos.map((g, i) => [g.id, i]));
  const porBin = Array.from({ length: BINS + 1 }, () => []);  // o último balde é "sem score"
  for (let i = 0; i < n; i++) porBin[D.s[i] < 0 ? BINS : Math.min(Math.floor(D.s[i] / (TETO * 1000 / BINS)), BINS - 1)].push(i);
  const x = new Float32Array(n), y = new Float32Array(n), z = new Float32Array(n), atraso = new Float32Array(n);
  let maxNivel = 1;
  porBin.forEach((lista, b) => {
    lista.sort((a, c) => ordem.get(D.g[a]) - ordem.get(D.g[c]));
    if (b < BINS) {
      lista.forEach((i, k) => {
        x[i] = (b + 0.5) / BINS * LARG - LARG / 2; z[i] = ((k % FUNDO) + 0.5) / FUNDO * PROF - PROF / 2; y[i] = Math.floor(k / FUNDO);
        atraso[i] = b / BINS * 0.9 + (y[i] % 7) * 0.004; maxNivel = Math.max(maxNivel, y[i]);
      });
    } else {  // bloco à parte: renovação já desligada, sem score
      const COL = 9;
      lista.forEach((i, k) => {
        const camada = Math.floor(k / (COL * FUNDO)), r = k % (COL * FUNDO);
        x[i] = -LARG / 2 - 0.34 + (r % COL) / COL * 0.2; z[i] = (Math.floor(r / COL) + 0.5) / FUNDO * PROF - PROF / 2; y[i] = camada; atraso[i] = 0.05 + camada * 0.01;
      });
    }
  });
  return { n, x, y, z, atraso, maxNivel };
}

function render({ model, el }) {
  const D = model.get("dados"), grupos = model.get("grupos"), cortes = model.get("cortes");
  const cor = new Map(grupos.map((g) => [g.id, g.cor]));
  const P = montar(D, grupos);
  const altura = model.get("altura") || 420;
  el.innerHTML = `<div class="vz3"><div class="vz3-t"><b>${model.get("titulo") || ""}</b><span>${model.get("sub") || ""}</span></div>
    <div class="vz3-c" style="height:${altura}px"><canvas aria-label="Carteira de assinantes em 3D: posição pelo score, cor pela decisão da regra"></canvas><div class="vz3-d">arraste para girar</div></div>
    <div class="vz3-l">${grupos.map((g) => `<button type="button" data-g="${g.id}"><i style="background:${g.cor}"></i>${g.rotulo}<small>${g.n.toLocaleString("pt-BR")}</small></button>`).join("")}</div></div>`;
  const cv = el.querySelector("canvas"), caixa = el.querySelector(".vz3-c"), ctx = cv.getContext("2d");
  const reduz = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let W = 0, H = 0, dpr = 1, yaw = -0.5, alvoYaw = null, arrastando = false, x0 = 0, yaw0 = 0, foco = null, t0 = null, visivel = true, quadro = 0;
  let dest = model.get("destaque"), pulso = 0, bx = 0, by = 0, bz = 0, temB = false;
  const ESC_Y = 0.62 / P.maxNivel;  // a pilha mais alta ocupa 0,62 de altura

  function medir() {
    dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    W = caixa.clientWidth; H = caixa.clientHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + "px"; cv.style.height = H + "px";
  }
  const pitch = 0.36, cp = Math.cos(pitch), sp = Math.sin(pitch);
  function proj(px, py, pz, cy, sy, esc) {
    const X = px * cy - pz * sy, Z = px * sy + pz * cy, Y = py * cp - Z * sp, Z2 = py * sp + Z * cp, f = 3.4 / (3.4 + Z2);
    return [W * (0.535 + (H < 340 ? 0.03 : 0)) + X * f * esc, H * 0.80 - Y * f * esc, f];
  }
  function desenhar(agora) {
    if (t0 === null) t0 = agora;
    const t = reduz ? 9 : (agora - t0) / 1000;
    if (!arrastando && !reduz) yaw = alvoYaw !== null ? yaw + (alvoYaw - yaw) * 0.06 : -0.42 + Math.sin(t * 0.22) * 0.30;
    const cy = Math.cos(yaw), sy = Math.sin(yaw), esc = Math.min(W / 2.95, H / 1.02);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    // chão: régua do score
    ctx.lineWidth = 1; ctx.font = "400 11.5px 'JetBrains Mono', ui-monospace, monospace"; ctx.textAlign = "center";
    const chao = [[-LARG / 2, -PROF / 2], [LARG / 2, -PROF / 2], [LARG / 2, PROF / 2], [-LARG / 2, PROF / 2]].map(([a, b]) => proj(a, 0, b, cy, sy, esc));
    ctx.fillStyle = "rgba(255,255,255,.035)"; ctx.beginPath(); chao.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill();
    for (let v = 0; v <= TETO + 1e-9; v += 0.1) {
      const X = v / TETO * LARG - LARG / 2, a = proj(X, 0, PROF / 2, cy, sy, esc), b = proj(X, 0, PROF / 2 + 0.07, cy, sy, esc);
      ctx.strokeStyle = "rgba(169,184,196,.45)"; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
      ctx.fillStyle = "#A9B8C4"; ctx.fillText(br(v, 1), b[0], b[1] + 14);
    }
    const eixo = proj(0.45, 0, PROF / 2 + 0.2, cy, sy, esc); ctx.fillText("score: chance de sair em 60 dias →", eixo[0], eixo[1] + 22);
    const ss = proj(-LARG / 2 - 0.24, 0, PROF / 2 + 0.07, cy, sy, esc); ctx.fillText("sem score", ss[0], ss[1] + 14);
    // paredes dos cortes
    cortes.forEach((c) => {
      const X = c.v / TETO * LARG - LARG / 2, q = [[-PROF / 2, 0], [PROF / 2, 0], [PROF / 2, 0.72], [-PROF / 2, 0.72]].map(([zz, yy]) => proj(X, yy, zz, cy, sy, esc));
      ctx.fillStyle = c.cor + "22"; ctx.strokeStyle = c.cor; ctx.setLineDash([5, 4]);
      ctx.beginPath(); q.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = c.cor; ctx.textAlign = c.lado === "esq" ? "right" : "left"; ctx.font = "600 12.5px Archivo, sans-serif";
      ctx.fillText(c.rotulo, q[2][0] + (c.lado === "esq" ? -6 : 6), q[2][1] + 4); ctx.textAlign = "center";
    });
    // pontos (de trás para a frente conforme o giro)
    const frente = sy > 0 ? 1 : -1, tam = Math.max(1.6, esc / 250);
    let ultima = "";
    for (let k = 0; k < P.n; k++) {
      const i = frente > 0 ? P.n - 1 - k : k;
      const prog = ease((t - P.atraso[i] * 1.3) / 0.9);
      if (prog <= 0) continue;
      const p = proj(P.x[i], P.y[i] * ESC_Y + (1 - prog) * 0.9, P.z[i], cy, sy, esc), g = D.g[i];
      const c = cor.get(g);
      if (c !== ultima) { ctx.fillStyle = c; ultima = c; }
      ctx.globalAlpha = (foco && foco !== g ? 0.10 : 1) * prog;
      const s = tam * p[2];
      ctx.fillRect(p[0] - s / 2, p[1] - s / 2, s, s);
    }
    ctx.globalAlpha = 1;
    // o cliente escolhido: farol
    if (dest >= 0 && dest < P.n) {
      const ax = P.x[dest], ay = P.y[dest] * ESC_Y, az = P.z[dest];
      if (!temB) { bx = ax; by = ay; bz = az; temB = true; } else { bx += (ax - bx) * 0.12; by += (ay - by) * 0.12; bz += (az - bz) * 0.12; }
      const p = proj(bx, by, bz, cy, sy, esc), topo = proj(bx, 0.86, bz, cy, sy, esc);
      pulso = (pulso + 0.02) % 1;
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(topo[0], topo[1]); ctx.stroke();
      ctx.beginPath(); ctx.arc(p[0], p[1], 5 + pulso * 16, 0, 6.3); ctx.strokeStyle = `rgba(255,255,255,${0.8 * (1 - pulso)})`; ctx.stroke();
      ctx.beginPath(); ctx.arc(p[0], p[1], 5, 0, 6.3); ctx.fillStyle = "#fff"; ctx.fill();
      const rot = model.get("rotulo_destaque") || "este cliente"; ctx.font = "700 13px Archivo, sans-serif";
      const lw = ctx.measureText(rot).width + 20, lx = Math.min(Math.max(topo[0] - lw / 2, 6), W - lw - 6);
      ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.roundRect(lx, topo[1] - 26, lw, 24, 12); ctx.fill();
      ctx.fillStyle = "#0D1B2A"; ctx.textAlign = "left"; ctx.fillText(rot, lx + 10, topo[1] - 9.5); ctx.textAlign = "center";
    }
  }
  function laco(agora) {
    quadro = 0;
    if (!el.isConnected) return;
    desenhar(agora);
    if (visivel && !(reduz && !arrastando)) quadro = requestAnimationFrame(laco);
  }
  const acordar = () => { if (!quadro) quadro = requestAnimationFrame(laco); };
  medir(); acordar();
  new ResizeObserver(() => { medir(); acordar(); }).observe(caixa);
  new IntersectionObserver((es) => { visivel = es[0].isIntersecting; if (visivel) acordar(); }).observe(caixa);
  cv.addEventListener("pointerdown", (e) => { arrastando = true; x0 = e.clientX; yaw0 = yaw; cv.setPointerCapture(e.pointerId); el.querySelector(".vz3-d").style.opacity = 0; acordar(); });
  cv.addEventListener("pointermove", (e) => { if (arrastando) { yaw = Math.max(-1.3, Math.min(1.3, yaw0 + (e.clientX - x0) * 0.006)); acordar(); } });
  const soltar = () => { if (arrastando) { arrastando = false; alvoYaw = yaw; t0 = performance.now() - 9000; } };
  cv.addEventListener("pointerup", soltar); cv.addEventListener("pointercancel", soltar);
  el.querySelectorAll(".vz3-l button").forEach((b) => {
    b.onmouseenter = b.onfocus = () => { foco = b.dataset.g; acordar(); };
    b.onmouseleave = b.onblur = () => { foco = null; acordar(); };
  });
  model.on("change:destaque", () => { dest = model.get("destaque"); acordar(); });
}
export default { render };
