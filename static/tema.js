// Tema claro/escuro e tinta (cor do texto e dos destaques). Roda no <head> para não piscar.
// O tema sempre vira um data-theme explícito (seguindo o sistema quando não há escolha salva),
// para que as tintas possam ter uma versão clara e uma escura.
(function () {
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
    botao.textContent = raiz.getAttribute("data-theme") === "dark" ? "☀️ Modo claro" : "🌙 Modo escuro";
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
