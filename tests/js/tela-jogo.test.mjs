// Fase 0 (plano de 15/12): as regras puras do painel de técnicas, iguais nos quatro modos.
import { test } from "node:test";
import assert from "node:assert/strict";

const { custoEmPe, textoDaTecnica, chaveDoDeck } = await import(new URL("../../static/tela-jogo.js", import.meta.url));

test("bug 6: o custo é o custoPe da API (o da Ficha e da cobrança), não um padrão de 2 PE", () => {
  assert.equal(custoEmPe({ circulo: 1, custoPe: 1 }), 1);
  assert.equal(custoEmPe({ circulo: 0, custoPe: 0 }), 0);
  assert.equal(custoEmPe({ circulo: 2, custoPe: 4 }), 4);
  assert.equal(custoEmPe(null), 0);
});

test("bug 2: a lista do deck vale para uma partida só", () => {
  assert.notEqual(chaveDoDeck("h1", "saga:a"), chaveDoDeck("h1", "saga:b"));
  assert.equal(chaveDoDeck("h1", "grupo:x"), chaveDoDeck("h1", "grupo:x"));
});

test("Usar escreve a técnica pelo nome, com alvo só quando ela ataca", () => {
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, "Lobo"), "Uso Raio de Gelo contra Lobo.");
  assert.equal(textoDaTecnica({ nome: "Toque Curativo", modo: "cura" }, "Lobo"), "Uso Toque Curativo.");
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, ""), "Uso Raio de Gelo.");
});
