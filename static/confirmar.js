// Confirmação para ações que não têm volta (abandonar missão, descartar item, render-se).
// Substitui o window.confirm: botões com verbo ("Abandonar missão" / "Continuar jogando"),
// no estilo da gravura, com Esc = cancelar e o foco devolvido a quem abriu.
// Uso: if (!(await rpgConfirmar({ titulo, texto, confirmar, cancelar }))) return;
(function () {
  let dialogo = null;

  function montar() {
    dialogo = document.createElement("dialog");
    dialogo.className = "gravura perfil confirmar";
    dialogo.setAttribute("aria-labelledby", "confirmar-titulo");
    dialogo.setAttribute("aria-describedby", "confirmar-texto");
    const titulo = document.createElement("h2");
    titulo.id = "confirmar-titulo";
    const texto = document.createElement("p");
    texto.id = "confirmar-texto";
    const acoes = document.createElement("div");
    acoes.className = "confirmar-acoes";
    const sim = document.createElement("button");
    sim.type = "button";
    sim.className = "botao-selo";
    sim.dataset.resposta = "sim";
    const nao = document.createElement("button");
    nao.type = "button";
    nao.className = "botao-secundario";
    nao.dataset.resposta = "nao";
    acoes.append(sim, nao);
    dialogo.append(titulo, texto, acoes);
    document.body.append(dialogo);
  }

  function confirmar(opcoes) {
    if (!dialogo) montar();
    const o = opcoes || {};
    const quemAbriu = document.activeElement;
    dialogo.querySelector("#confirmar-titulo").textContent = o.titulo || "Confirmar";
    dialogo.querySelector("#confirmar-texto").textContent = o.texto || "";
    const sim = dialogo.querySelector('[data-resposta="sim"]');
    const nao = dialogo.querySelector('[data-resposta="nao"]');
    sim.textContent = o.confirmar || "Confirmar";
    // Ação destrutiva (descartar): o "sim" fica com a cor de perigo.
    sim.className = o.perigo ? "botao-perigo" : "botao-selo";
    nao.textContent = o.cancelar || "Voltar";
    // soAviso: só um botão (o "sim"), para avisos que não têm escolha.
    nao.hidden = Boolean(o.soAviso);
    return new Promise((resolver) => {
      let resposta = false;
      const fechar = (valor) => {
        resposta = valor;
        dialogo.close();
      };
      sim.onclick = () => fechar(true);
      nao.onclick = () => fechar(false);
      dialogo.addEventListener(
        "close",
        () => {
          sim.onclick = null;
          nao.onclick = null;
          if (quemAbriu && typeof quemAbriu.focus === "function") quemAbriu.focus();
          resolver(resposta);
        },
        { once: true },
      );
      dialogo.showModal();
      // Foco no "não": quem aperta Enter sem ler não perde nada.
      (o.soAviso ? sim : nao).focus({ preventScroll: true });
      dialogo.scrollTop = 0;
    });
  }

  window.rpgConfirmar = confirmar;
})();
