// Selo de comemoração: um carimbo curto no alto da tela para o que o jogador conquistou
// (subir de nível, comprar, receber item). Some sozinho; com movimento reduzido só aparece e some.
// Uso: rpgCelebrar("Nível 3", "Ilsa Brasa subiu de nível");
(function () {
  let caixa = null;
  let timer = 0;

  function montar() {
    caixa = document.createElement("div");
    caixa.className = "celebracao";
    caixa.setAttribute("role", "status");
    caixa.setAttribute("aria-live", "polite");
    caixa.hidden = true;
    document.body.append(caixa);
  }

  function celebrar(titulo, detalhe, tipo) {
    if (!caixa) montar();
    clearTimeout(timer);
    const selo = document.createElement("div");
    selo.className = "celebracao-selo";
    selo.dataset.tipo = tipo || "conquista";
    const t = document.createElement("strong");
    t.textContent = titulo;
    selo.append(t);
    if (detalhe) {
      const d = document.createElement("span");
      d.textContent = detalhe;
      selo.append(d);
    }
    caixa.replaceChildren(selo);
    caixa.hidden = false;
    timer = setTimeout(() => { caixa.hidden = true; caixa.replaceChildren(); }, 2800);
  }

  window.rpgCelebrar = celebrar;
})();
