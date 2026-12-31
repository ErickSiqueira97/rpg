// Desenhos dos cosméticos que não são da mesa 3D: selo de pronto e marcador no mapa.
// Usado pela campanha em grupo (selo), pelo mapa (marcador) e pela prévia da Loja.
// API: window.rpgCosmeticos = { selo(visual, tamanho), marcadorD(visual), SELOS, MARCADORES, previa(encaixe, visual, heroi) }
(function () {
  var NS = "http://www.w3.org/2000/svg";
  function s(tag, attrs, filhos) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, String(attrs[k])); });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(f); });
    return n;
  }
  function estrela(pontas, r1, r2) {
    var d = "";
    for (var i = 0; i < pontas * 2; i++) {
      var r = i % 2 ? r2 : r1, a = (Math.PI * i) / pontas - Math.PI / 2;
      d += (i ? " L" : "M") + (r * Math.cos(a)).toFixed(2) + " " + (r * Math.sin(a)).toFixed(2);
    }
    return d + " Z";
  }
  var CANECA = "M-6 -6 L4 -6 L4 7 L-6 7 Z M4 -2 C9 -2 9 5 4 5 M-4 -3 L-4 4 M-1 -3 L-1 4";

  // Lacre de cera: cor e o símbolo gravado.
  var SELOS = {
    padrao: { cor: "#8c1c22", borda: "#5e0f14", glifo: "M-5 0 L-1 4 L6 -5" },
    caneca: { cor: "#3d6b35", borda: "#24421f", glifo: CANECA },
    ancora: { cor: "#1f4f5a", borda: "#123138", glifo: "M0 -8 L0 7 M-6 2 C-6 8 6 8 6 2 M-4 -4 L4 -4 M0 -10 A1.6 1.6 0 1 0 0.01 -10" },
    runa: { cor: "#2c4aa8", borda: "#1a2d6b", glifo: "M-3 -8 L-3 8 M-3 -8 L5 -3 L-3 2 L5 8" },
    ouro: { cor: "#b8892a", borda: "#7a5a17", glifo: "M-7 5 L-7 -4 L-3 0 L0 -7 L3 0 L7 -4 L7 5 Z" },
  };
  // Marcador no mapa (o "Você está aqui"): desenho em volta da origem, ~24 px.
  var MARCADORES = {
    navio: "M-11 2 L11 2 L7 8 L-7 8 Z M0 2 L0 -11 M0 -10 L8 -1 L0 -1 Z",
    estrela: estrela(8, 12, 5),
    chama: "M0 -12 C7 -4 8 3 4 8 C2 11 -2 11 -4 8 C-8 3 -5 -3 0 -12 Z M0 -2 C3 2 3 5 1 7 C-1 8 -3 6 -2 3 C-2 1 -1 0 0 -2 Z",
    caneca: CANECA.replace(/-?\d+/g, function (n) { return String(Math.round(Number(n) * 1.5)); }),
  };

  function selo(visual, tamanho) {
    var t = SELOS[visual] || SELOS.padrao;
    var borda = "";
    for (var i = 0; i < 16; i++) {
      var a = (Math.PI * 2 * i) / 16, r = i % 2 ? 11 : 12.5;
      borda += (i ? " L" : "M") + (r * Math.cos(a)).toFixed(2) + " " + (r * Math.sin(a)).toFixed(2);
    }
    return s("svg", { viewBox: "-14 -14 28 28", width: tamanho || 28, height: tamanho || 28, "aria-hidden": "true", class: "selo-cera" }, [
      s("path", { d: borda + " Z", fill: t.cor, stroke: t.borda, "stroke-width": 1 }),
      s("circle", { r: 8.5, fill: "none", stroke: t.borda, "stroke-width": 0.8, "stroke-opacity": 0.8 }),
      s("path", { d: t.glifo, fill: "none", stroke: "#f6e7cf", "stroke-width": 1.5, "stroke-linecap": "round", "stroke-linejoin": "round", transform: "scale(0.75)" }),
    ]);
  }

  function marcadorD(visual) {
    return MARCADORES[visual] || "";
  }

  // Prévia na Loja para os espaços que não rolam dados. heroi (opcional, a vitrine dos Rankings): a moldura sai com o
  // herói de verdade dentro — {nome, nivel, retrato, racaId, corpo}. Sem heroi (Loja, Coleção), a carta de exemplo.
  function previa(encaixe, visual, heroi) {
    var caixa = document.createElement("div");
    caixa.className = "cosmetico-previa";
    if (encaixe === "selo") {
      caixa.appendChild(selo(visual, 96));
    } else if (encaixe === "marcador") {
      var svg = s("svg", { viewBox: "-40 -40 80 80", width: 120, height: 120, "aria-hidden": "true" }, [
        s("rect", { x: -40, y: -40, width: 80, height: 80, fill: "#efe2c0" }),
        s("path", { d: "M-40 10 C-20 0 0 18 40 4", fill: "none", stroke: "#3f5b60", "stroke-width": 1.2 }),
      ]);
      var d = marcadorD(visual);
      svg.appendChild(d ? s("path", { d: d, fill: "#b3302a", stroke: "#2e2014", "stroke-width": 1.6, "stroke-linejoin": "round" })
        : s("g", {}, [s("circle", { r: 17, fill: "none", stroke: "#b3302a", "stroke-width": 3 }), s("circle", { r: 11, fill: "#b3302a", stroke: "#2e2014", "stroke-width": 2 })]));
      caixa.appendChild(svg);
    } else if (encaixe === "moldura" && window.rpgRetrato && heroi && window.rpgRetrato.cartaDoHeroi) {
      caixa.appendChild(window.rpgRetrato.cartaDoHeroi(heroi.retrato || null, {
        nome: heroi.nome || "", nivel: heroi.nivel || 0, moldura: visual, racaId: heroi.racaId || "", corpo: heroi.corpo || "" }));
    } else if (encaixe === "moldura" && window.rpgRetrato) {
      caixa.appendChild(window.rpgRetrato.desenhar("neutro", "Seu herói", { nivel: 3, moldura: visual }));
    }
    return caixa;
  }

  window.rpgCosmeticos = { selo: selo, marcadorD: marcadorD, SELOS: SELOS, MARCADORES: MARCADORES, previa: previa };
})();
