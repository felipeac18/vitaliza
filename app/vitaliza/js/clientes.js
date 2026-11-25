// Seletor de cliente (pt-BR): os 3 clientes-fio em destaque + busca e lista paginada dos demais.
// model.dados = {fio: [{id, rotulo, sub}], cols: [...], linhas: [[id, segmento, persona, canal, oferta, acao, risco, msg]]}; model.selecionado (sincronizado com o Python).
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const norm = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function render({ model, el }) {
  const D = model.get("dados");
  const PAG = 6;
  let sel = model.get("selecionado") || "";
  let outro = !!model.get("outro");
  let busca = "", pag = 0;
  const idx = D.linhas.map((l) => norm(l.slice(0, 6).join(" ")));
  el.innerHTML = `<div class="vzl"><div class="vzl-seg" role="group" aria-label="Escolha o cliente"></div><div class="vzl-outro" hidden>
    <div class="vzl-busca"><input type="search" placeholder="Buscar por id, segmento ou persona" aria-label="Buscar cliente"><button type="button" class="vzl-ir">Usar este id</button></div>
    <div class="vzl-lista"></div><div class="vzl-pag"></div></div></div>`;
  const $ = (s) => el.querySelector(s);
  const seg = $(".vzl-seg"), caixa = $(".vzl-outro"), inp = $("input"), lista = $(".vzl-lista"), pagEl = $(".vzl-pag");

  function escolher(id, viaOutro) {
    sel = id; outro = !!viaOutro;
    model.set("selecionado", id); model.set("outro", outro); model.save_changes();
    desenhar();
  }
  function desenhar() {
    seg.innerHTML = "";
    D.fio.forEach((f) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "vzl-b" + (!outro && sel === f.id ? " on" : ""); b.setAttribute("aria-pressed", !outro && sel === f.id);
      b.innerHTML = `${esc(f.rotulo)}<small>${esc(f.sub)}</small>`;
      b.onclick = () => escolher(f.id, false);
      seg.appendChild(b);
    });
    const o = document.createElement("button");
    o.type = "button"; o.className = "vzl-b" + (outro ? " on" : ""); o.setAttribute("aria-pressed", outro);
    o.innerHTML = `Outro cliente<small>buscar por id</small>`;
    o.onclick = () => { outro = true; model.set("outro", true); model.set("selecionado", ""); model.save_changes(); sel = ""; desenhar(); setTimeout(() => inp.focus(), 50); };
    seg.appendChild(o);
    caixa.hidden = !outro;
    if (outro) tabela();
  }
  function tabela() {
    const q = norm(busca).trim();
    const achados = q ? D.linhas.filter((_, i) => idx[i].includes(q)) : D.linhas;
    const total = Math.max(1, Math.ceil(achados.length / PAG));
    pag = Math.min(pag, total - 1);
    const fatia = achados.slice(pag * PAG, pag * PAG + PAG);
    lista.innerHTML = `<table><thead><tr><th>Cliente</th><th>Segmento</th><th>Persona</th><th>Canal</th><th>Oferta</th><th class="n">Score</th><th>Mensagem</th></tr></thead><tbody>${
      fatia.map((l) => `<tr data-id="${esc(l[0])}" tabindex="0" class="${sel === l[0] ? "on" : ""}"><td class="id">${esc(l[0])}</td><td>${esc(l[1])}</td><td>${esc(l[2])}</td><td>${esc(l[3])}</td><td>${esc(l[4])}</td><td class="n">${l[6] == null ? "sem score" : l[6].toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td><td>${l[7] ? "pré-gerada" : "modelo do segmento"}</td></tr>`).join("") ||
      `<tr><td colspan="7" class="vazio">Nenhum cliente com “${esc(busca)}”. Se for um id inteiro, aperte “Usar este id”.</td></tr>`}</tbody></table>`;
    lista.querySelectorAll("tr[data-id]").forEach((tr) => { const f = () => escolher(tr.dataset.id, true); tr.onclick = f; tr.onkeydown = (e) => { if (e.key === "Enter") f(); }; });
    pagEl.innerHTML = `<span>${achados.length.toLocaleString("pt-BR")} clientes · página ${pag + 1} de ${total.toLocaleString("pt-BR")}</span><span><button type="button" data-d="-1" ${pag === 0 ? "disabled" : ""}>‹ Anterior</button><button type="button" data-d="1" ${pag >= total - 1 ? "disabled" : ""}>Próxima ›</button></span>`;
    pagEl.querySelectorAll("button").forEach((b) => (b.onclick = () => { pag += parseInt(b.dataset.d, 10); tabela(); }));
  }
  inp.addEventListener("input", () => { busca = inp.value; pag = 0; tabela(); });
  const usar = () => { const v = inp.value.trim(); if (v) escolher(v, true); };
  $(".vzl-ir").onclick = usar;
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") usar(); });
  desenhar();
}
export default { render };
