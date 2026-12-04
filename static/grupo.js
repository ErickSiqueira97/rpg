// Campanha em grupo (aba Campanha do lobby e a mesa ao vivo). Usa api(), say() e mostrarLobby() do app.js.
//
// Ritmo: todos escrevem a ação e marcam "Pronto"; quando o último fica pronto, o servidor resolve
// cada ação (com as rolagens de cada um) e o mestre narra a rodada. A tela consulta a mesa a cada
// 3 s enquanto está aberta. Cada rolagem é animada com a mesa e o dado DE QUEM ROLOU.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const CHAVE_VISTAS = "grupoRolagensVistas";
  let mesaAtual = null;
  let espera = null;
  let fichas = [];
  let historias = [];
  let mesaModulo = null;
  let animando = false;
  let ultimaMensagem = 0;
  // Ids já desenhados na crônica: refresh, reconexão ou duas respostas cruzadas não repetem texto.
  const mensagensVistas = new Set();

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }
  function botao(texto, aoClicar, classe) {
    const b = el("button", { type: "button", textContent: texto, className: classe || "" });
    b.addEventListener("click", aoClicar);
    return b;
  }
  async function acao(fn) {
    try { return await fn(); } catch (erro) { say(erro.message); return null; }
  }
  function vistas() {
    try { return JSON.parse(localStorage.getItem(CHAVE_VISTAS) || "[]"); } catch (e) { return []; }
  }
  function marcarVista(id) {
    try {
      const lista = vistas().filter((x) => x !== id);
      lista.push(id);
      localStorage.setItem(CHAVE_VISTAS, JSON.stringify(lista.slice(-120)));
    } catch (e) { /* sem armazenamento: no pior caso anima de novo */ }
  }

  // ------------------------------------------------------------------ Discord
  function botaoDiscord(url, classe) {
    if (!url) return null;
    const a = el("a", { href: url, target: "_blank", rel: "noopener noreferrer", className: "botao-discord " + (classe || "") });
    const icone = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icone.setAttribute("viewBox", "0 0 24 24");
    icone.setAttribute("aria-hidden", "true");
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", "M5 17 Q4 11 7 6 Q9 5 10.5 5.5 L11 6.5 Q12 6.3 13 6.5 L13.5 5.5 Q15 5 17 6 Q20 11 19 17 Q17 18.5 15 19 L14 17.3 M10 17.3 L9 19 Q7 18.5 5 17 M9 13 h.01 M15 13 h.01");
    icone.append(p);
    a.append(icone, el("span", { textContent: "Entrar na call no Discord" }));
    return a;
  }

  // ------------------------------------------------------------------ lobby: criar e listar
  function personagens(lista) {
    fichas = lista || [];
    const sel = $("#grupo-personagem");
    if (!sel) return;
    sel.replaceChildren(...fichas.map((f) => el("option", { value: f.id, textContent: f.nome + " · nível " + (f.nivel || 1) })));
  }

  async function carregar() {
    const dados = await api("/api/grupos");
    historias = dados.historias || [];
    $("#grupo-historia").replaceChildren(...historias.map((h) => el("option", { value: h.id, textContent: h.titulo + " · " + h.lugar })));
    const info = $("#grupo-historia-info");
    const h = historias[0];
    info.textContent = h ? h.objetivo + " (" + h.duracao + ")" : "";
    const antes = $("#grupo-historia").value;
    $("#grupo-historia").replaceChildren(...historias.map((x) => el("option", { value: x.id,
      textContent: x.titulo + (x.atos > 1 ? " · " + x.atos + " noites" : "") + " · " + x.lugar })));
    if (antes && historias.some((x) => x.id === antes)) $("#grupo-historia").value = antes;
    catalogo();
    const discord = $("#grupo-discord");
    discord.replaceChildren();
    const b = botaoDiscord(dados.discordUrl);
    if (b) discord.append(el("p", { className: "muted", textContent: "Joguem juntos na call: o mestre narra aqui e vocês conversam lá." }), b);
    discord.hidden = !b;
    const lista = $("#grupo-lista");
    lista.replaceChildren(...dados.mesas.map(cartao));
    $("#grupo-vazio").hidden = dados.mesas.length > 0;
    const pendentes = dados.mesas.filter((m) => m.meuEstado === "convidado" || (m.estado === "ativo" && m.suaVez)).length;
    const cont = document.querySelector('[data-contador="grupo"]');
    if (cont) { cont.textContent = String(pendentes); cont.hidden = !pendentes; }
    return dados;
  }

  function cartao(m) {
    const li = el("li", { className: "duelo-cartao grupo-cartao" });
    const noite = m.ato && m.ato.total > 1 ? "Noite " + m.ato.numero + " de " + m.ato.total + " · " : "";
    const estados = { lobby: "Reunindo o grupo", ativo: "Em jogo · " + noite + "rodada " + m.rodada, encerrado: m.resultado === "vitoria" ? "Concluída" : "Encerrada" };
    li.append(el("h4", { textContent: m.titulo }), el("p", { className: "muted", textContent: estados[m.estado] + " · anfitrião: " + m.anfitriaoNome }),
      el("p", { className: "grupo-jogadores", textContent: m.jogadores.map((j) => j.usuario + (j.estado === "convidado" ? " (convidado)" : "")).join(", ") }));
    if (m.meuEstado === "convidado") {
      const sel = el("select", { "aria-label": "Seu personagem" });
      sel.append(...fichas.map((f) => el("option", { value: f.id, textContent: f.nome })));
      li.append(sel, botao("Aceitar", () => acao(async () => {
        const d = await api("/api/grupos/" + m.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: sel.value }) });
        await abrir(d.id);
      })), botao("Recusar", () => acao(async () => {
        await api("/api/grupos/" + m.id + "/sair", { method: "POST", body: "{}" });
        await carregar();
      }), "botao-secundario"));
    } else {
      li.append(botao(m.estado === "ativo" ? (m.suaVez ? "Sua ação" : "Entrar na mesa") : "Abrir", () => acao(() => abrir(m.id))));
    }
    return li;
  }

  // Histórias de campanha como cartões com banner; clicar no banner mostra as noites.
  function catalogo() {
    const host = $("#grupo-catalogo");
    if (!host || !window.rpgHistorias) return;
    const escolhida = $("#grupo-historia").value;
    host.replaceChildren(...historias.map((x) => rpgHistorias.cartao({
      titulo: x.titulo,
      subtitulo: x.lugar + " · nível " + x.nivel + (x.atos > 1 ? " · " + x.atos + " noites" : ""),
      banner: x.banner,
      escolhido: escolhida === x.id,
      detalhes: [x.objetivo, x.duracao],
      atos: x.atos > 1 ? (x.listaAtos || []).map((a, i) => ({ rotulo: "Noite " + (i + 1), titulo: a.titulo, resumo: a.resumo, banner: a.banner })) : [],
      botao: { texto: escolhida === x.id ? "História escolhida" : "Escolher esta história", aoClicar: () => {
        $("#grupo-historia").value = x.id;
        $("#grupo-historia").dispatchEvent(new Event("change"));
        catalogo();
      } },
    })));
  }

  $("#grupo-historia").addEventListener("change", () => {
    const h = historias.find((x) => x.id === $("#grupo-historia").value);
    $("#grupo-historia-info").textContent = h ? h.objetivo + " (" + h.duracao + ")" : "";
  });
  $("#grupo-form").addEventListener("submit", (evento) => {
    evento.preventDefault();
    acao(async () => {
      const convidados = $("#grupo-convidados").value.split(/[,;\n]/).map((s) => s.trim()).filter(Boolean);
      if (!convidados.length) {
        say("Convide pelo menos um jogador para abrir a mesa.");
        $("#grupo-convidados").focus();
        return;
      }
      const historia = historias.find((x) => x.id === $("#grupo-historia").value);
      const ok = await rpgConfirmar({
        titulo: "Abrir esta mesa?",
        texto: (historia ? "“" + historia.titulo + "” com " : "Mesa com ") + convidados.join(", ")
          + ". Os convidados recebem o convite na aba Campanha e têm 48 horas para aceitar.",
        confirmar: "Abrir a mesa",
        cancelar: "Voltar",
      });
      if (!ok) return;
      const d = await api("/api/grupos", { method: "POST", body: JSON.stringify({
        historiaId: $("#grupo-historia").value, personagemId: $("#grupo-personagem").value, convidados }) });
      $("#grupo-convidados").value = "";
      say("Mesa criada. Os convidados veem o convite na aba Campanha.");
      await abrir(d.id);
    });
  });

  // ------------------------------------------------------------------ a mesa
  async function abrir(id) {
    clearTimeout(espera);
    const d = await api("/api/grupos/" + id);
    mesaAtual = d;
    ultimaMensagem = 0;
    mensagensVistas.clear();
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = true;
    $("#grupo-mesa").hidden = false;
    $("#grupo-log").replaceChildren();
    renderizar(d);
    agendar();
    $("#grupo-log").focus();
  }

  function agendar() {
    clearTimeout(espera);
    espera = setTimeout(async () => {
      if ($("#grupo-mesa").hidden || !mesaAtual || document.hidden) return agendar();
      try {
        const pedida = mesaAtual.id;
        const d = await api("/api/grupos/" + pedida);
        if (!mesaAtual || mesaAtual.id !== pedida) return agendar();  // trocou de mesa no meio
        mesaAtual = d;
        renderizar(d);
      } catch (e) { /* tenta de novo */ }
      agendar();
    }, 3000);
  }

  function renderizar(d) {
    $("#grupo-titulo").textContent = d.titulo;
    document.title = d.titulo + " · RPG Multiverso";
    const noite = d.ato && d.ato.total > 1 ? "Noite " + d.ato.numero + " de " + d.ato.total + (d.ato.titulo ? ": " + d.ato.titulo : "") + " · " : "";
    $("#grupo-meta").textContent = d.estado === "ativo" ? noite + "Rodada " + d.rodada + (d.frentes && d.frentes.length ? "" : (d.lugar ? " · " + d.lugar : "")) : "";
    const disc = $("#grupo-discord-mesa");
    disc.replaceChildren();
    const b = botaoDiscord(d.discordUrl, "compacto");
    if (b) disc.append(b);
    // Objetivo e marcos
    const marcos = $("#grupo-marcos");
    marcos.replaceChildren(el("p", { className: "grupo-objetivo", textContent: d.objetivo || "" }),
      el("ul", {}, d.marcos.map((m) => el("li", { className: m.feito ? "feito" : "", textContent: m.feito ? "✓ " + m.rotulo : "☐ " + (m.objetivo || m.rotulo) }))));
    // Inimigos em cada frente (só os que já entraram em cena).
    if (d.inimigosPorFrente && d.inimigosPorFrente.length) {
      marcos.append(el("ul", { className: "grupo-inimigos" }, d.inimigosPorFrente.map((i) =>
        el("li", { textContent: i.nome + (i.frente ? " · " + i.frente : "") + " · " + i.vida + "/" + i.vidaMax + " PV" }))));
    }
    // Seus Ecos: os mortos que voltaram por sua causa (a Grande Contenção).
    const ecos = $("#grupo-ecos");
    // Só a partir da segunda noite: na primeira, quem volta ainda é surpresa.
    ecos.hidden = !(d.meusEcos && d.meusEcos.length) || !d.ato || d.ato.numero < 2;
    if (!ecos.hidden) {
      const rotulo = { perdoado: " (perdoado)", provocado: " (provocado)", destruido: " (destruído)" };
      ecos.replaceChildren(el("p", { className: "inv-bloco-titulo", textContent: "Seus Ecos" }),
        el("ul", {}, d.meusEcos.map((e) => el("li", { textContent: "Eco de " + e.nome + (rotulo[e.estado] || "") + ": " + e.como }))));
    }
    // Escolha de frente: cada herói num lugar na mesma rodada.
    const caixaFrente = $("#grupo-frente-caixa");
    const eu = d.jogadores.find((j) => j.voce);
    caixaFrente.hidden = !(d.frentes && d.frentes.length) || d.estado !== "ativo";
    if (!caixaFrente.hidden) {
      const sel = $("#grupo-frente");
      if (document.activeElement !== sel) {
        sel.replaceChildren(...d.frentes.map((f) => el("option", { value: f.id, textContent: f.nome })));
        sel.value = (eu && eu.frente) || d.frentes[0].id;
      }
      sel.disabled = d.minhaAcao.pronto || d.narrando;
    }
    // Jogadores: quem está pronto, vida
    $("#grupo-jogadores").replaceChildren(...d.jogadores.map((j) => {
      const card = el("div", { className: "grupo-heroi" + (j.voce ? " voce" : "") + (j.pronto ? " pronto" : "") });
      const vida = j.vidaMax ? j.vida + "/" + j.vidaMax + " PV" : "";
      card.append(el("p", { className: "grupo-heroi-nome", textContent: (j.nome || j.usuario) + (j.anfitriao ? " · anfitrião" : "") }),
        el("p", { className: "muted", textContent: j.usuario + (vida ? " · " + vida : "") + (j.frenteNome ? " · " + j.frenteNome : "") }),
        el("p", { className: "grupo-selo", textContent: j.estado === "convidado" ? "Convidado" : (d.estado !== "ativo" ? "Na mesa" : (j.pronto ? "Pronto" : "Escrevendo…")) }));
      // O lacre que a pessoa escolheu na Loja aparece quando ela marca pronto.
      if (j.pronto && d.estado === "ativo" && window.rpgCosmeticos) card.append(window.rpgCosmeticos.selo(j.selo, 34));
      if (j.vidaMax) {
        const barra = el("div", { className: "barra-vida" });
        const s = el("span");
        s.style.width = Math.max(0, Math.min(100, (100 * j.vida) / j.vidaMax)) + "%";
        barra.append(s);
        card.append(barra);
      }
      return card;
    }));
    // Crônica: só acrescenta o que é novo
    const log = $("#grupo-log");
    const novas = d.mensagens.filter((m) => m.id > ultimaMensagem && !mensagensVistas.has(m.id));
    novas.forEach((m) => {
      mensagensVistas.add(m.id);
      const p = el("div", { className: "grupo-msg grupo-" + m.papel });
      if (m.papel === "jogador") p.append(el("strong", { textContent: m.nome + ": " }));
      p.append(el("span", { textContent: m.texto }));
      log.append(p);
      ultimaMensagem = Math.max(ultimaMensagem, m.id);
    });
    if (novas.length) log.scrollTop = log.scrollHeight;
    encenar(d);
    // Lobby da mesa x rodada
    const lobby = $("#grupo-preparo");
    const form = $("#grupo-acao");
    lobby.hidden = d.estado !== "lobby";
    form.hidden = d.estado !== "ativo";
    $("#grupo-fim").hidden = d.estado !== "encerrado";
    if (d.estado === "encerrado") $("#grupo-fim-texto").textContent = d.resultado === "vitoria" ? "Campanha concluída! Cada herói recebeu XP e Runas." : "A campanha terminou.";
    if (d.estado === "lobby") {
      const prontos = d.jogadores.filter((j) => j.estado === "aceito").length;
      $("#grupo-preparo-texto").textContent = d.anfitriao
        ? prontos + " jogador(es) na mesa. Comece quando o grupo estiver na call (mínimo 2)."
        : "Esperando o anfitrião começar a campanha.";
      $("#grupo-iniciar").hidden = !d.anfitriao;
      $("#grupo-convidar").hidden = !d.anfitriao;
    }
    if (d.estado === "ativo") {
      const texto = $("#grupo-texto");
      const pronto = d.minhaAcao.pronto;
      if (document.activeElement !== texto && !texto.dataset.sujo) texto.value = d.minhaAcao.texto || "";
      texto.disabled = pronto || d.narrando;
      $("#grupo-pronto").textContent = pronto ? "Desmarcar pronto" : "Marcar pronto";
      $("#grupo-pronto").classList.toggle("botao-secundario", pronto);
      const faltam = d.jogadores.filter((j) => j.estado === "aceito" && !j.pronto && (j.vida == null || j.vida > 0)).map((j) => j.nome || j.usuario);
      $("#grupo-status").textContent = d.narrando ? "O mestre está narrando a rodada…"
        : (faltam.length ? "Faltam: " + faltam.join(", ") + "." : "Todos prontos.");
      $("#grupo-narrar").hidden = !d.anfitriao || d.narrando || !d.jogadores.some((j) => j.pronto);
    }
  }

  // Dados da rodada: cada rolagem com a mesa de quem rolou, uma depois da outra, uma vez por navegador.
  async function encenar(d) {
    if (animando) return;
    const novas = (d.rolagens || []).filter((r) => r.mesa && !vistas().includes(r.id));
    if (!novas.length) return;
    animando = true;
    try {
      mesaModulo = mesaModulo || await import("/static/mesa/mesa-jogo.js?v=18");
      const host = $("#grupo-dados");
      host.replaceChildren();
      for (const r of novas.sort((a, b) => a.ordem - b.ordem)) {
        marcarVista(r.id);
        // O ritmo (Normal/Rápido) é de quem assiste: vem do perfil deste jogador.
        const ritmo = typeof visualDaMesa === "function" ? visualDaMesa().ritmo : undefined;
        await mesaModulo.jogarPedido(host, r.mesa, { ...(r.visual || {}), ritmo, semClique: true, titulo: r.nome, ator: r.nome });
      }
    } catch (erro) {
      console.warn("Mesa de dados não abriu:", erro);
    } finally {
      animando = false;
    }
  }

  // ------------------------------------------------------------------ ações
  $("#grupo-texto").addEventListener("input", () => { $("#grupo-texto").dataset.sujo = "1"; });
  // Trocar de frente vale na hora (sem marcar pronto): os outros veem onde você está.
  $("#grupo-frente").addEventListener("change", () => acao(async () => {
    if (!mesaAtual) return;
    const d = await api("/api/grupos/" + mesaAtual.id + "/acao", { method: "POST",
      body: JSON.stringify({ texto: $("#grupo-texto").value, pronto: false, frente: $("#grupo-frente").value }) });
    mesaAtual = d;
    renderizar(d);
  }));
  $("#grupo-acao").addEventListener("submit", (evento) => {
    evento.preventDefault();
    if (!mesaAtual) return;
    const pronto = !mesaAtual.minhaAcao.pronto;
    acao(async () => {
      $("#grupo-pronto").disabled = true;
      try {
        const d = await api("/api/grupos/" + mesaAtual.id + "/acao", { method: "POST",
          body: JSON.stringify({ texto: $("#grupo-texto").value, pronto, frente: $("#grupo-frente-caixa").hidden ? "" : $("#grupo-frente").value }) });
        delete $("#grupo-texto").dataset.sujo;
        if (d.rodada !== mesaAtual.rodada) $("#grupo-texto").value = "";
        mesaAtual = d;
        renderizar(d);
      } finally {
        $("#grupo-pronto").disabled = false;
      }
    });
  });
  $("#grupo-texto").addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && !evento.shiftKey) { evento.preventDefault(); $("#grupo-acao").requestSubmit(); }
  });
  $("#grupo-narrar").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar({
      titulo: "Narrar sem esperar todos?",
      texto: "O narrador conta a cena só com as ações de quem já está pronto. Quem não mandou ação fica parado neste turno.",
      confirmar: "Narrar agora",
      cancelar: "Esperar a mesa",
    });
    if (!ok) return;
    const d = await api("/api/grupos/" + mesaAtual.id + "/narrar", { method: "POST", body: "{}" });
    mesaAtual = d;
    renderizar(d);
  }));
  $("#grupo-iniciar").addEventListener("click", () => acao(async () => {
    $("#grupo-iniciar").disabled = true;
    try {
      const d = await api("/api/grupos/" + mesaAtual.id + "/iniciar", { method: "POST", body: "{}" });
      mesaAtual = d;
      renderizar(d);
    } finally {
      $("#grupo-iniciar").disabled = false;
    }
  }));
  $("#grupo-convidar").addEventListener("click", () => acao(async () => {
    const nome = window.prompt("Nome do jogador para convidar:");
    if (!nome) return;
    const d = await api("/api/grupos/" + mesaAtual.id + "/convidar", { method: "POST", body: JSON.stringify({ usuario: nome }) });
    mesaAtual = d;
    renderizar(d);
  }));
  $("#grupo-sair").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar({
      titulo: "Sair desta mesa?",
      texto: "Você não volta para esta campanha depois de sair.",
      confirmar: "Sair da mesa",
      cancelar: "Ficar na mesa",
    });
    if (!ok) return;
    await api("/api/grupos/" + mesaAtual.id + "/sair", { method: "POST", body: "{}" });
    $("#grupo-voltar").click();
  }));
  $("#grupo-voltar").addEventListener("click", () => {
    clearTimeout(espera);
    document.title = "RPG Multiverso";
    $("#grupo-mesa").hidden = true;
    mostrarLobby();
    if (window.irParaTela) irParaTela("grupo");
    carregar().catch((erro) => say(erro.message));
  });
  $("#grupo-fim-voltar").addEventListener("click", () => $("#grupo-voltar").click());
  $("#grupo-atualizar").addEventListener("click", () => mesaAtual && abrir(mesaAtual.id).catch((erro) => say(erro.message)));
  $("#tela-tab-grupo").addEventListener("click", () => carregar().catch((erro) => say(erro.message)));

  window.rpgGrupo = { carregar, personagens, abrir };
  if (typeof fichasAtuais !== "undefined" && Array.isArray(fichasAtuais)) personagens(fichasAtuais);
})();
