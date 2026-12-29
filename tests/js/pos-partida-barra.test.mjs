// Fase 1d+1e, Frente A: a barra de Fragmento do pós-partida mostrava 0/2 depois de uma vitória. O cartão desenhava
// o "antes" e só trocava pelo saldo no fim da animação. Agora nasce com o saldo já creditado (static/pos-partida.js),
// também na troca de divisão (Anime.js Onda 1, item 2b).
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

// Anime.js Onda 1 (2b): derrota é estado final seco; a racha animada saiu (divergência 11 da fase).
test("derrota que tira Fragmento: começa no saldo novo, sem destaque", () => {
  const b = barraInicial({ fragmentos: -1, antes: degrau(2), depois: degrau(1) });
  assert.equal(b.degrau.fragmentos, 1);
  assert.equal(b.destaque, null);
});

// Anime.js Onda 1 (2b): a posição final é a do servidor desde a primeira pintura; a cerimônia vem por cima
// (divergência 10 da fase: antes este caso fixava o "antes" na tela até o fim da animação).
test("subiu de divisão: nasce já na divisão nova, e a cerimônia vem por cima", () => {
  const b = barraInicial({ fragmentos: 1, subiu: "divisao", antes: degrau(1), depois: degrau(0, "Bronze I") });
  assert.equal(b.mudou, true);
  assert.equal(b.degrau.posicaoNome, "Bronze I");
  assert.equal(b.degrau.fragmentos, 0);
  assert.equal(b.destaque, null);
});
