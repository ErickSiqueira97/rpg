// Manequim de equipamentos (paper doll) da aba Inventário.
//
// Só desenha: o estado vem do inventário oficial (ficha.detalhamento.equipamento, montado pelo
// servidor em app/engine/equipment.py::equipment_details). Equipar e desequipar continuam passando
// pelas rotas do motor, que valida tudo; aqui só chamamos as ações que o app já tem.
//
// Camadas: cada espaço real do motor tem uma camada <g data-camada="..."> no SVG. Sem arte própria,
// a peça aparece como uma forma neutra coerente com os dados do item (tipo de armadura, tipo de dano,
// arco ou besta). Quando um item ganhar arte (campo "visual" no catálogo), a camada usa a imagem dele
// sem mudar nada na lógica do inventário.
(function () {
  const NS = "http://www.w3.org/2000/svg";

  // Os 9 espaços reais do motor (SLOT_NAMES). Lado e ordem em volta do corpo.
  const ESPACOS = [
    { slot: "cabeca", nome: "Cabeça", lado: "esq", sigla: "◠" },
    { slot: "manto", nome: "Manto", lado: "esq", sigla: "≋" },
    { slot: "armadura", nome: "Armadura", lado: "esq", sigla: "▣" },
    { slot: "maos", nome: "Mãos", lado: "esq", sigla: "∩" },
    { slot: "pes", nome: "Pés", lado: "esq", sigla: "▟" },
    { slot: "acessorio", nome: "Acessório", lado: "dir", sigla: "◇" },
    { slot: "arma", nome: "Arma", lado: "dir", sigla: "⚔" },
    { slot: "escudo", nome: "Escudo", lado: "dir", sigla: "⛉" },
    { slot: "distancia", nome: "À distância", lado: "dir", sigla: "➶" },
  ];
  // Ordem de pintura: o que fica atrás primeiro.
  const ORDEM_CAMADAS = ["manto", "corpo", "pes", "armadura", "maos", "acessorio", "cabeca", "escudo", "distancia", "arma"];

  function el(tag, attrs, filhos) {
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

  // --------------------------------------------------------------- corpo-base (humano, posição neutra)
  function corpoBase() {
    return el("g", { "data-camada": "corpo", class: "manequim-corpo" }, [
      el("ellipse", { cx: 100, cy: 330, rx: 46, ry: 6, class: "manequim-sombra" }),
      el("circle", { cx: 100, cy: 42, r: 20 }),
      el("path", { d: "M92 60 L108 60 L109 70 L91 70 Z" }),
      el("path", { d: "M70 74 Q100 64 130 74 L134 150 Q100 160 66 150 Z" }),
      el("path", { d: "M70 76 L56 132 L54 176 L64 178 L68 136 L78 96 Z" }),
      el("path", { d: "M130 76 L144 132 L146 176 L136 178 L132 136 L122 96 Z" }),
      el("path", { d: "M68 150 Q100 162 132 150 L128 196 L72 196 Z" }),
      el("path", { d: "M74 194 L98 194 L96 318 L82 318 Z" }),
      el("path", { d: "M102 194 L126 194 L118 318 L104 318 Z" }),
    ]);
  }

  // --------------------------------------------------------------- formas neutras por espaço
  function lamina(longa) {
    const fim = longa ? 70 : 120;
    return [
      el("path", { d: `M57 176 L52 ${fim} L49 ${fim + 6} L46 ${fim} L51 176 Z`, class: "manequim-metal" }),
      el("path", { d: "M42 176 L62 176 L62 181 L42 181 Z" }),
      el("path", { d: "M50 181 L54 181 L54 196 L50 196 Z" }),
    ];
  }

  function forma(slot, item) {
    const mec = item || {};
    const props = mec.propriedades || [];
    switch (slot) {
      case "cabeca":
        return [el("path", { d: "M78 40 Q78 14 100 14 Q122 14 122 40 L118 44 Q100 36 82 44 Z" }),
          el("path", { d: "M99 16 L101 16 L101 44 L99 44 Z", class: "manequim-detalhe" })];
      case "manto":
        return [el("path", { d: "M66 72 Q100 62 134 72 L150 300 Q100 312 50 300 Z", class: "manequim-tecido" })];
      case "armadura": {
        const tipo = String(mec.tipoArmadura || "leve");
        const partes = [el("path", { d: "M68 74 Q100 64 132 74 L134 150 Q100 162 66 150 Z", class: "manequim-armadura-" + tipo })];
        if (tipo === "media" || tipo === "pesada") {
          partes.push(el("path", { d: "M80 96 Q100 104 120 96 M78 118 Q100 126 122 118", class: "manequim-detalhe" }));
        }
        if (tipo === "pesada") {
          partes.push(el("path", { d: "M58 70 Q70 62 82 74 L74 92 Q62 88 56 82 Z" }));
          partes.push(el("path", { d: "M142 70 Q130 62 118 74 L126 92 Q138 88 144 82 Z" }));
        }
        return partes;
      }
      case "maos":
        return [el("path", { d: "M52 160 L66 162 L64 182 L52 180 Z" }), el("path", { d: "M148 160 L134 162 L136 182 L148 180 Z" })];
      case "pes":
        return [el("path", { d: "M80 280 L98 280 L98 320 L74 322 Z" }), el("path", { d: "M102 280 L120 280 L126 322 L102 320 Z" })];
      case "acessorio":
        return [el("path", { d: "M90 66 Q100 80 110 66", class: "manequim-fio" }), el("path", { d: "M100 76 L105 82 L100 88 L95 82 Z", class: "manequim-metal" })];
      case "escudo":
        return [el("circle", { cx: 152, cy: 150, r: 22 }), el("circle", { cx: 152, cy: 150, r: 6, class: "manequim-metal" })];
      case "arma":
        if (mec.tipoDano === "contundente") {
          return [el("path", { d: "M50 196 L54 196 L56 110 L52 110 Z" }), el("path", { d: "M44 96 Q54 86 64 96 L62 114 L46 114 Z", class: "manequim-metal" })];
        }
        return lamina(props.includes("duas_maos") || Number(mec.dado || 0) >= 10);
      case "distancia":
        if (String(mec.id || "").includes("besta")) {
          return [el("path", { d: "M150 176 L150 120 L154 120 L154 176 Z" }), el("path", { d: "M136 126 Q152 116 168 126", class: "manequim-fio" })];
        }
        return [el("path", { d: "M160 70 Q182 170 160 270", class: "manequim-fio manequim-arco" }), el("path", { d: "M160 70 L160 270", class: "manequim-corda" })];
      default:
        return [];
    }
  }

  function camada(slot, entrada) {
    const g = el("g", { "data-camada": slot, class: "manequim-peca" });
    if (!entrada) {
      g.dataset.vazio = "true";
      return g;
    }
    g.dataset.raridade = entrada.raridade || "comum";
    if (entrada.visual) {
      // Arte própria do item (preparado para o futuro): ocupa a mesma camada.
      g.append(el("image", { href: entrada.visual, x: 0, y: 0, width: 200, height: 340, preserveAspectRatio: "xMidYMid meet" }));
    } else {
      forma(slot, entrada).forEach((parte) => g.append(parte));
    }
    const titulo = el("title");
    titulo.textContent = entrada.nome;
    g.append(titulo);
    return g;
  }

  // --------------------------------------------------------------- tooltip e painel do espaço
  function descricaoItem(entrada) {
    const linhas = [];
    if (entrada.dado) linhas.push("Dano d" + (entrada.dadoVersatil ? entrada.dado + "/d" + entrada.dadoVersatil : entrada.dado) + " " + (entrada.tipoDano || ""));
    if (entrada.caBase) linhas.push("CA " + entrada.caBase + " (armadura " + String(entrada.tipoArmadura || "").replace("media", "média") + ")");
    if (entrada.bonusCA) linhas.push("+" + entrada.bonusCA + " CA");
    (entrada.efeitosTexto || []).forEach((t) => linhas.push(t));
    if (entrada.descricao) linhas.push(entrada.descricao);
    return linhas;
  }

  function cartaoItem(entrada, espaco) {
    const cartao = html("div", "manequim-cartao");
    cartao.append(html("p", "manequim-cartao-espaco", espaco.nome));
    const nome = html("p", "manequim-cartao-nome", entrada.nome);
    cartao.append(nome);
    if (entrada.raridadeNome) {
      const selo = html("span", "selo-raridade", entrada.raridadeNome);
      selo.dataset.raridade = entrada.raridade || "comum";
      cartao.append(selo);
    }
    descricaoItem(entrada).forEach((linha) => cartao.append(html("p", "manequim-cartao-linha", linha)));
    return cartao;
  }

  // --------------------------------------------------------------- componente
  const anteriores = new WeakMap();

  // host: elemento da aba. dados: { equipados, paraEquipar, info(nome), bloqueado, titulo,
  //   aoEquipar(opcao), aoDesequipar(entrada) } — as ações são as do app (rotas do motor).
  function renderizar(host, dados) {
    const info = dados.info || (() => ({}));
    const porSlot = {};
    (dados.equipados || []).forEach((entrada) => {
      const extra = info(entrada.nome) || {};
      porSlot[entrada.slot] = Object.assign({}, entrada, {
        raridade: extra.raridade || "comum", raridadeNome: extra.raridadeNome, descricao: extra.descricao, visual: extra.visual,
      });
    });
    const antes = anteriores.get(host) || {};
    const agora = {};
    ESPACOS.forEach((e) => { agora[e.slot] = porSlot[e.slot] ? porSlot[e.slot].nome : ""; });
    anteriores.set(host, agora);
    const selecionado = host.dataset.selecionado || "";

    const svg = el("svg", { viewBox: "0 0 200 340", class: "manequim-figura", role: "img", "aria-label": "Seu personagem e o que está equipado" });
    ORDEM_CAMADAS.forEach((slot) => {
      if (slot === "corpo") {
        svg.append(corpoBase());
        return;
      }
      const g = camada(slot, porSlot[slot]);
      // Animação suave só no que mudou desde o último desenho.
      if (agora[slot] !== (antes[slot] || "") && Object.keys(antes).length) g.classList.add(agora[slot] ? "manequim-entra" : "manequim-sai");
      if (slot === selecionado) g.classList.add("manequim-realce");
      svg.append(g);
    });

    const colunas = { esq: html("div", "manequim-coluna manequim-esq"), dir: html("div", "manequim-coluna manequim-dir") };
    ESPACOS.forEach((espaco) => {
      const entrada = porSlot[espaco.slot];
      const botao = html("button", "manequim-espaco");
      botao.type = "button";
      botao.dataset.slot = espaco.slot;
      botao.dataset.raridade = entrada ? entrada.raridade : "";
      botao.dataset.vazio = entrada ? "false" : "true";
      botao.setAttribute("aria-pressed", espaco.slot === selecionado ? "true" : "false");
      botao.setAttribute("aria-label", espaco.nome + ": " + (entrada ? entrada.nome : "vazio"));
      // ︎: força o símbolo como texto (sem virar emoji colorido em alguns aparelhos).
      // ︎ força o símbolo como texto (sem virar emoji colorido em alguns aparelhos).
      botao.append(html("span", "manequim-sigla", espaco.sigla + "︎"), html("span", "manequim-rotulo", espaco.nome));
      const dica = html("span", "manequim-dica");
      dica.setAttribute("role", "tooltip");
      dica.append(html("strong", null, entrada ? entrada.nome : espaco.nome + " vazio"));
      (entrada ? descricaoItem(entrada).slice(0, 3) : ["Nada equipado aqui."]).forEach((l) => dica.append(html("span", null, l)));
      botao.append(dica);
      botao.addEventListener("click", () => {
        host.dataset.selecionado = host.dataset.selecionado === espaco.slot ? "" : espaco.slot;
        renderizar(host, dados);
        const foco = host.querySelector('.manequim-espaco[data-slot="' + espaco.slot + '"]');
        if (foco) foco.focus();
      });
      colunas[espaco.lado].append(botao);
    });

    const palco = html("div", "manequim-palco");
    palco.append(colunas.esq, svg, colunas.dir);

    const detalhe = html("div", "manequim-detalhe-painel");
    detalhe.setAttribute("aria-live", "polite");
    if (selecionado) {
      const espaco = ESPACOS.find((e) => e.slot === selecionado);
      const entrada = porSlot[selecionado];
      if (entrada) {
        detalhe.append(cartaoItem(entrada, espaco));
        if (!dados.bloqueado) {
          const tirar = html("button", "manequim-acao", "Desequipar");
          tirar.type = "button";
          tirar.addEventListener("click", () => dados.aoDesequipar(entrada));
          detalhe.append(tirar);
        }
      } else {
        detalhe.append(html("p", "manequim-cartao-espaco", espaco.nome + " vazio"));
      }
      // Só o que o motor aceita neste espaço (paraEquipar já vem filtrado por slot e requisitos).
      const opcoes = (dados.paraEquipar || []).filter((o) => o.slot === selecionado);
      if (!dados.bloqueado && !entrada && opcoes.length) {
        const lista = html("ul", "manequim-opcoes");
        opcoes.forEach((opcao) => {
          const li = html("li");
          const botao = html("button", "manequim-acao", "Equipar " + opcao.nome);
          botao.type = "button";
          if (opcao.permitido === false) {
            botao.disabled = true;
            li.append(botao, html("span", "manequim-motivo", opcao.motivo));
          } else {
            if (opcao.caAtual != null && opcao.caCom != null && opcao.caAtual !== opcao.caCom) {
              li.append(html("span", "manequim-motivo", "CA " + opcao.caAtual + " → " + opcao.caCom));
            }
            botao.addEventListener("click", () => dados.aoEquipar(opcao));
            li.prepend(botao);
          }
          lista.append(li);
        });
        detalhe.append(lista);
      } else if (!entrada && !opcoes.length) {
        detalhe.append(html("p", "muted", "Nada na mochila serve neste espaço."));
      }
    }

    const titulo = dados.titulo ? html("p", "manequim-titulo", dados.titulo) : null;
    host.replaceChildren(...[titulo, palco, detalhe].filter(Boolean));
  }

  window.rpgManequim = { renderizar, ESPACOS };
})();
