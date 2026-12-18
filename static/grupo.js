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
  let mesasListadas = [];
  let mesaModulo = null;
  let filaDados = Promise.resolve();  // rolagens em ordem, uma mesa de cada vez
  let ultimaMensagem = 0;
  // Ids já desenhados na crônica: refresh, reconexão ou duas respostas cruzadas não repetem texto.
  const mensagensVistas = new Set();
  let lerCenas = false;  // a voz só lê cenas que chegam com a mesa aberta (não a crônica inteira ao entrar)
  // Texto do mestre já desenhado: a mesma narração (abertura) nunca aparece duas vezes no log, nem se
  // chegar com outro id numa resposta cruzada do polling.
  const narracoesVistas = new Set();
  // "Taro (novato_solo11)": heróis de nome igual ficam distinguíveis pelo nome de usuário.
  function quem(nome, usuario) {
    if (!nome) return usuario || "";
    return usuario && usuario !== nome ? nome + " (" + usuario + ")" : nome;
  }

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }
  function botao(texto, aoClicar, classe) {
    const b = el("button", { type: "button", textContent: texto, className: classe || "botao-contorno" });
    b.addEventListener("click", aoClicar);
    return b;
  }
  // "Marcar pronto" (auditoria de 17/12, Fase 1d): o que o botão mostra. Com a voz lendo, ele segue ativo; só
  // espera enquanto o servidor narra (a ação iria para uma rodada que está fechando) e diz isso no rótulo.
  function estadoDoPronto(d) {
    const pronto = Boolean(d && d.minhaAcao && d.minhaAcao.pronto);
    if (d && d.limiteIa && !pronto) return { habilitado: false, rotulo: "Marcar pronto", motivo: d.limiteIa.mensagem || "" };
    if (d && d.narrando) {
      return { habilitado: false, rotulo: "Aguarde a cena",
        motivo: "O mestre está narrando a rodada. Escreva a próxima ação; o botão volta assim que a cena chegar." };
    }
    return { habilitado: true, rotulo: pronto ? "Desmarcar pronto" : "Marcar pronto", motivo: "" };
  }
  window.rpgEstadoDoPronto = estadoDoPronto;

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
    const a = el("a", { href: url, target: "_blank", rel: "noopener noreferrer", className: "botao-discord botao-marca " + (classe || "") });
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
    // Herói adormecido não entra em mesa (o servidor recusa): fica de fora da escolha, como no saguão.
    sel.replaceChildren(...fichas.filter((f) => !f.adormecido).map((f) => el("option", { value: f.id, textContent: f.nome + " · nível " + (f.nivel || 1) })));
    if (window.rpgSelecaoUnica) window.rpgSelecaoUnica(sel);
  }

  // Convite com chips dos amigos (online primeiro): tocar põe o nome no campo, sem digitar.
  async function chipsConvite() {
    const caixa = $("#grupo-convite-chips");
    if (!caixa || !window.rpgAmigos || !rpgAmigos.paraConvite) return;
    let amigos = [];
    try { amigos = await rpgAmigos.paraConvite(); } catch (e) { amigos = []; }
    const campo = $("#grupo-convidados");
    const nomes = () => campo.value.split(/[,;\n]/).map((n) => n.trim()).filter(Boolean);
    caixa.replaceChildren(...amigos.slice(0, 12).map((a) => {
      const b = el("button", { type: "button", className: "convite-chip", textContent: a.usuario });
      b.setAttribute("aria-pressed", nomes().includes(a.usuario) ? "true" : "false");
      b.addEventListener("click", () => {
        const atuais = nomes();
        const novos = atuais.includes(a.usuario) ? atuais.filter((n) => n !== a.usuario) : [...atuais, a.usuario];
        campo.value = novos.join(", ");
        b.setAttribute("aria-pressed", novos.includes(a.usuario) ? "true" : "false");
      });
      return b;
    }));
    caixa.hidden = !amigos.length;
  }

  const escolherModoGrupo = window.rpgSeletorDeModos ? rpgSeletorDeModos($("#grupo-modos"), $("#grupo")) : null;
  let modoGrupoDecidido = false;

  async function carregar() {
    chipsConvite();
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
    const discord = $("#grupo-discord");
    discord.replaceChildren();
    const b = botaoDiscord(dados.discordUrl);
    if (b) discord.append(el("p", { className: "muted", textContent: "Joguem juntos na call: o mestre narra aqui e vocês conversam lá." }), b);
    discord.hidden = !b;
    mesasListadas = dados.mesas || [];
    catalogo(); // depois das mesas: o status do cartão (em andamento, concluída) vem delas
    // "Suas mesas" não repete a mesa que o cartão da história já leva ("Ir para a sala"/"Entrar na mesa"):
    // ficam os convites e as mesas fora do catálogo (UX5-02, R10).
    const noCartao = new Set(historias.map((x) => resumoHistoria(x).mesa).filter(Boolean).map((m) => m.id));
    const lista = $("#grupo-lista");
    const outras = dados.mesas.filter((m) => !noCartao.has(m.id));
    lista.replaceChildren(...outras.map(cartao));
    $("#grupo-vazio").hidden = outras.length > 0;
    // Seletor "Abrir sala | Entrar com código | Minhas mesas" (UX5-04, L5): o número de mesas no segmento e,
    // na primeira carga, uma mesa esperando você abre direto em "Minhas mesas".
    $("#grupo-mesas-conta").textContent = outras.length ? String(outras.length) : "";
    const esperando = outras.some((m) => m.meuEstado === "convidado" || (m.estado === "ativo" && m.suaVez));
    if (escolherModoGrupo && !modoGrupoDecidido) { modoGrupoDecidido = true; if (esperando) escolherModoGrupo("mesas"); }
    const pendentes = dados.mesas.filter((m) => m.meuEstado === "convidado" || (m.estado === "ativo" && m.suaVez)).length;
    const cont = document.querySelector('[data-contador="grupo"]');
    if (cont) { cont.textContent = String(pendentes); cont.hidden = !pendentes; cont.dataset.urgente = "true"; }
    return dados;
  }

  function cartao(m) {
    const li = el("li", { className: "duelo-cartao grupo-cartao" });
    const noite = m.ato && m.ato.total > 1 ? "Noite " + m.ato.numero + " de " + m.ato.total + " · " : "";
    const estados = { cancelado: "Sala fechada", lobby: "Na sala de espera",
      ativo: (m.pausada ? "Pausada · " : "Em jogo · ") + noite + "rodada " + m.rodada, encerrado: m.resultado === "vitoria" ? "Concluída" : "Encerrada" };
    li.append(el("h4", { textContent: m.titulo }), el("p", { className: "muted", textContent: estados[m.estado] + " · anfitrião: " + m.anfitriaoNome }),
      el("p", { className: "grupo-jogadores", textContent: m.jogadores.map((j) => j.usuario + (j.estado === "convidado" ? " (convidado)" : "")).join(", ") }));
    if (m.meuEstado === "convidado") {
      const sel = el("select", { "aria-label": "Seu personagem" });
      sel.append(...fichas.map((f) => el("option", { value: f.id, textContent: f.nome })));
      li.append(sel, botao("Aceitar", () => acao(async () => {
        const d = await api("/api/grupos/" + m.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: sel.value }) });
        await abrir(d.id);
      }), "botao-selo"), botao("Recusar", () => acao(async () => {
        await api("/api/grupos/" + m.id + "/sair", { method: "POST", body: "{}" });
        await carregar();
      }), "botao-contorno"));
    } else if (m.estado === "ativo" && m.pausada) {
      // Fase 1d: a mesa parada pausa em vez de encerrar; daqui qualquer jogador sentado retoma de onde parou.
      li.append(botao("Retomar de onde parou", () => acao(async () => {
        await api("/api/grupos/" + m.id + "/retomar", { method: "POST", body: "{}" });
        await abrir(m.id);
      }), "botao-selo"));
    } else {
      li.append(botao(m.estado === "ativo" ? (m.suaVez ? "Sua ação" : "Entrar na mesa") : "Abrir", () => acao(() => abrir(m.id))));
    }
    return li;
  }

  // Histórias de campanha num carrossel (static/carrossel.js), da mais fraca para a mais forte. O cartão mostra
  // rank, nível, noites, tamanho do grupo, chefe final e recompensa; "Abrir esta sala" escolhe a história e
  // abre o mesmo "Abrir esta sala?" do formulário, que continua embaixo (herói e convidados).
  const carrosselPos = {};
  // Bloqueio único (D1) também aqui: o rank vem do herói escolhido no formulário, com a mesma conta do
  // servidor (rpgCarrossel.acessoRank). Uma sala já aberta (lobby ou em jogo) segue acessível.
  function resumoHistoria(x, guilda) {
    const minhas = mesasListadas.filter((m) => m.historiaId === x.id && m.meuEstado === "aceito");
    const aberta = minhas.find((m) => m.estado === "lobby" || m.estado === "ativo") || null;
    const vencida = minhas.some((m) => m.estado === "encerrado" && m.resultado === "vitoria");
    const acesso = window.rpgCarrossel && rpgCarrossel.acessoRank ? rpgCarrossel.acessoRank(guilda, x.rankMinimo)
      : { liberada: true, faltam: [] };
    let status = "disponivel";
    let faltam = x.faltam || [];
    if (aberta) status = "andamento";
    else if (x.liberada === false) status = "bloqueada";
    else if (!acesso.liberada) { status = "bloqueada"; faltam = acesso.faltam; }
    else if (vencida) status = "concluida";
    return { status, rank: x.rank || null, rankMinimo: x.rankMinimo || null, nivel: x.nivel || null, mesa: aberta, faltam };
  }
  function textoRecompensa(r, soItens) {
    r = r || {};
    const itens = (r.itens || []).filter(Boolean);
    return (soItens ? itens : [r.xp ? r.xp + " XP" : "", r.runas ? r.runas + " Runas" : "", ...itens]).filter(Boolean).join(" + ");
  }
  function catalogo() {
    const host = $("#grupo-catalogo");
    if (!host || !window.rpgCarrossel) return;
    const heroi = $("#grupo-personagem").value;
    const ficha = fichas.find((f) => f.id === heroi);
    // Reteste 10/12: a Guilda resumida vem do servidor em cada herói de /api/personagens (rank e herói antigo),
    // com a mesma conta de app/guilda.acesso. A ficha antiga não traz o bloco "guilda": antes o cartão lia
    // ficha.ficha.guilda e, sem ele, liberava tudo. O bloco da ficha fica só de reserva.
    const guilda = ficha ? (ficha.guilda || (ficha.ficha && ficha.ficha.guilda) || null) : null;
    const rankHeroi = guilda ? guilda.rank : null;
    const itens = rpgCarrossel.ordenar(historias.map((x, ordem) => ({ x, ordem, ...resumoHistoria(x, guilda) })));
    const salvo = itens.findIndex((i) => i.x.id === carrosselPos.atual);
    const inicio = salvo >= 0 ? salvo : rpgCarrossel.indiceInicial(itens, rankHeroi);
    const caixa = el("div", { className: "grupo-carrossel" });
    const detalhe = el("div", { className: "grupo-detalhe", id: "grupo-detalhe", hidden: true });
    host.replaceChildren(caixa, detalhe);
    let aberto = null;
    const mostrarDetalhe = (i) => {
      aberto = i;
      detalhe.hidden = i == null;
      host.querySelectorAll(".carta-detalhes").forEach((b) => b.setAttribute("aria-expanded", "false"));
      if (i == null) { detalhe.replaceChildren(); return; }
      detalhe.replaceChildren(detalheHistoria(itens[i].x));
      const b = itens[i].elemento.querySelector(".carta-detalhes");
      if (b) b.setAttribute("aria-expanded", "true");
    };
    itens.forEach((item, i) => {
      const x = item.x;
      const recompensa = textoRecompensa(x.recompensa, item.status === "concluida");
      const jogadores = x.jogadores ? x.jogadores.min + " a " + x.jogadores.max + " jogadores" : "";
      let acao = null;
      if (item.status === "andamento") {
        acao = { texto: item.mesa.estado === "ativo" ? "Entrar na mesa" : "Ir para a sala", aoClicar: () => acaoMesa(item.mesa.id) };
      } else if (item.status !== "bloqueada") {
        acao = { texto: item.status === "concluida" ? "Jogar de novo" : "Abrir sala", aoClicar: () => abrirSalaDa(x.id) };
      }
      item.titulo = x.titulo;
      item.elemento = rpgCarrossel.carta({
        titulo: x.titulo,
        antes: x.lugar,
        banner: x.banner,
        status: item.status,
        rank: item.rank,
        rankMinimo: item.rankMinimo,
        faltam: item.faltam,
        // Bloqueado: cadeado e "Rank X exigido", sem botão. O caminho até a Prova fica num aviso único no topo.
        desbloquear: null,
        numeros: [x.nivel ? "Nível " + x.nivel : "", x.atos > 1 ? x.atos + " noites" : "1 noite", jogadores],
        linhas: [
          x.chefe ? "Chefe final: " + x.chefe : "",
          recompensa ? (item.status === "concluida" ? "Você ganhou: " : "Recompensa: ") + recompensa : "",
        ],
        acao,
        detalhes: () => {
          if (aberto === i) { mostrarDetalhe(null); return; }
          mostrarDetalhe(i);
          detalhe.scrollIntoView({ block: "start", behavior: "smooth" });
        },
        detalhesId: "grupo-detalhe",
      });
    });
    rpgCarrossel.montar(caixa, {
      rotulo: "Histórias de campanha",
      itens,
      inicio,
      aoMudar: (i) => {
        carrosselPos.atual = itens[i].x.id;
        if (aberto != null) mostrarDetalhe(i);
      },
    });
    carrosselPos.atual = itens[inicio] ? itens[inicio].x.id : null;
    // Aviso único (como na Missão): "Faça a Prova da Guilda para liberar N campanhas" + "Ir à Prova".
    if (window.rpgAvisoDaProva) {
      rpgAvisoDaProva(host, itens.filter((i) => i.status === "bloqueada" && (i.faltam || []).includes("fazer a Prova da Guilda")).length,
        ["campanha", "campanhas"], () => (window.rpgIrAGuilda ? rpgIrAGuilda(heroi) : Promise.resolve()).catch((erro) => say(erro.message)));
    }
    // Computador (reteste de 10/12): uma linha da grade + "Ver todas (N)", em vez de 2,3 telas de cartões.
    if (rpgCarrossel.umaLinha) rpgCarrossel.umaLinha(caixa);
  }
  // A história do cartão vira a escolhida do formulário e abre o "Abrir esta sala?".
  function abrirSalaDa(id) {
    $("#grupo-historia").value = id;
    $("#grupo-historia").dispatchEvent(new Event("change"));
    pedirSala();
  }
  function acaoMesa(id) {
    acao(() => abrir(id));
  }
  // Detalhes embaixo do carrossel: objetivo, duração e as noites.
  function detalheHistoria(x) {
    const card = el("article", { className: "saga-cartao grupo-detalhe-cartao" });
    card.append(el("h3", { className: "saga-titulo", textContent: x.titulo }));
    if (x.objetivo) card.append(el("p", { className: "saga-premissa", textContent: x.objetivo }));
    if (x.duracao) card.append(el("p", { className: "muted", textContent: "Duração: " + x.duracao + "." }));
    const recompensa = textoRecompensa(x.recompensa, false);
    if (recompensa) card.append(el("p", { className: "muted", textContent: "Recompensa da primeira vez (somando as noites): " + recompensa + "." }));
    if (x.recompensa && x.recompensa.epicoTexto) card.append(el("p", { className: "muted", textContent: x.recompensa.epicoTexto }));
    const noites = el("ol", { className: "saga-atos saga-checklist" });
    noites.setAttribute("aria-label", "Noites da campanha");
    (x.listaAtos || []).forEach((a, i) => {
      const li = el("li", { className: "saga-ato" });
      li.dataset.estado = "disponivel";
      const cabeca = el("div", { className: "saga-ato-cabeca" }, [
        el("span", { className: "saga-ato-numero", textContent: "Noite " + (i + 1) }),
        el("strong", { className: "saga-ato-titulo", textContent: a.titulo }),
      ]);
      li.append(cabeca);
      if (a.resumo) li.append(el("p", { className: "saga-ato-resumo", textContent: a.resumo }));
      noites.append(li);
    });
    card.append(noites);
    return card;
  }

  // Mesmo caminho do botão "Criar sala": valida o formulário (herói escolhido) e abre o diálogo.
  function pedirSala() {
    const form = $("#grupo-form");
    if (form.requestSubmit) form.requestSubmit();
    else form.dispatchEvent(new Event("submit", { cancelable: true }));
  }

  $("#grupo-historia").addEventListener("change", () => {
    const h = historias.find((x) => x.id === $("#grupo-historia").value);
    $("#grupo-historia-info").textContent = h ? h.objetivo + " (" + h.duracao + ")" : "";
  });
  // Trocar o herói refaz os cartões: o rank (e o bloqueio) é o dele.
  $("#grupo-personagem").addEventListener("change", () => catalogo());
  // Erro ao abrir a sala: aparece junto do botão, não só na linha de status do topo,
  // que fica fora da tela quando a pessoa rolou até a história. Antes parecia que "nada acontecia".
  function erroSala(texto, atalho) {
    const caixa = $("#grupo-form-erro");
    caixa.replaceChildren(el("p", { textContent: texto }));
    if (atalho) caixa.append(botao(atalho.texto, atalho.aoClicar, "botao-contorno"));
    caixa.hidden = !texto;
    if (!texto) return;
    say(texto);
    // No meio da tela: no celular o "Criar sala" fixo e as abas cobrem a parte de baixo.
    caixa.scrollIntoView({ block: "center" });
  }

  // Sala que eu abri e ainda está esperando jogadores (a mais recente primeiro): o atalho do limite de mesas.
  function minhaSalaAberta() {
    return mesasListadas.find((m) => m.estado === "lobby" && m.anfitriao) || null;
  }

  $("#grupo-form").addEventListener("submit", (evento) => {
    evento.preventDefault();
    erroSala("");
    if (!$("#grupo-historia").value) {
      erroSala("As histórias de campanha ainda não carregaram. Toque na aba Campanha de novo.");
      carregar().catch(() => {});
      return;
    }
    if (!$("#grupo-personagem").value) {
      erroSala(fichas.length ? "Seus heróis estão adormecidos. Acorde um na aba Heróis para abrir uma sala."
        : "Crie um herói na aba Heróis para abrir uma sala.");
      return;
    }
    (async () => {
      // UX5-02 (R10): um verbo só, "Abrir sala" no cartão; o convite é feito dentro do saguão.
      const campoConvite = $("#grupo-convidados");
      const convidados = campoConvite ? campoConvite.value.split(/[,;\n]/).map((s) => s.trim()).filter(Boolean) : [];
      const historia = historias.find((x) => x.id === $("#grupo-historia").value);
      const ok = await rpgConfirmar({
        titulo: "Abrir esta sala?",
        texto: (historia ? "“" + historia.titulo + "”" : "A sala") + (convidados.length ? " com " + convidados.join(", ") + "." : ".")
          + " Na sala você chama amigos com 1 clique ou manda um código. Sala sem ninguém por 30 minutos fecha sozinha.",
        confirmar: "Abrir a sala",
        cancelar: "Voltar",
      });
      if (!ok) return;
      let d;
      try {
        d = await api("/api/grupos", { method: "POST", body: JSON.stringify({
          historiaId: $("#grupo-historia").value, personagemId: $("#grupo-personagem").value, convidados }) });
      } catch (erro) {
        const codigo = erro.data && erro.data.codigo;
        if (codigo === "mesas_abertas") {
          // Limite de salas esperando: em vez de travar, leva para a sala que já está aberta.
          await carregar().catch(() => {});
          const aberta = minhaSalaAberta();
          erroSala(erro.message, aberta ? { texto: "Ir para minha sala aberta", aoClicar: () => acao(() => abrir(aberta.id)) } : null);
        } else {
          erroSala(erro.message || "Não deu para abrir a sala. Tente de novo.");
        }
        return;
      }
      if (campoConvite) campoConvite.value = "";
      // Depois de abrir: a mensagem é do saguão (U2), e some ao voltar ao lobby.
      await acao(() => abrir(d.id));
      say(convidados.length ? "Sala aberta. Os convidados veem o convite na aba Campanha." : "Sala aberta. Chame o grupo.");
    })().catch((erro) => erroSala(erro.message || "Não deu para abrir a sala. Tente de novo."));
  });

  // ------------------------------------------------------------------ a mesa
  async function abrir(id) {
    clearTimeout(espera);
    const d = await api("/api/grupos/" + id);
    mesaAtual = d;
    ultimoChat = -1;
    amigosPedidoEm = 0;
    ultimaMensagem = 0;
    mensagensVistas.clear();
    narracoesVistas.clear();
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = true;
    $("#grupo-mesa").hidden = false;
    $("#grupo-log").replaceChildren();
    lerCenas = false;  // a crônica antiga não é lida ao abrir a mesa; só as cenas que chegam daqui em diante
    renderizar(d);
    lerCenas = true;
    agendar();
    $("#grupo-log").focus();
  }

  function agendar() {
    clearTimeout(espera);
    espera = setTimeout(async () => {
      if ($("#grupo-mesa").hidden || !mesaAtual || document.hidden) return agendar();
      try {
        const pedida = mesaAtual.id;
        const desenhadaAntes = desenhos;
        const d = await api("/api/grupos/" + pedida);
        if (!mesaAtual || mesaAtual.id !== pedida) return agendar();  // trocou de mesa no meio
        // Controle de ordem (Fase 1d, "Ponte desmarcada na luta"): se outra resposta (a da sua ação, por exemplo)
        // foi desenhada enquanto esta consulta viajava, esta é mais velha e não pode desfazer marcos nem PV.
        if (desenhos !== desenhadaAntes) return agendar();
        mesaAtual = d;
        renderizar(d);
      } catch (e) { /* tenta de novo */ }
      agendar();
    }, 3000);
  }

  let estadoVisto = "";
  let desenhos = 0;  // quantas respostas já foram desenhadas (o polling descarta a que ficou para trás)
  function renderizar(d) {
    desenhos += 1;
    // Bug 15 (15/12): o aviso do saguão ("Você entrou na sala…") sai quando a partida começa.
    if (d.estado !== estadoVisto) {
      if (estadoVisto === "lobby") say("");
      estadoVisto = d.estado;
    }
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
    // Objetivo aqui, como na missão; os marcos ficam no painel do herói, aba Missão (static/grupo-ferramentas.js).
    marcos.replaceChildren(el("p", { className: "grupo-objetivo", textContent: d.objetivo || "" }));
    // Inimigos em cada frente (só os que já entraram em cena).
    if (d.inimigosPorFrente && d.inimigosPorFrente.length) {
      marcos.append(el("ul", { className: "grupo-inimigos" }, d.inimigosPorFrente.map((i) =>
        el("li", { textContent: i.nome + (i.frente ? " · " + i.frente : "") + " · " + i.vida + "/" + i.vidaMax + " PV" }))));
    }
    desenharCombateDaMesa(d);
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
      // PV temporários à vista (bug 7 do playtest de 15/12).
      const vida = j.vidaMax ? j.vida + "/" + j.vidaMax + " PV" + (j.vidaTemp ? " +" + j.vidaTemp + " temp." : "") + (j.furia ? " · 🔥 Em Fúria" : "") : "";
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
    const cenas = [];
    novas.forEach((m) => {
      mensagensVistas.add(m.id);
      ultimaMensagem = Math.max(ultimaMensagem, m.id);
      let rolagens = [];
      if (m.papel === "narrador") {
        const chave = String(m.texto || "").trim();
        if (narracoesVistas.has(chave)) return;
        narracoesVistas.add(chave);
        rolagens = rolagensDaRodada(d, m.rodada);
        if (!rolagens.length) cenas.push(m.texto);
      }
      const p = el("div", { className: "grupo-msg grupo-" + m.papel });
      if (m.papel === "jogador") p.append(el("strong", { textContent: quem(m.nome, m.usuario) + ": " }));
      p.append(el("span", { textContent: m.texto }));
      if (rolagens.length) {
        // Como na missão: os dados rolam dentro da crônica, antes da cena, e a cena só aparece depois deles.
        const host = el("div", { className: "mesa-turno" });
        p.hidden = true;
        log.append(host, p);
        rolagens.forEach((r) => marcarVista(r.id));
        encenar(host, rolagens, p, m.texto);
      } else log.append(p);
    });
    if (novas.length) log.scrollTop = log.scrollHeight;
    // Voz do narrador (app.js, mesmas preferências da missão): lê a cena nova da rodada, se a voz está ligada.
    if (lerCenas && cenas.length && window.rpgVoz) window.rpgVoz.ler(cenas.join("\n\n"));
    ferramentas(d);
    // Fase 1d: o topo (Runas, nível e o contador único de turnos) atualiza a cada resposta da mesa.
    if (d.meuTopo && window.rpgTopoDaMesa) window.rpgTopoDaMesa(d.meuTopo);
    // Saguão (sala de espera) x rodada x fim
    const lobby = $("#grupo-preparo");
    const form = $("#grupo-acao");
    lobby.hidden = d.estado !== "lobby";
    form.hidden = d.estado !== "ativo" || Boolean(d.pausa);
    // Campanha pausada (Fase 1d): o estado está salvo; qualquer jogador sentado retoma de onde parou.
    $("#grupo-pausa").hidden = !(d.estado === "ativo" && d.pausa);
    $("#grupo-jogadores").hidden = d.estado === "lobby";
    $("#grupo-fim").hidden = d.estado !== "encerrado" && d.estado !== "cancelado";
    $("#grupo-sair").textContent = d.estado === "lobby" ? (d.anfitriao ? "Fechar a sala" : "Sair da sala") : "Sair da mesa";
    $("#grupo-sair").hidden = d.estado === "encerrado" || d.estado === "cancelado";
    if (d.estado === "encerrado") {
      const fins = { vitoria: "Campanha concluída! Cada herói recebeu XP e Runas.", abandonada: "Todos deixaram a mesa. A campanha foi encerrada.",
        inativa: "A campanha foi encerrada depois de 30 minutos sem nenhuma ação.", encerrada: "A campanha foi encerrada." };
      // O que o seu herói ganhou, item por item (bug 1 do playtest de 15/12): a linha "Recompensa de <herói>" do registro.
      const meu = (d.jogadores || []).find((j) => j.voce) || {};
      const ganho = [...(d.mensagens || [])].reverse().find((m) => m.papel === "sistema" && meu.nome && m.texto.startsWith("Recompensa de " + meu.nome + ":"));
      $("#grupo-fim-texto").textContent = (fins[d.resultado] || "A campanha terminou.") + (ganho ? " " + ganho.texto : "");
    }
    // Liga Ranqueada: a noite ranqueada fechou e você ainda não viu o resultado (o pós-partida abre por cima).
    if (d.ligaPendente) window.rpgRankings?.posPartida?.();
    // Sobrou só você: encerrar ou continuar sozinho (a mesa não trava esperando quem saiu).
    $("#grupo-sozinho").hidden = !(d.estado === "ativo" && d.sozinho && !d.sozinhoDecidido);
    if (d.estado === "cancelado") $("#grupo-fim-texto").textContent = "Esta sala fechou (o anfitrião fechou ou ficou 30 minutos parada).";
    fimAmigos(d);
    if (d.estado === "lobby") saguao(d);
    if (d.estado === "ativo") {
      const texto = $("#grupo-texto");
      const pronto = d.minhaAcao.pronto;
      if (document.activeElement !== texto && !texto.dataset.sujo) texto.value = d.minhaAcao.texto || "";
      // Turnos com narrador de hoje acabaram (o aviso do solo): a mesa segue sem a sua ação até a meia-noite.
      const limite = d.limiteIa;
      $("#grupo-limite-ia").hidden = !limite;
      $("#grupo-limite-ia").textContent = limite ? limite.mensagem + " A mesa segue sem a sua ação nas próximas rodadas." : "";
      // Auditoria de 17/12: enquanto o mestre narra (e a voz lê), dá para escrever a próxima ação; o botão diz
      // por que espera em vez de só ficar apagado. A voz não trava nada: a narração dela é só leitura.
      texto.disabled = pronto || Boolean(limite);
      const estadoPronto = estadoDoPronto(d);
      $("#grupo-pronto").disabled = !estadoPronto.habilitado;
      $("#grupo-pronto").textContent = estadoPronto.rotulo;
      $("#grupo-pronto").title = estadoPronto.motivo;
      $("#grupo-pronto").classList.toggle("botao-contorno", pronto);
      const faltam = d.jogadores.filter((j) => j.estado === "aceito" && !j.pronto && !j.limiteIa && (j.vida == null || j.vida > 0)).map((j) => quem(j.nome, j.usuario));
      // Jogador sem turnos hoje (Fase 1d): a rodada segue sem ele; o anfitrião pode pausar para esperar.
      const semTurnos = d.jogadores.filter((j) => j.estado === "aceito" && j.limiteIa && !j.voce).map((j) => quem(j.nome, j.usuario));
      const aviso = semTurnos.length ? " " + semTurnos.join(", ") + (semTurnos.length > 1 ? " estão" : " está")
        + " sem turnos hoje: a rodada segue sem " + (semTurnos.length > 1 ? "eles" : "essa ação")
        + (d.anfitriao ? ". Se preferirem esperar, pausem a campanha." : ".") : "";
      $("#grupo-status").textContent = d.narrando ? estadoPronto.motivo || "O mestre está narrando a rodada…"
        : (faltam.length ? "Faltam: " + faltam.join(", ") + "." : "Todos prontos.") + aviso;
      $("#grupo-pausar").hidden = !d.anfitriao || d.narrando;
      $("#grupo-narrar").hidden = !d.anfitriao || d.narrando || !d.jogadores.some((j) => j.pronto);
    }
  }

  // ------------------------------------------------------------------ saguão (sala de espera)
  let amigosConvite = [];
  let amigosPedidoEm = 0;
  let ultimoChat = 0;

  // Partida ranqueada (Painel de Rankings): o anfitrião liga antes de começar; cada um vê se a noite vale
  // Fragmento para ele e, se não vale, o motivo. Quem decide é o servidor (d.ranqueado).
  function liga(d) {
    const r = d.ranqueado;
    const caixa = $("#saguao-ranqueado");
    caixa.hidden = !r || (!r.disponivel && !r.ligado);
    if (caixa.hidden) return;
    const chave = $("#saguao-ranqueado-chave");
    chave.setAttribute("aria-checked", String(Boolean(r.ligado)));
    chave.disabled = !d.anfitriao;
    chave.hidden = !d.anfitriao && !r.ligado;
    $("#saguao-ranqueado-vale").textContent = !r.ligado ? (d.anfitriao ? "Desligada: a noite não vale Fragmento." : "Esta mesa não é ranqueada.")
      : r.valeParaVoce ? "Vale Fragmento para você." : "Não vale para você.";
    const motivo = $("#saguao-ranqueado-motivo");
    motivo.textContent = r.ligado && !r.valeParaVoce ? r.motivo : "";
    motivo.hidden = !motivo.textContent;
  }
  $("#saguao-ranqueado-chave").addEventListener("click", () => {
    if (!mesaAtual) return;
    const ligado = $("#saguao-ranqueado-chave").getAttribute("aria-checked") !== "true";
    acao(async () => aplicar(await post("/ranqueado", { ligado })));
  });

  function saguao(d) {
    const aceitos = d.jogadores.filter((j) => j.estado === "aceito");
    const eu = d.jogadores.find((j) => j.voce);
    $("#grupo-preparo-texto").textContent = d.anfitriao
      ? aceitos.length + " de " + d.jogadores.length + " prontos. Comece quando o grupo estiver na call (mínimo " + d.minimo + " prontos)."
      : (eu && eu.estado === "convidado" ? "Escolha o herói que vai levar para entrar na mesa." : "Esperando o anfitrião começar a campanha.");
    // Assentos (UX5-04, L6): grade 3×2 de avatares redondos com o nome e "Pronto" ou "Escolhendo". O toque no
    // assento abre as ações daquela pessoa na folha (passar anfitrião, remover, adicionar amigo); o "+" do
    // assento livre leva ao "Chamar o grupo" (só o anfitrião convida).
    const porAssento = new Map(d.jogadores.map((j) => [j.assento, j]));
    const assentos = [];
    for (let i = 0; i < (d.maxJogadores || 6); i++) {
      const j = porAssento.get(i);
      if (!j) {
        const livre = d.anfitriao
          ? el("button", { type: "button", className: "saguao-assento-botao" }, [el("span", { className: "saguao-mais", textContent: "+" }), el("span", { className: "saguao-quem", textContent: "Convidar" })])
          : el("div", { className: "saguao-assento-botao" }, [el("span", { className: "saguao-mais saguao-mais-vazio" }), el("span", { className: "saguao-quem muted", textContent: "Livre" })]);
        if (d.anfitriao) {
          livre.setAttribute("aria-label", "Assento livre: convidar alguém");
          livre.addEventListener("click", () => {
            const caixa = $("#saguao-convidar");
            if (caixa.tagName === "DETAILS") caixa.open = true;
            caixa.scrollIntoView({ block: "start", behavior: "smooth" });
            const alvo = caixa.querySelector("#saguao-amigos button:not([disabled]), #saguao-nome");
            if (alvo) alvo.focus({ preventScroll: true });
          });
        } else livre.setAttribute("aria-label", "Assento livre");
        assentos.push(el("li", { className: "saguao-assento vazio" }, [livre]));
        continue;
      }
      const li = el("li", { className: "saguao-assento" + (j.estado === "aceito" ? " pronto" : "") + (j.pendente ? " pendente" : "") + (j.voce ? " voce" : "") });
      const acoes = [];
      if (d.anfitriao && j.pendente) acoes.push(botaoReconvidar(j, () => { if (window.rpgFolha) rpgFolha.fechar(); }));
      if (d.anfitriao && !j.voce) {
        if (j.estado === "aceito") acoes.push(botao("Passar anfitrião", () => acao(async () => {
          const ok = await rpgConfirmar({ titulo: "Passar o papel de anfitrião?", texto: j.usuario + " passa a começar a campanha, convidar e remover.",
            confirmar: "Passar", cancelar: "Voltar" });
          if (ok) { if (window.rpgFolha) rpgFolha.fechar(); aplicar(await post("/anfitriao", { usuario: j.usuario })); }
        }), "botao-contorno"));
        acoes.push(botao("Remover", () => acao(async () => {
          const ok = await rpgConfirmar({ titulo: "Remover " + j.usuario + " da sala?", texto: "A pessoa sai da sala e não entra de novo pelo mesmo código.",
            confirmar: "Remover", cancelar: "Voltar" });
          if (ok) { if (window.rpgFolha) rpgFolha.fechar(); aplicar(await post("/remover", { usuario: j.usuario })); }
        }), "botao-contorno"));
      }
      if (!j.voce && window.rpgAmigos && j.relacao !== "amigo" && j.relacao !== "bloqueado") acoes.push(rpgAmigos.botaoAdicionar(j.usuario, j.relacao, recarregar));
      // Convite que a pessoa ainda não abriu não é "escolhendo": é convite pendente.
      const heroi = j.estado === "aceito" ? (j.nome + (j.classe ? " · " + j.classe : "")) : (j.pendente ? "Convite pendente" : "Escolhendo herói…");
      const papel = j.anfitriao ? "anfitrião" : (j.voce ? "você" : "");
      const cartao = el(acoes.length ? "button" : "div", { className: "saguao-assento-botao" }, [
        // Avatar do assento: pronto é verde; quem ainda escolhe o herói fica em âmbar.
        window.rpgRetrato && rpgRetrato.avatar ? rpgRetrato.avatar(j.estado === "aceito" ? { nome: j.nome, retrato: j.retrato, racaId: j.racaId, corpo: j.corpo } : null,
          j.estado === "aceito" ? "online" : (j.pendente ? "offline" : "ocupado")) : null,
        el("span", { className: "saguao-quem" }, [el("strong", { textContent: j.usuario })]),
        el("span", { className: "saguao-estado", textContent: (j.estado === "aceito" ? "Pronto" : (j.pendente ? "Convite pendente" : "Escolhendo")) + (papel ? " · " + papel : "") }),
      ]);
      cartao.title = heroi;
      if (acoes.length) {
        cartao.type = "button";
        cartao.setAttribute("aria-haspopup", "dialog");
        cartao.setAttribute("aria-label", j.usuario + ", " + heroi + (papel ? ", " + papel : "") + ": ver ações");
        cartao.addEventListener("click", () => rpgFolha.abrir({ titulo: j.usuario, subtitulo: heroi + (papel ? " · " + papel : ""),
          corpo: [el("div", { className: "saguao-botoes" }, acoes)], classe: "folha-assento" }));
      }
      li.append(cartao);
      assentos.push(li);
    }
    $("#saguao-assentos").replaceChildren(...assentos);
    // Meu herói: o convidado aceita escolhendo; quem já está pronto pode trocar.
    const meu = $("#saguao-meu");
    if (eu && document.activeElement && document.activeElement.tagName === "SELECT" && meu.contains(document.activeElement)) { /* não redesenha com o seletor aberto */ }
    else if (eu) {
      const sel = el("select", { id: "saguao-heroi" });
      sel.append(...fichas.filter((f) => !f.adormecido).map((f) => el("option", { value: f.id, textContent: f.nome + " · nível " + (f.nivel || 1) })));
      const rotulo = el("label", { htmlFor: "saguao-heroi", textContent: eu.estado === "aceito" ? "Seu herói" : "Qual herói você leva?" });
      if (eu.estado === "aceito") {
        const atual = fichas.find((f) => f.id === eu.personagemId);
        if (atual) sel.value = atual.id;
        sel.addEventListener("change", () => acao(async () => aplicar(await post("/heroi", { personagemId: sel.value }))));
        meu.replaceChildren(rotulo, sel);
      } else {
        meu.replaceChildren(rotulo, sel, botao("Entrar com este herói", () => acao(async () => aplicar(await post("/aceitar", { personagemId: sel.value }))), "botao-selo"),
          botao("Recusar", () => acao(async () => { await post("/sair", {}); $("#grupo-voltar").click(); }), "botao-contorno"));
      }
    }
    liga(d);
    const iniciar = $("#grupo-iniciar");
    iniciar.hidden = !d.anfitriao;
    iniciar.disabled = aceitos.length < (d.minimo || 2);
    iniciar.title = iniciar.disabled ? "Precisa de pelo menos " + (d.minimo || 2) + " prontos" : "";
    // O title não aparece no toque: o motivo fica escrito na tela.
    const aviso = $("#grupo-iniciar-aviso");
    aviso.hidden = iniciar.hidden || !iniciar.disabled;
    aviso.textContent = aviso.hidden ? "" : "Precisa de pelo menos " + (d.minimo || 2) + " prontos para começar (agora: " + aceitos.length + ").";
    $("#saguao-codigo").hidden = !d.anfitriao;
    // Chamar o grupo (só o anfitrião): amigos com 1 clique, nome e código.
    $("#saguao-convidar").hidden = !d.anfitriao;
    if (d.anfitriao) {
      avisarRecusas(d);
      desenharAmigosConvite(d);
      if (window.rpgAmigos && Date.now() - amigosPedidoEm > 20000) {
        amigosPedidoEm = Date.now();
        rpgAmigos.paraConvite().then((lista) => { amigosConvite = lista; if (mesaAtual && mesaAtual.estado === "lobby") desenharAmigosConvite(mesaAtual); }).catch(() => {});
      }
      codigo(d);
    }
    chat(d);
  }

  // "Convidar de novo" para quem ainda não abriu o convite: espera 1 min entre um e outro e a pausa
  // de 5 min quando a pessoa tocou "Agora não" (o servidor confere de novo).
  function tempoCurto(seg) {
    return seg >= 60 ? Math.ceil(seg / 60) + " min" : Math.max(1, Math.ceil(seg)) + " s";
  }
  function botaoReconvidar(j, antes) {
    const b = botao("Convidar de novo", () => acao(async () => { if (antes) antes(); aplicar(await post("/convidar", { usuario: j.usuario })); }), "botao-contorno");
    if (j.reconvidarEm > 0) {
      b.disabled = true;
      b.textContent = "Convidar de novo · " + tempoCurto(j.reconvidarEm);
    }
    return b;
  }

  // Recado para o anfitrião quando alguém responde o aviso do convite: "Agora não" ou "Recusar".
  let recusasVistas = null;
  let recusasMesa = "";
  function avisarRecusas(d) {
    const atuais = (d.pausasConvite || []).map((p) => p.usuario + ":" + p.motivo);
    if (recusasMesa === d.id && recusasVistas) {
      (d.pausasConvite || []).filter((p) => !recusasVistas.has(p.usuario + ":" + p.motivo)).forEach((p) => {
        const texto = p.motivo === "agora_nao" ? p.usuario + " não quer jogar agora."
          : p.usuario + " recusou. Esse jogador pode ser convidado daqui a um tempo.";
        if (window.rpgAviso) rpgAviso.mostrar(texto); else say(texto);
      });
    }
    recusasMesa = d.id;
    recusasVistas = new Set(atuais);
  }

  function desenharAmigosConvite(d) {
    const naSala = new Map(d.jogadores.map((j) => [j.usuario.toLowerCase(), j]));
    const pausas = new Map((d.pausasConvite || []).map((p) => [p.usuario.toLowerCase(), p]));
    const cheia = d.jogadores.length >= (d.maxJogadores || 6);
    $("#saguao-amigos").replaceChildren(...amigosConvite.map((a) => {
      const j = naSala.get(a.usuario.toLowerCase());
      const pausa = pausas.get(a.usuario.toLowerCase());
      let b;
      if (j && j.pendente) b = botaoReconvidar(j);
      else if (j) b = el("span", { className: "muted", textContent: "Na sala" });
      else if (pausa && pausa.segundos > 0) {
        // "Agora não": a pessoa não quer jogar agora; "Recusar": pode ser convidada daqui a um tempo.
        b = botao((pausa.motivo === "agora_nao" ? "Não quer jogar agora · " : "Convidar em ") + tempoCurto(pausa.segundos), () => {}, "botao-contorno");
        b.disabled = true;
      } else b = botao("Convidar", () => acao(async () => aplicar(await post("/convidar", { usuario: a.usuario }))));
      if (!j && cheia) b.disabled = true;
      return el("li", { className: "amigo-cartao" + (a.online ? " amigo-online" : "") }, [
        window.rpgRetrato && rpgRetrato.avatar ? rpgRetrato.avatar(a.heroi, a.status) : null,
        el("div", { className: "amigo-info" }, [el("p", { className: "amigo-nome" }, [el("strong", { textContent: a.usuario }), document.createTextNode(" "),
          el("span", { className: "amigo-status amigo-" + ({ em_campanha: "campanha", em_missao: "missao" }[a.status] || a.status), textContent: a.statusRotulo })]),
        a.heroi ? el("p", { className: "muted", textContent: a.heroi.nome + " · nível " + a.heroi.nivel }) : null]),
        el("div", { className: "amigo-botoes" }, [b]),
      ]);
    }));
    $("#saguao-amigos-vazio").hidden = amigosConvite.length > 0;
  }

  function linkConvite(cod) {
    return location.origin + "/?sala=" + encodeURIComponent(cod);
  }
  // Sala que ficou sem código (passaram o anfitrião para você ou o código venceu): gera sozinho uma vez.
  let codigoPedidoPara = "";
  function codigo(d) {
    const tem = Boolean(d.codigo);
    if (!tem && codigoPedidoPara !== d.id) {
      codigoPedidoPara = d.id;
      post("/codigo").then((r) => { if (r && mesaAtual && mesaAtual.id === r.id) aplicar(r); }).catch(() => {});
    }
    $("#saguao-gerar-codigo").hidden = tem;
    $("#saguao-codigo-caixa").hidden = !tem;
    $("#saguao-codigo-acoes").hidden = !tem;
    if (!tem) return;
    $("#saguao-codigo-valor").textContent = d.codigo;
    const horas = Math.max(1, Math.round((d.codigoExpira - Date.now() / 1000) / 3600));
    $("#saguao-codigo-validade").textContent = "vale por " + horas + " h, até a sala começar ou fechar";
    const texto = "Bora jogar comigo no RPG Multiverso? Entre na minha sala com o código " + d.codigo + ": " + linkConvite(d.codigo);
    $("#saguao-whatsapp").href = "https://wa.me/?text=" + encodeURIComponent(texto);
    $("#saguao-copiar").dataset.texto = texto;
  }

  function chat(d) {
    const lista = $("#saguao-chat-lista");
    const ultima = (d.chat || []).length ? d.chat[d.chat.length - 1].id : 0;
    if (ultima === ultimoChat && lista.childNodes.length) return;
    ultimoChat = ultima;
    const noFim = lista.scrollTop + lista.clientHeight >= lista.scrollHeight - 8;
    // Só texto (textContent): link não vira clicável.
    lista.replaceChildren(...(d.chat || []).map((m) => el("li", { className: "saguao-msg" + (m.sistema ? " sistema" : "") + (m.voce ? " voce" : "") },
      m.sistema ? [el("em", { textContent: m.texto })] : [el("strong", { textContent: m.usuario + ": " }), el("span", { textContent: m.texto })])));
    if (!(d.chat || []).length) lista.append(el("li", { className: "muted saguao-msg", textContent: "Ninguém falou ainda. Diga oi para o grupo." }));
    if (noFim || ultima) lista.scrollTop = lista.scrollHeight;
    // A conversa fica numa gaveta (L6); o número de mensagens aparece na alça.
    const conta = $("#saguao-chat-conta");
    const n = (d.chat || []).filter((m) => !m.sistema).length;
    if (conta) conta.textContent = n ? String(n) : "";
  }

  // Fim da campanha: "Adicionar amigo" para quem jogou junto e ainda não é amigo.
  function fimAmigos(d) {
    const caixa = $("#grupo-fim-amigos");
    const outros = d.estado === "encerrado" && window.rpgAmigos
      ? d.jogadores.filter((j) => !j.voce && j.estado === "aceito" && j.relacao !== "amigo" && j.relacao !== "bloqueado") : [];
    caixa.hidden = !outros.length;
    if (!outros.length) return;
    caixa.replaceChildren(el("p", { className: "inv-bloco-titulo", textContent: "Jogaram com você" }),
      el("ul", { className: "amigos-lista" }, outros.map((j) => el("li", { className: "amigo-cartao" }, [
        el("div", { className: "amigo-info" }, [el("p", { className: "amigo-nome" }, [el("strong", { textContent: j.usuario })]),
          // "Jogaram com você: erick" (Fase 1d): o herói do parceiro tinha o nome de quem lia, e a linha parecia
          // ser você mesmo. A conta vem em destaque e o herói vem rotulado como herói.
          el("p", { className: "muted", textContent: j.nome ? "herói: " + j.nome : "" })]),
        el("div", { className: "amigo-botoes" }, [rpgAmigos.botaoAdicionar(j.usuario, j.relacao, recarregar)]),
      ]))));
  }

  function post(sufixo, corpo) {
    return api("/api/grupos/" + mesaAtual.id + sufixo, { method: "POST", body: JSON.stringify(corpo || {}) });
  }
  function aplicar(d) {
    if (!d) return;
    mesaAtual = d;
    renderizar(d);
  }
  async function recarregar() {
    if (mesaAtual) aplicar(await api("/api/grupos/" + mesaAtual.id));
  }

  $("#saguao-nome-form").addEventListener("submit", (evento) => {
    evento.preventDefault();
    const nome = $("#saguao-nome").value.trim();
    if (!nome || !mesaAtual) return;
    acao(async () => {
      aplicar(await post("/convidar", { usuario: nome }));
      $("#saguao-nome").value = "";
      say("Convite enviado para " + nome + ".");
    });
  });
  $("#saguao-gerar-codigo").addEventListener("click", () => acao(async () => aplicar(await post("/codigo"))));
  $("#saguao-copiar").addEventListener("click", () => acao(async () => {
    const texto = $("#saguao-copiar").dataset.texto || "";
    try { await navigator.clipboard.writeText(texto); say("Convite copiado. Cole no WhatsApp do grupo."); }
    catch (e) { say("Não deu para copiar. O código é " + $("#saguao-codigo-valor").textContent + "."); }
  }));
  // UX5-05 (E3): no computador a conversa fica aberta na coluna da direita do saguão; no celular é uma gaveta.
  const chatLargo = window.matchMedia ? window.matchMedia("(min-width: 64rem)") : null;
  const abrirChatLargo = () => { if (chatLargo && chatLargo.matches) $("#saguao-chat").open = true; };
  abrirChatLargo();
  if (chatLargo && chatLargo.addEventListener) chatLargo.addEventListener("change", abrirChatLargo);
  $("#saguao-chat-form").addEventListener("submit", (evento) => {
    evento.preventDefault();
    const campo = $("#saguao-chat-texto");
    const texto = campo.value.trim();
    if (!texto || !mesaAtual) return;
    acao(async () => {
      aplicar(await post("/chat", { texto }));
      campo.value = "";
    });
  });

  // Ficha, mochila, mapa e ideias (padrão da missão): módulo à parte, baixado só quando a mesa abre
  // (static/grupo-ferramentas.js), para a primeira tela não engordar.
  let ferramentasModulo = null;
  function ferramentas(d) {
    ferramentasModulo = ferramentasModulo || import("/static/grupo-ferramentas.js?v=5").then((m) => {
      m.ligar({ mesa: () => mesaAtual, acao, aoMudar: aplicar });
      return m;
    });
    ferramentasModulo.then((m) => m.atualizar(d)).catch((erro) => console.warn("O painel do herói não abriu:", erro));
  }

  // Rolagens da rodada que este navegador ainda não viu (o id é "mesa|rodada|jogador").
  function rolagensDaRodada(d, rodada) {
    const vistasAgora = vistas();
    return (d.rolagens || []).filter((r) => r.mesa && String(r.id).split("|")[1] === String(rodada) && !vistasAgora.includes(r.id))
      .sort((a, b) => a.ordem - b.ordem);
  }

  // Dados da rodada, no padrão da missão: cada rolagem com a mesa de quem rolou, uma depois da outra, dentro
  // da crônica. A sua espera o "Lançar" (como na missão); as dos outros rolam sozinhas. A cena aparece depois.
  function encenar(host, rolagens, cena, texto) {
    filaDados = filaDados.then(async () => {
      const mesa = $("#grupo-mesa");
      mesa.dataset.mesaRolando = "";
      try {
        mesaModulo = mesaModulo || await import("/static/mesa/mesa-jogo.js?v=19");
        // O ritmo (Normal/Rápido) é de quem assiste: vem do perfil deste jogador.
        const visualMeu = typeof visualDaMesa === "function" ? visualDaMesa() : {};
        for (const r of rolagens) {
          host.scrollIntoView({ block: "nearest" });
          await mesaModulo.jogarPedido(host, r.mesa, r.voce
            ? { ...visualMeu }
            : { ...(r.visual || {}), ritmo: visualMeu.ritmo, semClique: true, titulo: "Rolagem de " + r.nome, ator: r.nome });
        }
      } catch (erro) {
        console.warn("Mesa de dados não abriu:", erro);
      } finally {
        delete mesa.dataset.mesaRolando;
        cena.hidden = false;
        cena.scrollIntoView({ block: "nearest" });
        if (lerCenas && window.rpgVoz) window.rpgVoz.ler(texto);
      }
    });
  }

  // Combate no padrão da missão (Fase 0): inimigos da sua cena com PV e CA, mais a ordem da rodada. Na mesa em grupo
  // cada herói age na ordem dos assentos e os inimigos respondem a cada um; é essa a ordem mostrada.
  function desenharCombateDaMesa(d) {
    const host = $("#grupo-combate");
    if (d.estado !== "ativo" || !d.meuMundo || typeof window.rpgDesenharCombate !== "function") {
      host.hidden = true;
      return;
    }
    const ordem = el("section", { className: "cena-iniciativa" }, [
      el("p", { className: "cena-iniciativa-titulo", textContent: "Ordem da rodada" }),
      el("ol", { className: "cena-iniciativa-ordem" }, d.jogadores.filter((j) => j.estado === "aceito").map((j) => {
        const li = el("li", { textContent: j.voce ? "Você" : j.nome || j.usuario });
        li.dataset.heroi = j.voce ? "true" : "false";
        return li;
      })),
      el("small", { textContent: "Cada herói age na ordem dos assentos; os inimigos respondem a cada um." }),
    ]);
    ordem.setAttribute("aria-label", "Ordem da rodada");
    window.rpgDesenharCombate(host, d.meuMundo, undefined, ordem);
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
        $("#grupo-pronto").disabled = Boolean(mesaAtual) && !estadoDoPronto(mesaAtual).habilitado;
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
  $("#grupo-retomar").addEventListener("click", () => acao(async () => aplicar(await post("/retomar"))));
  $("#grupo-pausar").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar({
      titulo: "Pausar a campanha?",
      texto: "Tudo fica salvo: a mesma rodada, as fichas e o mapa. Qualquer jogador da mesa retoma de onde parou, hoje ou outro dia. Quem já marcou pronto recebe o turno de volta.",
      confirmar: "Pausar",
      cancelar: "Seguir jogando",
    });
    if (ok) aplicar(await post("/pausar"));
  }));
  $("#grupo-sozinho-continuar").addEventListener("click", () => acao(async () => aplicar(await post("/sozinho", { escolha: "continuar" }))));
  $("#grupo-sozinho-encerrar").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar({
      titulo: "Encerrar a campanha?",
      texto: "A campanha termina aqui, sem recompensa desta noite. Seu herói, a ficha e os itens continuam.",
      confirmar: "Encerrar",
      cancelar: "Continuar jogando",
    });
    if (ok) aplicar(await post("/sozinho", { escolha: "encerrar" }));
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
  $("#grupo-sair").addEventListener("click", () => acao(async () => {
    const fechar = mesaAtual.estado === "lobby" && mesaAtual.anfitriao;
    const ok = await rpgConfirmar(fechar ? {
      titulo: "Fechar a sala?",
      texto: "Os convites e o código param de valer. Para sair sem fechar, passe o papel de anfitrião antes.",
      confirmar: "Fechar a sala",
      cancelar: "Ficar na sala",
    } : {
      titulo: "Sair desta mesa?",
      texto: "Você não volta para esta campanha depois de sair.",
      confirmar: "Sair da mesa",
      cancelar: "Ficar na mesa",
    });
    if (!ok) return;
    const jogou = mesaAtual.estado === "ativo";
    const novos = mesaAtual.jogadores.some((j) => !j.voce && j.estado === "aceito" && j.relacao !== "amigo" && j.relacao !== "bloqueado");
    await api("/api/grupos/" + mesaAtual.id + "/sair", { method: "POST", body: "{}" });
    $("#grupo-voltar").click();
    // Ao sair no meio da campanha: a aba Amigos mostra "Jogaram com você" com "Adicionar amigo".
    if (jogou && novos && window.irParaTela) {
      irParaTela("amigos");
      if (window.rpgAmigos) rpgAmigos.carregar().catch(() => {});
    }
  }));
  $("#grupo-voltar").addEventListener("click", () => {
    clearTimeout(espera);
    if (window.rpgAmigos) setTimeout(() => rpgAmigos.avisos(), 0);
    document.title = "RPG Multiverso";
    $("#grupo-mesa").hidden = true;
    mostrarLobby();
    atualizarSaguao();
    if (window.irParaTela) irParaTela("grupo");
    carregar().catch((erro) => say(erro.message));
  });
  $("#grupo-fim-voltar").addEventListener("click", () => $("#grupo-voltar").click());
  $("#tela-tab-grupo").addEventListener("click", () => carregar().catch((erro) => say(erro.message)));

  window.rpgGrupo = { carregar, personagens, abrir };
  if (typeof fichasAtuais !== "undefined" && Array.isArray(fichasAtuais)) personagens(fichasAtuais);
})();
