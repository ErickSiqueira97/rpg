// Retrato do herói como arcano maior de tarô (docs/arte/ART-BIBLE.md).
// A moldura é do jogo; o rosto é do jogador: dentro do arco vai a imagem que ele enviar (quem ele
// quiser ser). Sem imagem, um estudo de proporção em traço renascentista, neutro de propósito:
// não impõe raça, classe nem cara. O numeral é o nível; a placa, o nome do herói.
// Na vitrine dos Rankings (cartaDoHeroi), sem imagem vai o capuz, não o estudo.
// API: window.rpgRetrato {desenhar, mostrar, montarSeletor, avatar, temImagem, cartaDoHeroi}.
(function () {
  var A = window.rpgArte;
  var el = A.el;
  var TINTA = "#2b1d12", PAPEL = "#eee2c6", SEPIA = "#5a3f27", OURO = "#a8822a";
  var ROMANOS = [["M", 1000], ["CM", 900], ["D", 500], ["CD", 400], ["C", 100], ["XC", 90], ["L", 50], ["XL", 40], ["X", 10], ["IX", 9], ["V", 5], ["IV", 4], ["I", 1]];
  var ARCO = "M32 398 L32 182 A118 118 0 0 1 268 182 L268 398 Z";
  // Molduras (cosméticos): mudam o papel, a tinta e os ornamentos da carta; a janela continua clara.
  var MOLDURAS = {
    padrao: { papel: PAPEL, tinta: TINTA, texto: TINTA, ouro: OURO, janela: ["#e9d9b4", "#d9c39a"] },
    carvalho: { papel: "#7a5330", tinta: "#2a170a", texto: "#f3e2c0", ouro: "#d9b26a", janela: ["#ead3a8", "#d1b07a"], cantos: "cravo" },
    mare: { papel: "#cfe3dc", tinta: "#153c44", texto: "#153c44", ouro: "#2f7d86", janela: ["#e7f0ea", "#c3dbd2"], cantos: "onda" },
    estelar: { papel: "#1f2750", tinta: "#0d1230", texto: "#e6e2ff", ouro: "#c3cbff", janela: ["#ece8f7", "#cfc8e6"], cantos: "estrela" },
    ouro_negro: { papel: "#141014", tinta: "#d4af37", texto: "#e9c766", ouro: "#d4af37", janela: ["#efe3c2", "#d8c08a"], cantos: "losango" },
    assiduo: { papel: "#8a5a2b", tinta: "#2a170a", texto: "#f6e4c2", ouro: "#e0a95a", janela: ["#ecd6ae", "#d2b27f"], cantos: "cravo" },
    companheiro: { papel: "#24493c", tinta: "#0e2219", texto: "#f1e6c4", ouro: "#d9b85a", janela: ["#e9eedf", "#cbd9c2"], cantos: "losango" },
  };
  var seq = 0;

  function romano(n) {
    var v = Math.max(0, Math.floor(Number(n) || 0)), s = "";
    ROMANOS.forEach(function (p) { while (v >= p[1]) { s += p[0]; v -= p[1]; } });
    return s;
  }

  function texto(x, y, conteudo, tamanho, cor) {
    var t = el("text", { x: x, y: y, "text-anchor": "middle" });
    // Pelo CSSOM, não pelo atributo style: a CSP (style-src-attr) barra o atributo.
    t.style.cssText = "font:" + tamanho + "px 'IM Fell English SC', Georgia, serif;fill:" + (cor || TINTA);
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

  // Capuz (vitrine dos Rankings, QA do Erick de 24/12): o herói sem foto nem gravura vira um vulto de capuz em
  // sombra, sem rosto nem linhas-guia. Duas manchas chapadas, nada de traço de desenhista.
  function capuz() {
    return el("g", { "aria-hidden": "true" }, [
      el("path", { d: "M52 400 C56 348 80 324 110 312 C101 288 98 260 102 230 C108 176 128 140 150 116 C172 140 192 176 198 230 C202 260 199 288 190 312 C220 324 244 348 248 400 Z", fill: SEPIA, "fill-opacity": 0.82 }),
      el("path", { d: "M150 172 C170 184 180 212 178 242 C176 266 164 282 150 290 C136 282 124 266 122 242 C120 212 130 184 150 172 Z", fill: TINTA, "fill-opacity": 0.9 }),
    ]);
  }

  // A carta: moldura, cartucho do numeral, janela em arco com sol de raios e a placa do nome.
  // compacto: só a janela em arco (para miniaturas até ~96 px).
  function carta(conteudo, opcoes) {
    var o = opcoes || {};
    var p = MOLDURAS[o.moldura || window.rpgMolduraEmUso] || MOLDURAS.padrao;
    var uid = "ar" + (++seq).toString(36);
    // Na ficha, a foto inteira cabe entre o numeral e a placa, inclusive os cantos.
    var arte = conteudo(uid);
    var inteira = o.ficha && arte.tagName.toLowerCase() === "image";
    var recorte = inteira ? "M30 60 H270 V400 H30 Z" : ARCO;
    if (inteira) arte.setAttribute("preserveAspectRatio", "xMidYMid meet");
    var defs = el("defs", {}, [
      el("linearGradient", { id: uid + "c", x1: "0", y1: "0", x2: "0", y2: "1" }, [
        el("stop", { offset: "0", "stop-color": p.janela[0] }), el("stop", { offset: "1", "stop-color": p.janela[1] }),
      ]),
      el("clipPath", { id: uid + "a" }, [el("path", { d: recorte })]),
    ]);
    var raios = el("g", { stroke: p.ouro, "stroke-width": 1, "stroke-opacity": 0.4 });
    for (var i = 0; i < 24; i++) {
      var a = (-90 + i * 15) * Math.PI / 180;
      raios.appendChild(el("line", { x1: 150 + 70 * Math.cos(a), y1: 214 + 70 * Math.sin(a), x2: 150 + 200 * Math.cos(a), y2: 214 + 200 * Math.sin(a) }));
    }
    var janela = el("g", { "clip-path": "url(#" + uid + "a)" }, [
      el("rect", { x: 30, y: 60, width: 240, height: 340, fill: "url(#" + uid + "c)" }),
      raios,
      arte,
    ]);
    var filhos = [defs];
    if (!o.compacto) {
      filhos.push(el("rect", { x: 1, y: 1, width: 298, height: 478, rx: 14, fill: p.papel, stroke: p.tinta, "stroke-width": 2 }));
      filhos.push(el("rect", { x: 14, y: 14, width: 272, height: 452, rx: 6, fill: "none", stroke: p.cantos ? p.ouro : p.tinta, "stroke-width": 1.2 }));
      if (p.cantos) filhos.push(cantos(p));
      if (o.numeral) {
        filhos.push(el("path", { d: "M122 20 L178 20 L186 35 L178 50 L122 50 L114 35 Z", fill: p.papel, stroke: p.cantos ? p.ouro : p.tinta, "stroke-width": 1.2 }));
        filhos.push(texto(150, 42, o.numeral, 20, p.texto));
      }
    }
    filhos.push(janela);
    filhos.push(el("path", { d: recorte, fill: "none", stroke: p.cantos ? p.ouro : TINTA, "stroke-width": o.compacto ? 3 : 1.6 }));
    if (!o.compacto && o.titulo) {
      filhos.push(el("rect", { x: 44, y: 412, width: 212, height: 40, rx: 3, fill: p.papel, stroke: p.cantos ? p.ouro : p.tinta, "stroke-width": 1.2 }));
      filhos.push(texto(150, 438, o.titulo.length > 20 ? o.titulo.slice(0, 19) + "…" : o.titulo, o.titulo.length > 14 ? 16 : 19, p.texto));
    }
    var svg = el("svg", { viewBox: o.compacto ? "29 62 242 339" : "0 0 300 480", role: "img", "aria-label": o.rotulo || "Retrato" }, filhos);
    svg.classList.add("retrato-svg", o.compacto ? "retrato-compacto" : "retrato-carta");
    return svg;
  }

  // Ornamentos dos quatro cantos das molduras premium.
  function cantos(p) {
    var g = el("g", { fill: p.ouro, stroke: p.tinta, "stroke-width": 0.8 });
    [[22, 22], [278, 22], [22, 458], [278, 458]].forEach(function (c) {
      var x = c[0], y = c[1], d;
      if (p.cantos === "estrela") d = "M" + x + " " + (y - 7) + " L" + (x + 2) + " " + (y - 2) + " L" + (x + 7) + " " + y + " L" + (x + 2) + " " + (y + 2) + " L" + x + " " + (y + 7) + " L" + (x - 2) + " " + (y + 2) + " L" + (x - 7) + " " + y + " L" + (x - 2) + " " + (y - 2) + " Z";
      else if (p.cantos === "onda") d = "M" + (x - 7) + " " + y + " C" + (x - 4) + " " + (y - 6) + " " + (x + 4) + " " + (y + 6) + " " + (x + 7) + " " + y;
      else if (p.cantos === "cravo") d = "M" + (x - 4) + " " + y + " A4 4 0 1 0 " + (x + 4) + " " + y + " A4 4 0 1 0 " + (x - 4) + " " + y + " Z";
      else d = "M" + x + " " + (y - 7) + " L" + (x + 7) + " " + y + " L" + x + " " + (y + 7) + " L" + (x - 7) + " " + y + " Z";
      g.appendChild(el("path", { d: d, fill: p.cantos === "onda" ? "none" : p.ouro, stroke: p.cantos === "onda" ? p.ouro : p.tinta, "stroke-width": p.cantos === "onda" ? 2 : 0.8 }));
    });
    return g;
  }

  // A imagem do jogador preenche o arco sem distorcer (slice) e ancorada no topo, como a gravura da raça:
  // foto de rosto tem a cabeça em cima, e o corte central a decapitava no arco (bug de 20/12/2026).
  function imagem(url) {
    return function () {
      return el("image", { href: url, x: 30, y: 60, width: 240, height: 340, preserveAspectRatio: "xMidYMin slice" });
    };
  }

  // Gravura de IA aprovada da raça (static/arte-ia.js → static/img/retratos/racas/).
  // Ajuste fino de enquadramento por raça ({ zoom, x, y }), se algum retrato precisar.
  // Os retratos v2 já vêm no mesmo corte 3:4, com a cabeça no mesmo tamanho e lugar.
  var AJUSTE_RACA = {};
  // Corpo desenhado em cada gravura de raça (o resto é masculino). Se o jogador escolheu outro
  // corpo, a carta usa o estudo neutro até existir a gravura certa (decisão de 03/12/2026).
  var CORPO_DA_ARTE = {
    noturno: "feminino", longevo: "feminino", estelar: "feminino", feral: "feminino",
    marcado_abissal: "feminino", espirito_amaldicoado: "feminino", pequenino: "feminino", automato: "neutro",
  };
  function arteServe(id, corpo) {
    var arte = CORPO_DA_ARTE[id] || "masculino";
    return !corpo || arte === "neutro" || arte === corpo;
  }
  // Fase D4: gravura do outro corpo, no mesmo traço e enquadramento (static/img/retratos/racas/<raca>-<corpo>-<largura>.webp).
  // As raças listadas em OUTRO_CORPO_PRONTO têm a outra versão (todas as 18, menos o Autômato, que é neutro).
  var OUTRO_CORPO = { masculino: "feminino", feminino: "masculino" };
  var OUTRO_CORPO_PRONTO = { espirito_amaldicoado: 1, estelar: 1, feral: 1, humano: 1, iluminado: 1, licantropo: 1, longevo: 1, marcado_abissal: 1, meio_gigante: 1, miudo: 1, morto_andante: 1, noturno: 1, oni: 1, pequenino: 1, receptaculo: 1, rochoso: 1, sangue_de_colosso: 1, sangue_de_dragao: 1 };
  // Devolve o nome do arquivo da gravura ("humano" ou "humano-feminino"), ou "" se não houver.
  function racaComArte(id, corpo) {
    var a = window.rpgArteIA;
    var base = String(id || "").replace(/-(masculino|feminino)$/, "");
    if (!base || !a || !a.racas || !a.racas[base]) return "";
    if (arteServe(base, corpo)) return base;
    var arte = CORPO_DA_ARTE[base] || "masculino";
    return OUTRO_CORPO_PRONTO[base] && OUTRO_CORPO[arte] === corpo ? base + "-" + corpo : "";
  }
  function racaDe(retrato, ctx) {
    var corpo = ctx && ctx.corpo;
    if (retrato && retrato.tipo === "galeria" && /^raca:/.test(retrato.id || "")) return racaComArte(retrato.id.slice(5), corpo);
    return racaComArte(ctx && ctx.racaId, corpo);
  }
  function imagemRaca(id, compacto, reserva) {
    var semImagem = reserva || estudo;
    var largura = compacto ? 192 : 384;
    var aj = AJUSTE_RACA[String(id).replace(/-(masculino|feminino)$/, "")] || {};
    var z = aj.zoom || 1;
    var w = 240 * z, h = 340 * z;
    var x = 30 - (w - 240) * (aj.x == null ? 0.5 : aj.x), y = 60 - (h - 340) * (aj.y == null ? 0.5 : aj.y);
    return function (uid) {
      var img = el("image", { x: x, y: y, width: w, height: h, preserveAspectRatio: "xMidYMin slice" });
      // A janela em arco já tem fundo de papel; a gravura só baixa quando a carta chega perto da tela.
      A.adiarImagem(img, A.urlArte("/static/img/retratos/racas/" + id + "-" + largura + ".webp"));
      // Se a imagem não carregar, volta o estudo de proporção (na vitrine, o capuz).
      img.addEventListener("error", function () { img.replaceWith(semImagem(uid)); }, { once: true });
      return img;
    };
  }

  function opcoesDe(ctx, alvo) {
    var { nome, nivel, moldura = "" } = ctx || {};
    var classes = alvo?.classList;
    nome = (nome || "").replace(/[#*0-9]\ufe0f?\u20e3|[\s\p{So}\p{Emoji_Modifier}\u200d\ufe0e\ufe0f→≋]+/gu, " ").trim();
    return {
      compacto: classes?.contains("retrato-cartao") || classes?.contains("retrato-pequeno"),
      ficha: classes?.contains("retrato-ficha"),
      numeral: nivel > 0 ? romano(nivel) : "",
      titulo: nome,
      moldura,
      rotulo: "Retrato de " + (nome || "herói") + (nivel > 0 ? ", nível " + nivel : ""),
    };
  }

  // O jogador escolheu o "Estudo" da galeria (id "neutro"): é a foto dele, então o capuz não toma o lugar (cartão 383).
  function estudoEscolhido(retrato) {
    return Boolean(retrato && retrato.tipo === "galeria" && retrato.id === "neutro");
  }

  // Galeria: "raca:<id>" desenha a gravura da raça (se houver); o resto, o estudo neutro.
  function desenhar(galeriaId, legenda, ctx) {
    var o = opcoesDe({ nome: legenda, ...ctx });
    var raca = racaDe({ tipo: "galeria", id: galeriaId || "" }, null);
    return carta(raca ? imagemRaca(raca, o.compacto) : estudo, o);
  }

  // A imagem do herói é UMA só (bug de 21/12/2026): a figura montada com contexto.personagemId fica marcada,
  // e atualizar(id, retrato) redesenha todas as marcadas daquele herói (lista, Ficha, Técnicas) sem reload.
  var contextos = new WeakMap();
  function mostrar(alvo, retrato, contexto) {
    alvo.replaceChildren();
    if (contexto && contexto.personagemId) {
      alvo.dataset.retratoDe = contexto.personagemId;
      contextos.set(alvo, contexto);
    }
    var o = opcoesDe(contexto, alvo);
    alvo.classList.toggle("retrato-em-carta", !o.compacto);
    if (retrato && retrato.tipo === "upload" && retrato.url) {
      alvo.appendChild(carta(imagem(retrato.url), o));
      return;
    }
    // Sem upload: a gravura da raça do herói; sem gravura, o estudo de proporção.
    var raca = racaDe(retrato, contexto);
    var reserva = contexto && contexto.semEstudo && !estudoEscolhido(retrato) ? capuz : estudo;
    alvo.appendChild(carta(raca ? imagemRaca(raca, o.compacto, reserva) : reserva, o));
  }

  // A carta de um herói de verdade fora da Ficha (a moldura "Na vitrine" da folha do jogador): a foto dele, a gravura
  // da raça ou, sem nenhuma das duas, o capuz — nunca o estudo de proporção. ctx: {nome, nivel, moldura, racaId, corpo}.
  function cartaDoHeroi(retrato, ctx) {
    var o = opcoesDe(ctx);
    if (retrato && retrato.tipo === "upload" && retrato.url) return carta(imagem(retrato.url), o);
    var raca = racaDe(retrato, ctx);
    var reserva = estudoEscolhido(retrato) ? estudo : capuz;
    return carta(raca ? imagemRaca(raca, false, reserva) : reserva, o);
  }

  // Há imagem de verdade (a foto do jogador ou a gravura da raça)? Quem só tem o estudo de proporção
  // responde não — é assim que o topo decide entre o rosto e a inicial do herói (fase-topo-foto-heroi).
  function temImagem(retrato, ctx) {
    if (retrato && retrato.tipo === "upload" && retrato.url) return true;
    return Boolean(racaDe(retrato, ctx));
  }

  // O endereço do rosto, para quem desenha a foto num círculo (o centro da Árvore): o envio do jogador ou a
  // gravura da raça; sem nenhuma das duas, "" (quem chama mostra a inicial do herói, como o topo).
  function rosto(retrato, ctx) {
    if (retrato && retrato.tipo === "upload" && retrato.url) return retrato.url;
    var raca = racaDe(retrato, ctx);
    return raca ? A.urlArte("/static/img/retratos/racas/" + raca + "-192.webp") : "";
  }

  // Envio (bug de 20/12/2026): a foto da câmera do celular passa de 2 MB e era recusada em silêncio.
  // Agora o aparelho reduz a foto antes de enviar: lado maior até 1280 px, em JPEG, com fundo de papel
  // no lugar da transparência. Arquivo pequeno em PNG/JPG/WEBP vai como está.
  var LIMITE_ENVIO = 2 * 1024 * 1024;
  var LADOS_ENVIO = [1280, 960];
  var TIPOS_ENVIO = { "image/png": 1, "image/jpeg": 1, "image/webp": 1 };
  function precisaReduzir(arquivo) {
    return !TIPOS_ENVIO[arquivo.type] || arquivo.size > LIMITE_ENVIO;
  }
  // Nunca distorce: as duas medidas caem pelo mesmo fator, e só para baixo.
  function medidaReduzida(largura, altura, lado) {
    var f = Math.min(1, lado / Math.max(largura, altura));
    return { largura: Math.max(1, Math.round(largura * f)), altura: Math.max(1, Math.round(altura * f)) };
  }
  function lerImagem(arquivo) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(arquivo);
      var img = new Image();
      img.onload = function () { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error("ilegível")); };
      img.src = url;
    });
  }
  function emJpeg(img, lado, qualidade) {
    var m = medidaReduzida(img.naturalWidth, img.naturalHeight, lado);
    var canvas = document.createElement("canvas");
    canvas.width = m.largura;
    canvas.height = m.altura;
    var c2d = canvas.getContext("2d");
    c2d.fillStyle = PAPEL;
    c2d.fillRect(0, 0, m.largura, m.altura);
    c2d.drawImage(img, 0, 0, m.largura, m.altura);
    return new Promise(function (resolve) { canvas.toBlob(resolve, "image/jpeg", qualidade); });
  }
  function prepararEnvio(arquivo) {
    if (!precisaReduzir(arquivo)) return Promise.resolve(arquivo);
    var erro = new Error("Não deu para ler esta imagem. Use uma foto em PNG, JPG ou WEBP.");
    return lerImagem(arquivo).catch(function () { throw erro; }).then(function (img) {
      if (!img.naturalWidth || !img.naturalHeight) throw erro;
      return emJpeg(img, LADOS_ENVIO[0], 0.85).then(function (blob) {
        return blob && blob.size <= LIMITE_ENVIO ? blob : emJpeg(img, LADOS_ENVIO[1], 0.7);
      });
    }).then(function (blob) {
      if (!blob) throw erro;
      if (blob.size > LIMITE_ENVIO) throw new Error("Imagem grande demais (máximo 2 MB).");
      return blob;
    });
  }

  function atualizar(personagemId, retrato) {
    if (!personagemId) return;
    // Quem desenha o rosto fora de uma figura (o centro da Árvore, static/arvore.js) ouve este aviso.
    document.dispatchEvent(new CustomEvent("rpg-retrato", { detail: { personagemId: String(personagemId), retrato: retrato || null } }));
    document.querySelectorAll("[data-retrato-de]").forEach(function (fig) {
      if (fig.dataset.retratoDe === String(personagemId) && contextos.has(fig)) mostrar(fig, retrato || null, contextos.get(fig));
    });
  }

  function galeriaPadraoDe(ctx) {
    var raca = racaComArte(ctx && ctx.racaId, ctx && ctx.corpo);
    return { raca: raca, id: raca ? "raca:" + raca : "neutro" };
  }

  // Ficha do herói (21/12/2026): um controle curto no lugar do seletor. A imagem atual é a carta do cabeçalho
  // da Ficha, então aqui não há miniatura. "Editar foto" (só o texto, sem ícone: QA de 22/12) abre a escolha de
  // arquivo; com a foto do jogador em uso, um botão de texto volta à gravura da raça. aoEscolher recebe {galeria: id}
  // ou {arquivo: File}.
  function montarEditarFoto(alvo, ctx, atual, aoEscolher) {
    alvo.replaceChildren();
    var arquivo = document.createElement("input");
    arquivo.type = "file";
    arquivo.accept = "image/png,image/jpeg,image/webp";
    arquivo.hidden = true;
    var editar = document.createElement("button");
    editar.type = "button";
    editar.className = "retrato-editar";
    editar.textContent = "Editar foto";
    editar.addEventListener("click", function () { arquivo.click(); });
    arquivo.addEventListener("change", function () {
      var file = arquivo.files && arquivo.files[0];
      if (file) aoEscolher({ arquivo: file });
      arquivo.value = "";
    });
    alvo.append(editar, arquivo);
    if (atual && atual.tipo === "upload" && atual.url) {
      var padrao = galeriaPadraoDe(ctx);
      var voltar = document.createElement("button");
      voltar.type = "button";
      voltar.className = "retrato-voltar link";
      voltar.dataset.galeria = padrao.id;
      voltar.textContent = padrao.raca ? "Usar a gravura da raça" : "Usar o estudo padrão";
      voltar.addEventListener("click", function () { aoEscolher({ galeria: padrao.id }); });
      alvo.appendChild(voltar);
    }
  }

  // Seletor (criação do herói): o estudo (padrão) ou a imagem do jogador. aoEscolher recebe {galeria: id} ou {arquivo: File}.
  // Com a imagem do jogador em uso, ela aparece ao lado do padrão, marcada, para ninguém achar que não salvou.
  function montarSeletor(alvo, ctx, atual, aoEscolher) {
    alvo.replaceChildren();
    var galeria = document.createElement("div");
    galeria.className = "retrato-galeria";
    galeria.setAttribute("role", "group");
    galeria.setAttribute("aria-label", "Retrato");
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "retrato-opcao";
    var padrao = galeriaPadraoDe(ctx);
    var racaPadrao = padrao.raca;
    var galeriaPadrao = padrao.id;
    botao.dataset.galeria = galeriaPadrao;
    botao.setAttribute("aria-pressed", !atual || atual.tipo !== "upload" ? "true" : "false");
    botao.appendChild(carta(racaPadrao ? imagemRaca(racaPadrao, true) : estudo,
      { compacto: true, rotulo: racaPadrao ? "Gravura da raça " + ((ctx && ctx.racaNome) || "") : "Estudo de proporção" }));
    var nome = document.createElement("span");
    nome.className = "retrato-opcao-nome";
    nome.textContent = racaPadrao ? "Gravura da raça (padrão)" : "Estudo (padrão)";
    var leitor = document.createElement("span");
    leitor.className = "visually-hidden";
    leitor.textContent = "Usar retrato: ";
    botao.prepend(leitor);
    botao.appendChild(nome);
    botao.addEventListener("click", function () {
      botao.setAttribute("aria-pressed", "true");
      aoEscolher({ galeria: galeriaPadrao });
    });
    galeria.appendChild(botao);
    var envio = document.createElement("label");
    envio.className = "retrato-envio";
    var arquivo = document.createElement("input");
    arquivo.type = "file";
    arquivo.accept = "image/png,image/jpeg,image/webp";
    arquivo.className = "visually-hidden";
    var emUso = Boolean(atual && atual.tipo === "upload" && atual.url);
    if (emUso) {
      // A imagem do jogador em uso: tocar nela abre a escolha de outra.
      var meu = document.createElement("button");
      meu.type = "button";
      meu.className = "retrato-opcao";
      meu.setAttribute("aria-pressed", "true");
      meu.appendChild(carta(imagem(atual.url), { compacto: true, rotulo: "Sua imagem" }));
      var meuNome = document.createElement("span");
      meuNome.className = "retrato-opcao-nome";
      meuNome.textContent = "Sua imagem (em uso)";
      meu.appendChild(meuNome);
      meu.addEventListener("click", function () { arquivo.click(); });
      galeria.appendChild(meu);
    }
    var rotulo = document.createElement("span");
    rotulo.textContent = emUso ? "Trocar a imagem do seu herói" : "Enviar a imagem do seu herói";
    var dica = document.createElement("small");
    dica.textContent = "Quem você quiser ser. PNG, JPG ou WEBP; foto grande é reduzida no aparelho. Aparece dentro da carta.";
    envio.append(arquivo, rotulo, dica);
    arquivo.addEventListener("change", function () {
      var file = arquivo.files && arquivo.files[0];
      if (!file) return;
      botao.setAttribute("aria-pressed", "false");
      aoEscolher({ arquivo: file });
    });
    alvo.append(galeria, envio);
  }

  // Avatar redondo de 40 px (UX5-03, I4): o rosto do herói principal num círculo, com a bolinha de status
  // no canto (verde online, âmbar em missão ou campanha, cinza offline). O texto do status fica ao lado,
  // então o avatar é só imagem para o leitor de tela.
  var STATUS_AVATAR = { online: "online", em_missao: "ocupado", em_campanha: "ocupado", missao: "ocupado", campanha: "ocupado", ocupado: "ocupado", offline: "offline" };
  function avatar(heroi, status) {
    var caixa = document.createElement("span");
    caixa.className = "avatar";
    caixa.setAttribute("aria-hidden", "true");
    var fig = document.createElement("figure");
    fig.className = "retrato retrato-pequeno avatar-rosto";
    var h = heroi || {};
    // semEstudo (cartão 383): o herói de outro jogador sem foto nem gravura vira o capuz, como na vitrine.
    mostrar(fig, h.retrato || null, { nome: h.nome || "", racaId: h.racaId || "", corpo: h.corpo || "", semEstudo: Boolean(h.semEstudo) });
    caixa.appendChild(fig);
    if (status) {
      var ponto = document.createElement("span");
      ponto.className = "avatar-status";
      ponto.dataset.status = STATUS_AVATAR[status] || "offline";
      caixa.appendChild(ponto);
    }
    return caixa;
  }

  window.rpgRetrato = { desenhar: desenhar, mostrar: mostrar, montarSeletor: montarSeletor, romano: romano, avatar: avatar,
    temImagem: temImagem, rosto: rosto, prepararEnvio: prepararEnvio, precisaReduzir: precisaReduzir, medidaReduzida: medidaReduzida,
    montarEditarFoto: montarEditarFoto, atualizar: atualizar, cartaDoHeroi: cartaDoHeroi };
})();
