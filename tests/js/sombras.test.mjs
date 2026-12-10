// Sombras do Pastor de Sombras: a linha do painel de combate e os chips "Chamar sombras" / "Erguer sombra".
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const sombras = require("../../static/sombras.js");

const base = { custoErguer: 3, custoChamar: 2, guardadas: [], limite: { ativas: 2, guardadas: 2, menores: 0 } };

test("linha das sombras: nomes, guarda, menores em contagem e o alvo", () => {
  const mundo = { sombras: { ...base, alvo: "Bandido", naLuta: [
    { nome: "Sombra de Lobo", guarda: false, menor: false },
    { nome: "Sombra de Urso", guarda: true, menor: false },
    { nome: "Sombra menor", menor: true }, { nome: "Sombra menor", menor: true },
  ] } };
  assert.equal(sombras.linhaSombras(mundo), "Sombras: Sombra de Lobo · Sombra de Urso (guarda) · 2 menores → Bandido");
});

test("sem sombra na luta, sem linha", () => {
  assert.equal(sombras.linhaSombras({ sombras: { ...base, naLuta: [] } }), "");
  assert.equal(sombras.linhaSombras({}), "");
});

test("chips só aparecem quando dá e quando há PE", () => {
  const mundo = { pe: 5, sombras: { ...base, naLuta: [], podeChamar: true, podeErguer: true } };
  assert.deepEqual(sombras.ideias(mundo).map((i) => i.rotulo), ["Chamar sombras", "Erguer sombra"]);
  assert.ok(sombras.ideias(mundo).every((i) => i.enviar && i.texto));
  assert.deepEqual(sombras.ideias({ ...mundo, pe: 2 }).map((i) => i.rotulo), ["Chamar sombras"]);
  assert.deepEqual(sombras.ideias({ ...mundo, pe: 1 }), []);
  assert.deepEqual(sombras.ideias({ pe: 9 }), []);
});
