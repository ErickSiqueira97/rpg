// Títulos dos cartões de dado: de quem é o dado e a conta inteira do dano.
import { test } from "node:test";
import assert from "node:assert/strict";
import { textoDoGrupo, rotuloDeOutro } from "../../static/mesa/mesa-jogo.js";

test("o dano do inimigo mostra a conta inteira que o servidor mandou", () => {
  const g = { rotulo: "Dano de Bandido", quem: "inimigo", dados: [{ tipo: "d6", valor: 1 }], conta: "D6 1 + modificador 2 = 3 contundente" };
  assert.equal(textoDoGrupo(g), "Dano de Bandido: D6 1 + modificador 2 = 3 contundente");
  // Sem conta (dado puro), continua mostrando só os dados.
  assert.equal(textoDoGrupo({ rotulo: "Seu ataque", dados: [{ tipo: "d20", valor: 14 }] }), "Seu ataque: d20 = 14");
});

test("quem assiste vê o nome de quem rolou, não 'Seu ataque'", () => {
  assert.equal(rotuloDeOutro("Seu ataque", "Rizzo"), "Ataque de Rizzo");
  assert.equal(rotuloDeOutro("Seu dano", "Rizzo"), "Dano de Rizzo");
  assert.equal(rotuloDeOutro("Sua reação: Riposta", "Rizzo"), "Reação de Rizzo: Riposta");
  assert.equal(rotuloDeOutro("Ataque de Lobo", "Rizzo"), "Ataque de Lobo");
  assert.equal(rotuloDeOutro("Seu ataque", ""), "Seu ataque");
  // Nota 91: a resistência contra a ação especial do inimigo diz de quem é e contra o quê.
  assert.equal(rotuloDeOutro("Sua resistência de Força contra Bote que Prende", "Rizzo"),
    "Resistência de Rizzo, de Força contra Bote que Prende");
});

test("playtest 15/12: dado sem conta do servidor nunca vira \"D63\"", () => {
  const um = textoDoGrupo({ rotulo: "Golpe oculto", dados: [{ tipo: "d6", valor: 3 }] });
  assert.equal(um, "Golpe oculto: 1d6 = 3");
  const dois = textoDoGrupo({ rotulo: "Seu dano", dados: [{ tipo: "d6", valor: 3 }, { tipo: "d6", valor: 2 }] });
  assert.equal(dois, "Seu dano: 2d6 = 3 + 2");
  assert.doesNotMatch(um + dois, /D\d/);
});
