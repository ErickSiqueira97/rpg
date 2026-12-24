// Tema claro/escuro e tinta (cor do texto e dos destaques). Roda no <head> para não piscar.
// O tema sempre vira um data-theme explícito (seguindo o sistema quando não há escolha salva),
// para que as tintas possam ter uma versão clara e uma escura.
(function () {
  // Fontes (Fase 4, V; servidas pelo próprio servidor desde o item 2 do plano de 15/12): inseridas por script, o CSS
  // delas não bloqueia a primeira pintura. O texto sai na serifa de reserva (Georgia) e troca quando a fonte chega
  // (font-display: swap). Antes era um <link> no <head>, que segurava a tela até o CSS responder.
  var FONTES = "/static/fontes/fontes.css";
  if (!document.querySelector('link[href^="' + FONTES + '"]')) {
    var fontes = document.createElement("link");
    fontes.rel = "stylesheet";
    fontes.href = FONTES;
    document.head.appendChild(fontes);
  }

  // CSS que só serve depois do login (mapa e mesa): chega com media="print", então não segura a primeira pintura,
  // e vira "all" assim que carrega. A troca fica aqui, e não num onload embutido, porque a CSP não libera script inline.
  // O <link> continua no mesmo lugar do <head>, então a ordem da cascata não muda.
  document.querySelectorAll("link[data-tardio]").forEach(function (l) {
    if (l.sheet) l.media = "all";
    else l.onload = function () { l.media = "all"; };
  });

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

  // Tela de carregamento na abertura (static/carregando.js): com sessão salva, o app vai buscar o jogador, os heróis e o
  // saguão antes da primeira tela útil. A marca liga o fundo escuro do #carregando desde a primeira pintura, para o
  // login não piscar; o dado e a frase só surgem depois de 300 ms (CSS). Sem sessão, o login já é a tela útil.
  if (ler("sessao") || ler("token")) raiz.setAttribute("data-abrindo", "");

  function aplicarTinta(tinta) {
    var valor = TINTAS.indexOf(tinta) >= 0 ? tinta : "sepia";
    raiz.setAttribute("data-tinta", valor);
    gravar(CHAVE_TINTA, valor);
    var seletor = document.getElementById("tinta");
    if (seletor && seletor.value !== valor) seletor.value = valor;
    return valor;
  }
  aplicarTinta(ler(CHAVE_TINTA));

  // Estilo dos Rankings (Aparência > Visual): "liga" (ouro e café, o padrão) ou "classica" (pergaminho).
  // O rankings.css só aplica a paleta da liga quando o <html> não tem data-rk-paleta="classica".
  var CHAVE_PALETA = "rpg-paleta-rankings";
  var PALETAS = ["liga", "classica"];
  function aplicarPaleta(paleta) {
    var valor = PALETAS.indexOf(paleta) >= 0 ? paleta : "liga";
    raiz.setAttribute("data-rk-paleta", valor);
    gravar(CHAVE_PALETA, valor);
    var seletor = document.getElementById("rk-paleta");
    if (seletor && seletor.value !== valor) seletor.value = valor;
    return valor;
  }
  aplicarPaleta(ler(CHAVE_PALETA));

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

  // Abas do painel Aparência (Visual, Dados e som, Voz): uma parte por vez, em vez de uma lista comprida.
  // Setas, Home e End andam entre as abas (padrão WAI-ARIA de abas com ativação automática).
  function abaAparencia(nome, foco) {
    var abas = Array.prototype.slice.call(document.querySelectorAll(".aparencia-abas [role='tab']"));
    var alvo = null;
    abas.forEach(function (aba) {
      var ativa = aba.getAttribute("data-aba") === nome;
      if (ativa) alvo = aba;
      aba.setAttribute("aria-selected", ativa ? "true" : "false");
      aba.tabIndex = ativa ? 0 : -1;
      var painel = document.getElementById(aba.getAttribute("aria-controls"));
      if (painel) painel.hidden = !ativa;
    });
    if (alvo && foco) alvo.focus();
    document.dispatchEvent(new CustomEvent("rpg:aparencia-aba", { detail: { aba: nome } }));
    return Boolean(alvo);
  }
  function ligarAbasAparencia() {
    var lista = document.querySelector(".aparencia-abas");
    if (!lista) return;
    lista.addEventListener("click", function (event) {
      var aba = event.target.closest ? event.target.closest("[role='tab']") : null;
      if (aba) abaAparencia(aba.getAttribute("data-aba"), false);
    });
    lista.addEventListener("keydown", function (event) {
      var abas = Array.prototype.slice.call(lista.querySelectorAll("[role='tab']"));
      var atual = abas.indexOf(document.activeElement);
      if (atual < 0) return;
      var passo = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
      var proxima = null;
      if (passo) proxima = abas[(atual + passo + abas.length) % abas.length];
      else if (event.key === "Home") proxima = abas[0];
      else if (event.key === "End") proxima = abas[abas.length - 1];
      if (!proxima) return;
      event.preventDefault();
      abaAparencia(proxima.getAttribute("data-aba"), true);
    });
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

  window.rpgTema = { aplicarTinta: aplicarTinta, tintas: TINTAS.slice(), aplicarPaleta: aplicarPaleta, abaAparencia: abaAparencia };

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
    ligarAbasAparencia();
    travarFundoComPainel();
    var paleta = document.getElementById("rk-paleta");
    if (paleta) {
      paleta.value = raiz.getAttribute("data-rk-paleta") || "liga";
      paleta.addEventListener("change", function () { aplicarPaleta(paleta.value); });
    }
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
