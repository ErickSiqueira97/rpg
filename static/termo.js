// Fase 2, item 24: termo de conduta. Carregado tarde (fora da primeira tela).
// rpgTermo.mostrar(termo): só leitura (do cadastro). rpgTermo.pedir(termo, api): bloqueia até aceitar e devolve o
// jogador atualizado pelo servidor (o aceite fica gravado com data e versão).
(function () {
  function montar(termo, aceitar, adiar) {
    const dialogo = document.createElement("dialog");
    // Só leitura (do cadastro): o "Fechar" é um botão comum no pé da folha, não a largura dela (ux.css, cartão 141 a).
    dialogo.className = "gravura perfil confirmar termo" + (aceitar ? "" : " termo-leitura");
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
    // Fase 0 (A1): pedido no meio do jogo, o termo pode ficar para depois; o aviso fixo guarda o caminho de volta.
    let depois = null;
    if (adiar) {
      depois = Object.assign(document.createElement("button"), { type: "button", className: "botao-secundario", textContent: "Agora não" });
      acoes.append(depois);
    }
    dialogo.append(titulo, ...textos, erro, acoes);
    document.body.append(dialogo);
    return { dialogo, botao, erro, depois };
  }

  function mostrar(termo) {
    const { dialogo, botao } = montar(termo, false);
    botao.addEventListener("click", () => dialogo.close());
    dialogo.addEventListener("close", () => dialogo.remove());
    dialogo.showModal();
  }

  // opcoes.adiar (Fase 0, A1): o modal veio de uma ação recusada; "Agora não" e Esc fecham e devolvem null.
  // Sem adiar (o login), sem aceite não há jogo: Esc não fecha.
  function pedir(termo, api, opcoes = {}) {
    return new Promise((pronto) => {
      const { dialogo, botao, erro, depois } = montar(termo, true, opcoes.adiar);
      const desistir = () => { dialogo.close(); dialogo.remove(); pronto(null); };
      dialogo.addEventListener("cancel", (evento) => {
        evento.preventDefault();
        if (opcoes.adiar) desistir();
      });
      if (depois) depois.addEventListener("click", desistir);
      botao.addEventListener("click", async () => {
        // Cartão 198: ocupado, não desabilitado — a folha não muda de cara no meio do aceite (o :disabled liso é do cartão 204).
        if (botao.getAttribute("aria-busy") === "true") return;
        botao.setAttribute("aria-busy", "true");
        try {
          const jogador = await api("/api/eu/termo", { method: "POST", body: JSON.stringify({ versao: termo.versao }) });
          dialogo.close();
          dialogo.remove();
          pronto(jogador);
        } catch (falha) {
          erro.textContent = falha.message;
          botao.removeAttribute("aria-busy");
        }
      });
      dialogo.showModal();
    });
  }

  // Fase 0 (A1): aviso fixo de bloqueio, com o botão que abre o termo. Fica até o aceite.
  function aviso(abrir) {
    let caixa = document.querySelector("#termo-aviso");
    if (!document.querySelector("#termo-aviso-estilo")) {
      // Estilo junto do script tardio: a primeira tela não carrega nada disto.
      const estilo = document.createElement("style");
      estilo.id = "termo-aviso-estilo";
      estilo.textContent = ".termo-aviso{position:fixed;left:50%;bottom:max(0.75rem,env(safe-area-inset-bottom));transform:translateX(-50%);"
        + "z-index:60;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:0.5rem 0.8rem;width:min(30rem,calc(100% - 1.5rem));"
        + "box-sizing:border-box;padding:0.6rem 0.9rem;border:1px solid var(--carmim,#8c1c22);background:var(--papel,#f4ead2);"
        + "color:var(--tinta,#2a1f14);font:var(--fs-sm,0.95rem)/1.35 var(--texto,serif);box-shadow:0 4px 18px rgba(0,0,0,.35)}"
        + ".termo-aviso button{min-height:44px;margin:0}";
      document.head.append(estilo);
    }
    if (!caixa) {
      caixa = document.createElement("div");
      caixa.id = "termo-aviso";
      caixa.className = "termo-aviso";
      caixa.setAttribute("role", "alert");
      const texto = Object.assign(document.createElement("span"), { textContent: "Para jogar, aceite o termo de conduta." });
      const botao = Object.assign(document.createElement("button"), { type: "button", className: "botao-selo", textContent: "Ler e aceitar o termo" });
      caixa.append(texto, botao);
      document.body.append(caixa);
    }
    caixa.querySelector("button").onclick = abrir;
    return caixa;
  }
  function tirarAviso() {
    const caixa = document.querySelector("#termo-aviso");
    if (caixa) caixa.remove();
  }

  window.rpgTermo = { mostrar, pedir, aviso, tirarAviso };
})();
