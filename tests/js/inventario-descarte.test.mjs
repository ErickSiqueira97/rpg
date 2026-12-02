// 2e/2f: "Descartar" pede confirmação com o texto combinado, só descarta se a pessoa confirmar,
// e fica desabilitado (com o motivo escrito) para item insubstituível.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window } = montarTela(require, ["../../static/inventario.js"]);
const { blocoDescartar } = window.rpgInventario.pecas;

function montar(linha, resposta) {
  const pedidos = [];
  const descartados = [];
  let limpou = 0;
  const confirmar = async (opcoes) => { pedidos.push(opcoes); return resposta; };
  const bloco = blocoDescartar(linha, { descartar: (nome) => descartados.push(nome) }, () => { limpou += 1; }, confirmar);
  return { bloco, pedidos, descartados, limpou: () => limpou };
}

const espera = () => new Promise((r) => setTimeout(r, 0));

test("pede confirmação com título, aviso e botões Cancelar e Descartar", async () => {
  const { bloco, pedidos } = montar({ nome: "uma rapieira" }, false);
  const botao = bloco.querySelector("button");
  assert.equal(botao.textContent, "Descartar");
  assert.equal(botao.getAttribute("aria-label"), "Descartar Rapieira");
  assert.ok(botao.classList.contains("botao-perigo"));
  botao.click();
  await espera();
  assert.equal(pedidos.length, 1);
  assert.equal(pedidos[0].titulo, "Descartar Rapieira?");
  assert.equal(pedidos[0].texto, "Esta ação não pode ser desfeita.");
  assert.equal(pedidos[0].confirmar, "Descartar");
  assert.equal(pedidos[0].cancelar, "Cancelar");
  assert.equal(pedidos[0].perigo, true);
});

test("Cancelar não descarta nada", async () => {
  const { bloco, descartados, limpou } = montar({ nome: "uma rapieira" }, false);
  bloco.querySelector("button").click();
  await espera();
  assert.deepEqual(descartados, []);
  assert.equal(limpou(), 0);
});

test("Descartar confirmado manda o nome original (com artigo) para o servidor", async () => {
  const { bloco, descartados, limpou } = montar({ nome: "uma rapieira" }, true);
  bloco.querySelector("button").click();
  await espera();
  assert.deepEqual(descartados, ["uma rapieira"]);
  assert.equal(limpou(), 1);
});

test("item insubstituível: botão desabilitado e motivo escrito, sem diálogo", async () => {
  const motivo = "Item da sua história: não está à venda em lugar nenhum.";
  const { bloco, pedidos, descartados } = montar({ nome: "um pertence pessoal", motivoNaoDescarta: motivo }, true);
  const botao = bloco.querySelector("button");
  assert.equal(botao.disabled, true);
  assert.equal(bloco.querySelector("p.inv-det-motivo").textContent, motivo);
  assert.equal(botao.getAttribute("aria-describedby"), bloco.querySelector("p.inv-det-motivo").id);
  botao.click();
  await espera();
  assert.equal(pedidos.length, 0);
  assert.deepEqual(descartados, []);
});
