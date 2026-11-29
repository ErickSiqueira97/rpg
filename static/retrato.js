// Retratos em estilo gravura, desenhados aqui mesmo (SVG), sem baixar imagens de fora.
// Por enquanto são placeholders por raça, classe ou neutro; o jogador também pode enviar a própria imagem.
(function () {
  var NS = "http://www.w3.org/2000/svg";
  var ANGULOS = [30, 45, 60, 120, 135, 150];
  var ORNAMENTOS = ["✦", "❦", "☙", "⚜", "✠", "❧"];

  function semente(texto) {
    var h = 0;
    for (var i = 0; i < texto.length; i++) h = (h * 31 + texto.charCodeAt(i)) >>> 0;
    return h;
  }

  function el(nome, atributos, filhos) {
    var node = document.createElementNS(NS, nome);
    Object.keys(atributos || {}).forEach(function (chave) { node.setAttribute(chave, atributos[chave]); });
    (filhos || []).forEach(function (filho) { node.appendChild(filho); });
    return node;
  }

  // Medalhão oval com hachura, busto em silhueta e legenda em versalete.
  function desenhar(galeriaId, legenda) {
    var s = semente(galeriaId || "neutro");
    var uid = "r" + s.toString(36) + Math.random().toString(36).slice(2, 7);
    var angulo = ANGULOS[s % ANGULOS.length];
    var sombra = ANGULOS[(s >>> 3) % ANGULOS.length];
    var ornamento = ORNAMENTOS[(s >>> 5) % ORNAMENTOS.length];
    var tinta = "stroke:var(--tinta)";

    var hachura = el("pattern", { id: uid + "h", width: "4", height: "4", patternUnits: "userSpaceOnUse", patternTransform: "rotate(" + angulo + ")" }, [
      el("line", { x1: "0", y1: "0", x2: "0", y2: "4", style: tinta + ";stroke-width:0.7;opacity:0.45" }),
    ]);
    var cruzada = el("pattern", { id: uid + "c", width: "3", height: "3", patternUnits: "userSpaceOnUse", patternTransform: "rotate(" + sombra + ")" }, [
      el("line", { x1: "0", y1: "0", x2: "0", y2: "3", style: tinta + ";stroke-width:0.8;opacity:0.7" }),
    ]);
    var recorte = el("clipPath", { id: uid + "o" }, [el("ellipse", { cx: "60", cy: "66", rx: "44", ry: "56" })]);
    var defs = el("defs", {}, [hachura, cruzada, recorte]);

    var busto = "M60 34c-11 0-19 9-19 21 0 9 4 16 10 20-14 4-26 13-30 30-1 5 3 9 8 9h62c5 0 9-4 8-9-4-17-16-26-30-30 6-4 10-11 10-20 0-12-8-21-19-21z";
    var fundo = el("g", { "clip-path": "url(#" + uid + "o)" }, [
      el("rect", { x: "0", y: "0", width: "120", height: "140", fill: "url(#" + uid + "h)" }),
      el("path", { d: busto, style: "fill:var(--papel);" + tinta + ";stroke-width:1.2" }),
      el("path", { d: busto, fill: "url(#" + uid + "c)", style: "clip-path:inset(0 0 0 52%)" }),
    ]);
    var moldura = el("g", { fill: "none", style: tinta }, [
      el("ellipse", { cx: "60", cy: "66", rx: "44", ry: "56", "stroke-width": "1.2" }),
      el("ellipse", { cx: "60", cy: "66", rx: "48", ry: "60", "stroke-width": "0.6" }),
    ]);
    var faixa = el("path", { d: "M14 128h92l-6 7 6 7H14l6-7z", style: "fill:var(--papel);" + tinta + ";stroke-width:0.8" });
    var texto = el("text", {
      x: "60", y: "138.5", "text-anchor": "middle",
      class: "retrato-legenda",
      style: "fill:var(--tinta);font:11.5px 'IM Fell English SC', Georgia, serif;letter-spacing:0.02em",
    });
    texto.textContent = legenda || "Anônimo";
    var orn = el("text", { x: "60", y: "12", "text-anchor": "middle", style: "fill:var(--ouro);font:11px Georgia, serif" });
    orn.textContent = ornamento;

    var svg = el("svg", { viewBox: "0 0 120 146", role: "img", "aria-label": "Retrato em gravura: " + (legenda || "anônimo") }, [defs, fundo, moldura, orn, faixa, texto]);
    svg.classList.add("retrato-svg");
    return svg;
  }

  // Desenha o retrato atual (galeria ou imagem enviada) dentro de um elemento.
  function mostrar(alvo, retrato, contexto) {
    alvo.replaceChildren();
    var ctx = contexto || {};
    if (retrato && retrato.tipo === "upload" && retrato.url) {
      var img = document.createElement("img");
      img.src = retrato.url;
      img.alt = "Retrato de " + (ctx.nome || "personagem");
      img.className = "retrato-img";
      img.decoding = "async";
      alvo.appendChild(img);
      return;
    }
    var id = retrato && retrato.tipo === "galeria" ? retrato.id : (ctx.racaId ? "raca:" + ctx.racaId : "neutro");
    alvo.appendChild(desenhar(id, legendaDe(id, ctx)));
  }

  function legendaDe(id, ctx) {
    if (!id || id === "neutro") return "Anônimo";
    if (id.indexOf("raca:") === 0) return ctx.racaNome || id.slice(5);
    if (id.indexOf("classe:") === 0) return ctx.classeNome || id.slice(7);
    return "Anônimo";
  }

  function opcoes(ctx) {
    var lista = [];
    if (ctx.racaId) lista.push("raca:" + ctx.racaId);
    if (ctx.classeId) lista.push("classe:" + ctx.classeId);
    lista.push("neutro");
    return lista;
  }

  // Galeria + envio. aoEscolher recebe {galeria: id} ou {arquivo: File}.
  function montarSeletor(alvo, ctx, atual, aoEscolher) {
    alvo.replaceChildren();
    var galeria = document.createElement("div");
    galeria.className = "retrato-galeria";
    galeria.setAttribute("role", "group");
    galeria.setAttribute("aria-label", "Galeria de retratos");
    opcoes(ctx).forEach(function (id) {
      var botao = document.createElement("button");
      botao.type = "button";
      botao.className = "retrato-opcao";
      botao.dataset.galeria = id;
      var escolhido = atual && atual.tipo === "galeria" && atual.id === id;
      botao.setAttribute("aria-pressed", escolhido ? "true" : "false");
      botao.appendChild(desenhar(id, legendaDe(id, ctx)));
      botao.title = legendaDe(id, ctx);
      var nome = document.createElement("span");
      nome.className = "visually-hidden";
      nome.textContent = "Usar retrato: " + legendaDe(id, ctx);
      botao.appendChild(nome);
      botao.addEventListener("click", function () {
        galeria.querySelectorAll(".retrato-opcao").forEach(function (outro) { outro.setAttribute("aria-pressed", "false"); });
        botao.setAttribute("aria-pressed", "true");
        aoEscolher({ galeria: id });
      });
      galeria.appendChild(botao);
    });
    var envio = document.createElement("label");
    envio.className = "retrato-envio";
    var arquivo = document.createElement("input");
    arquivo.type = "file";
    arquivo.accept = "image/png,image/jpeg,image/webp";
    arquivo.className = "visually-hidden";
    var texto = document.createElement("span");
    texto.textContent = "Enviar imagem própria";
    var dica = document.createElement("small");
    dica.textContent = "PNG, JPG ou WEBP, até 2 MB.";
    envio.append(arquivo, texto, dica);
    arquivo.addEventListener("change", function () {
      var file = arquivo.files && arquivo.files[0];
      if (!file) return;
      galeria.querySelectorAll(".retrato-opcao").forEach(function (outro) { outro.setAttribute("aria-pressed", "false"); });
      aoEscolher({ arquivo: file });
    });
    alvo.append(galeria, envio);
  }

  window.rpgRetrato = { desenhar: desenhar, mostrar: mostrar, montarSeletor: montarSeletor };
})();
