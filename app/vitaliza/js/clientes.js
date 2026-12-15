// Seletor de cliente (pt-BR): três clientes em destaque, busca, filtros por decisão, sorteio e cartões paginados.
// model.dados = {fio: [{id, rotulo, sub, score, decisao}], linhas: [[id, segmento, persona, plano, decisao, score, tom]], filtros: [[chave, rótulo]]}
// model.selecionado é sincronizado com o Python (o modelo re-pontua o cliente escolhido).
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const norm = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const fmt = (v) => (v == null ? "—" : v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const cor = (v) => (v == null ? "#8A939C" : v >= 0.3 ? "#C43B15" : v >= 0.1 ? "#D99A00" : "#00876A");
const barra = (v) => `<span class="vzl-bar"><i style="width:${v == null ? 0 : Math.min(v / 0.6, 1) * 100}%;background:${cor(v)}"></i></span>`;

function render({ model, el }) {
  const D = model.get("dados");
  const PAG = 8;
  let sel = model.get("selecionado") || "";
  let busca = "", filtro = "todos", pag = 0;
  const idx = D.linhas.map((l) => norm(l.slice(0, 5).join(" ")));
  el.innerHTML = `<div class="vzl">
    <div class="vzl-h"><span>Clientes em destaque</span><small>três histórias que mostram as três decisões da regra</small></div>
    <div class="vzl-fio"></div>
    <div class="vzl-h"><span>Ou escolha qualquer assinante</span><small class="vzl-cont"></small></div>
    <div class="vzl-tools"><div class="vzl-busca"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
      <input type="search" placeholder="Buscar por id, segmento ou persona" aria-label="Buscar cliente"></div>
      <button type="button" class="vzl-dado" title="Escolhe um assinante ao acaso entre os filtrados"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="9" cy="9" r="1.2"/><circle cx="15" cy="15" r="1.2"/><circle cx="15" cy="9" r="1.2"/><circle cx="9" cy="15" r="1.2"/></svg>Sortear um cliente</button></div>
    <div class="vzl-filtros" role="group" aria-label="Filtrar pela decisão da regra"></div>
    <div class="vzl-grade"></div><div class="vzl-pag"></div></div>`;
  const $ = (s) => el.querySelector(s);
  const fioEl = $(".vzl-fio"), filtrosEl = $(".vzl-filtros"), grade = $(".vzl-grade"), pagEl = $(".vzl-pag"), inp = $("input"), cont = $(".vzl-cont");

  function escolher(id) {
    sel = id;
    model.set("selecionado", id); model.save_changes();
    desenhar();
  }
  function achados() {
    const q = norm(busca).trim();
    return D.linhas.filter((l, i) => (filtro === "todos" || l[6] === filtro) && (!q || idx[i].includes(q)));
  }
  function desenhar() {
    fioEl.innerHTML = D.fio.map((f) => `<button type="button" class="vzl-f${sel === f.id ? " on" : ""}" data-id="${esc(f.id)}" aria-pressed="${sel === f.id}">
      <span class="vzl-f-k">${esc(f.rotulo)}</span><b>${esc(f.titulo)}</b><span class="vzl-f-s">${esc(f.sub)}</span>
      <span class="vzl-f-r">${barra(f.score)}<em style="color:${cor(f.score)}">${f.score == null ? "sem score" : "score " + fmt(f.score)}</em></span></button>`).join("");
    fioEl.querySelectorAll("button").forEach((b) => (b.onclick = () => escolher(b.dataset.id)));
    filtrosEl.innerHTML = D.filtros.map(([k, r, n]) => `<button type="button" class="vzl-chip${filtro === k ? " on" : ""}" data-k="${k}" aria-pressed="${filtro === k}">${esc(r)}<small>${n.toLocaleString("pt-BR")}</small></button>`).join("");
    filtrosEl.querySelectorAll("button").forEach((b) => (b.onclick = () => { filtro = b.dataset.k; pag = 0; desenhar(); }));
    const ach = achados();
    const total = Math.max(1, Math.ceil(ach.length / PAG));
    pag = Math.min(pag, total - 1);
    cont.textContent = `${ach.length.toLocaleString("pt-BR")} na lista, do maior risco ao menor`;
    grade.innerHTML = ach.slice(pag * PAG, pag * PAG + PAG).map((l) => `<button type="button" class="vzl-c${sel === l[0] ? " on" : ""}" data-id="${esc(l[0])}" aria-pressed="${sel === l[0]}">
      <span class="vzl-c-id">${esc(l[0])}</span><b>${esc(l[1])}</b><span class="vzl-c-s">${esc(l[2])} · ${esc(l[3])}</span>
      <span class="vzl-c-r">${barra(l[5])}<em style="color:${cor(l[5])}">${l[5] == null ? "sem score" : fmt(l[5])}</em></span>
      <span class="vzl-c-d t-${l[6]}">${esc(l[4])}</span></button>`).join("") ||
      `<div class="vzl-vazio">Nenhum assinante com “${esc(busca)}” neste filtro. Se for um id completo (começa com u_), aperte Enter.</div>`;
    grade.querySelectorAll("button").forEach((b) => (b.onclick = () => escolher(b.dataset.id)));
    pagEl.innerHTML = `<span>página ${pag + 1} de ${total.toLocaleString("pt-BR")}</span><span><button type="button" data-d="-1" ${pag === 0 ? "disabled" : ""}>‹ Anterior</button><button type="button" data-d="1" ${pag >= total - 1 ? "disabled" : ""}>Próxima ›</button></span>`;
    pagEl.querySelectorAll("button").forEach((b) => (b.onclick = () => { pag += parseInt(b.dataset.d, 10); desenhar(); }));
  }
  inp.addEventListener("input", () => { busca = inp.value; pag = 0; desenhar(); });
  inp.addEventListener("keydown", (e) => { const v = inp.value.trim(); if (e.key === "Enter" && /^u_/.test(v)) escolher(v); });
  $(".vzl-dado").onclick = () => { const a = achados(); if (a.length) { const i = Math.floor(Math.random() * a.length); pag = Math.floor(i / PAG); escolher(a[i][0]); } };
  desenhar();
}
export default { render };
