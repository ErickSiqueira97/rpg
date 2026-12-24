// Folha de detalhe (UX5-04): o detalhe de um item de coleção (conquista, criatura do Bestiário, visual
// da Loja...) abre aqui, e não empilhado na lista. No celular é uma folha que sobe de baixo; no computador,
// um painel no meio da tela. Um só fechar (o × redondo, .fechar-x), Esc e toque fora também fecham.
//   rpgFolha.abrir({ titulo, subtitulo, corpo: [Node...], classe, aoFechar })  →  o <dialog>
(function () {
  let dialogo = null;
  let aoFecharAtual = null;
  let quemAbriu = null;

  function montar() {
    if (dialogo) return dialogo;
    dialogo = document.createElement("dialog");
    dialogo.className = "folha-baixo gravura";
    dialogo.setAttribute("aria-labelledby", "folha-baixo-titulo");
    const alca = document.createElement("div");
    alca.className = "folha-baixo-alca";
    alca.setAttribute("aria-hidden", "true");
    const topo = document.createElement("header");
    topo.className = "folha-baixo-topo";
    const textos = document.createElement("div");
    const titulo = document.createElement("h2");
    titulo.id = "folha-baixo-titulo";
    const sub = document.createElement("p");
    sub.className = "folha-baixo-sub";
    textos.append(titulo, sub);
    const fechar = document.createElement("button");
    fechar.type = "button";
    fechar.className = "fechar-x";
    fechar.setAttribute("aria-label", "Fechar detalhe");
    fechar.textContent = "×";
    fechar.addEventListener("click", () => dialogo.close());
    topo.append(textos, fechar);
    const corpo = document.createElement("div");
    corpo.className = "folha-baixo-corpo";
    dialogo.append(alca, topo, corpo);
    // Toque fora (no fundo) fecha.
    dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
    dialogo.addEventListener("close", () => {
      const fn = aoFecharAtual;
      aoFecharAtual = null;
      if (fn) fn();
      if (quemAbriu && quemAbriu.isConnected && quemAbriu.focus) quemAbriu.focus();
      quemAbriu = null;
    });
    document.body.append(dialogo);
    return dialogo;
  }

  function abrir(op) {
    const d = montar();
    const o = op || {};
    if (d.open) d.close();
    quemAbriu = document.activeElement;
    d.className = "folha-baixo gravura" + (o.classe ? " " + o.classe : "");
    d.querySelector("#folha-baixo-titulo").textContent = o.titulo || "";
    const sub = d.querySelector(".folha-baixo-sub");
    sub.textContent = o.subtitulo || "";
    sub.hidden = !o.subtitulo;
    d.querySelector(".folha-baixo-corpo").replaceChildren(...(o.corpo || []).filter(Boolean));
    aoFecharAtual = o.aoFechar || null;
    d.showModal();
    // O <dialog> é um só e guarda a rolagem da abertura anterior. Zera depois do showModal: fechado, o zero não pega.
    d.scrollTop = 0;
    d.querySelector(".fechar-x").focus();
    return d;
  }

  function fechar() { if (dialogo && dialogo.open) dialogo.close(); }

  window.rpgFolha = { abrir, fechar };
})();
