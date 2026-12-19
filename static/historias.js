// Cartão de história com banner: clicar no banner expande para os atos (ou as etapas, numa missão curta).
// Usado na Saga, na escolha de missão do herói e nas campanhas em grupo.
// API: window.rpgHistorias.cartao({ titulo, subtitulo, banner, detalhes, atos, botao, escolhido, aberto, acao, aoClicarBanner }) -> <article>
//   acao: { texto, aoClicar } botão sempre visível logo abaixo do banner (não some com o corpo fechado).
//   aoClicarBanner: chamado depois de abrir o corpo ao clicar no banner (o banner então não fecha o corpo).
//   atos: [{ rotulo, titulo, estado, resumo, banner, botao: { texto, aoClicar } }]
(function () {
  var ESTADOS = { concluido: "Concluído", disponivel: "Disponível", travado: "Sob a névoa", em_breve: "Em breve", atual: "Em andamento" };
  var seq = 0;

  function h(tag, classe, texto) {
    var n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }
  function botao(texto, aoClicar, classe, gastaTurno) {
    var b = h("button", classe || "", texto);
    b.type = "button";
    // Fase 1d: botão que gasta turno com IA fica desabilitado, com o motivo, quando os turnos do dia acabam.
    if (gastaTurno) b.dataset.gastaTurno = "true";
    b.addEventListener("click", aoClicar);
    if (gastaTurno && window.rpgTravarSemTurnos) window.rpgTravarSemTurnos(b);
    return b;
  }
  function arte(banner, titulo) {
    return window.rpgBanner ? window.rpgBanner.desenhar(banner, { titulo: titulo }) : h("span", "hist-sem-arte");
  }

  var SVG = "http://www.w3.org/2000/svg";
  function svg(tag, attrs) {
    var n = document.createElementNS(SVG, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    return n;
  }
  function seloNevoa(legenda) {
    var selo = h("span", "hist-ato-arte hist-selo-nevoa");
    var icone = svg("svg", { viewBox: "0 0 48 32", "aria-hidden": "true", focusable: "false", "class": "hist-selo-icone" });
    // três faixas de névoa e um cadeado no meio
    ["M2 9 Q10 5 18 9 T34 9 T46 9", "M2 17 Q10 13 18 17", "M30 17 Q38 13 46 17", "M2 25 Q10 21 18 25 T34 25 T46 25"].forEach(function (d) {
      icone.append(svg("path", { d: d, "class": "hist-selo-nevoa-linha" }));
    });
    icone.append(svg("path", { d: "M20 15 V12 a4 4 0 0 1 8 0 V15", "class": "hist-selo-arco" }), svg("rect", { x: 18, y: 15, width: 12, height: 10, rx: 1.5, "class": "hist-selo-corpo" }));
    selo.append(icone, h("span", "hist-selo-titulo", "Sob a névoa"), h("span", "hist-selo-legenda", legenda));
    return selo;
  }

  function cartao(o) {
    var id = "hist" + (++seq).toString(36);
    var art = h("article", "hist-cartao" + (o.escolhido ? " escolhido" : ""));
    var topo = h("button", "hist-banner");
    topo.type = "button";
    topo.setAttribute("aria-controls", id);
    topo.setAttribute("aria-expanded", o.aberto ? "true" : "false");
    var faixa = h("span", "hist-faixa");
    faixa.append(h("span", "hist-titulo", o.titulo), o.subtitulo ? h("span", "hist-sub", o.subtitulo) : "");
    topo.append(arte(o.banner, o.titulo), faixa, h("span", "hist-seta", o.aberto ? "▴" : "▾"));
    var corpo = h("div", "hist-corpo");
    corpo.id = id;
    corpo.hidden = !o.aberto;
    (o.detalhes || []).forEach(function (d) { if (d) corpo.append(h("p", "hist-detalhe", d)); });
    if (o.atos && o.atos.length) {
      var lista = h("ol", "hist-atos");
      o.atos.forEach(function (a) {
        var li = h("li", "hist-ato");
        li.dataset.estado = a.estado || "";
        if (a.estado === "travado" || a.estado === "em_breve") {
          // Ato fechado: em vez de uma miniatura apagada (parecia arte faltando), um selo claro
          // "sob a névoa", com névoa e cadeado, e quando ele abre.
          li.append(seloNevoa(a.estado === "em_breve" ? "Chega numa atualização" : "Disponível após o Ato anterior"));
        } else if (a.banner) {
          var mini = h("span", "hist-ato-arte");
          mini.append(arte(a.banner, a.titulo));
          li.append(mini);
        }
        var texto = h("div", "hist-ato-texto");
        var cabeca = h("p", "hist-ato-cabeca");
        // caixa: "vazia" (objetivo a cumprir) ou "feita" (cumprido), como uma lista de tarefas.
        if (a.caixa) {
          var caixa = h("span", "hist-ato-caixa");
          caixa.dataset.caixa = a.caixa;
          if (a.caixa === "feita") li.dataset.feito = "";
          caixa.setAttribute("role", "img");
          caixa.setAttribute("aria-label", a.caixa === "feita" ? "cumprida" : "a cumprir");
          cabeca.append(caixa);
        }
        if (a.rotulo) cabeca.append(h("span", "hist-ato-rotulo", a.rotulo + " "));
        cabeca.append(h("strong", null, a.titulo));
        if (a.estado) cabeca.append(h("span", "hist-ato-selo", ESTADOS[a.estado] || a.estado));
        texto.append(cabeca);
        if (a.resumo) texto.append(h("p", "hist-ato-resumo", a.resumo));
        if (a.botao) texto.append(botao(a.botao.texto, a.botao.aoClicar, "botao-contorno", a.botao.gastaTurno));
        li.append(texto);
        lista.append(li);
      });
      corpo.append(lista);
    }
    if (o.botao) corpo.append(botao(o.botao.texto, o.botao.aoClicar, o.escolhido ? "botao-secundario" : ""));
    topo.addEventListener("click", function () {
      if (o.aoClicarBanner) {
        corpo.hidden = false;
        topo.setAttribute("aria-expanded", "true");
        topo.querySelector(".hist-seta").textContent = "▴";
        o.aoClicarBanner();
        return;
      }
      var abrir = corpo.hidden;
      corpo.hidden = !abrir;
      topo.setAttribute("aria-expanded", abrir ? "true" : "false");
      topo.querySelector(".hist-seta").textContent = abrir ? "▴" : "▾";
    });
    art.append(topo);
    if (o.acao) {
      var faixaAcao = h("div", "hist-acao");
      faixaAcao.append(botao(o.acao.texto, o.acao.aoClicar));
      art.append(faixaAcao);
    }
    art.append(corpo);
    return art;
  }

  window.rpgHistorias = { cartao: cartao };
})();
