// Porta de entrada do Painel de Rankings: pequena e sempre carregada. O painel em si (rankings.js e
// rankings.css) só vem quando a aba Rankings abre, para não pesar a primeira tela.
//   rpgRankings.abrirPainel()      leva à aba Rankings
//   rpgRankings.abrirPerfil(nome)  abre o perfil público de alguém (de qualquer tela)
//   rpgRankings.abrirVitrine()     abre "Minha vitrine"
(function () {
  var modulo = null;
  function carregar() {
    modulo = modulo || import("/static/rankings.js?v=4");
    return modulo;
  }
  function falhou(erro) {
    modulo = null;
    if (typeof say === "function") say(erro && erro.message ? erro.message : "Não deu para abrir os rankings agora.");
  }

  var aba = document.getElementById("tela-tab-rankings");
  var painel = document.getElementById("tela-rankings");
  var montando = false;
  function talvezMontar() {
    if (!aba || !painel || aba.getAttribute("aria-selected") !== "true" || montando) return;
    montando = true;
    carregar().then(function (m) { return m.montar(painel); }).catch(falhou).then(function () { montando = false; });
  }
  if (aba) {
    // A aba pode abrir por toque, por irParaTela() ou pela tela salva da última visita (sem clique).
    new MutationObserver(talvezMontar).observe(aba, { attributes: true, attributeFilter: ["aria-selected"] });
    talvezMontar();
  }

  // Pílula da liga no hub do herói, ao lado da Guilda: "Guardião das Fendas II · 1/3". Abre o painel.
  // Só busca quando a faixa aparece na tela (e no máximo uma vez por minuto).
  var pilula = document.getElementById("hub-liga");
  var faixa = document.getElementById("guilda-faixa");
  var ultimaBusca = 0;
  function atualizarPilula() {
    if (!pilula || typeof api !== "function" || Date.now() - ultimaBusca < 60000) return;
    ultimaBusca = Date.now();
    api("/api/rankings/eu").then(function (eu) {
      var liga = eu && eu.liga;
      pilula.hidden = !liga;
      if (!liga) return;
      var parte = liga.fragmentosPorDivisao ? liga.fragmentos + "/" + liga.fragmentosPorDivisao : liga.fragmentos + " Fragmentos";
      pilula.textContent = liga.posicaoNome + " · " + parte;
      pilula.setAttribute("aria-label", "Liga: " + liga.posicaoNome + ", " + parte + ". Abrir o painel de rankings");
    }).catch(function () { ultimaBusca = 0; });
  }
  if (pilula && faixa && typeof IntersectionObserver === "function") {
    new IntersectionObserver(function (entradas) {
      if (entradas.some(function (e) { return e.isIntersecting; })) atualizarPilula();
    }).observe(faixa);
    pilula.addEventListener("click", function () { if (typeof window.irParaTela === "function") window.irParaTela("rankings"); });
  }

  window.rpgRankings = {
    carregar: carregar,
    abrirPainel: function () { if (typeof window.irParaTela === "function") window.irParaTela("rankings"); },
    abrirPerfil: function (nome) { return carregar().then(function (m) { return m.abrirPerfil(nome); }).catch(falhou); },
    abrirVitrine: function () { return carregar().then(function (m) { return m.abrirVitrine(); }).catch(falhou); },
  };
})();
