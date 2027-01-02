// Cartão 272 (R21 da varredura da Loja): as moedas do topo aparecem antes do saguão. Tocar nelas durante o
// carregamento abria a Loja-janela de aventura, porque o modo é decidido pelo saguão à vista. Agora o pedido espera o
// saguão abrir. Roda o código real do static/app.js (abrirLoja e mostrarLobby recortadas), com DOM de mentira.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");

function recortar(nome) {
  const achado = new RegExp(`^(?:async )?function ${nome}\\([\\s\\S]*?^}$`, "m").exec(fonte);
  if (!achado) assert.fail("função " + nome + " não encontrada");
  return achado[0];
}

function elemento() {
  return { hidden: false, open: false, dataset: {}, querySelector: () => null, scrollIntoView() {} };
}

function montar({ saguaoJaAbriu = false } = {}) {
  const elementos = {};
  const aberturas = [];
  const ambiente = {
    document: { querySelector: (s) => (elementos[s] ||= elemento()) },
    authEl: elemento(), jogoEl: elemento(), lobbyEl: elemento(), lojaDialog: elemento(),
    carregando: (p) => p, carregarLojaJs: async () => {}, say: () => {}, ativarAba: () => {}, renderizarLojaRunas: () => {},
    atualizarSombrasAbasLoja: () => {}, atualizarTopo: () => {}, heroiDaPrevia: () => null, salvarSomMesa: () => {},
    api: async () => ({}), ritmoMesa: "normal", somMesa: null, visualMesa: {},
    colecaoModulo: { montarColecao: async () => {} },
  };
  ambiente.abrirJanelaLoja = () => aberturas.push({ saguao: !ambiente.lobbyEl.hidden });
  ambiente.lobbyEl.hidden = true;
  const corpo = `
    let lojaAbrindo = false;
    let saguaoAbriu = ${saguaoJaAbriu};
    const esperandoSaguao = [];
    ${recortar("abrirLoja")}
    ${recortar("mostrarLobby")}
    return { abrirLoja, mostrarLobby };
  `;
  const funcoes = new Function(...Object.keys(ambiente), corpo)(...Object.values(ambiente));
  return { ...funcoes, aberturas, lobby: ambiente.lobbyEl };
}

const tique = () => new Promise((r) => setTimeout(r, 0));

test("moedas tocadas no carregamento: a Loja só abre quando o saguão aparece, já como tela da cidade", async () => {
  const { abrirLoja, mostrarLobby, aberturas, lobby } = montar();
  const pedido = abrirLoja();
  await tique();
  assert.equal(aberturas.length, 0, "com o saguão escondido no carregamento, a Loja não decide o modo");
  mostrarLobby();
  await pedido;
  assert.equal(lobby.hidden, false);
  assert.deepEqual(aberturas, [{ saguao: true }]);
});

test("na missão (saguão já aberto nesta entrada e agora escondido) a Loja abre na hora, como janela", async () => {
  const { abrirLoja, aberturas } = montar({ saguaoJaAbriu: true });
  await abrirLoja();
  assert.deepEqual(aberturas, [{ saguao: false }]);
});

test("dois toques no carregamento esperam juntos e são liberados pelo mesmo saguão", async () => {
  const { abrirLoja, mostrarLobby, aberturas } = montar();
  const pedidos = [abrirLoja(), abrirLoja()];
  await tique();
  assert.equal(aberturas.length, 0);
  mostrarLobby();
  await Promise.all(pedidos);
  assert.equal(aberturas.length, 2);
  assert.ok(aberturas.every((a) => a.saguao));
});
