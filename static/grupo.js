// Mesa em grupo: as mesas em Aventuras (Em andamento e Histórico) e a mesa ao vivo, de campanha ou de missão. Usa api(), say() e mostrarLobby() do app.js.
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
  let mesaModulo = null;
  let filaDados = Promise.resolve();  // rolagens em ordem, uma mesa de cada vez
  // Cartão 323: lances na fila (ou rolando) e a última resposta cujo PV está à vista (vistaDaRodada).
  let dadosNaFila = 0;
  let mesaNaTela = null;
  let mesaVista = null;
  let ultimaMensagem = 0;
  // Ids já desenhados na crônica: refresh, reconexão ou duas respostas cruzadas não repetem texto.
  const mensagensVistas = new Set();
  let lerCenas = false;  // a voz só lê cenas que chegam com a mesa aberta (não a crônica inteira ao entrar)
  // Texto do mestre já desenhado: a mesma narração (abertura) nunca aparece duas vezes no log, nem se
  // chegar com outro id numa resposta cruzada do polling.
  const narracoesVistas = new Set();
  // Quem a mesa espera nesta rodada: aceito, sem ação pronta, com turnos e de pé.
  const falta = (j) => j.estado === "aceito" && !j.pronto && !j.limiteIa && (j.vida == null || j.vida > 0);
  // A cena nova do narrador se revela frase a frase (Onda 4, pendência da Onda 3); a crônica antiga fica parada.
  const revelarCena = (p) => { if (lerCenas && window.rpgAnimar) rpgAnimar.revelar(p); };
  // "Taro (novato_solo11)": heróis de nome igual ficam distinguíveis pelo nome de usuário.
  // Auditoria de UX (A10): dentro da ficção (crônica, "Faltam", assentos) só o nome do herói; sem herói, um genérico.
  // O login da conta nunca aparece no lugar do herói, nem entre parênteses ao lado dele.
  // Heróis de mesmo nome em contas diferentes ("Faltam: Taro, Taro, Taro") se distinguem pelo assento, não pelo login.
  let homonimos = new Map();
  function marcarHomonimos(jogadores) {
    const porNome = new Map();
    (jogadores || []).forEach((j) => { if (j.nome) porNome.set(j.nome, [...(porNome.get(j.nome) || []), j]); });
    homonimos = new Map();
    porNome.forEach((lista) => {
      if (lista.length > 1) lista.forEach((j) => homonimos.set(j.usuario, j.nome + " (" + (Number(j.assento) + 1) + "º assento)"));
    });
  }
  function quem(nome, inicio = true, usuario = "") {
    if (nome && usuario && homonimos.has(usuario)) return homonimos.get(usuario);
    return nome || (inicio ? "Um herói" : "um herói");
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
        motivo: "O mestre está narrando. Escreva a próxima ação; o botão volta quando a cena chegar." };
    }
    return { habilitado: true, rotulo: pronto ? "Desmarcar pronto" : "Marcar pronto", motivo: "" };
  }

  // Fase 4.2+4.4: a mesa joga uma campanha ou uma missão; os textos seguem isso.
  function que(d) { return d && d.tipo === "missao" ? "missão" : "campanha"; }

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

  // ------------------------------------------------------------------ lobby: as mesas em Aventuras
  function personagens(lista) {
    fichas = lista || [];
  }

  // As mesas moram em Aventuras, no cartão da aventura delas: static/aventuras.js as recebe por "rpg:mesas" e usa
  // linha(mesa) no detalhe (convite com a escolha do herói, entrar, rever) e abandonar(mesa) no cartão.
  async function carregar() {
    const dados = await api("/api/grupos").catch((erro) => { chegou("mesas", true); throw erro; });
    const mesas = dados.mesas || [];
    const espera = (m) => m.meuEstado === "convidado" || Boolean(m.anfitriaoPassou) || (m.estado === "ativo" && m.suaVez && !m.pausada);
    const pendentes = mesas.filter((m) => m.estado !== "encerrado" && espera(m)).length;
    const cont = document.querySelector('[data-contador="grupo"]');
    if (cont) { cont.textContent = String(pendentes || ""); cont.hidden = !pendentes; cont.dataset.urgente = "true"; }
    document.dispatchEvent(new CustomEvent("rpg:mesas", { detail: { mesas } }));
    return dados;
  }

  function cartao(m) {
    const li = el("li", { className: "mesa-linha" });
    const noite = m.ato && m.ato.total > 1 ? "Noite " + m.ato.numero + " de " + m.ato.total + " · " : "";
    const fim = (m.resultado === "vitoria" ? "Concluída" : m.resultado === "derrota" ? "Derrota" : "Encerrada")
      + (m.atualizada ? " em " + new Date(m.atualizada * 1000).toLocaleDateString("pt-BR") : "");
    const estados = { lobby: "Na sala de espera", ativo: (m.pausada ? "Pausada · " : "Em jogo · ") + noite + "rodada " + m.rodada, encerrado: fim };
    // O próprio convite de quem abriu a sala mora no saguão (cartão 147): aqui ela é a sala dele, "Ir para a sala".
    const convidado = m.meuEstado === "convidado" && !m.anfitriao;
    const info = el("div", { className: "mesa-linha-info" }, [
      el("strong", { textContent: m.titulo }),
      el("p", { className: "muted", textContent: (convidado ? "Convite de " + m.anfitriaoNome : estados[m.estado]) }),
      el("p", { className: "grupo-jogadores", textContent: m.jogadores.map((j) => (j.nome || "um convidado") + (j.estado === "convidado" && j.nome ? " (convidado)" : "")).join(", ") }),
    ]);
    const acoes = el("div", { className: "mesa-linha-acoes" });
    if (convidado) {
      const sel = el("select");
      sel.setAttribute("aria-label", "Seu herói para " + m.titulo);
      sel.append(...fichas.filter((f) => !f.adormecido).map((f) => el("option", { value: f.id, textContent: f.nome })));
      acoes.append(sel, botao("Aceitar", () => acao(async () => {
        const d = await api("/api/grupos/" + m.id + "/aceitar", { method: "POST", body: JSON.stringify({ personagemId: sel.value }) });
        await abrir(d.id);
      }), "botao-selo"), botao("Recusar", () => acao(async () => {
        await api("/api/grupos/" + m.id + "/sair", { method: "POST", body: "{}" });
        await carregar();
      }), "botao-contorno"));
      if (window.rpgSelecaoUnica) window.rpgSelecaoUnica(sel);
    } else {
      // Fase 1d: a mesa pausada abre com "Retomar de onde parou" (static/grupo-ferramentas.js).
      const b = botao(m.estado === "encerrado" ? "Rever" : m.estado === "lobby" ? "Ir para a sala" : (m.suaVez && !m.pausada ? "Sua ação" : "Entrar na mesa"),
        () => acao(() => abrir(m.id)), m.estado === "encerrado" ? "botao-contorno" : "botao-selo");
      b.setAttribute("aria-label", b.textContent + ": " + m.titulo);
      acoes.append(b);
    }
    li.append(info, acoes);
    return li;
  }

  // Sair da mesa tem UMA pergunta (cartão 194): a mesma pelo Abandonar de Aventuras e pelo botão de dentro da sala. O título e
  // o botão dizem o que acontece (fechar a sala, sair da sala, sair da mesa); nada se perde além da partida, fora a Liga.
  function perguntaSair(m) {
    if (m.estado === "lobby" && m.anfitriao) {
      return { titulo: "Fechar a sala?", confirmar: "Fechar a sala", cancelar: "Ficar na sala",
        texto: "A sala fecha: os convites e o link param de valer. Para sair sem fechar, passe o papel de anfitrião antes." };
    }
    if (m.estado === "lobby") {
      return { titulo: "Sair da sala?", confirmar: "Sair da sala", cancelar: "Ficar na sala",
        texto: "Você sai da sala de espera. A aventura volta para Para jogar." };
    }
    return { titulo: "Sair desta mesa?", confirmar: "Sair da mesa", cancelar: "Ficar na mesa",
      texto: "Você sai da mesa e não volta para ela; a aventura volta para Para jogar, do começo. Se a noite vale pela Liga Ranqueada, sair no meio tira 1 Fragmento." };
  }
  // O rótulo do botão que leva a essa pergunta, nas linhas do detalhe de Aventuras.
  const rotuloSair = (m) => perguntaSair(m).confirmar;

  // "Abandonar" no cartão de Aventuras: o mesmo sair da mesa.
  async function abandonar(m) {
    const ok = await rpgConfirmar(perguntaSair(m));
    if (!ok) return;
    await api("/api/grupos/" + m.id + "/sair", { method: "POST", body: "{}" });
    await carregar();
    say("Aventura abandonada. Ela está de novo em Para jogar.");
  }

  // ------------------------------------------------------------------ a mesa
  async function abrir(id) {
    clearTimeout(espera);
    // Mesma tela de carregamento da missão solo (static/carregando.js): só aparece se a espera passar de 300 ms.
    const pedido = api("/api/grupos/" + id);
    const d = await (window.rpgCarregando ? window.rpgCarregando.durante(pedido) : pedido);
    // O campo é compartilhado entre mesas. Só preserve o rascunho ao reabrir a mesma.
    if (mesaAtual?.id !== d.id) {
      const campo = $("#grupo-texto");
      delete campo.dataset.sujo;
      campo.value = d.minhaAcao?.texto || "";
      $("#saguao-chat-texto").value = "";
    }
    mesaAtual = d;
    mesaNaTela = null;
    ultimoChat = -1;
    amigosPedidoEm = 0;
    ultimaMensagem = 0;
    mensagensVistas.clear();
    narracoesVistas.clear();
    for (const tipo in hudMemoria) delete hudMemoria[tipo];
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = true;
    $("#grupo-mesa").hidden = false;
    $("#grupo-log").replaceChildren();
    lerCenas = false;  // a crônica antiga não é lida ao abrir a mesa; só as cenas que chegam daqui em diante
    renderizar(d);
    lerCenas = true;
    if (window.rpgPrepararAnimacao) rpgPrepararAnimacao(); // Onda 4: a vez nas cartas e a cena se revelando
    agendar();
    // Mesa espelho (22/12): o topo fica à vista ao abrir, na sala de espera (o link da sala) e com a partida
    // rolando (foto do herói, moedas, sininho, Vida/PE/XP), como na missão: o foco não rola a página até a crônica.
    $("#grupo-log").focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }

  // Mesa espelho (22/12, QA do dono): Vida, PE e XP do SEU herói logo abaixo do objetivo, no lugar e no formato
  // da missão (o mesmo medidorHud do app.js, os mesmos estilos .cena-estado/.hud-medidor). PV e PE são os desta
  // noite (d.meuMundo); o XP vem do topo da mesa (d.meuTopo, a mesma fonte do lobby).
  const hudMemoria = {};
  function desenharHud(d) {
    const estado = $("#grupo-estado");
    const mundo = d.meuMundo;
    const medidor = window.rpgMedidorHud;
    estado.hidden = !mundo || typeof medidor !== "function" || (d.estado !== "ativo" && d.estado !== "encerrado");
    if (estado.hidden) { estado.replaceChildren(); return; }
    const vidaMax = Math.max(1, Number(mundo.vidaMax || 1));
    const vida = Number(mundo.vida || 0);
    const critico = d.estado === "ativo" && vida <= Math.ceil(vidaMax / 4);
    estado.dataset.critico = critico ? "true" : "false";
    const vidaHud = medidor("vida", "Vida", vida, vidaMax, mundo.vidaTemp ? "+" + mundo.vidaTemp + " temp." : "", hudMemoria);
    if (critico) vidaHud.append(el("span", { className: "hud-etiqueta", textContent: "Ferido" }));
    const filhos = [vidaHud];
    if (mundo.peMax) filhos.push(medidor("pe", "PE", Number(mundo.pe ?? mundo.energia ?? 0), Number(mundo.peMax), "", hudMemoria));
    const topo = d.meuTopo || {};
    if (topo.xpProximoNivel != null) {
      filhos.push(medidor("xp", "XP", Number(topo.xp || 0), Number(topo.xpProximoNivel), "até o nível " + (Number(topo.nivel || 1) + 1), hudMemoria));
    }
    estado.replaceChildren(...filhos);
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
    // Cartão 323: com dado na fila (ou chegando nesta resposta), o PV e o resultado esperam o dado (vistaDaRodada).
    if (!dadosNaFila && !rolagemChegando(d)) mesaNaTela = d;
    d = vistaDaRodada(d, mesaNaTela);
    mesaVista = d;
    marcarHomonimos(d.jogadores);
    // Bug 15 (15/12): o aviso do saguão ("Você entrou na sala…") sai quando a partida começa.
    if (d.estado !== estadoVisto) {
      if (estadoVisto === "lobby") say("");
      estadoVisto = d.estado;
    }
    $("#grupo-titulo").textContent = d.titulo;
    document.title = d.titulo + " · RPG Multiverso";
    const noite = d.ato && d.ato.total > 1 ? "Noite " + d.ato.numero + " de " + d.ato.total + (d.ato.titulo ? ": " + d.ato.titulo : "") + " · " : "";
    $("#grupo-meta").textContent = d.estado === "ativo" ? noite + "Rodada " + d.rodada + (d.frentes && d.frentes.length ? "" : (d.lugar ? " · " + d.lugar : "")) : "";
    // Objetivo e marcos
    const marcos = $("#grupo-marcos");
    // Objetivo aqui, como na missão; os marcos ficam no painel do herói, aba Missão (static/grupo-ferramentas.js).
    // Cartão 105: 1 linha no alto da narração; o toque (ou Enter) abre a aba Missão, com o objetivo inteiro.
    marcos.replaceChildren(el("p", { className: "grupo-objetivo", textContent: d.objetivo || "", tabIndex: 0, title: "Ver o objetivo completo" }));
    marcos.firstChild.setAttribute("role", "button");
    desenharHud(d);
    // O círculo do topo é o herói que você levou para esta mesa (app.js, atualizarAvatarTopo).
    const meuNaMesa = (d.jogadores || []).find((j) => j.voce);
    if (window.rpgHeroiDoTopo) window.rpgHeroiDoTopo(meuNaMesa && meuNaMesa.personagemId);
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
    // Jogadores: quem está pronto, vida; a vez (Mesa Viva, Onda 4) é de quem a mesa espera.
    const vez = d.estado === "ativo" && !d.narrando;
    $("#grupo-jogadores").replaceChildren(...d.jogadores.map((j) => {
      const card = el("div", { className: "grupo-heroi" + (j.voce ? " voce" : "") + (j.pronto ? " pronto" : "") + (vez && falta(j) ? " vez" : "") });
      // PV temporários à vista (bug 7 do playtest de 15/12).
      const vida = j.vidaMax ? j.vida + "/" + j.vidaMax + " PV" + (j.vidaTemp ? " +" + j.vidaTemp + " temp." : "") + (j.furia ? " · Em Fúria" : "") : "";
      card.append(el("p", { className: "grupo-heroi-nome", textContent: quem(j.nome, true, j.usuario) + (j.anfitriao ? " · anfitrião" : "") }),
        el("p", { className: "muted", textContent: [vida, j.frenteNome].filter(Boolean).join(" · ") }),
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
    if (window.rpgAnimar) rpgAnimar.vez($("#grupo-jogadores"));
    // Crônica: só acrescenta o que é novo
    const log = $("#grupo-log");
    const novas = d.mensagens.filter((m) => m.id > ultimaMensagem && !mensagensVistas.has(m.id));
    const cenas = [];
    let aguarda = null;  // a cena que espera o dado: as linhas de sistema da mesma rodada (derrota, recompensa) vão com ela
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
      if (m.papel === "jogador") p.append(el("strong", { textContent: quem(m.nome, true, m.usuario) + ": " }));
      // Sem emoji na crônica da mesa (auditoria de UX, A04): as linhas do motor trazem ⚖️, ⛓, 🔔…
      p.append(el("span", { textContent: typeof semEmoji === "function" ? semEmoji(m.texto) : m.texto }));
      if (rolagens.length) {
        // Como na missão: os dados rolam dentro da crônica, antes da cena, e a cena só aparece depois deles.
        const host = el("div", { className: "mesa-turno" });
        p.hidden = true;
        log.append(host, p);
        rolagens.forEach((r) => marcarVista(r.id));
        aguarda = { rodada: m.rodada, nos: [] };
        encenar(host, rolagens, p, m.texto, aguarda.nos);
      } else if (aguarda && m.papel === "sistema" && m.rodada === aguarda.rodada) {
        p.hidden = true;
        log.append(p);
        aguarda.nos.push(p);
      } else { log.append(p); revelarCena(p); }
    });
    if (novas.length) log.scrollTop = log.scrollHeight;
    // Voz do narrador (app.js, mesmas preferências da missão): lê a cena nova da rodada, se a voz está ligada.
    if (lerCenas && cenas.length && window.rpgVoz) window.rpgVoz.ler(cenas.join("\n\n"));
    ferramentas(d);
    // Fase 1d: o topo (Runas, nível e o contador único de turnos) atualiza a cada resposta da mesa.
    if (d.meuTopo && window.rpgTopoDaMesa) window.rpgTopoDaMesa(d.meuTopo);
    hudMesa(d);
    // Saguão (sala de espera) x rodada x fim
    const lobby = $("#grupo-preparo");
    const form = $("#grupo-acao");
    form.toggleAttribute("data-solo", Boolean(d.solo));
    $("#grupo-encerrar").textContent = d.solo ? "Encerrar partida" : "Encerrar para todos";
    $("#grupo-texto").placeholder = d.solo ? "O que você faz?" : "Escreva sua ação em até 1.500 caracteres.";
    $("#grupo-dica").textContent = d.solo ? "Enter envia · Shift+Enter quebra a linha." : "Enter marca pronto · Shift+Enter quebra a linha. Dá para desmarcar e mudar até todos ficarem prontos.";
    lobby.hidden = d.estado !== "lobby";
    form.hidden = d.estado !== "ativo" || Boolean(d.pausa);
    // Sala fechada: ninguém está "Na mesa"; só o painel do fim aparece (regra do Erick, 21/12).
    $("#grupo-jogadores").hidden = d.solo || d.estado === "lobby" || d.estado === "cancelado";
    $("#grupo-fim").hidden = d.estado !== "encerrado" && d.estado !== "cancelado";
    $("#grupo-sair").textContent = d.estado === "lobby" ? (d.anfitriao ? "Fechar a sala" : "Sair da sala") : "Sair da mesa";
    $("#grupo-sair").hidden = d.estado === "encerrado" || d.estado === "cancelado";
    // A anfitriã encerra a campanha em jogo para todos, pausada ou não (Bambu, cartões 140/11). Sozinho, vale o
    // "Encerrar a partida" do aviso de quem sobrou.
    $("#grupo-encerrar").hidden = !(d.estado === "ativo" && d.anfitriao && !d.narrando && !(d.sozinho && !d.sozinhoDecidido));
    if (d.estado === "encerrado") {
      const q = que(d);
      const fins = { vitoria: q[0].toUpperCase() + q.slice(1) + " concluída! Cada herói recebeu XP e Runas.", abandonada: "Todos deixaram a mesa. A " + q + " foi encerrada.",
        derrota: "Todos os heróis caíram. Fim da " + q + ".",
        inativa: "A " + q + " foi encerrada depois de 30 minutos sem nenhuma ação.", encerrada: "A " + q + " foi encerrada." };
      // O que o seu herói ganhou, item por item (bug 1 do playtest de 15/12): a linha "Recompensa de <herói>" do registro.
      const meu = (d.jogadores || []).find((j) => j.voce) || {};
      const ganho = [...(d.mensagens || [])].reverse().find((m) => m.papel === "sistema" && meu.nome && m.texto.startsWith("Recompensa de " + meu.nome + ":"));
      $("#grupo-fim-texto").textContent = (fins[d.resultado] || "A " + q + " terminou.") + (ganho ? " " + ganho.texto : "");
    }
    // Liga Ranqueada: a noite ranqueada fechou e você ainda não viu o resultado (o pós-partida abre por cima).
    if (d.ligaPendente) window.rpgRankings?.posPartida?.();
    // Sobrou só você: encerrar ou continuar sozinho (a mesa não trava esperando quem saiu).
    $("#grupo-sozinho").hidden = !(d.estado === "ativo" && d.sozinho && !d.sozinhoDecidido);
    if (d.estado === "cancelado") $("#grupo-fim-texto").textContent = avisoSalaFechada(d);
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
      $("#grupo-pronto").textContent = d.solo && !pronto && !d.narrando ? "Agir" : estadoPronto.rotulo;
      $("#grupo-pronto").title = estadoPronto.motivo;
      $("#grupo-pronto").classList.toggle("botao-contorno", pronto);
      const faltam = d.jogadores.filter(falta).map((j) => quem(j.nome, false, j.usuario));
      // O aviso de quem está sem turnos e o botão Pausar vêm de static/grupo-ferramentas.js (Fase 1d).
      // A anfitriã saiu no meio (cartão 140): quem ficou lê a troca aqui, no painel fixo, não só na crônica.
      const troca = d.anfitriaoTroca ? d.anfitriaoTroca.de + " saiu da mesa. Agora " + (d.anfitriao ? "você é" : d.anfitriaoTroca.para + " é") + " o anfitrião. " : "";
      $("#grupo-status").textContent = troca + (d.narrando ? estadoPronto.motivo
        : (faltam.length ? `Faltam ${faltam.length} de ${d.jogadores.filter((j) => j.estado === "aceito").length}: ${faltam.join(", ")}.` : "Todos prontos."));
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

  // Sala pública (cartão 351): o anfitrião deixa a sala na lista de Aventuras, Salas. Ela nasce privada.
  function salaPublica(d) {
    const caixa = $("#saguao-publica");
    caixa.hidden = !d.anfitriao;
    if (caixa.hidden) return;
    $("#saguao-publica-chave").setAttribute("aria-checked", String(Boolean(d.publica)));
    $("#saguao-publica-vale").textContent = d.publica ? "Aparece em Aventuras, Salas: quem tocar nela entra."
      : "Privada: só entra quem você chamar ou tiver o link.";
  }
  $("#saguao-publica-chave").addEventListener("click", () => {
    if (!mesaAtual) return;
    const ligada = $("#saguao-publica-chave").getAttribute("aria-checked") !== "true";
    acao(async () => aplicar(await post("/publica", { ligada })));
  });

  // Pedidos para entrar (cartão 349): o amigo de alguém da sala pública pede pela lista de amigos e o pedido chega aqui,
  // só para o anfitrião, com prazo curto. Um aviso flutuante quando chega um novo.
  let pedidosVistos = new Set();
  function pedidosDeEntrada(d) {
    const lista = d.pedidos || [];
    $("#saguao-pedidos").hidden = !lista.length;
    lista.filter((x) => !pedidosVistos.has(d.id + ":" + x.usuario)).forEach((x) => {
      const texto = x.usuario + " pediu para entrar na sala.";
      if (window.rpgAviso) rpgAviso.mostrar(texto); else say(texto);
    });
    pedidosVistos = new Set(lista.map((x) => d.id + ":" + x.usuario));
    $("#saguao-pedidos-lista").replaceChildren(...lista.map((x) => el("li", { className: "amigo-cartao" }, [
      el("div", { className: "amigo-info" }, [el("p", { className: "amigo-nome" }, [el("strong", { textContent: x.usuario })]),
        el("p", { className: "muted", textContent: (x.heroi ? "herói: " + x.heroi + " · " : "") + "vence em " + tempoCurto(x.segundos) })]),
      el("div", { className: "amigo-botoes" }, [
        botao("Aceitar", () => acao(async () => aplicar(await post("/pedidos/aceitar", { usuario: x.usuario }))), "botao-selo"),
        botao("Recusar", () => acao(async () => aplicar(await post("/pedidos/recusar", { usuario: x.usuario }))), "botao-contorno"),
      ]),
    ])));
  }

  function saguao(d) {
    const aceitos = d.jogadores.filter((j) => j.estado === "aceito");
    const eu = d.jogadores.find((j) => j.voce);
    // Cartão 147: quem abriu a sala também começa convidado dela e vê o mesmo convite dos outros.
    const convite = Boolean(eu && eu.estado === "convidado");
    $("#grupo-preparo-texto").textContent = convite ? "Escolha o herói que vai levar para entrar na mesa."
      : d.anfitriao ? aceitos.length + " de " + d.jogadores.length + " prontos. Comece quando o grupo estiver na call (mínimo " + d.minimo + " prontos)."
        : "Esperando o anfitrião começar a " + que(d) + ".";
    // Assentos (UX5-04, L6): grade 3×2 de avatares redondos com o nome e "Pronto" ou "Escolhendo". O toque no
    // assento abre a ficha do herói na folha, com as ações (passar anfitrião, remover, adicionar amigo); o "+" do
    // assento livre leva ao "Chamar o grupo" (só o anfitrião convida).
    const porAssento = new Map(d.jogadores.map((j) => [j.assento, j]));
    const assentos = [];
    // Todas as vagas levam à mesma lista. Só a primeira precisa oferecer o convite.
    let podeConvidar = d.anfitriao;
    for (let i = 0; i < (d.maxJogadores || 8); i++) {
      const j = porAssento.get(i);
      if (!j) {
        const livre = podeConvidar
          ? el("button", { type: "button", className: "saguao-assento-botao" }, [el("span", { className: "saguao-mais", textContent: "+" }), el("span", { className: "saguao-quem", textContent: "Convidar" })])
          : el("div", { className: "saguao-assento-botao" }, [el("span", { className: "saguao-mais saguao-mais-vazio" }), el("span", { className: "saguao-quem muted", textContent: "Livre" })]);
        if (podeConvidar) {
          podeConvidar = false;
          livre.setAttribute("aria-label", "Assento livre: convidar alguém");
          livre.addEventListener("click", () => {
            const caixa = $("#saguao-convidar");
            if (caixa.tagName === "DETAILS") caixa.open = true;
            caixa.scrollIntoView({ block: "start", behavior: "smooth" });
            const alvo = caixa.querySelector("#saguao-amigos button:not([disabled])") || $("#saguao-copiar-link");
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
          const ok = await rpgConfirmar({ titulo: "Passar o papel de anfitrião?", texto: quem(j.nome) + " passa a começar a partida, convidar e remover.",
            confirmar: "Passar", cancelar: "Voltar" });
          if (ok) { if (window.rpgFolha) rpgFolha.fechar(); aplicar(await post("/anfitriao", { usuario: j.usuario })); }
        }), "botao-contorno"));
        acoes.push(botao("Remover", () => acao(async () => {
          const ok = await rpgConfirmar({ titulo: "Remover " + (j.nome || "este convidado") + " da sala?", texto: "A pessoa sai da sala e não entra de novo pelo mesmo link.",
            confirmar: "Remover", cancelar: "Voltar" });
          if (ok) { if (window.rpgFolha) rpgFolha.fechar(); aplicar(await post("/remover", { usuario: j.usuario })); }
        }), "botao-contorno"));
      }
      if (!j.voce && window.rpgAmigos && j.relacao !== "amigo" && j.relacao !== "bloqueado") acoes.push(rpgAmigos.botaoAdicionar(j.usuario, j.relacao, recarregar));
      // Convite que a pessoa ainda não abriu não é "escolhendo": é convite pendente.
      const heroi = j.estado === "aceito" ? (j.nome + (j.classe ? " · " + j.classe : "")) : (j.pendente ? "Convite pendente" : "Escolhendo herói…");
      const papel = j.anfitriao ? "anfitrião" : (j.voce ? "você" : "");
      const comFicha = j.estado === "aceito";
      const cartao = el(comFicha || acoes.length ? "button" : "div", { className: "saguao-assento-botao" }, [
        // Avatar do assento: pronto é verde; quem ainda escolhe o herói fica em âmbar.
        window.rpgRetrato && rpgRetrato.avatar ? rpgRetrato.avatar(j.estado === "aceito" ? { nome: j.nome, retrato: j.retrato, racaId: j.racaId, corpo: j.corpo } : null,
          j.estado === "aceito" ? "online" : (j.pendente ? "offline" : "ocupado")) : null,
        el("span", { className: "saguao-quem" }, [el("strong", { textContent: j.nome || (j.voce ? "Você" : "Convidado") })]),
        el("span", { className: "saguao-estado", textContent: (j.estado === "aceito" ? "Pronto" : (j.pendente ? "Convite pendente" : "Escolhendo")) + (papel ? "\u00a0· " + papel : "") }),
        // \u00a0: no assento estreito o estado quebra em duas linhas; o "·" fica no fim da primeira, não abre a segunda.
      ]);
      cartao.title = heroi;
      if (comFicha || acoes.length) {
        cartao.type = "button";
        cartao.setAttribute("aria-haspopup", "dialog");
        cartao.setAttribute("aria-label", (j.nome || (j.voce ? "Você" : "Convidado")) + ", " + heroi + (papel ? ", " + papel : "") + (comFicha ? ": ver herói" : ": ver ações"));
        // Com herói na mesa, a ficha dele (static/perfis.js); sem herói ainda, só as ações do convite.
        cartao.addEventListener("click", () => (comFicha ? rpgDuelos.heroiDaMesa(j, papel, acoes)
          : rpgFolha.abrir({ titulo: j.nome || (j.voce ? "Você" : "Convidado"), subtitulo: heroi, corpo: [el("div", { className: "saguao-botoes" }, acoes)], classe: "folha-assento" })));
      }
      li.append(cartao);
      assentos.push(li);
    }
    $("#saguao-assentos").replaceChildren(...assentos);
    $("#saguao-assentos").dataset.lugares = String(d.maxJogadores || 8);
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
        // O herói que o anfitrião escolheu ao abrir a sala vem guardado no convite: entrar só confirma (ou troca).
        if (fichas.some((f) => f.id === eu.personagemId && !f.adormecido)) sel.value = eu.personagemId;
        // Recusar o próprio convite é fechar a sala que acabou de abrir: o mesmo "Fechar a sala", com a mesma pergunta.
        const recusar = d.anfitriao ? () => $("#grupo-sair").click() : () => acao(async () => { await post("/sair", {}); $("#grupo-voltar").click(); });
        meu.replaceChildren(rotulo, sel, botao("Entrar com este herói", () => acao(async () => aplicar(await post("/aceitar", { personagemId: sel.value }))), "botao-selo"),
          botao("Recusar", recusar, "botao-contorno"));
      }
    }
    liga(d);
    salaPublica(d);
    pedidosDeEntrada(d);
    const iniciar = $("#grupo-iniciar");
    iniciar.hidden = !d.anfitriao;
    iniciar.textContent = "Começar " + que(d);
    // Sem o anfitrião dentro, a partida não começa (o servidor confere de novo).
    iniciar.disabled = convite || aceitos.length < (d.minimo || 2);
    const motivo = convite ? "Entre na mesa com o seu herói para começar."
      : "Precisa de pelo menos " + (d.minimo || 2) + " prontos para começar (agora: " + aceitos.length + ").";
    iniciar.title = iniciar.disabled ? motivo : "";
    // O title não aparece no toque: o motivo fica escrito na tela.
    const aviso = $("#grupo-iniciar-aviso");
    aviso.hidden = iniciar.hidden || !iniciar.disabled;
    aviso.textContent = aviso.hidden ? "" : motivo;
    if (d.discordUrl) $("#saguao-discord").href = d.discordUrl;
    linkDaSala(d);
    // Chamar o grupo (só o anfitrião): os amigos, com 1 clique. Quem não é amigo entra pelo link.
    $("#saguao-convidar").hidden = !d.anfitriao;
    if (d.anfitriao) {
      avisarRecusas(d);
      desenharAmigosConvite(d);
      if (window.rpgAmigos && Date.now() - amigosPedidoEm > 20000) {
        amigosPedidoEm = Date.now();
        rpgAmigos.paraConvite().then((lista) => { amigosConvite = lista; if (mesaAtual && mesaAtual.estado === "lobby") desenharAmigosConvite(mesaAtual); }).catch(() => {});
      }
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
        // A10: o aviso não repete o login; a linha do amigo, logo abaixo, já mostra quem está em pausa.
        const texto = p.motivo === "agora_nao" ? "Um convidado não quer jogar agora."
          : "Um convidado recusou e pode ser convidado de novo daqui a um tempo.";
        if (window.rpgAviso) rpgAviso.mostrar(texto); else say(texto);
      });
    }
    recusasMesa = d.id;
    recusasVistas = new Set(atuais);
  }

  function desenharAmigosConvite(d) {
    const naSala = new Map(d.jogadores.map((j) => [j.usuario.toLowerCase(), j]));
    const pausas = new Map((d.pausasConvite || []).map((p) => [p.usuario.toLowerCase(), p]));
    const cheia = d.jogadores.length >= (d.maxJogadores || 8);
    // Quem já pediu para entrar está em "Pedidos para entrar" (cartão 349): não repete aqui.
    const pediram = new Set((d.pedidos || []).map((x) => x.usuario.toLowerCase()));
    $("#saguao-amigos").replaceChildren(...amigosConvite.filter((a) => !pediram.has(a.usuario.toLowerCase())).map((a) => {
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
    $("#saguao-amigos-vazio").hidden = $("#saguao-amigos").childElementCount > 0;
  }

  // Link da sala (cartão 147): cada jogador pronto tem o seu (o servidor só manda a quem pode); vale 24 h, até a sala
  // começar ou fechar. Copiar link, WhatsApp e Discord numa linha. Sala cheia: "Sala cheia" desligado, sem WhatsApp.
  // Cartão 332: o botão fica sempre na sala; o convidado que ainda não sentou ouve, no toque, que o link vem ao entrar.
  function linkDaSala(d) {
    const link = d.link ? location.origin + "/?sala=" + encodeURIComponent(d.link) : "";
    const cheia = d.jogadores.length >= (d.maxJogadores || 8);
    const copiar = $("#saguao-copiar-link");
    copiar.hidden = false;
    copiar.disabled = cheia;
    copiar.lastElementChild.textContent = cheia ? "Sala cheia" : "Copiar link";
    copiar.setAttribute("aria-label", cheia ? "Sala cheia" : "Copiar o link da sala");
    $("#saguao-whatsapp").hidden = !link || cheia;
    $("#saguao-novo-link").hidden = !(d.anfitriao && link);
    copiar.dataset.link = link;
    if (!link) return;
    $("#saguao-whatsapp").href = "https://wa.me/?text=" + encodeURIComponent(link);
    const horas = Math.max(1, Math.round(((d.linkExpira || 0) - Date.now() / 1000) / 3600));
    $("#saguao-copiar-link").title = "O link vale por " + horas + " h, até a sala começar ou fechar";
  }

  function chat(d) {
    const lista = $("#saguao-chat-lista");
    const ultima = (d.chat || []).length ? d.chat[d.chat.length - 1].id : 0;
    if (ultima === ultimoChat && lista.childNodes.length) return;
    ultimoChat = ultima;
    const noFim = lista.scrollTop + lista.clientHeight >= lista.scrollHeight - 8;
    // Só texto (textContent): link não vira clicável.
    lista.replaceChildren(...(d.chat || []).map((m) => el("li", { className: "saguao-msg" + (m.sistema ? " sistema" : "") + (m.voce ? " voce" : "") },
      m.sistema ? [el("em", { textContent: m.texto })] : [el("strong", { textContent: quem(m.nome, true, m.usuario) + ": " }), el("span", { textContent: m.texto })])));
    if (!(d.chat || []).length) lista.append(el("li", { className: "muted saguao-msg", textContent: "Ninguém falou ainda. Diga oi para o grupo." }));
    if (noFim || ultima) lista.scrollTop = lista.scrollHeight;
    // A conversa fica numa gaveta (L6); o número de mensagens aparece na alça.
    const conta = $("#saguao-chat-conta");
    const n = (d.chat || []).filter((m) => !m.sistema).length;
    if (conta) conta.textContent = n ? String(n) : "";
  }

  // Fim da campanha: "Adicionar amigo" para quem jogou junto e ainda não é amigo.
  // O aviso da sala fechada, por audiência: quem fechou, quem foi retirado da mesa ou a sala parada 30 min.
  function avisoSalaFechada(d) {
    if (d.fechamento === "inatividade") return "A sala fechou por ficar 30 minutos parada.";
    if (d.fechamento === "anfitriao") return d.anfitriao ? "Você fechou a sala." : "O anfitrião encerrou a mesa.";
    return "Esta sala fechou.";
  }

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
    if (!d || d.id !== mesaAtual?.id) return;
    mesaAtual = d;
    renderizar(d);
  }
  async function recarregar() {
    if (mesaAtual) aplicar(await api("/api/grupos/" + mesaAtual.id));
  }

  $("#saguao-copiar-link").addEventListener("click", () => acao(async () => {
    const link = $("#saguao-copiar-link").dataset.link || "";
    // Cartão 332: o "copiado" aparece no aviso flutuante, à vista em qualquer ponto da sala (a linha de status fica no topo).
    const avisar = (texto, tipo) => (window.rpgAviso ? rpgAviso.mostrar(texto, tipo) : say(texto));
    if (!link) return avisar("Entre na mesa com o seu herói: o seu link da sala fica pronto na hora.");
    try { await navigator.clipboard.writeText(link); avisar("Link da sala copiado. Ele vale por 24 h, até a sala começar ou fechar."); }
    catch (e) { avisar("Não deu para copiar.", "erro"); } // cartão 188: sem a URL nem o token (os botões de enviar estão ao lado)
  }));
  $("#saguao-novo-link").addEventListener("click", () => acao(async () => {
    if (!await rpgConfirmar({ titulo: "Gerar um link novo?", texto: "O link antigo para de valer na hora, para todo mundo. Quem já está na sala não sai.", confirmar: "Gerar novo link", cancelar: "Voltar" })) return;
    aplicar(await post("/novo-link"));
    say("Link novo gerado. O antigo não vale mais.");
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
      const resposta = await post("/chat", { texto });
      if (mesaAtual?.id !== resposta.id) return;
      aplicar(resposta);
      campo.value = "";
    });
  });

  // Ficha, mochila, mapa e ideias (padrão da missão): módulo à parte, baixado só quando a mesa abre
  // (static/grupo-ferramentas.js), para a primeira tela não engordar.
  let ferramentasModulo = null;
  function ferramentas(d) {
    ferramentasModulo = ferramentasModulo || import("/static/grupo-ferramentas.js?v=9").then((m) => {
      m.ligar({
        mesa: () => mesaAtual,
        acao,
        aoMudar: aplicar,
        enviarAcao: (texto) => enviarAcao(texto, true, false),
        enviando: () => enviandoAcao,
        estadoDoPronto,
      });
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
  // Cartão 323: enquanto o lance está na fila, a mesa mostra o PV de antes; no fim da fila ela se redesenha com o de agora.
  function encenar(host, rolagens, cena, texto, depois = []) {
    const daMesa = mesaAtual && mesaAtual.id;
    dadosNaFila += 1;
    filaDados = filaDados.then(async () => {
      const mesa = $("#grupo-mesa");
      mesa.dataset.mesaRolando = "";
      try {
        mesaModulo = mesaModulo || await import("/static/mesa/mesa-jogo.js?v=23");
        // O ritmo (Normal/Rápido) é de quem assiste: vem do perfil deste jogador.
        const visualMeu = typeof visualDaMesa === "function" ? visualDaMesa(true) : {};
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
        dadosNaFila -= 1;
        if (!dadosNaFila && mesaAtual && mesaAtual.id === daMesa) renderizar(mesaAtual);
        cena.hidden = false;
        for (const no of depois) no.hidden = false;
        revelarCena(cena);
        cena.scrollIntoView({ block: "nearest" });
        if (lerCenas && window.rpgVoz) window.rpgVoz.ler(texto);
      }
    });
  }

  // Há cena nova do narrador com rolagem que este navegador ainda não viu? (o mesmo filtro da crônica, sem marcar nada)
  function rolagemChegando(d) {
    return (d.mensagens || []).some((m) => m.papel === "narrador" && m.id > ultimaMensagem && !mensagensVistas.has(m.id)
      && !narracoesVistas.has(String(m.texto || "").trim()) && rolagensDaRodada(d, m.rodada).length > 0);
  }

  // Cartão 323 (D6 do Quati): a mesa que a tela desenha enquanto o dado da rodada não caiu. A crônica, as rolagens, a
  // ação e o pronto são os de agora; o que conta o resultado (PV de heróis e inimigos, topo, fim, ato, rodada) fica
  // como na última resposta já à vista. O servidor já decidiu tudo; aqui só muda a hora em que a tela mostra.
  function vistaDaRodada(d, antes) {
    if (!antes || antes === d || antes.id !== d.id) return d;
    const vista = { ...d };
    for (const k of ["meuMundo", "meuDetalhamento", "meuTopo", "inimigosPorFrente", "marcos", "objetivo", "lugar",
      "estado", "resultado", "ato", "rodada", "ligaPendente", "meusEcos"]) vista[k] = antes[k];
    const eraAssim = new Map((antes.jogadores || []).map((j) => [j.usuario, j]));
    vista.jogadores = (d.jogadores || []).map((j) => {
      const a = eraAssim.get(j.usuario);
      return a ? { ...j, vida: a.vida, vidaMax: a.vidaMax, vidaTemp: a.vidaTemp, furia: a.furia } : j;
    });
    return vista;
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
        const li = el("li", { textContent: j.voce ? "Você" : quem(j.nome, true, j.usuario) });
        li.dataset.heroi = j.voce ? "true" : "false";
        return li;
      })),
      el("small", { textContent: "Cada herói age na ordem dos assentos; os inimigos respondem a cada um." }),
    ]);
    ordem.setAttribute("aria-label", "Ordem da rodada");
    window.rpgDesenharCombate(host, d.meuMundo, undefined, ordem);
  }

  // ------------------------------------------------------------------ HUD enxuto da missão (static/hud-missao.js)
  // Espelho único: com a partida em jogo, o topo da mesa é a MESMA barra da missão solo (só PV e XP, voltar e ⋯).
  // A sala de espera não é missão: segue com o topo de fora. Voltar e "Ver opções de turnos" passam pelo
  // #grupo-voltar, que só volta à Guilda — sair da mesa é o "Sair da mesa" do ⋯, com confirmação.
  let hudMesaLigado = false;
  let semTurnosAvisado = "";
  function ordemDaMesa(d) {
    const aceitos = ((d && d.jogadores) || []).filter((j) => j.estado === "aceito");
    return { ordem: aceitos.map((j) => ({ nome: quem(j.nome, true, j.usuario), voce: Boolean(j.voce) })), atual: 0, rodada: d && d.rodada, temVez: false,
      nota: "Cada herói age na ordem dos assentos; os inimigos respondem a cada um." };
  }
  function minhaUltimaAcao(d) {
    const eu = (d.jogadores || []).find((j) => j.voce);
    if (d.minhaAcao && d.minhaAcao.texto) return d.minhaAcao.texto;
    const m = [...(d.mensagens || [])].reverse().find((x) => x.papel === "jogador" && eu && x.usuario === eu.usuario);
    return m ? m.texto : "";
  }
  function participantesMesa() {
    const d = mesaVista || mesaAtual;
    if (!d || !window.rpgFolha) return;
    const lista = el("ul", { className: "hud-participantes" }, (d.jogadores || []).filter((j) => j.estado === "aceito").map((j) =>
      el("li", { textContent: (j.voce ? "Você — " : "") + quem(j.nome, true, j.usuario) + (j.classe ? " · " + j.classe : "")
        + (j.vidaMax ? " · " + j.vida + "/" + j.vidaMax + " PV" : "") + (j.anfitriao ? " · anfitrião" : "")
        + (d.estado === "ativo" ? (j.pronto ? " · pronto" : " · escrevendo") : "") })));
    window.rpgFolha.abrir({ titulo: "Participantes", subtitulo: d.titulo || "", corpo: [lista] });
  }
  function acoesHudMesa() {
    const clicar = (sel) => () => { const b = $(sel); if (b) b.click(); };
    const folha = (aba) => () => { if (window.rpgFolhaJogo) window.rpgFolhaJogo.abrir(aba, $("#grupo-mesa")); };
    return {
      titulo: () => (mesaAtual && mesaAtual.titulo) || "Mesa em grupo",
      voltar: clicar("#grupo-voltar"),
      guilda: clicar("#grupo-voltar"),
      ficha: () => { if (!$("#grupo-ficha").hidden) $("#grupo-ficha").click(); },
      inventario: folha("grupo-tab-mochila"),
      arvore: folha("grupo-tab-tecnicas"),
      diario: folha("grupo-tab-diario"),
      historico: () => { const log = $("#grupo-log"); log.scrollIntoView({ block: "start" }); log.focus({ preventScroll: true }); },
      preferencias: () => { if (window.rpgAbrirPreferencias) window.rpgAbrirPreferencias(); },
      voz: { ligado: () => $("#grupo-voz-alternar").getAttribute("aria-pressed") === "true", alternar: clicar("#grupo-voz-alternar") },
      sons: { ligado: () => $("#grupo-som-alternar").getAttribute("aria-pressed") !== "true", alternar: clicar("#grupo-som-alternar") },
      rolagem: typeof rolagemDoMenu === "function" ? rolagemDoMenu() : null,
      abandonar: { rotulo: "Sair da mesa", fn: clicar("#grupo-sair"), visivel: () => !$("#grupo-sair").hidden },
      participantes: participantesMesa,
      iniciativa: () => window.rpgHudMissao.abrirIniciativa(Object.assign({ tipo: "combate" }, ordemDaMesa(mesaAtual))),
    };
  }
  function hudMesa(d) {
    const emJogo = d.estado === "ativo" || d.estado === "encerrado";
    $("#grupo-mesa").toggleAttribute("data-em-jogo", emJogo);
    if (!emJogo || !window.rpgCarregarHudMissao) return;
    window.rpgCarregarHudMissao().then((hud) => {
      if (!mesaAtual || mesaAtual.id !== d.id) return;
      if (!hudMesaLigado) { hudMesaLigado = true; hud.ligar("mesa", acoesHudMesa()); }
      const mundo = d.meuMundo || {};
      const topo = d.meuTopo || {};
      const encerrada = d.estado === "encerrado";
      hud.atualizar({ chave: "mesa:" + d.id, vida: mundo.vida ?? topo.vida, vidaMax: mundo.vidaMax ?? topo.vidaMax, vidaTemp: mundo.vidaTemp, encerrada,
        xp: topo.xp, xpProximoNivel: topo.xpProximoNivel, nivelSeguinte: topo.nivel ? topo.nivel + 1 : null });
      hud.pe($("#grupo-acao"), mundo.pe, encerrada ? 0 : mundo.peMax);
      // Subiu de nível na mesa: o momento de rolar o dado de vida (static/vida-nivel.js, via app.js).
      if (Array.isArray(topo.vidaPendente) && topo.vidaPendente.length && window.rpgMomentoDaVida) window.rpgMomentoDaVida(topo.personagemId);
      hud.contexto(d.estado === "ativo" && window.rpgContextoDaCena ? window.rpgContextoDaCena(mundo, minhaUltimaAcao(d), ordemDaMesa(d)) : null);
      if (topo.cota && window.rpgCota) hud.turnos(window.rpgCota.visivel(topo.cota));
      // Sem turnos hoje: o painel aparece uma vez por mesa. A mesa segue sem a sua ação; você continua sentado.
      if (d.estado === "ativo" && d.limiteIa && semTurnosAvisado !== d.id) {
        semTurnosAvisado = d.id;
        hud.semTurnos({ mesa: true, verOpcoes: () => window.rpgVerOpcoesDeTurnos(() => $("#grupo-voltar").click()) });
      }
    }).catch(() => {});
  }

  // ------------------------------------------------------------------ ações
  let enviandoAcao = false;
  function travarAcao(sim) {
    const habilitado = Boolean(mesaAtual) && estadoDoPronto(mesaAtual).habilitado;
    $("#grupo-pronto").disabled = sim || !habilitado;
    document.querySelectorAll("#grupo-atalhos .atalho").forEach((b) => {
      if (b.dataset.semEnvio) return;
      b.disabled = sim || !habilitado;
    });
  }
  async function enviarAcao(texto, pronto, doCampo) {
    if (!mesaAtual || enviandoAcao) return;
    if (pronto && !estadoDoPronto(mesaAtual).habilitado) return;
    const rodadaAntes = mesaAtual.rodada;
    enviandoAcao = true;
    travarAcao(true);
    try {
      const d = await api("/api/grupos/" + mesaAtual.id + "/acao", { method: "POST",
        body: JSON.stringify({ texto, pronto, frente: $("#grupo-frente-caixa").hidden ? "" : $("#grupo-frente").value }) });
      if (d.id !== mesaAtual?.id) return;
      delete $("#grupo-texto").dataset.sujo;
      if (doCampo && d.rodada !== rodadaAntes) $("#grupo-texto").value = "";
      aplicar(d);
    } catch (erro) {
      say(erro.message);
    } finally {
      enviandoAcao = false;
      travarAcao(false);
    }
  }
  $("#grupo-texto").addEventListener("input", () => {
    $("#grupo-texto").dataset.sujo = "1";
    $('#grupo-tecnicas-cena [aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
  });
  // Trocar de frente vale na hora (sem marcar pronto): os outros veem onde você está.
  $("#grupo-frente").addEventListener("change", () => acao(async () => {
    if (!mesaAtual) return;
    const d = await api("/api/grupos/" + mesaAtual.id + "/acao", { method: "POST",
      body: JSON.stringify({ texto: $("#grupo-texto").value, pronto: false, frente: $("#grupo-frente").value }) });
    aplicar(d);
  }));
  const abrirObjetivo = (ev) => {
    if (!ev.target.closest(".grupo-objetivo") || (ev.type === "keydown" && ev.key !== "Enter" && ev.key !== " ")) return;
    ev.preventDefault();
    if (window.rpgFolhaJogo) window.rpgFolhaJogo.abrir("grupo-tab-missao", $("#grupo-mesa"));
  };
  $("#grupo-marcos").addEventListener("click", abrirObjetivo);
  $("#grupo-marcos").addEventListener("keydown", abrirObjetivo);
  $("#grupo-acao").addEventListener("submit", (evento) => {
    evento.preventDefault();
    if (!mesaAtual) return;
    enviarAcao($("#grupo-texto").value, !mesaAtual.minhaAcao.pronto, true);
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
    aplicar(d);
  }));
  $("#grupo-sozinho-continuar").addEventListener("click", () => acao(async () => aplicar(await post("/sozinho", { escolha: "continuar" }))));
  $("#grupo-sozinho-encerrar").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar({
      titulo: mesaAtual.solo ? "Encerrar a partida?" : "Encerrar a " + que(mesaAtual) + "?",
      texto: "Ela termina aqui, sem recompensa desta parte. Seu herói, a ficha e os itens continuam.",
      confirmar: "Encerrar",
      cancelar: "Continuar jogando",
    });
    if (ok) aplicar(await post("/sozinho", { escolha: "encerrar" }));
  }));
  $("#grupo-iniciar").addEventListener("click", () => acao(async () => {
    $("#grupo-iniciar").disabled = true;
    try {
      const d = await api("/api/grupos/" + mesaAtual.id + "/iniciar", { method: "POST", body: "{}" });
      aplicar(d);
    } finally {
      $("#grupo-iniciar").disabled = false;
    }
  }));
  $("#grupo-sair").addEventListener("click", () => acao(async () => {
    const ok = await rpgConfirmar(perguntaSair(mesaAtual));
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
  $("#grupo-encerrar").addEventListener("click", () => acao(async () => {
    const liga = mesaAtual.ranqueado && mesaAtual.ranqueado.ligado;
    const ok = await rpgConfirmar({
      titulo: "Encerrar a " + que(mesaAtual) + " para todos?",
      texto: mesaAtual.solo ? "Você não receberá a recompensa desta parte." : "Ela termina aqui para a mesa inteira, sem recompensa desta parte. Os heróis, as fichas e os itens continuam."
        + (liga ? " Como a noite vale pela Liga Ranqueada, encerrar no meio tira 1 Fragmento de você." : ""),
      confirmar: mesaAtual.solo ? "Encerrar partida" : "Encerrar para todos",
      cancelar: "Continuar jogando",
    });
    if (ok) aplicar(await post("/encerrar", {}));
  }));
  $("#grupo-voltar").addEventListener("click", () => {
    clearTimeout(espera);
    if (window.rpgAmigos) setTimeout(() => rpgAmigos.avisos(), 0);
    document.title = "RPG Multiverso";
    $("#grupo-mesa").hidden = true;
    if (window.rpgHeroiDoTopo) window.rpgHeroiDoTopo(null);
    aventurasDeNovo("mesas");
    mostrarLobby();
    atualizarSaguao();
    irParaAventuras(null, "andamento");
    carregar().catch((erro) => say(erro.message));
  });
  $("#grupo-fim-voltar").addEventListener("click", () => $("#grupo-voltar").click());
  $("#tela-tab-aventuras").addEventListener("click", () => carregar().catch((erro) => say(erro.message)));

  // No celular a barra de ação é fixa e muda de altura (atalhos, frente, avisos): a página reserva no fim a altura dela
  // de verdade, para a última linha e a "Licença SRD" pararem acima dela (gravura.css, --grupo-acao-altura).
  if (window.ResizeObserver) {
    new ResizeObserver(() => {
      const altura = $("#grupo-acao").offsetHeight;
      if (altura) document.body.style.setProperty("--grupo-acao-altura", altura + "px");
    }).observe($("#grupo-acao"));
  }

  window.rpgGrupo = { carregar, personagens, abrir, abandonar, linha: cartao };
  window.rpgGrupo.rotuloSair = rotuloSair; // cartão 194: o botão das linhas de Aventuras diz o mesmo que a pergunta
  if (typeof fichasAtuais !== "undefined" && Array.isArray(fichasAtuais)) personagens(fichasAtuais);
})();
