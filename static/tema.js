// Tema claro/escuro e tinta (cor do texto e dos destaques). Roda no <head> para não piscar.
// O tema sempre vira um data-theme explícito (seguindo o sistema quando não há escolha salva),
// para que as tintas possam ter uma versão clara e uma escura.
(function () {
  // Fontes do Google (Fase 4, V): inseridas por script, o CSS delas não bloqueia a primeira pintura. O texto sai
  // na serifa de reserva (Georgia) e troca quando a fonte chega (display=swap). Antes era um <link> no <head>,
  // que segurava a tela até o CSS do Google responder.
  var FONTES = "https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=IM+Fell+English+SC&family=IM+Fell+English:ital@0;1&display=swap";
  if (!document.querySelector('link[href^="https://fonts.googleapis.com/css2"]')) {
    var fontes = document.createElement("link");
    fontes.rel = "stylesheet";
    fontes.href = FONTES;
    document.head.appendChild(fontes);
  }

  var CHAVE_TEMA = "rpg-tema";
  var CHAVE_TINTA = "rpg-tinta";
  var TINTAS = ["sepia", "carmim", "violeta", "rosa_antigo"];
  var raiz = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function ler(chave) {
    try { return localStorage.getItem(chave); } catch (e) { return null; }
  }
  function gravar(chave, valor) {
    try { localStorage.setItem(chave, valor); } catch (e) { /* sem armazenamento: vale só nesta aba */ }
  }

  function temaDoSistema() {
    return mq && mq.matches ? "dark" : "light";
  }
  function temaSalvo() {
    var salvo = ler(CHAVE_TEMA);
    return salvo === "dark" || salvo === "light" ? salvo : null;
  }
  raiz.setAttribute("data-theme", temaSalvo() || temaDoSistema());

  function aplicarTinta(tinta) {
    var valor = TINTAS.indexOf(tinta) >= 0 ? tinta : "sepia";
    raiz.setAttribute("data-tinta", valor);
    gravar(CHAVE_TINTA, valor);
    var seletor = document.getElementById("tinta");
    if (seletor && seletor.value !== valor) seletor.value = valor;
    return valor;
  }
  aplicarTinta(ler(CHAVE_TINTA));

  function rotular(botao) {
    botao.textContent = raiz.getAttribute("data-theme") === "dark" ? "Modo claro" : "Modo escuro";
  }

  // Popover "Aparência": fecha com Esc, com clique fora e quando outro painel abre.
  // Sem isso ele ficava aberto por cima do botão "Ficha" e engolia o clique.
  function ligarAparencia() {
    var caixas = Array.prototype.slice.call(document.querySelectorAll("details.aparencia"));
    if (!caixas.length) return;
    function fechar(foco) {
      caixas.forEach(function (caixa) {
        if (!caixa.open) return;
        caixa.open = false;
        if (foco) { var s = caixa.querySelector("summary"); if (s) s.focus(); }
      });
    }
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      var aberta = caixas.some(function (caixa) { return caixa.open; });
      if (!aberta) return;
      fechar(caixas.some(function (caixa) { return caixa.contains(document.activeElement); }));
    });
    // pointerdown (antes do click): o painel já some antes do clique chegar ao botão de baixo.
    document.addEventListener("pointerdown", function (event) {
      caixas.forEach(function (caixa) {
        if (caixa.open && !caixa.contains(event.target)) caixa.open = false;
      });
    }, true);
    // Outro painel abrindo (diálogo, gaveta da ficha, outro <details>): a Aparência fecha.
    document.addEventListener("toggle", function (event) {
      var alvo = event.target;
      if (!alvo || !alvo.open || caixas.indexOf(alvo) >= 0) return;
      if (alvo.tagName === "DIALOG" || (alvo.tagName === "DETAILS" && !caixas.some(function (c) { return c.contains(alvo); }))) fechar(false);
    }, true);
    if (window.MutationObserver) {
      new MutationObserver(function (mudancas) {
        mudancas.forEach(function (m) {
          if (m.target.tagName === "DIALOG" && m.target.open) fechar(false);
        });
      }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["open"] });
    }
  }

  // Ficha aberta (gaveta lateral): a página de trás não rola. O CSS faz isso com :has();
  // esta classe cobre navegadores sem :has().
  function travarFundoComPainel() {
    if (!window.MutationObserver) return;
    function atualizar() {
      var aberta = document.querySelector("dialog.sheet-drawer[open], dialog.tec-folha[open]");
      raiz.classList.toggle("rolagem-travada", Boolean(aberta));
    }
    new MutationObserver(atualizar).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["open"] });
    atualizar();
  }

  window.rpgTema = { aplicarTinta: aplicarTinta, tintas: TINTAS.slice() };

  document.addEventListener("DOMContentLoaded", function () {
    var botao = document.getElementById("alternar-tema");
    if (botao) {
      rotular(botao);
      botao.addEventListener("click", function () {
        var novo = raiz.getAttribute("data-theme") === "dark" ? "light" : "dark";
        raiz.setAttribute("data-theme", novo);
        gravar(CHAVE_TEMA, novo);
        rotular(botao);
      });
      if (mq && mq.addEventListener) {
        mq.addEventListener("change", function () {
          if (!temaSalvo()) raiz.setAttribute("data-theme", temaDoSistema());
          rotular(botao);
        });
      }
    }
    ligarAparencia();
    travarFundoComPainel();
    var seletor = document.getElementById("tinta");
    if (seletor) {
      seletor.value = raiz.getAttribute("data-tinta") || "sepia";
      seletor.addEventListener("change", function () {
        var valor = aplicarTinta(seletor.value);
        document.dispatchEvent(new CustomEvent("rpg:tinta", { detail: { tinta: valor } }));
      });
    }
  });
})();
