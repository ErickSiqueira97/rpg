// Cartão 396: o veredito da mesa e da voz é o do servidor. Total < CD é Falha; o natural nunca contradiz o resultado.
import { test } from "node:test";
import assert from "node:assert/strict";
import { momentoDoResumo, placarDoResumo } from "../../static/mesa/mesa-jogo.js";
import { ganchoDoDado } from "../../static/voz.js";

const teste = { tipo: "teste", rotulo: "Atletismo", dados: [7], modo: "normal", natural: 7, total: 7, cd: 15, alvo: "CD" };

test("placar: falha é Falha, sucesso é Sucesso, e a falha com custo diz o custo", () => {
  assert.equal(placarDoResumo({ ...teste, resultado: "falha" }).veredito, "Falha");
  assert.equal(placarDoResumo({ ...teste, total: 15, resultado: "sucesso" }).veredito, "Sucesso");
  const custo = placarDoResumo({ ...teste, resultado: "falha", comCusto: true });
  assert.equal(custo.veredito, "Falha · passa com custo");
  assert.equal(custo.tom, "falha");
});

test("naturais: 1 que passou não é falha crítica; 20 que falhou não é crítico", () => {
  assert.equal(momentoDoResumo({ ...teste, natural: 1, dados: [1], total: 16, cd: 10, resultado: "sucesso" }), null);
  assert.equal(momentoDoResumo({ ...teste, natural: 1, dados: [1], total: 4, resultado: "falha" }), "falha");
  assert.equal(momentoDoResumo({ ...teste, natural: 20, dados: [20], total: 18, cd: 25, resultado: "falha" }), null);
  assert.equal(momentoDoResumo({ ...teste, natural: 20, dados: [20], total: 24, resultado: "sucesso" }), "critico");
  assert.match(ganchoDoDado({ ...teste, natural: 1, dados: [1], total: 16, cd: 10, resultado: "sucesso" }), /Sucesso!$/);
  assert.match(ganchoDoDado({ ...teste, natural: 20, dados: [20], total: 18, cd: 25, resultado: "falha" }), /Falha\.$/);
});
