// Novidades: o "Voltar ao jogo" volta para a tela de onde o jogador veio (cartão 173). Antes era só href="/",
// que recarregava o jogo na tela de Heróis. A CSP não libera script embutido, por isso o arquivo à parte.
// Os links do sumário (#v2026-...) criam entradas no histórico: a profundidade fica no history.state, e o
// voltar pula todas elas de uma vez. Aberta direto (link colado, aba nova), a página segue o href="/" de sempre.
(function () {
  var link = document.getElementById("voltar-jogo");
  if (!link || !window.history || !history.replaceState) return;

  function profundidade() {
    var s = history.state;
    return s && typeof s.rpgNovidades === "number" ? s.rpgNovidades : null;
  }

  var atual = profundidade();
  if (atual === null) {
    atual = 0;
    history.replaceState({ rpgNovidades: 0 }, "");
  }

  window.addEventListener("hashchange", function () {
    var p = profundidade();
    if (p === null) {
      atual += 1;
      history.replaceState({ rpgNovidades: atual }, "");
    } else {
      atual = p;
    }
  });

  function veioDoJogo() {
    try {
      return !!document.referrer && new URL(document.referrer).origin === location.origin;
    } catch (e) {
      return false;
    }
  }

  link.addEventListener("click", function (ev) {
    if (!veioDoJogo() || history.length <= atual + 1) return;
    ev.preventDefault();
    history.go(-(atual + 1));
  });
})();
