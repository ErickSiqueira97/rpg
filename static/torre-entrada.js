// Porta de entrada da Torre Infinita: pequena e sempre carregada. A tela em si (torre.js e torre.css) só vem quando a
// aba Torre do lobby abre, para não pesar a primeira tela (o molde de rankings-entrada.js).
(function () {
  var modulo = null;
  var aba = document.getElementById("tela-tab-torre");
  var painel = document.getElementById("tela-torre");
  var montando = false;
  function talvezMontar() {
    if (!aba || !painel || aba.getAttribute("aria-selected") !== "true" || montando) return;
    montando = true;
    modulo = modulo || import("/static/torre.js?v=1");
    modulo.then(function (m) { return m.montar(painel); }).catch(function (erro) {
      modulo = null;
      if (typeof say === "function") say(erro && erro.message ? erro.message : "Não deu para abrir a Torre agora.");
    }).then(function () { montando = false; });
  }
  // A volta do andar-dungeon (app.js) remonta a aba já selecionada: o MutationObserver não dispara sem mudança.
  window.rpgTorreMontar = talvezMontar;
  if (aba) {
    // A aba pode abrir por toque, por irParaTela() ou pela tela salva da última visita (sem clique).
    new MutationObserver(talvezMontar).observe(aba, { attributes: true, attributeFilter: ["aria-selected"] });
    talvezMontar();
  }
})();
