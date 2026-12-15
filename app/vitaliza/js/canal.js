// Seletor de canal da mensagem (segmentado). model.opcoes = [{id, rotulo, selo}]; model.canal é sincronizado com o Python.
const ICONES = {
  email: '<path d="M3 6h18v12H3z M3 7l9 6 9-6"/>',
  whatsapp: '<path d="M4 20l1.5-4A8 8 0 1 1 8 18.5z"/>',
  push: '<path d="M7 3h10v18H7z M11 18h2"/>',
  ligacao_cs: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
};
function render({ model, el }) {
  const desenhar = () => {
    const atual = model.get("canal");
    el.innerHTML = `<div class="vzk"><div class="vzk-seg" role="group" aria-label="Canal da mensagem">${model.get("opcoes").map((o) =>
      `<button type="button" class="vzk-b${o.id === atual ? " on" : ""}" data-id="${o.id}" aria-pressed="${o.id === atual}"><svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[o.id] || ""}</svg>${o.rotulo}${o.selo ? `<small>${o.selo}</small>` : ""}</button>`).join("")}</div></div>`;
    el.querySelectorAll("button").forEach((b) => (b.onclick = () => { model.set("canal", b.dataset.id); model.save_changes(); desenhar(); }));
  };
  desenhar();
}
export default { render };
