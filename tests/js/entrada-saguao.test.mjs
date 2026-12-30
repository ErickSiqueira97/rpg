// Entrada no saguão (relato do Erick, 20/12): quem sai da missão pelo Início não pode cair dentro dela na
// próxima entrada. Roda o código real do static/app.js: as funções são recortadas do arquivo, com DOM e API de mentira.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");

// Função de primeiro nível: da declaração até a chave que fecha na coluna 0.
function recortar(nome, obrigatoria = true) {
  const achado = new RegExp(`^(?:async )?function ${nome}\\([\\s\\S]*?^}$`, "m").exec(fonte);
  if (!achado && obrigatoria) assert.fail("função " + nome + " não encontrada");
  return achado ? achado[0] : "";
}

const SAGA = {
  id: "s1", titulo: "O Livro-Caixa do Mercado de Sal", status: "em_andamento", personagemId: "h1", mundo: { ultimoIdTurno: "envio-9" },
  mensagens: [{ papel: "player" }],
  retomar: { turnos: 3, objetivo: "Achar o livro", linhas: ["Vida 10/10"], acaoPendente: "Abro a porta." },
};

function elemento() {
  return { hidden: false, textContent: "", dataset: {}, prepend() {}, replaceChildren() {}, focus() {} };
}

// Diálogo que responde sozinho: toca no botão pedido assim que abre.
function dialogoQueResponde(resposta) {
  const ouvintes = {};
  const botoes = ["fechar", "continuar", "abandonar"].map((r) => ({ dataset: { retomar: r }, focus() {} }));
  return {
    aberturas: 0,
    addEventListener(tipo, fn) { ouvintes[tipo] = fn; },
    querySelectorAll: () => botoes,
    querySelector: () => botoes[1],
    close() { ouvintes.close(); },
    showModal() { this.aberturas += 1; queueMicrotask(() => botoes.find((b) => b.dataset.retomar === resposta).onclick()); },
  };
}

function montar({ dialogo = null, espiarAbrirSaga = false } = {}) {
  const elementos = { "#retomar-dialog": dialogo };
  const guardado = new Map([["sagaId", SAGA.id]]);
  const visto = new Map();
  const chamadas = { api: [], abrirSaga: [], rascunho: [] };
  const armazem = (m) => ({ getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) });
  const ambiente = {
    document: {
      querySelector: (s) => (s in elementos ? elementos[s] : (elementos[s] = elemento())),
      createElement: elemento,
    },
    window: {}, localStorage: armazem(guardado), sessionStorage: armazem(visto),
    authEl: elemento(), jogoEl: elemento(), lobbyEl: elemento(),
    logEl: { lastElementChild: null, focus() {} },
    api: async (rota) => {
      chamadas.api.push(rota);
      if (rota === "/api/eu") return { id: "j1" };
      if (rota === "/api/saude") return { oficina: false };
      if (rota === "/api/personagens") return [{ id: "h1" }];
      if (rota === "/api/sagas/" + SAGA.id) return structuredClone(SAGA);
      throw new Error("rota inesperada: " + rota);
    },
    carregarSagas: async () => [SAGA],
    // Cartão 224: abrir a missão concilia o envio que a queda deixou sem resposta antes de devolver o rascunho.
    envioDeAcao: {
      conciliar: (id) => chamadas.rascunho.push("conciliar:" + id),
      restaurarRascunho: (acao) => chamadas.rascunho.push(acao),
    },
    espiao: async (...args) => { chamadas.abrirSaga.push(args); },
    semEmoji: (t) => t, tutorialComVistasLocais: (t) => t, textoObjetivo: () => "", resumoMundo: () => "",
    missaoEncerrada: () => false, abandonarMissao: async () => true,
  };
  for (const nada of ["mostrarJogador", "atualizarTopo", "renderizarHistorico", "preencherPainel", "fecharFolha", "atualizarTutorial", "say", "atualizarGeneroDaVoz", "hudSolo"]) ambiente[nada] = () => {};
  for (const nada of ["carregarFichas", "carregarMissoes", "carregarCidade", "carregarBiblioteca", "pedirTermo", "carregarHudMissao", "momentoDaVida"]) ambiente[nada] = async () => {};
  ambiente.jogoEl.hidden = true;
  ambiente.lobbyEl.hidden = true;
  const corpo = `
    let sagaId = "", fichaAtual = null, mundoAtual = null, tutorialAtual = null, turnosNestaMissao = 0;
    const hudAnterior = {};
    ${recortar("carregando")}
    ${recortar("mostrarLobby")}
    ${recortar("escolherSaga", false)}
    ${recortar("perguntarRetomar")}
    ${recortar("retomarJaPerguntado")}
    ${recortar("marcarRetomarPerguntado")}
    ${espiarAbrirSaga ? "const abrirSaga = espiao;" : recortar("abrirSaga")}
    ${recortar("ligarArvore")}
    ${recortar("abrirJogo")}
    return { abrirJogo, abrirSaga, perguntarRetomar };
  `;
  const funcoes = new Function(...Object.keys(ambiente), corpo)(...Object.values(ambiente));
  return { ...funcoes, chamadas, jogo: ambiente.jogoEl, lobby: ambiente.lobbyEl };
}

test("entrar no site com missão salva em andamento pousa no saguão, sem abrir a missão", async () => {
  const tela = montar({ espiarAbrirSaga: true });
  await tela.abrirJogo();
  assert.deepEqual(tela.chamadas.abrirSaga, []);
  assert.equal(tela.lobby.hidden, false);
  assert.equal(tela.jogo.hidden, true);
});

test("sem o diálogo na página, a pergunta responde fechar", async () => {
  assert.equal(await montar({ dialogo: null }).perguntarRetomar(SAGA.retomar), "fechar");
});

test("sem showModal no navegador, a pergunta responde fechar", async () => {
  assert.equal(await montar({ dialogo: {} }).perguntarRetomar(SAGA.retomar), "fechar");
});

test("sem resumo da missão, a pergunta responde fechar", async () => {
  assert.equal(await montar({ dialogo: dialogoQueResponde("continuar") }).perguntarRetomar(null), "fechar");
});

test("Continuar sem diálogo funcional fica no saguão e não abre a missão", async () => {
  const tela = montar({ dialogo: null });
  await tela.abrirJogo();
  await tela.abrirSaga(SAGA.id, { retomando: true });
  assert.equal(tela.lobby.hidden, false);
  assert.equal(tela.jogo.hidden, true);
  assert.deepEqual(tela.chamadas.rascunho, []);
});

test("Continuar no cartão pergunta e, com o sim, abre a missão com a ação pendente", async () => {
  const dialogo = dialogoQueResponde("continuar");
  const tela = montar({ dialogo });
  await tela.abrirJogo();
  assert.equal(dialogo.aberturas, 0, "a entrada não pergunta nada");
  await tela.abrirSaga(SAGA.id, { retomando: true });
  assert.equal(dialogo.aberturas, 1);
  assert.equal(tela.jogo.hidden, false);
  assert.equal(tela.lobby.hidden, true);
  assert.deepEqual(tela.chamadas.rascunho, ["conciliar:" + SAGA.mundo.ultimoIdTurno, "Abro a porta."]);
});
