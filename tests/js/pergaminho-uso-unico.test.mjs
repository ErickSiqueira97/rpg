// Pergaminho de uso único (22/12/2026): na missão a mochila mostra "Ler" (escreve a ação); na cidade, só o aviso.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const poses = (corpo) => JSON.parse(readFileSync(new URL(`../../static/img/boneco/${corpo}/poses.json`, import.meta.url), "utf8"));
const PERGAMINHO = { id: "pergaminho_x", nome: "Pergaminho: Relâmpago Acorrentado", categoria: "livro", quantidade: 1,
  raridade: "raro", raridadeNome: "Raro", leitura: { tecnica: "Relâmpago Acorrentado", contraAlvo: true } };
const HERANCA = { id: "pergaminho_heranca_x", nome: "Pergaminho de herança: Centelha", categoria: "livro", quantidade: 1,
  raridade: "raro", raridadeNome: "Raro" };

function abrir(linha, acoes) {
  const { window } = montarTela(require, ["../../static/inventario.js"]);
  globalThis.rpgArte = { urlArte: (c) => c };
  window.rpgArteIA = { versao: "t", boneco: { masculino: poses("masculino"), feminino: poses("feminino") } };
  const inv = window.rpgInventario;
  const host = document.createElement("section");
  inv.renderizar(host, { inventario: { espacos: inv.ESPACOS.map((e) => ({ slot: e.slot, nome: e.slot, item: null })),
    mochila: [linha], grupos: [], corpo: "masculino" }, acoes });
  host.querySelector(".inv-celula").click();
  return { host, inv };
}
const botoes = (host) => host.querySelectorAll("button").map((b) => b.textContent);

test("na missão, o pergaminho tem o botão Ler e nenhum Estudar", () => {
  let lido = null;
  const { host } = abrir(PERGAMINHO, { usar: () => {}, ler: (l) => { lido = l; } });
  assert.ok(botoes(host).includes("Ler") && !botoes(host).includes("Estudar"));
  host.querySelectorAll("button").find((b) => b.textContent === "Ler").click();
  assert.equal(lido.nome, PERGAMINHO.nome);
});

test("na cidade, o de uso único só avisa; o de herança continua com Estudar", () => {
  const cidade = abrir(PERGAMINHO, { estudar: () => {} }).host;
  assert.ok(!botoes(cidade).includes("Ler") && !botoes(cidade).includes("Estudar"));
  assert.match(cidade.querySelector(".inv-aviso-usar").textContent, /Uso único em missão/);
  assert.ok(botoes(abrir(HERANCA, { estudar: () => {} }).host).includes("Estudar"));
});

test("o texto da ação leva o alvo só quando a técnica pede um", () => {
  const { inv } = abrir(PERGAMINHO, {});
  assert.equal(inv.textoDeLeitura(PERGAMINHO, "o Lobo"), "Leio o Pergaminho: Relâmpago Acorrentado contra o Lobo.");
  assert.equal(inv.textoDeLeitura(PERGAMINHO, ""), "Leio o Pergaminho: Relâmpago Acorrentado.");
  const luz = { leitura: { tecnica: "Luz", contraAlvo: false } };
  assert.equal(inv.textoDeLeitura(luz, "o Lobo"), "Leio o Pergaminho: Luz.");
});
