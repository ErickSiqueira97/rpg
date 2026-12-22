// Porta de entrada da Torre Infinita (PR 11): pequena e sempre carregada. A tela em si (torre.js e torre.css) só
// vem quando a aba Torre abre, para não pesar a primeira tela (o molde de rankings-entrada.js).
//   rpgTorre.abrir()   leva à aba Torre e recarrega o estado (a mesa da Torre manda para cá quando a subida nasce)
//   rpgTorre.painel()  leva à aba Torre no painel público
(function () {
  var modulo = null;
  function carregar() {
    modulo = modulo || import("/static/torre.js?v=1");
    return modulo;
  }
  function falhou(erro) {
    modulo = null;
    if (typeof say === "function") say(erro && erro.message ? erro.message : "Não deu para abrir a Torre agora.");
  }

  var aba = document.getElementById("tela-tab-torre");
  var painel = document.getElementById("tela-torre");
  var montando = false;
  var pedido = null;
  function talvezMontar() {
    if (!aba || !painel || aba.getAttribute("aria-selected") !== "true" || montando) return;
    montando = true;
    var opcoes = pedido;
    pedido = null;
    carregar().then(function (m) { return m.montar(painel, opcoes || {}); }).catch(falhou)
      .then(function () { montando = false; });
  }
  if (aba) {
    // A aba pode abrir por toque, por irParaTela() ou pela tela salva da última visita (sem clique).
    new MutationObserver(talvezMontar).observe(aba, { attributes: true, attributeFilter: ["aria-selected"] });
    talvezMontar();
  }
  function ir(opcoes) {
    pedido = opcoes;
    if (typeof window.irParaTela === "function") window.irParaTela("torre");
    if (aba && aba.getAttribute("aria-selected") === "true") talvezMontar();
  }
  window.rpgTorre = {
    abrir: function () { ir({ vista: "subida" }); },
    painel: function () { ir({ vista: "painel" }); },
  };
})();
