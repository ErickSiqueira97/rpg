import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

test("o aceite mantém o botão sem hachura, ignora toque duplo e permite tentar de novo", async () => {
  const { document, window } = montarTela(createRequire(import.meta.url), ["../../static/termo.js"]);
  const criar = document.createElement;
  document.createElement = tag => {
    const el = criar(tag);
    if (tag === "dialog") Object.assign(el, { showModal() {}, close() {} });
    return el;
  };
  let envios = 0;
  const resultado = window.rpgTermo.pedir({ versao: 1 }, async () => {
    if (++envios === 1) throw new Error("Sem conexão");
    return { id: 7 };
  });
  const botao = document.body.querySelector("button");
  botao.click();
  botao.click();
  assert.equal(envios, 1);
  assert.equal(botao.getAttribute("aria-busy"), "true");
  assert.ok(!botao.disabled);
  await Promise.resolve();
  assert.equal(botao.hasAttribute("aria-busy"), false);
  botao.click();
  assert.deepEqual(await resultado, { id: 7 });
  assert.equal(envios, 2);
});
