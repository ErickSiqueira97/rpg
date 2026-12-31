// Mapa do mundo: um renderizador só para o mapa da saga e o da missão (docs/mapas/MAPA-SCHEMA.md).
// Só desenha o que o servidor mandou (estado, lugar, objetivos); o clique dispara a "acao" do nó.
// API: window.rpgMapa = { montar({alvo, dados, onNoSelecionado, onAcao, reduzirMovimento, somenteLeitura}), atualizar(alvo, dados), destruir(alvo) }
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const instancias = new WeakMap();
  const ROTULO_ESTADO = { concluido: "Concluído", pulado: "Pulado", disponivel: "Disponível", atual: "Você está aqui", pendente: "Pendente", bloqueado: "Bloqueado", em_breve: "Em breve" };
  const ROTULO_OBJ = { pendente: "Pendente", em_andamento: "Em andamento", concluido: "Concluído", bloqueado: "Bloqueado" };

  function s(tag, attrs, filhos) {
    const n = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, String(v)));
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }
  function h(tag, classe, texto) {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }

  // Sob a névoa (saga e missão): o servidor manda o ícone "nevoa" no ponto ainda não explorado.
  const sobNevoa = (no) => no.icone === "nevoa";
  // O véu da missão: papel por cima do desenho, com uma clareira em cada ponto revelado (menor no próximo objetivo).
  // Fica abaixo dos caminhos, marcos e rótulos, do tamanho da carta: não cobre o rumo nem mexe no enquadramento.
  let seqVeu = 0;
  function veu({ nevoa, nos, coord }) {
    if (!nevoa) return [];
    const id = "mp-veu-" + (++seqVeu), tudo = { x: 0, y: 0, width: coord.largura, height: coord.altura };
    const parada = (offset, opacidade) => s("stop", { offset, "stop-color": "#000", "stop-opacity": opacidade });
    const abertos = nos.filter((n) => ["local", "objetivo"].includes(n.tipo) && !sobNevoa(n));
    return [
      s("radialGradient", { id: id + "-g" }, [parada(0.45, 1), parada(1, 0)]),
      s("mask", { id, maskUnits: "userSpaceOnUse", ...tudo }, [s("rect", { ...tudo, fill: "#fff" }),
        ...abertos.map((n) => s("circle", { cx: n.x, cy: n.y, r: nevoa.raio * (n.visitado || n.estado !== "disponivel" ? 1 : 0.7), fill: `url(#${id}-g)` })),
        // Revelação do mapa (app/mapas.py::revelacao_ativa): a névoa se abre onde a figura apareceu na arte nova.
        ...(nevoa.clareiras || []).map((c) => s("circle", { cx: c.x, cy: c.y, r: c.raio, fill: `url(#${id}-g)` }))]),
      s("rect", { ...tudo, class: "mp-veu", mask: `url(#${id})` }),
      ...nos.filter(sobNevoa).map((n) => s("path", { class: "mp-bruma", transform: `translate(${n.x} ${n.y})`,
        d: "M-62 -30q16 -12 32 0t32 0t32 0M-76 2q16 -12 32 0M34 2q16 -12 32 0M-40 34q16 -12 32 0t32 0t32 0" })),
    ];
  }

  // Forma por estado (forma + padrão + texto, nunca só cor).
  function marca(no) {
    const g = s("g", { class: "mp-marca" });
    const r = no.tipo === "ato" ? 15 : no.tipo === "objetivo" ? 12 : 9; // o anel de escolha (mp-escolha) repete este raio + 6
    // Marcador escolhido na Loja (cosmético) para o "Você está aqui".
    const marcador = no.tipo === "jogador" && typeof visualDaMesa === "function" ? (visualDaMesa() || {}).marcador : "";
    const desenho = marcador && window.rpgCosmeticos ? window.rpgCosmeticos.marcadorD(marcador) : "";
    if (no.tipo === "jogador") {
      // "Você está aqui": anel dourado centrado exatamente sobre o ponto do local atual; o marco do
      // ponto continua visível no meio. O marcador da Loja (cosmético) vira um selo no alto do anel.
      g.append(s("circle", { r: 21, class: "mp-aqui" }), s("circle", { r: 21, class: "mp-aqui-traco" }));
      if (desenho) g.append(s("path", { d: desenho, class: "mp-marcador", transform: "translate(0 -21) scale(0.6)" }));
      return g;
    }
    if (no.estado === "atual") g.append(s("circle", { r: r + 9, class: "mp-aqui" })); // ato da aventura aberta do herói
    switch (sobNevoa(no) ? "bloqueado" : no.estado) {
      case "concluido":
        g.append(s("circle", { r, class: "mp-anel" }), s("path", { d: `M${-r * 0.45} 0 L${-r * 0.1} ${r * 0.38} L${r * 0.5} ${-r * 0.4}`, class: "mp-selo" }));
        break;
      case "disponivel":
        g.append(s("circle", { r, class: "mp-cheio" }));
        break;
      case "atual":
        g.append(s("circle", { r: r + 5, class: "mp-anel-externo" }), s("circle", { r, class: "mp-cheio" }));
        break;
      case "bloqueado":
        g.append(s("path", { d: `M0 ${-r} L${r} 0 L0 ${r} L${-r} 0 Z`, class: "mp-losango" }));
        break;
      case "em_breve":
        g.append(s("circle", { r: r * 0.5, class: "mp-ponto" }), s("text", { y: r + 12, class: "mp-reticencias", "text-anchor": "middle" }, [document.createTextNode("…")]));
        break;
      default:
        g.append(s("circle", { r, class: "mp-vazado" }));
    }
    return g;
  }

  // Rótulo na carta: no máximo duas linhas de ~18 letras; o que passar vira "…".
  // O nome completo fica no <title> (passar o mouse) e no painel ao tocar no ponto.
  const LETRAS_POR_LINHA = 18;
  function linhasDoRotulo(texto) {
    const palavras = String(texto || "").split(/\s+/).filter(Boolean);
    const linhas = [""];
    palavras.forEach((p) => {
      const atual = linhas[linhas.length - 1];
      if (!atual) linhas[linhas.length - 1] = p;
      else if ((atual + " " + p).length <= LETRAS_POR_LINHA) linhas[linhas.length - 1] = atual + " " + p;
      else linhas.push(p);
    });
    if (linhas.length > 2) {
      const segunda = linhas.slice(1).join(" ");
      linhas.length = 1;
      linhas.push(segunda.slice(0, LETRAS_POR_LINHA - 1).replace(/\s+\S*$/, "") + "…");
    }
    return linhas.map((l) => (l.length > LETRAS_POR_LINHA + 2 ? l.slice(0, LETRAS_POR_LINHA) + "…" : l));
  }
  function rotuloDoNo(no, W, H) {
    const texto = no.tipo === "ato" ? no.titulo.split(":")[0] : no.titulo;
    // Perto da borda o texto cresce para dentro da carta, para não ser cortado.
    const ancora = no.x < W * 0.22 ? "start" : no.x > W * 0.78 ? "end" : "middle";
    const dx = ancora === "start" ? -14 : ancora === "end" ? 14 : 0;
    const r = no.tipo === "ato" ? 15 : 12;
    const linhas = linhasDoRotulo(texto);
    // Perto da borda de baixo o nome vai para cima do ponto (senão a última linha é cortada).
    const acima = no.y > H * 0.74;
    const y = acima ? -(r + 12) : r + 24;
    const t = s("text", { x: dx, y, class: "mp-rotulo", "text-anchor": ancora });
    linhas.forEach((linha, i) => {
      const dy = i ? "1.05em" : acima ? -(linhas.length - 1) * 1.05 + "em" : 0;
      // Bug 13 (15/12): espaço no fim de cada linha, para quem lê o texto (leitor de tela, copiar) não ver
      // "Passar peloGuardião" quando o rótulo quebra em duas linhas.
      t.append(s("tspan", { x: dx, dy }, [document.createTextNode(i < linhas.length - 1 ? linha + " " : linha)]));
    });
    return t;
  }

  // Rótulos: cada um fica INTEIRO dentro da área do mapa, na vista atual (Ajuste 2, 20/12: com zoom ou deslize o nome
  // saía pela borda e era cortado). Em ordem de importância, cada rótulo tenta o seu lado (abaixo ou acima do ponto) e o
  // lado espelhado; em cada um desliza na horizontal para dentro da borda. Fica no primeiro lado que caiba sem sair do
  // mapa, sem encostar noutro rótulo e sem ficar sob os botões de zoom; se nenhum servir, ou se o próprio ponto está
  // fora da vista, some (o nome continua no título do ponto e no painel).
  const FOLGA_BORDA = 6; // px: a plaqueta passa 5 px do texto
  function evitarSobreposicao(inst) {
    // A legenda "terra incógnita" da bruma (cartão 196) entra na mesma régua com o menor peso: nunca tira o lugar de
    // um nome de verdade nem fica sob os botões; se não couber, some.
    const rotulos = [...inst.svg.querySelectorAll(".mp-no .mp-rotulo, .mp-no .mp-letreiro")];
    rotulos.forEach((r) => { r.removeAttribute("data-oculto"); r.removeAttribute("data-acima"); r.setAttribute("transform", ""); });
    const peso = (r) => {
      const g = r.closest(".mp-no");
      return r.matches(".mp-letreiro") ? -1 : (g.getAttribute("aria-pressed") === "true" ? 4 : 0) + (g.dataset.estado === "atual" || g.dataset.aqui === "true" ? 3 : 0)
        + (g.dataset.estado === "disponivel" ? 2 : 0) + (g.dataset.importante === "true" ? 1 : 0);
    };
    const visiveis = rotulos.filter((r) => r.getBoundingClientRect().width > 0).sort((a, b) => peso(b) - peso(a));
    const area = inst.svg.getBoundingClientRect();
    const v = inst.vista;
    // Sem área medida (diálogo ainda fechado), só a colisão entre rótulos.
    const medida = area.width > 0 && area.height > 0 && v;
    const lim = medida && { left: area.left + FOLGA_BORDA, right: area.right - FOLGA_BORDA, top: area.top + FOLGA_BORDA, bottom: area.bottom - FOLGA_BORDA };
    // px da tela → unidades do grupo do ponto (que tem o scale de escalarNos).
    const pxParaLocal = medida ? (v.w / area.width) / (inst.fator || 1) : 1;
    const colocadas = [];
    const zoomUi = inst.zoomUi && inst.zoomUi.getBoundingClientRect();
    if (zoomUi && zoomUi.width > 0) colocadas.push({ left: zoomUi.left - 4, right: zoomUi.right + 4, top: zoomUi.top - 4, bottom: zoomUi.bottom + 4 });
    const bate = (a) => colocadas.some((b) => !(a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom));
    // "fora" mede o texto em si (a folga da plaqueta já está em lim); a caixa de colisão tem 2 px a mais.
    const fora = (c) => lim && (c.left + 2 < lim.left - 0.5 || c.right - 2 > lim.right + 0.5 || c.top + 1 < lim.top - 0.5 || c.bottom - 1 > lim.bottom + 0.5);
    const caixa = (r) => { const c = r.getBoundingClientRect(); return { left: c.left - 2, right: c.right + 2, top: c.top - 1, bottom: c.bottom + 1 }; };
    // Põe o rótulo no lado pedido (dy local) e o empurra para dentro na horizontal; devolve a caixa final.
    const colocar = (r, dy) => {
      r.setAttribute("transform", dy ? `translate(0 ${dy.toFixed(1)})` : "");
      if (!lim) return caixa(r);
      const c = r.getBoundingClientRect();
      const dxPx = c.width > lim.right - lim.left ? 0 : c.left < lim.left ? lim.left - c.left : c.right > lim.right ? lim.right - c.right : 0;
      if (dxPx) r.setAttribute("transform", `translate(${(dxPx * pxParaLocal).toFixed(1)} ${(dy || 0).toFixed(1)})`);
      return caixa(r);
    };
    visiveis.forEach((r) => {
      if (medida) {
        const g = r.closest(".mp-no");
        const px = area.left + ((Number(g.dataset.x) - v.x) / v.w) * area.width, py = area.top + ((Number(g.dataset.y) - v.y) / v.h) * area.height;
        if (px < area.left || px > area.right || py < area.top || py > area.bottom) { r.dataset.oculto = "true"; return; }
      }
      // O outro lado espelha a caixa do texto em relação ao centro do ponto (mesma distância do marco).
      let espelho = 0;
      try { const b = r.getBBox(); espelho = -(2 * b.y + b.height); } catch (e) { espelho = 0; }
      for (const dy of espelho ? [0, espelho] : [0]) {
        const c = colocar(r, dy);
        if (!fora(c) && !bate(c)) {
          if (dy) r.dataset.acima = "true";
          colocadas.push(c);
          return;
        }
      }
      r.setAttribute("transform", "");
      r.dataset.oculto = "true";
    });
    ajustarPlaquetas(inst);
  }

  // A plaqueta acompanha o rótulo: mesmo tamanho (com folga), mesmo deslocamento e some junto.
  function ajustarPlaquetas(inst) {
    inst.svg.querySelectorAll(".mp-no .mp-plaqueta").forEach((rect) => {
      const rot = rect.nextElementSibling;
      const oculto = !rot || getComputedStyle(rot).display === "none";
      rect.style.display = oculto ? "none" : "";
      if (oculto) return;
      let b;
      try { b = rot.getBBox(); } catch (e) { b = null; }
      if (!b || !b.width) { rect.style.display = "none"; return; }
      rect.setAttribute("x", (b.x - 5).toFixed(1));
      rect.setAttribute("y", (b.y - 2).toFixed(1));
      rect.setAttribute("width", (b.width + 10).toFixed(1));
      rect.setAttribute("height", (b.height + 4).toFixed(1));
      rect.setAttribute("transform", rot.getAttribute("transform") || "");
    });
  }

  function rotuloAria(no) {
    const partes = [no.titulo, no.subtitulo, no.rotuloEstado || ROTULO_ESTADO[no.estado] || no.estado];
    if (no.progresso) partes.push(no.progresso.atual + "/" + no.progresso.total + " objetivos"); // o mesmo texto do contador visível
    if (no.perigo) partes.push("zona de perigo: a ameaça está perto"); // cena de fuga
    return partes.filter(Boolean).join(", ");
  }

  function desenhar(inst) {
    const { dados, svg } = inst;
    const camadas = {};
    ["fundo", "regiao", "aresta", "no", "objetivo", "contador", "jogador", "overlay"].forEach((nome) => { camadas[nome] = s("g", { class: "mp-camada-" + nome }); });
    // Papel sempre por baixo: é o que aparece enquanto a carta do mapa (SVG grande) carrega.
    camadas.fundo.append(s("rect", { x: 0, y: 0, width: dados.coord.largura, height: dados.coord.altura, class: "mp-papel" }));
    if (dados.fundo) {
      const fundo = s("image", { x: 0, y: 0, width: dados.coord.largura, height: dados.coord.altura, preserveAspectRatio: "xMidYMid slice" });
      if (window.rpgArte && window.rpgArte.adiarImagem) window.rpgArte.adiarImagem(fundo, dados.fundo);
      else fundo.setAttribute("href", dados.fundo);
      camadas.fundo.append(fundo);
    }
    // Letreiros da carta (título, mar, escala): parte da gravura, na fonte da página; decorativos para leitor de tela.
    (dados.letreiros || []).forEach((l) => {
      const at = { x: l.x, y: l.y, class: "mp-letreiro", "data-estilo": l.estilo || "terra", "text-anchor": "middle", "aria-hidden": "true" };
      if (l.rot) at.transform = `rotate(${l.rot} ${l.x} ${l.y})`;
      camadas.fundo.append(s("text", at, [document.createTextNode(l.texto)]));
    });
    camadas.regiao.append(...veu(dados));
    const porId = Object.fromEntries(dados.nos.map((n) => [n.id, n]));
    // O ponto onde o herói está (o "Você está aqui" da missão fica centrado sobre ele).
    const jogador = dados.nos.find((n) => n.tipo === "jogador");
    const sob = jogador && dados.nos.find((n) => n.tipo !== "jogador" && n.x === jogador.x && n.y === jogador.y);
    const aquiId = sob ? sob.id : null;
    dados.arestas.forEach((a) => {
      const de = porId[a.de], para = porId[a.para];
      if (!de || !para) return;
      // Com véu (missão e a prévia dela), o caminho fechado até um ponto sob a névoa não se desenha: o traçado da rota
      // futura entregaria o mapa inexplorado. Sem véu (saga, mapa-múndi), fechada/rumor/pista seguem como informação.
      if (dados.nevoa && a.estado === "fechada" && (sobNevoa(de) || sobNevoa(para))) return;
      camadas.aresta.append(s("line", { x1: de.x, y1: de.y, x2: para.x, y2: para.y, class: "mp-aresta", "data-estado": a.estado, "data-tipo": a.tipo }));
    });
    dados.nos.forEach((no) => {
      if (no.tipo === "jogador") {
        // Só desenho: o clique e o foco ficam com o ponto de baixo, que diz "você está aqui" no nome acessível.
        camadas.jogador.append(s("g", { class: "mp-no mp-no-jogador", "data-x": no.x, "data-y": no.y, transform: `translate(${no.x} ${no.y})`,
          "data-estado": no.estado, "data-tipo": "jogador", "data-id": no.id, "aria-hidden": "true" }, [marca(no)]));
        return;
      }
      const aqui = aquiId === no.id;
      // Fase 2, item 29: o mapa reage ao que o motor confirmou desde o último desenho (marco cumprido, chegada).
      const antes = inst.estadosAntes && inst.estadosAntes[no.id];
      const recem = !antes ? "" : (no.estado === "concluido" && antes.estado !== "concluido") ? "concluido"
        : (aqui && !antes.aqui) ? "aqui" : "";
      const g = s("g", {
        class: "mp-no", "data-x": no.x, "data-y": no.y, transform: `translate(${no.x} ${no.y})`, "data-estado": no.estado, "data-tipo": no.tipo, "data-id": no.id,
        "data-importante": ["disponivel", "atual"].includes(no.estado) || aqui || (no.tipo === "local" && no.estado !== "bloqueado") ? "true" : "false",
        "data-visitado": no.visitado ? "true" : "false", "data-aqui": aqui ? "true" : "false", "data-recem": recem, "data-perigo": no.perigo ? "true" : "false",
        role: "button", tabindex: inst.somenteLeitura ? -1 : 0, "aria-label": rotuloAria(no) + (aqui ? ", você está aqui" : ""), "aria-pressed": inst.sel === no.id ? "true" : "false",
      });
      // Cartão 196: a área de toque (mp-alvo, 37) segue grande e invisível; quem marca a escolha é um anel justo ao
      // marco (mp-escolha: o raio de marca() + 6; mude os dois juntos), em vez do círculo dourado de ~15% da largura.
      g.append(s("title", {}, [document.createTextNode(no.titulo)]), s("circle", { r: 37, class: "mp-alvo" }),
        s("circle", { r: (no.tipo === "ato" ? 15 : no.tipo === "objetivo" ? 12 : 9) + 6, class: "mp-escolha" }), marca(no));
      if (sobNevoa(no)) {
        // Terra incógnita numerada: cada ponto sob a névoa é distinto (o número está no nome acessível).
        const n = (String(no.titulo).match(/(\d+)\s*$/) || [])[1];
        if (n) g.append(s("text", { y: 4, class: "mp-num", "text-anchor": "middle", "aria-hidden": "true" }, [document.createTextNode(n)]));
      }
      if (no.visitado && no.estado !== "concluido") {
        // Visitado: um pequeno selo de check ao lado do marco (o concluído já tem o seu).
        g.append(s("g", { class: "mp-visitado", transform: "translate(13 -13)", "aria-hidden": "true" },
          [s("circle", { r: 6.5 }), s("path", { d: "M-3 0 L-1 2.6 L3.2 -2.4" })]));
      }
      if (no.npcs && no.npcs.length) {
        // Quem está ali: um ícone pequeno por NPC (até 3); o nome aparece ao passar o mouse e no cartão ao tocar.
        no.npcs.slice(0, 3).forEach((npc, i) => {
          g.append(s("g", { class: "mp-npc", transform: `translate(${-16 - i * 11} -15)` },
            [s("title", {}, [document.createTextNode(npc.nome)]), s("circle", { cy: -3, r: 3.2 }), s("path", { d: "M-5 6 Q-5 0 0 0 Q5 0 5 6 Z" })]));
        });
      }
      if (no.tipo !== "local" && no.progresso && no.progresso.total) {
        // Fora do botão: o texto visível dentro do nó é só o rótulo, e o nome acessível o contém (o "0/4" vai no aria-label).
        // Cumprido: o ✓ ocupa o nó, então o "1/1" vira um selo no alto, à direita (antes um cobria o outro).
        const feito = no.estado === "concluido";
        const texto = s("text", { x: feito ? 25 : 0, y: feito ? -9 : 4, class: "mp-contador", "text-anchor": "middle" }, [document.createTextNode(no.progresso.atual + "/" + no.progresso.total)]);
        camadas.contador.append(s("g", { class: "mp-contador-g", "data-x": no.x, "data-y": no.y, "data-estado": no.estado, transform: `translate(${no.x} ${no.y})`, "aria-hidden": "true" },
          feito ? [s("rect", { x: 12, y: -22, width: 26, height: 17, rx: 8.5, class: "mp-contador-selo" }), texto] : [texto]));
      }
      const rot = rotuloDoNo(no, dados.coord.largura, dados.coord.altura);
      // Lugar sob a névoa não escreve o nome na carta: o marco tracejado e o número o distinguem (o nome acessível é "Terra incógnita N").
      // Plaqueta de pergaminho atrás do nome, para ele não se perder na gravura (tamanho em ajustarPlaquetas).
      // O objetivo sob a névoa (missão) segue a mesma regra. Cartão 196: no lugar do nome, a bruma ganha a legenda de
      // carta antiga ("terra incógnita"), em itálico sob o losango; não é o nome do lugar (esse a névoa guarda).
      if (sobNevoa(no)) g.append(s("text", { y: 30, class: "mp-letreiro", "data-estilo": "subtitulo", "text-anchor": "middle", "aria-hidden": "true" }, [document.createTextNode("terra incógnita")]));
      else if (!(no.tipo === "local" && no.estado === "bloqueado")) g.append(s("rect", { class: "mp-plaqueta", rx: 4, "aria-hidden": "true" }), rot);
      if (!inst.somenteLeitura) {
        const escolher = () => selecionar(inst, no.id);
        g.addEventListener("click", escolher);
        g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolher(); } });
      }
      (no.tipo === "objetivo" ? camadas.objetivo : camadas.no).append(g);
    });
    svg.replaceChildren(...Object.values(camadas));
    if (window.rpgAnimar) rpgAnimar.descobrir(svg, dados, inst.antes); // Onda 4: a clareira abre e o ponto novo acende
  }

  // Cartão do ponto: nome, lugar, estado, progresso, o que falta, quem e o que está ali, e o botão da aventura.
  const MAX_OBJETIVOS = 4;
  function painel(inst) {
    const no = inst.dados.nos.find((n) => n.id === inst.sel);
    const p = inst.painel;
    p.replaceChildren();
    p.dataset.vazio = no ? "false" : "true";
    inst.alvo.dataset.selecionado = no ? "true" : "false";
    if (!no) {
      // Com véu, a névoa se explica aqui, à vista (cartão 167): antes só tocando num losango coberto.
      const nevoa = inst.dados.nevoa ? "O que você ainda não explorou fica sob a névoa e se abre conforme você avança. " : "";
      p.append(h("p", "mp-dica", nevoa + "Toque num ponto do mapa para ver onde fica e o que falta fazer."));
      return;
    }
    // Sem X próprio (Erick, 21/12): o único X é o de fechar o mapa na tela cheia. O painel fecha
    // tocando noutro ponto, tocando no fundo do mapa ou com Esc (que fecha o painel antes do mapa).
    p.append(h("h3", "mp-titulo", no.titulo));
    if (no.subtitulo && no.subtitulo !== no.titulo) p.append(h("p", "mp-lugar", no.subtitulo));
    const estado = h("p", "mp-estado");
    estado.dataset.estado = no.estado;
    estado.append(h("span", "mp-estado-selo", no.rotuloEstado || ROTULO_ESTADO[no.estado] || no.estado));
    if (no.progresso && no.progresso.total) estado.append(h("span", "mp-progresso", " · " + no.progresso.atual + "/" + no.progresso.total + " objetivos"));
    p.append(estado);
    const notas = [];
    const jogador = inst.dados.nos.find((n) => n.tipo === "jogador");
    if (jogador && jogador.x === no.x && jogador.y === no.y) notas.push("Você está aqui.");
    else if (no.estado === "atual" && no.tipo === "ato") notas.push("Você está aqui: a sua aventura está neste ato.");
    if (no.visitado) notas.push("Já visitado.");
    if (sobNevoa(no) && inst.dados.tipo === "missao") notas.push("A névoa abre conforme você explora.");
    if (notas.length) p.append(h("p", "mp-nota", notas.join(" ")));
    if (no.requisito) p.append(h("p", "mp-requisito", no.requisito + "."));
    if (no.objetivos && no.objetivos.length) {
      // Missão: cada objetivo com o seu 0/1 ou 1/1. Saga: só o que falta, numa lista curta.
      const missao = inst.dados.tipo === "missao";
      const faltam = missao ? no.objetivos : no.objetivos.filter((o) => o.estado !== "concluido");
      if (faltam.length) {
        p.append(h("p", "mp-subtitulo", missao ? "Objetivos" : "Falta fazer"));
        const ul = h("ul", "mp-objetivos");
        faltam.slice(0, MAX_OBJETIVOS).forEach((o) => {
          const li = h("li", null, o.titulo);
          li.dataset.estado = o.estado;
          li.append(h("span", "mp-obj-estado", missao ? " · " + (o.estado === "concluido" ? "1/1" : "0/1") : " · " + (ROTULO_OBJ[o.estado] || o.estado)));
          ul.append(li);
        });
        if (faltam.length > MAX_OBJETIVOS) ul.append(h("li", "mp-mais", "e mais " + (faltam.length - MAX_OBJETIVOS)));
        p.append(ul);
        faltam.filter((o) => o.dica).forEach((o) => p.append(h("p", "mp-nota", o.dica))); // o que falta (app/desfecho.py)
      } else {
        p.append(h("p", "mp-nota", "Todos os objetivos daqui foram cumpridos."));
      }
    }
    if (no.npcs && no.npcs.length) {
      p.append(h("p", "mp-subtitulo", "Quem está aqui"));
      const ul = h("ul", "mp-gente");
      no.npcs.forEach((npc) => ul.append(h("li", null, npc.nome + (npc.papel ? " (" + npc.papel + ")" : ""))));
      p.append(ul);
    }
    if (no.itens && no.itens.length) {
      p.append(h("p", "mp-subtitulo", "Itens neste lugar"));
      const ul = h("ul", "mp-gente");
      no.itens.forEach((item) => ul.append(h("li", null, item)));
      p.append(ul);
    }
    const b = botaoDaAcao(inst, no, "botao-contorno mp-ir");
    if (b) p.append(b);
  }

  // O botão de viagem de um ponto, igual no card e na tela cheia.
  // irPara: ponto da missão já visitado; o clique manda a ação de voltar para lá (o motor troca a cena).
  // seguir: o próximo objetivo; o clique manda "Sigo para ..." (o narrador conta a chegada).
  const ROTULO_ACAO = { irPara: "Ir para cá", seguir: "Seguir para cá", abrirAto: "Ir para a aventura", abrirMissao: "Ir para a aventura" };
  function botaoDaAcao(inst, no, classe) {
    if (!no.acao || !ROTULO_ACAO[no.acao.tipo] || !inst.onAcao) return null;
    const b = h("button", classe, ROTULO_ACAO[no.acao.tipo]);
    b.type = "button";
    b.dataset.acao = no.acao.tipo;
    b.setAttribute("aria-label", ROTULO_ACAO[no.acao.tipo] + ": " + no.titulo);
    b.addEventListener("click", () => inst.onAcao(no.acao, no));
    return b;
  }

  function selecionar(inst, id) {
    inst.sel = inst.sel === id ? null : id;
    inst.svg.querySelectorAll(".mp-no[role]").forEach((g) => g.setAttribute("aria-pressed", g.dataset.id === inst.sel ? "true" : "false"));
    evitarSobreposicao(inst); // o ponto escolhido mostra o nome mesmo que outro tenha de sair
    painel(inst);
    const no = inst.dados.nos.find((n) => n.id === inst.sel);
    if (no && inst.onNoSelecionado) inst.onNoSelecionado(no);
  }

  // Fechar o painel sem fechar o mapa: toque no fundo, Esc e a troca de ponto passam por aqui.
  function desselecionar(inst) {
    if (!inst.sel) return;
    inst.sel = null;
    inst.svg.querySelectorAll(".mp-no[role]").forEach((g) => g.setAttribute("aria-pressed", "false"));
    evitarSobreposicao(inst);
    painel(inst);
  }

  // ------------------------------------------------------------------ pan e zoom (viewBox)
  function aplicarVista(inst) {
    const v = inst.vista;
    inst.svg.setAttribute("viewBox", `${v.x} ${v.y} ${v.w} ${v.h}`);
    inst.alvo.dataset.zoom = v.w < (inst.larguraBase || inst.dados.coord.largura) * 0.75 ? "perto" : "longe";
    escalarNos(inst);
  }
  // Marco e rótulo do mesmo tamanho na tela em qualquer largura e zoom (rótulo ≥ 13 px, toque ≥ 44 px).
  const ESCALA_NO = 0.65;
  function escalarNos(inst) {
    const largura = inst.svg.clientWidth || inst.svg.getBoundingClientRect().width;
    if (!largura) return;
    const f = Math.min(8, Math.max(0.35, (inst.vista.w / largura) * ESCALA_NO));
    inst.fator = f;
    inst.alvo.dataset.largo = largura >= 600 ? "true" : "false"; // tela larga: todos os rótulos cabem
    inst.svg.querySelectorAll(".mp-no[data-id], .mp-contador-g").forEach((g) => g.setAttribute("transform", `translate(${g.dataset.x} ${g.dataset.y}) scale(${f.toFixed(3)})`));
    evitarSobreposicao(inst);
  }
  // Proporção da área de desenho (altura/largura), medida. A área tem a proporção da própria carta (montar põe o
  // aspect-ratio dela no svg, também em tela cheia), então a vista inteira é a carta exata, sem faixa.
  function proporcaoTela(inst) {
    const W = inst.dados.coord.largura, H = inst.dados.coord.altura;
    return inst.svg.clientWidth && inst.svg.clientHeight ? inst.svg.clientHeight / inst.svg.clientWidth : H / W;
  }
  // Enquadrar (fit to view): a carta INTEIRA cabe na área, centrada, sem zoom além do necessário. Se a área
  // fugir da proporção da carta (arredondamento), a sobra é mínima e nunca um corte.
  function vistaInteira(inst) {
    const W = inst.dados.coord.largura, H = inst.dados.coord.altura;
    const r = proporcaoTela(inst);
    let w = W, hh = W * r;
    if (hh < H) { hh = H; w = H / r; }
    return { x: (W - w) / 2, y: (H - hh) / 2, w, h: hh };
  }
  // Mantém a carta à vista: com a vista menor que a carta, não passa da borda; maior, fica centrada.
  function limitar(inst, v) {
    const W = inst.dados.coord.largura, H = inst.dados.coord.altura;
    const faixa = (pos, tam, total) => (tam <= total ? Math.min(Math.max(pos, 0), total - tam) : (total - tam) / 2);
    return { x: faixa(v.x, v.w, W), y: faixa(v.y, v.h, H), w: v.w, h: v.h };
  }
  function focar(inst, id) {
    const no = inst.dados.nos.find((n) => n.id === id);
    if (!no) return;
    enquadrar(inst);
    zoom(inst, 0.7, no.x, no.y);
  }

  function enquadrar(inst) {
    inst.vista = vistaInteira(inst);
    inst.larguraBase = inst.vista.w;
    inst.enquadrado = true;
    aplicarVista(inst);
  }
  // (Ajuste 2, 20/12: saiu o preencherAltura da D3. Com a tela em pé ele cortava a carta na altura e mostrava só
  // 40–55% da largura: era o "zoom excessivo" ao abrir. Agora a área tem a proporção da carta e não há faixa a esconder.)
  function zoom(inst, fator, cx, cy) {
    const v = inst.vista, inteira = vistaInteira(inst);
    const proporcao = inteira.h / inteira.w, maxW = inteira.w;
    const w = Math.min(maxW, Math.max(maxW / 5, v.w * fator)), hh = w * proporcao;
    const px = cx == null ? v.x + v.w / 2 : cx, py = cy == null ? v.y + v.h / 2 : cy;
    inst.vista = limitar(inst, { x: px - (px - v.x) * (w / v.w), y: py - (py - v.y) * (hh / v.h), w, h: hh });
    inst.enquadrado = w >= maxW;
    aplicarVista(inst);
  }
  function mover(inst, fx, fy) {
    const v = inst.vista;
    inst.vista = limitar(inst, { ...v, x: v.x + v.w * fx, y: v.y + v.h * fy });
    aplicarVista(inst);
  }
  function pontoSvg(inst, evento) {
    const r = inst.svg.getBoundingClientRect();
    return { x: inst.vista.x + ((evento.clientX - r.left) / r.width) * inst.vista.w, y: inst.vista.y + ((evento.clientY - r.top) / r.height) * inst.vista.h };
  }
  // Teclado no mapa (com o foco na carta): setas movem, + e − dão zoom, 0 enquadra, Enter abre o
  // cartão do ponto mais perto do centro. Esc fecha a tela cheia (o diálogo cuida disso).
  function ligarTeclado(inst) {
    const aoTeclar = (e) => {
      if (e.target !== inst.svg || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "Escape") {
        // Na tela cheia o Esc é do diálogo (cancel), que fecha o painel antes de fechar o mapa.
        if (!inst.alvo.closest("dialog") && inst.sel) { e.preventDefault(); desselecionar(inst); }
        return;
      }
      const passo = 0.15;
      const acoes = {
        ArrowLeft: () => mover(inst, -passo, 0), ArrowRight: () => mover(inst, passo, 0),
        ArrowUp: () => mover(inst, 0, -passo), ArrowDown: () => mover(inst, 0, passo),
        "+": () => zoom(inst, 0.8), "=": () => zoom(inst, 0.8), "-": () => zoom(inst, 1.25), "−": () => zoom(inst, 1.25), _: () => zoom(inst, 1.25),
        0: () => enquadrar(inst),
        Enter: () => {
          const v = inst.vista, cx = v.x + v.w / 2, cy = v.y + v.h / 2;
          const nos = inst.dados.nos.filter((n) => n.tipo !== "jogador");
          const perto = nos.reduce((a, n) => (!a || Math.hypot(n.x - cx, n.y - cy) < Math.hypot(a.x - cx, a.y - cy) ? n : a), null);
          if (perto && inst.sel !== perto.id) selecionar(inst, perto.id);
        },
      };
      const fn = acoes[e.key];
      if (!fn) return;
      e.preventDefault();
      fn();
    };
    inst.svg.addEventListener("keydown", aoTeclar);
    inst.limpar.push(() => inst.svg.removeEventListener("keydown", aoTeclar));
  }
  function ligarGestos(inst) {
    const ponteiros = new Map();
    let base = null;
    const ao = (alvo, ev, fn, op) => { alvo.addEventListener(ev, fn, op); inst.limpar.push(() => alvo.removeEventListener(ev, fn, op)); };
    ao(inst.svg, "wheel", (e) => { e.preventDefault(); const p = pontoSvg(inst, e); zoom(inst, e.deltaY > 0 ? 1.15 : 0.87, p.x, p.y); }, { passive: false });
    ao(inst.svg, "pointerdown", (e) => {
      if (e.target.closest && e.target.closest(".mp-no")) return;
      inst.svg.setPointerCapture(e.pointerId);
      ponteiros.set(e.pointerId, { x: e.clientX, y: e.clientY });
      base = { vista: { ...inst.vista }, ponteiros: new Map(ponteiros), x0: e.clientX, y0: e.clientY, t0: performance.now() };
    });
    ao(inst.svg, "pointermove", (e) => {
      if (!ponteiros.has(e.pointerId) || !base) return;
      ponteiros.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const r = inst.svg.getBoundingClientRect();
      if (ponteiros.size === 1) {
        const ini = base.ponteiros.get(e.pointerId);
        if (!ini) return;
        const dx = ((e.clientX - ini.x) / r.width) * base.vista.w, dy = ((e.clientY - ini.y) / r.height) * base.vista.h;
        inst.vista = limitar(inst, { ...base.vista, x: base.vista.x - dx, y: base.vista.y - dy });
        aplicarVista(inst);
      } else if (ponteiros.size === 2) {
        const [a, b] = [...ponteiros.values()], [a0, b0] = [...base.ponteiros.values()];
        if (!a0 || !b0) return;
        const d = Math.hypot(a.x - b.x, a.y - b.y), d0 = Math.hypot(a0.x - b0.x, a0.y - b0.y) || 1;
        inst.vista = { ...base.vista };
        zoom(inst, d0 / d);
      }
    });
    const soltar = (e) => {
      // Toque seco no fundo (sem arrastar): fecha o painel do ponto — no celular é o "tocar fora da folha".
      if (ponteiros.size === 1 && base && base.x0 != null
        && Math.hypot(e.clientX - base.x0, e.clientY - base.y0) < 6 && performance.now() - base.t0 < 600) desselecionar(inst);
      ponteiros.delete(e.pointerId);
      base = ponteiros.size ? { vista: { ...inst.vista }, ponteiros: new Map(ponteiros) } : null;
    };
    ao(inst.svg, "pointerup", soltar);
    ao(inst.svg, "pointercancel", soltar);
  }

  let seqResumo = 0;
  function resumoDoMapa(dados) {
    const contar = (tipo) => dados.nos.filter((n) => n.tipo === tipo);
    if (dados.tipo === "saga") {
      const atos = contar("ato");
      const abertos = atos.filter((n) => ["disponivel", "atual", "concluido"].includes(n.estado)).length;
      return abertos + " de " + atos.length + " atos " + (abertos === 1 ? "disponível" : "disponíveis");
    }
    const objs = contar("objetivo");
    const feitos = objs.filter((n) => n.estado === "concluido").length; // Missão 31, D1: sem total, só os feitos
    return feitos + (feitos === 1 ? " objetivo concluído" : " objetivos concluídos");
  }

  function montar(op) {
    const alvo = op.alvo;
    if (!alvo || !op.dados) return null;
    destruir(alvo);
    const inst = {
      alvo, dados: op.dados, sel: null, limpar: [], onNoSelecionado: op.onNoSelecionado, onAcao: op.onAcao,
      somenteLeitura: Boolean(op.somenteLeitura), cobrir: Boolean(op.cobrir), onTelaCheia: op.onTelaCheia || null,
    };
    alvo.classList.add("mp");
    alvo.dataset.leitura = inst.somenteLeitura ? "true" : "false";
    alvo.dataset.movimento = op.reduzirMovimento ? "reduzido" : "normal";
    const quadro = h("div", "mp-quadro");
    inst.svg = s("svg", { class: "mp-svg", role: "group", "aria-label": "Mapa: " + op.dados.titulo + ", " + op.dados.lugar });
    // A área do mapa tem a proporção da carta (embutido, miniatura e tela cheia): abrir enquadrado = caber tudo, sem
    // faixa morta. --mp-razao (largura/altura) limita a largura em tela cheia pela altura disponível (mapa.css).
    const W = op.dados.coord.largura, H = op.dados.coord.altura;
    inst.svg.style.aspectRatio = W + " / " + H;
    alvo.style.setProperty("--mp-razao", (W / H).toFixed(4));
    // Descrição curta do estado geral (ex.: "1 de 6 atos disponível"), lida junto com o nome do mapa.
    const resumo = h("p", "mp-resumo", op.dados.resumo || resumoDoMapa(op.dados));
    resumo.id = "mp-resumo-" + (++seqResumo);
    inst.svg.setAttribute("aria-describedby", resumo.id);
    quadro.append(inst.svg, resumo);
    if (!inst.somenteLeitura) {
      // A carta recebe foco (anel dourado): setas, + e −, 0 e Enter (ligarTeclado).
      inst.svg.setAttribute("tabindex", "0");
      inst.svg.setAttribute("aria-keyshortcuts", "ArrowUp ArrowDown ArrowLeft ArrowRight + - 0 Enter");
      // Ajuste 2 (20/12): os controles ficam DENTRO do mapa, ancorados no canto de baixo à direita (antes, numa faixa
      // embaixo da carta, vazavam por cima do conteúdo de baixo em tela cheia). Os rótulos tratam os botões como
      // obstáculo (evitarSobreposicao), então nenhum nome fica escondido sob eles.
      const zoomUi = h("div", "mp-zoom");
      // Cartão 196: cada botão leva o traço do seu ícone (24×24): aproximar, afastar e os quatro cantos de enquadrar/tela cheia.
      const CANTOS = "M4.5 9.5v-5h5M19.5 9.5v-5h-5M4.5 14.5v5h5M19.5 14.5v5h-5";
      // Um caminho só pra tela cheia (Erick, 21/12): onde quem monta oferece a tela cheia (o mapa da missão),
      // o botão de expandir do cluster É a tela cheia — e o botão solto embaixo do mapa some no computador.
      // Sem a oferta (a própria tela cheia, o mapa-múndi), o mesmo lugar do cluster é o "Enquadrar" de sempre.
      // O 4º e o 5º campos: a classe e o texto (span) escrito quando o mapa é largo (no celular, só o ícone e o nome acessível).
      [["M12 5.5v13M5.5 12h13", "Aproximar", () => zoom(inst, 0.8)], ["M5.5 12h13", "Afastar", () => zoom(inst, 1.25)],
        inst.onTelaCheia ? [CANTOS, "Ver em tela cheia", () => inst.onTelaCheia(), "mp-expandir", h("span", "mp-zoom-texto", " Tela cheia")]
          : [CANTOS, "Enquadrar o mapa todo", () => enquadrar(inst), "mp-enquadrar", h("span", "mp-zoom-texto", " Enquadrar")]].forEach(([t, rot, fn, classe, texto]) => {
        // Cartão 196: ícone desenhado a traço (a linguagem da bússola), não o caractere da fonte num quadrado cinza.
        const b = h("button", "mp-zoom-botao");
        b.append(s("svg", { viewBox: "0 0 24 24", class: "mp-zoom-icone", "aria-hidden": "true" }, [s("path", { d: t })]));
        b.type = "button";
        b.setAttribute("aria-label", rot);
        if (classe) { b.classList.add(classe); b.append(texto); }
        b.addEventListener("click", fn);
        zoomUi.append(b);
      });
      quadro.append(zoomUi);
      inst.zoomUi = zoomUi;
    }
    const legenda = h("ul", "mp-legenda");
    (op.dados.leyenda || []).forEach((l) => {
      const li = h("li");
      li.dataset.estado = l.estado;
      li.append(h("span", "mp-legenda-marca"), document.createTextNode(l.rotulo));
      legenda.append(li);
    });
    inst.painel = h("section", "mp-painel");
    inst.painel.setAttribute("aria-live", "polite");
    const arranjo = h("div", "mp-arranjo");
    const esquerda = h("div", "mp-esquerda");
    esquerda.append(quadro, legenda);
    if (!inst.somenteLeitura) {
      arranjo.append(esquerda, inst.painel);
      alvo.replaceChildren(arranjo);
    } else {
      alvo.replaceChildren(esquerda);
    }
    instancias.set(alvo, inst);
    desenhar(inst);
    enquadrar(inst);
    if (window.ResizeObserver) {
      // Se a área mudar (girar o celular, abrir o painel), a carta enquadrada continua inteira; com zoom, a vista
      // continua dentro da carta e os rótulos são medidos de novo contra a borda.
      const obs = new ResizeObserver(() => {
        if (inst.enquadrado) enquadrar(inst);
        else { inst.vista = limitar(inst, inst.vista); aplicarVista(inst); }
      });
      obs.observe(inst.svg);
      inst.limpar.push(() => obs.disconnect());
    }
    if (!inst.somenteLeitura) {
      painel(inst);
      ligarGestos(inst);
      ligarTeclado(inst);
    }
    // Rótulos medidos de novo quando a fonte da carta termina de carregar (a plaqueta acompanha).
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (instancias.get(alvo) === inst) escalarNos(inst); });
    if (op.foco) focar(inst, op.foco);
    return inst;
  }

  // Redesenha com dados novos mantendo a vista e a seleção (sem recriar o quadro).
  function estados(dados) {
    const jogador = dados.nos.find((n) => n.tipo === "jogador");
    return Object.fromEntries(dados.nos.map((n) => [n.id, {
      estado: n.estado, aqui: Boolean(jogador && n.tipo !== "jogador" && n.x === jogador.x && n.y === jogador.y),
    }]));
  }

  function atualizar(alvo, dados) {
    const inst = instancias.get(alvo);
    if (!inst) return null;
    inst.estadosAntes = inst.dados ? estados(inst.dados) : null;
    inst.antes = inst.dados;
    inst.dados = dados;
    inst.svg.setAttribute("aria-label", "Mapa: " + dados.titulo + ", " + dados.lugar);
    if (inst.sel && !dados.nos.some((n) => n.id === inst.sel)) inst.sel = null;
    const resumo = inst.alvo.querySelector(".mp-resumo");
    if (resumo) resumo.textContent = dados.resumo || resumoDoMapa(dados);
    desenhar(inst);
    aplicarVista(inst);
    if (!inst.somenteLeitura) { painel(inst); }
    return inst;
  }

  function destruir(alvo) {
    const inst = alvo && instancias.get(alvo);
    if (!inst) return;
    inst.limpar.forEach((f) => f());
    instancias.delete(alvo);
    alvo.replaceChildren();
  }

  let telaCheia = null;
  let voltaPendente = null; // o history.back() de um fechamento, até o popstate dele chegar
  function abrir(op) {
    fecharTelaCheia(true);
    const dialogo = document.createElement("dialog");
    dialogo.className = "mp-tela-cheia gravura";
    // Abre animado (a mesma linguagem das outras aberturas) e já enquadrado desde o 1º quadro; parado com movimento
    // reduzido (mapa.css também respeita prefers-reduced-motion).
    dialogo.dataset.movimento = op.reduzirMovimento ? "reduzido" : "normal";
    dialogo.setAttribute("aria-label", "Mapa: " + op.dados.titulo);
    const topo = h("header", "mp-tela-topo");
    const textos = h("div");
    textos.append(h("p", "mp-tela-titulo", op.dados.titulo), h("p", "mp-tela-lugar", op.dados.lugar));
    const fechar = h("button", "mp-tela-fechar fechar-x", "×");
    fechar.type = "button";
    fechar.setAttribute("aria-label", "Fechar mapa");
    topo.append(textos, fechar);
    const corpo = h("div", "mp-tela-corpo");
    dialogo.append(topo, corpo);
    document.body.append(dialogo);
    dialogo.showModal();
    const inst = montar({ ...op, alvo: corpo, cobrir: true });
    // Os rótulos foram medidos com a carta ainda entrando (escala da animação): medidos de novo quando ela assenta.
    dialogo.addEventListener("animationend", () => { if (inst && instancias.get(corpo) === inst) escalarNos(inst); });
    // O voltar do celular fecha o mapa em vez de sair da página.
    const aoVoltar = () => fecharTelaCheia(false);
    const t = { dialogo, corpo, aoVoltar, aoFechar: op.aoFechar };
    telaCheia = t;
    const empilhar = () => {
      if (telaCheia !== t) return;
      history.pushState({ rpgMapa: true }, "");
      window.addEventListener("popstate", aoVoltar);
      t.empilhado = true;
    };
    // O voltar do fechamento anterior ainda não chegou: empilhar agora deixaria o popstate dele fechar este mapa.
    if (voltaPendente) voltaPendente.then(empilhar);
    else empilhar();
    fechar.addEventListener("click", () => fecharTelaCheia(true));
    dialogo.addEventListener("cancel", (e) => {
      e.preventDefault();
      // Esc com o painel do ponto aberto fecha o painel; o mapa só fecha no segundo Esc.
      if (inst && inst.sel) desselecionar(inst);
      else fecharTelaCheia(true);
    });
    fechar.focus();
    return inst;
  }
  function fecharTelaCheia(voltarHistorico) {
    if (!telaCheia) return;
    const t = telaCheia;
    telaCheia = null;
    window.removeEventListener("popstate", t.aoVoltar);
    destruir(t.corpo);
    if (t.dialogo.open) t.dialogo.close();
    t.dialogo.remove();
    if (voltarHistorico && t.empilhado && history.state && history.state.rpgMapa) {
      // shortcut: 1 s de teto caso o popstate nunca venha; uma abertura nunca fica presa esperando por ele.
      const volta = new Promise((pronto) => { window.addEventListener("popstate", pronto, { once: true }); setTimeout(pronto, 1000); })
        .then(() => { if (voltaPendente === volta) voltaPendente = null; });
      voltaPendente = volta;
      history.back();
    }
    if (t.aoFechar) t.aoFechar();
  }
  // Atualiza o mapa em tela cheia (ex.: a missão avançou com o mapa aberto).
  function atualizarTelaCheia(dados) {
    if (!telaCheia) return null;
    const { dialogo, corpo } = telaCheia;
    dialogo.setAttribute("aria-label", "Mapa: " + dados.titulo);
    dialogo.querySelector(".mp-tela-titulo").textContent = dados.titulo;
    dialogo.querySelector(".mp-tela-lugar").textContent = dados.lugar;
    return atualizar(corpo, dados);
  }

  window.rpgMapa = { montar, atualizar, destruir, abrir, fechar: () => fecharTelaCheia(true), atualizarTelaCheia };
})();
