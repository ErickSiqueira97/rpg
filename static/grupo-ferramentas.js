// O seu herói na mesa em grupo: a ficha, a Mochila, a Árvore (com a barra 348) e o mapa, dentro do componente único da
// tela de missão (static/missao-tela.js, cartão 375), que desenha todo o resto. Baixado só quando a mesa abre
// (static/grupo.js). O duelo usa a ficha e o painel daqui também.
// Usa o que o app.js deixa no escopo global: api(), say(), inimigosEmCombate(), comArtigo(), rpgFichaAventura,
// rpgInventario e rpgMapa.
import { atualizarPainel, desenharMochila, desenharTecnicas, diarioDoDuelo, montarPainel } from "/static/tela-jogo.js?v=6";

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

// Um toque preenche o campo da ação (static/grupo.js, escreverNoCampo); ela só vale quando você marca pronto.
const escreverAcao = (texto) => escrever && escrever(texto);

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

export function abrirMapa() {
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

// O mapa embutido na aba Missão, como o da missão solo (app.js, preencherVitais): no celular, miniatura só de leitura e
// "Abrir mapa" em tela cheia; no computador, o mapa interativo (a tela cheia vem dos controles dele).
export function mapaEmbutido(alvo, dados, botao) {
  if (!window.rpgMapa || !alvo) return;
  const celular = window.matchMedia && matchMedia("(max-width: 40rem)").matches;
  const modo = celular ? "leitura" : "interativo";
  if (botao) { botao.textContent = "Abrir mapa"; botao.hidden = !celular; }
  window.rpgMapa.atualizarTelaCheia(dados);
  if (alvo.dataset.modo !== modo || !window.rpgMapa.atualizar(alvo, dados)) {
    window.rpgMapa.montar({ alvo, dados, somenteLeitura: celular, onTelaCheia: abrirMapa,
      onAcao: (a) => { if (a && a.texto) escreverAcao(a.texto); },
      reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches });
    alvo.dataset.modo = modo;
  }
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
let escrever = null;
let enviando = null;
let ligado = false;
export function ligar(opcoes) {
  mesa = opcoes.mesa;
  acao = opcoes.acao;
  aoMudar = opcoes.aoMudar || null;
  escrever = opcoes.escrever || null;
  enviando = opcoes.enviando || null;
  if (ligado) return;
  ligado = true;
  $("#grupo-ficha").addEventListener("click", () => abrirFicha());
}

function alvoDe(mundo) {
  const inimigos = typeof window.inimigosEmCombate === "function" ? window.inimigosEmCombate(mundo) : [];
  return inimigos.length && typeof window.comArtigo === "function" ? window.comArtigo(inimigos[0]) : "";
}

// A Árvore da aba e a barra de técnicas acima do Pronto (348/360): selecionar → Pronto, como o Agir do solo.
export function tecnicas(d, barra, campo) {
  if (!d || !meuHeroi(d)) return;
  const mundo = d.meuMundo || {};
  const ativo = d.estado === "ativo";
  const alvo = alvoDe(mundo);
  // #773: a atualização periódica da mesa não deve perder a rolagem das técnicas no celular.
  const chave = JSON.stringify([d.id, meuHeroi(d), ativo, mundo.pe, alvo, d.rodadaGeral]);
  if (barra && barra.dataset.chave === chave && barra.childElementCount) barra = null;
  else if (barra) barra.dataset.chave = chave;
  return desenharTecnicas($("#grupo-painel-tecnicas"), { personagemId: meuHeroi(d), partida: "grupo:" + d.id, pe: mundo.pe, alvo,
    escrever: escreverAcao, bloqueado: !ativo, barra, campo, envio: { preencher: escreverAcao, ocupado: () => Boolean((campo && campo.disabled) || (enviando && enviando())) } });
}

export function atualizar(d) {
  const emJogo = d.estado === "ativo" || d.estado === "encerrado";
  // Bug 23 (15/12): Pausar/Continuar e Parar da voz também na mesa em grupo (a faixa da missão vem para cá).
  const faixa = $("#voz-faixa");
  if (emJogo && faixa && faixa.parentElement !== $("#grupo-acao")) $("#grupo-acao").prepend(faixa);
  $("#grupo-ficha").hidden = !emJogo || !meuHeroi(d);
  if (!emJogo || !meuHeroi(d)) return;
  const ativo = d.estado === "ativo";
  const alvo = alvoDe(d.meuMundo || {});
  desenharMochila($("#grupo-inventario-missao"), (d.meuDetalhamento || {}).inventario, {
    usar: ativo ? (nome) => acao(() => usarNaMesa(nome)) : null,
    ler: ativo ? (linha) => escreverAcao(window.rpgInventario.textoDeLeitura(linha, alvo)) : null, aviso: ativo ? "" : "A partida acabou." });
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
