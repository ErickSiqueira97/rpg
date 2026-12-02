// Mapa do mundo: um renderizador só para o mapa da saga e o da missão (docs/mapas/MAPA-SCHEMA.md).
// Só desenha o que o servidor mandou (estado, lugar, objetivos); o clique dispara a "acao" do nó.
// API: window.rpgMapa = { montar({alvo, dados, onNoSelecionado, onAcao, reduzirMovimento, somenteLeitura}), atualizar(alvo, dados), destruir(alvo) }
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const instancias = new WeakMap();
  const ROTULO_ESTADO = { concluido: "Concluído", disponivel: "Disponível", atual: "Você está aqui", pendente: "Pendente", bloqueado: "Bloqueado", em_breve: "Em breve" };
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

  // Forma por estado (forma + padrão + texto, nunca só cor).
  function marca(no) {
    const g = s("g", { class: "mp-marca" });
    const r = no.tipo === "ato" ? 15 : no.tipo === "objetivo" ? 12 : 9;
    // Marcador escolhido na Loja (cosmético) para o "Você está aqui".
    const marcador = no.tipo === "jogador" && typeof visualDaMesa === "function" ? (visualDaMesa() || {}).marcador : "";
    const desenho = marcador && window.rpgCosmeticos ? window.rpgCosmeticos.marcadorD(marcador) : "";
    if (desenho) {
      g.append(s("circle", { r: r + 7, class: "mp-anel-externo" }), s("path", { d: desenho, class: "mp-marcador", transform: `scale(${(r + 3) / 12})` }));
      return g;
    }
    switch (no.estado) {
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

  function rotuloAria(no) {
    const partes = [no.titulo, no.subtitulo, ROTULO_ESTADO[no.estado] || no.estado];
    if (no.progresso) partes.push(no.progresso.atual + "/" + no.progresso.total + " objetivos"); // o mesmo texto do contador visível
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
    const porId = Object.fromEntries(dados.nos.map((n) => [n.id, n]));
    dados.arestas.forEach((a) => {
      const de = porId[a.de], para = porId[a.para];
      if (!de || !para) return;
      camadas.aresta.append(s("line", { x1: de.x, y1: de.y, x2: para.x, y2: para.y, class: "mp-aresta", "data-estado": a.estado, "data-tipo": a.tipo }));
    });
    dados.nos.forEach((no) => {
      const g = s("g", {
        class: "mp-no", "data-x": no.x, "data-y": no.y, transform: `translate(${no.x} ${no.y})`, "data-estado": no.estado, "data-tipo": no.tipo, "data-id": no.id,
        "data-importante": ["disponivel", "atual"].includes(no.estado) || no.tipo === "jogador" || (no.tipo === "local" && no.estado !== "bloqueado") ? "true" : "false",
        role: "button", tabindex: inst.somenteLeitura ? -1 : 0, "aria-label": rotuloAria(no), "aria-pressed": inst.sel === no.id ? "true" : "false",
      });
      g.append(s("circle", { r: 37, class: "mp-alvo" }), marca(no));
      if (no.progresso && no.progresso.total) {
        // Fora do botão: o texto visível dentro do nó é só o rótulo, e o nome acessível o contém (o "0/4" vai no aria-label).
        camadas.contador.append(s("g", { class: "mp-contador-g", "data-x": no.x, "data-y": no.y, "data-estado": no.estado, transform: `translate(${no.x} ${no.y})`, "aria-hidden": "true" },
          [s("text", { x: 0, y: 4, class: "mp-contador", "text-anchor": "middle" }, [document.createTextNode(no.progresso.atual + "/" + no.progresso.total)])]));
      }
      const rot = s("text", { x: 0, y: (no.tipo === "ato" ? 15 : 12) + 24, class: "mp-rotulo", "text-anchor": "middle" }, [document.createTextNode(no.tipo === "ato" ? no.titulo.split(":")[0] : no.titulo)]);
      // Lugar sob a névoa não escreve nada na carta: o marco tracejado basta (o nome acessível continua "Terra incógnita").
      if (!(no.tipo === "local" && no.estado === "bloqueado")) g.append(rot);
      if (!inst.somenteLeitura) {
        const escolher = () => selecionar(inst, no.id);
        g.addEventListener("click", escolher);
        g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolher(); } });
      }
      const camada = no.tipo === "jogador" ? camadas.jogador : no.tipo === "objetivo" ? camadas.objetivo : camadas.no;
      camada.append(g);
    });
    svg.replaceChildren(...Object.values(camadas));
  }

  function painel(inst) {
    const no = inst.dados.nos.find((n) => n.id === inst.sel);
    const p = inst.painel;
    p.replaceChildren();
    p.dataset.vazio = no ? "false" : "true";
    inst.alvo.dataset.selecionado = no ? "true" : "false";
    if (!no) {
      p.append(h("p", "mp-dica", "Toque num ponto do mapa para ver onde fica e o que falta fazer."));
      return;
    }
    const fechar = h("button", "mp-fechar", "Fechar");
    fechar.type = "button";
    fechar.addEventListener("click", () => selecionar(inst, null));
    p.append(fechar, h("h3", "mp-titulo", no.titulo), h("p", "mp-lugar", no.subtitulo), h("p", "mp-estado", ROTULO_ESTADO[no.estado] || no.estado));
    if (no.objetivos && no.objetivos.length) {
      const ul = h("ul", "mp-objetivos");
      no.objetivos.forEach((o) => {
        const li = h("li", null, o.titulo);
        li.dataset.estado = o.estado;
        li.append(h("span", "mp-obj-estado", " · " + (ROTULO_OBJ[o.estado] || o.estado)));
        ul.append(li);
      });
      p.append(ul);
    }
    if (no.acao && ["abrirAto", "abrirMissao"].includes(no.acao.tipo) && inst.onAcao) {
      const b = h("button", "botao-contorno", no.estado === "atual" ? "Continuar" : "Jogar");
      b.type = "button";
      b.addEventListener("click", () => inst.onAcao(no.acao, no));
      p.append(b);
    }
  }

  function lista(inst) {
    const d = inst.lista;
    d.replaceChildren(h("summary", null, "Ver como lista"));
    const ol = h("ol", "mp-lista");
    inst.dados.nos.filter((n) => n.tipo !== "jogador").forEach((n) => {
      const li = h("li", null, n.titulo + " — " + n.subtitulo + " (" + (ROTULO_ESTADO[n.estado] || n.estado) + (n.progresso ? ", " + n.progresso.atual + "/" + n.progresso.total : "") + ")");
      ol.append(li);
    });
    d.append(ol);
  }

  function selecionar(inst, id) {
    inst.sel = inst.sel === id ? null : id;
    inst.svg.querySelectorAll(".mp-no").forEach((g) => g.setAttribute("aria-pressed", g.dataset.id === inst.sel ? "true" : "false"));
    painel(inst);
    const no = inst.dados.nos.find((n) => n.id === inst.sel);
    if (no && inst.onNoSelecionado) inst.onNoSelecionado(no);
  }

  // ------------------------------------------------------------------ pan e zoom (viewBox)
  function aplicarVista(inst) {
    const v = inst.vista;
    inst.svg.setAttribute("viewBox", `${v.x} ${v.y} ${v.w} ${v.h}`);
    inst.alvo.dataset.zoom = v.w < (inst.larguraBase || inst.dados.coord.largura) * 0.75 ? "perto" : "longe";
    escalarNos(inst);
  }
  // Marco e rótulo do mesmo tamanho na tela em qualquer largura e zoom (texto ≥ 12 px, toque ≥ 44 px).
  function escalarNos(inst) {
    const largura = inst.svg.clientWidth || inst.svg.getBoundingClientRect().width;
    if (!largura) return;
    const f = Math.min(8, Math.max(0.35, (inst.vista.w / largura) * 0.6));
    inst.alvo.dataset.largo = largura >= 600 ? "true" : "false"; // tela larga: todos os rótulos cabem
    inst.svg.querySelectorAll(".mp-no[data-id], .mp-contador-g").forEach((g) => g.setAttribute("transform", `translate(${g.dataset.x} ${g.dataset.y}) scale(${f.toFixed(3)})`));
  }
  // Vista inteira. Em tela cheia (cobrir), a vista tem a proporção da tela: o mapa preenche e se arrasta.
  function vistaInteira(inst, cx, cy) {
    const W = inst.dados.coord.largura, H = inst.dados.coord.altura;
    const r = inst.cobrir && inst.svg.clientWidth ? inst.svg.clientHeight / inst.svg.clientWidth : H / W;
    let w = W, h = W * r;
    if (h > H) { h = H; w = H / r; }
    const x = Math.min(Math.max((cx == null ? W / 2 : cx) - w / 2, 0), W - w);
    const y = Math.min(Math.max((cy == null ? H / 2 : cy) - h / 2, 0), H - h);
    return { x, y, w, h };
  }
  function focar(inst, id) {
    const no = inst.dados.nos.find((n) => n.id === id);
    if (!no) return;
    inst.vista = vistaInteira(inst, no.x, no.y);
    inst.larguraBase = inst.vista.w;
    zoom(inst, 0.7, no.x, no.y);
  }

  function enquadrar(inst) {
    inst.vista = vistaInteira(inst);
    inst.larguraBase = inst.vista.w;
    aplicarVista(inst);
  }
  function zoom(inst, fator, cx, cy) {
    const v = inst.vista, W = inst.dados.coord.largura, H = inst.dados.coord.altura;
    const proporcao = v.h / v.w, maxW = Math.min(W, H / proporcao);
    const w = Math.min(maxW, Math.max(maxW / 5, v.w * fator)), hh = w * proporcao;
    const px = cx == null ? v.x + v.w / 2 : cx, py = cy == null ? v.y + v.h / 2 : cy;
    inst.vista = { x: Math.min(Math.max(px - (px - v.x) * (w / v.w), 0), W - w), y: Math.min(Math.max(py - (py - v.y) * (hh / v.h), 0), H - hh), w, h: hh };
    aplicarVista(inst);
  }
  function pontoSvg(inst, evento) {
    const r = inst.svg.getBoundingClientRect();
    return { x: inst.vista.x + ((evento.clientX - r.left) / r.width) * inst.vista.w, y: inst.vista.y + ((evento.clientY - r.top) / r.height) * inst.vista.h };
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
      base = { vista: { ...inst.vista }, ponteiros: new Map(ponteiros) };
    });
    ao(inst.svg, "pointermove", (e) => {
      if (!ponteiros.has(e.pointerId) || !base) return;
      ponteiros.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const r = inst.svg.getBoundingClientRect();
      if (ponteiros.size === 1) {
        const ini = base.ponteiros.get(e.pointerId);
        if (!ini) return;
        const W = inst.dados.coord.largura, H = inst.dados.coord.altura;
        const dx = ((e.clientX - ini.x) / r.width) * base.vista.w, dy = ((e.clientY - ini.y) / r.height) * base.vista.h;
        inst.vista = { ...base.vista, x: Math.min(Math.max(base.vista.x - dx, 0), W - base.vista.w), y: Math.min(Math.max(base.vista.y - dy, 0), H - base.vista.h) };
        aplicarVista(inst);
      } else if (ponteiros.size === 2) {
        const [a, b] = [...ponteiros.values()], [a0, b0] = [...base.ponteiros.values()];
        if (!a0 || !b0) return;
        const d = Math.hypot(a.x - b.x, a.y - b.y), d0 = Math.hypot(a0.x - b0.x, a0.y - b0.y) || 1;
        inst.vista = { ...base.vista };
        zoom(inst, d0 / d);
      }
    });
    const soltar = (e) => { ponteiros.delete(e.pointerId); base = ponteiros.size ? { vista: { ...inst.vista }, ponteiros: new Map(ponteiros) } : null; };
    ao(inst.svg, "pointerup", soltar);
    ao(inst.svg, "pointercancel", soltar);
  }

  function montar(op) {
    const alvo = op.alvo;
    if (!alvo || !op.dados) return null;
    destruir(alvo);
    const inst = {
      alvo, dados: op.dados, sel: null, limpar: [], onNoSelecionado: op.onNoSelecionado, onAcao: op.onAcao,
      somenteLeitura: Boolean(op.somenteLeitura), cobrir: Boolean(op.cobrir),
    };
    alvo.classList.add("mp");
    alvo.dataset.movimento = op.reduzirMovimento ? "reduzido" : "normal";
    const quadro = h("div", "mp-quadro");
    inst.svg = s("svg", { class: "mp-svg", role: "group", "aria-label": "Mapa: " + op.dados.titulo + ", " + op.dados.lugar });
    quadro.append(inst.svg);
    if (!inst.somenteLeitura) {
      const zoomUi = h("div", "mp-zoom");
      [["+", "Aproximar", () => zoom(inst, 0.8)], ["−", "Afastar", () => zoom(inst, 1.25)], ["⤢", "Enquadrar o mapa todo", () => enquadrar(inst)]].forEach(([t, rot, fn]) => {
        const b = h("button", "mp-zoom-botao", t);
        b.type = "button";
        b.setAttribute("aria-label", rot);
        b.addEventListener("click", fn);
        zoomUi.append(b);
      });
      quadro.append(zoomUi);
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
    inst.lista = h("details", "mp-detalhes");
    const arranjo = h("div", "mp-arranjo");
    const esquerda = h("div", "mp-esquerda");
    esquerda.append(quadro, legenda);
    if (!inst.somenteLeitura) {
      arranjo.append(esquerda, inst.painel);
      alvo.replaceChildren(arranjo, inst.lista);
    } else {
      alvo.replaceChildren(esquerda);
    }
    instancias.set(alvo, inst);
    desenhar(inst);
    enquadrar(inst);
    if (window.ResizeObserver) {
      const obs = new ResizeObserver(() => escalarNos(inst));
      obs.observe(inst.svg);
      inst.limpar.push(() => obs.disconnect());
    }
    if (!inst.somenteLeitura) {
      painel(inst);
      lista(inst);
      ligarGestos(inst);
    }
    if (op.foco) focar(inst, op.foco);
    return inst;
  }

  // Redesenha com dados novos mantendo a vista e a seleção (sem recriar o quadro).
  function atualizar(alvo, dados) {
    const inst = instancias.get(alvo);
    if (!inst) return null;
    inst.dados = dados;
    if (inst.sel && !dados.nos.some((n) => n.id === inst.sel)) inst.sel = null;
    desenhar(inst);
    aplicarVista(inst);
    if (!inst.somenteLeitura) { painel(inst); lista(inst); }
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
  function abrir(op) {
    fecharTelaCheia(true);
    const dialogo = document.createElement("dialog");
    dialogo.className = "mp-tela-cheia gravura";
    dialogo.setAttribute("aria-label", "Mapa: " + op.dados.titulo);
    const topo = h("header", "mp-tela-topo");
    const textos = h("div");
    textos.append(h("p", "mp-tela-titulo", op.dados.titulo), h("p", "mp-tela-lugar", op.dados.lugar));
    const fechar = h("button", "mp-tela-fechar", "Fechar mapa");
    fechar.type = "button";
    topo.append(textos, fechar);
    const corpo = h("div", "mp-tela-corpo");
    dialogo.append(topo, corpo);
    document.body.append(dialogo);
    dialogo.showModal();
    const inst = montar({ ...op, alvo: corpo, cobrir: true });
    // O voltar do celular fecha o mapa em vez de sair da página.
    history.pushState({ rpgMapa: true }, "");
    const aoVoltar = () => fecharTelaCheia(false);
    window.addEventListener("popstate", aoVoltar);
    telaCheia = { dialogo, corpo, aoVoltar, aoFechar: op.aoFechar };
    fechar.addEventListener("click", () => fecharTelaCheia(true));
    dialogo.addEventListener("cancel", (e) => { e.preventDefault(); fecharTelaCheia(true); });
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
    if (voltarHistorico && history.state && history.state.rpgMapa) history.back();
    if (t.aoFechar) t.aoFechar();
  }
  // Atualiza o mapa em tela cheia (ex.: a missão avançou com o mapa aberto).
  function atualizarTelaCheia(dados) {
    return telaCheia ? atualizar(telaCheia.corpo, dados) : null;
  }

  window.rpgMapa = { montar, atualizar, destruir, abrir, fechar: () => fecharTelaCheia(true), atualizarTelaCheia };
})();
