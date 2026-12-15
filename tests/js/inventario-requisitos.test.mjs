// Requisito marcado no detalhe do item (dúvida de jogador: "como vejo se tenho proficiência com
// armas marciais?"): ✓/✗ quando o servidor diz se a ficha atende; sem marca, a lista de sempre.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function corpoItem(item) {
  const { window } = montarTela(require, ["../../static/inventario.js"]);
  return window.rpgInventario.pecas.corpoItem(item, []);
}

function requisitos(partes) {
  const bloco = partes.find((p) => p.textContent.startsWith("Requisitos"));
  return bloco ? [...bloco.querySelectorAll("li")] : [];
}

test("sem a classe: lista simples, sem ✓ nem ✗", () => {
  const lis = requisitos(corpoItem({ requisitos: ["Proficiência em armas marciais"],
    requisitosMarcados: [{ texto: "Proficiência em armas marciais", ok: null }] }));
  assert.equal(lis.length, 1);
  assert.equal(lis[0].textContent, "Proficiência em armas marciais");
  assert.equal(lis[0].className || "", "");
});

test("com a classe: o texto do servidor e a classe de cor (✓/✗ no CSS)", () => {
  const lis = requisitos(corpoItem({ requisitos: ["Proficiência em armadura pesada", "Força 15", "Outro"],
    requisitosMarcados: [
      { texto: "Proficiência em armadura pesada (você não tem)", ok: false },
      { texto: "Força 15 (você tem)", ok: true },
      { texto: "Outro", ok: null },
    ] }));
  assert.deepEqual(lis.map((li) => li.textContent),
    ["Proficiência em armadura pesada (você não tem)", "Força 15 (você tem)", "Outro"]);
  assert.deepEqual(lis.map((li) => li.className || ""), ["inv-req-nao", "inv-req-ok", ""]);
});
