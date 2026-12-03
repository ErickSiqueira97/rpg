// Modais (criação, loja, feedback, avisos): o foco fica preso dentro do modal aberto.
// O <dialog> aberto com showModal() já deixa o fundo inerte e fecha com Esc; isto completa o
// ciclo do Tab (do último volta ao primeiro, e Shift+Tab do primeiro vai ao último), sem
// deixar o foco escapar para a barra do navegador nem para o fundo.
(function (raiz) {
  const SELETOR = [
    "a[href]", "button:not([disabled])", "input:not([disabled]):not([type=hidden])",
    "select:not([disabled])", "textarea:not([disabled])", "summary", "[tabindex]:not([tabindex='-1'])",
  ].join(",");

  // Para onde o Tab vai. null = deixa o navegador seguir (o próximo está dentro do modal).
  function alvoDoTab(lista, atual, voltando) {
    if (!lista.length) return null;
    const i = lista.indexOf(atual);
    if (i === -1) return voltando ? lista[lista.length - 1] : lista[0];
    if (voltando) return i === 0 ? lista[lista.length - 1] : null;
    return i === lista.length - 1 ? lista[0] : null;
  }

  function visivel(el) {
    if (el.closest("[hidden]")) return false;
    // Conteúdo de <details> fechado não recebe foco (só o <summary>).
    const det = el.closest("details");
    if (det && !det.open && el.tagName !== "SUMMARY" && det.querySelector("summary") !== el) return false;
    return !el.getClientRects || el.getClientRects().length > 0;
  }

  function focaveis(dialogo) {
    return [...dialogo.querySelectorAll(SELETOR)].filter(visivel);
  }

  function modalAberto(doc) {
    const abertos = [...doc.querySelectorAll("dialog[open]")].filter((d) => {
      try { return d.matches(":modal"); } catch (_e) { return true; }
    });
    return abertos[abertos.length - 1] || null;
  }

  function instalar(doc) {
    doc.addEventListener("keydown", (evento) => {
      if (evento.key !== "Tab") return;
      const dialogo = modalAberto(doc);
      if (!dialogo) return;
      const alvo = alvoDoTab(focaveis(dialogo), doc.activeElement, evento.shiftKey);
      if (alvo) {
        evento.preventDefault();
        alvo.focus();
      }
    }, true);
  }

  if (raiz.document) instalar(raiz.document);
  raiz.rpgFocoModal = { alvoDoTab, focaveis, modalAberto };
  if (typeof module !== "undefined" && module.exports) module.exports = { alvoDoTab };
})(typeof window !== "undefined" ? window : globalThis);
