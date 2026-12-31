// Cartão 386 (Auditoria 108 · Duelos e Ligas): a faixa da liga sob o placar do duelo ranqueado.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
const funcao = (nome) => fonte.match(new RegExp("function " + nome + "\\([^]*?\\n  }"))[0];
function faixa(d, modo = "duelo") {
  montarTela(createRequire(import.meta.url), []);
  return new Function("modo", "const treino = () => modo === \"treino\";\n" + funcao("el") + "\nreturn " + funcao("faixaDaLiga"))(modo)(d);
}
const RECRUTA = { liga: "recruta", posicaoNome: "Recruta da Guilda III", fragmentos: 1, fragmentosPorDivisao: 2, vale: true,
  vitoria: "+1 Fragmento e sobe para Recruta da Guilda II", derrota: "o Recruta da Guilda não perde Fragmento" };
const ranqueado = (ligaEmJogo, extra = {}) => ({ tipo: "ranqueado", estado: "ativo", ligaEmJogo, ...extra });

test("386: o duelo ranqueado mostra a posição, os Fragmentos e o que a vitória e a derrota valem", () => {
  const p = faixa(ranqueado(RECRUTA));
  assert.equal(p.id, "duelo-liga");
  assert.equal(p.querySelector("strong").textContent, "Recruta da Guilda III · 1/2 Fragmentos");
  assert.equal(p.querySelector("span").textContent,
    "Vitória: +1 Fragmento e sobe para Recruta da Guilda II. Derrota: o Recruta da Guilda não perde Fragmento.");
});

test("386: na Lendas Vivas (sem divisão) a faixa conta os Fragmentos, no singular quando é 1", () => {
  const p = faixa(ranqueado({ ...RECRUTA, liga: "lendas", posicaoNome: "Lendas Vivas", fragmentos: 1, fragmentosPorDivisao: null }));
  assert.equal(p.querySelector("strong").textContent, "Lendas Vivas · 1 Fragmento");
});

test("386: o mesmo par no dia mostra o motivo no lugar do que vale", () => {
  const motivo = "Vocês dois já fizeram um duelo ranqueado valendo Fragmento hoje. O próximo entre vocês vale amanhã.";
  const p = faixa(ranqueado({ ...RECRUTA, vale: false, motivo, vitoria: undefined, derrota: undefined }));
  assert.equal(p.querySelector("span").textContent, motivo);
});

test("386: sem faixa no amistoso, no fim, no treino e sem temporada", () => {
  assert.equal(faixa({ tipo: "amistoso", estado: "ativo", ligaEmJogo: RECRUTA }), null);
  assert.equal(faixa(ranqueado(RECRUTA, { estado: "encerrado" })), null);
  assert.equal(faixa(ranqueado(RECRUTA), "treino"), null);
  assert.equal(faixa(ranqueado(null)), null);
});
