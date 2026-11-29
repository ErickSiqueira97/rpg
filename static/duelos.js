// Duelos por turnos, ranqueada e perfis. Usa api(), say() e mostrarLobby() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const RESULTADOS = { vitoria: "vitória", rendicao: "rendição", wo: "W.O." };
  const RARIDADES = { NORMAL: "Comum", RARA: "Rara", EPICA: "Épica", LENDARIA: "Lendária" };
  let dueloAtual = null;
  let espera = null;
  let fichasDuelo = [];
  let duelosLobby = [];
  let sagasLobby = [];
  let vigia = null;
  const limpo = (texto) => (typeof semEmoji === "function" ? semEmoji(texto) : String(texto || ""));

  function quando(segundos) {
    if (!segundos) return "";
    return new Date(segundos * 1000).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  }

  function el(tag, props, filhos) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    (filhos || []).forEach((f) => node.append(f));
    return node;
  }

  function opcoesPersonagem(select) {
    const atual = select.value;
    select.replaceChildren(...fichasDuelo.map((f) => el("option", { value: f.id, textContent: f.nome + " · nível " + (f.nivel || 1) })));
    if (fichasDuelo.some((f) => f.id === atual)) select.value = atual;
  }

  function personagens(fichas) {
    fichasDuelo = fichas || [];
    opcoesPersonagem($("#desafio-personagem"));
    opcoesPersonagem($("#ranqueada-personagem"));
  }

  // ------------------------------------------------------------------ lista
  async function carregar() {
    const [lista, ranq] = await Promise.all([api("/api/duelos"), api("/api/ranqueada")]);
    renderizarRanqueada(ranq);
    const ul = $("#duelos-lista");
    ul.replaceChildren();
    // Quem espera por você vem primeiro.
    const ordem = (d) => (d.suaVez || d.aguardandoAceite ? 0 : d.estado === "ativo" ? 1 : d.estado === "convite" ? 2 : 3);
    [...lista.duelos].sort((a, b) => ordem(a) - ordem(b)).forEach((d) => ul.append(cartaoDuelo(d)));
    $("#duelos-vazio").hidden = ul.childElementCount > 0;
    duelosLobby = lista.duelos;
    renderizarPendencias();
    vigiar();
    return lista;
  }

  // ------------------------------------------------------------ pendências
  function aventuras(sagas) {
    sagasLobby = (sagas || []).filter((s) => !s.vazia && (!s.objetivoStatus || s.objetivoStatus === "ativa" || s.objetivoStatus === "desviada"));
    renderizarPendencias();
  }

  function itemPendencia(texto, rotulo, acaoFn, destaque) {
    const li = el("li", { className: "pendencia" });
    if (destaque) li.dataset.destaque = "true";
    const p = el("p", { textContent: texto });
    const botao = el("button", { type: "button", className: destaque ? "botao-selo" : "botao-contorno", textContent: rotulo });
    botao.addEventListener("click", acaoFn);
    li.append(p, botao);
    return li;
  }

  function renderizarPendencias() {
    const vez = duelosLobby.filter((d) => d.suaVez);
    const convites = duelosLobby.filter((d) => d.aguardandoAceite);
    const lista = $("#pendencias-lista");
    lista.replaceChildren();
    vez.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        "Sua vez no duelo contra " + (ele.usuario || "?") + (ele.nome ? " (" + ele.nome + ")" : "") + " · prazo " + quando(d.prazo),
        "Jogar", () => abrir(d.id).catch((e) => say(e.message)), true,
      ));
    });
    convites.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        (ele.usuario || "Alguém") + " desafiou você para um duelo · responda até " + quando(d.prazo),
        "Ver convite", () => document.getElementById("sec-duelos").scrollIntoView({ behavior: "smooth" }), true,
      ));
    });
    const recente = sagasLobby[0];
    if (recente) {
      lista.append(itemPendencia(
        "Aventura em andamento: " + recente.titulo + (recente.personagemNome ? " · " + recente.personagemNome : ""),
        "Continuar", () => abrirSaga(recente.id).catch((e) => say(e.message)), false,
      ));
    }
    $("#pendencias").hidden = lista.childElementCount === 0;
    const urgentes = vez.length + convites.length;
    contador("duelos", urgentes, urgentes === 1 ? "1 duelo esperando você" : urgentes + " duelos esperando você");
    contador("aventuras", sagasLobby.length, sagasLobby.length + " em andamento");
    // Selo no botão Início das telas de jogo: lembra que há duelo esperando.
    ["#inicio", "#duelo-voltar"].forEach((sel) => {
      const botao = $(sel);
      if (!botao) return;
      botao.dataset.pendente = urgentes ? String(urgentes) : "";
      botao.setAttribute("aria-label", urgentes ? "Início, " + urgentes + " duelo(s) esperando você" : "Início");
    });
  }

  function contador(nome, valor, rotulo) {
    const span = document.querySelector('[data-contador="' + nome + '"]');
    if (!span) return;
    span.hidden = !valor;
    span.textContent = valor ? String(valor) : "";
    span.setAttribute("aria-label", rotulo);
    span.dataset.urgente = nome === "duelos" && valor ? "true" : "false";
  }

  // Com a página aberta e visível, confere os duelos a cada minuto (só lê; não gasta turno).
  function vigiar() {
    if (vigia) return;
    vigia = setInterval(() => {
      if (document.visibilityState !== "visible" || !token) return;
      if (!$("#duelo").hidden) return;
      carregar().catch(() => {});
    }, 60000);
  }

  function cartaoDuelo(d) {
    const eu = d.lutadores.find((f) => f.voce) || {};
    const ele = d.lutadores.find((f) => !f.voce) || {};
    const li = el("li", { className: "duelo-item" });
    li.dataset.estado = d.estado;
    if (d.suaVez || d.aguardandoAceite) li.dataset.atencao = "true";
    const titulo = el("p", { className: "duelo-oponente" });
    const nomeOponente = el("button", { type: "button", className: "link", textContent: ele.usuario || "?" });
    nomeOponente.addEventListener("click", () => perfil(ele.usuario));
    titulo.append((d.tipo === "ranqueado" ? "Ranqueado contra " : "Amistoso contra "), nomeOponente);
    if (ele.nome) titulo.append(" (" + ele.nome + ")");
    const estado = el("p", { className: "duelo-estado" });
    if (d.estado === "convite" && d.aguardandoAceite) estado.textContent = "Convite para você · responde até " + quando(d.prazo);
    else if (d.estado === "convite") estado.textContent = "Aguardando " + ele.usuario + " aceitar · até " + quando(d.prazo);
    else if (d.estado === "ativo") estado.textContent = (d.suaVez ? "Sua vez! " : "Vez de " + ele.usuario + " · ") + "prazo " + quando(d.prazo) + " · rodada " + d.rodada;
    else if (d.estado === "encerrado") estado.textContent = (d.voceVenceu ? "Vitória" : d.vencedor ? "Derrota" : "Encerrado") + (d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "");
    else estado.textContent = { recusado: "Recusado", cancelado: "Cancelado", expirado: "Convite expirou" }[d.estado] || d.estado;
    if (eu.nome && d.estado === "ativo") estado.textContent += " · " + eu.nome + " " + eu.vida + "/" + eu.vidaMax + " PV";
    li.append(titulo, estado);
    const acoes = el("div", { className: "duelo-acoes" });
    if (d.estado === "convite" && d.aguardandoAceite) {
      const sel = el("select");
      sel.setAttribute("aria-label", "Personagem para aceitar");
      opcoesPersonagem(sel);
      const aceitar = el("button", { type: "button", textContent: "Aceitar" });
      aceitar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: sel.value }) }), true, d.id));
      const recusar = el("button", { type: "button", className: "link", textContent: "Recusar" });
      recusar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/recusar", { method: "POST", body: "{}" })));
      acoes.append(sel, aceitar, recusar);
    } else if (d.estado === "convite") {
      const cancelar = el("button", { type: "button", className: "link", textContent: "Cancelar desafio" });
      cancelar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/recusar", { method: "POST", body: "{}" })));
      acoes.append(cancelar);
    } else if (d.estado === "ativo" || d.estado === "encerrado") {
      const abrirBtn = el("button", { type: "button", textContent: d.suaVez ? "Jogar" : "Abrir" });
      abrirBtn.addEventListener("click", () => abrir(d.id));
      acoes.append(abrirBtn);
    }
    li.append(acoes);
    return li;
  }

  async function acao(fn, abrirDepois, id) {
    try {
      const r = await fn();
      await carregar();
      if (abrirDepois) await abrir(id || r.id);
    } catch (error) {
      say(error.message);
    }
  }

  function renderizarRanqueada(r) {
    // Placa: divisão em destaque, gemas como medidor, temporada e prazo em nota.
    const placa = $("#ranqueada-resumo");
    const naDivisao = (5 - (r.gemasParaSubir || 5)) % 5;
    const gemas = el("span", { className: "gemas" });
    gemas.setAttribute("role", "img");
    gemas.setAttribute("aria-label", naDivisao + " de 5 gemas para a próxima divisão");
    gemas.textContent = "◆".repeat(naDivisao) + "◇".repeat(5 - naDivisao);
    const estado = el("p", { className: "ranq-estado" });
    if (r.duelo) {
      estado.textContent = "Duelo ranqueado em andamento. ";
      const abrirBtn = el("button", { type: "button", className: "link", textContent: "Abrir duelo" });
      abrirBtn.addEventListener("click", () => abrir(r.duelo).catch((e) => say(e.message)));
      estado.append(abrirBtn);
    } else if (r.naFila) {
      estado.textContent = "Na fila desde " + quando(r.filaDesde) + ": procurando adversário de divisão parecida.";
    } else {
      estado.textContent = "Fora da fila.";
    }
    placa.replaceChildren(
      el("p", { className: "ranq-divisao", textContent: r.divisao }),
      gemas,
      el("p", { className: "ranq-gemas", textContent: r.gemas + " gema(s) na temporada" + (r.gemasParaSubir ? " · faltam " + r.gemasParaSubir + " para subir" : "") }),
      el("p", { className: "ranq-temporada", textContent: r.temporada.nome + " · termina em " + quando(r.temporada.fim) }),
      estado,
    );
    $("#ranqueada-entrada").hidden = r.naFila || Boolean(r.duelo);
    $("#ranqueada-sair").hidden = !r.naFila;
    const ol = $("#ranqueada-ranking");
    ol.replaceChildren(...r.ranking.map((row) => el("li", { textContent: row.usuario + " — " + row.divisao + " · " + row.gemas + " gema(s)" })));
    if (!r.ranking.length) ol.append(el("li", { className: "muted", textContent: "Ninguém pontuou ainda nesta temporada." }));
  }

  $("#desafio-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const nome = $("#desafio-nome").value.trim();
    acao(async () => {
      const r = await api("/api/duelos", { method: "POST", body: JSON.stringify({ adversario: nome, personagemId: $("#desafio-personagem").value }) });
      $("#desafio-nome").value = "";
      say("Desafio enviado para " + nome + ".");
      return r;
    });
  });
  $("#ranqueada-entrar").addEventListener("click", () => acao(async () => {
    const r = await api("/api/ranqueada/fila", { method: "POST", body: JSON.stringify({ personagemId: $("#ranqueada-personagem").value }) });
    say(r.duelo ? "Adversário encontrado!" : "Você entrou na fila da ranqueada.");
    if (r.duelo) await abrir(r.duelo);
    return r;
  }));
  $("#ranqueada-sair").addEventListener("click", () => acao(() => api("/api/ranqueada/sair", { method: "POST", body: "{}" })));

  // ------------------------------------------------------------------ duelo
  async function abrir(id) {
    const d = await api("/api/duelos/" + id);
    dueloAtual = d;
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = false;
    renderizarDuelo(d);
    agendarEspera();
    $("#duelo-log").focus();
  }

  function renderizarDuelo(d) {
    const [a, b] = d.lutadores;
    $("#duelo-titulo").textContent = (a.nome || a.usuario) + " × " + (b.nome || b.usuario);
    let meta = (d.tipo === "ranqueado" ? "Ranqueado · faixa de nível " + d.faixa : "Amistoso") + " · rodada " + d.rodada;
    if (d.estado === "ativo") meta += d.suaVez ? " · Sua vez (até " + quando(d.prazo) + ")" : " · Vez do oponente (até " + quando(d.prazo) + ")";
    if (d.estado === "encerrado") meta += " · " + (d.voceVenceu ? "Vitória" : d.vencedor ? "Derrota" : "Encerrado") + (d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "");
    $("#duelo-meta").textContent = meta;
    const log = $("#duelo-log");
    log.replaceChildren();
    d.mensagens.forEach((m) => {
      const autor = m.assento === null || m.assento === undefined ? null : d.lutadores.find((f) => f.assento === m.assento);
      const p = el("p", { className: m.papel === "jogador" ? "jogador" : m.papel === "sistema" ? "sistema" : "narrador" });
      p.textContent = limpo(m.papel === "jogador" ? (autor ? autor.nome + ": " : "") + m.texto : m.texto);
      log.append(p);
    });
    log.scrollTop = log.scrollHeight;
    const ativo = d.estado === "ativo";
    $("#duelo-acao").hidden = !(ativo && d.suaVez);
    $("#duelo-render").hidden = !ativo;
    const aviso = $("#duelo-espera");
    aviso.hidden = !(ativo && !d.suaVez);
    aviso.textContent = "Aguardando a jogada do oponente. Você pode fechar e voltar depois: o duelo fica salvo.";
    const painel = $("#duelo-lutadores");
    painel.replaceChildren(...d.lutadores.map(cartaoLutador));
  }

  function cartaoLutador(f) {
    const card = el("article", { className: "lutador" });
    card.dataset.voce = f.voce ? "true" : "false";
    const fig = el("figure", { className: "retrato retrato-pequeno" });
    if (window.rpgRetrato && f.nome) rpgRetrato.mostrar(fig, f.retrato || null, { nome: f.nome, racaId: f.racaId, classeId: f.classeId });
    const nome = el("h3", { textContent: (f.nome || "?") + (f.voce ? " (você)" : "") });
    const dono = el("button", { type: "button", className: "link", textContent: f.usuario });
    dono.addEventListener("click", () => perfil(f.usuario));
    const info = el("p", { className: "muted", textContent: "Nível " + (f.nivel || "?") + " · CA " + (f.ca || "?") });
    const vida = Number(f.vida || 0), max = Math.max(1, Number(f.vidaMax || 1));
    const linha = el("p", { textContent: "Vida " + vida + "/" + max + (f.peMax ? " · PE " + f.pe + "/" + f.peMax : "") });
    const barra = el("div", { className: "barra-vida" });
    barra.setAttribute("role", "meter");
    barra.setAttribute("aria-label", "Vida de " + (f.nome || ""));
    barra.setAttribute("aria-valuemin", "0");
    barra.setAttribute("aria-valuemax", String(max));
    barra.setAttribute("aria-valuenow", String(vida));
    const cheio = el("span");
    cheio.style.width = Math.max(0, Math.min(100, (vida / max) * 100)) + "%";
    barra.append(cheio);
    card.append(fig, nome, el("p", {}, [dono]), info, linha, barra);
    return card;
  }

  function agendarEspera() {
    clearTimeout(espera);
    if (!dueloAtual || dueloAtual.estado !== "ativo" || dueloAtual.suaVez || $("#duelo").hidden) return;
    espera = setTimeout(async () => {
      try {
        const d = await api("/api/duelos/" + dueloAtual.id);
        dueloAtual = d;
        renderizarDuelo(d);
      } catch (error) { /* tenta de novo no próximo ciclo */ }
      agendarEspera();
    }, 20000);
  }

  $("#duelo-acao").addEventListener("submit", async (event) => {
    event.preventDefault();
    const texto = $("#duelo-texto").value.trim();
    if (!texto || !dueloAtual) return say("Escreva sua jogada.");
    const botao = event.target.querySelector("button[type=submit]");
    botao.disabled = true;
    const narrando = el("p", { className: "narrando", textContent: "Narrando…" });
    $("#duelo-log").append(narrando);
    try {
      const d = await api("/api/duelos/" + dueloAtual.id + "/turno", { method: "POST", body: JSON.stringify({ texto }) });
      $("#duelo-texto").value = "";
      dueloAtual = d;
      renderizarDuelo(d);
      agendarEspera();
    } catch (error) {
      narrando.remove();
      say(error.message);
    } finally {
      botao.disabled = false;
    }
  });
  $("#duelo-render").addEventListener("click", async () => {
    if (!dueloAtual || !window.confirm("Render-se encerra o duelo com derrota. Confirmar?")) return;
    try {
      dueloAtual = await api("/api/duelos/" + dueloAtual.id + "/render", { method: "POST", body: "{}" });
      renderizarDuelo(dueloAtual);
    } catch (error) {
      say(error.message);
    }
  });
  $("#duelo-voltar").addEventListener("click", () => {
    clearTimeout(espera);
    mostrarLobby();
    carregar().catch((error) => say(error.message));
  });
  $("#duelo-atualizar").addEventListener("click", () => dueloAtual && abrir(dueloAtual.id).catch((error) => say(error.message)));

  // ----------------------------------------------------------------- perfis
  function numeros(dl, pares) {
    dl.replaceChildren();
    pares.forEach(([rotulo, valor]) => dl.append(el("dt", { textContent: rotulo }), el("dd", { textContent: String(valor) })));
  }

  async function perfil(usuario) {
    try {
      const p = await api(usuario ? "/api/perfil/" + encodeURIComponent(usuario) : "/api/perfil");
      const dialog = $("#perfil-dialog");
      dialog.dataset.moldura = p.moldura || "simples";
      $("#perfil-nome").textContent = p.usuario;
      $("#perfil-titulo").textContent = p.titulo || "Sem título";
      $("#perfil-bio").textContent = p.bio || (p.voce ? "Escreva uma bio no fim desta página." : "");
      const primeiro = (p.personagens || [])[0];
      const fig = $("#perfil-retrato");
      if (window.rpgRetrato && primeiro) rpgRetrato.mostrar(fig, primeiro.retrato || null, { nome: primeiro.nome, racaId: primeiro.racaId, classeId: primeiro.classeId });
      else fig.replaceChildren();
      const e = p.estatisticas;
      numeros($("#perfil-estatisticas"), [
        ["Membro desde", new Date(p.membroDesde * 1000).toLocaleDateString("pt-BR")],
        ["Missões concluídas", e.missoesConcluidas],
        ["Duelos", e.duelos + " (" + e.vitorias + " V · " + e.derrotas + " D)"],
        ["Ranqueada", p.ranqueada.temporada + " · " + p.ranqueada.divisao + " · " + p.ranqueada.gemas + " gema(s)"],
        ["Dias seguidos", e.diasSeguidos + " (melhor: " + e.melhorSequencia + ")"],
      ]);
      const conquistas = $("#perfil-conquistas");
      conquistas.replaceChildren(...p.conquistas.map((a) => {
        const li = el("li", { className: "conquista" });
        li.dataset.raridade = a.raridade;
        li.dataset.desbloqueada = a.desbloqueada ? "true" : "false";
        li.append(
          el("strong", { textContent: a.titulo }),
          el("span", { className: "conquista-raridade", textContent: RARIDADES[a.raridade] || a.raridade }),
          el("small", { textContent: a.descricao + (a.desbloqueada ? " · " + quando(a.em) : " · " + a.progresso + "/" + a.alvo) }),
        );
        return li;
      }));
      const lista = $("#perfil-personagens");
      lista.replaceChildren(...(p.personagens || []).map((c) => {
        const botao = el("button", { type: "button", className: "link", textContent: c.nome + " · " + c.arquetipo + " · nível " + c.nivel });
        botao.addEventListener("click", () => perfilPersonagem(c.id));
        return el("li", {}, [botao]);
      }));
      const form = $("#perfil-editar");
      form.hidden = !p.voce;
      if (p.voce && p.opcoes) {
        $("#perfil-campo-titulo").replaceChildren(el("option", { value: "", textContent: "Sem título" }), ...p.opcoes.titulos.map((t) => el("option", { value: t.id, textContent: t.titulo })));
        $("#perfil-campo-titulo").value = p.tituloId || "";
        const nomes = { simples: "Simples", ouro: "Dourada (5 conquistas)", carmim: "Carmim (vitória ranqueada)" };
        $("#perfil-campo-moldura").replaceChildren(...p.opcoes.molduras.map((m) => el("option", { value: m, textContent: nomes[m] || m })));
        $("#perfil-campo-moldura").value = p.moldura;
        $("#perfil-campo-bio").value = p.bio || "";
      }
      if (!dialog.open) dialog.showModal();
    } catch (error) {
      say(error.message);
    }
  }

  async function perfilPersonagem(id) {
    try {
      const c = await api("/api/personagens/" + id + "/perfil");
      $("#pp-nome").textContent = c.nome;
      $("#pp-identidade").textContent = [c.arquetipo, c.subclasse, "nível " + c.nivel].filter(Boolean).join(" · ");
      $("#pp-conceito").textContent = c.conceito || "";
      $("#pp-dono").textContent = "Jogador: " + c.dono;
      $("#pp-dono").onclick = () => { $("#personagem-perfil-dialog").close(); perfil(c.dono); };
      if (window.rpgRetrato) rpgRetrato.mostrar($("#pp-retrato"), c.retrato || null, { nome: c.nome, racaId: c.racaId, classeId: c.classeId });
      const e = c.estatisticas;
      numeros($("#pp-estatisticas"), [
        ["Missões concluídas", e.missoesConcluidas + (e.semLuta ? " (" + e.semLuta + " sem lutar)" : "")],
        ["Duelos", e.duelos + " (" + e.vitorias + " V · " + e.derrotas + " D)"],
        ["Vitórias ranqueadas", e.vitoriasRanqueadas],
      ]);
      const dialog = $("#personagem-perfil-dialog");
      if (!dialog.open) dialog.showModal();
    } catch (error) {
      say(error.message);
    }
  }

  $("#perfil-editar").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/api/perfil", {
        method: "POST",
        body: JSON.stringify({ titulo: $("#perfil-campo-titulo").value || null, moldura: $("#perfil-campo-moldura").value, bio: $("#perfil-campo-bio").value }),
      });
      say("Perfil salvo.");
      await perfil();
    } catch (error) {
      say(error.message);
    }
  });
  $("#abrir-perfil").addEventListener("click", () => perfil());
  $("#perfil-fechar").addEventListener("click", () => $("#perfil-dialog").close());
  $("#pp-fechar").addEventListener("click", () => $("#personagem-perfil-dialog").close());

  window.rpgDuelos = { carregar, personagens, abrir, perfil, perfilPersonagem, aventuras };
  // Se as fichas já chegaram antes deste script, preenche as escolhas agora.
  if (typeof fichasAtuais !== "undefined" && Array.isArray(fichasAtuais)) personagens(fichasAtuais);
})();
