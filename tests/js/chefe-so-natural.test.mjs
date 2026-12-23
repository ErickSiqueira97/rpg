// Reteste do Bambu (22/12): contra o chefe sem o segredo só o 20 natural decide. A mesa e a voz dizem a regra real,
// nunca "17 contra CD 13 — Falha" (app/engine/chefe.so_natural, app/engine/dados.resumo_mecanico).
import { test } from "node:test";
import assert from "node:assert/strict";
import { linhasDoResumo, placarDoResumo } from "../../static/mesa/mesa-jogo.js";
import { ganchoDoDado } from "../../static/voz.js";

const resumo = { tipo: "teste", rotulo: "Persuasão", dados: [15], modo: "normal", natural: 15, total: 15, cd: 20,
  alvo: "20 natural", resultado: "falha", critico: false, modificadores: [], soNatural: true };

test("a mesa diz que só o 20 natural vale, sem CD", () => {
  const linhas = linhasDoResumo(resumo);
  assert.ok(linhas.includes("Precisa: 20 natural (bônus e CD não contam)"), linhas.join(" | "));
  assert.ok(!linhas.some((l) => l.startsWith("CD")), linhas.join(" | "));
  assert.ok(linhas.includes("Resultado: Falha"));
  const placar = placarDoResumo(resumo);
  assert.equal(placar.contra, "precisa de 20 natural");
  assert.equal(placar.numero, 15);
});

test("a voz não lê uma CD que não decide", () => {
  const fala = ganchoDoDado(resumo);
  assert.ok(fala.includes("Só um 20 natural vale."), fala);
  assert.ok(!/contra CD/.test(fala), fala);
});

test("teste comum segue com a CD", () => {
  const comum = { ...resumo, soNatural: undefined, total: 17, cd: 13, alvo: "CD", resultado: "sucesso" };
  assert.ok(linhasDoResumo(comum).includes("CD: 13"));
  assert.equal(placarDoResumo(comum).contra, "contra CD 13");
});
