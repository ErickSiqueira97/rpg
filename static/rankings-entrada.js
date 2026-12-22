// Porta de entrada do Painel de Rankings: pequena e sempre carregada. O painel em si (rankings.js e
// rankings.css) só vem quando a aba Rankings abre, para não pesar a primeira tela.
//   rpgRankings.abrirPainel()      leva à aba Rankings
//   rpgRankings.abrirPerfil(nome)  abre o perfil público de alguém (de qualquer tela)
//   rpgRankings.abrirVitrine()     abre "Minha vitrine"
//   rpgRankings.posPartida()       se há partida ranqueada não vista, mostra o pós-partida (pos-partida.js, sob demanda)
(function () {
  var modulo = null;
  function carregar() {
    modulo = modulo || import("/static/rankings.js?v=6");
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

  // Progresso da trilha de recruta no cartão "próximo passo" do topo de Aventuras: "Recruta da Guilda II · 1/3".
  // Abre o painel. Só aparece enquanto a liga é a de Recruta (nas outras, a casa da liga é a aba Rankings), e só busca
  // quando Aventuras aparece na tela (e no máximo uma vez por minuto). A faixa da Guilda do herói saiu em 21/12.
  var pilula = document.getElementById("aventuras-liga");
  var aventuras = document.getElementById("tela-aventuras");
  var hub = document.getElementById("hub");
  var ultimaBusca = 0;
  function atualizarPilula() {
    if (!pilula || typeof api !== "function" || Date.now() - ultimaBusca < 60000) return;
    ultimaBusca = Date.now();
    api("/api/rankings/eu").then(function (eu) {
      var liga = eu && eu.liga;
      pilula.hidden = !(liga && liga.recrutaProtegido);
      if (typeof window.rpgProximoPasso === "function") window.rpgProximoPasso();
      if (pilula.hidden) return;
      var parte = liga.fragmentosPorDivisao ? liga.fragmentos + "/" + liga.fragmentosPorDivisao : liga.fragmentos + " Fragmentos";
      pilula.textContent = liga.posicaoNome + " · " + parte;
      pilula.setAttribute("aria-label", "Liga: " + liga.posicaoNome + ", " + parte + ". Abrir o painel de rankings");
    }).catch(function () { ultimaBusca = 0; });
  }
  // Pós-partida (Fase 2): o cartão do +1/−1 Fragmento. Só baixa o desenho quando o servidor diz que há o que mostrar.
  var posBusca = 0;
  function posPartida() {
    if (typeof api !== "function" || Date.now() - posBusca < 5000) return;
    posBusca = Date.now();
    api("/api/rankings/pos-partida").then(function (d) {
      if (d && d.partidas && d.partidas.length) return import("/static/pos-partida.js?v=4").then(function (m) { ultimaBusca = 0; return m.mostrar(d); });
    }).catch(function () {});
  }

  if (pilula && aventuras && hub && typeof IntersectionObserver === "function") {
    var aVista = function (fazer) {
      return new IntersectionObserver(function (entradas) {
        if (entradas.some(function (e) { return e.isIntersecting; })) fazer();
      });
    };
    aVista(atualizarPilula).observe(aventuras);
    // O pós-partida aparece quando a tela do herói volta à vista (antes era a faixa da Guilda, dentro dela).
    aVista(posPartida).observe(hub);
    pilula.addEventListener("click", function () { if (typeof window.irParaTela === "function") window.irParaTela("rankings"); });
  }

  window.rpgRankings = {
    carregar: carregar,
    abrirPainel: function () { if (typeof window.irParaTela === "function") window.irParaTela("rankings"); },
    abrirPerfil: function (nome) { return carregar().then(function (m) { return m.abrirPerfil(nome); }).catch(falhou); },
    abrirVitrine: function () { return carregar().then(function (m) { return m.abrirVitrine(); }).catch(falhou); },
    posPartida: posPartida,
  };
})();
