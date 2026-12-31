// Campanha em grupo no padrão da missão (pedido da Sasa, 13/12; tela única na Fase 0 do plano de 15/12): a sua ficha,
// o painel do herói (static/tela-jogo.js) e a faixa de ideias, como na tela da missão. Baixado só quando a mesa em
// grupo abre (static/grupo.js). O duelo usa a ficha e o painel daqui também.
// Usa o que o app.js deixa no escopo global: api(), say(), inimigosEmCombate(), comArtigo(), rpgFichaAventura,
// rpgInventario, rpgMapa e rpgDesfecho.
import { atualizarPainel, diarioDoDuelo, montarPainel } from "/static/tela-jogo.js?v=6";

const $ = (sel) => document.querySelector(sel);
let mesa = () => null;
let acao = (fn) => fn();

function el(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.assign(n, props || {});
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}

function meuHeroi(d) {
  const eu = ((d && d.jogadores) || []).find((j) => j.voce);
  return eu && eu.personagemId ? eu.personagemId : "";
}

async function minhaFicha(id = meuHeroi(mesa())) {
  if (!id) throw new Error("Seu herói ainda não está na mesa.");
  const lista = await window.api("/api/personagens");
  const ficha = lista.find((f) => f.id === id);
  if (!ficha) throw new Error("Não achei a ficha do seu herói.");
  return ficha;
}

// Um toque preenche o campo da ação; ela só vale quando você marca pronto (o ritmo da mesa em grupo).
function escreverAcao(texto) {
  const atual = mesa();
  if (atual && atual.minhaAcao && atual.minhaAcao.pronto) {
    window.say("Você já marcou pronto. Desmarque para mudar a ação.");
    return;
  }
  const campo = $("#grupo-texto");
  campo.value = texto;
  campo.dataset.sujo = "1";
  campo.focus();
  campo.setSelectionRange(campo.value.length, campo.value.length);
  if (window.rpgFolhaJogo) window.rpgFolhaJogo.fechar($("#grupo-mesa"));
}

// As mesmas ideias da missão (static/app.js, atualizarAtalhos): combate, decisão final, quem está na cena.
export function ideiasDaCena(mundo) {
  const inimigos = typeof window.inimigosEmCombate === "function" ? window.inimigosEmCombate(mundo) : [];
  const artigo = (i) => (typeof window.comArtigo === "function" ? window.comArtigo(i) : (i && i.nome) || "o inimigo");
  const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : "com a minha arma";
  const ideias = [];
  const desfecho = window.rpgDesfecho;
  if (!inimigos.length && desfecho && desfecho.ideias(mundo).length) {
    desfecho.ideias(mundo).forEach((i) => ideias.push({ rotulo: i.rotulo, nota: i.nota || "decisão final", texto: i.texto }));
  } else if (inimigos.length && Array.isArray(mundo.opcoesCombate) && mundo.opcoesCombate.length) {
    const NOTAS = { atacar: "rolagem de ataque", tecnica: "custa PE · rolagem", pocao: "abre a mochila",
      fugir: "teste com CD · a luta pode acabar", negociar: "teste com CD · o inimigo pode aceitar",
      cobertura: "sem gastar a ação · +defesa", luz: "sem gastar a ação · mira melhor, mas expõe" };
    mundo.opcoesCombate.forEach((o) => ideias.push({ rotulo: o.rotulo, nota: o.nota || NOTAS[o.id] || "o Mestre decide se há teste",
      texto: o.id === "atacar" ? "Ataco " + artigo(inimigos[0]) + " " + golpe + "." : o.texto, mochila: o.id === "pocao" }));
  } else if (inimigos.length) {
    ideias.push({ rotulo: "Atacar " + artigo(inimigos[0]), nota: "rolagem de ataque", texto: "Ataco " + artigo(inimigos[0]) + " " + golpe + "." });
    ideias.push({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder de " + artigo(inimigos[0]) + "." });
  } else {
    // Auditoria de UX (A13): as ideias da cena vêm do servidor (ideiasDaCena); sem contexto, nenhuma genérica.
    const daCena = Array.isArray(mundo.ideiasDaCena) ? mundo.ideiasDaCena
      : (mundo.npcs || []).filter((n) => n && n.nome && n.presente !== false && n.apresentado !== false).slice(0, 1)
        .map((n) => ({ rotulo: "Falar com " + n.nome, nota: "conversa · o Mestre decide se há teste", texto: "Falo com " + n.nome + "." }));
    daCena.forEach((i) => ideias.push({ rotulo: i.rotulo, nota: i.nota, texto: i.texto }));
  }
  // Cena de fuga: as ações vêm do motor (app/engine/fuga.py), com a CD e o trecho.
  if (!inimigos.length && mundo.fuga) ideias.unshift(...mundo.fuga.acoes);
  return ideias;
}

// Votação da escolha da missão (app/grupo_votos.py): um botão por opção. Votar não gasta turno; o voto de cada um só
// aparece no Diário depois de fechar. Cartão 105 (desenho da Missão 19): é uma folha própria, embaixo, com a bandeja
// recolhida enquanto o voto está aberto (hud-missao.css): pergunta curta (2 linhas, o resto a um toque), as opções e
// um "Faltam" só, o dos votos. Só os botões têm borda.
function desenharVotacao(d) {
  let caixa = $("#grupo-votacao");
  const v = d.estado === "ativo" && !d.pausa ? d.votacao : null;
  if (!caixa) {
    if (!v) return;
    caixa = el("section", { id: "grupo-votacao", className: "grupo-votacao" });
    caixa.setAttribute("aria-label", "Votação da mesa");
    $("#grupo-acao").before(caixa);
  }
  caixa.hidden = !v;
  if (!v) return;
  // O polling de 3 s não troca os botões debaixo do dedo quando nada mudou.
  const chave = JSON.stringify([v, d.narrando]);
  if (caixa.dataset.chave === chave) return;
  caixa.dataset.chave = chave;
  const enviar = (rota, corpo) => acao(async () => aoMudar(await window.api("/api/grupos/" + d.id + rota, { method: "POST", body: JSON.stringify(corpo || {}) })));
  const opcoes = el("div", { className: "grupo-votacao-opcoes" }, v.opcoes.map((o) => {
    const b = el("button", { type: "button", className: "grupo-voto", textContent: o.rotulo, disabled: Boolean(d.narrando) });
    b.setAttribute("aria-pressed", String(v.meuVoto === o.id));
    b.addEventListener("click", () => enviar("/votar", { opcao: o.id }));
    return b;
  }));
  opcoes.setAttribute("role", "group");
  opcoes.setAttribute("aria-label", v.pergunta);
  const total = v.votaram.length + v.faltam.length;
  const situacao = v.faltam.length ? `Faltam ${v.faltam.length} de ${total}` : "Todos votaram";
  const fechar = v.podeEncerrar && v.faltam.length ? el("button", { type: "button", className: "botao-contorno", textContent: "Encerrar a votação", disabled: Boolean(d.narrando) }) : null;
  if (fechar) fechar.addEventListener("click", () => enviar("/encerrar-votacao"));
  const pergunta = el("p", { className: "grupo-votacao-pergunta", id: "grupo-votacao-pergunta", textContent: v.pergunta });
  const inteira = el("button", { type: "button", className: "link grupo-votacao-inteira", textContent: "Ver pergunta completa", hidden: true });
  inteira.setAttribute("aria-controls", "grupo-votacao-pergunta");
  inteira.addEventListener("click", () => { caixa.dataset.inteira = "1"; inteira.hidden = true; });
  delete caixa.dataset.inteira;
  caixa.replaceChildren(pergunta, inteira, opcoes,
    el("div", { className: "grupo-votacao-rodape" }, [el("p", { className: "grupo-votacao-faltam", role: "status", title: v.faltam.join(", "), textContent: situacao }), ...(fechar ? [fechar] : [])]));
  // O "Ver pergunta completa" só aparece quando a pergunta passa das 2 linhas. Mede de novo a cada mudança de tamanho:
  // no 1º quadro o corte de 2 linhas (data-em-jogo) ou a fonte podem não ter chegado, e o polling não redesenha.
  const medir = () => { inteira.hidden = Boolean(caixa.dataset.inteira) || pergunta.scrollHeight <= pergunta.clientHeight + 1; };
  if (window.ResizeObserver) new ResizeObserver(medir).observe(pergunta);
  else requestAnimationFrame(medir);
}

function desenharIdeias(d) {
  const caixa = $("#grupo-atalhos");
  const lista = caixa.querySelector(".atalhos-lista");
  const mundo = d.meuMundo;
  lista.replaceChildren();
  if (d.estado !== "ativo" || !mundo || (d.minhaAcao && d.minhaAcao.pronto) || Number(mundo.vida) <= 0) {
    caixa.hidden = true;
    return;
  }
  const ideias = ideiasDaCena(mundo);
  // Bug 21 (15/12): a rerrolagem com Inspiração aparece na mesa em grupo, como na missão.
  // Fase 2, Prompt 1: a resposta à oferta é resolvida na hora, fora da rodada, sem gastar turno.
  if (d.podeRerrolar) ideias.unshift({ rotulo: "Rerrolar com Inspiração", nota: "novo d20, vale mesmo se pior · não gasta turno", texto: "Uso minha inspiração." }, { rotulo: "Manter o resultado", nota: "guarda a Inspiração · não gasta turno", texto: "Mantenho o resultado e guardo a inspiração." });
  const statusPronto = typeof estadoDoPronto === "function" ? estadoDoPronto(d) : { habilitado: !d.narrando && !d.limiteIa, motivo: "" };
  const bloqueado = !statusPronto.habilitado || (typeof enviando === "function" && enviando());
  ideias.forEach((ideia) => {
    const semEnvio = Boolean(ideia.mochila);
    const b = el("button", { type: "button", className: "atalho", title: !semEnvio && !statusPronto.habilitado && statusPronto.motivo ? statusPronto.motivo : ideia.rotulo + " (" + ideia.nota + ")" });
    b.setAttribute("aria-label", ideia.rotulo);
    if (semEnvio) b.dataset.semEnvio = "1";
    else b.disabled = bloqueado;
    const nota = el("small", { textContent: ideia.nota });
    nota.setAttribute("aria-hidden", "true");
    b.append(el("span", { textContent: ideia.rotulo }), nota);
    b.addEventListener("click", () => {
      if (ideia.mochila) return window.rpgFolhaJogo.abrir("grupo-tab-mochila", $("#grupo-mesa"));
      if (b.disabled) return;
      const texto = String(ideia.texto || "").replace(/[ \t]{2,}/g, " ").trim();
      if (!texto) return;
      if (window.rpgFolhaJogo) window.rpgFolhaJogo.fechar($("#grupo-mesa"));
      if (typeof enviarAcao === "function") enviarAcao(texto);
      else escreverAcao(texto);
    });
    lista.append(b);
  });
  // Cartão 198: cena sem sugestão diz de onde elas vêm, em vez de a faixa sumir (a mesma frase da missão).
  if (!ideias.length) lista.append(el("p", { className: "muted atalhos-vazio", textContent: "Sem ideias prontas nesta cena. Escreva o que você faz; elas surgem quando aparece alguém para conversar, um caminho ou um inimigo." }));
  caixa.hidden = false;
}

// A mesma ficha da missão, para qualquer herói seu (mesa em grupo e duelo). Na mesa, com os números da noite.
export async function abrirFichaDe(personagemId, mundo, detalhamento) {
  const ficha = await minhaFicha(personagemId);
  if (!window.rpgFichaAventura) throw new Error("A ficha não abriu. Tente de novo.");
  window.rpgFichaAventura(detalhamento ? { ...ficha, detalhamento } : ficha, mundo || null);
}

function abrirFicha() {
  const atual = mesa();
  return acao(() => abrirFichaDe(meuHeroi(atual), atual && atual.meuMundo, atual && atual.meuDetalhamento));
}

function abrirMapa() {
  const atual = mesa();
  const mundo = atual && atual.meuMundo;
  if (!mundo || !mundo.mapa || !window.rpgMapa) return;
  window.rpgMapa.abrir({
    dados: mundo.mapa,
    reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches,
    // "Seguir para cá" e "Volto para ...": viram a sua ação da rodada, como na missão.
    onAcao: (a) => { if (a && a.texto) { window.rpgMapa.fechar(); escreverAcao(a.texto); } },
  });
}

// Diário, como o da missão: quem você conhece (e quem está na cena agora) e as pistas achadas pela mesa.
// Nasce vazio: quem só está na cena e ainda não foi conhecido (conhecido === false, app/engine/npcs.py) fica de fora.
function diarioDaMesa(mundo) {
  const npcs = (mundo.npcs || []).filter((n) => n && n.nome && n.conhecido !== false && (n.apresentado !== false || n.recorrente));
  const pistas = window.rpgPontos ? window.rpgPontos.pistasDoDiario(mundo, true).visiveis : (mundo.pistas || []).map(String);
  return { pessoas: npcs.map((n) => n.nome + (n.papel ? " · " + n.papel : "") + (n.presente === false || n.apresentado === false ? "" : " · na cena")), pistas };
}

// Marcos da noite, no painel Missão (como os marcos da missão solo).
function marcosDaMesa(d) {
  const ul = el("ul", { className: "marcos grupo-marcos-lista" }, (d.marcos || []).map((m) =>
    el("li", { className: m.feito ? "feito" : "", textContent: m.feito ? "✓ " + m.rotulo
      : "☐ " + (m.objetivo || m.rotulo) + (m.falta ? " · Falta: " + m.falta : "") })));
  ul.setAttribute("aria-label", "Marcos da partida");
  return ul;
}

// Usar um consumível pela tela da mesa: o motor aplica na hora, como na missão (POST /api/grupos/{id}/usar).
async function usarNaMesa(nome) {
  const atual = mesa();
  if (!atual) return;
  const chave = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now());
  const d = await window.api("/api/grupos/" + atual.id + "/usar", { method: "POST", body: JSON.stringify({ item: nome, chave }) });
  window.say(nome + ": usado.");
  if (typeof aoMudar === "function") aoMudar(d);
}

let aoMudar = null;
let enviarAcao = null;
let enviando = null;
let estadoDoPronto = null;
let ligado = false;
export function ligar(opcoes) {
  mesa = opcoes.mesa;
  acao = opcoes.acao;
  aoMudar = opcoes.aoMudar || null;
  enviarAcao = opcoes.enviarAcao || null;
  enviando = opcoes.enviando || null;
  estadoDoPronto = opcoes.estadoDoPronto || null;
  if (ligado) return;
  ligado = true;
  $("#grupo-ficha").addEventListener("click", () => abrirFicha());
  // Partida pausada (Fase 1d): o anfitrião pausa; qualquer jogador sentado retoma de onde parou.
  const enviar = (rota) => window.api("/api/grupos/" + mesa().id + rota, { method: "POST", body: "{}" });
  $("#grupo-retomar").addEventListener("click", () => acao(async () => aoMudar(await enviar("/retomar"))));
  $("#grupo-pausar").addEventListener("click", () => acao(async () => {
    const ok = await window.rpgConfirmar({
      titulo: "Pausar a partida?",
      texto: "Tudo fica salvo: a mesma rodada, as fichas e o mapa. Qualquer jogador da mesa retoma de onde parou, hoje ou outro dia. Quem já marcou pronto recebe o turno de volta.",
      confirmar: "Pausar",
      cancelar: "Seguir jogando",
    });
    if (ok) aoMudar(await enviar("/pausar"));
  }));
}

// Fase 1d: a pausa à vista e o aviso de quem está sem turnos hoje (a rodada segue sem essa ação).
function pausaEAviso(d) {
  const ativo = d.estado === "ativo";
  $("#grupo-pausa").hidden = !(ativo && d.pausa);
  $("#grupo-pausar").hidden = !ativo || !d.anfitriao || d.narrando || Boolean(d.pausa);
  if (!ativo || d.narrando || d.pausa) return;
  const nomes = (d.jogadores || []).filter((j) => j.estado === "aceito" && j.limiteIa && !j.voce).map((j) => j.nome || "um herói");
  if (!nomes.length) return;
  const status = $("#grupo-status");
  const varios = nomes.length > 1;
  status.textContent += " " + nomes.join(", ") + (varios ? " estão" : " está") + " sem turnos hoje: a rodada segue sem "
    + (varios ? "eles" : "essa ação") + (d.anfitriao ? ". Se preferirem esperar, pausem a partida." : ".");
}

export function atualizar(d) {
  pausaEAviso(d);
  const emJogo = d.estado === "ativo" || d.estado === "encerrado";
  // Bug 23 (15/12): Pausar/Continuar e Parar da voz também na mesa em grupo (a faixa da missão vem para cá).
  const faixa = $("#voz-faixa");
  if (emJogo && faixa && faixa.parentElement !== $("#grupo-acao")) $("#grupo-acao").prepend(faixa);
  $("#grupo-ficha").hidden = !emJogo || !meuHeroi(d);
  desenharVotacao(d);
  desenharIdeias(d);
  if (!emJogo || !meuHeroi(d)) return;
  const tela = $("#grupo-mesa");
  montarPainel(tela, { prefixo: "grupo", rotuloMissao: "Missão", diario: true, ancora: $("#grupo-combate") });
  const mundo = d.meuMundo || {};
  const det = d.meuDetalhamento || {};
  const inimigos = typeof window.inimigosEmCombate === "function" ? window.inimigosEmCombate(mundo) : [];
  const alvo = inimigos.length && typeof window.comArtigo === "function" ? window.comArtigo(inimigos[0]) : "";
  const ativo = d.estado === "ativo";
  const campo = $("#grupo-texto");
  const anterior = $("#grupo-tecnicas-cena");
  // A atualização periódica da mesa não deve perder a rolagem das técnicas no celular.
  const chave = JSON.stringify([d.id, meuHeroi(d), ativo, mundo.pe, alvo, d.rodadaGeral]);
  let barra = null;
  if (anterior.dataset.chave !== chave || !anterior.childElementCount) {
    barra = anterior.cloneNode(false);
    barra.dataset.chave = chave;
    anterior.replaceWith(barra);
  }
  const envio = { preencher: escreverAcao, ocupado: () => campo.disabled || enviando?.() };
  atualizarPainel(tela, {
    prefixo: "grupo",
    vitais: { vida: mundo.vida, vidaMax: mundo.vidaMax, vidaTemp: mundo.vidaTemp, pe: mundo.pe, peMax: mundo.peMax, ca: ((det.estatisticas || []).find((e) => e.id === "ca") || {}).valor },
    mapa: mundo.mapa && window.rpgMapa ? mundo.mapa : null,
    abrirMapa: abrirMapa,
    // Cartão 105: o objetivo inteiro mora aqui; na narração ele é uma linha só (o toque abre esta aba).
    extraMissao: [el("p", { className: "grupo-objetivo-inteiro", textContent: d.objetivo || "" }), marcosDaMesa(d)],
    inventario: det.inventario,
    mochila: { usar: ativo ? (nome) => acao(() => usarNaMesa(nome)) : null,
      ler: ativo ? (linha) => escreverAcao(window.rpgInventario.textoDeLeitura(linha, alvo)) : null, aviso: ativo ? "" : "A partida acabou." },
    tecnicas: { barra, campo, envio, personagemId: meuHeroi(d), partida: "grupo:" + d.id, pe: mundo.pe, alvo, escrever: escreverAcao, bloqueado: !ativo },
    diario: diarioDaMesa(mundo),
  });
}

const mochilaDoDuelo = new Map();
// Duelo (static/duelo-tela.js): a ficha e o painel do seu herói, no mesmo lugar que na missão e na mesa em grupo.
export async function painelDoDuelo(duelo, escrever, aoMudarDuelo) {
  const eu = ((duelo && duelo.lutadores) || []).find((f) => f.voce);
  const tela = $("#duelo");
  montarPainel(tela, { prefixo: "duelo", rotuloMissao: "Duelo", diario: true, ancora: $("#duelo-turno") });
  if (!eu || !eu.personagemId) return;
  const ele = duelo.lutadores.find((f) => !f.voce) || {};
  if (!eu.inventario && !mochilaDoDuelo.has(eu.personagemId)) {
    try { mochilaDoDuelo.set(eu.personagemId, ((await minhaFicha(eu.personagemId)).detalhamento || {}).inventario || null); } catch (erro) { /* sem ficha */ }
  }
  // Os espaços vestidos vêm da ficha; a mochila é a do duelo (os consumíveis que o herói levou, D&D).
  const daFicha = mochilaDoDuelo.get(eu.personagemId) || {};
  const mochila = eu.mochila || [];
  const presentes = new Set(mochila.map((linha) => linha.grupo));
  // Bug 24 (15/12): o servidor manda o painel com o equipamento real do herói e a mochila do duelo.
  const inventario = eu.inventario || { ...daFicha, mochila, grupos: (daFicha.grupos || []).filter((g) => presentes.has(g.id)) };
  const suaVez = duelo.estado === "ativo" && duelo.suaVez;
  const usar = suaVez ? async (nome) => {
    const chave = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now());
    try {
      const novo = await window.api("/api/duelos/" + duelo.id + "/usar", { method: "POST", body: JSON.stringify({ item: nome, chave }) });
      window.say(nome + ": usado.");
      if (typeof aoMudarDuelo === "function") aoMudarDuelo(novo);
    } catch (erro) { window.say(erro.message || "Não deu para usar o item."); }
  } : null;
  atualizarPainel(tela, {
    prefixo: "duelo",
    vitais: { vida: eu.vida, vidaMax: eu.vidaMax, vidaTemp: eu.vidaTemp, pe: eu.pe, peMax: eu.peMax, ca: eu.ca },
    mapa: null,
    inventario,
    mochila: { usar, aviso: suaVez ? "Usar um item não passa a vez (ação bônus). A mochila da saga não muda." : "Itens só na sua vez." },
    tecnicas: { personagemId: eu.personagemId, partida: "duelo:" + duelo.id, pe: eu.pe, alvo: ele.nome || "o oponente", escrever, bloqueado: !suaVez },
    diario: diarioDoDuelo(duelo),
  });
}

export async function fichaDoDuelo(duelo) {
  const eu = ((duelo && duelo.lutadores) || []).find((f) => f.voce);
  if (eu && eu.personagemId) await abrirFichaDe(eu.personagemId, { vida: eu.vida, vidaMax: eu.vidaMax, pe: eu.pe, peMax: eu.peMax });
}
