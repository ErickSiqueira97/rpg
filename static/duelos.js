// Duelos por turnos, ranqueada e perfis. Usa api(), say() e mostrarLobby() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const RESULTADOS = { vitoria: "nocaute", rendicao: "rendição", wo: "W.O. (prazo do turno esgotado)" };
  const RARIDADES = { NORMAL: "Comum", RARA: "Rara", EPICA: "Épica", LENDARIA: "Lendária" };
  let dueloAtual = null;
  let espera = null;
  let fichasDuelo = [];
  let duelosLobby = [];
  let sagasLobby = [];
  let vigia = null;
  const limpo = (texto) => (typeof semEmoji === "function" ? semEmoji(texto) : String(texto || ""));

  // ------------------------------------------------------------ mesa de dados
  // Cada rolagem do duelo tem um id (o da semente). A tela anima cada id uma vez só;
  // o que já foi visto fica guardado neste navegador.
  const CHAVE_VISTAS = "mesaRolagensVistas";
  let mesaModulo = null;
  let cartaoRolagem = null; // { id, node }: cartão da última rolagem, mantido entre redesenhos
  function rolagemVista(id) {
    try {
      return JSON.parse(localStorage.getItem(CHAVE_VISTAS) || "[]").includes(id);
    } catch (error) {
      return false;
    }
  }
  function marcarVista(id) {
    try {
      const lista = JSON.parse(localStorage.getItem(CHAVE_VISTAS) || "[]").filter((x) => x !== id);
      lista.push(id);
      localStorage.setItem(CHAVE_VISTAS, JSON.stringify(lista.slice(-80)));
    } catch (error) { /* sem armazenamento: no pior caso a rolagem anima de novo */ }
  }
  // A marca é por rolagem e por assento: quem rolou e quem assiste veem uma vez cada.
  function marcaDaRolagem(d, r) {
    const eu = d.lutadores.find((f) => f.voce);
    return r.id + "#" + (eu ? eu.assento : "?");
  }
  async function encenarRolagem(host, rolagem, comClique, titulo, marca, ator) {
    marcarVista(marca);
    try {
      mesaModulo = mesaModulo || await import("/static/mesa/mesa-jogo.js?v=18");
      const visual = typeof visualDaMesa === "function" ? visualDaMesa() : {};
      const node = await mesaModulo.jogarPedido(host, rolagem.mesa, { ...visual, semClique: !comClique, titulo, ator });
      if (node) cartaoRolagem = { id: rolagem.id, node };
    } catch (error) {
      console.warn("Mesa de dados não abriu:", error);
    }
  }
  // No celular os dados rolam sozinhos: é só escrever a jogada e enviar.
  function celular() {
    return (typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches) || window.innerWidth <= 700;
  }
  function nomeDoAssento(d, assento) {
    const f = d.lutadores.find((x) => x.assento === assento);
    return f ? f.nome || f.usuario : "";
  }
  // Abre o duelo mostrando antes, sozinhos, os dados de uma rolagem que este navegador ainda não viu.
  async function apresentarDuelo(d) {
    const r = d.ultimaRolagem;
    if (r && r.mesa && !rolagemVista(marcaDaRolagem(d, r))) {
      renderizarDuelo(d, { segurar: true });
      const host = $("#duelo-log .mesa-espera");
      if (host) {
        host.scrollIntoView({ block: "nearest" });
        const eu = d.lutadores.find((f) => f.voce);
        const titulo = eu && eu.assento === r.assento ? null : "Rolagem de " + nomeDoAssento(d, r.assento);
        await encenarRolagem(host, r, false, titulo, marcaDaRolagem(d, r), titulo ? nomeDoAssento(d, r.assento) : "");
      }
    }
    if (dueloAtual && dueloAtual.id === d.id) renderizarDuelo(dueloAtual);
    await apresentarAoVivo(d);
  }

  // Turno do oponente sendo resolvido agora: a jogada aparece assim que ele envia e os dados
  // rolam assim que o motor decide, enquanto o narrador ainda escreve.
  async function apresentarAoVivo(d) {
    const v = d.aoVivo;
    const eu = d.lutadores.find((f) => f.voce);
    if (!v || !eu || v.assento === eu.assento || !dueloAtual || dueloAtual.id !== d.id) return;
    const lance = el("article", { className: "lance" });
    lance.dataset.autor = "oponente";
    lance.dataset.estado = "pendente";
    const jogada = el("p", { className: "jogador" });
    jogada.append(el("span", { className: "jogador-rotulo", textContent: "Jogada de " + nomeDoAssento(d, v.assento) }), document.createTextNode(limpo(v.jogada)));
    const narrando = el("p", { className: "narrando", textContent: v.rolagem ? "O narrador escreve a cena…" : "O motor resolve a jogada…" });
    lance.append(jogada, narrando);
    $("#duelo-log").append(lance);
    lance.scrollIntoView({ block: "nearest" });
    const r = v.rolagem;
    if (!r || !r.mesa) return;
    if (cartaoRolagem && cartaoRolagem.id === r.id) {
      narrando.before(cartaoRolagem.node);
    } else if (!rolagemVista(marcaDaRolagem(d, r))) {
      const host = el("div", { className: "mesa-espera" });
      narrando.before(host);
      await encenarRolagem(host, r, false, "Rolagem de " + nomeDoAssento(d, r.assento), marcaDaRolagem(d, r), nomeDoAssento(d, r.assento));
    }
  }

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
  async function carregar() {
    const [lista, ranq, eu] = await Promise.all([api("/api/duelos"), api("/api/ranqueada"), api("/api/rankings/eu").catch(() => null)]);
    renderizarRanqueada(ranq, eu);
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

  // Home (UX-3): a aventura em andamento vira o cartão grande de "Continuar": herói, missão e progresso.
  // UX5-02 (R6): é o único "card de retomada", com a arte da missão atrás do texto.
  function itemContinuar(saga) {
    const li = el("li", { className: "pendencia pendencia-continuar" });
    const capa = typeof capaDaAventura === "function" ? capaDaAventura(saga) : null;
    if (capa && window.rpgBanner) {
      const arte = el("div", { className: "continuar-arte" });
      arte.setAttribute("aria-hidden", "true");
      const svg = rpgBanner.desenhar(capa, { titulo: saga.titulo });
      svg.setAttribute("preserveAspectRatio", "xMidYMid slice");
      arte.append(svg);
      li.append(arte);
      li.dataset.arte = "true";
    }
    const texto = el("div", { className: "continuar-texto" });
    texto.append(el("span", { className: "continuar-rotulo", textContent: "Aventura em andamento" }));
    const titulo = "Aventura em andamento: " + saga.titulo + (saga.personagemNome ? " · " + saga.personagemNome : "");
    const p = el("p", { title: titulo });
    p.append(el("strong", { className: "continuar-titulo", textContent: saga.titulo }));
    if (saga.personagemNome) p.append(el("span", { className: "continuar-heroi", textContent: " · " + saga.personagemNome }));
    texto.append(p);
    const marcos = Object.values(saga.marcos || {});
    if (marcos.length) {
      const feitos = marcos.filter(Boolean).length;
      const barra = el("span", { className: "barra-vida continuar-barra" });
      barra.setAttribute("aria-hidden", "true");
      const cheio = el("span");
      cheio.style.width = Math.round((100 * feitos) / marcos.length) + "%";
      barra.append(cheio);
      texto.append(el("span", { className: "continuar-progresso", textContent: feitos + " de " + marcos.length + " marcos" }), barra);
    }
    const botao = el("button", { type: "button", className: "botao-selo", textContent: "Continuar" });
    botao.setAttribute("aria-label", "Continuar " + saga.titulo);
    botao.addEventListener("click", () => abrirSaga(saga.id).catch((e) => say(e.message)));
    li.append(texto, botao);
    return li;
  }

  // Sino do topo (UX5-02, R6): sua vez e convites (duelo, grupo e amizade) numa lista só, com badge.
  // O lobby fica só com o card de retomada.
  function irPara(tela) { return () => { $("#avisos").open = false; if (window.irParaTela) window.irParaTela(tela); }; }
  function renderizarSino() {
    const lista = $("#avisos-lista");
    if (!lista) return;
    const vez = duelosLobby.filter((d) => d.suaVez);
    const convites = duelosLobby.filter((d) => d.aguardandoAceite);
    lista.replaceChildren();
    vez.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        "Sua vez no duelo contra " + (ele.usuario || "?") + (ele.nome ? " (" + ele.nome + ")" : "") + " · prazo " + quando(d.prazo),
        "Jogar", () => { $("#avisos").open = false; abrir(d.id).catch((e) => say(e.message)); }, true,
      ));
    });
    convites.forEach((d) => {
      const ele = d.lutadores.find((f) => !f.voce) || {};
      lista.append(itemPendencia(
        (ele.usuario || "Alguém") + " desafiou você para um duelo · responda até " + quando(d.prazo),
        "Ver convite", irPara("duelos"), true,
      ));
    });
    const numero = (nome) => Number((document.querySelector('[data-contador="' + nome + '"]') || {}).textContent || 0) || 0;
    const grupo = numero("grupo");
    if (grupo) lista.append(itemPendencia(grupo === 1 ? "1 mesa de grupo espera você" : grupo + " mesas de grupo esperam você", "Ver", irPara("grupo"), false));
    const amigos = numero("amigos");
    if (amigos) lista.append(itemPendencia(amigos === 1 ? "1 pedido de amizade" : amigos + " pedidos de amizade", "Ver", irPara("amigos"), false));
    const total = vez.length + convites.length + grupo + amigos;
    const badge = $("#avisos-contador");
    badge.hidden = !total;
    badge.textContent = total ? String(total) : "";
    $("#avisos-vazio").hidden = total > 0;
    $("#avisos-sino").setAttribute("aria-label", total ? "Avisos: " + total : "Avisos: nenhum");
  }
  ["grupo", "amigos"].forEach((nome) => {
    const span = document.querySelector('[data-contador="' + nome + '"]');
    if (span && typeof MutationObserver === "function") new MutationObserver(renderizarSino).observe(span, { childList: true, characterData: true, subtree: true });
  });

  function renderizarPendencias() {
    const vez = duelosLobby.filter((d) => d.suaVez);
    const convites = duelosLobby.filter((d) => d.aguardandoAceite);
    const lista = $("#pendencias-lista");
    lista.replaceChildren();
    renderizarSino();
    const recente = sagasLobby[0];
    if (recente) lista.append(itemContinuar(recente));
    $("#pendencias").hidden = lista.childElementCount === 0;
    // O cartão do herói não repete "Jogar" quando o card de retomada já leva à aventura dele.
    window.rpgRetomadaHeroi = recente ? recente.personagemId || "" : "";
    if (typeof marcarJogarRepetido === "function") marcarJogarRepetido();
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
    // Cheio (carmim) quando é ação sua; "aventuras em andamento" é só informativo e vira um ponto.
    span.dataset.urgente = nome === "duelos" && valor ? "true" : "false";
  }

  // Fase 4 (T, duelo ao vivo): abrir a aba Duelos confere a lista na hora. Antes, com a página já aberta, um
  // convite novo só aparecia na próxima volta do vigia (até 1 minuto), mesmo trocando de aba.
  let conferidoEm = 0;
  document.querySelector("#tela-tab-duelos")?.addEventListener("click", () => {
    if (!token || Date.now() - conferidoEm < 1000) return;
    conferidoEm = Date.now();
    carregar().catch(() => {});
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
      estado.textContent = "Na fila desde " + quando(r.filaDesde) + ": procurando adversário parecido.";
    } else {
      estado.textContent = "Fora da fila de duelo ranqueado.";
    }
    filhos.push(estado);
    placa.replaceChildren(...filhos);
    $("#ranqueada-entrada").hidden = r.naFila || Boolean(r.duelo);
    $("#ranqueada-sair").hidden = !r.naFila;
  }
  $("#ranqueada-painel").addEventListener("click", () => window.rpgRankings && window.rpgRankings.abrirPainel());

  // Seletor segmentado dos modos (L4): no celular mostra um modo por vez; no computador os três ficam lado a lado.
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
  seletorDeModos($("#duelos-modos"), $("#duelos"));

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
  let vozChave;  // última narração do duelo já entregue à voz
  async function abrir(id) {
    const d = await api("/api/duelos/" + id);
    dueloAtual = d;
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = false;
    cartaoRolagem = null;
    vozChave = undefined;  // ao abrir, a narração que já está na tela não é lida; só as que chegam depois
    await apresentarDuelo(d);
    agendarEspera();
    $("#duelo-log").focus();
  }

  function renderizarDuelo(d, opcoes = {}) {
    // Enquanto os dados rolam, o placar mostra a vida de antes do turno (sem adiantar o resultado).
    const antes = opcoes.segurar && d.ultimaRolagem && d.ultimaRolagem.vidaAntes;
    if (antes) {
      d = { ...d, lutadores: d.lutadores.map((f) => (String(f.assento) in antes ? { ...f, vida: antes[String(f.assento)] } : f)) };
    }
    const [a, b] = d.lutadores;
    const eu = d.lutadores.find((f) => f.voce) || a;
    const ele = d.lutadores.find((f) => !f.voce) || b;
    $("#duelo-titulo").textContent = (a.nome || a.usuario) + " × " + (b.nome || b.usuario);
    let meta = (d.tipo === "ranqueado" ? "Ranqueado · faixa de nível " + d.faixa : "Amistoso") + " · rodada " + d.rodada;
    if (d.estado === "encerrado") meta += " · " + (d.voceVenceu ? "Vitória" : d.vencedor ? "Derrota" : "Encerrado") + (d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "");
    $("#duelo-meta").textContent = meta;
    renderizarPlacar(d, eu, ele);
    renderizarAvisoTurno(d, ele);
    renderizarLog(d, eu, opcoes);
    const ativo = d.estado === "ativo";
    $("#duelo-acao").hidden = !(ativo && d.suaVez);
    $("#duelo-render").hidden = !ativo;
    $(".duelo-regras").hidden = !ativo;
    const aviso = $("#duelo-espera");
    aviso.hidden = true;
    renderizarAtalhosDuelo(d, eu, ele);
    renderizarFimDuelo(d);
    document.title = ativo && d.suaVez ? "Sua vez · Duelo · RPG Multiverso" : "RPG Multiverso";
  }

  // Placar: você à esquerda, o oponente à direita; vida com número e barra, CA e PE.
  function lado(f, vez) {
    const caixa = el("div", { className: "placar-lado" });
    caixa.dataset.voce = f.voce ? "true" : "false";
    caixa.dataset.vez = vez ? "true" : "false";
    const vida = Number(f.vida || 0), max = Math.max(1, Number(f.vidaMax || 1));
    caixa.dataset.critico = vida <= Math.ceil(max / 4) ? "true" : "false";
    // Retrato redondo (UX5-02, R8): o placar é o único lugar dos lutadores; o toque abre o perfil do jogador.
    const retrato = el("button", { type: "button", className: "placar-retrato" });
    retrato.setAttribute("aria-label", "Ver o perfil de " + (f.usuario || "jogador"));
    const fig = el("figure", { className: "retrato retrato-pequeno" });
    if (window.rpgRetrato && f.nome) rpgRetrato.mostrar(fig, f.retrato || null, { nome: f.nome, racaId: f.racaId, classeId: f.classeId });
    retrato.append(fig);
    if (f.usuario) retrato.addEventListener("click", () => perfil(f.usuario));
    else retrato.disabled = true;
    const quem = el("p", { className: "placar-quem", textContent: f.voce ? "Você" : f.usuario || "Oponente" });
    const nome = el("p", { className: "placar-nome", textContent: f.nome || "?" });
    const pv = el("p", { className: "placar-pv" });
    pv.append(el("strong", { textContent: String(vida) }), document.createTextNode("/" + max + " PV"));
    const barra = el("div", { className: "barra-vida" });
    barra.setAttribute("role", "meter");
    barra.setAttribute("aria-label", "Vida de " + (f.nome || ""));
    barra.setAttribute("aria-valuemin", "0");
    barra.setAttribute("aria-valuemax", String(max));
    barra.setAttribute("aria-valuenow", String(vida));
    const cheio = el("span");
    cheio.style.width = Math.max(0, Math.min(100, (vida / max) * 100)) + "%";
    barra.append(cheio);
    const extra = el("p", { className: "placar-extra", textContent: "CA " + (f.ca || "?") + (f.peMax ? " · PE " + (f.pe ?? 0) + "/" + f.peMax : "") });
    caixa.append(retrato, quem, nome, pv, barra, extra);
    if (vez) caixa.append(el("p", { className: "placar-vez", textContent: f.voce ? "Sua vez" : "Na vez" }));
    return caixa;
  }

  function renderizarPlacar(d, eu, ele) {
    const ativo = d.estado === "ativo";
    const vezDeMim = ativo && d.suaVez;
    const vezDele = ativo && !d.suaVez;
    const centro = el("div", { className: "placar-centro" });
    centro.append(el("span", { className: "placar-x", textContent: "VS" }), el("span", { className: "placar-rodada", textContent: "rodada " + d.rodada }));
    $("#duelo-placar").replaceChildren(lado(eu, vezDeMim), centro, lado(ele, vezDele));
  }

  // De quem é a vez: sempre visível acima da crônica, sem depender de ler o histórico.
  function renderizarAvisoTurno(d, ele) {
    const aviso = $("#duelo-turno");
    aviso.replaceChildren();
    aviso.hidden = false;
    if (d.estado === "convite") {
      aviso.dataset.tipo = "espera";
      aviso.append(el("strong", { textContent: "Convite pendente." }), document.createTextNode(" O duelo começa quando os dois aceitarem."));
      return;
    }
    if (d.estado !== "ativo") {
      aviso.dataset.tipo = "fim";
      aviso.hidden = true;
      return;
    }
    aviso.hidden = false;
    if (d.suaVez) {
      aviso.dataset.tipo = "sua-vez";
      aviso.append(el("strong", { textContent: "Sua vez." }), document.createTextNode(" Escolha sua jogada até " + quando(d.prazo) + "."));
    } else {
      aviso.dataset.tipo = "espera";
      aviso.append(
        el("strong", { textContent: "Vez de " + (ele.nome || ele.usuario || "do oponente") + "." }),
        document.createTextNode(" Até " + quando(d.prazo) + "."),
        el("small", { className: "aviso-detalhe", textContent: "A tela se atualiza sozinha; pode sair e voltar depois." }),
      );
    }
  }

  function nomesDoDuelo(d) {
    return d.lutadores.map((f) => f.nome).filter((nome) => nome && nome.length >= 3).sort((x, y) => y.length - x.length);
  }

  // Crônica em lances: quem jogou → resultado do motor → narração. Mensagens do sistema são marcos.
  function renderizarLog(d, eu, opcoes = {}) {
    const log = $("#duelo-log");
    log.replaceChildren();
    const nomes = nomesDoDuelo(d);
    let lance = null;
    const r = d.ultimaRolagem;
    // A narração da rolagem fica escondida até os dados pararem (segurar).
    let ultimaNarracao = -1;
    d.mensagens.forEach((m, i) => { if (m.papel === "narrador") ultimaNarracao = i; });
    let lanceDaRolagem = null;
    d.mensagens.forEach((m, i) => {
      if (m.papel === "jogador" && r && m.assento === r.assento) lanceDaRolagem = null;
      if (m.papel === "sistema") {
        lance = null;
        const p = el("p", { className: "sistema", textContent: limpo(m.texto) });
        log.append(p);
        return;
      }
      const autor = m.assento === null || m.assento === undefined ? null : d.lutadores.find((f) => f.assento === m.assento);
      const meu = Boolean(autor && autor.voce);
      if (m.papel === "jogador") {
        lance = el("article", { className: "lance" });
        lance.dataset.autor = meu ? "voce" : "oponente";
        const p = el("p", { className: "jogador" });
        p.append(el("span", { className: "jogador-rotulo", textContent: meu ? "Sua jogada · " + (autor.nome || "") : "Jogada de " + (autor ? autor.nome : "?") }), document.createTextNode(limpo(m.texto)));
        lance.append(p);
        log.append(lance);
        if (r && m.assento === r.assento) lanceDaRolagem = lance;
        return;
      }
      if (!lance) {
        lance = el("article", { className: "lance" });
        log.append(lance);
      }
      if (opcoes.segurar && i === ultimaNarracao) {
        lance.append(el("div", { className: "mesa-espera" }), el("p", { className: "narrando", textContent: "Os dados rolam antes da narração…" }));
        return;
      }
      if (typeof renderizarNarracao === "function") lance.append(renderizarNarracao(m.texto, { nomes, inverter: !meu }));
      else lance.append(el("p", { className: "narrador", textContent: limpo(m.texto) }));
    });
    // Voz do narrador (app.js): lê a narração nova quando ela aparece (depois dos dados), se a voz está ligada.
    if (!opcoes.segurar && ultimaNarracao >= 0) {
      const chave = d.id + ":" + ultimaNarracao + ":" + d.mensagens[ultimaNarracao].texto;
      if (vozChave !== undefined && chave !== vozChave && window.rpgVoz) window.rpgVoz.ler(limpo(d.mensagens[ultimaNarracao].texto));
      vozChave = chave;
    }
    // O cartão da última rolagem continua no lance de quem rolou, abaixo da jogada.
    if (!opcoes.segurar && cartaoRolagem && r && cartaoRolagem.id === r.id && lanceDaRolagem) {
      const jogada = lanceDaRolagem.querySelector(".jogador");
      if (jogada) jogada.after(cartaoRolagem.node);
    }
    const ultimo = log.lastElementChild;
    log.scrollTop = ultimo ? Math.max(0, ultimo.offsetTop - log.offsetTop - 8) : log.scrollHeight;
  }

  // Ações que o motor resolve num duelo: ataque, técnica (com PE) e furtividade. Render-se tem botão próprio.
  function renderizarAtalhosDuelo(d, eu, ele) {
    const caixa = $("#duelo-atalhos");
    const lista = caixa.querySelector(".atalhos-lista");
    lista.replaceChildren();
    if (d.estado !== "ativo" || !d.suaVez) {
      caixa.hidden = true;
      return;
    }
    const alvo = ele.nome || "o oponente";
    const ideias = [{ rotulo: "Atacar " + alvo, nota: "rolagem de ataque contra CA " + (ele.ca || "?"), texto: "Ataco " + alvo + "." }];
    if (Number(eu.peMax) > 0) {
      const pe = Number(eu.pe || 0);
      ideias.push(pe > 0
        ? { rotulo: "Usar técnica", nota: "custa PE · você tem " + pe, texto: "Uso uma técnica contra " + alvo + "." }
        : { rotulo: "Usar técnica", nota: "sem PE agora", texto: "", indisponivel: true });
    }
    ideias.push({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder de " + alvo + "." });
    ideias.forEach((ideia) => {
      const botao = el("button", { type: "button", className: "atalho" });
      botao.append(el("span", { textContent: ideia.rotulo }), el("small", { textContent: ideia.nota }));
      if (ideia.indisponivel) {
        botao.disabled = true;
        botao.setAttribute("aria-disabled", "true");
      } else {
        botao.addEventListener("click", () => {
          const campo = $("#duelo-texto");
          campo.value = ideia.texto;
          campo.focus();
          campo.setSelectionRange(campo.value.length, campo.value.length);
        });
      }
      lista.append(botao);
    });
    caixa.hidden = false;
  }

  // Liga Ranqueada: o que o duelo ranqueado deu (o servidor decide; aqui só a frase).
  function textoLiga(l) {
    if (!l.valeu) return l.motivo || "";
    const n = Math.abs(l.fragmentos);
    let frase = l.fragmentos > 0 ? "+1 Fragmento." : l.fragmentos < 0 ? "−" + n + " Fragmento." : "Nenhum Fragmento perdido.";
    if (l.escudo === "usou" || l.escudo === "usou_e_ganhou") frase = "Seu escudo segurou o Fragmento.";
    if (l.depois !== l.antes) frase += " Agora você está em " + l.depois + ".";
    return frase;
  }

  function renderizarFimDuelo(d) {
    const fim = $("#duelo-fim");
    fim.hidden = d.estado !== "encerrado";
    if (fim.hidden) return;
    const como = d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "";
    let texto = "Duelo encerrado" + como + ".";
    if (d.voceVenceu) texto = "Vitória" + como + "!" + (d.tipo === "ranqueado" && !d.liga ? " A vitória já conta no ranking de Duelos." : "");
    else if (d.vencedor) texto = "Derrota" + como + ". " + d.vencedor + " venceu desta vez.";
    if (d.liga) texto += " " + textoLiga(d.liga);
    $("#duelo-fim-texto").textContent = texto;
    fim.dataset.status = d.voceVenceu ? "bom" : d.vencedor ? "ruim" : "neutro";
  }

  function agendarEspera(imediato = false) {
    clearTimeout(espera);
    if (!dueloAtual || dueloAtual.estado !== "ativo" || dueloAtual.suaVez || $("#duelo").hidden) return;
    // Na vez do oponente, confere a cada 2,5 s com a tela à vista: a jogada e os dados chegam quase na hora.
    const intervalo = imediato ? 0 : document.visibilityState === "visible" ? 2500 : 20000;
    espera = setTimeout(async () => {
      try {
        const d = await api("/api/duelos/" + dueloAtual.id);
        const mudou = d.atualizado !== dueloAtual.atualizado || JSON.stringify(d.aoVivo) !== JSON.stringify(dueloAtual.aoVivo);
        dueloAtual = d;
        if (mudou) await apresentarDuelo(d);
      } catch (error) { /* tenta de novo no próximo ciclo */ }
      agendarEspera();
    }, intervalo);
  }

  // Voltou para a aba (ou desbloqueou o celular): confere o duelo na hora.
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") agendarEspera(true);
  });

  $("#duelo-acao").addEventListener("submit", async (event) => {
    event.preventDefault();
    const texto = $("#duelo-texto").value.trim();
    if (!texto || !dueloAtual) return say("Escreva sua jogada.");
    const botao = event.target.querySelector("button[type=submit]");
    botao.disabled = true;
    // A jogada aparece na hora; o motor resolve e o narrador escreve.
    const lance = el("article", { className: "lance" });
    lance.dataset.estado = "pendente";
    const minha = el("p", { className: "jogador" });
    minha.append(el("span", { className: "jogador-rotulo", textContent: "Sua jogada" }), document.createTextNode(limpo(texto)));
    const narrando = el("p", { className: "narrando", textContent: "O motor resolve a jogada e o narrador escreve…" });
    lance.append(minha, narrando);
    $("#duelo-log").append(lance);
    lance.scrollIntoView({ block: "nearest" });
    const antes = dueloAtual.lutadores.map((f) => ({ assento: f.assento, vida: Number(f.vida), nome: f.nome, voce: f.voce, vidaMax: f.vidaMax }));
    const dueloId = dueloAtual.id;
    const base = dueloAtual;
    // Os dados rolam assim que o motor decide, sem esperar o narrador: enquanto o turno é resolvido,
    // a tela espia o duelo e, quando a rolagem aparece, a mesa já entra (no celular, sem toque).
    let espiando = true;
    let animacao = null;
    const rolarAgora = (r) => {
      const marca = marcaDaRolagem(base, r);
      if (rolagemVista(marca)) return null;
      const host = el("div", { className: "mesa-espera" });
      narrando.before(host);
      narrando.textContent = celular() ? "Os dados rolam; o narrador escreve…" : "O narrador espera o seu lance.";
      return encenarRolagem(host, r, !celular(), null, marca);
    };
    (async () => {
      while (espiando && !animacao) {
        await new Promise((ok) => setTimeout(ok, 900));
        if (!espiando) break;
        try {
          const v = (await api("/api/duelos/" + dueloId)).aoVivo;
          if (espiando && v && v.rolagem && v.rolagem.mesa) animacao = rolarAgora(v.rolagem) || Promise.resolve();
        } catch (error) { /* a resposta do turno ainda traz a rolagem */ }
      }
    })();
    try {
      const d = await api("/api/duelos/" + dueloId + "/turno", { method: "POST", body: JSON.stringify({ texto }) });
      espiando = false;
      $("#duelo-texto").value = "";
      dueloAtual = d;
      if (animacao) await animacao;
      const r = d.ultimaRolagem;
      if (r && r.mesa && !rolagemVista(marcaDaRolagem(d, r))) {
        // A rolagem não foi vista ao vivo (resposta rápida): a mesa encena agora. A narração espera o lance.
        const aviso = "O motor resolve a jogada e o narrador escreve…";
        await rolarAgora(r);
        narrando.textContent = aviso;
      }
      renderizarDuelo(d);
      mostrarConsequencias(antes, d);
      agendarEspera();
    } catch (error) {
      espiando = false;
      lance.remove();
      const erro = el("p", { className: "erro-chat", textContent: error.message + " Sua jogada continua no campo." });
      $("#duelo-log").append(erro);
      say(error.message);
    } finally {
      botao.disabled = false;
    }
  });
  // Depois da sua jogada: quanto de vida cada lado perdeu ou ganhou neste turno.
  function mostrarConsequencias(antes, d) {
    const ultimo = [...$("#duelo-log").querySelectorAll(".lance")].pop();
    if (!ultimo) return;
    const ul = el("ul", { className: "consequencias" });
    ul.setAttribute("aria-label", "Consequências da jogada");
    d.lutadores.forEach((f) => {
      const anterior = antes.find((x) => x.assento === f.assento);
      if (!anterior || anterior.vida === Number(f.vida)) return;
      const perdeu = Number(f.vida) < anterior.vida;
      const li = el("li", { textContent: (f.voce ? "Você" : f.nome) + ": " + anterior.vida + " → " + f.vida + "/" + f.vidaMax + " PV" });
      li.dataset.efeito = perdeu === Boolean(f.voce) ? "ruim" : "bom";
      ul.append(li);
    });
    if (ul.childElementCount) ultimo.append(ul);
  }

  $("#duelo-texto").addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey) return;
    event.preventDefault();
    if (event.isComposing || event.keyCode === 229) return;
    $("#duelo-acao").requestSubmit();
  });
  $("#duelo-fim-voltar").addEventListener("click", () => $("#duelo-voltar").click());

  $("#duelo-render").addEventListener("click", async () => {
    if (!dueloAtual) return;
    const ok = await rpgConfirmar({
      titulo: "Render-se?",
      texto: "O duelo termina agora e conta como derrota.",
      confirmar: "Render-se",
      cancelar: "Continuar o duelo",
    });
    if (!ok) return;
    try {
      dueloAtual = await api("/api/duelos/" + dueloAtual.id + "/render", { method: "POST", body: "{}" });
      renderizarDuelo(dueloAtual);
    } catch (error) {
      say(error.message);
    }
  });
  $("#duelo-voltar").addEventListener("click", () => {
    clearTimeout(espera);
    document.title = "RPG Multiverso";
    mostrarLobby();
    carregar().catch((error) => say(error.message));
  });

  // ----------------------------------------------------------------- perfis
  // Registro em "stat tiles" (UX5-04, L1): ícone, número grande e rótulo pequeno, numa grade 3×2.
  // Cada tile é [ícone, rótulo, valor, nota opcional]; o <dl> segue com <dt>/<dd> dentro de um <div> por par.
  const ICONES_STAT = {
    calendario: "M5 6h14v14H5z M5 10h14 M9 4v4 M15 4v4",
    missao: "M12 3a9 9 0 1 0 0.01 0 M15.5 8.5l-2 5-5 2 2-5z",
    duelo: "M14.5 17.5 3 6V3h3l11.5 11.5 M13 19l6-6 M16 16l4 4 M14.5 6.5 18 3h3v3l-3.5 3.5 M5 14l4 4 M7 17l-3 3",
    vitoria: "M8 4h8v5a4 4 0 0 1-8 0z M8 6H5a3 3 0 0 0 3 4 M16 6h3a3 3 0 0 1-3 4 M12 13v4 M8 20h8 M9.5 17h5v3h-5z",
    ranque: "M12 3l7 4v5c0 4-3 7-7 9-4-2-7-5-7-9V7z M9 12l2 2 4-4",
    chama: "M12 21c-4 0-6-3-6-6 0-4 4-6 4-10 3 2 4 4 4 6 1-1 2-2 2-3 2 2 2 4 2 7 0 3-2 6-6 6z",
    guilda: "M4 20V9l8-5 8 5v11 M9 20v-6h6v6",
  };
  function iconeStat(nome) {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("class", "stat-icone");
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", ICONES_STAT[nome] || ICONES_STAT.missao);
    s.append(p);
    return s;
  }
  function numeros(dl, tiles) {
    dl.replaceChildren(...tiles.map(([icone, rotulo, valor, nota]) => {
      const dd = el("dd", { className: "stat-valor" }, [el("span", { className: "stat-numero", textContent: String(valor) })]);
      if (nota) dd.append(el("small", { className: "stat-nota", textContent: nota }));
      return el("div", { className: "stat-tile" }, [iconeStat(icone), el("dt", { className: "stat-rotulo", textContent: rotulo }), dd]);
    }));
  }

  // Anel de progresso da medalha (UX5-04, L1): o selo no meio e o anel com a fração feita.
  function anelMedalha(feito, alvo, letra) {
    const ns = "http://www.w3.org/2000/svg";
    const s = document.createElementNS(ns, "svg");
    s.setAttribute("viewBox", "0 0 48 48");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("class", "medalha-anel");
    const fundo = document.createElementNS(ns, "circle");
    [["cx", 24], ["cy", 24], ["r", 21], ["class", "medalha-anel-fundo"]].forEach(([k, v]) => fundo.setAttribute(k, v));
    const arco = document.createElementNS(ns, "circle");
    const comp = 2 * Math.PI * 21;
    [["cx", 24], ["cy", 24], ["r", 21], ["class", "medalha-anel-cheio"], ["stroke-dasharray", comp.toFixed(2)],
      ["stroke-dashoffset", (comp * (1 - Math.min(1, feito / Math.max(1, alvo)))).toFixed(2)], ["transform", "rotate(-90 24 24)"]].forEach(([k, v]) => arco.setAttribute(k, v));
    const miolo = document.createElementNS(ns, "circle");
    [["cx", 24], ["cy", 24], ["r", 15], ["class", "medalha-miolo"]].forEach(([k, v]) => miolo.setAttribute(k, v));
    const txt = document.createElementNS(ns, "text");
    [["x", 24], ["y", 29.5], ["text-anchor", "middle"], ["class", "medalha-letra"]].forEach(([k, v]) => txt.setAttribute(k, v));
    txt.textContent = letra;
    s.append(fundo, arco, miolo, txt);
    return s;
  }
  function detalheConquista(a) {
    const alvo = Math.max(1, a.alvo || 1);
    const feito = Math.min(alvo, a.progresso || 0);
    const corpo = [el("p", { className: "medalha-det-descricao", textContent: a.descricao })];
    if (a.desbloqueada) corpo.push(el("p", { className: "muted", textContent: "Conquistada " + quando(a.em) + "." }));
    else {
      const barra = el("span", { className: "barra-vida medalha-barra" });
      barra.setAttribute("role", "img");
      barra.setAttribute("aria-label", feito + " de " + alvo);
      const cheio = el("span");
      cheio.style.width = Math.round((100 * feito) / alvo) + "%";
      barra.append(cheio);
      corpo.push(el("div", { className: "medalha-progresso" }, [barra, el("small", { className: "medalha-conta", textContent: feito + "/" + alvo })]));
    }
    if (window.rpgFolha) rpgFolha.abrir({ titulo: a.titulo, subtitulo: RARIDADES[a.raridade] || a.raridade, corpo, classe: "folha-medalha" });
  }

  async function perfil(usuario) {
    try {
      const p = await api(usuario ? "/api/perfil/" + encodeURIComponent(usuario) : "/api/perfil");
      const dialog = $("#perfil-dialog");
      dialog.dataset.moldura = p.moldura || "simples";
      $("#perfil-nome").textContent = p.usuario;
      $("#perfil-titulo").textContent = p.titulo || "Sem título";
      $("#perfil-bio").textContent = p.bio || (p.voce ? "Escreva uma bio em Editar perfil." : "");
      const primeiro = (p.personagens || [])[0];
      const fig = $("#perfil-retrato");
      if (window.rpgRetrato && primeiro) rpgRetrato.mostrar(fig, primeiro.retrato || null, { nome: primeiro.nome, racaId: primeiro.racaId, classeId: primeiro.classeId });
      else fig.replaceChildren();
      const e = p.estatisticas;
      numeros($("#perfil-estatisticas"), [
        ["missao", "Missões", e.missoesConcluidas],
        ["duelo", "Duelos", e.duelos, e.derrotas + " derrota(s)"],
        ["vitoria", "Vitórias", e.vitorias],
        ["ranque", "Liga", p.ranqueada.divisao, p.ranqueada.temporada ? p.ranqueada.fragmentos + (p.ranqueada.fragmentos === 1 ? " Fragmento · " : " Fragmentos · ") + p.ranqueada.temporada : "Os outros rankings já valem"],
        ["chama", "Dias seguidos", e.diasSeguidos, "melhor: " + e.melhorSequencia],
        ["calendario", "Membro desde", new Date(p.membroDesde * 1000).toLocaleDateString("pt-BR", { month: "short", year: "numeric" }).replace(" de ", "/").replace(".", "")],
      ]);
      const conquistas = $("#perfil-conquistas");
      // Medalhas (UX-4): selo com a inicial, raridade na cor da borda e barra de progresso nas que faltam.
      const ganhas = p.conquistas.filter((a) => a.desbloqueada).length;
      $("#perfil-conquistas-conta").textContent = ganhas + " de " + p.conquistas.length;
      const ordenadas = p.conquistas.slice().sort((a, b) => Number(b.desbloqueada) - Number(a.desbloqueada)
        || (b.progresso || 0) / Math.max(1, b.alvo || 1) - (a.progresso || 0) / Math.max(1, a.alvo || 1));
      // Grade de medalhas (UX5-04, L1): 3 por linha no celular, 5 ou 6 no computador; o detalhe abre na folha.
      conquistas.replaceChildren(...ordenadas.map((a) => {
        const li = el("li", { className: "medalha-item" });
        li.dataset.raridade = a.raridade;
        li.dataset.desbloqueada = a.desbloqueada ? "true" : "false";
        const alvo = Math.max(1, a.alvo || 1);
        const feito = a.desbloqueada ? alvo : Math.min(alvo, a.progresso || 0);
        const b = el("button", { type: "button", className: "medalha-tile" });
        b.setAttribute("aria-label", a.titulo + ", " + (RARIDADES[a.raridade] || a.raridade) + (a.desbloqueada ? ", conquistada" : ", " + feito + " de " + alvo));
        b.append(anelMedalha(feito, alvo, a.desbloqueada ? (a.titulo || "?").charAt(0) : (a.progresso ? Math.round((100 * feito) / alvo) + "%" : "?")),
          el("span", { className: "medalha-nome", textContent: a.titulo }));
        b.addEventListener("click", () => detalheConquista(a));
        li.append(b);
        return li;
      }));
      const lista = $("#perfil-personagens");
      lista.replaceChildren(...(p.personagens || []).map((c) => {
        const botao = el("button", { type: "button", className: "botao-contorno", textContent: (c.rotulo || c.nome) + " · " + c.arquetipo + " · nível " + c.nivel });
        botao.addEventListener("click", () => perfilPersonagem(c.id));
        return el("li", {}, [botao]);
      }));
      const form = $("#perfil-editar");
      // Editar perfil em aba própria (UX-4): só aparece no seu perfil; abre sempre na aba Perfil.
      $("#perfil-abas").hidden = !p.voce;
      if (!dialog.open || !p.voce) abaPerfil("ver");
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
        ["missao", "Missões", e.missoesConcluidas, e.semLuta ? e.semLuta + " sem lutar" : ""],
        ["duelo", "Duelos", e.duelos, e.vitorias + " V · " + e.derrotas + " D"],
        ["vitoria", "Ranqueadas", e.vitoriasRanqueadas, "vitórias"],
        ["guilda", "Guilda", (c.guilda && c.guilda.rank) || "—", (c.guilda && c.guilda.rank) ? "rank" : "sem rank"],
      ]);
      const cronica = (c.guilda && c.guilda.cronica) || [];
      $("#pp-cronica").replaceChildren(...cronica.map((texto) => el("li", { textContent: texto })));
      $("#pp-cronica-secao").hidden = !cronica.length;
      const dialog = $("#personagem-perfil-dialog");
      if (!dialog.open) dialog.showModal();
    } catch (error) {
      say(error.message);
    }
  }

  // Abas do seu perfil: Perfil, Bestiário (C1) e Editar perfil.
  const ABAS_PERFIL = { ver: ["#perfil-tab-ver", "#perfil-painel-ver"], bestiario: ["#perfil-tab-bestiario", "#perfil-bestiario"],
    editar: ["#perfil-tab-editar", "#perfil-editar"] };
  function abaPerfil(qual) {
    Object.entries(ABAS_PERFIL).forEach(([nome, [aba, painel]]) => {
      $(aba).setAttribute("aria-selected", nome === qual ? "true" : "false");
      $(painel).hidden = nome !== qual;
    });
    if (qual === "bestiario" && window.rpgBestiario) rpgBestiario.carregar();
  }
  Object.keys(ABAS_PERFIL).forEach((nome) => $(ABAS_PERFIL[nome][0]).addEventListener("click", () => abaPerfil(nome)));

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
