// Títulos dos cartões de dado: de quem é o dado e a conta inteira do dano.
import { test } from "node:test";
import assert from "node:assert/strict";
import { textoDoGrupo, rotuloDeOutro } from "../../static/mesa/mesa-jogo.js";

test("o dano do inimigo mostra a conta inteira que o servidor mandou", () => {
  const g = { rotulo: "Dano de Bandido", quem: "inimigo", dados: [{ tipo: "d6", valor: 1 }], conta: "D6 1 + modificador 2 = 3 contundente" };
  assert.equal(textoDoGrupo(g), "Dano de Bandido: D6 1 + modificador 2 = 3 contundente");
  // Sem conta (dado puro), continua mostrando só os dados.
  assert.equal(textoDoGrupo({ rotulo: "Seu ataque", dados: [{ tipo: "d20", valor: 14 }] }), "Seu ataque: D20 14");
});

test("quem assiste vê o nome de quem rolou, não 'Seu ataque'", () => {
  assert.equal(rotuloDeOutro("Seu ataque", "Rizzo"), "Ataque de Rizzo");
  assert.equal(rotuloDeOutro("Seu dano", "Rizzo"), "Dano de Rizzo");
  assert.equal(rotuloDeOutro("Sua reação: Riposta", "Rizzo"), "Reação de Rizzo: Riposta");
  assert.equal(rotuloDeOutro("Ataque de Lobo", "Rizzo"), "Ataque de Lobo");
  assert.equal(rotuloDeOutro("Seu ataque", ""), "Seu ataque");
});
