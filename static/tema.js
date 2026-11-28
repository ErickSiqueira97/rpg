// Tema claro/escuro. Sem escolha salva, segue o sistema. Roda no <head> para não piscar.
(function () {
  var CHAVE = "rpg-tema";
  var raiz = document.documentElement;
  var salvo = null;
  try { salvo = localStorage.getItem(CHAVE); } catch (e) { salvo = null; }
  if (salvo === "dark" || salvo === "light") raiz.setAttribute("data-theme", salvo);

  function atual() {
    var escolhido = raiz.getAttribute("data-theme");
    if (escolhido) return escolhido;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function rotular(botao) {
    botao.textContent = atual() === "dark" ? "☀️ Modo claro" : "🌙 Modo escuro";
  }

  document.addEventListener("DOMContentLoaded", function () {
    var botao = document.getElementById("alternar-tema");
    if (!botao) return;
    rotular(botao);
    botao.addEventListener("click", function () {
      var novo = atual() === "dark" ? "light" : "dark";
      raiz.setAttribute("data-theme", novo);
      try { localStorage.setItem(CHAVE, novo); } catch (e) { /* sem armazenamento: vale só nesta aba */ }
      rotular(botao);
    });
    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      var aoMudar = function () { rotular(botao); };
      if (mq.addEventListener) mq.addEventListener("change", aoMudar);
    }
  });
})();
