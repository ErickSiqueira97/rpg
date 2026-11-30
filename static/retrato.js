// Retrato do herói como arcano maior de tarô (docs/arte/ART-BIBLE.md).
// A moldura é do jogo; o rosto é do jogador: dentro do arco vai a imagem que ele enviar (quem ele
// quiser ser). Sem imagem, um estudo de proporção em traço renascentista, neutro de propósito:
// não impõe raça, classe nem cara. O numeral é o nível; a placa, o nome do herói.
// API: window.rpgRetrato {desenhar, mostrar, montarSeletor}.
(function () {
  var A = window.rpgArte;
  var el = A.el;
  var TINTA = "#2b1d12", PAPEL = "#eee2c6", SEPIA = "#5a3f27", OURO = "#a8822a";
  var ROMANOS = [["M", 1000], ["CM", 900], ["D", 500], ["CD", 400], ["C", 100], ["XC", 90], ["L", 50], ["XL", 40], ["X", 10], ["IX", 9], ["V", 5], ["IV", 4], ["I", 1]];
  var ARCO = "M32 398 L32 182 A118 118 0 0 1 268 182 L268 398 Z";
  var seq = 0;

  function romano(n) {
    var v = Math.max(0, Math.floor(Number(n) || 0)), s = "";
    ROMANOS.forEach(function (p) { while (v >= p[1]) { s += p[0]; v -= p[1]; } });
    return s;
  }

  function texto(x, y, conteudo, tamanho) {
    var t = el("text", { x: x, y: y, "text-anchor": "middle", style: "font:" + tamanho + "px 'IM Fell English SC', Georgia, serif;fill:" + TINTA });
    t.textContent = conteudo;
    return t;
  }

  // Estudo de proporção (padrão): cabeça e ombros em traço de pena, com as linhas-guia do desenhista.
  function estudo(uid) {
    var linha = function (d, w, op) { return el("path", { d: d, fill: "none", stroke: SEPIA, "stroke-width": w || 1, "stroke-opacity": op || 1, "stroke-linecap": "round", "stroke-linejoin": "round" }); };
    var g = el("g", {});
    g.appendChild(el("circle", { cx: 150, cy: 214, r: 96, fill: "none", stroke: SEPIA, "stroke-width": 0.8, "stroke-opacity": 0.45 }));
    g.appendChild(linha("M150 96 L150 400 M86 214 L214 214 M100 168 L200 168 M104 262 L196 262", 0.6, 0.35));
    g.appendChild(linha("M60 400 C64 352 86 324 124 312 C130 300 132 290 132 280 M240 400 C236 352 214 324 176 312 C170 300 168 290 168 280", 1.4));
    g.appendChild(linha("M88 360 C100 340 116 330 132 326 M212 360 C200 340 184 330 168 326 M150 330 L150 372", 0.8, 0.7));
    g.appendChild(linha("M150 122 C184 122 202 150 202 196 C202 232 186 262 166 280 C158 286 142 286 134 280 C114 262 98 232 98 196 C98 150 116 122 150 122 Z", 1.5));
    g.appendChild(linha("M118 204 C126 199 136 199 142 204 M158 204 C164 199 174 199 182 204", 1.1, 0.85));
    g.appendChild(linha("M150 206 L146 236 L154 238 M136 254 C144 257 156 257 164 254", 1, 0.8));
    var clip = el("clipPath", { id: uid + "s" }, [el("path", { d: "M176 128 C196 146 204 176 202 210 C200 240 186 266 166 280 L160 280 C178 252 186 222 186 196 C186 168 182 146 176 128 Z" })]);
    g.appendChild(clip);
    var h = el("g", { "clip-path": "url(#" + uid + "s)" });
    for (var i = -20; i < 200; i += 4) h.appendChild(linha("M" + (150 + i) + " 120 L" + (150 + i - 160) + " 280", 0.7, 0.55));
    g.appendChild(h);
    return g;
  }

  // A carta: moldura, cartucho do numeral, janela em arco com sol de raios e a placa do nome.
  // compacto: só a janela em arco (para miniaturas até ~96 px).
  function carta(conteudo, opcoes) {
    var o = opcoes || {};
    var uid = "ar" + (++seq).toString(36);
    var defs = el("defs", {}, [
      el("linearGradient", { id: uid + "c", x1: "0", y1: "0", x2: "0", y2: "1" }, [
        el("stop", { offset: "0", "stop-color": "#e9d9b4" }), el("stop", { offset: "1", "stop-color": "#d9c39a" }),
      ]),
      el("clipPath", { id: uid + "a" }, [el("path", { d: ARCO })]),
    ]);
    var raios = el("g", { stroke: OURO, "stroke-width": 1, "stroke-opacity": 0.4 });
    for (var i = 0; i < 24; i++) {
      var a = (-90 + i * 15) * Math.PI / 180;
      raios.appendChild(el("line", { x1: 150 + 70 * Math.cos(a), y1: 214 + 70 * Math.sin(a), x2: 150 + 200 * Math.cos(a), y2: 214 + 200 * Math.sin(a) }));
    }
    var janela = el("g", { "clip-path": "url(#" + uid + "a)" }, [
      el("rect", { x: 30, y: 60, width: 240, height: 340, fill: "url(#" + uid + "c)" }),
      raios,
      conteudo(uid),
    ]);
    var filhos = [defs];
    if (!o.compacto) {
      filhos.push(el("rect", { x: 1, y: 1, width: 298, height: 478, rx: 14, fill: PAPEL, stroke: TINTA, "stroke-width": 2 }));
      filhos.push(el("rect", { x: 14, y: 14, width: 272, height: 452, rx: 6, fill: "none", stroke: TINTA, "stroke-width": 1.2 }));
      if (o.numeral) {
        filhos.push(el("path", { d: "M122 20 L178 20 L186 35 L178 50 L122 50 L114 35 Z", fill: PAPEL, stroke: TINTA, "stroke-width": 1.2 }));
        filhos.push(texto(150, 42, o.numeral, 20));
      }
    }
    filhos.push(janela);
    filhos.push(el("path", { d: ARCO, fill: "none", stroke: TINTA, "stroke-width": o.compacto ? 3 : 1.6 }));
    if (!o.compacto && o.titulo) {
      filhos.push(el("rect", { x: 44, y: 412, width: 212, height: 40, rx: 3, fill: PAPEL, stroke: TINTA, "stroke-width": 1.2 }));
      filhos.push(texto(150, 438, o.titulo.length > 20 ? o.titulo.slice(0, 19) + "…" : o.titulo, o.titulo.length > 14 ? 16 : 19));
    }
    var svg = el("svg", { viewBox: o.compacto ? "29 62 242 339" : "0 0 300 480", role: "img", "aria-label": o.rotulo || "Retrato" }, filhos);
    svg.classList.add("retrato-svg", o.compacto ? "retrato-compacto" : "retrato-carta");
    return svg;
  }

  function imagem(url) {
    return function () {
      return el("image", { href: url, x: 30, y: 60, width: 240, height: 340, preserveAspectRatio: "xMidYMid slice" });
    };
  }

  function opcoesDe(ctx, alvo) {
    var c = ctx || {};
    var nivel = Number(c.nivel || 0);
    var compacto = Boolean(alvo && alvo.classList && (alvo.classList.contains("retrato-cartao") || alvo.classList.contains("retrato-pequeno")));
    return {
      compacto: compacto,
      numeral: nivel > 0 ? romano(nivel) : "",
      titulo: c.nome || "",
      rotulo: "Retrato de " + (c.nome || "herói") + (nivel > 0 ? ", nível " + nivel : ""),
    };
  }

  // Compatível com a API antiga: qualquer id de galeria desenha o estudo neutro.
  function desenhar(galeriaId, legenda, ctx) {
    return carta(estudo, opcoesDe(Object.assign({ nome: legenda }, ctx || {})));
  }

  function mostrar(alvo, retrato, contexto) {
    alvo.replaceChildren();
    var o = opcoesDe(contexto, alvo);
    alvo.classList.toggle("retrato-em-carta", !o.compacto);
    if (retrato && retrato.tipo === "upload" && retrato.url) {
      alvo.appendChild(carta(imagem(retrato.url), o));
      return;
    }
    alvo.appendChild(carta(estudo, o));
  }

  // Seletor: o estudo (padrão) ou a imagem do jogador. aoEscolher recebe {galeria: id} ou {arquivo: File}.
  function montarSeletor(alvo, ctx, atual, aoEscolher) {
    alvo.replaceChildren();
    var galeria = document.createElement("div");
    galeria.className = "retrato-galeria";
    galeria.setAttribute("role", "group");
    galeria.setAttribute("aria-label", "Retrato");
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "retrato-opcao";
    botao.dataset.galeria = "neutro";
    botao.setAttribute("aria-pressed", !atual || atual.tipo !== "upload" ? "true" : "false");
    botao.appendChild(carta(estudo, { compacto: true, rotulo: "Estudo de proporção" }));
    var nome = document.createElement("span");
    nome.className = "retrato-opcao-nome";
    nome.textContent = "Estudo (padrão)";
    var leitor = document.createElement("span");
    leitor.className = "visually-hidden";
    leitor.textContent = "Usar retrato: ";
    botao.prepend(leitor);
    botao.appendChild(nome);
    botao.addEventListener("click", function () {
      botao.setAttribute("aria-pressed", "true");
      aoEscolher({ galeria: "neutro" });
    });
    galeria.appendChild(botao);
    var envio = document.createElement("label");
    envio.className = "retrato-envio";
    var arquivo = document.createElement("input");
    arquivo.type = "file";
    arquivo.accept = "image/png,image/jpeg,image/webp";
    arquivo.className = "visually-hidden";
    var rotulo = document.createElement("span");
    rotulo.textContent = "Enviar a imagem do seu herói";
    var dica = document.createElement("small");
    dica.textContent = "Quem você quiser ser. PNG, JPG ou WEBP, até 2 MB; aparece dentro da carta.";
    envio.append(arquivo, rotulo, dica);
    arquivo.addEventListener("change", function () {
      var file = arquivo.files && arquivo.files[0];
      if (!file) return;
      botao.setAttribute("aria-pressed", "false");
      aoEscolher({ arquivo: file });
    });
    alvo.append(galeria, envio);
  }

  window.rpgRetrato = { desenhar: desenhar, mostrar: mostrar, montarSeletor: montarSeletor, romano: romano };
})();
