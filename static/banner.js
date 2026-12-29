// Banner das histórias: uma gravura desenhada a partir da descrição que o servidor manda
// (app/banners.py): cenário, até 3 elementos, a paleta do mundo e uma semente (variação estável).
// História com pintura (banner.imagem) não passa pela gravura: é um <img> em cover, que enche a capa em qualquer proporção.
// A gravura fica para quem não tem pintura e para a pintura que não carregou. Antes ela era o fundo de espera, e a tela
// abria com os banners antigos e piscava para as pinturas.
// API: window.rpgBanner.desenhar(banner, { titulo }) -> <img> ou <svg>
(function () {
  var NS = "http://www.w3.org/2000/svg";
  function s(tag, attrs, filhos) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { if (attrs[k] != null) n.setAttribute(k, String(attrs[k])); });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(f); });
    return n;
  }
  function aleatorio(semente) {
    var x = (semente >>> 0) || 1;
    return function () { x ^= x << 13; x >>>= 0; x ^= x >> 17; x ^= x << 5; x >>>= 0; return (x % 10000) / 10000; };
  }

  var PALETAS = {
    vespera: { ceu: ["#efe2c0", "#cdb586"], tinta: "#2e2014", acento: "#b3302a", agua: "#9db3b4", terra: "#d9c28f", luz: "#f6d57a" },
    cinza: { ceu: ["#d8d2c8", "#6f6861"], tinta: "#231d19", acento: "#d9772b", agua: "#8f8a84", terra: "#a89f94", luz: "#ffb36b" },
    avesso: { ceu: ["#3d2c4f", "#140d1c"], tinta: "#efe3ff", acento: "#c79a45", agua: "#4d3a63", terra: "#2a1f38", luz: "#c3a6ff" },
    aquarela: { ceu: ["#f6d6e1", "#cfe3f3"], tinta: "#2e2014", acento: "#5e2d8c", agua: "#9fc9d9", terra: "#d7e3b8", luz: "#ffd27a" },
    bronze: { ceu: ["#efd3a0", "#8a5d2a"], tinta: "#2a1a0c", acento: "#3f5b60", agua: "#a9915f", terra: "#b8894a", luz: "#fff0b8" },
    nevoa: { ceu: ["#dcd6c8", "#a39d90"], tinta: "#4a4238", acento: "#7d7366", agua: "#b9b3a7", terra: "#bdb6a8", luz: "#efe9dc" },
  };

  // Elementos em gravura, desenhados numa caixa de 100 x 100 com o centro em (50, 50).
  var MOTIVOS = {
    farol: [["M38 92 L44 30 L56 30 L62 92 Z", "claro"], ["M42 50 L58 50 L59 58 L41 58 Z M40 72 L60 72 L61 80 L39 80 Z", "acento"],
      ["M40 30 L60 30 L60 22 L40 22 Z", "luz"], ["M38 22 L50 10 L62 22 Z", "acento"],
      ["M64 20 L94 8 M64 26 L96 26 M36 20 L6 8 M36 26 L4 26", "traco"]],
    sino: [["M30 72 C30 40 36 22 50 22 C64 22 70 40 70 72 L76 80 L24 80 Z", "claro"], ["M44 80 C44 88 56 88 56 80", "acento"],
      ["M50 22 L50 12 M44 12 L56 12", "traco"], ["M34 60 L66 60", "traco"]],
    serpente: [["M10 80 C25 50 40 90 55 60 C68 34 80 64 92 36", "corpo"], ["M88 30 C96 26 100 36 92 42 C88 40 86 36 88 30 Z", "acento"]],
    caranguejo: [["M28 62 C28 46 72 46 72 62 C72 74 28 74 28 62 Z", "acento"], ["M28 54 L14 40 L20 34 M14 40 L8 46 M72 54 L86 40 L80 34 M86 40 L92 46", "traco"],
      ["M34 72 L26 86 M44 74 L40 88 M56 74 L60 88 M66 72 L74 86", "traco"], ["M42 50 L42 44 M58 50 L58 44", "traco"]],
    navio: [["M12 66 L88 66 L78 82 L22 82 Z", "madeira"], ["M50 66 L50 12 M30 66 L30 28 M70 66 L70 32", "traco"],
      ["M50 16 C62 20 64 40 50 46 C38 40 40 20 50 16 Z M30 30 C40 34 40 50 30 54 C22 50 22 34 30 30 Z M70 34 C80 38 80 52 70 56 C62 52 62 38 70 34 Z", "claro"],
      ["M50 12 L62 8 L50 4", "acento"]],
    caveira: [["M30 50 C30 26 70 26 70 50 C70 60 64 64 62 70 L38 70 C36 64 30 60 30 50 Z", "claro"], ["M40 50 A5 5 0 1 0 40.1 50 M60 50 A5 5 0 1 0 60.1 50", "escuro"],
      ["M44 70 L44 78 L56 78 L56 70 M50 70 L50 78", "traco"]],
    livro: [["M50 30 C40 24 22 24 12 28 L12 78 C22 74 40 74 50 80 Z", "claro"], ["M50 30 C60 24 78 24 88 28 L88 78 C78 74 60 74 50 80 Z", "claro"],
      ["M20 40 L42 40 M20 50 L42 50 M58 40 L80 40 M58 50 L80 50 M58 60 L76 60", "traco"]],
    coroa: [["M18 74 L18 40 L34 56 L50 28 L66 56 L82 40 L82 74 Z", "luz"], ["M18 74 L82 74 L82 82 L18 82 Z", "acento"]],
    espada: [["M48 8 L52 8 L54 70 L46 70 Z", "claro"], ["M30 70 L70 70 L70 76 L30 76 Z", "acento"], ["M47 76 L53 76 L53 92 L47 92 Z", "madeira"]],
    chama: [["M50 10 C66 30 74 46 66 66 C62 78 38 78 34 66 C26 46 38 36 50 10 Z", "acento"], ["M50 40 C58 52 58 62 52 70 C46 72 42 66 44 58 C44 52 48 48 50 40 Z", "luz"]],
    caixa: [["M18 44 L82 44 L82 84 L18 84 Z", "madeira"], ["M18 44 C18 28 82 28 82 44", "madeira"], ["M44 52 L56 52 L56 62 L44 62 Z", "luz"],
      ["M18 58 L82 58", "traco"]],
    relogio: [["M28 12 L72 12 L72 18 L28 18 Z M28 82 L72 82 L72 88 L28 88 Z", "madeira"], ["M32 18 C32 40 50 44 50 50 C50 56 32 60 32 82 L68 82 C68 60 50 56 50 50 C50 44 68 40 68 18 Z", "claro"],
      ["M40 76 L60 76 L50 64 Z", "luz"]],
    lua: [["M60 14 A34 34 0 1 0 60 86 A26 26 0 1 1 60 14 Z", "luz"]],
    mascara: [["M14 40 C30 30 70 30 86 40 C84 62 66 70 50 64 C34 70 16 62 14 40 Z", "claro"], ["M32 46 L42 46 M58 46 L68 46", "escuro"]],
    olho: [["M8 50 C30 22 70 22 92 50 C70 78 30 78 8 50 Z", "claro"], ["M50 50 A13 13 0 1 0 50.1 50", "acento"], ["M50 50 A5 5 0 1 0 50.1 50", "escuro"]],
    chave: [["M20 50 A14 14 0 1 0 20.1 50", "luz"], ["M34 50 L90 50 M78 50 L78 62 M88 50 L88 60", "traco"]],
    rasgo: [["M50 4 L44 24 L56 36 L42 54 L58 66 L46 96 L54 96 L66 66 L50 54 L64 36 L52 24 L58 4 Z", "luz"]],
  };

  function cena(g, tipo, p, r, uid) {
    var hach = "url(#" + uid + "h45)";
    var hz = 120 + Math.round(r() * 14);
    if (tipo === "mar") {
      g.appendChild(s("rect", { x: 0, y: hz, width: 600, height: 200 - hz, fill: p.agua }));
      var d = "";
      for (var y = hz + 8; y < 200; y += 10) for (var x = -20 + (y % 20); x < 620; x += 24) d += "M" + x + " " + y + " q6 -4 12 0 ";
      g.appendChild(s("path", { d: d, fill: "none", stroke: p.tinta, "stroke-width": 0.8, "stroke-opacity": 0.45 }));
      g.appendChild(s("path", { d: "M0 " + hz + " L600 " + hz, stroke: p.tinta, "stroke-width": 1.2 }));
    } else if (tipo === "cidade") {
      g.appendChild(s("rect", { x: 0, y: hz + 30, width: 600, height: 60, fill: p.terra }));
      g.appendChild(s("rect", { x: 0, y: hz + 30, width: 600, height: 60, fill: hach, "fill-opacity": 0.6 }));
      var c = "";
      for (var i = 0, xx = 0; xx < 600; i++) {
        var w = 30 + Math.round(r() * 30), h = 30 + Math.round(r() * 40);
        c += "M" + xx + " " + (hz + 30) + " L" + xx + " " + (hz + 30 - h) + " L" + (xx + w / 2) + " " + (hz + 30 - h - 18) + " L" + (xx + w) + " " + (hz + 30 - h) + " L" + (xx + w) + " " + (hz + 30) + " ";
        xx += w + 4;
      }
      g.appendChild(s("path", { d: c, fill: p.terra, stroke: p.tinta, "stroke-width": 1, "fill-opacity": 0.9 }));
      g.appendChild(s("path", { d: c, fill: hach, "fill-opacity": 0.45 })); // fundo mais leve que o motivo da frente
    } else if (tipo === "abismo") {
      g.appendChild(s("rect", { x: 0, y: hz, width: 600, height: 200 - hz, fill: p.terra }));
      g.appendChild(s("ellipse", { cx: 300, cy: hz + 40, rx: 150, ry: 32, fill: p.tinta, "fill-opacity": 0.85 }));
      var esp = "";
      for (var k = 0; k < 140; k++) {
        var a = k * 0.22, rr = 140 - k;
        esp += (k ? " L" : "M") + (300 + rr * Math.cos(a)).toFixed(1) + " " + (hz + 40 + rr * 0.21 * Math.sin(a)).toFixed(1);
      }
      g.appendChild(s("path", { d: esp, fill: "none", stroke: p.luz, "stroke-width": 1, "stroke-opacity": 0.6 }));
    } else if (tipo === "torre" || tipo === "ruina" || tipo === "campo") {
      var m = "M0 200 L0 " + (hz + 20);
      for (var t = 0; t <= 600; t += 60) m += " Q" + (t + 30) + " " + (hz - 10 + Math.round(r() * 30)) + " " + (t + 60) + " " + (hz + 10 + Math.round(r() * 20));
      g.appendChild(s("path", { d: m + " L600 200 Z", fill: p.terra, stroke: p.tinta, "stroke-width": 1.2 }));
      g.appendChild(s("path", { d: m + " L600 200 Z", fill: hach, "fill-opacity": 0.6 }));
      if (tipo === "ruina") {
        [120, 180, 420, 480].forEach(function (x) {
          var h = 40 + Math.round(r() * 30);
          g.appendChild(s("path", { d: "M" + x + " " + (hz + 20) + " L" + x + " " + (hz + 20 - h) + " L" + (x + 16) + " " + (hz + 26 - h) + " L" + (x + 16) + " " + (hz + 20) + " Z", fill: p.ceu[0], stroke: p.tinta, "stroke-width": 1 }));
        });
      }
    } else if (tipo === "nevoa") {
      for (var n = 0; n < 5; n++) {
        g.appendChild(s("path", { d: "M-20 " + (60 + n * 28) + " C150 " + (40 + n * 28) + " 300 " + (80 + n * 28) + " 620 " + (50 + n * 28), fill: "none", stroke: "#fff", "stroke-width": 18, "stroke-opacity": 0.35 }));
      }
    }
    return hz;
  }

  // Gravura à pena (docs/arte/ART-BIBLE.md §4): papel e tinta, sem cor chapada. O tom escuro (acento) é hachura a 45°,
  // a madeira é contra-hachura, a luz fica limpa; a luz vem do alto à esquerda, então o lado direito de toda forma leva
  // hachura de sombra (máscara uid+"m").
  function motivo(id, p, x, y, tam, uid) {
    var partes = MOTIVOS[id];
    if (!partes) return null;
    var url = function (k) { return "url(#" + uid + k + ")"; };
    var g = s("g", { transform: "translate(" + (x - tam / 2) + " " + (y - tam / 2) + ") scale(" + tam / 100 + ")" });
    partes.forEach(function (parte) {
      var d = parte[0], estilo = parte[1];
      if (estilo === "traco") g.appendChild(s("path", { d: d, fill: "none", stroke: p.tinta, "stroke-width": 2.4, "stroke-linecap": "round" }));
      else if (estilo === "corpo") {
        g.appendChild(s("path", { d: d, fill: "none", stroke: p.tinta, "stroke-width": 15, "stroke-linecap": "round" }));
        g.appendChild(s("path", { d: d, fill: "none", stroke: p.ceu[0], "stroke-width": 11, "stroke-linecap": "round" }));
        g.appendChild(s("path", { d: d, fill: "none", stroke: url("h45"), "stroke-width": 11, "stroke-linecap": "round" }));
      } else if (estilo === "escuro") g.appendChild(s("path", { d: d, fill: p.tinta }));
      else {
        g.appendChild(s("path", { d: d, fill: p.ceu[0] }));
        if (estilo === "acento" || estilo === "madeira") g.appendChild(s("path", { d: d, fill: url("h45") }));
        if (estilo === "madeira") g.appendChild(s("path", { d: d, fill: url("h135") }));
        if (estilo !== "luz") g.appendChild(s("path", { d: d, fill: url("h45"), mask: url("m") }));
        g.appendChild(s("path", { d: d, fill: "none", stroke: p.tinta, "stroke-width": 3, "stroke-linejoin": "round" }));
      }
    });
    return g;
  }

  // Cartão: a versão de 768 px (o banner aparece com até ~700 px). O ?v= é o hash do arquivo, dado pelo servidor
  // (app/banners.py): arte trocada é URL nova, e a guardada pelo navegador nunca aparece no lugar dela.
  var prontas = {}; // as que já carregaram nesta página entram no próprio desenho, sem esperar a rolagem
  function pintura(b, o) {
    var v = b.versao ? "?v=" + b.versao : "";
    var cheia = b.imagem + v, leve = b.imagem.replace(/\.webp$/, "-768.webp") + v;
    var img = document.createElement("img");
    img.className = "banner-pintura";
    img.alt = ""; // o título vem logo abaixo
    img.draggable = false;
    var usar = function (src) { img.dataset.src = src; img.src = src; };
    img.addEventListener("load", function () { prontas[leve] = img.dataset.src; });
    img.addEventListener("error", function () {
      if (leve !== cheia && img.dataset.src === leve) usar(cheia);
      else img.replaceWith(gravura(b, o));
    });
    if (prontas[leve]) { img.decoding = "sync"; usar(prontas[leve]); }
    else if (window.rpgArte && window.rpgArte.adiarImg) window.rpgArte.adiarImg(img, leve);
    else usar(leve);
    return img;
  }

  function desenhar(banner, opcoes) {
    var b = banner || { cena: "campo", motivos: [], paleta: "vespera", semente: 1 };
    return (b.imagem && !b.fechado ? pintura : gravura)(b, opcoes || {});
  }

  var seq = 0;
  function gravura(b, o) {
    var p = PALETAS[b.paleta] || PALETAS.vespera;
    var r = aleatorio(b.semente);
    var uid = "bn" + (++seq).toString(36);
    var svg = s("svg", { viewBox: "0 0 600 200", preserveAspectRatio: "xMidYMid slice", class: "banner-svg", role: "img", "aria-label": o.titulo ? "Banner de " + o.titulo : "Banner" });
    var hachura = function (id, giro) { // régua da Art Bible: passo 4, traço 0,8 em tinta a 55%
      return s("pattern", { id: uid + id, width: 4, height: 4, patternUnits: "userSpaceOnUse", patternTransform: "rotate(" + giro + ")" },
        [s("line", { x1: 0, y1: 0, x2: 0, y2: 4, stroke: p.tinta, "stroke-width": 0.8, "stroke-opacity": 0.55 })]);
    };
    svg.appendChild(s("defs", {}, [
      s("linearGradient", { id: uid + "c", x1: 0, y1: 0, x2: 0, y2: 1 }, [s("stop", { offset: 0, "stop-color": p.ceu[0] }), s("stop", { offset: 1, "stop-color": p.ceu[1] })]),
      s("pattern", { id: uid + "h", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" },
        [s("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: p.tinta, "stroke-width": 0.6, "stroke-opacity": 0.12 })]),
      hachura("h45", 45), hachura("h135", 135),
      // sombra do lado direito de cada forma: a máscara vale pela caixa da própria forma
      s("linearGradient", { id: uid + "g" }, [s("stop", { offset: 0.45, "stop-color": "#000" }), s("stop", { offset: 0.62, "stop-color": "#fff" })]),
      s("mask", { id: uid + "m", maskContentUnits: "objectBoundingBox" }, [s("rect", { width: 1, height: 1, fill: "url(#" + uid + "g)" })]),
      s("radialGradient", { id: uid + "v", cx: "50%", cy: "50%", r: "70%" }, [s("stop", { offset: "60%", "stop-color": "#000", "stop-opacity": 0 }), s("stop", { offset: "100%", "stop-color": "#000", "stop-opacity": 0.35 })]),
    ]));
    svg.appendChild(s("rect", { width: 600, height: 200, fill: "url(#" + uid + "c)" }));
    svg.appendChild(s("rect", { width: 600, height: 120, fill: "url(#" + uid + "h)" }));
    var g = s("g");
    svg.appendChild(g);
    var hz = cena(g, b.cena, p, r, uid);
    var lista = (b.motivos || []).slice(0, 3);
    var lua = lista.indexOf("lua");
    if (lua >= 0) { // a lua vai ao céu, à direita
      lista.splice(lua, 1);
      svg.appendChild(motivo("lua", p, 520, 46, 54, uid));
    }
    // Composição: o primeiro motivo (o de mais peso) ao centro e maior, os outros menores ao lado; todos de pé no chão,
    // com a sombra projetada à direita, em vez de soltos no céu.
    var chao = hz + 34;
    var vagas = lista.length === 1 ? [[300, 128]] : lista.length === 2 ? [[250, 124], [420, 92]]
      : [[300, 124], [160, 88], [440, 88]];
    lista.forEach(function (id, i) {
      if (!MOTIVOS[id]) return;
      var x = vagas[i][0] + Math.round((r() - 0.5) * 20), tam = vagas[i][1];
      svg.appendChild(s("ellipse", { cx: x + tam * 0.14, cy: chao - tam * 0.04, rx: tam * 0.4, ry: tam * 0.06, fill: "url(#" + uid + "h45)" }));
      svg.appendChild(motivo(id, p, x, chao - tam * 0.42, tam, uid));
    });
    svg.appendChild(s("rect", { width: 600, height: 200, fill: "url(#" + uid + "v)" }));
    if (b.fechado) svg.appendChild(s("text", { x: 300, y: 108, "text-anchor": "middle", class: "banner-nevoa" }, [document.createTextNode("Sob a névoa")]));
    svg.appendChild(s("rect", { x: 3, y: 3, width: 594, height: 194, fill: "none", stroke: p.tinta, "stroke-width": 2 }));
    svg.appendChild(s("rect", { x: 9, y: 9, width: 582, height: 182, fill: "none", stroke: p.tinta, "stroke-width": 0.8, "stroke-opacity": 0.7 }));
    return svg;
  }

  window.rpgBanner = { desenhar: desenhar };
})();
