// Bestiário (Fase C1): aba do Perfil com as criaturas do Multiverso. O servidor decide o que o jogador já
// encontrou (GET /api/bestiario); a criatura ainda não encontrada chega como { encontrada: false } e aparece
// como "?", sem nome, número nem mundo. Usa api() e say() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }

  // Linha curta do cartão: o que o diferencia na grade (mundo e rank ou nível). Os números ficam só na ficha.
  function linhaCartao(c) {
    return [c.mundo, c.rank ? "rank " + c.rank : c.nivel ? "nível " + c.nivel : ""].filter(Boolean).join(" · ");
  }

  function ficha(c) {
    const linhas = [
      ["PV", String(c.pv)],
      ["CA", String(c.ca)],
      ["Ataque", c.ataque + " para acertar"],
      ["Dano", c.dano],
      ["Resistências", c.resistencias.length ? c.resistencias.join(", ") : "nenhuma"],
      ["Mundo", c.mundo],
      ["Onde aparece", c.onde],
      ["Nível sugerido", c.nivel ? String(c.nivel) : "—"],
    ];
    const dl = el("dl", { className: "bestiario-numeros" });
    linhas.forEach(([rotulo, valor]) => dl.append(el("div", {}, [el("dt", { textContent: rotulo }), el("dd", { textContent: valor })])));
    const topo = el("header", { className: "bestiario-ficha-topo" }, [
      el("h4", { id: "bestiario-ficha-titulo", textContent: c.nome }),
      el("span", { className: "bestiario-selo" + (c.derrotada ? " vencida" : ""), textContent: c.derrotada ? "Vencida" : "Encontrada" }),
    ]);
    return el("article", { className: "bestiario-ficha" }, [topo, dl, c.nota ? el("p", { className: "muted", textContent: c.nota }) : null]);
  }

  let aberta = null;

  function mostrarFicha(painel, c, botao) {
    const alvo = painel.querySelector("#bestiario-ficha");
    painel.querySelectorAll(".bestiario-carta[aria-expanded]").forEach((b) => b.setAttribute("aria-expanded", "false"));
    if (!c || aberta === c.id) {
      aberta = null;
      alvo.replaceChildren();
      alvo.hidden = true;
      return;
    }
    aberta = c.id;
    alvo.replaceChildren(ficha(c));
    alvo.hidden = false;
    botao.setAttribute("aria-expanded", "true");
    alvo.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function cartao(painel, c) {
    if (!c.encontrada) {
      return el("li", {}, [el("div", { className: "bestiario-carta oculta" }, [
        el("span", { className: "bestiario-sigilo", textContent: "?", ariaHidden: "true" }),
        el("span", { className: "bestiario-nome", textContent: "Ainda não encontrada" }),
      ])]);
    }
    const botao = el("button", { type: "button", className: "bestiario-carta" + (c.derrotada ? " vencida" : "") }, [
      el("span", { className: "bestiario-sigilo", textContent: c.nome.replace(/^(o|a)\s+/i, "").charAt(0).toUpperCase(), ariaHidden: "true" }),
      el("span", { className: "bestiario-nome", textContent: c.nome }),
      el("small", { className: "bestiario-linha", textContent: linhaCartao(c) }),
    ]);
    botao.setAttribute("aria-expanded", "false");
    botao.setAttribute("aria-controls", "bestiario-ficha");
    botao.addEventListener("click", () => mostrarFicha(painel, c, botao));
    return el("li", {}, [botao]);
  }

  async function carregar() {
    const painel = $("#perfil-bestiario");
    if (!painel) return;
    try {
      const b = await api("/api/bestiario");
      aberta = null;
      $("#bestiario-conta").textContent = b.encontradas + " de " + b.total + " encontradas";
      const grupos = b.grupos.map((g) => {
        const achadas = g.itens.filter((c) => c.encontrada).length;
        return el("section", { className: "bestiario-grupo" }, [
          el("h4", {}, [document.createTextNode(g.rotulo + " "), el("small", { textContent: achadas + "/" + g.itens.length })]),
          el("ul", { className: "bestiario-grade" }, g.itens.map((c) => cartao(painel, c))),
        ]);
      });
      $("#bestiario-grupos").replaceChildren(...grupos);
      const alvo = $("#bestiario-ficha");
      alvo.replaceChildren();
      alvo.hidden = true;
    } catch (erro) {
      say(erro.message);
    }
  }

  window.rpgBestiario = { carregar };
})();
