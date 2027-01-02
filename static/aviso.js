// Aviso rápido (toast) para as ações com itens: equipar, desequipar, descartar, comprar, usar.
// Aparece no canto (inferior central no celular, superior direito no computador) por ~4 s, com
// role="status" e aria-live="polite" (o leitor de tela lê sem interromper). Esc ou o "x" fecham.
// Fica na camada de cima (popover) para aparecer também sobre a Loja e outras janelas abertas.
(function () {
  const DURACAO = 4000;
  let caixa = null;
  let texto = null;
  let botaoAcao = null;
  let relogio = 0;

  function montar() {
    caixa = document.createElement("div");
    caixa.id = "aviso-rapido";
    caixa.className = "aviso-rapido";
    caixa.setAttribute("role", "status");
    caixa.setAttribute("aria-live", "polite");
    caixa.setAttribute("aria-atomic", "true");
    if ("popover" in caixa) caixa.setAttribute("popover", "manual");
    texto = document.createElement("p");
    texto.className = "aviso-rapido-texto";
    const fechar = document.createElement("button");
    fechar.type = "button";
    fechar.className = "aviso-rapido-fechar";
    fechar.setAttribute("aria-label", "Fechar aviso");
    fechar.title = "Fechar aviso (Esc)";
    const NS = "http://www.w3.org/2000/svg";
    const icone = document.createElementNS(NS, "svg");
    icone.setAttribute("viewBox", "0 0 24 24");
    icone.setAttribute("aria-hidden", "true");
    icone.setAttribute("focusable", "false");
    const traco = document.createElementNS(NS, "path");
    traco.setAttribute("d", "M6 6 L18 18 M18 6 L6 18");
    icone.append(traco);
    fechar.append(icone);
    fechar.addEventListener("click", esconder);
    botaoAcao = document.createElement("button");
    botaoAcao.type = "button";
    botaoAcao.className = "aviso-rapido-acao";
    botaoAcao.hidden = true;
    caixa.append(texto, botaoAcao, fechar);
    caixa.hidden = true;
    document.body.append(caixa);
    // Esc fecha o aviso primeiro (antes de qualquer janela aberta).
    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && caixa && !caixa.hidden) {
        evento.preventDefault();
        evento.stopPropagation();
        esconder();
      }
    }, true);
    caixa.addEventListener("mouseenter", () => clearTimeout(relogio));
    caixa.addEventListener("mouseleave", () => agendar());
    caixa.addEventListener("focusin", () => clearTimeout(relogio));
    caixa.addEventListener("focusout", () => { if (!caixa.hidden && !caixa.matches?.(":hover")) agendar(); });
  }

  function agendar(duracao) {
    clearTimeout(relogio);
    relogio = setTimeout(esconder, duracao || DURACAO);
  }

  function esconder() {
    clearTimeout(relogio);
    if (!caixa || caixa.hidden) return;
    caixa.hidden = true;
    if (caixa.hasAttribute("popover") && caixa.matches(":popover-open")) caixa.hidePopover();
  }

  // O aviso nunca cobre os botões de ação do item (ex.: "Usar" do inventário): se ficar por cima
  // de um deles, vai para o lado oposto da tela (em cima no celular, embaixo no computador).
  const EVITAR = [".inv-det-acoes button", "[data-evitar-aviso]", "body > .barra-superior summary", "body > .barra-superior button:not([hidden])"];

  function cruza(a, b) {
    return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  }

  // Barras de navegação: o aviso nunca fica por cima delas. Embaixo, sobe acima da barra fixa de abas
  // (com a safe area); em cima, desce abaixo da barra do topo (Feedback · Loja · Aparência) quando
  // ela está na tela, e da fileira de abas da missão (Poço · Missão · Mochila · Árvore · Diário; no computador,
  // as abas ficam no topo da coluna da direita, bem onde o aviso aparece).
  const BARRAS_BAIXO = ["#lobby:not([hidden]) .lobby-nav", "[data-barra-fixa-baixo]"];
  const BARRAS_TOPO = ["body > .barra-superior", "#jogo:not([hidden]) .jogo-folhas", "#jogo:not([hidden]) [role=tablist]:has(#tab-missao)"];
  const FOLGA = 8;

  function visivel(el) {
    if (!el || el.hidden || !el.getClientRects || !el.getClientRects().length) return false;
    return typeof getComputedStyle !== "function" || getComputedStyle(el).visibility !== "hidden";
  }

  function posicionar() {
    try { medirBarras(); } catch (e) { /* sem layout (DOM mínimo): fica no lugar padrão do CSS */ }
  }

  function medirBarras() {
    const alto = window.innerHeight || (document.documentElement && document.documentElement.clientHeight) || 0;
    let base = 0;
    BARRAS_BAIXO.forEach((sel) => document.querySelectorAll(sel).forEach((el) => {
      if (!visivel(el) || getComputedStyle(el).position !== "fixed") return;
      const r = el.getBoundingClientRect();
      if (r.bottom >= alto - 2 && r.top < alto) base = Math.max(base, alto - r.top);
    }));
    if (base) caixa.style.setProperty("--aviso-baixo", Math.ceil(base + FOLGA) + "px");
    else caixa.style.removeProperty("--aviso-baixo");
    let topo = 0;
    BARRAS_TOPO.forEach((sel) => document.querySelectorAll(sel).forEach((el) => {
      if (!visivel(el)) return;
      const r = el.getBoundingClientRect();
      // shortcut: só conta a barra na metade de cima da tela; uma fileira rolada para o meio fica de fora.
      if (r.bottom > 0 && r.top < alto / 2) topo = Math.max(topo, r.bottom);
    }));
    if (topo) caixa.style.setProperty("--aviso-topo", Math.ceil(topo + FOLGA) + "px");
    else caixa.style.removeProperty("--aviso-topo");
  }

  function evitarBotoes() {
    posicionar();
    delete caixa.dataset.lado;
    const area = caixa.getBoundingClientRect();
    if (!area || !area.width) return;
    const alvos = EVITAR.flatMap((sel) => Array.from(document.querySelectorAll(sel)))
      .filter((el) => !el.hidden && el.getClientRects().length);
    if (alvos.some((el) => cruza(area, el.getBoundingClientRect()))) caixa.dataset.lado = "oposto";
  }

  // tipo: "ok" (padrão) ou "erro". acao (opcional): {texto, aoClicar}, um botão no aviso
  // (ex.: "Voltar à missão"); com ele, o aviso fica o dobro do tempo.
  function mostrar(mensagem, tipo, acao) {
    const linha = String(mensagem || "").trim();
    if (!linha) return;
    if (!caixa) montar();
    caixa.dataset.tipo = tipo === "erro" ? "erro" : "ok";
    texto.textContent = linha;
    botaoAcao.hidden = !acao;
    botaoAcao.textContent = acao ? acao.texto : "";
    botaoAcao.onclick = acao ? () => { esconder(); acao.aoClicar(); } : null;
    caixa.hidden = false;
    if (caixa.hasAttribute("popover")) {
      // Reabrir põe o aviso acima da janela modal mais nova.
      if (caixa.matches(":popover-open")) caixa.hidePopover();
      caixa.showPopover();
    }
    evitarBotoes();
    // Reinicia a animação de entrada.
    caixa.classList.remove("aviso-rapido-entra");
    void caixa.offsetWidth;
    caixa.classList.add("aviso-rapido-entra");
    agendar(acao ? DURACAO * 2 : DURACAO);
  }

  window.rpgAviso = { mostrar, esconder, DURACAO, evitarBotoes: () => caixa && evitarBotoes() };
})();
