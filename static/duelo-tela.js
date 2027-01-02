// Tela do duelo (placar, crônica, jogada e dados). Baixada só quando um duelo abre (static/duelos.js, abrir),
// para a primeira tela não carregar o que só o duelo usa. Usa api(), say(), mostrarLobby() e rpgConfirmar() do app.js
// e o perfil e a lista do window.rpgDuelos.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const RESULTADOS = { vitoria: "nocaute", rendicao: "rendição", wo: "W.O. (prazo do turno esgotado)" };
  let dueloAtual = null;
  let espera = null;
  let relogio = null;
  // Pátio de Treinamento (Treino jogável, P0): a mesma tela, com a luta contra o instrutor do pátio. No treino as
  // jogadas são só cartas (sem campo de texto: nada passa pela IA) e há Pausar, Reiniciar e Sair.
  let modo = "duelo";
  const treino = () => modo === "treino";
  const limpo = (texto) => (typeof semEmoji === "function" ? semEmoji(texto) : String(texto || ""));

  function el(tag, props, filhos) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    (filhos || []).forEach((f) => node.append(f));
    return node;
  }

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
      mesaModulo = mesaModulo || await import("/static/mesa/mesa-jogo.js?v=23");
      const visual = typeof visualDaMesa === "function" ? visualDaMesa(true) : {};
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
    return f ? f.nome || "Oponente" : "";
  }
  // Abre o duelo mostrando antes, sozinhos, os dados de uma rolagem que este navegador ainda não viu.
  async function apresentarDuelo(d) {
    const r = d.ultimaRolagem;
    if (r && r.mesa && !rolagemVista(marcaDaRolagem(d, r))) {
      renderizarDuelo(d, { segurar: true });
      const host = $("#duelo-log .mesa-espera");
      if (host) {
        rolarDentroDoLog(host);
        const eu = d.lutadores.find((f) => f.voce);
        const titulo = eu && eu.assento === r.assento ? null : "Rolagem de " + nomeDoAssento(d, r.assento);
        await encenarRolagem(host, r, false, titulo, marcaDaRolagem(d, r), titulo ? nomeDoAssento(d, r.assento) : "");
      }
    }
    if (dueloAtual && dueloAtual.id === d.id) renderizarDuelo(dueloAtual);
    await apresentarAoVivo(d);
  }

  // Cartão 386 (R56): ao abrir, a rolagem que ainda não foi vista aparece rolando só a crônica (o log tem rolagem
  // própria). O scrollIntoView levava a página junto e o cabeçalho do duelo ficava cortado pela borda de cima.
  function rolarDentroDoLog(alvo) {
    const log = $("#duelo-log");
    if (!log || !alvo) return;
    const topo = alvo.offsetTop - log.offsetTop;
    if (topo < log.scrollTop || topo + alvo.offsetHeight > log.scrollTop + log.clientHeight) log.scrollTop = Math.max(0, topo - 8);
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
    const narrando = el("p", { className: "narrando", textContent: v.rolagem ? "O narrador escreve a cena…" : "O Mestre resolve a jogada…" });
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

  // ------------------------------------------------------------------ duelo
  // Ficha e painel do herói (Mochila, Técnicas e Diário), no mesmo lugar que na missão (static/tela-jogo.js).
  const ferramentas = () => import("/static/grupo-ferramentas.js?v=9");
  $("#duelo-ficha").onclick = () => ferramentas().then((m) => m.fichaDoDuelo(dueloAtual)).catch((e) => say(e.message));
  function escreverJogada(texto) {
    const campo = $("#duelo-texto");
    campo.value = texto;
    campo.focus();
    campo.setSelectionRange(campo.value.length, campo.value.length);
    if (window.rpgFolhaJogo) window.rpgFolhaJogo.fechar($("#duelo"));
  }
  function painel(d) {
    if (treino()) return desmontarPainel();
    ferramentas().then((m) => m.painelDoDuelo(d, escreverJogada, (novo) => renderizarDuelo(novo))).catch((e) => console.warn("O painel do herói não abriu:", e));
  }
  // Cartão 278: o Treino usa a mesma tela do duelo e não pode herdar dele a faixa de painéis (celular) nem as abas do
  // herói (computador). Desfaz o que o montarPainel (static/tela-jogo.js) pôs; o próximo duelo monta de novo.
  function desmontarPainel() {
    const tela = $("#duelo");
    if (!tela.classList.contains("tela-jogo")) return;
    if (window.rpgFolhaJogo) window.rpgFolhaJogo.fechar(tela);
    tela.querySelectorAll(":scope .mesa > .coluna-painel[data-tela-jogo], :scope .mesa > .folha-fundo, :scope .jogo-folhas").forEach((e) => e.remove());
    tela.classList.remove("tela-jogo");
  }

  let vozChave;  // última narração do duelo já entregue à voz
  // Bug 23 (15/12): no duelo, a mesma faixa da missão (Pausar/Continuar e Parar enquanto o narrador lê) fica acima
  // da jogada. Antes o único controle era o alto-falante, que desliga a voz de vez.
  function faixaDaVoz() {
    const faixa = $("#voz-faixa");
    const form = $("#duelo-acao");
    if (faixa && form && faixa.parentElement !== form) form.prepend(faixa);
  }
  async function abrir(id) {
    const pedido = api("/api/duelos/" + id);
    const d = await (window.rpgCarregando ? window.rpgCarregando.durante(pedido) : pedido);  // static/carregando.js
    modo = "duelo";
    dueloAtual = d;
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = false;
    window.scrollTo(0, 0);  // cartão 386 (R56): a tela abre no topo, com o cabeçalho inteiro
    cartaoRolagem = null;
    vozChave = undefined;  // ao abrir, a narração que já está na tela não é lida; só as que chegam depois
    faixaDaVoz();
    await apresentarDuelo(d);
    agendarEspera();
    $("#duelo-log").focus({ preventScroll: true });
  }

  // Cada nome é uma peça: o comprido encurta com reticências (gravura.css) sem levar junto o "×" nem o outro nome.
  function renderizarTitulo(primeiro, segundo) {
    const nome = (texto) => el("span", { className: "duelo-titulo-nome", textContent: texto });
    const titulo = $("#duelo-titulo");
    titulo.replaceChildren(nome(primeiro), " ", el("span", { className: "duelo-titulo-vs", textContent: "×" }), " ", nome(segundo));
    titulo.title = titulo.textContent;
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
    renderizarTitulo(a.nome || (a.voce ? "Você" : "Oponente"), b.nome || (b.voce ? "Você" : "Oponente"));
    $("#duelo-meta").textContent = treino() ? metaDoTreino(d) : metaDoDuelo(d);
    renderizarLigaEmJogo(d);
    // Anime.js Onda 1 (2b): o duelo ranqueado já pede o ajudante (uma vez, sob demanda), para a vitória no pós-partida
    // encontrar o motor pronto; sem ele, o cartão aparece parado no estado final.
    if (d.tipo === "ranqueado" && !treino() && window.rpgPrepararAnimacao) window.rpgPrepararAnimacao();
    $("#duelo .ao-vivo").textContent = treino() ? "ao vivo" : "assíncrono";
    renderizarPlacar(d, eu, ele);
    renderizarAvisoTurno(d, ele);
    renderizarLog(d, eu, opcoes);
    const ativo = treino() ? d.estado !== "encerrada" : d.estado === "ativo";
    $("#duelo-acao").hidden = !(ativo && d.suaVez);
    $("#duelo-render").hidden = !ativo;
    $("#duelo .duelo-regras").hidden = !ativo; // bug 17: sem o #duelo, pegava o "Sair da mesa" do grupo
    renderizarControlesDoTreino(d, ativo);
    const aviso = $("#duelo-espera");
    aviso.hidden = true;
    renderizarAtalhosDuelo(d, eu, ele);
    renderizarFimDuelo(d);
    painel(d);
    document.title = ativo && d.suaVez ? "Sua vez · " + (treino() ? "Treino" : "Duelo") + " · RPG Multiverso" : "RPG Multiverso";
  }

  function metaDoDuelo(d) {
    // Cartão 386 (R56): sem "faixa de nível 5" — desde a Fase 1d cada um luta no nível real da ficha, e a faixa
    // (só da fila) aparecia ao lado de dois heróis de nível 1.
    let meta = (d.tipo === "ranqueado" ? "Ranqueado" : "Amistoso") + " · rodada " + d.rodada;
    if (d.estado === "encerrado") meta += " · " + (d.voceVenceu ? "Vitória" : d.vencedor ? "Derrota" : "Encerrado") + (d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "");
    return meta;
  }
  // Cartão 386 (R56): na ranqueada, a liga e os Fragmentos em jogo ficam à vista durante a partida (antes a tela era
  // igual à do amistoso). A conta vem pronta do servidor (motor da liga); o que de fato mudou vem no fim do duelo.
  function renderizarLigaEmJogo(d) {
    const faixa = $("#duelo-liga");
    if (!faixa) return;
    const l = !treino() && d.tipo === "ranqueado" && d.estado === "ativo" ? d.ligaEmJogo : null;
    faixa.hidden = !l;
    if (!l) {
      faixa.replaceChildren();
      return;
    }
    const filhos = [];
    if (l.aberta) {
      const conta = l.fragmentosPorDivisao ? l.fragmentos + "/" + l.fragmentosPorDivisao + " Fragmentos"
        : l.fragmentos + (l.fragmentos === 1 ? " Fragmento" : " Fragmentos");
      filhos.push(el("strong", { className: "duelo-liga-posicao", textContent: l.posicaoNome + " · " + conta }));
    }
    filhos.push(el("span", { className: "duelo-liga-jogo", textContent: l.texto }));
    faixa.dataset.vale = l.aberta && l.vale ? "true" : "false";
    faixa.replaceChildren(...filhos);
  }
  function metaDoTreino(d) {
    // Cartão 440: a Arena também joga aqui, turno a turno; o cabeçalho diz o lugar e o nível da luta (o aviso de
    // nivelamento vai na primeira linha do registro).
    const arena = d.arena ? " · nível " + d.arena.nivel : "";
    return (d.lugar || "Pátio de Treinamento") + arena + " · rodada " + d.rodada + (d.pausado ? " · pausado" : "") + (d.fim ? " · " + d.fim : "");
  }

  // No treino: o campo de texto some (as cartas jogam direto), o "Render-se" vira "Sair do treino" e entram
  // Pausar/Continuar e Reiniciar. No duelo, tudo volta como era.
  function renderizarControlesDoTreino(d, ativo) {
    const t = treino();
    // O campo de texto, a dica, o "Enviar" e a Ficha somem pelo CSS (#duelo[data-modo="treino"], ux.css).
    $("#duelo").dataset.modo = t ? "treino" : "duelo";
    $("#duelo-render").textContent = t ? "Sair do treino" : "Render-se";
    $("#duelo-pausar").hidden = !(t && ativo);
    $("#duelo-pausar").textContent = d.pausado ? "Continuar" : "Pausar";
    $("#duelo-reiniciar").hidden = !(t && ativo);
    $("#duelo .treino-controles").hidden = !(t && ativo);
    $("#duelo .duelo-regras").textContent = t
      ? "Vence quem levar a vida do outro a zero. Pause, reinicie ou saia quando quiser: o treino não dá XP, Fragmento nem moeda, não gasta item nem turno com narrador e não muda sua ficha."
      : "Vence quem levar a vida do oponente a zero. Quem se rende perde o duelo.";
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
    const identidade = f.nome || (f.voce ? "seu herói" : "oponente");
    retrato.setAttribute("aria-label", (f.usuario ? "Ver o perfil de " : "Retrato de ") + identidade);
    const fig = el("figure", { className: "retrato retrato-pequeno" });
    if (window.rpgRetrato) rpgRetrato.mostrar(fig, f.retrato || null, {
      nome: identidade, racaId: f.racaId, corpo: f.corpo, classeId: f.classeId, semEstudo: true,
    });
    retrato.append(fig);
    if (f.usuario) retrato.addEventListener("click", () => window.rpgDuelos.perfil(f.usuario));
    else retrato.disabled = true;
    const quem = el("p", { className: "placar-quem", textContent: f.voce ? "Você" : "Oponente" });
    const nome = el("p", { className: "placar-nome", textContent: f.nome || "?" });
    const pv = el("p", { className: "placar-pv" });
    pv.append(el("strong", { textContent: String(vida) }), document.createTextNode("/" + max + " PV"));
    // PV temporários e Fúria no placar (bugs 18 e 19 do playtest de 15/12).
    if (Number(f.vidaTemp) > 0) pv.append(document.createTextNode(" +" + f.vidaTemp + " temp."));
    if (f.furia) pv.append(document.createTextNode(" · Em Fúria"));
    const barra = el("div", { className: "barra-vida" });
    barra.setAttribute("role", "meter");
    barra.setAttribute("aria-label", "Vida de " + identidade);
    barra.setAttribute("aria-valuemin", "0");
    barra.setAttribute("aria-valuemax", String(max));
    barra.setAttribute("aria-valuenow", String(vida));
    const cheio = el("span");
    cheio.style.width = Math.max(0, Math.min(100, (vida / max) * 100)) + "%";
    barra.append(cheio);
    const extra = el("p", { className: "placar-extra", textContent: "Defesa " + (f.ca || "?") + (f.peMax ? " · PE " + (f.pe ?? 0) + "/" + f.peMax : "") });
    caixa.append(retrato, quem, nome, pv, barra, extra);
    // Fase 1d: o bônus de ataque com a origem de cada parcela (o "+1" do duelo não tinha origem declarada).
    if (f.ataque != null) {
      const sinal = f.ataque >= 0 ? "+" : "";
      caixa.append(el("p", { className: "placar-extra placar-ataque", textContent: "Ataque " + sinal + f.ataque + (f.ataqueOrigem ? " (" + f.ataqueOrigem + ")" : "")
        + (Number(f.ataques) > 1 ? " · " + f.ataques + " ataques" : "") }));
    }
    if (vez) caixa.append(el("p", { className: "placar-vez", textContent: f.voce ? "Sua vez" : "Joga agora" }));
    return caixa;
  }

  function tempoRestante(segundos) {
    const dois = (n) => String(n).padStart(2, "0");
    return [Math.floor(segundos / 3600), Math.floor(segundos / 60) % 60, segundos % 60].map(dois).join(":");
  }

  function mostrarPrazo(centro, d) {
    centro.dataset.vez = d.suaVez ? "esquerda" : "direita";
    const tempo = el("strong");
    tempo.setAttribute("role", "timer");
    tempo.setAttribute("aria-label", "Tempo restante");
    centro.append(el("span", { textContent: "Restam" }), tempo);
    function contar() {
      const segundos = Math.max(0, d.prazo - Math.floor(Date.now() / 1000));
      tempo.textContent = tempoRestante(segundos);
      if (segundos) relogio = setTimeout(contar, 1000);
      // Só o servidor confirma o resultado. Na vez do outro já há consulta periódica.
      else if (d.suaVez) agendarEspera(true);
    }
    contar();
  }

  function renderizarPlacar(d, eu, ele) {
    const ativo = d.estado === "ativo";
    const vezDeMim = ativo && d.suaVez;
    const vezDele = ativo && !d.suaVez;
    const centro = el("div", { className: "placar-centro" });
    clearTimeout(relogio);
    if (ativo && !treino() && d.prazo) mostrarPrazo(centro, d);
    else centro.append(el("span", { className: "placar-x", textContent: "VS" }), el("span", { className: "placar-rodada", textContent: "rodada " + d.rodada }));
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
    if (treino()) {
      avisoDoTreino(aviso, d, ele);
      return;
    }
    if (d.estado !== "ativo") {
      aviso.dataset.tipo = "fim";
      aviso.hidden = true;
      return;
    }
    aviso.dataset.tipo = "prazo";
    aviso.textContent = "Cada jogador tem 24 h por turno. Quem não jogar a tempo perde o duelo.";
  }

  function avisoDoTreino(aviso, d, ele) {
    aviso.hidden = d.estado === "encerrada";
    if (aviso.hidden) return;
    if (d.pausado) {
      aviso.dataset.tipo = "espera";
      aviso.append(el("strong", { textContent: "Treino pausado." }), document.createTextNode(" Nada acontece até você continuar."));
    } else if (d.suaVez) {
      aviso.dataset.tipo = "sua-vez";
      aviso.append(el("strong", { textContent: "Sua vez." }), document.createTextNode(" Escolha uma carta."));
    } else {
      aviso.dataset.tipo = "espera";
      aviso.append(el("strong", { textContent: "Vez de " + (ele.nome || "do instrutor") + "." }), document.createTextNode(" Ele joga em seguida."));
    }
    aviso.append(el("small", { className: "aviso-detalhe", textContent: "Pode sair e voltar: o treino fica guardado por 24 h." }));
  }

  function nomesDoDuelo(d) {
    return d.lutadores.map((f) => f.nome).filter((nome) => nome && nome.length >= 3).sort((x, y) => y.length - x.length);
  }

  // O motor é o mesmo das missões e pede para escrever “uso minha inspiração”. No treino não há campo de texto: no
  // seu lance a linha aponta a carta que faz isso; no do instrutor (nome em `dono`), a Inspiração é dele, não sua.
  // Só a exibição muda; o registro guardado continua o do motor.
  function textoDoTreino(texto, dono = "") {
    const comando = /\b(?:escreva|diga|digite) [“"]uso (?:a |minha )?inspiração[”"]/i;
    return String(texto || "").split("\n").map((linha) => {
      if (!comando.test(linha)) return linha;
      return dono ? "✨ " + dono + " ganhou Inspiração Heroica." : linha.replace(comando, "jogue a carta “Rerrolar com Inspiração”");
    }).join("\n");
  }

  // Crônica em lances: quem jogou → resultado do motor → narração. Mensagens do sistema são marcos.
  function renderizarLog(d, eu, opcoes = {}) {
    if (treino()) d = { ...d, mensagens: d.mensagens.map((m) => ({ ...m, texto: textoDoTreino(m.texto, m.assento === 1 ? nomeDoAssento(d, 1) : "") })) };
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
    // No treino o registro é só do motor (sem narrador): a voz não lê.
    if (!opcoes.segurar && ultimaNarracao >= 0) {
      const chave = d.id + ":" + ultimaNarracao + ":" + d.mensagens[ultimaNarracao].texto;
      if (vozChave !== undefined && chave !== vozChave && window.rpgVoz && !treino()) window.rpgVoz.ler(limpo(d.mensagens[ultimaNarracao].texto));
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
  // Fase 1d: um atalho por técnica do deck, com o nome (antes era "uso uma técnica", sem nome, e o árbitro lia
  // um teste qualquer). Técnica de ataque mira o oponente; vigor, cura e utilidade valem para você.
  function atalhosDeTecnica(eu, alvo) {
    const pe = Number(eu.pe || 0);
    return (eu.tecnicas || []).map((t) => {
      // Nota 91 (cartão 364): o deck é o da missão e traz a habilidade da criação. Ela escreve a frase que o motor
      // reconhece; a de campanha em grupo vem marcada pelo servidor, com o motivo.
      if (t.habilidade) {
        if (t.indisponivel) return { rotulo: t.nome, nota: t.nota || "indisponível aqui", texto: "", indisponivel: true, carta: "habilidade", tecnica: t.id };
        return { rotulo: t.nome, nota: "habilidade · grátis", texto: String(t.texto || "Uso " + t.nome + ".").replace("{alvo}", alvo), carta: "habilidade", tecnica: t.id };
      }
      const custo = Number(t.custoPe || 0);
      const texto = t.contraAlvo ? "Uso " + t.nome + " contra " + alvo + "." : "Uso " + t.nome + ".";
      if (custo > pe) return { rotulo: t.nome, nota: "custa " + custo + " PE · você tem " + pe, texto: "", indisponivel: true, carta: "tecnica", tecnica: t.id };
      return { rotulo: t.nome, nota: custo ? "custa " + custo + " PE · você tem " + pe : "grátis", texto, carta: "tecnica", tecnica: t.id };
    });
  }
  window.rpgAtalhosDeTecnica = atalhosDeTecnica;

  function renderizarAtalhosDuelo(d, eu, ele) {
    const caixa = $("#duelo-atalhos");
    const lista = caixa.querySelector(".atalhos-lista");
    lista.replaceChildren();
    if (!d.suaVez || (treino() ? d.estado !== "ativa" : d.estado !== "ativo")) {
      caixa.hidden = true;
      return;
    }
    const alvo = ele.nome || "o oponente";
    const ideias = [{ rotulo: "Atacar " + alvo, nota: "rolagem de ataque contra a defesa " + (ele.ca || "?"), texto: "Ataco " + alvo + ".", carta: "atacar" }];
    // Fase 1d: a Inspiração também vale no ataque (pedida junto, só é gasta se o d20 erraria).
    if (eu.inspiracao && !eu.podeRerrolar) ideias.push({ rotulo: "Atacar com Inspiração", nota: "rerrola o d20 só se errar", texto: "Ataco " + alvo + " usando minha inspiração.", carta: "atacar_inspiracao" });
    ideias.push(...atalhosDeTecnica(eu, alvo));
    ideias.push({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder de " + alvo + ".", carta: "esconder" });
    // Bug 21 (15/12): depois de um teste que falhou, a Inspiração rerrola sem passar a vez.
    // Fase 2, Prompt 1: com a oferta aberta a vez fica com você; aceitar ou recusar fecha a jogada que falhou.
    // Cartão 34: com a oferta aberta, a jogada que falhou ainda não fechou. Atacar, técnica ou esconder por cima
    // faziam a oferta caducar (ou, no treino, rolavam outro d20 na mesma vez): só as duas respostas ficam.
    if (eu.ofertaInspiracao) ideias.length = 0;
    if (eu.ofertaInspiracao || eu.podeRerrolar) ideias.unshift({ rotulo: "Rerrolar com Inspiração", nota: "novo d20, vale mesmo se pior · não gasta turno", texto: "Uso minha inspiração.", carta: "inspiracao_usar" }, { rotulo: "Manter o resultado", nota: "guarda a Inspiração · não gasta turno", texto: "Mantenho o resultado e guardo a inspiração.", carta: "inspiracao_manter" });
    ideias.forEach((ideia) => {
      const botao = el("button", { type: "button", className: "atalho" });
      botao.append(el("span", { textContent: ideia.rotulo }), el("small", { textContent: ideia.nota }));
      if (ideia.indisponivel || (treino() && ocupadoTreino)) {
        botao.disabled = true;
        botao.setAttribute("aria-disabled", "true");
      } else if (treino()) {
        botao.addEventListener("click", () => jogarCarta(ideia));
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

  let posPartidaDoDuelo = null;
  function renderizarFimDuelo(d) {
    const fim = $("#duelo-fim");
    if (treino()) {
      fim.hidden = d.estado !== "encerrada";
      if (fim.hidden) return;
      $("#duelo-fim-texto").textContent = (d.fim || "Treino encerrado.") + " Ficou registrado no seu Caderno de Treino; sua ficha não mudou.";
      fim.dataset.status = d.resultado === "vitoria" ? "bom" : d.resultado === "derrota" ? "ruim" : "neutro";
      return;
    }
    fim.hidden = d.estado !== "encerrado";
    if (fim.hidden) return;
    const como = d.resultado ? " por " + (RESULTADOS[d.resultado] || d.resultado) : "";
    let texto = "Duelo encerrado" + como + ".";
    if (d.voceVenceu) texto = "Vitória" + como + "!" + (d.tipo === "ranqueado" && !d.liga ? " A vitória já conta no ranking de Duelos." : "");
    else if (d.vencedor) texto = "Derrota" + como + ". " + d.vencedor + " venceu desta vez.";
    if (d.liga) texto += " " + d.liga.texto;
    // Fase 1d: o pós-partida da Liga só no fim, uma vez por duelo (o fim é redesenhado a cada atualização).
    if (d.liga && d.liga.valeu && posPartidaDoDuelo !== d.id) {
      posPartidaDoDuelo = d.id;
      window.rpgRankings?.posPartida?.();
    }
    $("#duelo-fim-texto").textContent = texto;
    fim.dataset.status = d.voceVenceu ? "bom" : d.vencedor ? "ruim" : "neutro";
  }

  function atualizarDuelo(d) {
    if (!$("#duelo").hidden && dueloAtual.id === d.id && dueloAtual.estado === "ativo" &&
        d.estado === "ativo" && dueloAtual.suaVez !== d.suaVez) window.rpgTom?.("turno");
    dueloAtual = d;
  }

  function agendarEspera(imediato = false) {
    clearTimeout(espera);
    if (treino() || !dueloAtual || dueloAtual.estado !== "ativo" || $("#duelo").hidden) return;
    if (dueloAtual.suaVez && dueloAtual.prazo * 1000 > Date.now()) return;
    // Na vez do oponente, confere a cada 2,5 s com a tela à vista: a jogada e os dados chegam quase na hora.
    const intervalo = imediato ? 0 : document.visibilityState === "visible" ? 2500 : 20000;
    espera = setTimeout(async () => {
      try {
        const anterior = dueloAtual;
        const d = await api("/api/duelos/" + anterior.id);
        if (anterior !== dueloAtual || $("#duelo").hidden) return;
        const mudou = d.estado !== anterior.estado || d.suaVez !== anterior.suaVez ||
          d.atualizado !== dueloAtual.atualizado || JSON.stringify(d.aoVivo) !== JSON.stringify(dueloAtual.aoVivo);
        atualizarDuelo(d);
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
    const narrando = el("p", { className: "narrando", textContent: "O Mestre resolve a jogada e escreve a cena…" });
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
      atualizarDuelo(d);
      if (animacao) await animacao;
      const r = d.ultimaRolagem;
      if (r && r.mesa && !rolagemVista(marcaDaRolagem(d, r))) {
        // A rolagem não foi vista ao vivo (resposta rápida): a mesa encena agora. A narração espera o lance.
        const aviso = "O Mestre resolve a jogada e escreve a cena…";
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
    if (treino()) return sairDoTreino();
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
    clearTimeout(relogio);
    if (treino()) ocupar(false);
    document.title = "RPG Multiverso";
    mostrarLobby();
    window.rpgDuelos.carregar().catch((error) => say(error.message));
    window.atualizarSaguao();
  });

  // ------------------------------------------------------------------ treino
  let ocupadoTreino = false;
  // Enquanto um lance roda (sua carta ou a vez do instrutor), Pausar, Reiniciar e Sair esperam: nada de clique perdido.
  function ocupar(sim) {
    ocupadoTreino = sim;
    ["#duelo-pausar", "#duelo-reiniciar", "#duelo-render"].forEach((sel) => { $(sel).disabled = sim; });
    if (!sim && dueloAtual && treino()) renderizarAtalhosDuelo(dueloAtual, dueloAtual.lutadores[0], dueloAtual.lutadores[1]);
  }
  const rotaDoTreino = (acao) => "/api/treino/" + dueloAtual.id + "/" + acao;

  async function abrirTreino(sessao) {
    modo = "treino";
    dueloAtual = sessao;
    $("#lobby").hidden = true;
    $("#jogo").hidden = true;
    $("#duelo").hidden = false;
    window.scrollTo(0, 0);
    cartaoRolagem = null;
    renderizarDuelo(sessao);
    $("#duelo-log").focus({ preventScroll: true });
    if (sessao.vezDoAdversario) await vezDoInstrutor();
  }

  // Um lance do treino (carta sua ou vez do instrutor): a jogada aparece na hora, os dados rolam, o placar e o
  // resumo da jogada (quanto de vida cada lado perdeu) vêm depois.
  async function lanceDoTreino(rotulo, texto, chamada, titulo) {
    const lance = el("article", { className: "lance" });
    lance.dataset.estado = "pendente";
    lance.dataset.autor = titulo ? "oponente" : "voce";
    const jogada = el("p", { className: "jogador" });
    jogada.append(el("span", { className: "jogador-rotulo", textContent: rotulo }), document.createTextNode(texto));
    const narrando = el("p", { className: "narrando", textContent: "O Mestre resolve a jogada…" });
    lance.append(jogada, narrando);
    $("#duelo-log").append(lance);
    lance.scrollIntoView({ block: "nearest" });
    const antes = dueloAtual.lutadores.map((f) => ({ assento: f.assento, vida: Number(f.vida), nome: f.nome, voce: f.voce, vidaMax: f.vidaMax }));
    try {
      const d = await chamada();
      if (modo !== "treino" || !dueloAtual || dueloAtual.id !== d.id) return null;
      dueloAtual = d;
      const r = d.ultimaRolagem;
      if (r && r.mesa && !rolagemVista(marcaDaRolagem(d, r))) {
        const host = el("div", { className: "mesa-espera" });
        narrando.before(host);
        await encenarRolagem(host, r, !titulo && !celular(), titulo, marcaDaRolagem(d, r), titulo ? nomeDoAssento(d, r.assento) : "");
      }
      renderizarDuelo(d);
      mostrarConsequencias(antes, d);
      return d;
    } catch (error) {
      lance.remove();
      say(error.message);
      return null;
    }
  }

  async function jogarCarta(ideia) {
    if (ocupadoTreino || !dueloAtual) return;
    ocupar(true);
    $("#duelo-atalhos").querySelectorAll("button").forEach((b) => { b.disabled = true; });
    try {
      const corpo = JSON.stringify({ carta: ideia.carta, tecnica: ideia.tecnica || "" });
      const d = await lanceDoTreino("Sua jogada", ideia.texto, () => api(rotaDoTreino("jogar"), { method: "POST", body: corpo }), null);
      if (d && d.vezDoAdversario) await vezDoInstrutor(true);
    } finally {
      ocupar(false);
    }
  }

  async function vezDoInstrutor(jaOcupado = false) {
    if (!jaOcupado && ocupadoTreino) return;
    ocupar(true);
    try {
      const nome = nomeDoAssento(dueloAtual, 1);
      await lanceDoTreino("Jogada de " + nome, "Ataca.", () => api(rotaDoTreino("adversario"), { method: "POST", body: "{}" }), "Rolagem de " + nome);
    } finally {
      if (!jaOcupado) ocupar(false);
    }
  }

  async function controleDoTreino(acao) {
    if (!dueloAtual || ocupadoTreino) return;
    try {
      dueloAtual = await api(rotaDoTreino(acao), { method: "POST", body: "{}" });
      cartaoRolagem = null;
      renderizarDuelo(dueloAtual);
      if (dueloAtual.vezDoAdversario) await vezDoInstrutor();
    } catch (error) {
      say(error.message);
    }
  }

  async function sairDoTreino() {
    const ok = await rpgConfirmar({
      titulo: "Sair do treino?",
      texto: "O treino termina agora, sem custo e sem nada na sua ficha. Fica só a linha no seu Caderno de Treino.",
      confirmar: "Sair do treino",
      cancelar: "Continuar treinando",
    });
    if (ok) await controleDoTreino("sair");
  }

  $("#duelo-pausar").addEventListener("click", () => controleDoTreino(dueloAtual && dueloAtual.pausado ? "continuar" : "pausar"));
  $("#duelo-reiniciar").addEventListener("click", async () => {
    const ok = await rpgConfirmar({
      titulo: "Reiniciar o treino?",
      texto: "A luta volta ao começo, com a vida cheia dos dois lados. Nada muda na sua ficha.",
      confirmar: "Reiniciar",
      cancelar: "Continuar a luta",
    });
    if (ok) await controleDoTreino("reiniciar");
  });

  window.rpgDueloTela = { abrir, abrirTreino };
})();
