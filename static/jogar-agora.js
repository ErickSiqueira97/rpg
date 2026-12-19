// Fase 2, item 25: "Jogar agora". Quem ainda não tem herói escolhe um dos três prontos (um por Via) e, no mesmo
// toque, cai na primeira cena da Prova da Guilda. Carregado tarde (fora da primeira tela).
(function () {
  function no(tag, classe, texto) {
    const el = document.createElement(tag);
    if (classe) el.className = classe;
    if (texto != null) el.textContent = texto;
    return el;
  }

  function estilo() {
    if (document.querySelector('link[href^="/static/onboarding.css"]')) return;
    document.head.append(Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/static/onboarding.css?v=1" }));
  }

  async function montar(caixa, { api, aoComecar }) {
    estilo();
    const dados = await api("/api/herois-prontos");
    const titulo = no("h3", null, "Ou jogue agora com um herói pronto");
    const lista = no("div", "jogar-agora-lista");
    const erro = no("p", "auth-erro");
    erro.setAttribute("role", "alert");
    dados.herois.forEach((heroi) => {
      const botao = no("button", "jogar-agora-heroi");
      botao.type = "button";
      botao.append(no("strong", null, heroi.ficha.nome), no("span", "jogar-agora-via", heroi.via + " · " + heroi.classe),
        no("span", "jogar-agora-resumo", heroi.resumo));
      botao.setAttribute("aria-label", "Jogar agora com " + heroi.ficha.nome + ", " + heroi.classe + " da Via " + heroi.via);
      botao.addEventListener("click", async () => {
        lista.querySelectorAll("button").forEach((b) => { b.disabled = true; });
        erro.textContent = "";
        try {
          const ficha = await api("/api/personagens", { method: "POST", body: JSON.stringify(heroi.ficha) });
          await aoComecar(ficha.id, dados.missao);
        } catch (falha) {
          erro.textContent = falha.message;
          lista.querySelectorAll("button").forEach((b) => { b.disabled = false; });
        }
      });
      lista.append(botao);
    });
    const nota = no("p", "muted", "Ele vira um herói seu como qualquer outro: dá para renomear depois.");
    caixa.replaceChildren(titulo, lista, nota, erro);
    caixa.hidden = false;
  }

  window.rpgJogarAgora = { montar, estilo };
})();
