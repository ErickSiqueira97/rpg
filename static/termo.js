// Fase 2, item 24: termo de conduta. Carregado tarde (fora da primeira tela).
// rpgTermo.mostrar(termo): só leitura (do cadastro). rpgTermo.pedir(termo, api): bloqueia até aceitar e devolve o
// jogador atualizado pelo servidor (o aceite fica gravado com data e versão).
(function () {
  function montar(termo, aceitar) {
    const dialogo = document.createElement("dialog");
    dialogo.className = "gravura perfil confirmar termo";
    dialogo.setAttribute("aria-labelledby", "termo-titulo");
    const titulo = document.createElement("h2");
    titulo.id = "termo-titulo";
    titulo.textContent = termo.titulo || "Termo de conduta";
    const textos = (termo.texto || []).map((linha) => Object.assign(document.createElement("p"), { textContent: linha }));
    const erro = Object.assign(document.createElement("p"), { className: "auth-erro" });
    erro.setAttribute("role", "alert");
    const acoes = document.createElement("div");
    acoes.className = "confirmar-acoes";
    const botao = Object.assign(document.createElement("button"), {
      type: "button", className: aceitar ? "botao-selo" : "botao-secundario", textContent: aceitar ? "Li e aceito" : "Fechar",
    });
    acoes.append(botao);
    dialogo.append(titulo, ...textos, erro, acoes);
    document.body.append(dialogo);
    return { dialogo, botao, erro };
  }

  function mostrar(termo) {
    const { dialogo, botao } = montar(termo, false);
    botao.addEventListener("click", () => dialogo.close());
    dialogo.addEventListener("close", () => dialogo.remove());
    dialogo.showModal();
  }

  function pedir(termo, api) {
    return new Promise((pronto) => {
      const { dialogo, botao, erro } = montar(termo, true);
      // Sem aceite não há jogo: Esc não fecha.
      dialogo.addEventListener("cancel", (evento) => evento.preventDefault());
      botao.addEventListener("click", async () => {
        botao.disabled = true;
        try {
          const jogador = await api("/api/eu/termo", { method: "POST", body: JSON.stringify({ versao: termo.versao }) });
          dialogo.close();
          dialogo.remove();
          pronto(jogador);
        } catch (falha) {
          erro.textContent = falha.message;
          botao.disabled = false;
        }
      });
      dialogo.showModal();
    });
  }

  window.rpgTermo = { mostrar, pedir };
})();
