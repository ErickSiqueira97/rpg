// Carrossel horizontal de cartões (as ligas dos Rankings) e o cartão de aventura (carta), usado em Aventuras: um cartão grande no centro,
// os vizinhos cortados nas bordas, arrastar para o lado (dedo nativo; mouse com clique e arraste),
// setas, bolinhas e teclado (setas, Home, End). Regras: docs/ux/carrossel.md.
// O carrossel só mostra: ordem e estado vêm do que o servidor já decide (rank, liberada, atos).
// API: window.rpgCarrossel
//   .montar(host, { rotulo, itens: [{ elemento, titulo }], inicio, aoMudar(i) }) -> { ir(i, suave), atual(), raiz }
//   .ordenar(itens)                     itens { rank, status, nivel, ordem } do mais fraco ao mais forte
//   .indiceInicial(itensOrdenados, rankHeroi)
//   .carta({ titulo, status, rank, rankMinimo, faltam, numeros, linha | linhas, acao, detalhes, ... }) -> <article>
//   .acessoRank(guildaDaFicha, rankMinimo)  { liberada, faltam }: a mesma conta de app/guilda.acesso
//   .textoDaTrava(rank, rankMinimo, tipo)  a linha do cadeado ("Missão B · liberada no rank C")
//   .motivoDaTrava(rank, rankMinimo, tipo, faltam)  { titulo, faltam }: o motivo verdadeiro no título (cartão 365)
(function () {
  var RANKS = ["E", "D", "C", "B", "A", "S"];
  var STATUS = ["disponivel", "andamento", "concluida", "bloqueada"];
  var ROTULO_STATUS = { disponivel: "Disponível", andamento: "Em andamento", concluida: "Concluída", bloqueada: "Bloqueada" };

  function posicaoRank(rank) {
    var i = RANKS.indexOf(rank);
    return i < 0 ? 0 : i; // sem rank no payload: entra como E (o selo não aparece)
  }

  // Rank E→S; dentro do rank: disponível, em andamento, concluída, bloqueada; depois nível e a ordem do catálogo.
  function ordenar(itens) {
    return itens.map(function (item, i) { return { item: item, i: i }; }).sort(function (a, b) {
      var x = a.item, y = b.item;
      return (posicaoRank(x.rank) - posicaoRank(y.rank))
        || (STATUS.indexOf(x.status) - STATUS.indexOf(y.status))
        || ((x.nivel || 0) - (y.nivel || 0))
        || ((x.ordem != null ? x.ordem : a.i) - (y.ordem != null ? y.ordem : b.i));
    }).map(function (par) { return par.item; });
  }

  // Abre no primeiro disponível do rank do herói; senão no primeiro disponível; senão no primeiro em andamento; senão 0.
  function indiceInicial(itens, rankHeroi) {
    function achar(teste) { for (var i = 0; i < itens.length; i++) if (teste(itens[i])) return i; return -1; }
    var i = RANKS.indexOf(rankHeroi) >= 0 ? achar(function (x) { return x.status === "disponivel" && x.rank === rankHeroi; }) : -1;
    if (i < 0) i = achar(function (x) { return x.status === "disponivel"; });
    if (i < 0) i = achar(function (x) { return x.status === "andamento"; });
    return i < 0 ? 0 : i;
  }

  // Se o herói pode abrir uma história em grupo pelo rank, com a régua única do servidor (app/guilda.acesso):
  // sem rank, fechada (o portão só abre a primeira missão e a Prova, que não são campanhas); com rank, sem
  // rank mínimo livre, senão compara o rank. Herói antigo não é exceção. O servidor segue juiz (e só ele
  // sabe da conta ADM).
  function acessoRank(guilda, rankMinimo) {
    var livre = { liberada: true, faltam: [] };
    var g = guilda && typeof guilda === "object" ? guilda : {};
    var atual = RANKS.indexOf(g.rank) >= 0 ? g.rank : null;
    if (!atual) return { liberada: false, faltam: ["fazer a Prova da Guilda"] };
    if (RANKS.indexOf(rankMinimo) < 0 || RANKS.indexOf(atual) >= RANKS.indexOf(rankMinimo)) return livre;
    return { liberada: false, faltam: ["chegar ao rank " + rankMinimo] };
  }

  // A linha do cadeado (cartão 174). O losango mostra o rank da missão (o que ela vale em feitos) e a trava é o rank
  // de entrada, que pode ser outro: um cartão B com "Rank C exigido" parecia contradizer o losango. Agora a linha diz
  // os dois papéis, num texto só: "Missão B · liberada no rank C"; com os dois iguais, só "Liberada no rank C".
  function textoDaTrava(rank, rankMinimo, tipo) {
    if (!rankMinimo) return "Ainda sob a névoa";
    if (RANKS.indexOf(rank) >= 0 && rank !== rankMinimo) return (tipo || "Missão") + " " + rank + " · liberada no rank " + rankMinimo;
    return "Liberada no rank " + rankMinimo;
  }

  // Cartão 365: o cadeado diz o motivo verdadeiro. O servidor (app/guilda.acesso) põe "chegar ao rank X" em `faltam`
  // só quando o rank é a trava; sem isso (ex.: "concluir a primeira missão" para quem já está no rank E), o título é
  // esse motivo, e o rank fica no losango. Com o rank como título, a linha "chegar ao rank X" não se repete na lista.
  function motivoDaTrava(rank, rankMinimo, tipo, faltam) {
    var lista = (faltam || []).filter(Boolean);
    var peloRank = lista.filter(function (f) { return /^chegar ao rank /.test(f); });
    if (!lista.length || peloRank.length) {
      return { titulo: textoDaTrava(rank, rankMinimo, tipo), faltam: lista.filter(function (f) { return peloRank.indexOf(f) < 0; }) };
    }
    return { titulo: lista[0].charAt(0).toUpperCase() + lista[0].slice(1), faltam: lista.slice(1) };
  }

  function h(tag, classe, texto) {
    var n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }

  function reduzirMovimento() {
    return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  // Título do cartão (D3): palavra com hífen ("Corvo-Marinho") não quebra no hífen; quebra entre palavras.
  function tituloSemQuebra(texto, tag, classe) {
    var t = h(tag || "h3", classe || "carta-titulo");
    String(texto || "").split(/(\S+-\S+)/).forEach(function (parte) {
      if (!parte) return;
      if (/^\S+-\S+$/.test(parte)) t.append(h("span", "sem-quebra", parte));
      else t.append(document.createTextNode(parte));
    });
    return t;
  }

  function quadroInicial(fn) { return (window.requestAnimationFrame || function (f) { return setTimeout(f, 0); })(fn); }
  function montar(host, o) {
    var itens = (o.itens || []).map(function (item) {
      return item.status === "bloqueada" || item.elemento?.dataset?.status === "bloqueada"
        ? { ...item, titulo: "Sob a névoa" } : item;
    });
    var total = itens.length;
    var atual = Math.max(0, Math.min(total - 1, o.inicio || 0));
    var raiz = h("section", "carrossel");
    raiz.setAttribute("aria-roledescription", "carrossel");
    raiz.setAttribute("aria-label", o.rotulo || "Cartões");
    raiz.tabIndex = 0;
    if (total < 2) raiz.dataset.unico = "";
    var trilho = h("div", "carrossel-trilho");
    var faixas = itens.map(function (item, i) {
      var faixa = h("div", "carrossel-item");
      faixa.setAttribute("role", "group");
      faixa.setAttribute("aria-roledescription", "cartão");
      faixa.setAttribute("aria-label", (i + 1) + " de " + total + (item.titulo ? ": " + item.titulo : ""));
      faixa.dataset.indice = String(i);
      faixa.append(item.elemento);
      trilho.append(faixa);
      return faixa;
    });
    var anterior = h("button", "carrossel-seta carrossel-anterior", "‹");
    anterior.type = "button";
    anterior.setAttribute("aria-label", "Cartão anterior");
    var proxima = h("button", "carrossel-seta carrossel-proxima", "›");
    proxima.type = "button";
    proxima.setAttribute("aria-label", "Próximo cartão");
    var bolinhas = h("div", "carrossel-bolinhas");
    var pontos = itens.map(function (item, i) {
      var b = h("button", "carrossel-bolinha");
      b.type = "button";
      b.setAttribute("aria-label", "Ir para o cartão " + (i + 1) + (item.titulo ? ": " + item.titulo : ""));
      b.addEventListener("click", function () { ir(i, true); });
      bolinhas.append(b);
      return b;
    });
    // Mais de 5 cartões (UX5-04, E4): "1/8" no lugar das bolinhas, que quebravam em duas linhas no celular.
    var contador = h("p", "carrossel-contador");
    contador.setAttribute("aria-hidden", "true");
    if (total > 5) raiz.dataset.muitos = "";
    var aviso = h("p", "visually-hidden");
    aviso.setAttribute("aria-live", "polite");
    var palco = h("div", "carrossel-palco");
    palco.append(anterior, trilho, proxima);
    raiz.append(palco, bolinhas, contador, aviso);
    host.replaceChildren(raiz);

    // Computador (UX5-05, E1): a partir de 1024 px os cartões ficam todos em grade; o carrossel fica para baixo disso.
    var largo = typeof window.matchMedia === "function" ? window.matchMedia("(min-width: 64rem)") : null;
    var emGrade = function () { return !!(largo && largo.matches) && total > 1; };
    function marcar(anunciar) {
      var grade = emGrade();
      if (grade) raiz.dataset.grade = ""; else delete raiz.dataset.grade;
      faixas.forEach(function (f, i) {
        if (i === atual) { f.dataset.atual = ""; f.removeAttribute("aria-hidden"); f.removeAttribute("inert"); }
        else { delete f.dataset.atual; if (grade) f.removeAttribute("inert"); else f.setAttribute("inert", ""); }
      });
      pontos.forEach(function (b, i) {
        if (i === atual) b.setAttribute("aria-current", "true");
        else b.removeAttribute("aria-current");
      });
      contador.textContent = total ? (atual + 1) + "/" + total : "";
      anterior.disabled = atual <= 0;
      proxima.disabled = atual >= total - 1;
      if (anunciar) aviso.textContent = "Cartão " + (atual + 1) + " de " + total + (itens[atual] && itens[atual].titulo ? ": " + itens[atual].titulo : "");
    }

    function rolarPara(i, suave) {
      if (emGrade()) return;
      var f = faixas[i];
      if (!f || typeof trilho.scrollTo !== "function") return;
      // Posição do cartão dentro do trilho pela caixa na tela: offsetLeft depende de quem é o pai posicionado,
      // e no celular o palco não é posicionado (o cartão parava fora do centro).
      var alvo = trilho.scrollLeft + (f.getBoundingClientRect().left - trilho.getBoundingClientRect().left) - (trilho.clientWidth - f.offsetWidth) / 2;
      trilho.scrollTo({ left: Math.max(0, alvo), behavior: suave && !reduzirMovimento() ? "smooth" : "auto" });
    }

    function ir(i, suave) {
      if (!total) return;
      var novo = Math.max(0, Math.min(total - 1, i));
      var mudou = novo !== atual;
      atual = novo;
      marcar(mudou);
      rolarPara(atual, suave);
      if (mudou && o.aoMudar) o.aoMudar(atual);
    }

    // Quem está mais perto do centro do trilho depois que a rolagem (dedo, roda, trackpad) para.
    function maisPerto() {
      var caixa = trilho.getBoundingClientRect();
      var meio = caixa.left + trilho.clientWidth / 2;
      var melhor = atual, dist = Infinity;
      faixas.forEach(function (f, i) {
        var r = f.getBoundingClientRect();
        var d = Math.abs(r.left + r.width / 2 - meio);
        if (d < dist) { dist = d; melhor = i; }
      });
      return melhor;
    }
    var esperaRolagem = null;
    trilho.addEventListener("scroll", function () {
      if (arrasto) return;
      clearTimeout(esperaRolagem);
      esperaRolagem = setTimeout(function () {
        var i = maisPerto();
        if (i !== atual) {
          atual = i;
          marcar(true);
          if (o.aoMudar) o.aoMudar(atual);
        }
      }, 90);
    }, { passive: true });

    // Mouse: clicar e arrastar o trilho. O dedo usa a rolagem nativa (com encaixe pelo CSS).
    var arrasto = null;
    trilho.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse" || e.button !== 0 || total < 2 || emGrade()) return;
      if (e.target.closest && e.target.closest("button, a, input, select, textarea, summary, label")) return;
      arrasto = { x: e.clientX, inicio: trilho.scrollLeft, moveu: false };
    });
    var janela = window.addEventListener ? window : { addEventListener: function () {} };
    janela.addEventListener("pointermove", function (e) {
      if (!arrasto) return;
      var dx = e.clientX - arrasto.x;
      if (!arrasto.moveu && Math.abs(dx) < 6) return;
      if (!arrasto.moveu) { arrasto.moveu = true; raiz.dataset.arrastando = ""; }
      trilho.scrollLeft = arrasto.inicio - dx;
    });
    janela.addEventListener("pointerup", function (e) {
      if (!arrasto) return;
      var a = arrasto;
      arrasto = null;
      if (!a.moveu) return;
      delete raiz.dataset.arrastando;
      var dx = e.clientX - a.x;
      // Um puxão curto já troca de cartão; um longo vai para o mais perto do centro.
      var perto = maisPerto();
      var alvo = perto !== atual ? perto : (Math.abs(dx) > 40 ? atual + (dx < 0 ? 1 : -1) : atual);
      if (alvo === atual) rolarPara(atual, true);
      else ir(alvo, true);
      // O clique que encerra o arraste não aciona o botão de baixo.
      engolirClique = true;
      setTimeout(function () { engolirClique = false; }, 0);
    });
    var engolirClique = false;
    trilho.addEventListener("click", function (e) {
      if (engolirClique) { e.preventDefault(); e.stopPropagation(); engolirClique = false; return; }
      // Os vizinhos são inertes (nem foco nem clique): o toque passa para o trilho e traz o vizinho ao centro.
      if (e.target !== trilho || !trilho.getBoundingClientRect) return;
      faixas.forEach(function (f, i) {
        var r = f.getBoundingClientRect();
        if (i !== atual && e.clientX >= r.left && e.clientX <= r.right) ir(i, true);
      });
    }, true);

    // Na grade, tocar num cartão o escolhe (o CTA fixo da Missão age sobre o escolhido) sem engolir o botão.
    faixas.forEach(function (f, i) {
      f.addEventListener("click", function () { if (emGrade() && i !== atual) ir(i, false); });
    });
    if (largo) {
      var trocou = function () { marcar(false); quadroInicial(function () { rolarPara(atual, false); }); };
      if (largo.addEventListener) largo.addEventListener("change", trocou); else if (largo.addListener) largo.addListener(trocou);
    }
    anterior.addEventListener("click", function () { ir(atual - 1, true); });
    proxima.addEventListener("click", function () { ir(atual + 1, true); });
    raiz.addEventListener("keydown", function (e) {
      var t = e.target;
      if (t && t.closest && t.closest("input, select, textarea, [contenteditable], .carrossel-bloco")) return;
      var alvo = { ArrowLeft: atual - 1, ArrowRight: atual + 1, Home: 0, End: total - 1 }[e.key];
      if (alvo === undefined) return;
      e.preventDefault();
      ir(alvo, true);
    });

    marcar(false);
    // Depois do layout: centraliza o cartão inicial sem animação.
    quadroInicial(function () { rolarPara(atual, false); });

    return { ir: ir, atual: function () { return atual; }, raiz: raiz };
  }

  // Cadeado da trava (bloqueio único, D1): o mesmo desenho em saga, missão e campanha.
  function cadeado() {
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("class", "carta-cadeado");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    var arco = document.createElementNS(NS, "path");
    arco.setAttribute("d", "M8 11V8a4 4 0 0 1 8 0v3");
    var corpo = document.createElementNS(NS, "rect");
    corpo.setAttribute("x", "5"); corpo.setAttribute("y", "11"); corpo.setAttribute("width", "14"); corpo.setAttribute("height", "10"); corpo.setAttribute("rx", "2");
    svg.append(arco, corpo);
    return svg;
  }

  // Cartão grande: capa com selo de rank e status (névoa se bloqueado), nome, números, uma linha
  // (próximo passo ou recompensa), a trava com o rank exigido e o que falta, e o botão de ação.
  // o: { titulo, antes, banner, status, rank, rankMinimo, tipo ("Missão", "Saga", "Campanha": a palavra da trava), faltam, numeros, linha (ou linhas: [...]), acao: {texto, aoClicar},
  //      desbloquear: {texto, aoClicar} (só no bloqueado), detalhes: fn, detalhesId, rotuloStatus (troca o texto do selo),
  //      abandonar: fn (só no que está em andamento; fica sozinho na linha de baixo) }
  // Última camada da capa. Trocar a pintura pela gravura não remove o aviso.
  function avisoEvento(capa) {
    capa.append(h("span", "carta-evento", "Evento no ar · Todos os ranks"));
  }

  function carta(o) {
    if (o.status === "bloqueada") {
      o = { ...o, titulo: "Sob a névoa", rotuloStatus: "Sob a névoa", antes: "", numeros: [], linhas: [],
        detalhes: null, abandonar: null, banner: { fechado: true, cena: "nevoa", motivos: [], paleta: "nevoa", semente: 0 } };
    }
    var art = h("article", "carta-carrossel");
    art.dataset.status = o.status;
    // UX5-06: moldura pela cor do rank (E ferro, D verde, C azul, B roxo, A ouro, S carmim).
    if (o.rank) art.dataset.rank = o.rank;
    // Missão de evento: o cartão inteiro (moldura, topo e losango) troca a cor do rank pela de evento (--evento-cor).
    if (o.rank && o.selo) art.dataset.selo = o.selo;
    var capa = h("div", "carta-capa");
    if (window.rpgBanner && o.banner) {
      capa.append(window.rpgBanner.desenhar(o.banner, { titulo: o.titulo }));
    }
    if (o.rank) {
      // Missão de evento (o.selo, ex.: "ES"): o losango mostra a sigla; o data-rank continua o rank de verdade.
      var selo = h("span", "carta-rank", o.selo || o.rank);
      selo.dataset.rank = o.rank;
      if (o.selo) {
        selo.dataset.selo = o.selo;
        selo.setAttribute("aria-label", "Especial: missão de evento");
      } else {
        selo.setAttribute("aria-label", "Rank " + o.rank);
      }
      capa.append(selo);
    }
    // UX5-06: estar disponível é o padrão; o selo só aparece para Em andamento, Concluída ou Bloqueada.
    var rotulo = o.rotuloStatus || (o.status === "disponivel" ? "" : ROTULO_STATUS[o.status] || "");
    if (rotulo) capa.append(h("span", "carta-status", rotulo));
    if (o.status === "bloqueada") capa.append(h("span", "carta-nevoa"));
    if (o.eventoNoAr) avisoEvento(capa);
    art.append(capa);
    var corpo = h("div", "carta-corpo");
    if (o.antes) corpo.append(h("p", "carta-antes", o.antes));
    if (o.status !== "bloqueada") corpo.append(tituloSemQuebra(o.titulo));
    var numeros = h("p", "carta-numeros");
    (o.numeros || []).filter(Boolean).forEach(function (n) { numeros.append(h("span", null, n)); });
    corpo.append(numeros);
    (o.linhas || [o.linha]).filter(Boolean).forEach(function (l) { corpo.append(tituloSemQuebra(l, "p", "carta-linha")); });
    if (o.status === "bloqueada") {
      var trava = h("div", "carta-trava");
      var tituloTrava = h("p", "carta-trava-titulo");
      var motivo = motivoDaTrava(o.rank, o.rankMinimo, o.tipo, o.faltam);
      tituloTrava.append(cadeado(), document.createTextNode(motivo.titulo));
      trava.append(tituloTrava);
      if (motivo.faltam.length) {
        var ul = h("ul", "carta-faltam");
        motivo.faltam.forEach(function (f) { ul.append(h("li", null, f)); });
        trava.append(ul);
      }
      corpo.append(trava);
    }
    var acoes = h("div", "carta-acoes");
    // Bloqueado nunca inicia (D1: um bloqueio só): no lugar de Jogar, só o caminho para destravar
    // (ex.: "Fazer a Prova"), quando houver. O par é sempre ação primária + "Detalhes" secundário.
    var acao = o.status === "bloqueada" ? (o.desbloquear || null) : o.acao;
    if (acao) {
      var botao = h("button", "carta-acao botao-selo", acao.texto);
      botao.type = "button";
      if (o.status === "bloqueada") botao.dataset.desbloquear = "";
      botao.addEventListener("click", acao.aoClicar);
      acoes.append(botao);
    }
    if (o.detalhes) {
      var ver = h("button", "carta-detalhes botao-contorno", "Detalhes");
      ver.type = "button";
      ver.setAttribute("aria-controls", o.detalhesId || "");
      ver.setAttribute("aria-expanded", "false");
      ver.addEventListener("click", o.detalhes);
      acoes.append(ver);
    }
    if (o.abandonar) {
      var sair = h("button", "carta-abandonar botao-contorno", "Abandonar");
      sair.type = "button";
      sair.setAttribute("aria-label", "Abandonar: " + o.titulo);
      sair.addEventListener("click", o.abandonar);
      acoes.append(sair);
    }
    corpo.append(acoes);
    art.append(corpo);
    return art;
  }

  window.rpgCarrossel = { montar: montar, carta: carta, avisoEvento: avisoEvento, cadeado: cadeado, ordenar: ordenar, indiceInicial: indiceInicial, acessoRank: acessoRank, textoDaTrava: textoDaTrava, motivoDaTrava: motivoDaTrava, RANKS: RANKS, ROTULO_STATUS: ROTULO_STATUS };
})();
