// Bestiário (Fase C1, Bestiário 2 na Fase 3): aba do Perfil com as criaturas do Multiverso. O servidor decide a
// etapa de cada uma (GET /api/bestiario) e manda só o que ela revela: -1 "?" sem nada; 0 rastro (mundo, rank e
// pista); 1 encontrada; 2 vencida; 3 estudada. Filtros por seção, mundo, rank, tipo e sombras; coleção por mundo
// (prêmio fixo) e por tipo (título). Usa api() e say() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }

  // Linha curta do cartão: o que o diferencia na grade (mundo e rank ou nível). Os números ficam só na ficha.
  function linhaCartao(c) {
    return [c.mundo, c.rank ? "rank " + c.rank : c.nivel ? "nível " + c.nivel : ""].filter(Boolean).join(" · ");
  }

  const NOME_TIPO = { aberracao: "aberração", besta: "besta", celestial: "celestial", constructo: "constructo",
    corruptor: "corruptor", dragao: "dragão", elemental: "elemental", fada: "fada", gigante: "gigante",
    humanoide: "humanoide", limo: "limo", monstruosidade: "monstruosidade", morto_vivo: "morto-vivo", planta: "planta" };
  const SELO_ETAPA = ["Rastro", "Encontrada", "Vencida", "Estudada"];
  const lista = (v) => (v && v.length ? v.join(", ") : "nenhuma");

  // Bestiário 2: a ficha mostra só o que a etapa revelou (o servidor já manda só esses campos).
  function ficha(c) {
    const linhas = [
      ["Tipo", c.tipo ? NOME_TIPO[c.tipo] || c.tipo : null],
      ["PV", c.pv != null ? String(c.pv) : null],
      ["Defesa", c.ca != null ? String(c.ca) : null],
      ["Ataque", c.ataque ? c.ataque + " para acertar" : null],
      ["Dano", c.dano || null],
      ["Resistências", c.resistencias ? lista(c.resistencias) : null],
      ["Vulnerabilidades", c.vulnerabilidades ? lista(c.vulnerabilidades) : null],
      ["Imunidades", c.imunidades ? lista(c.imunidades) : null],
      ["Mundo", c.mundo],
      ["Onde aparece", c.onde || null],
      ["Nível sugerido", c.nivel ? String(c.nivel) : null],
      ["Vitórias", c.vitorias ? String(c.vitorias) : null],
    ].filter(([, valor]) => valor != null);
    const dl = el("dl", { className: "bestiario-numeros" });
    linhas.forEach(([rotulo, valor]) => dl.append(el("div", {}, [el("dt", { textContent: rotulo }), el("dd", { textContent: valor })])));
    const etapa = Math.max(0, Number(c.etapa) || 0);
    const topo = el("header", { className: "bestiario-ficha-topo" }, [
      el("h4", { id: "bestiario-ficha-titulo", textContent: c.nome }),
      el("span", { className: "bestiario-selo" + (etapa >= 2 ? " vencida" : ""), textContent: SELO_ETAPA[etapa] }),
    ]);
    const falta = etapa === 1 ? "Vença a criatura para ver os números." : etapa === 2 ? "Vença 3 vezes ou leia com o Olho de Mestre para estudá-la." : "";
    return el("article", { className: "bestiario-ficha" }, [
      topo,
      c.lore ? el("p", { className: "bestiario-lore", textContent: c.lore }) : null,
      dl,
      c.pergunta ? el("p", { className: "bestiario-pergunta", textContent: c.pergunta }) : null,
      c.nota ? el("p", { className: "muted", textContent: c.nota }) : null,
      falta ? el("p", { className: "muted", textContent: falta }) : null,
    ]);
  }

  function mostrarFicha(c) {
    if (!window.rpgFolha) return;
    if (!c.encontrada) {
      const dl = el("dl", { className: "bestiario-numeros" });
      [["Mundo", c.mundo], ["Rank", c.rank || "—"]].forEach(([r, v]) => dl.append(el("div", {}, [el("dt", { textContent: r }), el("dd", { textContent: v })])));
      const corpo = el("article", { className: "bestiario-ficha" }, [
        el("span", { className: "bestiario-selo", textContent: SELO_ETAPA[0] }),
        el("p", { className: "bestiario-lore", textContent: c.pista }), dl,
        el("p", { className: "muted", textContent: "Enfrente a criatura para saber o nome dela." })]);
      rpgFolha.abrir({ titulo: "Criatura sem nome", subtitulo: linhaCartao(c), corpo: [corpo], classe: "folha-bestiario" });
      return;
    }
    const f = ficha(c);
    const topo = f.querySelector(".bestiario-ficha-topo h4");
    if (topo) topo.remove();
    rpgFolha.abrir({ titulo: c.nome, subtitulo: linhaCartao(c), corpo: [f], classe: "folha-bestiario" });
  }

  // Grade densa: o sigilo, o nome curto e o selo da etapa. "?" fora de alcance; rastro abre a pista.
  function cartao(c) {
    if (c.etapa === -1 || (!c.encontrada && c.etapa !== 0)) {
      const oculta = el("div", { className: "bestiario-carta oculta", role: "img" }, [
        el("span", { className: "bestiario-sigilo", ariaHidden: "true" }),
      ]);
      // Fase 4.2+4.4: o sinal percebido numa missão marca a espécie como avistada, antes do encontro.
      if (c.avistada) oculta.append(el("span", { className: "bestiario-etapa", textContent: "Avistada" }));
      oculta.setAttribute("aria-label", c.avistada ? "Avistada: você percebeu um sinal dela, mas ainda não a encontrou" : "Ainda não encontrada");
      return el("li", {}, [oculta]);
    }
    const etapa = Math.max(0, Number(c.etapa) || 0);
    const nome = c.encontrada ? c.nome : "Sem nome";
    const botao = el("button", { type: "button", className: "bestiario-carta" + (etapa >= 2 ? " vencida" : "") + (etapa === 0 ? " rastro" : "") }, [
      el("span", { className: "bestiario-sigilo", textContent: c.encontrada ? c.nome.replace(/^(o|a)\s+/i, "").charAt(0).toUpperCase() : "?", ariaHidden: "true" }),
      el("span", { className: "bestiario-nome", textContent: nome }),
      el("span", { className: "bestiario-etapa", textContent: c.sombra ? "Sombra" : c.avistada ? "Avistada" : SELO_ETAPA[etapa] }),
    ]);
    botao.dataset.etapa = String(etapa);
    botao.setAttribute("aria-label", (c.encontrada ? c.nome : "Criatura sem nome, " + (c.mundo || "")) + ": " + SELO_ETAPA[etapa]);
    botao.setAttribute("aria-haspopup", "dialog");
    botao.addEventListener("click", () => mostrarFicha(c));
    return el("li", {}, [botao]);
  }

  const VISTAS = [["secao", "Seção"], ["mundo", "Mundo"], ["rank", "Rank"], ["tipo", "Tipo"]];
  const ORDEM_RANK = ["E", "D", "C", "B", "A", "S"];
  let vista = "secao";
  let soSombras = false;
  let grupoAtivo = null;
  let ultimo = null;

  // Reagrupa as criaturas pela vista escolhida. Fora da vista "Seção", o "?" (fora de alcance) não entra.
  function agrupar(b) {
    if (vista === "secao") return b.grupos.map((g) => ({ rotulo: g.rotulo, itens: g.itens }));
    const todas = b.grupos.flatMap((g) => g.itens).filter((c) => c.etapa >= 0);
    const chave = (c) => vista === "mundo" ? maiuscula(c.mundo) : vista === "rank" ? (c.rank || "Sem rank") : (c.tipo ? maiuscula(NOME_TIPO[c.tipo] || c.tipo) : "Tipo desconhecido");
    const mapa = new Map();
    todas.forEach((c) => { const k = chave(c); if (!mapa.has(k)) mapa.set(k, []); mapa.get(k).push(c); });
    const nomes = [...mapa.keys()];
    if (vista === "rank") nomes.sort((a, c) => (ORDEM_RANK.indexOf(a) + 99) % 99 - (ORDEM_RANK.indexOf(c) + 99) % 99);
    else nomes.sort((a, c) => a.localeCompare(c, "pt-BR"));
    return nomes.map((k) => ({ rotulo: k, itens: mapa.get(k) }));
  }

  function barra(b) {
    const linha = el("div", { className: "bestiario-filtros" });
    const vistas = el("div", { className: "segmentado bestiario-vistas", role: "group" });
    vistas.setAttribute("aria-label", "Agrupar o bestiário por");
    VISTAS.forEach(([id, rotulo]) => {
      const botao = el("button", { type: "button", textContent: rotulo });
      botao.setAttribute("aria-pressed", String(vista === id));
      botao.addEventListener("click", () => { vista = id; grupoAtivo = null; desenhar(b); });
      vistas.append(botao);
    });
    // "Sombras" não é vista: é o filtro liga/desliga. Mora no MESMO segmentado das vistas
    // (mesmo componente, mesma altura, mesmo estado ligado do selecionado), separado por um
    // fio sutil — a diferença de natureza aparece sem quebrar a fileira (cartão 180).
    const separador = el("span", { className: "bestiario-separador", ariaHidden: "true" });
    const sombras = el("button", { type: "button", className: "bestiario-so-sombras", textContent: "Sombras" });
    sombras.setAttribute("aria-pressed", String(soSombras));
    sombras.title = "Filtro: mostra só as criaturas-sombra";
    sombras.addEventListener("click", () => { soSombras = !soSombras; desenhar(b); });
    vistas.append(separador, sombras);
    linha.append(vistas);
    return linha;
  }

  async function resgatar(m, b) {
    const personagemId = localStorage.getItem("hubPersonagemId") || "";
    if (!personagemId) { say("Escolha um herói na cidade para receber o material."); return; }
    try {
      const r = await api("/api/bestiario/mundos/recompensa", { method: "POST", body: JSON.stringify({ mundo: m.mundo, personagemId }) });
      say(r.item + " foi para a mochila do herói.");
      await carregar();
    } catch (erro) {
      say(erro.message);
    }
  }

  const maiuscula = (t) => (t ? t.charAt(0).toUpperCase() + t.slice(1) : t);
  // Barra de progresso plana (sem caixa dentro do cartão: trilho tingido, preenchimento em tinta).
  function progresso(feitas, total, rotulo) {
    const cheio = el("span");
    cheio.style.width = (total ? Math.round((100 * feitas) / total) : 0) + "%";
    const barra = el("span", { className: "bestiario-progresso", role: "img" }, [cheio]);
    barra.setAttribute("aria-label", feitas + " de " + total + " " + rotulo);
    return barra;
  }

  // Coleção (cartão 182): painel de jogo, tudo à vista. Por mundo, o progresso das vencidas e o prêmio como item;
  // por tipo, o título como conquista (ouro quando conquistado, cartão 183).
  function colecao(b) {
    const mundos = el("ul", { className: "bestiario-mundos" });
    (b.mundos || []).forEach((m) => {
      let premio;
      if (m.completo && !m.resgatado) {
        premio = el("button", { type: "button", className: "botao-selo", textContent: "Receber " + m.material });
        premio.addEventListener("click", () => resgatar(m, b));
      } else {
        premio = el("p", { className: "bestiario-premio" }, [
          el("span", { className: "bestiario-premio-rotulo", textContent: m.resgatado ? "Recebido" : "Prêmio" }),
          el("span", { className: "bestiario-premio-nome", textContent: m.material })]);
      }
      const item = el("li", { className: "bestiario-mundo" + (m.completo ? " completo" : "") }, [
        el("p", { className: "bestiario-colecao-topo" }, [
          el("strong", { textContent: maiuscula(m.mundo) }),
          el("span", { className: "bestiario-colecao-conta", textContent: m.vencidas + "/" + m.total + " vencidas" })]),
        progresso(m.vencidas, m.total, "vencidas"),
        premio,
        m.lore ? el("p", { className: "bestiario-lore", textContent: m.lore }) : null,
      ]);
      mundos.append(item);
    });
    const titulos = el("ul", { className: "bestiario-titulos" });
    (b.familias || []).forEach((f) => {
      const item = el("li", { className: "bestiario-titulo" + (f.completa ? " conquistado" : "") }, [
        el("strong", { className: "bestiario-titulo-nome", textContent: "\u201c" + f.titulo + "\u201d" }),
        el("span", { className: "bestiario-colecao-conta", textContent: maiuscula(NOME_TIPO[f.tipo] || f.tipo) + " · " +
          (f.completa ? "conquistado" : f.estudadas + "/" + f.total + " estudadas") }),
        progresso(f.estudadas, f.total, "estudadas"),
      ]);
      titulos.append(item);
    });
    return el("section", { className: "bestiario-colecao" }, [
      el("h4", { textContent: "Coleção e prêmios" }),
      el("h5", { textContent: "Por mundo" }),
      el("p", { className: "muted", textContent: "Vença todas as criaturas de um mundo para receber o prêmio." }),
      mundos,
      el("h5", { textContent: "Títulos por tipo" }),
      el("p", { className: "muted", textContent: "Estude todas as criaturas de um tipo para exibir o título no Perfil." }),
      titulos,
    ]);
  }

  function desenhar(b) {
    const grupos = agrupar(b).map((g) => ({ rotulo: g.rotulo, itens: soSombras ? g.itens.filter((c) => c.sombra) : g.itens }))
      .filter((g) => g.itens.length || !soSombras);
    if (!grupos.some((g) => g.rotulo === grupoAtivo)) grupoAtivo = (grupos[0] || {}).rotulo || null;
    const abas = el("div", { className: "segmentado bestiario-abas", role: "tablist" });
    abas.setAttribute("aria-label", "Seções do Bestiário");
    const paineis = [];
    grupos.forEach((g, n) => {
      const achadas = g.itens.filter((c) => c.encontrada).length;
      const idPainel = "bestiario-grupo-" + n;
      const aba = el("button", { type: "button", role: "tab", id: idPainel + "-aba" }, [
        document.createTextNode(g.rotulo + " "), el("small", { className: "segmentado-conta", textContent: achadas + "/" + g.itens.length })]);
      aba.setAttribute("aria-controls", idPainel);
      const ativo = g.rotulo === grupoAtivo;
      aba.setAttribute("aria-selected", ativo ? "true" : "false");
      aba.tabIndex = ativo ? 0 : -1;
      const sec = el("section", { className: "bestiario-grupo", id: idPainel, role: "tabpanel" }, [
        el("ul", { className: "bestiario-grade" }, g.itens.map(cartao)),
      ]);
      sec.setAttribute("aria-labelledby", aba.id);
      sec.hidden = !ativo;
      aba.addEventListener("click", () => {
        grupoAtivo = g.rotulo;
        abas.querySelectorAll("[role=tab]").forEach((t) => { const sim = t === aba; t.setAttribute("aria-selected", sim ? "true" : "false"); t.tabIndex = sim ? 0 : -1; });
        paineis.forEach((p) => { p.hidden = p !== sec; });
      });
      abas.append(aba);
      paineis.push(sec);
    });
    const vazio = soSombras && !grupos.length ? el("p", { className: "muted", textContent: "Nenhuma sombra erguida ainda." }) : null;
    $("#bestiario-grupos").replaceChildren(barra(b), abas, ...paineis, ...(vazio ? [vazio] : []), colecao(b));
  }

  async function carregar() {
    const painel = $("#perfil-bestiario");
    if (!painel) return;
    try {
      const b = await api("/api/bestiario");
      ultimo = b;
      lembrar(b);
      $("#bestiario-conta").textContent = b.encontradas + " de " + b.total + " encontradas · " + (b.estudadas || 0) + " estudadas";
      desenhar(b);
      const alvo = $("#bestiario-ficha");
      alvo.replaceChildren();
      alvo.hidden = true;
    } catch (erro) {
      say(erro.message);
    }
  }

  // "Nova entrada no bestiário": no fim de um combate, compara as etapas com as da última visita.
  const CHAVE = "bestiarioEtapas";
  function etapas(b) {
    const out = {};
    b.grupos.forEach((g) => g.itens.forEach((c) => { if (c.encontrada && c.id) out[c.id] = c.etapa; }));
    return out;
  }
  function lembrar(b) {
    try { localStorage.setItem(CHAVE, JSON.stringify(etapas(b))); } catch (erro) { /* sem armazenamento */ }
  }
  function novidades(antes, b) {
    const todas = b.grupos.flatMap((g) => g.itens).filter((c) => c.encontrada && c.id);
    return todas.filter((c) => antes[c.id] === undefined || c.etapa > antes[c.id]);
  }
  async function verificarNovas(host) {
    let antes = null;
    try { antes = JSON.parse(localStorage.getItem(CHAVE) || "null"); } catch (erro) { antes = null; }
    let b;
    try { b = await api("/api/bestiario"); } catch (erro) { return; }
    lembrar(b);
    if (!antes || !host) return;  // primeira visita: só guarda o retrato
    const novas = novidades(antes, b);
    if (!novas.length) return;
    const c = novas[0];
    const texto = antes[c.id] === undefined ? "Nova entrada no bestiário: " + c.nome : c.nome + " no bestiário: " + SELO_ETAPA[c.etapa].toLowerCase();
    const botao = el("button", { type: "button", className: "botao-link", textContent: "Ver ficha" });
    botao.addEventListener("click", () => { mostrarFicha(c); aviso.hidden = true; });
    const aviso = el("p", { className: "bestiario-aviso", role: "status" }, [el("span", { textContent: texto + (novas.length > 1 ? " (+" + (novas.length - 1) + ")" : "") + ". " }), botao]);
    host.replaceChildren(aviso);
    host.hidden = false;
  }

  window.rpgBestiario = { carregar, verificarNovas, novidades };
})();
