// Cartão 200 (R18 da varredura da Loja): a comparação só mostra o que muda; com tudo igual, uma linha só.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window } = montarTela(require, ["../../static/inventario.js"]);
const P = window.rpgInventario.pecas;
const item = { nome: "Azagaia", raridade: "comum" };

test("tudo igual: uma linha só, sem tabela", () => {
  const comp = { atual: { nome: "Espada curta" }, linhas: [{ rotulo: "Dano", antes: "d6", depois: "d6", delta: 0 }] };
  const bloco = P.comparacao({ comparacao: comp, slotNome: "Mão principal" }, null, item);
  assert.ok(bloco.classList.contains("inv-comparacao-igual"));
  assert.equal(bloco.textContent, "Comparado com Espada curta: nada muda.");
  assert.equal(bloco.querySelector("dl"), null);
});

test("só o que muda entra na tabela", () => {
  const comp = { atual: { nome: "Espada curta" }, linhas: [
    { rotulo: "Dano", antes: "d6", depois: "d6", delta: 0 },
    { rotulo: "Defesa", antes: "12", depois: "13", delta: 1 },
  ] };
  const bloco = P.comparacao({ comparacao: comp, slotNome: "Mão principal" }, null, item);
  assert.equal(bloco.classList.contains("inv-comparacao-igual"), false);
  const rotulos = bloco.querySelectorAll("dt").map((dt) => dt.textContent);
  assert.deepEqual(rotulos, ["Defesa"]);
  assert.match(bloco.textContent, /▲ melhora/);
});

test("ganhos ou perdas impedem o 'nada muda'", () => {
  const comp = { atual: { nome: "Espada curta" }, linhas: [{ rotulo: "Dano", antes: "d6", depois: "d6", delta: 0 }], ganha: ["Arremesso"] };
  const bloco = P.comparacao({ comparacao: comp, slotNome: "Mão principal" }, null, item);
  assert.doesNotMatch(bloco.textContent, /nada muda/);
  assert.match(bloco.textContent, /Ganha/);
});
