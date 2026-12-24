// Tela de carregamento do jogo (sugestão do Samuel, 22/12): uma só, reaproveitada na abertura e em toda troca de tela
// que busca dados (missão, mesa em grupo, duelo, Loja). O desenho mora no #carregando do index.html e no fim do
// styles.css; aqui fica só quando ela aparece e some.
//
//   rpgCarregando.durante(promessa, { frase, aoEstourar })  -> devolve a mesma promessa
//     A tela só aparece se a espera passar de ATRASO (300 ms): carga instantânea não pisca. Some com fade quando a
//     última espera termina. Passou do TETO (12 s), some sozinha e chama aoEstourar: o jogo mostra o que houver, nunca
//     trava atrás dela.
//   rpgCarregando.abertura(promessa, { aoEstourar })
//     A da abertura: com sessão salva, o tema.js já ligou html[data-abrindo] na primeira pintura (fundo escuro, e o dado
//     e a frase surgem pelo CSS depois de 300 ms). Esta só conta o teto e tira a marca quando o saguão fica pronto.
//   rpgCarregando.esconder()  -> some agora (ex.: um modal precisa da tela, como o termo de conduta)
(function () {
  var ATRASO = 300;
  var TETO = Number(window.RPG_CARREGANDO_TETO) || 12000; // o checador encurta o teto para provar a saída
  var SAIDA = 250;
  var TROCA_FRASE = 3500;
  var EMENDA = 60;
  var FRASES = [
    "O Mestre embaralha os dados…",
    "Acendendo as velas da Guilda…",
    "Desenrolando o mapa sobre a mesa…",
    "O narrador folheia o grimório…",
    "Afiando as lâminas dos heróis…",
    "Os dados rolam no escuro…",
    "Abrindo os portões da cidade…",
    "Contando as runas do cofre…",
  ];
  var raiz = document.documentElement;
  var el = document.getElementById("carregando");
  var fraseEl = document.getElementById("carregando-frase");
  if (!el) return;

  var pendentes = 0;
  var epoca = 0; // sobe quando o teto estoura ou alguém esconde à força: esperas antigas não descontam das novas
  var timerMostra = 0;
  var timerTeto = 0;
  var timerSaida = 0;
  var timerFrase = 0;
  var estourar = [];

  function visivel() {
    return raiz.hasAttribute("data-abrindo") || el.classList.contains("ativo");
  }
  function trocarFrase(fixa) {
    if (!fraseEl) return;
    if (fixa) { fraseEl.textContent = fixa; return; }
    var atual = fraseEl.textContent;
    var opcoes = FRASES.filter(function (f) { return f !== atual; });
    fraseEl.textContent = opcoes[Math.floor(Math.random() * opcoes.length)];
  }
  function armar() {
    clearTimeout(timerTeto);
    timerTeto = setTimeout(estourou, TETO);
    clearInterval(timerFrase);
    timerFrase = setInterval(function () { trocarFrase(); }, TROCA_FRASE);
    document.body.setAttribute("aria-busy", "true");
  }
  function mostrar(frase) {
    clearTimeout(timerSaida);
    el.classList.remove("saindo");
    if (!visivel()) trocarFrase(frase);
    el.classList.add("ativo");
    armar();
  }
  function esconder() {
    clearTimeout(timerMostra);
    clearTimeout(timerTeto);
    clearInterval(timerFrase);
    timerMostra = 0;
    pendentes = 0;
    epoca++;
    estourar = [];
    document.body.removeAttribute("aria-busy");
    if (!visivel()) return;
    el.classList.add("saindo");
    clearTimeout(timerSaida);
    timerSaida = setTimeout(function () {
      el.classList.remove("ativo", "saindo");
      raiz.removeAttribute("data-abrindo");
    }, SAIDA);
  }
  function estourou() {
    var avisar = estourar;
    esconder();
    avisar.forEach(function (fn) { try { fn(); } catch (e) { /* a tela já saiu; o aviso é extra */ } });
  }
  function acompanhar(promessa, opcoes) {
    var minha = epoca;
    pendentes++;
    if (opcoes && typeof opcoes.aoEstourar === "function") estourar.push(opcoes.aoEstourar);
    var fim = function () {
      if (minha !== epoca) return;
      pendentes = Math.max(0, pendentes - 1);
      if (pendentes > 0) return;
      // Um respiro curto antes de sair: esperas encadeadas (baixar a tela do duelo e depois buscar o duelo; abrir a
      // missão e depois buscar o herói) viram uma tela só, sem apagar e acender no meio.
      setTimeout(function () { if (pendentes === 0 && minha === epoca) esconder(); }, EMENDA);
    };
    Promise.resolve(promessa).then(fim, fim);
    return promessa;
  }
  function durante(promessa, opcoes) {
    if (!visivel() && !timerMostra) {
      timerMostra = setTimeout(function () {
        timerMostra = 0;
        if (pendentes > 0) mostrar(opcoes && opcoes.frase);
      }, ATRASO);
    }
    return acompanhar(promessa, opcoes);
  }
  function abertura(promessa, opcoes) {
    if (!raiz.hasAttribute("data-abrindo")) return durante(promessa, opcoes);
    armar();
    return acompanhar(promessa, opcoes);
  }

  window.rpgCarregando = { durante: durante, abertura: abertura, esconder: esconder, visivel: visivel, ATRASO: ATRASO, TETO: TETO };
})();
