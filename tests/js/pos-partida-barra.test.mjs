// Fase 1d+1e, Frente A: a barra de Fragmento do pós-partida mostrava 0/2 depois de uma vitória. O cartão desenhava
// o "antes" e só trocava pelo saldo no fim da animação. Agora nasce com o saldo já creditado (static/pos-partida.js).
import { test } from "node:test";
import assert from "node:assert/strict";
import { barraInicial } from "../../static/pos-partida.js";

const degrau = (fragmentos, nome = "Bronze II") => ({ liga: "bronze", posicaoNome: nome, fragmentos, fragmentosPorDivisao: 2 });

test("vitória sem trocar de divisão: começa em 1/2 e acende o Fragmento novo", () => {
  const b = barraInicial({ fragmentos: 1, antes: degrau(0), depois: degrau(1) });
  assert.equal(b.mudou, false);
  assert.equal(b.degrau.fragmentos, 1);
  assert.deepEqual(b.destaque, { indice: 0, efeito: "acende" });
});

test("derrota que tira Fragmento: começa no saldo novo e racha o que saiu", () => {
  const b = barraInicial({ fragmentos: -1, antes: degrau(2), depois: degrau(1) });
  assert.equal(b.degrau.fragmentos, 1);
  assert.deepEqual(b.destaque, { indice: 1, efeito: "racha" });
});

test("subiu de divisão: mostra o antes e troca na animação (a troca é o espetáculo)", () => {
  const b = barraInicial({ fragmentos: 1, subiu: "divisao", antes: degrau(1), depois: degrau(0, "Bronze I") });
  assert.equal(b.mudou, true);
  assert.equal(b.degrau.posicaoNome, "Bronze II");
  assert.equal(b.destaque, null);
});
