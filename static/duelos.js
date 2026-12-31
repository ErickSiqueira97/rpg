// Duelos por turnos, ranqueada e perfis. Usa api(), say() e mostrarLobby() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const RESULTADOS = { vitoria: "nocaute", rendicao: "rendição", wo: "W.O. (prazo do turno esgotado)" };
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
    select.replaceChildren(...fichasDuelo.map((f) => el("option", { value: f.id, textContent: (f.rotulo || f.nome) + " · nível " + (f.nivel || 1) })));
    if (fichasDuelo.some((f) => f.id === atual)) select.value = atual;
    if (window.rpgSelecaoUnica) window.rpgSelecaoUnica(select);
  }

  function personagens(fichas) {
    fichasDuelo = fichas || [];
    opcoesPersonagem($("#desafio-personagem"));
    opcoesPersonagem($("#ranqueada-personagem"));
  }

  // ------------------------------------------------------------------ lista
  // Até a primeira lista chegar, "Seus duelos" mostra "Abrindo os duelos…" e o resumo da Ranqueada, "Abrindo a
  // ranqueada…" (index.html, cartão 165); o "Nenhum duelo ainda" fica escondido: ele só aparece depois que a lista
  // veio vazia de verdade. Se a primeira carga falhar, os avisos saem sem afirmar vazio nenhum; o toque na aba e o
  // vigia tentam de novo.
  async function carregar() {
    const abrindo = $("#duelos-abrindo");
    const [lista, ranq, eu] = await Promise.all([api("/api/duelos"), api("/api/ranqueada"), api("/api/rankings/eu").catch(() => null)])
      .catch((erro) => {
        if (abrindo && !abrindo.hidden) {
          abrindo.hidden = true;
          const curto = $("#ranqueada-resumo-curto"); // o resumo da Ranqueada também nasce com "Abrindo a ranqueada…"
          if (curto) curto.textContent = "";
        }
        throw erro;
      });
    if (abrindo) abrindo.hidden = true;
    renderizarRanqueada(ranq, eu);
    resumoTreino();
    const ul = $("#duelos-lista");
    ul.replaceChildren();
    // UX5-04 (L4): "Sua vez" e os convites para você ficam no topo, numa faixa que rola para o lado, com
    // Aceitar e Recusar à vista sem rolar a página; o resto fica em "Seus duelos".
    const esperando = (d) => d.suaVez || d.aguardandoAceite;
    const agora = lista.duelos.filter(esperando);
    $("#duelos-agora-lista").replaceChildren(...agora.map(cartaoDuelo));
    $("#duelos-agora").hidden = !agora.length;
    const ordem = (d) => (d.estado === "ativo" ? 1 : d.estado === "convite" ? 2 : 3);
    [...lista.duelos].filter((d) => !esperando(d)).sort((a, b) => ordem(a) - ordem(b)).forEach((d) => ul.append(cartaoDuelo(d)));
    $("#duelos-vazio").hidden = ul.childElementCount > 0 || agora.length > 0;
    duelosLobby = lista.duelos;
    renderizarRecentes(lista.duelos);
    renderizarPendencias();
    vigiar();
    carregarTreino().catch(() => { /* o cartão do treino segue com "Treinar" */ });
    return lista;
  }

  // Adversários recentes: preenchem o "Desafiar um jogador" com um toque (os mais novos primeiro).
  function renderizarRecentes(duelos) {
    const ul = $("#desafio-recentes-lista");
    if (!ul) return;
    ul.replaceChildren();
    const vistos = new Set();
    [...(duelos || [])].sort((a, b) => (b.atualizadoEm || b.criadoEm || 0) - (a.atualizadoEm || a.criadoEm || 0)).forEach((d) => {
      const ele = (d.lutadores || []).find((f) => !f.voce) || {};
      const usuario = ele.usuario;
      if (!usuario || vistos.has(usuario) || vistos.size >= 6) return;
      vistos.add(usuario);
      const li = el("li");
      const b = el("button", { type: "button", className: "botao-secundario desafio-recente", textContent: usuario });
      b.setAttribute("aria-label", "Desafiar " + usuario + " de novo");
      b.addEventListener("click", () => { const campo = $("#desafio-nome"); campo.value = usuario; campo.focus(); });
      li.append(b);
      ul.append(li);
    });
    $("#desafio-recentes-vazio").hidden = vistos.size > 0;
    sugerirRivais([...vistos]);
  }

  // Rival como busca com sugestões: adversários recentes e amigos no datalist do campo.
  async function sugerirRivais(recentes) {
    const lista = $("#desafio-sugestoes");
    if (!lista) return;
    let amigos = [];
    if (window.rpgAmigos && rpgAmigos.paraConvite) {
      try { amigos = (await rpgAmigos.paraConvite()).map((a) => a.usuario).filter(Boolean); } catch (e) { amigos = []; }
    }
    const nomes = [...new Set([...(recentes || []), ...amigos])];
    lista.replaceChildren(...nomes.map((nome) => el("option", { value: nome })));
  }

  // ------------------------------------------------------------ pendências
  function aventuras(sagas) {
    sagasLobby = (sagas || []).filter((s) => !s.vazia && (!s.objetivoStatus || s.objetivoStatus === "ativa" || s.objetivoStatus === "desviada"));
    renderizarPendencias();
  }

  function itemPendencia(texto, rotulo, acaoFn, destaque) {
    const li = el("li", { className: "pendencia" });
    if (destaque) li.dataset.destaque = "true";
    const p = el("p", { textContent: texto, title: texto });
    const botao = el("button", { type: "button", className: destaque ? "botao-selo" : "botao-contorno", textContent: rotulo });
    botao.addEventListener("click", acaoFn);
    li.append(p, botao);
    return li;
  }

  // Sino do topo (UX5-02, R6): sua vez e convites (duelo, grupo e amizade) numa lista só, com badge.
  // O lobby fica só com o card de retomada.
  function irPara(tela) { return () => { $("#avisos").open = false; if (window.irParaTela) window.irParaTela(tela); }; }
  function renderizarSino() {
    const lista = $("#avisos-lista");
    if (!lista) return;
    // Eventos no ar (app/eventos.py; desenho do Erick, 21/12): a lista mora aqui, no painel do sino — cada
    // MISSÃO do evento com nome, chamada, prazo e o "Entrar no portal" (o evento pode ter mais de uma: a
    // missão solo e a mesa, como o cervo e o Krampus no Grimdale); eles entram na conta do selo e o sino
    // pulsa (a classe com-evento, posta pelo app.js). Sem evento no ar, a seção some e o sino fica quieto.
    // Cartão 168 (auditoria 141-A10): o selo conta as ENTRADAS do painel, uma por missão. Antes somava os
    // eventos (o Grimdale contava 1) e o painel desenhava as 2 missões dele: selo 1 com 2 itens.
    const eventos = (window.rpgEventosNoAr || []).filter((e) => e && e.missaoId);
    const entradasEvento = eventos.flatMap((e) => ((e.missoes && e.missoes.length) ? e.missoes : [{ id: e.missaoId, titulo: "" }])
      .map((m, i) => ({ evento: e, missao: m, primeira: i === 0 })));
    const secaoEventos = $("#avisos-eventos");
    const listaEventos = $("#avisos-eventos-lista");
    // Cartão 301: o evento aparece uma vez só. A 1ª entrada levava a chamada do evento ("Grimdale · Participe do evento
    // de Natal") e a 2ª o nome da mesa ("Grimdale · Os Sinos da Noite Longa"): o sino dizia "1 evento no ar" e a lista
    // parecia ter dois. Agora o evento é uma linha de cabeçalho (nome, chamada, prazo) e cada missão dele, uma entrada
    // com o próprio nome e o botão do portal. O selo segue contando as entradas (cartão 168).
    if (secaoEventos && listaEventos) {
      listaEventos.replaceChildren(...entradasEvento.flatMap(({ evento: e, missao: m, primeira }) => {
        const entrada = itemPendencia(m.titulo || e.chamada, "Entrar no portal",
          () => { $("#avisos").open = false; irParaAventuras(m.id); }, true);
        if (!primeira) return [entrada];
        const cabeca = el("li", { className: "avisos-evento", textContent: [e.titulo, e.chamada, e.ate].filter(Boolean).join(" · ") });
        return [cabeca, entrada];
      }));
      secaoEventos.hidden = !entradasEvento.length;
    }
    const vez = duelosLobby.filter((d) => d.suaVez);
    const convites = duelosLobby.filter((d) => d.aguardandoAceite);
    lista.replaceChildren();
    vez.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        "Sua vez no duelo contra " + (ele.nome || "um herói") + " · prazo " + quando(d.prazo),
        "Jogar", () => { $("#avisos").open = false; abrir(d.id).catch((e) => say(e.message)); }, true,
      ));
    });
    convites.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        (ele.nome || "Um herói") + " desafiou você para um duelo · responda até " + quando(d.prazo),
        "Ver convite", irPara("duelos"), true,
      ));
    });
    const numero = (nome) => Number((document.querySelector('[data-contador="' + nome + '"]') || {}).textContent || 0) || 0;
    const grupo = numero("grupo");
    if (grupo) lista.append(itemPendencia(grupo === 1 ? "1 mesa de grupo espera você" : grupo + " mesas de grupo esperam você", "Ver", () => { $("#avisos").open = false; irParaAventuras(null, "andamento"); }, false));
    const amigos = numero("amigos");
    if (amigos) lista.append(itemPendencia(amigos === 1 ? "1 pedido de amizade" : amigos + " pedidos de amizade", "Ver", irPara("amigos"), false));
    const total = vez.length + convites.length + grupo + amigos + entradasEvento.length;
    const badge = $("#avisos-contador");
    badge.hidden = !total;
    badge.textContent = total ? String(total) : "";
    $("#avisos-vazio").hidden = total > 0;
    // Cartão 106 (M20-D4): com mais de 2 pendências o sino agrega e os ícones do menu ficam sem selo.
    const abas = document.querySelector(".lobby-abas");
    if (abas) abas.dataset.agregado = String(total > 2);
    const rotuloEventos = (eventos.length === 1 ? "1 evento no ar" : eventos.length + " eventos no ar")
      + (entradasEvento.length > eventos.length ? ", " + entradasEvento.length + " missões" : "");
    $("#avisos-sino").setAttribute("aria-label",
      total ? "Avisos: " + total + " por resolver" + (eventos.length ? " (" + rotuloEventos + ")" : "") : "Avisos: nenhum");
  }
  window.rpgRenderizarSino = renderizarSino;
  ["grupo", "amigos"].forEach((nome) => {
    const span = document.querySelector('[data-contador="' + nome + '"]');
    if (span && typeof MutationObserver === "function") new MutationObserver(() => { renderizarSino(); contarAventurasNaAba(); }).observe(span, { childList: true, characterData: true, subtree: true });
  });

  function renderizarPendencias() {
    const vez = duelosLobby.filter((d) => d.suaVez);
    const convites = duelosLobby.filter((d) => d.aguardandoAceite);
    const lista = $("#pendencias-lista");
    lista.replaceChildren();
    renderizarSino();
    // Redesenho de Heróis (19/12): o cartão de retomada ("Continuar") saiu do topo de Heróis. Ele abria a missão
    // direto, pulando o painel; o que está em andamento mora em Aventuras › Em andamento, com o ponto na aba.
    $("#pendencias").hidden = lista.childElementCount === 0;
    const urgentes = vez.length + convites.length;
    contador("duelos", urgentes, urgentes === 1 ? "1 duelo esperando você" : urgentes + " duelos esperando você", convites.length > 0);
    contador("aventuras", sagasLobby.length, sagasLobby.length + " em andamento");
    contarAventurasNaAba();
    // Selo no botão Início das telas de jogo: lembra que há duelo esperando.
    ["#inicio", "#duelo-voltar"].forEach((sel) => {
      const botao = $(sel);
      if (!botao) return;
      botao.dataset.pendente = urgentes ? String(urgentes) : "";
      botao.setAttribute("aria-label", urgentes ? "Início, " + urgentes + (urgentes === 1 ? " duelo esperando" : " duelos esperando") + " você" : "Início");
    });
  }

  // Aba Aventuras: mesa esperando você (convite ou a sua vez) é ação sua e mostra o número; sem isso, só o ponto.
  function contarAventurasNaAba() {
    const mesas = Number((document.querySelector('[data-contador="grupo"]') || {}).textContent || 0) || 0;
    // O convite de mesa já fica vermelho em Amigos; aqui a mesa esperando é ponto neutro (M20-D4).
    contador("aventuras", mesas || sagasLobby.length, mesas ? mesas + (mesas === 1 ? " mesa esperando" : " mesas esperando") + " você" : sagasLobby.length + " em andamento");
  }

  function contador(nome, valor, rotulo, urgente) {
    const span = document.querySelector('[data-contador="' + nome + '"]');
    if (!span) return;
    span.hidden = !valor;
    span.textContent = valor ? String(valor) : "";
    span.setAttribute("aria-label", rotulo);
    // Cartão 106 (M20-D4): cheio (carmim) só para convite esperando resposta; o resto é ponto neutro.
    span.dataset.urgente = urgente && valor ? "true" : "false";
  }

  // Fase 4 (T, duelo ao vivo): abrir a aba Duelos confere a lista na hora. Antes, com a página já aberta, um
  // convite novo só aparecia na próxima volta do vigia (até 1 minuto), mesmo trocando de aba.
  // No máximo uma conferência por segundo; o pedido que cai dentro desse 1 s fica para o fim dele (um só), em vez de
  // ser descartado — descartado, quem saía e voltava rápido à aba ficava até 1 minuto sem ver o convite novo.
  let conferidoEm = 0;
  let conferenciaAdiada = null;
  function conferirDuelos() {
    if (!token) return;
    conferidoEm = Date.now();
    carregar().catch(() => {});
  }
  document.querySelector("#tela-tab-duelos")?.addEventListener("click", () => {
    if (!token) return;
    const falta = 1000 - (Date.now() - conferidoEm);
    if (falta <= 0) { conferirDuelos(); return; }
    if (!conferenciaAdiada) conferenciaAdiada = setTimeout(() => { conferenciaAdiada = null; conferirDuelos(); }, falta);
  });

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
    // Auditoria de UX (A10): o oponente pelo nome do herói ("Amistoso contra Taro"), sem o login entre parênteses.
    // O toque ainda abre o perfil da conta; só o texto deixa de mostrar o identificador.
    const nomeOponente = el("button", { type: "button", className: "link", textContent: ele.nome || "um herói" });
    nomeOponente.setAttribute("aria-label", "Ver o perfil de " + (ele.nome || "quem desafia"));
    nomeOponente.addEventListener("click", () => perfil(ele.usuario));
    titulo.append((d.tipo === "ranqueado" ? "Ranqueado contra " : "Amistoso contra "), nomeOponente);
    const estado = el("p", { className: "duelo-estado" });
    if (d.estado === "convite" && d.aguardandoAceite) estado.textContent = "Convite para você · responde até " + quando(d.prazo);
    else if (d.estado === "convite") estado.textContent = "Aguardando " + (ele.nome || "o oponente") + " aceitar · até " + quando(d.prazo);
    else if (d.estado === "ativo") estado.textContent = (d.suaVez ? "Sua vez! " : (ele.nome ? "Vez de " + ele.nome : "Vez do oponente") + " · ") + "prazo " + quando(d.prazo) + " · rodada " + d.rodada;
    else if (d.estado === "encerrado") estado.textContent = (d.voceVenceu ? "Vitória" : d.vencedor ? "Derrota" : "Encerrado") + (d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "");
    else estado.textContent = { recusado: "Recusado", cancelado: "Cancelado", expirado: "Convite expirou" }[d.estado] || d.estado;
    if (eu.nome && d.estado === "ativo") estado.textContent += " · " + eu.nome + " " + eu.vida + "/" + eu.vidaMax + " PV";
    li.append(titulo, estado);
    const acoes = el("div", { className: "duelo-acoes" });
    if (d.estado === "convite" && d.aguardandoAceite) {
      const sel = el("select");
      sel.setAttribute("aria-label", "Personagem para aceitar");
      opcoesPersonagem(sel);
      const aceitar = el("button", { type: "button", className: "botao-selo", textContent: "Aceitar" });
      aceitar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: sel.value }) }), true, d.id));
      const recusar = el("button", { type: "button", className: "botao-contorno", textContent: "Recusar" });
      recusar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/recusar", { method: "POST", body: "{}" })));
      acoes.append(sel, aceitar, recusar);
    } else if (d.estado === "convite") {
      const cancelar = el("button", { type: "button", className: "botao-contorno", textContent: "Cancelar desafio" });
      cancelar.addEventListener("click", () => acao(() => api("/api/duelos/" + d.id + "/recusar", { method: "POST", body: "{}" })));
      acoes.append(cancelar);
    } else if (d.estado === "ativo" || d.estado === "encerrado") {
      const abrirBtn = el("button", { type: "button", className: d.suaVez ? "botao-selo" : "botao-contorno", textContent: d.suaVez ? "Jogar" : "Abrir" });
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

  // Placa da Ranqueada: a liga da temporada (nome da posição, Fragmentos e escudos), lida de /api/rankings/eu.
  // A fila de duelo ranqueado continua a mesma; o ranking completo mora na aba Rankings.
  function renderizarRanqueada(r, eu) {
    const placa = $("#ranqueada-resumo");
    const liga = eu && eu.liga;
    const filhos = [];
    if (liga) {
      const total = liga.fragmentosPorDivisao || 0;
      const barra = el("span", { className: "gemas" });
      barra.setAttribute("role", "img");
      barra.setAttribute("aria-label", total ? liga.fragmentos + " de " + total + " Fragmentos na divisão" : liga.fragmentos + " Fragmentos de Lenda");
      barra.replaceChildren(...Array.from({ length: total || 1 }, (_, i) => {
        const g = el("span", { className: "gema" });
        if (!total || i < liga.fragmentos) g.dataset.cheia = "";
        return g;
      }));
      const escudos = liga.escudos === 1 ? "1 escudo" : liga.escudos + " escudos";
      filhos.push(
        el("p", { className: "ranq-divisao", textContent: liga.posicaoNome }),
        barra,
        el("p", { className: "ranq-gemas", textContent: (liga.faltam == null ? liga.fragmentos + " Fragmentos" : (liga.faltam === 1 ? "falta 1 Fragmento" : "faltam " + liga.faltam + " Fragmentos")) + " · " + escudos }),
        el("p", { className: "ranq-temporada", textContent: eu.temporada.nome + " · " + (eu.temporada.diasRestantes === 1 ? "falta 1 dia" : "faltam " + eu.temporada.diasRestantes + " dias") }),
      );
    } else {
      filhos.push(el("p", { className: "ranq-divisao", textContent: "Liga ainda não começou" }),
        el("p", { className: "ranq-temporada", textContent: "Os rankings de nível, poder, conquistas, bestiário e duelos já valem." }));
    }
    const estado = el("p", { className: "ranq-estado" });
    if (r.duelo) {
      estado.textContent = "Duelo ranqueado em andamento. ";
      const abrirBtn = el("button", { type: "button", className: "botao-contorno", textContent: "Abrir duelo" });
      abrirBtn.addEventListener("click", () => abrir(r.duelo).catch((e) => say(e.message)));
      estado.append(abrirBtn);
    } else if (r.naFila) {
      // Fase 1d: duelo ranqueado com a sua ficha real; a fila começa com ±1 nível e abre com a espera.
      const n = r.janelaNivel;
      estado.textContent = "Na fila desde " + quando(r.filaDesde) + ": procurando adversário parecido"
        + (n == null ? "." : n >= 20 ? ", de qualquer nível." : ", até " + n + (n === 1 ? " nível" : " níveis") + " de diferença (abre com a espera).");
    } else {
      estado.textContent = "Fora da fila de duelo ranqueado.";
    }
    filhos.push(estado);
    placa.replaceChildren(...filhos);
    // Resumo na cara do cartão fechado da Ranqueada: o posto e o que falta (ou o estado da fila/do duelo).
    const curto = $("#ranqueada-resumo-curto");
    if (curto) {
      curto.textContent = r.duelo ? "Duelo ranqueado em andamento"
        : r.naFila ? "Na fila da ranqueada"
        : liga ? liga.posicaoNome + " · " + (liga.faltam == null ? liga.fragmentos + " Fragmentos" : liga.faltam === 1 ? "falta 1 Fragmento" : "faltam " + liga.faltam + " Fragmentos")
        : "A liga ainda não começou";
    }
    $("#ranqueada-entrada").hidden = r.naFila || Boolean(r.duelo);
    $("#ranqueada-sair").hidden = !r.naFila;
  }
  $("#ranqueada-painel").addEventListener("click", () => window.rpgRankings && window.rpgRankings.abrirPainel());

  // Cartões de modo (21/12, ordem do Erick): Duelos segue o padrão das missões — a grade mostra um cartão por
  // modo, com a pintura e o resumo na cara; apertou, o cartão abre com animação e mostra o formulário inteiro,
  // sem "ver mais". Um aberto por vez: abrir um fecha o que estava aberto; tocar no aberto fecha. Modo novo
  // que chegar (mata-mata, equipe, duelo por link) entra como cartão novo na grade, sem redesenho.
  function modosEmCartoes() {
    const cartoes = [...document.querySelectorAll("#duelos .duelo-modo")];
    const grade = document.querySelector("#duelos .duelos-acoes");
    const semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const definir = (cartao, aberto) => {
      const corpo = cartao.querySelector(".duelo-modo-corpo");
      cartao.querySelector(".duelo-modo-botao").setAttribute("aria-expanded", aberto ? "true" : "false");
      if (aberto) {
        corpo.hidden = false;
        corpo.removeAttribute("inert");
        // Dois quadros: o primeiro tira o hidden com a grade em 0, o segundo abre — é o que faz a animação correr.
        requestAnimationFrame(() => requestAnimationFrame(() => { cartao.dataset.dueloAberto = "true"; }));
      } else {
        cartao.dataset.dueloAberto = "false";
        corpo.setAttribute("inert", "");
        // Ao fim da animação de fechar, o corpo sai do fluxo (hidden): só recolhido, ele contaria na página.
        if (semMovimento) corpo.hidden = true;
        else setTimeout(() => { if (cartao.dataset.dueloAberto !== "true") corpo.hidden = true; }, 420);
      }
    };
    cartoes.forEach((cartao) => {
      definir(cartao, false);
      cartao.querySelector(".duelo-modo-botao").addEventListener("click", () => {
        const vaiAbrir = cartao.dataset.dueloAberto !== "true";
        cartoes.forEach((c) => definir(c, c === cartao && vaiAbrir));
        // Cartão 210: o cartão aberto sobe para o topo, com o botão principal (Treinar, Desafiar) à vista sem rolar.
        // Dois quadros, depois do definir: no computador o cartão aberto muda de linha na grade.
        if (vaiAbrir) requestAnimationFrame(() => requestAnimationFrame(() => cartao.scrollIntoView({ block: "start", behavior: semMovimento ? "auto" : "smooth" })));
        if (grade) grade.dataset.temAberto = cartoes.some((c) => c.dataset.dueloAberto === "true") ? "true" : "false";
        resumoTreino();
      });
    });
  }

  // Resumo do Treino na cara do cartão fechado: a configuração atual (herói, nível, dificuldade e oponente).
  function resumoTreino() {
    const curto = $("#treino-resumo-curto");
    if (!curto) return;
    const texto = (sel) => { const s = $(sel); return s && s.selectedIndex >= 0 ? s.options[s.selectedIndex].textContent : ""; };
    const heroi = ($("#treino-heroi")?.textContent || "").trim();
    curto.textContent = [heroi.startsWith("Com ") ? heroi : "", "Nível " + ($("#treino-nivel")?.value || ""), texto("#treino-dif"), texto("#treino-tipo")].filter(Boolean).join(" · ");
  }
  ["#treino-nivel", "#treino-dif", "#treino-tipo"].forEach((sel) => $(sel)?.addEventListener("change", resumoTreino));
  resumoTreino();

  // Seletor segmentado genérico (L4): segue exportado para outras telas; os modos de Duelos viraram cartões.
  function seletorDeModos(tablist, host) {
    const abas = [...tablist.querySelectorAll("[role=tab]")];
    const escolher = (aba, focar) => {
      abas.forEach((a) => { const sim = a === aba; a.setAttribute("aria-selected", sim ? "true" : "false"); a.tabIndex = sim ? 0 : -1; });
      host.dataset.modo = aba.dataset.modo;
      if (focar) aba.focus();
    };
    abas.forEach((aba, i) => {
      aba.addEventListener("click", () => escolher(aba));
      aba.addEventListener("keydown", (e) => {
        const passo = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!passo) return;
        e.preventDefault();
        escolher(abas[(i + passo + abas.length) % abas.length], true);
      });
    });
    return (modo) => { const aba = abas.find((a) => a.dataset.modo === modo); if (aba) escolher(aba); };
  }
  window.rpgSeletorDeModos = seletorDeModos;
  modosEmCartoes();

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
  // A tela do duelo mora em static/duelo-tela.js e só baixa quando um duelo abre (peso da primeira tela).
  let telaCarregando = null;
  function carregarTela() {
    telaCarregando = telaCarregando || new Promise((pronto, falhou) => {
      const script = document.createElement("script");
      script.src = "/static/duelo-tela.js?v=10";
      script.onload = pronto;
      script.onerror = () => { telaCarregando = null; script.remove(); falhou(new Error("Não deu para abrir o duelo agora. Tente de novo.")); };
      document.head.append(script);
    });
    return telaCarregando;
  }
  async function abrir(id) {
    // Mesma tela de carregamento da missão (static/carregando.js) enquanto a tela do duelo baixa; o estado do duelo
    // é acompanhado lá dentro (duelo-tela.js), só até ele chegar: a apresentação dos dados fica à vista.
    const baixando = carregarTela();
    await (window.rpgCarregando ? window.rpgCarregando.durante(baixando) : baixando);
    return window.rpgDueloTela.abrir(id);
  }

  // ---------------------------------------------------------------- treino
  // Pátio de Treinamento (P0): "Treinar" abre (ou retoma) a luta jogável contra o instrutor, na tela do duelo.
  const RESULTADO_TREINO = { vitoria: "Vitória", derrota: "Derrota", abandono: "Saiu", expirada: "Expirou" };
  async function abrirTreino(personagemId) {
    const [sessao] = await Promise.all([
      api("/api/treino", { method: "POST", body: JSON.stringify({ personagemId }) }),
      carregarTela(),
    ]);
    return window.rpgDueloTela.abrirTreino(sessao);
  }
  // O botão diz "Retomar treino" quando há um aberto; o Caderno lista as sessões (privado, só do jogador).
  async function carregarTreino() {
    const { atual, caderno } = await api("/api/treino");
    $("#treinar").textContent = atual ? "Retomar treino" : "Treinar";
    $("#treino-caderno").hidden = !caderno.length;
    $("#treino-caderno-lista").replaceChildren(...caderno.slice(0, 10).map((c) => el("li", {
      textContent: (RESULTADO_TREINO[c.resultado] || c.resultado) + " · " + c.heroi + " × " + c.adversario + " · " + c.rodadas
        + (c.rodadas === 1 ? " rodada" : " rodadas") + " · " + quando(c.em),
    })));
  }

  // ----------------------------------------------------------------- perfis
  // Os perfis moram em static/perfis.js e só baixam quando um perfil abre (peso da primeira tela).
  let perfisCarregando = null;
  function carregarPerfis() {
    perfisCarregando = perfisCarregando || new Promise((pronto, falhou) => {
      const script = document.createElement("script");
      script.src = "/static/perfis.js?v=1";
      script.onload = pronto;
      script.onerror = () => { perfisCarregando = null; script.remove(); falhou(new Error("Não deu para abrir o perfil agora. Tente de novo.")); };
      document.head.append(script);
    });
    return perfisCarregando;
  }
  function perfil(usuario) {
    return carregarPerfis().then(() => window.rpgPerfis.perfil(usuario)).catch((error) => say(error.message));
  }
  function perfilPersonagem(id) {
    return carregarPerfis().then(() => window.rpgPerfis.perfilPersonagem(id)).catch((error) => say(error.message));
  }

  function heroiDaMesa(...dados) {
    return carregarPerfis().then(() => window.rpgPerfis.heroiDaMesa(...dados)).catch((error) => say(error.message));
  }

  $("#abrir-perfil").addEventListener("click", () => perfil());

  window.rpgDuelos = { carregar, personagens, abrir, abrirTreino, perfil, perfilPersonagem, heroiDaMesa, aventuras };
  // Se as fichas já chegaram antes deste script, preenche as escolhas agora.
  if (typeof fichasAtuais !== "undefined" && Array.isArray(fichasAtuais)) personagens(fichasAtuais);
})();
