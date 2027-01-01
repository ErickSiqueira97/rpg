// Cartão 434: depois do #838, a rolagem que passa com custo dizia "Falha · passa com custo" só no destaque.
// A lista do cartão, o selo da falha crítica, a voz e o selo de crítico do solo diziam outra coisa.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { linhasDoResumo, momentoDoResumo, placarDoResumo, seloDoDestaque } from "../../static/mesa/mesa-jogo.js";
import { ganchoDoDado } from "../../static/voz.js";

const comCusto = { tipo: "teste", rotulo: "Atletismo", dados: [7], modo: "normal", natural: 7, total: 7, cd: 15,
  alvo: "CD", resultado: "falha", comCusto: true };

test("lista do cartão e placar dizem o mesmo veredito com custo", () => {
  const placar = placarDoResumo(comCusto);
  assert.equal(placar.veredito, "Falha · passa com custo");
  assert.ok(linhasDoResumo(comCusto).includes("Resultado: Falha · passa com custo"));
  assert.ok(linhasDoResumo({ ...comCusto, comCusto: undefined }).includes("Resultado: Falha"));
});

test("selo da falha crítica mantém o custo; sem custo segue igual", () => {
  const um = { ...comCusto, dados: [1], natural: 1, total: 1 };
  const momento = momentoDoResumo(um);
  assert.equal(momento, "falha");
  assert.equal(seloDoDestaque(placarDoResumo(um), momento), "FALHA CRÍTICA · passa com custo");
  const semCusto = { ...um, comCusto: undefined };
  assert.equal(seloDoDestaque(placarDoResumo(semCusto), momentoDoResumo(semCusto)), "FALHA CRÍTICA");
  assert.equal(seloDoDestaque(placarDoResumo({ ...comCusto, total: 15, resultado: "sucesso", comCusto: undefined }), null), "Sucesso");
});

test("voz diz o custo, e o 20 que falhou com custo não vira crítico", () => {
  assert.match(ganchoDoDado(comCusto), /Falha\. Mas passa com custo\.$/);
  const vinte = { ...comCusto, dados: [20], natural: 20, total: 22, cd: 25 };
  assert.equal(momentoDoResumo(vinte), null);
  assert.doesNotMatch(ganchoDoDado(vinte), /crítico/i);
  assert.match(ganchoDoDado({ ...comCusto, comCusto: undefined }), /Falha\.$/);
});

test("solo: o selo de crítico não lê o 'sucesso' que a rolagem com custo guarda para o mundo", () => {
  const app = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
  const linha = app.match(/const critico = mudou && \([\s\S]*?\);/)[0];
  assert.match(linha, /!nova\.comCusto/);
});
