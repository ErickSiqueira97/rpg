// Aviso de convite para a mesa (o desenho): só baixa quando chega um convite, junto com convite-mesa.css.
// Quem checa os convites a cada 10 s é static/convite-mesa.js, que fica sempre carregado e é pequeno.
// "Agora não (5 min)" conta como recusa: por 5 min ninguém consegue te convidar e o anfitrião lê "não quer jogar agora".
// "Recusar" fecha o convite e o anfitrião lê "pode ser convidado daqui a um tempo" (o servidor confere tudo).
// Usa api(), say() e token do app.js e rpgGrupo do grupo.js.
(function () {
  const BARRAS_BAIXO = ["#lobby:not([hidden]) .lobby-nav", "[data-barra-fixa-baixo]"];
  const BARRA_TOPO = "body > .barra-superior";
  let caixa = null;
  let atual = null;
  let ocupado = false;
  let aoFechar = function () {};

  function el(tag, props, filhos) {
    const n = Object.assign(document.createElement(tag), props || {});
    (filhos || []).forEach((f) => { if (f) n.append(f); });
    return n;
  }

  function montar() {
    caixa = el("section", { id: "convite-mesa", className: "convite-mesa" });
    caixa.setAttribute("aria-labelledby", "convite-mesa-titulo");
    caixa.setAttribute("aria-live", "polite");
    if ("popover" in caixa) caixa.setAttribute("popover", "manual");
    caixa.hidden = true;
    document.body.append(caixa);
  }

  function posicionar() {
    try {
      const alto = window.innerHeight || 0;
      let base = 0;
      BARRAS_BAIXO.forEach((sel) => document.querySelectorAll(sel).forEach((n) => {
        if (n.hidden || !n.getClientRects().length || getComputedStyle(n).position !== "fixed") return;
        const r = n.getBoundingClientRect();
        if (r.bottom >= alto - 2 && r.top < alto) base = Math.max(base, alto - r.top);
      }));
      if (base) caixa.style.setProperty("--convite-baixo", Math.ceil(base + 8) + "px");
      else caixa.style.removeProperty("--convite-baixo");
      const topo = document.querySelector(BARRA_TOPO);
      const r = topo && !topo.hidden && topo.getClientRects().length ? topo.getBoundingClientRect() : null;
      if (r && r.bottom > 0) caixa.style.setProperty("--convite-topo", Math.ceil(r.bottom + 8) + "px");
      else caixa.style.removeProperty("--convite-topo");
    } catch (e) { /* sem layout: fica no lugar padrão do CSS */ }
  }

  function esconder() {
    atual = null;
    if (!caixa || caixa.hidden) return;
    caixa.hidden = true;
    if (caixa.hasAttribute("popover") && caixa.matches(":popover-open")) caixa.hidePopover();
  }

  function botao(texto, classe, aoClicar) {
    const b = el("button", { type: "button", className: classe, textContent: texto });
    b.addEventListener("click", aoClicar);
    return b;
  }

  async function responder(fn) {
    if (ocupado) return;
    ocupado = true;
    caixa.querySelectorAll("button, select").forEach((b) => { b.disabled = true; });
    try { await fn(); } catch (erro) { if (typeof say === "function") say(erro.message); }
    finally {
      ocupado = false;
      if (window.rpgAmigos && rpgAmigos.avisos) rpgAmigos.avisos();
      if (window.rpgGrupo && $grupoVisivel()) rpgGrupo.carregar().catch(() => {});
    }
  }
  function $grupoVisivel() { return document.querySelector("#tela-tab-aventuras[aria-selected=true]") !== null; }

  function mostrar(c, fecharEste) {
    aoFechar = fecharEste || function () {};
    if (!caixa) montar();
    atual = c;
    const titulo = el("p", { id: "convite-mesa-titulo", className: "convite-mesa-titulo" }, [
      // Auditoria de UX (A10): o herói de quem chama, nunca o login da conta.
      el("strong", { textContent: c.anfitriaoNome || "Um herói" }), document.createTextNode(" te chamou para a mesa"),
    ]);
    const meta = el("p", { className: "convite-mesa-meta", textContent: "“" + c.titulo + "”" + (c.rank ? " · rank " + c.rank : "")
      + " · " + c.naMesa + " de " + c.maxJogadores + " na mesa" });
    const fechar = botao("", "convite-mesa-fechar", () => { aoFechar(c); esconder(); });
    fechar.setAttribute("aria-label", "Fechar aviso (o convite fica em Aventuras)");
    fechar.title = "Fechar (o convite fica em Aventuras)";
    fechar.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 6 L18 18 M18 6 L6 18"/></svg>';
    let escolha = null;
    const corpo = [];
    if (c.herois.length > 1) {
      escolha = el("select", { id: "convite-mesa-heroi", className: "convite-mesa-heroi" });
      escolha.append(...c.herois.map((h) => el("option", { value: h.id, textContent: h.nome + " · nível " + h.nivel })));
      corpo.push(el("label", { htmlFor: "convite-mesa-heroi", className: "convite-mesa-rotulo", textContent: "Herói" }), escolha);
    } else if (c.herois.length === 1) {
      corpo.push(el("p", { className: "convite-mesa-meta", textContent: "Você vai com " + c.herois[0].nome + " · nível " + c.herois[0].nivel + "." }));
    } else {
      corpo.push(el("p", { className: "convite-mesa-meta", textContent: "Nenhum herói seu pode entrar nesta mesa ainda." }));
    }
    const aceitar = c.herois.length
      ? botao("Aceitar", "botao-selo", () => responder(async () => {
        const id = escolha ? escolha.value : c.herois[0].id;
        await api("/api/grupos/" + c.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: id }) });
        esconder();
        if (window.rpgGrupo) await rpgGrupo.abrir(c.id);
      }))
      : botao("Ver convite", "botao-selo", () => {
        aoFechar(c);
        esconder();
        irParaAventuras(null, "andamento");
        if (window.rpgGrupo) rpgGrupo.carregar().catch(() => {});
      });
    const recusar = botao("Recusar", "botao-contorno", () => responder(async () => {
      await api("/api/grupos/" + c.id + "/sair", { method: "POST", body: "{}" });
      esconder();
      if (typeof say === "function") say("Convite recusado.");
    }));
    const depois = botao("Agora não (5 min)", "botao-contorno", () => responder(async () => {
      await api("/api/grupos/" + c.id + "/adiar", { method: "POST", body: "{}" });
      esconder();
      if (typeof say === "function") say("Tudo bem. Você não recebe convites para a mesa pelos próximos 5 minutos.");
    }));
    caixa.replaceChildren(
      el("div", { className: "convite-mesa-topo" }, [titulo, fechar]), meta, ...corpo,
      el("div", { className: "convite-mesa-botoes" }, [aceitar, recusar, depois]),
    );
    caixa.hidden = false;
    if (caixa.hasAttribute("popover")) {
      if (caixa.matches(":popover-open")) caixa.hidePopover();
      caixa.showPopover();
    }
    posicionar();
    caixa.classList.remove("convite-mesa-entra");
    void caixa.offsetWidth;
    caixa.classList.add("convite-mesa-entra");
  }

  window.rpgConviteMesaAviso = {
    mostrar,
    esconder,
    posicionar() { if (caixa && !caixa.hidden) posicionar(); },
    atual() { return caixa && !caixa.hidden ? atual : null; },
    ocupado() { return ocupado; },
  };
})();
