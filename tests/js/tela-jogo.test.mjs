// Fase 0 (plano de 15/12): as regras puras do painel de técnicas, iguais nos quatro modos.
import { test } from "node:test";
import assert from "node:assert/strict";

const { custoEmPe, textoDaTecnica } = await import(new URL("../../static/tela-jogo.js", import.meta.url));

test("truque (círculo 0) é grátis, como no D&D; sem número no custo, vale 2 PE", () => {
  assert.equal(custoEmPe({ circulo: 0, custo: "3 PE" }), 0);
  assert.equal(custoEmPe({ circulo: 1, custo: "4 PE" }), 4);
  assert.equal(custoEmPe({ circulo: 2, custo: "" }), 2);
  assert.equal(custoEmPe(null), 0);
});

test("Usar escreve a técnica pelo nome, com alvo só quando ela ataca", () => {
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, "Lobo"), "Uso Raio de Gelo contra Lobo.");
  assert.equal(textoDaTecnica({ nome: "Toque Curativo", modo: "cura" }, "Lobo"), "Uso Toque Curativo.");
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, ""), "Uso Raio de Gelo.");
});
