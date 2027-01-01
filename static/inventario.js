// Inventário: um componente só para a Mochila da cidade e a aba Inventário da missão.
//
// Só desenha. Os dados vêm prontos do servidor (detalhamento.inventario, montado em
// app/inventory.py::painel): espaços, mochila agrupada, opções de equipar com a comparação e os
// conjuntos. Cada ação chama a rota do motor que o app já tem (acoes.*), e o motor valida tudo.
//
// Regra da tela: cada informação num lugar só. O que está vestido aparece nos espaços; o que está
// na mochila, na grade; detalhes e botões aparecem uma vez, no painel do que foi escolhido.
(function () {
  const NS = "http://www.w3.org/2000/svg";

  // Os 9 espaços reais do motor (SLOT_NAMES), com o lado em volta do corpo.
  // Ordem do corpo, de cima para baixo (é também a ordem do Tab): cabeça, manto, armadura, mãos e
  // pés à esquerda; depois acessório e as armas à direita. Assim os fios até o corpo não se cruzam.
  const ESPACOS = [
    { slot: "cabeca", lado: "esq" },
    { slot: "manto", lado: "esq" },
    { slot: "armadura", lado: "esq" },
    { slot: "maos", lado: "esq" },
    { slot: "pes", lado: "esq" },
    { slot: "acessorio", lado: "dir" },
    { slot: "arma", lado: "dir" },
    { slot: "escudo", lado: "dir" },
    { slot: "distancia", lado: "dir" },
  ];
  const ROTULO_CURTO = {
    cabeca: "Cabeça", manto: "Manto", armadura: "Peito", maos: "Mãos", pes: "Pés",
    acessorio: "Acessório", arma: "Arma", escudo: "Escudo", distancia: "Distância",
  };
  const ICONE_DO_ESPACO = {
    cabeca: "elmo", manto: "manto", armadura: "armadura", maos: "luvas", pes: "botas",
    acessorio: "anel", arma: "espada", escudo: "escudo", distancia: "arco",
  };
  const ORDENS = [
    { id: "raridade", nome: "Raridade" },
    { id: "nome", nome: "Nome" },
    { id: "tipo", nome: "Tipo" },
  ];

  // Nome do item na interface: sem artigo e com maiúscula ("uma rapieira" → "Rapieira").
  // O motor e o narrador continuam usando o nome com artigo; as ações mandam o nome original.
  const ARTIGO = /^(um|uma|uns|umas|o|a|os|as)\s+/i;
  function rotulo(nome) {
    const limpo = String(nome || "").trim().replace(ARTIGO, "");
    return limpo ? limpo.charAt(0).toLocaleUpperCase("pt-BR") + limpo.slice(1) : "";
  }

  // ------------------------------------------------------------------ utilidades de DOM
  function svg(tag, attrs, filhos) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
    (filhos || []).forEach((f) => node.append(f));
    return node;
  }

  function html(tag, classe, texto) {
    const node = document.createElement(tag);
    if (classe) node.className = classe;
    if (texto != null) node.textContent = texto;
    return node;
  }

  function botao(rotulo, classe, acao) {
    const b = html("button", classe, rotulo);
    b.type = "button";
    if (acao) b.addEventListener("click", acao);
    return b;
  }

  // ------------------------------------------------------------------ ícones (desenhados uma vez)
  // Traço simples em 24×24, cor do texto. Um <symbol> por forma, reaproveitado com <use>.
  const FORMAS = {
    espada: "M14.5 3.5 L20.5 3.5 L20.5 9.5 L10 20 L7 17 Z M5.5 15.5 L8.5 18.5 M4 20 L6.5 17.5 M3.5 14 L10 20.5",
    adaga: "M15 4 L20 4 L20 9 L13 16 L8 11 Z M6.5 12.5 L11.5 17.5 M4 20 L8.5 15.5",
    rapieira: "M19.5 4.5 L9 15 M9 15 Q5 14 6 18 Q10 19 9 15 M4 20 L6.5 17.5",
    machado: "M5 21 L16 6 M13 3 Q21 4 20 12 Q16 10 13.5 8.5 Z",
    maca: "M5 21 L14 10 M12.5 5.5 L18.5 11.5 L16 14 L10 8 Z M15 4 L16.5 5.5 M20 9 L18.5 7.5",
    bordao: "M5 21 L19 3 M17 2.5 L20.5 6",
    frigideira: "M4 20 L10.5 13.5 M15 4 A5.5 5.5 0 1 1 14.99 4 Z",
    arco: "M7 3 Q20 12 7 21 M7 3 L7 21 M4 12 L17 12 M15 10 L17 12 L15 14",
    besta: "M4 9 Q12 4 20 9 M12 6.5 L12 21 M9 13 L15 13 M12 3 L12 6.5",
    escudo: "M12 3 L19 6 L19 12 Q19 18 12 21 Q5 18 5 12 L5 6 Z M12 7 L12 17 M8 11 L16 11",
    elmo: "M5 15 Q5 4 12 4 Q19 4 19 15 L15 15 L15 11 L9 11 L9 15 Z M12 4 L12 11",
    armadura: "M8 4 L12 6 L16 4 L20 7 L18 11 L17 20 L7 20 L6 11 L4 7 Z M9 11 L15 11 M9 15 L15 15",
    manto: "M8 4 Q12 6 16 4 L19 20 Q12 22 5 20 Z M12 6 L12 20",
    luvas: "M7 20 L7 11 L8 6 L10 6 L10 10 L11 5 L13 5 L13 10 L14 6 L16 6 L16 12 L18 10 L19 11 L16 16 L16 20 Z",
    botas: "M8 3 L14 3 L14 14 L20 16 L20 20 L6 20 L8 14 Z M8 9 L14 9",
    anel: "M12 9 A6 6 0 1 1 11.99 9 Z M10 3 L14 3 L15.5 6 L12 9 L8.5 6 Z",
    pocao: "M10 3 L14 3 L14 8 Q19 10 18 15 Q17 21 12 21 Q7 21 6 15 Q5 10 10 8 Z M7 14 L17 14",
    pergaminho: "M6 5 L17 5 Q19 5 19 7 L19 19 L8 19 Q6 19 6 17 Z M6 5 Q4 5 4 7 L6 7 M9 9 L16 9 M9 12 L16 12 M9 15 L14 15",
    bolsa: "M6 9 L18 9 L19 20 L5 20 Z M9 9 Q9 4 12 4 Q15 4 15 9 M10 13 L14 13",
    dado: "M12 3 L20 8 L20 16 L12 21 L4 16 L4 8 Z M12 3 L12 21 M4 8 L20 16 M20 8 L4 16",
    capuz: "M5 20 Q4 6 12 3 Q20 6 19 20 Z M9 12 Q12 9 15 12 L15 17 L9 17 Z",
    chapeu: "M3 18 Q12 21 21 18 Q12 15 3 18 Z M8 17 L13 3 L16 17",
    faixa: "M3 10 L21 10 L21 14 L3 14 Z M19 14 L22 20 M18 14 L19 21",
    mitra: "M6 21 L7 8 L12 3 L17 8 L18 21 Z M7 15 L17 15 M12 8 L12 13",
    touca: "M7 20 L7 12 Q3 10 5 6 Q8 2 12 4 Q16 2 19 6 Q21 10 17 12 L17 20 Z M7 16 L17 16",
    oculos: "M4 13 A4 4 0 1 0 12 13 A4 4 0 1 0 4 13 Z M12 13 A4 4 0 1 0 20 13 A4 4 0 1 0 12 13 Z M4 12 L2 9 M20 12 L22 9",
    chifres: "M6 19 Q6 9 12 9 Q18 9 18 19 Z M7 12 Q2 10 3 3 Q6 9 9 10 M17 12 Q22 10 21 3 Q18 9 15 10",
    plumas: "M3 17 Q12 20 21 17 L18 14 Q12 11 6 14 Z M15 13 Q19 3 23 4 Q19 7 17 13",
    elmo_fechado: "M5 20 L5 10 Q5 3 12 3 Q19 3 19 10 L19 20 Z M8 11 L16 11 M8 14 L16 14 M12 8 L12 17",
    sandalias: "M5 19 L19 19 L19 21 L5 21 Z M8 19 L12 12 L16 19 M10 15 L14 15",
    ataduras: "M8 21 L8 9 L16 9 L16 21 Z M8 12 L16 14 M8 16 L16 18 M10 9 L10 5 L14 5 L14 9",
    colar: "M5 4 Q12 16 19 4 M12 14 L15 17 L12 20 L9 17 Z",
    avental: "M7 7 L17 7 L19 21 L5 21 Z M7 7 L9 3 M17 7 L15 3 M9 14 L15 14 L15 18 L9 18 Z",
    brasao: "M5 4 L19 4 L19 11 Q19 18 12 21 Q5 18 5 11 Z M10 8 L14 8 L14 15 L10 15 Z",
    pele: "M8 4 Q12 6 16 4 L19 20 Q12 22 5 20 Z M14 4 Q17 1 20 3 L19 7 Z",
    casa: "M4 11 L12 4 L20 11 L20 20 L4 20 Z M10 20 L10 14 L14 14 L14 20",
    runa: "M12 2 L20 7 L20 17 L12 22 L4 17 L4 7 Z M9 8 L12 16 L15 8 M8 12 L16 12",
  };

  function garantirIcones() {
    if (document.getElementById("inv-icones")) return;
    const sprite = svg("svg", { id: "inv-icones", "aria-hidden": "true", width: 0, height: 0 });
    sprite.style.position = "absolute"; // pelo CSSOM: atributo style no markup é barrado pela CSP
    // Hachura a 45° (art bible): só dentro da silhueta, como gravura em metal.
    sprite.append(svg("defs", {}, [svg("pattern", { id: "inv-ico-hachura", width: 2.4, height: 2.4, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, [
      svg("line", { x1: 0, y1: 0, x2: 0, y2: 2.4, stroke: "#000", "stroke-width": 0.5, "stroke-opacity": 0.35 }),
    ])]));
    Object.entries(FORMAS).forEach(([nome, d]) => {
      sprite.append(svg("symbol", { id: "inv-ico-" + nome, viewBox: "0 0 24 24" }, [
        svg("path", { d, class: "ico-tom" }),
        svg("path", { d, class: "ico-hachura", fill: "url(#inv-ico-hachura)" }),
        svg("path", { d, class: "ico-traco" }),
      ]));
    });
    document.body.append(sprite);
  }

  function icone(nome, classe) {
    const s = svg("svg", { class: "inv-icone" + (classe ? " " + classe : ""), "aria-hidden": "true", focusable: "false" });
    s.append(svg("use", { href: "#inv-ico-" + (FORMAS[nome] ? nome : "bolsa") }));
    return s;
  }

  // ------------------------------------------------------------------ arte de IA aprovada
  // static/arte-ia.js (gerado por scripts/arte/acabamento.py) liga o id do catálogo à gravura.
  // Sem entrada, ou se a imagem não carregar, fica o ícone SVG de sempre.
  function arteDe(tipo, id) {
    const a = window.rpgArteIA;
    return (a && a[tipo] && id && a[tipo][id]) || null;
  }
  function imagemArte(base, lado, alt, aoFalhar) {
    const img = document.createElement("img");
    img.className = "arte-ia";
    const url = (l) => rpgArte.urlArte("/static/img/itens/" + base + "-" + l + ".webp");
    // Tamanhos gerados: 64, 128 e 256. Cada densidade pega o menor que cobre lado × densidade
    // (telas 3x usam o de 256 em vez de ampliar o de 128).
    const TAMANHOS = [64, 128, 256];
    const cobre = (px) => TAMANHOS.find((t) => t >= px) || 256;
    const densidades = [1, 2, 3].map((d) => url(cobre(lado * d)) + " " + d + "x");
    // Só baixa quando o ícone chega perto da tela (loja e mochila com dezenas de itens).
    rpgArte.adiarImg(img, url(cobre(lado)), densidades.join(", "));
    img.width = lado;
    img.height = lado;
    img.loading = "lazy";
    img.decoding = "async";
    img.alt = alt || "";
    img.addEventListener("error", () => { if (aoFalhar) img.replaceWith(aoFalhar()); }, { once: true });
    return img;
  }
  // Gravura do item se houver; senão o ícone SVG pelo nome da forma.
  function figuraDoItem(item, lado) {
    const base = item && (arteDe("itens", item.id) || item.arte);
    const svgItem = () => icone(iconeDoItem(item));
    return base ? imagemArte(base, lado || 64, rotulo(item.nome), svgItem) : svgItem();
  }
  function figuraDoEspaco(slot, lado) {
    const base = arteDe("espacos", slot);
    const svgEspaco = () => icone(ICONE_DO_ESPACO[slot]);
    return base ? imagemArte(base, lado || 64, "", svgEspaco) : svgEspaco();
  }

  function iconeDoItem(item) {
    if (!item) return "bolsa";
    if (item.forma && FORMAS[item.forma]) return item.forma;
    const id = String(item.id || "");
    if (["frigideira", "bordao", "adaga", "rapieira"].includes(id)) return id;
    if (id === "maca") return "maca";
    if (id.startsWith("machado")) return "machado";
    if (id.startsWith("besta")) return "besta";
    if (id.startsWith("arco")) return "arco";
    if (id.startsWith("anel")) return "anel";
    if (item.slot) return ICONE_DO_ESPACO[item.slot];
    return { consumivel: "pocao", livro: "pergaminho", cosmetico: "dado", servico: "casa" }[item.categoria] || "bolsa";
  }

  // ------------------------------------------------------------------ figura (humano em camadas)
  // Corpo neutro em 200×360, de frente. A mão de arma é a da esquerda de quem olha (x≈54);
  // a outra (x≈146) leva escudo, arco ou besta. Desenhos simétricos usam espelho().
  function espelho(d) {
    return d.replace(/(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)/g, (_, x, y) => (200 - Number(x)) + " " + y);
  }
  function par(d, attrs) {
    return [svg("path", Object.assign({ d }, attrs || {})), svg("path", Object.assign({ d: espelho(d) }, attrs || {}))];
  }


  function laminaNaMao(comprimento, largura, guarda) {
    const topo = 184 - comprimento;
    return [
      svg("path", { d: `M${54 - largura} 182 L${54 - largura} ${topo + 8} L54 ${topo} L${54 + largura} ${topo + 8} L${54 + largura} 182 Z`, class: "inv-metal" }),
      svg("path", { d: `M${54 - guarda} 182 L${54 + guarda} 182 L${54 + guarda} 186 L${54 - guarda} 186 Z` }),
      svg("path", { d: "M52 186 L56 186 L56 198 L52 198 Z" }),
      svg("circle", { cx: 54, cy: 201, r: 3 }),
    ];
  }

  // Forma de cada peça a partir dos dados reais do item (tipo de armadura, tipo de dano, id).
  // Variações pelo campo "forma" do item (só desenho; nenhuma regra muda).
  const VARIANTES = {
    cabeca: {
      capuz: () => [
        svg("path", { d: "M80 46 C78 12 122 12 120 46 L119 64 Q100 72 81 64 Z", class: "inv-tecido" }),
        svg("ellipse", { cx: 100, cy: 42, rx: 10, ry: 12, class: "inv-oco" }),
      ],
      chapeu: () => [
        svg("path", { d: "M68 30 Q100 40 132 30 Q100 22 68 30 Z" }),
        svg("path", { d: "M86 29 L102 -12 Q106 -16 108 -10 L114 29 Z", class: "inv-tecido" }),
        svg("path", { d: "M88 24 L113 24", class: "inv-fio" }),
      ],
      faixa: () => [svg("path", { d: "M84 28 L116 28 L116 34 L84 34 Z", class: "inv-tecido" }), svg("path", { d: "M116 31 L128 42 M116 33 L124 50", class: "inv-fio" })],
      mitra: () => [svg("path", { d: "M86 26 L91 4 L100 13 L109 4 L114 26 Z", class: "inv-tecido" }), svg("path", { d: "M85 25 L115 25 L115 31 L85 31 Z", class: "inv-metal" })],
      touca: () => [svg("path", { d: "M86 27 L86 14 Q78 6 88 0 Q100 -6 112 0 Q122 6 114 14 L114 27 Z", class: "inv-tecido" }), svg("path", { d: "M86 21 L114 21", class: "inv-fio" })],
      oculos: () => [
        svg("circle", { cx: 93, cy: 37, r: 5, class: "inv-metal" }), svg("circle", { cx: 107, cy: 37, r: 5, class: "inv-metal" }),
        svg("path", { d: "M98 37 L102 37 M85 35 L88 36 M115 35 L112 36", class: "inv-fio" }),
      ],
      chifres: () => [
        svg("path", { d: "M84 36 C84 16 116 16 116 36 Z", class: "inv-metal" }),
        ...par("M86 26 Q70 22 72 4 Q78 18 90 22 Z", { class: "inv-metal" }),
      ],
      plumas: () => [
        svg("path", { d: "M70 27 Q100 34 130 27 L121 22 L115 12 Q100 8 85 12 L79 22 Z" }),
        svg("path", { d: "M112 14 Q126 -6 142 -2 Q128 4 116 16 Z", class: "inv-tecido" }),
      ],
      elmo_fechado: () => [
        svg("path", { d: "M82 46 C80 14 120 14 118 46 L118 60 L82 60 Z", class: "inv-metal" }),
        svg("path", { d: "M88 36 L112 36 M88 42 L112 42 M100 30 L100 52", class: "inv-fio" }),
      ],
    },
    maos: {
      ataduras: () => [...par("M52 148 L62 150 L60 186 L50 184 Z", { class: "inv-tecido" }), ...par("M51 158 L61 160 M51 168 L61 170 M50 177 L60 179", { class: "inv-fio" })],
    },
    pes: {
      sandalias: () => [...par("M79 334 L97 334 L97 341 L74 341 Q74 336 79 334 Z"), ...par("M84 334 L92 322 M88 334 L95 326", { class: "inv-fio" })],
    },
    manto: {
      faixa: () => [
        svg("path", { d: "M78 68 Q100 80 122 68 L124 78 Q100 92 76 78 Z", class: "inv-tecido" }),
        svg("path", { d: "M110 80 L122 150 L112 152 L104 84 Z", class: "inv-tecido" }),
      ],
      pele: () => [
        svg("path", { d: "M70 70 C58 120 52 200 48 270 Q100 286 152 270 C148 200 142 120 130 70 Q100 62 70 70 Z", class: "inv-tecido" }),
        svg("path", { d: "M112 64 Q124 52 138 60 L136 78 Q124 82 116 76 Z" }),
        svg("path", { d: "M124 56 L126 48 L130 56 M132 58 L136 51 L137 60", class: "inv-fio" }),
      ],
    },
    armadura: {
      avental: () => [
        svg("path", { d: "M78 82 L122 82 L127 200 L73 200 Z", class: "inv-tecido" }),
        svg("path", { d: "M80 82 L90 66 M120 82 L110 66", class: "inv-fio" }),
        svg("path", { d: "M90 126 L110 126 L110 142 L90 142 Z", class: "inv-metal" }),
      ],
    },
    escudo: {
      brasao: () => [
        svg("path", { d: "M132 134 L168 134 L168 156 Q168 178 150 188 Q132 178 132 156 Z" }),
        svg("path", { d: "M145 144 L155 144 L155 168 L145 168 Z M143 144 L143 140 M150 144 L150 140 M157 144 L157 140", class: "inv-metal" }),
      ],
    },
    acessorio: {
      anel: () => [svg("circle", { cx: 146, cy: 188, r: 4.5, class: "inv-fio inv-anel" }), svg("circle", { cx: 146, cy: 183.5, r: 2, class: "inv-metal" })],
    },
  };

  function forma(slot, item, ctx) {
    const id = String(item.id || "");
    const variante = VARIANTES[slot] && VARIANTES[slot][item.forma];
    if (variante) return variante();
    switch (slot) {
      case "cabeca":
        return [
          svg("path", { d: "M83 58 C80 40 82 22 100 18 C118 22 120 40 117 58 L106 58 L106 44 L109 38 L91 38 L94 44 L94 58 Z", class: "inv-metal" }),
          svg("path", { d: "M100 18 C98 24 98 30 100 36 M86 26 C88 22 92 20 96 19", class: "inv-fio" }),
          svg("circle", { cx: 87, cy: 46, r: 1.1, class: "inv-metal" }), svg("circle", { cx: 113, cy: 46, r: 1.1, class: "inv-metal" }),
        ];
      case "manto":
        return [
          svg("path", { d: "M70 70 C58 120 50 220 44 320 Q100 334 156 320 C150 220 142 120 130 70 Q100 62 70 70 Z", class: "inv-tecido inv-atras" }),
          svg("path", { d: "M74 70 Q100 82 126 70 L124 78 Q100 90 76 78 Z", class: "inv-tecido" }),
          svg("circle", { cx: 100, cy: 80, r: 3.5, class: "inv-metal" }),
        ];
      case "armadura": {
        const tipo = String(item.tipoArmadura || "leve");
        const partes = [
          svg("path", { d: "M71 72 C84 66 116 66 129 72 C135 76 137 86 135 98 L131 132 C129 146 126 156 124 166 L76 166 C74 156 71 146 69 132 L65 98 C63 86 65 76 71 72 Z", class: "inv-armadura-" + tipo }),
          svg("path", { d: "M76 158 L124 158 L124 166 L76 166 Z", class: "inv-metal" }),
        ];
        if (tipo === "media") partes.push(svg("path", { d: "M80 98 Q100 106 120 98 M78 118 Q100 126 122 118 M80 138 Q100 146 120 138", class: "inv-fio" }));
        if (tipo === "media" || tipo === "pesada") partes.push(...par("M60 70 Q70 60 84 72 L76 92 Q64 88 58 82 Z"));
        if (tipo === "pesada") {
          partes.push(svg("path", { d: "M100 72 L100 158 M80 104 L120 104", class: "inv-fio" }));
          partes.push(...par("M76 166 L98 166 L97 190 L78 190 Z"));
        }
        return partes;
      }
      case "maos":
        return [...par("M51 166 L61 167 L60 186 C60 194 48 194 48 186 Z"), ...par("M50 166 L62 168", { class: "inv-fio" })];
      case "pes":
        return par("M82 296 L96 296 L96 328 L98 340 L74 340 Q74 331 82 328 Z");
      case "acessorio":
        if (id.startsWith("anel")) return VARIANTES.acessorio.anel();
        return [svg("path", { d: "M88 68 Q100 86 112 68", class: "inv-fio" }), svg("path", { d: "M100 80 L105 86 L100 92 L95 86 Z", class: "inv-metal" })];
      case "escudo":
        return [
          svg("circle", { cx: 150, cy: 158, r: 22 }),
          svg("circle", { cx: 150, cy: 158, r: 16, class: "inv-fio" }),
          svg("circle", { cx: 150, cy: 158, r: 5, class: "inv-metal" }),
        ];
      case "arma": {
        if (id === "frigideira") return [svg("path", { d: "M52 200 L56 200 L56 150 L52 150 Z" }), svg("circle", { cx: 54, cy: 132, r: 19, class: "inv-metal" }), svg("circle", { cx: 54, cy: 132, r: 13, class: "inv-fio" })];
        if (id === "bordao") return [svg("path", { d: "M51 60 L57 60 L57 334 L51 334 Z" }), svg("circle", { cx: 54, cy: 60, r: 5, class: "inv-metal" })];
        if (id === "maca") return [svg("path", { d: "M52 204 L56 204 L56 128 L52 128 Z" }), svg("path", { d: "M44 112 L64 112 L66 130 L42 130 Z", class: "inv-metal" }), svg("path", { d: "M54 104 L54 112 M40 121 L44 121 M64 121 L68 121", class: "inv-fio" })];
        if (id.startsWith("machado")) return [svg("path", { d: "M52 214 L56 214 L56 74 L52 74 Z" }), svg("path", { d: "M56 80 Q80 76 82 98 Q80 118 56 112 Z", class: "inv-metal" }), svg("path", { d: "M52 84 Q38 90 40 100 L52 102 Z", class: "inv-metal" })];
        if (id === "rapieira") return [svg("path", { d: "M53 182 L53 72 L54.5 66 L56 72 L56 182 Z", class: "inv-metal" }), svg("path", { d: "M46 184 Q54 176 62 184 Q62 196 54 198 Q46 196 46 184 Z", class: "inv-fio" }), svg("path", { d: "M52 186 L56 186 L56 200 L52 200 Z" })];
        if (id === "adaga") return laminaNaMao(38, 3, 7);
        if (ctx.duasMaos || Number(item.dado || 0) >= 10) return laminaNaMao(120, 4.5, 12);
        if (item.tipoDano === "contundente") return [svg("path", { d: "M52 204 L56 204 L56 124 L52 124 Z" }), svg("circle", { cx: 54, cy: 116, r: 10, class: "inv-metal" })];
        return laminaNaMao(Number(item.dado || 0) >= 8 ? 96 : 72, 3.5, 10);
      }
      case "distancia": {
        const costas = ctx.distanciaNasCostas;
        if (id.startsWith("besta")) {
          const g = [svg("path", { d: "M132 188 L172 188 L172 194 L132 194 Z" }), svg("path", { d: "M166 172 Q176 191 166 210", class: "inv-fio inv-arco" }), svg("path", { d: "M166 172 L166 210", class: "inv-corda" })];
          return costas ? [svg("g", { transform: "translate(-62 -88) rotate(-30 152 191)", class: "inv-atras" }, g)] : g;
        }
        const arco = [svg("path", { d: "M150 104 Q176 190 150 276", class: "inv-fio inv-arco" }), svg("path", { d: "M150 104 L150 276", class: "inv-corda" })];
        return costas ? [svg("g", { transform: "rotate(28 100 150) translate(-50 -40)", class: "inv-atras" }, arco)] : arco;
      }
      default:
        return [];
    }
  }

  function camada(slot, item, ctx, previa) {
    const g = svg("g", { "data-camada": slot, class: "inv-peca" + (previa ? " inv-previa" : "") });
    if (!item) return g;
    g.dataset.raridade = item.raridade || "comum";
    if (item.visual) {
      g.append(svg("image", { href: item.visual, x: 0, y: 0, width: 200, height: 360, preserveAspectRatio: "xMidYMid meet" }));
    } else {
      forma(slot, item, ctx).forEach((parte) => g.append(parte));
    }
    const titulo = svg("title");
    titulo.textContent = (previa ? "Prévia: " : "") + rotulo(item.nome);
    g.append(titulo);
    return g;
  }

  let seqFigura = 0;
  const MOTIVO_BLOQUEIO = "A missão terminou: troque o equipamento na cidade";
  const VITRUVIO = "/static/art/vitruviano.svg?v=2";
  const POSE = {
    cabeca: "translate(70 42)",
    armadura: "translate(170 34) scale(0.86 0.96) translate(-100 0)",
    manto: "translate(170 40) scale(0.95 0.88) translate(-100 0)",
    pes: "translate(70 -12)",
    arma: "translate(304 112) rotate(180) translate(-54 -192)",
    escudo: "translate(-114 -46)",
    distancia: "translate(-112 -80)",
    distanciaCostas: "translate(70 30)",
    colar: "translate(70 40)",
    anel: "translate(-106 -78)",
    luvaEsq: "translate(-14 -72)",
    luvaDir: "translate(152 -72)",
  };
  // Silhueta do corpo (recorta o manto, que fica atrás).
  const SILHUETA = "M156 60 L184 60 L186 100 L204 108 L305 104 L305 120 L210 132 L196 136 L194 200 L198 232 L192 272 L186 312 L206 330 L134 330 L154 312 L148 272 L142 232 L146 200 L144 136 L130 132 L35 120 L35 104 L136 108 L154 100 Z";

  function posar(slot, g, item, ctx) {
    if (slot === "maos") {
      // par(): esquerda e direita alternadas; cada luva vai para a mão do seu lado.
      const filhos = [...g.children].filter((c) => c.tagName !== "title");
      const esq = svg("g", { transform: POSE.luvaEsq }), dir = svg("g", { transform: POSE.luvaDir });
      filhos.forEach((c, i) => (i % 2 ? dir : esq).append(c));
      g.prepend(esq, dir);
      return;
    }
    let pose = POSE[slot];
    if (slot === "acessorio") pose = (item && (item.forma === "anel" || String(item.id || "").startsWith("anel"))) ? POSE.anel : POSE.colar;
    if (slot === "distancia" && ctx.distanciaNasCostas) pose = POSE.distanciaCostas;
    if (pose) g.setAttribute("transform", pose);
  }

  // reaproveitar: o <image> do boneco do desenho anterior. Movê-lo para o desenho novo evita o
  // instante em que a imagem recarrega e o quadro fica bege e vazio (2a).
  function figura(porSlot, estado, previa, reaproveitar) {
    const vestido = Object.assign({}, porSlot);
    if (previa && previa.slot) vestido[previa.slot] = previa;
    const arma = vestido.arma;
    const ctx = {
      duasMaos: Boolean(arma && arma.duasMaos),
      // Mão livre? O arco/besta fica na mão; com escudo (ou arma de duas mãos), vai às costas.
      distanciaNasCostas: Boolean(vestido.escudo || (arma && arma.duasMaos)),
    };
    const ordem = ["corpo", "manto", ctx.distanciaNasCostas ? "distancia" : null, "pes", "armadura", "maos", "acessorio", "cabeca", "escudo",
      ctx.distanciaNasCostas ? null : "distancia", "arma"].filter(Boolean);
    const desenho = svg("svg", { viewBox: "0 0 340 340", class: "inv-figura", role: "img", "aria-label": "Estudo de proporção do seu herói com o que está vestido" });
    const mascara = "inv-atras-" + (++seqFigura).toString(36);
    desenho.append(svg("defs", {}, [svg("mask", { id: mascara }, [
      svg("rect", { width: 340, height: 340, fill: "#fff" }), svg("path", { d: SILHUETA, fill: "#000" }),
    ])]));
    ordem.forEach((slot) => {
      if (slot === "corpo") {
        desenho.append(reaproveitar || svg("image", { href: VITRUVIO, x: 0, y: 0, width: 340, height: 340, "data-camada": "corpo", class: "inv-vitruvio" }));
        return;
      }
      const eprevia = Boolean(previa && previa.slot === slot);
      const g = camada(slot, vestido[slot], ctx, eprevia);
      posar(slot, g, vestido[slot], ctx);
      if (slot === "manto" || (slot === "distancia" && ctx.distanciaNasCostas)) {
        const atras = svg("g", { mask: "url(#" + mascara + ")" });
        atras.append(g);
        desenho.append(atras);
        return;
      }
      if (estado.sel && estado.sel.tipo === "slot" && estado.sel.valor === slot) g.classList.add("inv-realce");
      desenho.append(g);
    });
    // Luz, sombra e hachura iguais às dos retratos (rpgArte).
    if (window.rpgArte) {
      const ing = rpgArte.ingredientes("bn");
      desenho.prepend(ing.defs);
      desenho.querySelectorAll("g[data-camada]").forEach((g) => rpgArte.darVolume(g, ing.ids));
    }
    return desenho;
  }

  // ------------------------------------------------------------------ boneco de pé (gravura de IA)
  // Herói de pé em camadas WebP (docs/arte/boneco-albion.md). Posições, ordem e quais camadas cada
  // visual usa vêm do poses.json de cada corpo, que scripts/arte/acabamento.py põe em
  // rpgArteIA.boneco; aqui não há número de posição. O corpo vem do conjunto de armadura vestido
  // (tipoArmadura), não do item. Sem poses ou sem a imagem do corpo, fica o vitruviano em SVG.
  const NOME_TIPO_ARMADURA = { leve: "leve", media: "média", pesada: "pesada" };
  const PECA_NO_TEXTO = { cabeca: "elmo", manto: "manto", pes: "botas", arma: "arma", escudo: "escudo" };
  // porte: reservado para variar o boneco por raça ou porte no futuro ("<corpo>-<porte>" no mapa,
  // ex.: "masculino-pequeno"). Hoje só existe o porte "medio", que usa o poses.json do corpo.
  const PORTE_PADRAO = "medio";
  // Cartão 192: cada espaço tem uma peça desenhada só (a espada, o elmo), e ela valia para qualquer item do
  // espaço: a Azagaia virava espada e o capuz virava elmo. A peça fica para o item que ela desenha; os outros
  // aparecem pela gravura do próprio item, no ponto do corpo (como mãos e acessório).
  const PECA_SERVE = {
    arma: (item) => !item.genero || item.genero === "espadas",
    cabeca: (item) => !item.forma || item.forma === "elmo_fechado",
  };
  const servePeca = (slot, item) => !PECA_SERVE[slot] || PECA_SERVE[slot](item);
  function posesDoBoneco(corpo, porte) {
    const b = window.rpgArteIA && window.rpgArteIA.boneco;
    const poses = b && ((porte && b[corpo + "-" + porte]) || b[corpo] || b.masculino);
    return poses && poses.camadas && poses.camadas.base && poses.visuais && poses.ordem ? poses : null;
  }
  function visualDoConjunto(armadura) {
    if (!armadura) return "sem_armadura";
    const tipo = String(armadura.tipoArmadura || "leve");
    return NOME_TIPO_ARMADURA[tipo] ? tipo : "leve";
  }
  function listaNatural(partes) {
    return partes.length < 2 ? partes.join("") : partes.slice(0, -1).join(", ") + " e " + partes[partes.length - 1];
  }
  function textoDoBoneco(visual, pecas) {
    const extra = listaNatural(pecas);
    if (visual === "sem_armadura") return "Seu herói, de pé, de roupa simples" + (extra ? ", com " + extra : "");
    return "Seu herói, de pé, vestindo " + listaNatural(["armadura " + NOME_TIPO_ARMADURA[visual]].concat(pecas));
  }
  // reaproveitar: as <img> do desenho anterior, pelo endereço. Mover em vez de recriar evita o
  // instante em que a camada recarrega na troca (o mesmo cuidado do vitruviano, 2a).
  function bonecoDePe(porSlot, estado, previa, corpo, reaproveitar, aoFalhar, porte) {
    const poses = posesDoBoneco(corpo, porte);
    if (!poses || estado.semBoneco) return null;
    const vestido = Object.assign({}, porSlot);
    if (previa && previa.slot) vestido[previa.slot] = previa;
    let visual = visualDoConjunto(vestido.armadura);
    if (!poses.visuais[visual]) visual = "sem_armadura";
    const conjunto = poses.visuais[visual];
    const mostrar = {};
    conjunto.camadas.forEach((nome) => { mostrar[nome] = visual === "sem_armadura" ? "corpo" : "armadura"; });
    const noCorpo = (poses.iconeNoCorpo || []).slice();
    const semPeca = new Set();
    Object.keys(poses.espacos || {}).forEach((slot) => {
      if (!vestido[slot]) return;
      if (servePeca(slot, vestido[slot])) poses.espacos[slot].forEach((nome) => { mostrar[nome] = slot; });
      else { noCorpo.push(slot); semPeca.add(slot); }
    });
    const pecas = Object.keys(PECA_NO_TEXTO).filter((slot) => vestido[slot] && (poses.espacos || {})[slot]).map((slot) => PECA_NO_TEXTO[slot]);
    const texto = textoDoBoneco(visual, pecas);
    const caixa = html("div", "inv-boneco");
    caixa.dataset.corpo = poses.corpo || corpo;
    caixa.dataset.visual = visual;
    caixa.dataset.porte = porte || PORTE_PADRAO;
    if (conjunto.tom) caixa.dataset.tom = conjunto.tom; // TODO arte: leve e média sem desenho próprio
    caixa.style.aspectRatio = poses.largura + " / " + poses.altura;
    caixa.setAttribute("role", "img");
    caixa.setAttribute("aria-label", texto);
    const antigas = new Map();
    (reaproveitar || []).forEach((img) => antigas.set(img.dataset.src, img));
    const pct = (v, total) => (100 * v / total).toFixed(3) + "%";
    poses.ordem.forEach((nome) => {
      const slot = mostrar[nome];
      const c = poses.camadas[nome];
      if (!slot || !c) return;
      const src = rpgArte.urlArte("/static/img/boneco/" + (poses.corpo || corpo) + "/" + c.arquivo);
      let img = antigas.get(src);
      if (img) {
        antigas.delete(src);
      } else {
        img = document.createElement("img");
        img.dataset.src = src;
        img.width = Math.round(c.w / 2);
        img.height = Math.round(c.h / 2);
        img.decoding = "async";
        img.draggable = false;
        // O corpo sem imagem derruba o boneco inteiro para o vitruviano; uma peça só some.
        const ehCorpo = nome === "base" || conjunto.camadas.includes(nome);
        img.addEventListener("error", () => { if (ehCorpo && aoFalhar) aoFalhar(); else img.hidden = true; }, { once: true });
        img.src = src;
      }
      img.className = "inv-boneco-camada";
      img.dataset.camada = nome;
      img.dataset.espaco = slot;
      img.alt = slot === "corpo" || slot === "armadura" ? texto : "";
      if (previa && previa.slot === slot) img.classList.add("inv-previa");
      if (estado.sel && estado.sel.tipo === "slot" && estado.sel.valor === slot) img.classList.add("inv-realce");
      Object.assign(img.style, { left: pct(c.x, poses.largura), top: pct(c.y, poses.altura), width: pct(c.w, poses.largura), height: pct(c.h, poses.altura) });
      caixa.append(img);
    });
    // Mãos, acessório e distância não têm peça vestida: o ícone do item fica, discreto, no ponto do
    // corpo (âncora do poses.json).
    noCorpo.forEach((slot) => {
      const item = vestido[slot];
      const a = (poses.ancoras || {})[slot];
      if (!item || !a) return;
      const marca = html("span", "inv-boneco-icone" + (semPeca.has(slot) ? " inv-boneco-item" : ""));
      marca.dataset.espaco = slot;
      marca.setAttribute("aria-hidden", "true");
      if (previa && previa.slot === slot) marca.classList.add("inv-previa");
      Object.assign(marca.style, { left: pct(a.x, poses.largura), top: pct(a.y, poses.altura) });
      marca.append(figuraDoItem(item, 64));
      caixa.append(marca);
    });
    caixa._ancoras = poses.ancoras || {};
    caixa._prancha = [poses.largura, poses.altura];
    const vitrine = html("div", "inv-vitrine");
    vitrine.append(caixa);
    return vitrine;
  }

  // ------------------------------------------------------------------ fios do espaço até o corpo
  // Um fio fino dourado (SVG por cima do palco, sem receber clique) liga cada espaço à borda da
  // vitrine, na altura da parte do corpo; com o espaço em foco, no mouse ou escolhido, o fio entra
  // até a parte do corpo. Medido depois do desenho e de novo quando o palco muda de tamanho.
  // Com os espaços embaixo (celular) ou ampliado, não há fio.
  function desenharFios(palco) {
    const antigo = palco.querySelector(".inv-fios");
    if (antigo) antigo.remove();
    const caixa = palco.querySelector(".inv-boneco");
    if (!caixa || !caixa._ancoras || palco.dataset.ampliado === "true" || typeof caixa.getBoundingClientRect !== "function") return;
    const base = palco.getBoundingClientRect();
    const corpo = caixa.getBoundingClientRect();
    if (!corpo.width || !base.width) return;
    const coluna = (palco.querySelector(".inv-centro") || caixa).getBoundingClientRect();
    const fios = svg("svg", { class: "inv-fios", "aria-hidden": "true", focusable: "false", width: base.width, height: base.height, viewBox: "0 0 " + base.width + " " + base.height });
    const [larg, alt] = caixa._prancha;
    let algum = false;
    palco.querySelectorAll(".inv-espaco").forEach((b) => {
      const a = caixa._ancoras[b.dataset.slot];
      if (!a) return;
      const r = b.getBoundingClientRect();
      // Lateral é o espaço fora da COLUNA do herói, não só fora da figura: no celular as pontas da fileira de baixo
      // passam da largura do desenho e ganhavam fio solto (cartão 190).
      const esq = r.right <= coluna.left + 1;
      const dir = r.left >= coluna.right - 1;
      if (!esq && !dir) return; // espaços em fileira embaixo do herói
      const ax = corpo.left - base.left + (a.x / larg) * corpo.width;
      const ay = corpo.top - base.top + (a.y / alt) * corpo.height;
      const x0 = (esq ? r.right : r.left) - base.left;
      const y0 = r.top - base.top + r.height / 2;
      const borda = (esq ? corpo.left : corpo.right) - base.left;
      const g = svg("g", { class: "inv-fio", "data-slot": b.dataset.slot });
      g.append(
        svg("path", { class: "inv-fio-fora", d: `M${x0.toFixed(1)} ${y0.toFixed(1)} L${borda.toFixed(1)} ${ay.toFixed(1)}` }),
        svg("circle", { class: "inv-fio-ponto", cx: borda.toFixed(1), cy: ay.toFixed(1), r: 2 }),
        svg("path", { class: "inv-fio-dentro", d: `M${borda.toFixed(1)} ${ay.toFixed(1)} L${ax.toFixed(1)} ${ay.toFixed(1)}` }),
        svg("circle", { class: "inv-fio-alvo", cx: ax.toFixed(1), cy: ay.toFixed(1), r: 3.5 }),
      );
      if (b.getAttribute("aria-pressed") === "true") g.classList.add("inv-fio-ativo");
      fios.append(g);
      algum = true;
    });
    if (algum) palco.append(fios);
  }
  function ligarFios(host, palco) {
    const marcar = (slot, ligado) => {
      const g = palco.querySelector('.inv-fio[data-slot="' + slot + '"]');
      if (g) g.classList.toggle("inv-fio-foco", ligado);
    };
    palco.querySelectorAll(".inv-espaco").forEach((b) => {
      ["mouseenter", "focus"].forEach((t) => b.addEventListener(t, () => marcar(b.dataset.slot, true)));
      ["mouseleave", "blur"].forEach((t) => b.addEventListener(t, () => marcar(b.dataset.slot, false)));
    });
    const medir = () => { if (palco.isConnected !== false) desenharFios(palco); };
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(medir);
    // As camadas têm tamanho fixo (aspect-ratio), mas a coluna muda com a janela.
    if (typeof ResizeObserver === "function") {
      if (host._observadorFios) host._observadorFios.disconnect();
      host._observadorFios = new ResizeObserver(() => { if (typeof requestAnimationFrame === "function") requestAnimationFrame(medir); });
      host._observadorFios.observe(palco);
    }
  }

  // ------------------------------------------------------------------ estado da tela (por host)
  const estados = new WeakMap();
  function estadoDe(host) {
    if (!estados.has(host)) estados.set(host, { sel: null, busca: "", grupo: "", ordem: "raridade", ampliado: false, desenhado: null, ultimaSel: "" });
    return estados.get(host);
  }

  // Linhas da mochila com uma chave estável por unidade de tela (dois itens iguais não empilháveis
  // viram "nome#0" e "nome#1").
  function chavesDaMochila(mochila) {
    const contagem = {};
    return (mochila || []).map((linha) => {
      const n = contagem[linha.nome] || 0;
      contagem[linha.nome] = n + 1;
      return Object.assign({ chaveTela: linha.nome + "#" + n }, linha);
    });
  }

  // Selo de estado na grade: pílula com fundo e ícone SVG (nunca um caractere solto).
  const SELOS = {
    melhor: { texto: "Melhora o que você usa", d: "M12 5 L19 13 L14.5 13 L14.5 19 L9.5 19 L9.5 13 L5 13 Z" },
    nao: { texto: "Sua classe não usa", d: "M7 7 L17 17 M17 7 L7 17" },
  };
  function seloEstado(tipo) {
    const info = SELOS[tipo];
    const selo = html("span", "inv-selo inv-selo-" + tipo);
    selo.setAttribute("role", "img");
    selo.setAttribute("aria-label", info.texto);
    selo.title = info.texto;
    const s = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    s.append(svg("path", { d: info.d }));
    selo.append(s);
    return selo;
  }

  // Medalhão 1:1 do item (docs/arte/ART-BIBLE.md): disco com a cor da raridade, anel em bisel e o ícone cheio.
  // Naipe do arcano menor (ART-BIBLE): Espadas = armas; Paus = cajados, arcos e armaduras;
  // Ouros = joias, acessórios e o resto; Copas = poções e consumíveis.
  const NAIPES = {
    espadas: { nome: "Espadas", d: "M12 2 L13.5 13 L17 13 L17 14.8 L13 14.8 L13 19 L14.8 20.4 L12 22 L9.2 20.4 L11 19 L11 14.8 L7 14.8 L7 13 L10.5 13 Z" },
    paus: { nome: "Paus", d: "M11 22 L11 8 C8.6 7.2 7.6 4.8 8.6 2.6 C10.2 3.6 11.4 5 12 6.6 C12.6 5 13.8 3.6 15.4 2.6 C16.4 4.8 15.4 7.2 13 8 L13 22 Z" },
    ouros: { nome: "Ouros", d: "M12 2.5 A9.5 9.5 0 1 1 11.99 2.5 Z M12 6 L13.4 10.3 L17.8 10.3 L14.2 12.9 L15.6 17.2 L12 14.6 L8.4 17.2 L9.8 12.9 L6.2 10.3 L10.6 10.3 Z" },
    copas: { nome: "Copas", d: "M4.5 3.5 L19.5 3.5 C19.5 9 16.5 12.2 13 12.8 L13 18 L16.5 19.6 L16.5 21.5 L7.5 21.5 L7.5 19.6 L11 18 L11 12.8 C7.5 12.2 4.5 9 4.5 3.5 Z" },
  };
  const ORDEM_RARIDADE = { comum: 1, incomum: 2, raro: 3, epico: 4, lendario: 5, mitico: 6 };
  function naipeDoItem(item) {
    if (!item) return "ouros";
    const forma = iconeDoItem(item);
    if (item.categoria === "consumivel" || item.categoria === "livro" || ["pocao", "pergaminho"].includes(forma)) return "copas";
    if (["bordao", "cajado", "arco", "besta"].includes(forma) || item.slot === "distancia") return "paus";
    if (item.slot === "arma" || ["espada", "adaga", "rapieira", "machado", "maca", "frigideira"].includes(forma)) return "espadas";
    if (["cabeca", "manto", "armadura", "maos", "pes", "escudo"].includes(item.slot)) return "paus";
    return "ouros";
  }
  function marcaNaipe(nome) {
    const n = NAIPES[nome] || NAIPES.ouros;
    const s = svg("svg", { class: "inv-naipe", viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    s.dataset.naipe = nome;
    s.append(svg("path", { d: n.d, "fill-rule": "evenodd" }));
    return s;
  }

  // 3b: aro da raridade em forma, como na ART-BIBLE (§8): comum liso, incomum 4 cravos, raro 8,
  // épico 8 e uma gema, lendário aro duplo com 12 pontas, mítico o mesmo e uma gema.
  const ARO = { comum: [0, false, false], incomum: [4, false, false], raro: [8, false, false], epico: [8, false, true], lendario: [12, true, false], mitico: [12, true, true] };
  function aroRaridade(r) {
    const [cravos, duplo, gema] = ARO[r] || ARO.comum;
    const s = svg("svg", { class: "inv-aro", viewBox: "0 0 40 40", "aria-hidden": "true", focusable: "false" });
    s.append(svg("circle", { cx: 20, cy: 20, r: 19, class: "inv-aro-linha" }));
    if (duplo) s.append(svg("circle", { cx: 20, cy: 20, r: 17.2, class: "inv-aro-linha" }));
    const giro = cravos === 4 ? Math.PI / 4 : 0;
    for (let i = 0; i < cravos; i += 1) {
      const a = giro + (i / cravos) * Math.PI * 2 - Math.PI / 2;
      const x = 20 + 19 * Math.cos(a), y = 20 + 19 * Math.sin(a);
      if (duplo) {
        // Ponta: triângulo pequeno para fora do aro.
        const px = 20 + 21.4 * Math.cos(a), py = 20 + 21.4 * Math.sin(a);
        const lx = Math.cos(a + Math.PI / 2) * 1.1, ly = Math.sin(a + Math.PI / 2) * 1.1;
        s.append(svg("path", { d: `M${(x + lx).toFixed(2)} ${(y + ly).toFixed(2)} L${px.toFixed(2)} ${py.toFixed(2)} L${(x - lx).toFixed(2)} ${(y - ly).toFixed(2)} Z`, class: "inv-aro-cravo" }));
      } else {
        s.append(svg("circle", { cx: x.toFixed(2), cy: y.toFixed(2), r: 1.25, class: "inv-aro-cravo" }));
      }
    }
    if (gema) s.append(svg("path", { d: "M20 -0.6 L22.3 1.8 L20 4.2 L17.7 1.8 Z", class: "inv-aro-gema" }));
    return s;
  }

  // opcoes (hub de Técnicas): { figura: nó já pronto, naipe: "espadas" | "paus" | "ouros" | "copas" }.
  // Sem opções, é a medalha do item de sempre.
  function medalha(item, raridade, opcoes) {
    const o = opcoes || {};
    const m = html("span", "inv-moldura inv-medalha");
    const r = raridade || "comum";
    m.dataset.raridade = r;
    m.append(o.figura || figuraDoItem(item, 64));
    if (m.firstChild.tagName === "IMG") m.dataset.arte = "ia";
    // Raridade também em forma (não só cor): de 1 a 6 losangos embaixo da medalha.
    const pips = html("span", "inv-pips");
    pips.setAttribute("aria-hidden", "true");
    for (let i = 0; i < (ORDEM_RARIDADE[r] || 1); i += 1) pips.append(html("span", "inv-pip"));
    const naipe = o.naipe || naipeDoItem(item);
    m.dataset.naipe = naipe;
    m.append(aroRaridade(r), pips, marcaNaipe(naipe));
    return m;
  }

  function seloRaridade(item, extra) {
    const selo = html("span", "selo-raridade", [item.raridadeNome || "Comum", extra].filter(Boolean).join(" · "));
    selo.dataset.raridade = item.raridade || "comum";
    return selo;
  }

  // ------------------------------------------------------------------ botão de fechar detalhe
  // Um desenho só para o "x" dos painéis de detalhe (loja e mochila). Rótulo acessível "Fechar detalhe",
  // diferente do "Fechar loja" da janela; o estilo também é outro (redondo, sem moldura de botão).
  function botaoFecharDetalhe(acao) {
    const b = botao("", "fechar-detalhe fechar-x", acao);
    b.setAttribute("aria-label", "Fechar detalhe");
    b.title = "Fechar detalhe";
    const s = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    s.append(svg("path", { d: "M6 6 L18 18 M18 6 L6 18" }));
    b.append(s);
    return b;
  }

  // Resumo curto da troca para o cartão (3c): seta para cima "Dano", para baixo "CA". Seta + palavra + cor suave,
  // nunca só a cor. Os números vêm prontos do servidor (comparacao.linhas); nada é calculado aqui.
  function resumoDaTroca(comp) {
    if (!comp) return null;
    const marcas = [];
    (comp.linhas || []).forEach((l) => {
      const d = Math.sign(Number(l.delta) || 0);
      if (!l.neutro && d) marcas.push({ d, texto: l.rotulo });
    });
    if ((comp.ganha || []).length) marcas.push({ d: 1, texto: "bônus" });
    if ((comp.perde || []).length) marcas.push({ d: -1, texto: "bônus" });
    if (!marcas.length) return null;
    const caixa = html("span", "troca-resumo");
    const falado = [];
    marcas.slice(0, 3).forEach((m) => {
      const chip = html("span", "troca-marca");
      chip.dataset.delta = String(m.d);
      const seta = svg("svg", { class: "troca-seta", viewBox: "0 0 12 12", "aria-hidden": "true", focusable: "false" });
      seta.append(svg("path", { d: m.d > 0 ? "M6 1.5 L11 10 L1 10 Z" : "M1 2 L11 2 L6 10.5 Z" }));
      chip.append(seta, document.createTextNode(m.texto));
      caixa.append(chip);
      falado.push((m.d > 0 ? "melhora " : "piora ") + m.texto);
    });
    caixa.setAttribute("aria-hidden", "true");
    caixa.title = falado.join(", ");
    caixa.dataset.falado = falado.join(", ");
    return caixa;
  }

  // ------------------------------------------------------------------ painel de detalhes
  function blocoLista(titulo, itens, classe) {
    if (!itens || !itens.length) return null;
    const bloco = html("div", "inv-bloco");
    bloco.append(html("p", "inv-bloco-titulo", titulo));
    const ul = html("ul", "inv-lista" + (classe ? " " + classe : ""));
    itens.forEach((t) => ul.append(t.texto ? html("li", t.ok == null ? null : t.ok ? "inv-req-ok" : "inv-req-nao", t.texto) : html("li", null, t)));
    bloco.append(ul);
    return bloco;
  }

  function cabecalhoItem(item, subtitulo) {
    const topo = html("div", "inv-det-topo");
    const moldura = medalha(item, item.raridade);
    const textos = html("div", "inv-det-textos");
    // O selo já diz o tipo: o nome do espaço só entra se disser outra coisa (sem "Arma corpo a corpo" duas vezes).
    if (subtitulo && subtitulo !== item.slotNome) textos.append(html("p", "inv-det-espaco", subtitulo));
    textos.append(html("p", "inv-det-nome", rotulo(item.nome) + (item.quantidade > 1 ? " ×" + item.quantidade : "")));
    textos.append(seloRaridade(item, item.slotNome || item.categoriaNome));
    topo.append(moldura, textos);
    return topo;
  }

  function blocoConjunto(item, conjuntos) {
    if (!item.conjunto) return null;
    const c = (conjuntos || []).find((x) => x.id === item.conjunto);
    const bloco = html("div", "inv-bloco");
    bloco.append(html("p", "inv-bloco-titulo", "Conjunto"));
    const texto = item.conjuntoNome + (c ? " · " + c.vestidas + "/" + c.total + " peças vestidas" : "");
    bloco.append(html("p", "inv-det-conjunto", texto));
    if (c && c.bonus && c.bonus.length) {
      const ul = html("ul", "inv-lista inv-bonus");
      c.bonus.forEach((b) => {
        const li = html("li", null, "(" + b.pecas + ") " + b.efeitosTexto.join(" · "));
        li.dataset.ativo = b.ativo ? "true" : "false";
        ul.append(li);
      });
      bloco.append(ul);
    }
    return bloco;
  }

  function corpoItem(item, conjuntos) {
    const partes = [];
    if (item.descricao) partes.push(html("p", "inv-det-descricao", item.descricao));
    if (item.atributos && item.atributos.length) {
      const dl = html("dl", "inv-atributos");
      item.atributos.forEach((a) => dl.append(html("dt", null, a.rotulo), html("dd", null, a.valor)));
      partes.push(dl);
    }
    if (item.propriedades && item.propriedades.length) {
      const chips = html("p", "inv-props");
      item.propriedades.forEach((p) => chips.append(html("span", "inv-prop", p)));
      partes.push(chips);
    }
    partes.push(blocoLista("Efeitos", item.efeitosTexto));
    partes.push(blocoConjunto(item, conjuntos));
    // Com a ficha, o servidor marca cada requisito (ok: a ficha atende?) e o CSS põe ✓ ou ✗.
    partes.push(blocoLista("Requisitos", item.requisitosMarcados || item.requisitos));
    return partes.filter(Boolean);
  }

  function comparacao(opcao, atualItem, item) {
    const comp = opcao && opcao.comparacao;
    if (!comp) return null;
    const bloco = html("div", "inv-comparacao");
    const titulo = comp.atual ? "Comparado com " + rotulo(comp.atual.nome) : opcao.slotNome + " está vazio";
    // Cartão 200 (R18): linha que não muda ("Dano d6 → d6") não entra na tabela.
    const linhas = (comp.linhas || []).filter((l) => String(l.antes) !== String(l.depois) || Number(l.delta));
    if (atualItem && atualItem.raridade !== item.raridade) {
      const delta = (item.ordemRaridade || 1) - (atualItem.ordemRaridade || 1);
      linhas.push({ rotulo: "Raridade", antes: atualItem.raridadeNome, depois: item.raridadeNome, delta: Math.sign(delta), neutro: true });
    }
    // Com o mesmo de tudo, uma linha só no lugar da caixa.
    if (comp.atual && !linhas.length && !(comp.ganha || []).length && !(comp.perde || []).length) {
      bloco.classList.add("inv-comparacao-igual");
      bloco.append(html("p", "inv-bloco-titulo", titulo + ": nada muda."));
      return bloco;
    }
    bloco.append(html("p", "inv-bloco-titulo", titulo));
    if (linhas.length) {
      const tabela = html("dl", "inv-comp-linhas");
      linhas.forEach((l) => {
        const dd = html("dd");
        dd.dataset.delta = l.neutro ? "0" : String(Math.sign(Number(l.delta) || 0));
        dd.append(html("span", "inv-comp-antes", l.antes), html("span", "inv-comp-seta", " → "), html("span", "inv-comp-depois", l.depois));
        if (!l.neutro && Number(l.delta)) dd.append(html("span", "inv-comp-marca", Number(l.delta) > 0 ? " ▲ melhora" : " ▼ piora"));
        tabela.append(html("dt", null, l.rotulo), dd);
      });
      bloco.append(tabela);
    }
    const ganha = blocoLista("Ganha", comp.ganha, "inv-ganha");
    const perde = blocoLista("Perde", comp.perde, "inv-perde");
    if (ganha) bloco.append(ganha);
    if (perde) bloco.append(perde);
    if (!linhas.length && !ganha && !perde) bloco.append(html("p", "inv-det-descricao", "Nenhuma diferença nas regras."));
    return bloco;
  }

  function painelDetalhes(dados, estado, porSlot, mochila, selecionar) {
    const painel = html("section", "inv-detalhes");
    painel.setAttribute("aria-live", "polite");
    painel.setAttribute("aria-label", "Detalhes");
    const acoes = dados.acoes || {};
    const bloqueado = Boolean(dados.bloqueado);
    const sel = estado.sel;
    if (!sel) {
      painel.dataset.vazio = "true";
      painel.append(html("p", "inv-dica", "Escolha um espaço do personagem ou um item da mochila para ver os detalhes."));
      return painel;
    }
    const fechar = botaoFecharDetalhe(() => selecionar(null));
    const corpo = html("div", "inv-det-corpo");
    const botoes = html("div", "inv-det-acoes");
    let outras = null;
    let perigo = null;

    if (sel.tipo === "slot") {
      const espaco = (dados.inventario.espacos || []).find((e) => e.slot === sel.valor) || { slot: sel.valor, nome: sel.valor };
      const item = porSlot[sel.valor];
      if (item) {
        corpo.append(cabecalhoItem(item, espaco.nome), ...corpoItem(item, dados.inventario.conjuntos));
        if (!bloqueado && acoes.desequipar) {
          const tirar = botao("Desequipar", "botao-secundario", () => {
            selecionar({ tipo: "item", valor: item.nome + "#0" }, true);
            acoes.desequipar(sel.valor);
          });
          tirar.setAttribute("aria-label", "Desequipar " + rotulo(item.nome));
          botoes.append(tirar);
        } else if (!bloqueado && dados.avisoTroca) {
          // Bug 16 (15/12): em combate o botão não some calado; a tela diz por que não dá para trocar.
          botoes.append(html("p", "inv-aviso-usar", dados.avisoTroca));
        }
      } else {
        const topo = html("div", "inv-det-topo");
        const moldura = html("span", "inv-moldura");
        moldura.dataset.vazio = "true";
        moldura.append(figuraDoEspaco(sel.valor, 64));
        const textos = html("div", "inv-det-textos");
        textos.append(html("p", "inv-det-espaco", espaco.nome), html("p", "inv-det-nome", "Vazio"));
        topo.append(moldura, textos);
        corpo.append(topo);
      }
      // Opções da mochila para este espaço: só escolhem (a ação fica no painel do item).
      const opcoes = mochila.filter((l) => l.equipar && l.equipar.slot === sel.valor);
      const bloco = html("div", "inv-bloco inv-bloco-opcoes");
      bloco.append(html("p", "inv-bloco-titulo", item ? "Outras opções na mochila" : "Na mochila para este espaço"));
      if (opcoes.length) {
        const ul = html("ul", "inv-opcoes");
        opcoes.forEach((l) => {
          const li = html("li");
          const b = botao("", "inv-opcao", () => selecionar({ tipo: "item", valor: l.chaveTela }));
          b.dataset.raridade = l.raridade || "comum";
          b.append(figuraDoItem(l, 64), html("span", null, rotulo(l.nome)));
          li.append(b);
          ul.append(li);
        });
        bloco.append(ul);
      } else {
        bloco.append(html("p", "inv-det-descricao", "Nada na mochila serve neste espaço."));
      }
      outras = bloco;
    } else {
      const linha = mochila.find((l) => l.chaveTela === sel.valor);
      if (!linha) {
        painel.dataset.vazio = "true";
        painel.append(html("p", "inv-dica", "Escolha um espaço do personagem ou um item da mochila para ver os detalhes."));
        return painel;
      }
      corpo.append(cabecalhoItem(linha, "Na mochila"), ...corpoItem(linha, dados.inventario.conjuntos));
      const opcao = linha.equipar;
      if (opcao) {
        const atual = porSlot[opcao.slot];
        const comp = comparacao(opcao, atual, linha);
        if (comp) corpo.append(comp);
        if (opcao.permitido === false && opcao.motivo) corpo.append(html("p", "inv-aviso", opcao.motivo));
        if (!bloqueado && acoes.equipar) {
          const b = botao(opcao.substitui ? "Trocar" : "Equipar", "botao-selo", () => {
            selecionar({ tipo: "slot", valor: opcao.slot }, true);
            acoes.equipar(linha.nome);
          });
          const atualNome = atual ? rotulo(atual.nome) : "";
          b.setAttribute("aria-label", "Equipar " + rotulo(linha.nome) + (atualNome ? " no lugar de " + atualNome : ""));
          if (opcao.permitido === false) b.disabled = true;
          botoes.append(b);
        } else if (!bloqueado && dados.avisoTroca) {
          botoes.append(html("p", "inv-aviso-usar", dados.avisoTroca));
        }
      }
      if (!bloqueado) {
        // usarSoCura: na cidade, "Usar" só aparece nos consumíveis de cura.
        if (acoes.usar && linha.usavel && (!acoes.usarSoCura || linha.cura)) {
          const usar = botao("Usar", "botao-selo", () => acoes.usar(linha.nome));
          usar.setAttribute("aria-label", "Usar " + rotulo(linha.nome));
          botoes.append(usar);
        } else if (dados.avisoUsar && linha.usavel) {
          // Sem "Usar" de mentira: diz por que não dá agora (ex.: herói caído a 0 PV).
          botoes.append(html("p", "inv-aviso-usar", dados.avisoUsar));
        }
        if (linha.leitura) {
          // Pergaminho de uso único: lido na missão, dispara a técnica uma vez e some. Na cidade, só o aviso.
          if (acoes.ler) {
            const ler = botao("Ler", "botao-selo", () => acoes.ler(linha));
            ler.setAttribute("aria-label", "Ler " + rotulo(linha.nome));
            botoes.append(ler);
          } else {
            botoes.append(html("p", "inv-aviso-usar", dados.avisoUsar || "Uso único em missão: leve na mochila e leia durante a aventura."));
          }
        } else if (acoes.estudar && linha.categoria === "livro") botoes.append(botao("Estudar", "botao-secundario", () => acoes.estudar(linha.nome)));
        if (acoes.guardar) {
          const guardar = botao("Guardar no baú", "botao-secundario", () => { selecionar(null, true); acoes.guardar(linha.nome); });
          guardar.setAttribute("aria-label", "Guardar " + rotulo(linha.nome) + " no baú");
          botoes.append(guardar);
        }
        if (acoes.descartar) perigo = blocoDescartar(linha, acoes, () => selecionar(null, true), window.rpgConfirmar);
      }
    }
    const cabecalho = html("div", "det-cabecalho");
    const topo = corpo.firstChild;
    if (topo) cabecalho.append(topo);
    cabecalho.append(fechar);
    painel.append(cabecalho, corpo);
    if (botoes.childElementCount) painel.append(botoes);
    if (perigo) painel.append(perigo);
    if (outras) painel.append(outras);
    const assinatura = sel.tipo + ":" + sel.valor;
    if (assinatura !== estado.ultimaSel) painel.classList.add("inv-surge");
    estado.ultimaSel = assinatura;
    return painel;
  }

  // 2e/2f: "Descartar" fica longe das outras ações, em cor de perigo e sempre com confirmação.
  // Item insubstituível (da história) vem com o motivo do servidor: o botão fica desabilitado e o
  // motivo aparece escrito logo abaixo. confirmar: a função rpgConfirmar (injetada para os testes).
  function blocoDescartar(linha, acoes, aoDescartar, confirmar) {
    const bloco = html("div", "inv-det-perigo");
    const nome = rotulo(linha.nome);
    const b = botao("Descartar", "botao-perigo", async () => {
      const ok = await confirmar({
        titulo: "Descartar " + nome + "?",
        texto: "Esta ação não pode ser desfeita.",
        confirmar: "Descartar",
        cancelar: "Cancelar",
        perigo: true,
      });
      if (!ok) return;
      if (aoDescartar) aoDescartar();
      acoes.descartar(linha.nome);
    });
    b.setAttribute("aria-label", "Descartar " + nome);
    bloco.append(b);
    if (linha.motivoNaoDescarta) {
      b.disabled = true;
      const motivo = html("p", "inv-det-motivo", linha.motivoNaoDescarta);
      motivo.id = "inv-motivo-" + (++seqMotivo).toString(36);
      b.setAttribute("aria-describedby", motivo.id);
      bloco.append(motivo);
      bloco.dataset.bloqueado = "true";
    }
    return bloco;
  }
  let seqMotivo = 0;

  // ------------------------------------------------------------------ mochila em grade
  function filtrar(mochila, estado) {
    const termo = estado.busca.trim().toLocaleLowerCase("pt-BR");
    const lista = mochila.filter((l) => (!estado.grupo || l.grupo === estado.grupo)
      && (!termo || l.nome.toLocaleLowerCase("pt-BR").includes(termo)));
    const porNome = (a, b) => rotulo(a.nome).localeCompare(rotulo(b.nome), "pt-BR");
    if (estado.ordem === "nome") lista.sort(porNome);
    else if (estado.ordem === "tipo") lista.sort((a, b) => (a.grupo || "").localeCompare(b.grupo || "") || porNome(a, b));
    else lista.sort((a, b) => (b.ordemRaridade || 1) - (a.ordemRaridade || 1) || porNome(a, b));
    return lista;
  }

  // Resumo da comparação feita no servidor: 1 melhora, -1 piora, 0 igual ou misto.
  function saldoDaTroca(opcao) {
    const comp = opcao && opcao.comparacao;
    if (!comp) return 0;
    let saldo = (comp.linhas || []).reduce((soma, l) => soma + Math.sign(Number(l.delta) || 0), 0);
    if ((comp.ganha || []).length) saldo += 1;
    if ((comp.perde || []).length) saldo -= 1;
    return Math.sign(saldo);
  }

  function grade(mochila, estado, selecionar, acaoPrincipal, extras) {
    const { nomesGrupo = {}, arrastar = null } = extras || {};
    const ul = html("ul", "inv-grade");
    const lista = filtrar(mochila, estado);
    lista.forEach((l) => {
      const li = html("li");
      const b = botao("", "inv-celula", () => selecionar(estado.sel && estado.sel.valor === l.chaveTela ? null : { tipo: "item", valor: l.chaveTela }));
      b.dataset.raridade = l.raridade || "comum";
      b.setAttribute("aria-pressed", estado.sel && estado.sel.tipo === "item" && estado.sel.valor === l.chaveTela ? "true" : "false");
      b.dataset.chave = l.chaveTela;
      // Teclado (2g): Enter escolhe o item; Enter de novo no item escolhido equipa (ou usa).
      b.addEventListener("keydown", (evento) => {
        if (evento.key !== "Enter" || b.getAttribute("aria-pressed") !== "true" || !acaoPrincipal) return;
        const fazer = acaoPrincipal(l);
        if (!fazer) return;
        evento.preventDefault();
        fazer();
      });
      b.setAttribute("aria-label", rotulo(l.nome) + (l.quantidade > 1 ? ", " + l.quantidade + " unidades" : "") + ", " + (l.raridadeNome || "Comum"));
      const moldura = medalha(l, l.raridade);
      if (l.quantidade > 1) moldura.append(html("span", "inv-qtd", "×" + l.quantidade));
      // Selo rápido: a classe não usa, ou melhora o que está vestido no mesmo espaço.
      if (l.equipar && l.equipar.permitido === false) {
        moldura.append(seloEstado("nao"));
        b.setAttribute("aria-label", b.getAttribute("aria-label") + ", sua classe não usa");
      } else if (l.equipar && saldoDaTroca(l.equipar) > 0) {
        moldura.append(seloEstado("melhor"));
        b.setAttribute("aria-label", b.getAttribute("aria-label") + ", melhora o equipamento atual");
      }
      b.append(moldura, html("span", "inv-celula-nome", rotulo(l.nome)));
      // Selo "Novo": entrou na mochila (recompensa ou fim de missão) e a pessoa ainda não abriu a aba.
      if (l.novo) {
        b.append(html("span", "inv-novo", "Novo"));
        b.setAttribute("aria-label", b.getAttribute("aria-label") + ", novo");
      }
      // 3c: o que muda se vestir (setas + palavra), quando a classe usa o item.
      const resumo = l.equipar && l.equipar.permitido !== false ? resumoDaTroca(l.equipar.comparacao) : null;
      if (resumo) {
        b.append(resumo);
        b.setAttribute("aria-label", b.getAttribute("aria-label") + ", " + resumo.dataset.falado);
      }
      // 4b: tooltip com nome, raridade, tipo e o que muda contra o equipado (seta e palavra, não só cor).
      const dica = dicaDoItem(l, nomesGrupo[l.grupo]);
      dica.id = "inv-dica-" + (++seqDica).toString(36);
      b.setAttribute("aria-describedby", dica.id);
      li.append(b, dica);
      if (arrastar) arrastar(b, l);
      ul.append(li);
    });
    if (!lista.length && mochila.length) {
      return html("p", "inv-dica", "Nada encontrado com esse filtro.");
    }
    // Espaços livres desenhados: a mochila parece mochila mesmo com pouco dentro (só visual). Sem limite de
    // espaço (UX5-05, E3), só uma caixa vazia depois dos itens: fileiras tracejadas sugeriam um limite que não há.
    const livres = extras && extras.semLimite ? 1 : Math.max(8, Math.ceil(lista.length / 4) * 4) - lista.length;
    for (let i = 0; i < livres; i += 1) {
      const li = html("li", "inv-livre");
      li.setAttribute("aria-hidden", "true");
      li.append(icone("bolsa", "inv-fantasma"), html("span", "inv-celula-nome", "Espaço livre")); // 4a: ícone discreto e rótulo
      ul.append(li);
    }
    if (!lista.length) {
      const caixa = html("div", "inv-vazia");
      caixa.append(html("p", "inv-dica", "Mochila vazia. Itens comprados na loja ou achados nas missões aparecem aqui."), ul);
      return caixa;
    }
    return ul;
  }

  let seqDica = 0;
  function dicaDoItem(l, tipo) {
    const dica = html("span", "inv-dica-item");
    dica.setAttribute("role", "tooltip");
    dica.append(html("strong", null, rotulo(l.nome)), html("span", "inv-dica-sub", [l.raridadeNome || "Comum", tipo].filter(Boolean).join(" · ")));
    const comp = l.equipar && l.equipar.permitido !== false && l.equipar.comparacao;
    if (l.equipar && l.equipar.permitido === false) dica.append(html("span", "inv-dica-linha", "Sua classe não usa"));
    if (comp) {
      dica.append(html("span", "inv-dica-linha", comp.atual ? "Contra " + rotulo(comp.atual.nome) + ":" : (l.equipar.slotNome || "Espaço") + " está vazio"));
      (comp.linhas || []).forEach((x) => {
        const d = Math.sign(Number(x.delta) || 0);
        const linha = html("span", "inv-dica-linha", x.rotulo + ": " + x.antes + " → " + x.depois + (d > 0 ? " ↑ melhora" : d < 0 ? " ↓ piora" : ""));
        linha.dataset.delta = String(d);
        dica.append(linha);
      });
    }
    return dica;
  }

  // 4c: arrastar da mochila e soltar no espaço do boneco. Só os espaços compatíveis aceitam (o mesmo
  // espaço que o botão Equipar usaria); soltar chama a mesma ação acoes.equipar, sem regra nova.
  function arrastarDaMochila(host, dados) {
    if (dados.bloqueado || !(dados.acoes && dados.acoes.equipar)) return null;
    return (b, l) => {
      if (!l.equipar || l.equipar.permitido === false) return;
      b.draggable = true;
      b.addEventListener("dragstart", (ev) => {
        host._arrastando = l;
        if (ev.dataTransfer) { ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", l.nome); }
        host.querySelectorAll(".inv-espaco").forEach((s) => { if (s.dataset.slot === l.equipar.slot) s.dataset.compativel = "true"; });
        host.dataset.arrastando = "true";
      });
      b.addEventListener("dragend", () => {
        host._arrastando = null;
        delete host.dataset.arrastando;
        host.querySelectorAll(".inv-espaco").forEach((s) => { delete s.dataset.compativel; delete s.dataset.sobre; });
      });
    };
  }
  function soltarNoEspaco(host, b, slot, dados) {
    if (dados.bloqueado || !(dados.acoes && dados.acoes.equipar)) return;
    const aceita = () => host._arrastando && host._arrastando.equipar && host._arrastando.equipar.slot === slot;
    b.addEventListener("dragover", (ev) => { if (aceita()) { ev.preventDefault(); b.dataset.sobre = "true"; } });
    b.addEventListener("dragleave", () => { delete b.dataset.sobre; });
    b.addEventListener("drop", (ev) => {
      if (!aceita()) return;
      ev.preventDefault();
      const l = host._arrastando;
      host._arrastando = null;
      dados.acoes.equipar(l.nome);
    });
  }

  // Busca, ordem e filtros só aparecem com mais de 8 itens (UX-3): com 3 itens eram 9 controles.
  const MINIMO_FILTROS = 9;
  function barraMochila(dados, mochila, estado, atualizarGrade) {
    const barra = html("div", "inv-barra");
    const unidades = mochila.reduce((soma, l) => soma + (l.quantidade || 1), 0);
    if (unidades < MINIMO_FILTROS) {
      estado.busca = "";
      estado.grupo = "";
      barra.hidden = true;
      return barra;
    }
    const busca = html("input", "inv-busca");
    busca.type = "search";
    busca.placeholder = "Buscar na mochila";
    busca.setAttribute("aria-label", "Buscar item pelo nome");
    busca.value = estado.busca;
    busca.addEventListener("input", () => { estado.busca = busca.value; atualizarGrade(); });
    const ordem = html("select", "inv-ordem");
    ordem.setAttribute("aria-label", "Ordenar a mochila");
    ORDENS.forEach((o) => {
      const opt = html("option", null, "Ordenar: " + o.nome);
      opt.value = o.id;
      opt.selected = o.id === estado.ordem;
      ordem.append(opt);
    });
    ordem.addEventListener("change", () => { estado.ordem = ordem.value; atualizarGrade(); });
    barra.append(busca, ordem);

    const grupos = dados.inventario.grupos || [];
    if (grupos.length > 1) {
      const filtros = html("div", "inv-filtros");
      filtros.setAttribute("role", "group");
      filtros.setAttribute("aria-label", "Filtrar por tipo");
      [{ id: "", nome: "Todos" }].concat(grupos).forEach((g) => {
        const qtd = mochila.filter((l) => !g.id || l.grupo === g.id).reduce((soma, l) => soma + (l.quantidade || 1), 0);
        const b = botao(g.nome + " " + qtd, "inv-filtro", () => {
          estado.grupo = g.id;
          filtros.querySelectorAll(".inv-filtro").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
          atualizarGrade();
        });
        b.setAttribute("aria-pressed", estado.grupo === g.id ? "true" : "false");
        filtros.append(b);
      });
      barra.append(filtros);
    } else {
      estado.grupo = "";
    }
    return barra;
  }

  // 2d: ocupação da mochila. Com limite (capacidade do servidor, que já soma os itens de espaço
  // extra): "x/y espaços" e aviso de cheia. Sem limite (regra atual): "x itens · sem limite".
  function contagemMochila(unidades, capacidade) {
    const caixa = html("span", "inv-contagem");
    const itens = unidades + (unidades === 1 ? " item" : " itens");
    if (typeof capacidade !== "number") {
      caixa.textContent = itens + " · sem limite de espaço";
      caixa.dataset.estado = "livre";
      return caixa;
    }
    const cheia = unidades >= capacidade;
    caixa.dataset.estado = cheia ? "cheia" : unidades >= capacidade - 2 ? "quase" : "livre";
    caixa.append(html("span", "inv-contagem-numero", unidades + "/" + capacidade + " espaços"));
    if (cheia) caixa.append(html("strong", "inv-contagem-cheia", " · Mochila cheia: descarte ou guarde algo para pegar mais"));
    const barra = html("span", "inv-capacidade");
    barra.setAttribute("role", "meter");
    barra.setAttribute("aria-label", "Ocupação da mochila");
    barra.setAttribute("aria-valuemin", "0");
    barra.setAttribute("aria-valuemax", String(capacidade));
    barra.setAttribute("aria-valuenow", String(Math.min(unidades, capacidade)));
    const cheio = html("span", "inv-capacidade-cheio");
    cheio.style.width = Math.min(100, Math.round((unidades / Math.max(1, capacidade)) * 100)) + "%";
    barra.append(cheio);
    caixa.append(barra);
    return caixa;
  }

  // ------------------------------------------------------------------ conjuntos
  function conjuntos(todos) {
    const lista = (todos || []).filter((c) => c.vestidas > 0);
    if (!lista.length) return null;
    const box = html("div", "conjuntos inv-conjuntos");
    lista.forEach((c) => {
      const bloco = html("section", "conjunto");
      bloco.append(html("p", "conjunto-titulo", "Conjunto " + c.nome + " · " + c.vestidas + "/" + c.total + " peças vestidas"));
      if (c.pensadoPara && c.pensadoPara.length) bloco.append(html("p", "conjunto-para", "Pensado para " + c.pensadoPara.join(", ")));
      const ul = html("ul");
      c.bonus.forEach((b) => {
        const li = html("li", null, "(" + b.pecas + ") " + b.efeitosTexto.join(" · ") + (b.ativo ? " — ativo" : ""));
        li.dataset.ativo = b.ativo ? "true" : "false";
        ul.append(li);
      });
      bloco.append(ul);
      box.append(bloco);
    });
    return box;
  }

  // ------------------------------------------------------------------ componente
  // host: elemento vazio. dados: { inventario (do servidor), titulo, bloqueado,
  //   acoes: { equipar(nome), desequipar(slot), usar?(nome), estudar?(nome), guardar?(nome), descartar?(nome) } }
  function renderizar(host, dados) {
    if (!host || !dados || !dados.inventario) return;
    garantirIcones();
    const estado = estadoDe(host);
    const inv = dados.inventario;
    const porSlot = {};
    (inv.espacos || []).forEach((e) => { if (e.item) porSlot[e.slot] = e.item; });
    const mochila = chavesDaMochila(inv.mochila);
    // Seleção que deixou de existir (item usado, descartado, trocado): limpa.
    if (estado.sel && estado.sel.tipo === "item" && !mochila.some((l) => l.chaveTela === estado.sel.valor)) estado.sel = null;

    const selecionar = (nova, semDesenhar) => {
      estado.sel = nova;
      if (!semDesenhar) renderizar(host, dados);
      if (nova && !semDesenhar) {
        const alvo = nova.tipo === "slot"
          ? host.querySelector('.inv-espaco[data-slot="' + nova.valor + '"]')
          : host.querySelector(".fechar-detalhe");
        if (alvo) alvo.focus({ preventScroll: nova.tipo === "item" });
      }
    };

    const selItem = estado.sel && estado.sel.tipo === "item" ? mochila.find((l) => l.chaveTela === estado.sel.valor) : null;
    const previa = selItem && selItem.equipar && selItem.equipar.permitido !== false ? selItem : null;

    // Espaços que mudaram desde o último desenho: só o ícone deles anima (a silhueta fica parada).
    const mudou = {};
    ESPACOS.forEach((e) => {
      const nome = porSlot[e.slot] ? porSlot[e.slot].nome : "";
      if (estado.desenhado && nome !== (estado.desenhado[e.slot] || "")) mudou[e.slot] = nome ? "entra" : "sai";
    });
    estado.desenhado = {};
    ESPACOS.forEach((e) => { estado.desenhado[e.slot] = porSlot[e.slot] ? porSlot[e.slot].nome : ""; });

    // Palco: espaços dos dois lados e o personagem no meio.
    const colunas = { esq: html("div", "inv-coluna inv-esq"), dir: html("div", "inv-coluna inv-dir") };
    ESPACOS.forEach((e) => {
      const nome = ((inv.espacos || []).find((x) => x.slot === e.slot) || {}).nome || e.slot;
      const item = porSlot[e.slot];
      const b = botao("", "inv-espaco", () => selecionar(estado.sel && estado.sel.tipo === "slot" && estado.sel.valor === e.slot ? null : { tipo: "slot", valor: e.slot }));
      b.dataset.slot = e.slot;
      b.dataset.vazio = item ? "false" : "true";
      if (item) b.dataset.raridade = item.raridade || "comum";
      const alvoDaPrevia = previa && previa.equipar.slot === e.slot;
      if (alvoDaPrevia) b.dataset.alvo = "true";
      b.setAttribute("aria-pressed", estado.sel && estado.sel.tipo === "slot" && estado.sel.valor === e.slot ? "true" : "false");
      // Estados (2c): vazio (tracejado, ícone fantasma), ocupado (borda na cor da raridade),
      // escolhido (anel dourado) e bloqueado (apagado, com o motivo no tooltip).
      b.dataset.estado = dados.bloqueado ? "bloqueado" : item ? "ocupado" : "vazio";
      const motivo = dados.bloqueado ? (typeof dados.bloqueado === "string" ? dados.bloqueado : MOTIVO_BLOQUEIO) : "";
      if (motivo) b.setAttribute("aria-disabled", "true");
      b.setAttribute("aria-label", nome + ": " + (item ? rotulo(item.nome) + ", " + (item.raridadeNome || "Comum") : "vazio") + (motivo ? ". " + motivo : ""));
      b.title = (item ? rotulo(item.nome) + " (" + (item.raridadeNome || "Comum") + ")" : nome + " vazio") + (motivo ? ". " + motivo : "");
      const iconeEspaco = item ? figuraDoItem(item, 64) : figuraDoEspaco(e.slot, 64);
      if (mudou[e.slot]) {
        iconeEspaco.classList.add("inv-espaco-" + mudou[e.slot]);
        b.dataset.mudou = mudou[e.slot];
      }
      // 2d: ocupado mostra o nome curto do item (corta com reticências; o nome inteiro fica no tooltip).
      const legenda = html("span", "inv-espaco-rotulo", item ? rotulo(item.nome) : ROTULO_CURTO[e.slot] || nome);
      if (item) legenda.classList.add("inv-espaco-item");
      b.append(iconeEspaco, legenda);
      soltarNoEspaco(host, b, e.slot, dados);
      colunas[e.lado].append(b);
    });
    const palco = html("div", "inv-palco");
    palco.dataset.ampliado = estado.ampliado ? "true" : "false";
    const centro = html("div", "inv-centro");
    // Boneco de pé em gravura (padrão quando a arte existe); senão, o vitruviano em SVG.
    const corpo = inv.corpo || "masculino";
    // Se a imagem do corpo falhar, redesenha com o vitruviano e não tenta de novo nesta tela.
    const voltarAoVitruviano = () => {
      if (estado.semBoneco) return;
      estado.semBoneco = true;
      if (host._dadosInventario) renderizar(host, host._dadosInventario);
    };
    const dePe = bonecoDePe(porSlot, estado, previa, corpo, [...host.querySelectorAll(".inv-boneco > img")], voltarAoVitruviano, inv.porte);
    palco.dataset.boneco = dePe ? "pe" : "vitruviano";
    centro.append(dePe || figura(porSlot, estado, previa, host.querySelector(".inv-vitruvio")));
    const ampliar = botao(estado.ampliado ? "Reduzir" : "Ampliar", "inv-ampliar", () => { estado.ampliado = !estado.ampliado; renderizar(host, dados); });
    ampliar.setAttribute("aria-pressed", estado.ampliado ? "true" : "false");
    centro.append(ampliar);
    if (previa) centro.append(html("p", "inv-previa-aviso", "Prévia: " + rotulo(previa.nome)));
    palco.append(colunas.esq, centro, colunas.dir);

    const personagem = html("section", "inv-personagem");
    personagem.setAttribute("aria-label", "Personagem e espaços de equipamento");
    if (dados.titulo) personagem.append(html("p", "inv-titulo", dados.titulo));
    personagem.append(palco);
    const conj = conjuntos(inv.conjuntos);
    if (conj) personagem.append(conj);

    const detalhes = painelDetalhes(dados, estado, porSlot, mochila, selecionar);

    const secaoMochila = html("section", "inv-mochila");
    secaoMochila.setAttribute("aria-label", "Mochila");
    const cab = html("div", "inv-mochila-cab");
    const unidades = mochila.reduce((soma, l) => soma + (l.quantidade || 1), 0);
    // O título "Mochila" repetia a aba logo acima (UX5-02, R12): fica só para o leitor de tela.
    cab.append(html("h3", "visually-hidden", "Mochila"), contagemMochila(unidades, inv.capacidade));
    let gradeAtual = null;
    const nomesGrupo = {};
    (inv.grupos || []).forEach((g) => { nomesGrupo[g.id] = g.nome; });
    const extrasGrade = { nomesGrupo, arrastar: arrastarDaMochila(host, dados), semLimite: typeof inv.capacidade !== "number" };
    const acaoPrincipal = (l) => {
      const acoes = dados.acoes || {};
      if (dados.bloqueado) return null;
      if (l.equipar && l.equipar.permitido !== false && acoes.equipar) {
        return () => { selecionar({ tipo: "slot", valor: l.equipar.slot }, true); acoes.equipar(l.nome); };
      }
      if (l.usavel && acoes.usar && (!acoes.usarSoCura || l.cura)) return () => acoes.usar(l.nome);
      if (l.leitura && acoes.ler) return () => acoes.ler(l);
      return null;
    };
    const atualizarGrade = () => {
      const nova = grade(mochila, estado, selecionar, acaoPrincipal, extrasGrade);
      gradeAtual.replaceWith(nova);
      gradeAtual = nova;
    };
    gradeAtual = grade(mochila, estado, selecionar, acaoPrincipal, extrasGrade);
    secaoMochila.append(cab, barraMochila(dados, mochila, estado, atualizarGrade), gradeAtual);

    host.classList.add("inventario");
    if (!host.dataset.teclas) {
      // Esc fecha os detalhes (útil sobretudo na folha do celular).
      host.dataset.teclas = "1";
      host.addEventListener("keydown", (evento) => {
        if (evento.key === "Escape" && estadoDe(host).sel) {
          evento.preventDefault();
          const anterior = estadoDe(host).sel;
          estadoDe(host).sel = null;
          renderizar(host, host._dadosInventario);
          if (anterior.tipo === "item") {
            const item = Array.from(host.querySelectorAll(".inv-celula")).find((el) => el.dataset.chave === anterior.valor);
            if (item) item.focus();
          }
        }
      });
    }
    host._dadosInventario = dados;
    host.dataset.selecionado = estado.sel ? "true" : "false";
    // O host é o contêiner (mede a largura); o arranjo em grade fica num filho.
    const arranjo = html("div", "inv-arranjo");
    arranjo.append(personagem, detalhes, secaoMochila);
    host.replaceChildren(arranjo);
    if (palco.dataset.boneco === "pe") ligarFios(host, palco);
  }

  // Corpo do boneco trocado na ficha: redesenha o inventário já aberto com os mesmos dados.
  function trocarCorpo(host, corpo) {
    const dados = host && host._dadosInventario;
    if (!dados || !dados.inventario) return;
    renderizar(host, Object.assign({}, dados, { inventario: Object.assign({}, dados.inventario, { corpo }) }));
  }

  // Peças reaproveitadas pela loja (mesmos ícones, mesma ficha, mesma comparação).
  // A ação que o "Ler" escreve no campo; o alvo entra só quando a técnica do pergaminho pede um.
  function textoDeLeitura(linha, alvo) {
    return "Leio o Pergaminho: " + linha.leitura.tecnica + (linha.leitura.contraAlvo && alvo ? " contra " + alvo : "") + ".";
  }

  window.rpgInventario = {
    renderizar, textoDeLeitura, ESPACOS, bonecoDePe, textoDoBoneco, trocarCorpo,
    pecas: { aroRaridade, blocoDescartar, contagemMochila, botaoFecharDetalhe, resumoDaTroca, rotulo, naipeDoItem, marcaNaipe, arteDe, imagemArte, figuraDoItem, figuraDoEspaco, garantirIcones, icone, iconeDoItem, corpoItem, comparacao, saldoDaTroca, seloRaridade, seloEstado, medalha, html, botao },
  };
})();
