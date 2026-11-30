// Retratos em busto (docs/arte/ART-BIBLE.md): SVG montado de partes, sem imagens de fora nem sorteio.
// Raça decide rosto e cabeça (orelhas, chifres, focinho, placas, auréola); classe decide roupa,
// peça de cabeça e emblema. Mesmo enquadramento 3:4, mesma luz (alto à esquerda), mesma paleta.
// O jogador também pode enviar a própria imagem. API: window.rpgRetrato {desenhar, mostrar, montarSeletor}.
(function () {
  var A = window.rpgArte;
  var el = A.el;

  // ------------------------------------------------------------------ cores (só tokens do tema)
  var PELE = {
    padrao: "color-mix(in srgb, var(--sepia-claro) 42%, var(--papel))",
    escura: "color-mix(in srgb, var(--sepia) 62%, var(--papel))",
    pedra: "color-mix(in srgb, var(--tinta) 32%, var(--papel))",
    rubra: "color-mix(in srgb, var(--carmim) 42%, var(--papel))",
    dourada: "color-mix(in srgb, var(--ouro) 40%, var(--papel))",
    palida: "color-mix(in srgb, var(--tinta) 12%, var(--papel))",
    pelo: "color-mix(in srgb, var(--sepia) 72%, var(--papel))",
    metal: "color-mix(in srgb, var(--ouro) 35%, var(--tinta) 30%)",
  };
  var COR = {
    tecido: "color-mix(in srgb, var(--carmim) 55%, var(--papel))",
    tecidoEscuro: "color-mix(in srgb, var(--tinta) 72%, var(--papel))",
    couro: "color-mix(in srgb, var(--sepia) 78%, var(--papel))",
    metal: "color-mix(in srgb, var(--ouro) 45%, var(--tinta) 25%)",
    ouro: "var(--ouro)",
    linho: "color-mix(in srgb, var(--papel) 85%, var(--ouro))",
    verde: "color-mix(in srgb, var(--sepia) 55%, var(--tinta) 30%)",
    cabelo: "color-mix(in srgb, var(--tinta) 75%, var(--sepia))",
  };
  var TRACO = "stroke:var(--tinta);stroke-width:1;stroke-linejoin:round;stroke-linecap:round";

  function forma(tag, attrs, cor, extra) {
    var a = Object.assign({}, attrs);
    a.style = (cor ? "fill:" + cor + ";" : "fill:none;") + TRACO + (extra ? ";" + extra : "");
    return el(tag, a);
  }
  function linha(d, largura, cor) {
    return el("path", { d: d, class: "arte-linha", style: "fill:none;stroke:" + (cor || "var(--tinta)") + ";stroke-width:" + (largura || 0.8) + ";stroke-linecap:round" });
  }
  function espelho(d) {
    return d.replace(/(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)/g, function (_, x, y) { return (120 - Number(x)) + " " + y; });
  }
  function par(d, cor) { return [forma("path", { d: d }, cor), forma("path", { d: espelho(d) }, cor)]; }

  // ------------------------------------------------------------------ raças: rosto e cabeça
  // largura (meia), queixo, tamanho do corpo, pele, orelha, extras.
  var RACAS = {
    humano: {},
    feral: { pele: "pelo", orelha: "animal", focinho: true },
    licantropo: { pele: "pelo", orelha: "animal", focinho: true, presas: true, ombros: 52 },
    rochoso: { pele: "pedra", largura: 21, barba: true, ombros: 54 },
    longevo: { orelha: "longa", largura: 15 },
    noturno: { pele: "palida", orelha: "longa", olhos: "brilho", largura: 15 },
    miudo: { largura: 16, escala: 0.86, orelha: "redonda" },
    pequenino: { largura: 17, escala: 0.84, bochecha: true },
    meio_gigante: { largura: 21, ombros: 58, queixo: 1.2, pele: "escura" },
    sangue_de_colosso: { largura: 22, ombros: 58, queixo: 1.25, pele: "pedra", runa: "testa" },
    oni: { pele: "rubra", chifres: "curtos", presas: true },
    marcado_abissal: { pele: "rubra", chifres: "curvos", olhos: "brilho" },
    sangue_de_dragao: { pele: "dourada", chifres: "dragao", escamas: true },
    estelar: { pele: "dourada", aureola: "estrelas", olhos: "brilho" },
    iluminado: { pele: "dourada", aureola: "anel" },
    receptaculo: { runa: "rosto", olhos: "brilho" },
    espirito_amaldicoado: { pele: "palida", espirito: true, olhos: "vazio" },
    automato: { pele: "metal", placas: true, orelha: "nenhuma", olhos: "lente" },
    morto_andante: { pele: "palida", olhos: "vazio", costura: true, largura: 16 },
  };

  // ------------------------------------------------------------------ classes: roupa e cabeça
  var CLASSES = {
    espadachim: { roupa: "armadura", cabeca: "cabelo", emblema: "espada" },
    sentinela: { roupa: "armadura", cabeca: "elmo", emblema: "escudo" },
    furioso: { roupa: "pele", cabeca: "selvagem", pintura: true },
    cacador: { roupa: "couro", cabeca: "capuz", corCapuz: "verde", emblema: "flecha" },
    sombra: { roupa: "couro", cabeca: "mascara", corCapuz: "tecidoEscuro" },
    punho_de_aura: { roupa: "gi", cabeca: "faixa" },
    exorcista: { roupa: "tunica", cabeca: "capuz", corCapuz: "tecidoEscuro", gola: true, emblema: "selo" },
    grimorista: { roupa: "tunica", cabeca: "chapeu", emblema: "livro" },
    desperto: { roupa: "tunica", cabeca: "cabelo", aura: true },
    invocador: { roupa: "tunica", cabeca: "capuz", corCapuz: "tecido", emblema: "circulo" },
    alquimista: { roupa: "colete", cabeca: "oculos", emblema: "frasco" },
    artifice: { roupa: "colete", cabeca: "oculos", emblema: "engrenagem" },
    devoto: { roupa: "tunica", cabeca: "cabelo", aureola: "anel", estola: true, emblema: "chama" },
    idolo: { roupa: "gibao", cabeca: "plumas" },
    cozinheiro_de_batalha: { roupa: "avental", cabeca: "touca" },
  };

  function perfil(galeriaId) {
    var id = galeriaId || "neutro";
    if (id.indexOf("raca:") === 0) return { raca: RACAS[id.slice(5)] || {}, classe: { roupa: "manto", cabeca: "cabelo" } };
    if (id.indexOf("classe:") === 0) return { raca: {}, classe: CLASSES[id.slice(7)] || { roupa: "manto", cabeca: "capuz" } };
    return { raca: {}, classe: { roupa: "manto", cabeca: "capuz", corCapuz: "couro", sombraRosto: true } };
  }

  // ------------------------------------------------------------------ partes
  function cabecaPath(w, queixo) {
    var q = 92 + 6 * (queixo - 1);
    return "M60 34 C" + (60 + w * 1.05) + " 34 " + (60 + w) + " 52 " + (60 + w) + " 64 C" + (60 + w) + " 78 " + (60 + w * 0.62) + " " + q + " 60 " + (q + 2)
      + " C" + (60 - w * 0.62) + " " + q + " " + (60 - w) + " 78 " + (60 - w) + " 64 C" + (60 - w) + " 52 " + (60 - w * 1.05) + " 34 60 34 Z";
  }

  function tronco(s) {
    return "M" + (60 - s) + " 162 L" + (60 - s) + " 140 Q" + (60 - s) + " 118 " + (60 - s * 0.42) + " 112 L" + (60 + s * 0.42) + " 112 Q" + (60 + s) + " 118 " + (60 + s) + " 140 L" + (60 + s) + " 162 Z";
  }

  function roupa(c, s) {
    var t = tronco(s);
    var partes = [];
    switch (c.roupa) {
      case "armadura":
        partes.push(forma("path", { d: t }, COR.metal));
        partes.push(forma("path", { d: "M46 112 L74 112 L70 126 L50 126 Z" }, COR.metal));
        partes = partes.concat(par("M" + (60 - s) + " 128 Q" + (60 - s) + " 112 " + (60 - s * 0.35) + " 112 Q" + (60 - s * 0.2) + " 122 " + (60 - s * 0.45) + " 134 Q" + (60 - s * 0.8) + " 138 " + (60 - s) + " 128 Z", COR.metal));
        partes.push(linha("M60 126 L60 162", 0.7));
        break;
      case "pele":
        partes.push(forma("path", { d: t }, COR.couro));
        partes.push(forma("path", { d: "M" + (60 - s) + " 126 Q60 104 " + (60 + s) + " 126 L" + (60 + s * 0.8) + " 132 L" + (60 + s * 0.5) + " 124 L" + (60 + s * 0.2) + " 132 L60 124 L" + (60 - s * 0.2) + " 132 L" + (60 - s * 0.5) + " 124 L" + (60 - s * 0.8) + " 132 Z" }, PELE.pelo));
        break;
      case "couro":
        partes.push(forma("path", { d: t }, COR.couro));
        partes.push(linha("M" + (60 - s * 0.7) + " 118 L" + (60 + s * 0.6) + " 162", 2.4, "color-mix(in srgb, var(--tinta) 70%, var(--sepia))"));
        break;
      case "gi":
        partes.push(forma("path", { d: t }, COR.linho));
        partes.push(linha("M48 112 L66 150 M72 112 L58 136", 1.1));
        break;
      case "tunica":
        partes.push(forma("path", { d: t }, c.estola ? COR.linho : COR.tecido));
        partes.push(forma("path", { d: "M48 112 L60 134 L72 112 Z" }, PELE.padrao));
        break;
      case "colete":
        partes.push(forma("path", { d: t }, COR.linho));
        partes.push(forma("path", { d: "M" + (60 - s) + " 162 L" + (60 - s) + " 140 Q" + (60 - s) + " 118 " + (60 - s * 0.42) + " 112 L54 112 L54 162 Z" }, COR.couro));
        partes.push(forma("path", { d: espelho("M" + (60 - s) + " 162 L" + (60 - s) + " 140 Q" + (60 - s) + " 118 " + (60 - s * 0.42) + " 112 L54 112 L54 162 Z") }, COR.couro));
        break;
      case "gibao":
        partes.push(forma("path", { d: t }, COR.tecido));
        partes.push(forma("path", { d: "M42 114 Q60 124 78 114 Q76 122 60 126 Q44 122 42 114 Z" }, COR.linho));
        break;
      case "avental":
        partes.push(forma("path", { d: t }, COR.tecidoEscuro));
        partes.push(forma("path", { d: "M46 120 L74 120 L78 162 L42 162 Z" }, COR.linho));
        partes.push(forma("path", { d: "M50 112 L70 112 L66 120 L54 120 Z" }, COR.tecido));
        break;
      default: // manto de viajante
        partes.push(forma("path", { d: t }, COR.couro));
        partes.push(forma("path", { d: "M44 112 Q60 122 76 112 L74 120 Q60 128 46 120 Z" }, COR.tecidoEscuro));
        partes.push(forma("circle", { cx: 60, cy: 124, r: 2.6 }, COR.ouro));
    }
    if (c.estola) partes = partes.concat(par("M50 112 L54 112 L52 162 L46 162 Z", COR.ouro));
    if (c.gola) partes.push(forma("path", { d: "M44 106 L52 114 L60 108 L68 114 L76 106 L74 118 L46 118 Z" }, COR.tecidoEscuro));
    return partes;
  }

  function emblema(nome) {
    var y = 146;
    switch (nome) {
      case "espada": return [linha("M60 " + (y - 9) + " L60 " + (y + 9), 1.6, "var(--ouro)"), linha("M55 " + (y + 3) + " L65 " + (y + 3), 1.6, "var(--ouro)")];
      case "escudo": return [forma("path", { d: "M54 138 L66 138 L66 146 Q66 152 60 155 Q54 152 54 146 Z" }, COR.ouro)];
      case "flecha": return [linha("M52 154 L68 138 M68 138 L63 138 M68 138 L68 143", 1.4, "var(--ouro)")];
      case "selo": return [forma("circle", { cx: 60, cy: y, r: 6 }, COR.ouro), linha("M60 141 L60 151 M55 146 L65 146", 1, "var(--tinta)")];
      case "livro": return [forma("path", { d: "M52 140 L60 142 L68 140 L68 152 L60 154 L52 152 Z" }, COR.ouro), linha("M60 142 L60 154", 0.8)];
      case "circulo": return [forma("circle", { cx: 60, cy: y, r: 7 }, null, "stroke:var(--ouro);stroke-width:1.3"), linha("M60 139 L66 150 L54 150 Z", 0.9, "var(--ouro)")];
      case "frasco": return [forma("path", { d: "M58 138 L62 138 L62 142 Q67 145 66 150 Q65 154 60 154 Q55 154 54 150 Q53 145 58 142 Z" }, COR.ouro)];
      case "engrenagem": return [forma("circle", { cx: 60, cy: y, r: 6 }, COR.ouro), forma("circle", { cx: 60, cy: y, r: 2.2 }, COR.couro)];
      case "chama": return [forma("path", { d: "M60 137 Q66 144 63 150 Q61 154 60 154 Q55 152 56 146 Q57 142 60 137 Z" }, COR.ouro)];
      default: return [];
    }
  }

  function orelhas(r, w, pele) {
    switch (r.orelha) {
      case "nenhuma": return [];
      case "longa": return par("M" + (60 - w + 1) + " 60 L" + (60 - w - 13) + " 46 L" + (60 - w + 1) + " 70 Z", pele);
      case "animal": return par("M" + (60 - w + 4) + " 42 L" + (60 - w - 6) + " 24 L" + (60 - w + 13) + " 36 Z", pele);
      case "redonda": return par("M" + (60 - w + 1) + " 58 Q" + (60 - w - 9) + " 56 " + (60 - w - 7) + " 66 Q" + (60 - w - 4) + " 74 " + (60 - w + 1) + " 72 Z", pele);
      default: return par("M" + (60 - w + 1) + " 60 Q" + (60 - w - 6) + " 60 " + (60 - w - 5) + " 67 Q" + (60 - w - 3) + " 73 " + (60 - w + 1) + " 72 Z", pele);
    }
  }

  function olhos(r) {
    var tipo = r.olhos || "normal";
    if (tipo === "lente") return [forma("circle", { cx: 53, cy: 64, r: 3.4 }, "var(--ouro)"), forma("circle", { cx: 67, cy: 64, r: 3.4 }, "var(--ouro)")];
    if (tipo === "vazio") return [el("ellipse", { cx: 53, cy: 64, rx: 3.6, ry: 3, class: "arte-sem-volume", style: "fill:color-mix(in srgb, var(--tinta) 80%, transparent)" }),
      el("ellipse", { cx: 67, cy: 64, rx: 3.6, ry: 3, class: "arte-sem-volume", style: "fill:color-mix(in srgb, var(--tinta) 80%, transparent)" })];
    var cor = tipo === "brilho" ? "var(--ouro)" : "var(--tinta)";
    return [
      el("path", { d: "M49 64 Q53 61 57 64 Q53 66 49 64 Z", class: "arte-sem-volume", style: "fill:" + cor }),
      el("path", { d: "M63 64 Q67 61 71 64 Q67 66 63 64 Z", class: "arte-sem-volume", style: "fill:" + cor }),
      linha("M48 59 Q53 56 57 58 M63 58 Q67 56 72 59", 1),
    ];
  }

  function rosto(r) {
    var partes = olhos(r);
    if (r.focinho) {
      partes.push(forma("path", { d: "M52 70 Q60 66 68 70 Q70 80 60 84 Q50 80 52 70 Z" }, PELE.pelo));
      partes.push(forma("path", { d: "M57 72 L63 72 L60 76 Z" }, "var(--tinta)"));
      partes.push(linha("M60 76 L60 80 M55 81 Q60 84 65 81", 0.9));
    } else {
      partes.push(linha("M60 66 L58 75 L61 76", 0.8));
      partes.push(linha("M54 82 Q60 84 66 82", 1));
    }
    if (r.presas) partes.push(linha("M55 82 L56 86 M65 82 L64 86", 1.2, "var(--papel)"));
    if (r.bochecha) partes.push(el("circle", { cx: 50, cy: 74, r: 3, class: "arte-sem-volume", style: "fill:var(--carmim);opacity:0.25" }), el("circle", { cx: 70, cy: 74, r: 3, class: "arte-sem-volume", style: "fill:var(--carmim);opacity:0.25" }));
    if (r.costura) partes.push(linha("M46 70 L56 74 M48 68 L48 72 M51 69 L51 73 M54 70 L54 74", 0.7));
    if (r.escamas) partes.push(linha("M46 74 Q48 72 50 74 Q52 72 54 74 M66 74 Q68 72 70 74 Q72 72 74 74", 0.7, "var(--ouro)"));
    if (r.runa === "rosto") partes.push(linha("M52 46 L56 52 L52 58 M68 46 L64 52 L68 58", 1, "var(--ouro)"));
    if (r.runa === "testa") partes.push(linha("M56 44 L60 50 L64 44 M60 50 L60 54", 1.1, "var(--ouro)"));
    return partes;
  }

  function chifres(tipo) {
    if (tipo === "curtos") return par("M50 40 L46 26 L54 36 Z", "var(--papel)");
    if (tipo === "curvos") return par("M48 40 Q36 34 38 18 Q44 30 54 34 Z", COR.tecidoEscuro);
    if (tipo === "dragao") return par("M48 42 Q32 40 30 24 Q40 34 52 36 Z", COR.metal);
    return [];
  }

  function aureola(tipo) {
    if (tipo === "anel") return [el("ellipse", { cx: 60, cy: 30, rx: 22, ry: 6, class: "arte-linha", style: "fill:none;stroke:var(--ouro);stroke-width:2" })];
    if (tipo === "estrelas") return [0, 1, 2, 3, 4].map(function (i) {
      var x = 32 + i * 14, y = i % 2 ? 22 : 30;
      return el("path", { d: "M" + x + " " + (y - 4) + " L" + (x + 1.2) + " " + (y - 1.2) + " L" + (x + 4) + " " + y + " L" + (x + 1.2) + " " + (y + 1.2) + " L" + x + " " + (y + 4) + " L" + (x - 1.2) + " " + (y + 1.2) + " L" + (x - 4) + " " + y + " L" + (x - 1.2) + " " + (y - 1.2) + " Z", class: "arte-sem-volume", style: "fill:var(--ouro)" });
    });
    return [];
  }

  // Peça de cabeça (atrás e na frente do rosto).
  function cabecaClasse(c, w, pele) {
    var atras = [], frente = [];
    var capuz = COR[c.corCapuz || "couro"] || COR.couro;
    switch (c.cabeca) {
      case "capuz":
        atras.push(forma("path", { d: "M60 22 C88 22 " + (64 + w * 1.7) + " 70 " + (66 + w * 1.6) + " 116 L" + (54 - w * 1.6) + " 116 C" + (56 - w * 1.7) + " 70 32 22 60 22 Z" }, capuz));
        frente.push(forma("path", { d: "M60 26 C" + (60 + w * 1.5) + " 26 " + (60 + w * 1.25) + " 52 " + (60 + w * 1.2) + " 72 L" + (60 + w) + " 62 C" + (60 + w) + " 44 " + (60 + w * 0.5) + " 36 60 36 C" + (60 - w * 0.5) + " 36 " + (60 - w) + " 44 " + (60 - w) + " 62 L" + (60 - w * 1.2) + " 72 C" + (60 - w * 1.25) + " 52 " + (60 - w * 1.5) + " 26 60 26 Z" }, capuz));
        break;
      case "mascara":
        atras.push(forma("path", { d: "M60 24 C86 24 " + (64 + w * 1.6) + " 70 " + (66 + w * 1.5) + " 116 L" + (54 - w * 1.5) + " 116 C" + (56 - w * 1.6) + " 70 34 24 60 24 Z" }, capuz));
        frente.push(forma("path", { d: "M60 28 C" + (60 + w * 1.4) + " 28 " + (60 + w * 1.15) + " 50 " + (60 + w * 1.1) + " 58 L" + (60 - w * 1.1) + " 58 C" + (60 - w * 1.15) + " 50 " + (60 - w * 1.4) + " 28 60 28 Z" }, capuz));
        frente.push(forma("path", { d: "M" + (60 - w) + " 68 L" + (60 + w) + " 68 C" + (60 + w * 0.8) + " 84 " + (60 + w * 0.5) + " 94 60 96 C" + (60 - w * 0.5) + " 94 " + (60 - w * 0.8) + " 84 " + (60 - w) + " 68 Z" }, capuz));
        break;
      case "elmo":
        frente.push(forma("path", { d: "M" + (60 - w - 3) + " 70 C" + (60 - w - 4) + " 30 " + (60 + w + 4) + " 30 " + (60 + w + 3) + " 70 L" + (60 + w + 3) + " 84 L" + (60 + w - 4) + " 84 L" + (60 + w - 4) + " 60 L" + (60 - w + 4) + " 60 L" + (60 - w + 4) + " 84 L" + (60 - w - 3) + " 84 Z" }, COR.metal));
        frente.push(forma("path", { d: "M58 58 L62 58 L62 78 L58 78 Z" }, COR.metal));
        frente.push(linha("M60 32 L60 22", 2.4, "var(--carmim)"));
        break;
      case "chapeu":
        frente.push(forma("path", { d: "M26 46 Q60 56 94 46 Q60 38 26 46 Z" }, COR.tecido));
        frente.push(forma("path", { d: "M44 45 L66 0 Q70 -4 72 2 L76 46 Q60 50 44 45 Z" }, COR.tecido));
        frente.push(linha("M46 40 Q60 44 75 40", 1.6, "var(--ouro)"));
        break;
      case "faixa":
        frente.push(forma("path", { d: "M" + (60 - w) + " 46 L" + (60 + w) + " 46 L" + (60 + w) + " 52 L" + (60 - w) + " 52 Z" }, COR.tecido));
        frente.push(linha("M" + (60 + w) + " 49 L" + (60 + w + 12) + " 60 M" + (60 + w) + " 50 L" + (60 + w + 8) + " 66", 1.6, "var(--carmim)"));
        break;
      case "selvagem":
        atras.push(forma("path", { d: "M36 70 Q30 40 44 30 Q50 20 60 26 Q72 18 78 30 Q92 40 84 72 Q80 56 76 50 Q70 40 60 40 Q50 40 44 50 Q40 56 36 70 Z" }, COR.cabelo));
        break;
      case "oculos":
        atras.push(forma("path", { d: cabeloCurto(w) }, COR.cabelo));
        frente.push(linha("M" + (60 - w) + " 44 L" + (60 + w) + " 44", 2, "color-mix(in srgb, var(--tinta) 70%, var(--sepia))"));
        frente.push(forma("circle", { cx: 52, cy: 44, r: 5 }, COR.metal), forma("circle", { cx: 68, cy: 44, r: 5 }, COR.metal));
        frente.push(el("circle", { cx: 52, cy: 44, r: 3, class: "arte-sem-volume", style: "fill:var(--ouro);opacity:0.6" }), el("circle", { cx: 68, cy: 44, r: 3, class: "arte-sem-volume", style: "fill:var(--ouro);opacity:0.6" }));
        break;
      case "plumas":
        frente.push(forma("path", { d: "M28 44 Q60 54 92 44 L84 38 L80 28 Q60 22 40 28 L36 38 Z" }, COR.tecido));
        frente.push(forma("path", { d: "M76 30 Q90 6 106 10 Q92 16 80 32 Z" }, COR.linho));
        break;
      case "touca":
        frente.push(forma("path", { d: "M" + (60 - w) + " 46 L" + (60 - w) + " 30 Q" + (60 - w - 8) + " 18 " + (60 - w + 4) + " 10 Q60 0 " + (60 + w - 4) + " 10 Q" + (60 + w + 8) + " 18 " + (60 + w) + " 30 L" + (60 + w) + " 46 Z" }, COR.linho));
        frente.push(linha("M" + (60 - w) + " 38 L" + (60 + w) + " 38", 0.8));
        break;
      default: // cabelo
        atras.push(forma("path", { d: cabeloCurto(w) }, COR.cabelo));
    }
    return { atras: atras, frente: frente };
  }

  function cabeloCurto(w) {
    return "M" + (60 - w - 1) + " 62 C" + (60 - w - 3) + " 34 " + (60 - w * 0.4) + " 28 60 28 C" + (60 + w * 0.6) + " 28 " + (60 + w + 3) + " 34 " + (60 + w + 1) + " 62 C" + (60 + w - 2) + " 46 " + (60 + w * 0.4) + " 40 60 42 C" + (60 - w * 0.6) + " 40 " + (60 - w + 1) + " 48 " + (60 - w - 1) + " 62 Z";
  }

  // ------------------------------------------------------------------ desenho
  function desenhar(galeriaId, legenda) {
    var p = perfil(galeriaId);
    var r = p.raca, c = p.classe;
    var w = r.largura || 18;
    var s = r.ombros || 48;
    var pele = PELE[r.pele || "padrao"];
    var ing = A.ingredientes("rt");
    var ids = ing.ids;
    var uid = ids.luz + "f";

    var fundo = el("radialGradient", { id: uid, cx: "0.42", cy: "0.32", r: "0.85" }, [
      el("stop", { offset: "0", "stop-color": "var(--papel)", style: "stop-color:color-mix(in srgb, var(--ouro) 18%, var(--papel))" }),
      el("stop", { offset: "1", style: "stop-color:color-mix(in srgb, var(--tinta) 16%, var(--papel))" }),
    ]);
    ing.defs.appendChild(fundo);

    var figura = el("g", { class: "retrato-figura", transform: r.escala ? "translate(" + (60 - 60 * r.escala) + " " + (160 - 160 * r.escala) + ") scale(" + r.escala + ")" : "" });
    aureola(r.aureola || c.aureola).forEach(function (n) { figura.appendChild(n); });
    var cab = cabecaClasse(c, w, pele);
    if (r.espirito) figura.appendChild(el("path", { d: "M34 120 Q30 80 42 60 Q38 90 50 112 Z M86 120 Q90 80 78 60 Q82 90 70 112 Z", class: "arte-sem-volume", style: "fill:var(--tinta);opacity:0.18" }));
    if (c.aura) figura.appendChild(el("ellipse", { cx: 60, cy: 70, rx: 40, ry: 46, class: "arte-sem-volume", style: "fill:none;stroke:var(--ouro);stroke-width:1.2;stroke-dasharray:2 4;opacity:0.7" }));
    cab.atras.forEach(function (n) { figura.appendChild(n); });
    roupa(c, s).forEach(function (n) { figura.appendChild(n); });
    emblema(c.emblema).forEach(function (n) { figura.appendChild(n); });
    figura.appendChild(forma("path", { d: "M" + (60 - 8 - (s - 48) * 0.15) + " 86 L" + (60 + 8 + (s - 48) * 0.15) + " 86 L" + (60 + 10 + (s - 48) * 0.2) + " 114 L" + (60 - 10 - (s - 48) * 0.2) + " 114 Z" }, pele));
    orelhas(r, w, pele).forEach(function (n) { figura.appendChild(n); });
    chifres(r.chifres).forEach(function (n) { figura.appendChild(n); });
    figura.appendChild(forma("path", { d: cabecaPath(w, r.queixo || 1) }, pele));
    if (r.barba) figura.appendChild(forma("path", { d: "M" + (60 - w) + " 70 Q" + (60 - w) + " 96 60 104 Q" + (60 + w) + " 96 " + (60 + w) + " 70 Q60 84 " + (60 - w) + " 70 Z" }, COR.cabelo));
    if (r.placas) figura.appendChild(linha("M60 34 L60 52 M" + (60 - w) + " 64 L" + (60 + w) + " 64", 0.8));
    if (c.sombraRosto) figura.appendChild(el("path", { d: cabecaPath(w, 1), class: "arte-sem-volume", style: "fill:var(--tinta);opacity:0.55" }));
    else rosto(r).forEach(function (n) { figura.appendChild(n); });
    if (c.pintura) figura.appendChild(linha("M47 68 L55 74 M47 72 L55 78 M73 68 L65 74 M73 72 L65 78", 1.4, "var(--carmim)"));
    cab.frente.forEach(function (n) { figura.appendChild(n); });
    A.darVolume(figura, ids);

    var molde = el("rect", { x: "0.5", y: "0.5", width: "119", height: "159", rx: "6", class: "retrato-moldura", style: "fill:url(#" + uid + ");stroke:var(--filete);stroke-width:1" });
    var recorte = el("clipPath", { id: uid + "c" }, [el("rect", { x: "1", y: "1", width: "118", height: "158", rx: "6" })]);
    ing.defs.appendChild(recorte);
    var palco = el("g", { "clip-path": "url(#" + uid + "c)" }, [figura]);
    var svg = el("svg", { viewBox: "0 0 120 160", role: "img", "aria-label": "Retrato: " + (legenda || "anônimo") }, [ing.defs, molde, palco]);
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
      nome.className = "retrato-opcao-nome";
      nome.textContent = legendaDe(id, ctx);
      var leitor = document.createElement("span");
      leitor.className = "visually-hidden";
      leitor.textContent = "Usar retrato: ";
      botao.prepend(leitor);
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

  window.rpgRetrato = { desenhar: desenhar, mostrar: mostrar, montarSeletor: montarSeletor, RACAS: Object.keys(RACAS), CLASSES: Object.keys(CLASSES) };
})();
