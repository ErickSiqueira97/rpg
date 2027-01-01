// Cartão 421 (QA): o golpe do inimigo passava da defesa, a sua reação o desfazia e cobrava PE, e a mesa dizia
// "15 contra a defesa 12 · Erro" sem mostrar a reação nem o PE. Agora o veredito é "Evitado pela reação" e o
// placar diz qual reação e quanto PE ela custou.
import { test } from "node:test";
import assert from "node:assert/strict";
import { criarDocumento } from "./dom-minimo.mjs";

globalThis.document = criarDocumento();
const { placarDoInimigo, fraseDoPlacar, textoDoPasso } = await import("../../static/mesa/mesa-jogo.js");

const evitado = {
  rotulo: "Ataque de Lobo", quem: "inimigo", lado: "inimigo", dados: [{ tipo: "d20", valor: 7 }],
  ataque: { usado: 7, mod: 8, total: 15, ca: 12, resultado: "evitado", reacao: { nome: "Escudo de Tinta", efeito: "+5 de defesa", pe: 2 } },
};

test("golpe desfeito pela reação não é rotulado Erro e mostra a reação com o PE", () => {
  const p = placarDoInimigo(evitado);
  assert.equal(p.veredito, "Evitado pela reação");
  assert.equal(p.tom, "falha");
  assert.equal(p.reacao, "Escudo de Tinta: +5 de defesa, −2 PE");
  assert.equal(fraseDoPlacar("Ataque de Lobo", p, p.soma),
    "Ataque de Lobo: d20 7, 7 + 8 = 15, contra a defesa 12, Evitado pela reação, Escudo de Tinta: +5 de defesa, −2 PE.");
  const passo = textoDoPasso({ grupos: [evitado] }, null, false);
  assert.deepEqual(passo.depois, ["d20 + 8 → 15 contra a defesa 12 · Evitado pela reação", "Escudo de Tinta: +5 de defesa, −2 PE"]);
});

test("reação sem custo não inventa PE; erro e acerto comuns ficam como estavam", () => {
  const semCusto = { ...evitado, ataque: { ...evitado.ataque, reacao: { nome: "Marca de Linhagem", efeito: "antevê o golpe", pe: 0 } } };
  assert.equal(placarDoInimigo(semCusto).reacao, "Marca de Linhagem: antevê o golpe");
  const erro = placarDoInimigo({ ...evitado, ataque: { usado: 3, mod: 8, total: 11, ca: 12, resultado: "erro" } });
  assert.equal(erro.veredito, "Erro");
  assert.equal(erro.reacao, "");
  assert.equal(placarDoInimigo({ ...evitado, ataque: { usado: 9, mod: 8, total: 17, ca: 12, resultado: "acerto" } }).veredito, "Acerto");
});
