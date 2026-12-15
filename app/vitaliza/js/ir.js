// Botão da capa: abre a aba "Cliente" (clica na aba do marimo, mesmo que ela esteja dentro de um shadow DOM).
function abas(raiz, achadas = []) {
  raiz.querySelectorAll("*").forEach((n) => {
    if (n.getAttribute && n.getAttribute("role") === "tab") achadas.push(n);
    if (n.shadowRoot) abas(n.shadowRoot, achadas);
  });
  return achadas;
}
function render({ model, el }) {
  el.innerHTML = `<div class="vzgo"><button type="button">${model.get("rotulo")}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button></div>`;
  el.querySelector("button").onclick = () => {
    const alvo = abas(document).find((t) => (t.textContent || "").trim() === model.get("aba"));
    if (!alvo) return;
    ["pointerdown", "mousedown", "mouseup", "click"].forEach((tipo) => alvo.dispatchEvent(new MouseEvent(tipo, { bubbles: true, cancelable: true, composed: true, button: 0 })));
    alvo.focus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
}
export default { render };
