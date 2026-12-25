import { test } from "node:test";
import assert from "node:assert/strict";
import { partesDoDano } from "../../static/mesa/mesa-jogo.js";

// Reteste do Bambu (24/12): o teto do golpe do Krampus cortava o golpe do Correntado, e a mesa escrevia
// "10 de dano (17 antes da resistência)", num herói sem resistência nenhuma.
const g = (danoConta) => ({ dados: [{ tipo: "d8", valor: 8 }, { tipo: "d8", valor: 7 }], danoConta: { mod: 2, tipo: "frio", ...danoConta } });

test("golpe cortado pelo teto diz que foi o teto", () => {
  const r = partesDoDano(g({ bruto: 17, final: 10, teto: true, antesDoTeto: 17 })).resultado;
  assert.equal(r, "10 de dano (17 antes do teto do golpe)");
});

test("resistência e teto no mesmo golpe aparecem os dois", () => {
  const r = partesDoDano(g({ bruto: 34, final: 10, teto: true, antesDoTeto: 17 })).resultado;
  assert.equal(r, "10 de dano (34 antes da resistência e do teto do golpe)");
});

test("sem teto, a resistência segue como antes", () => {
  assert.equal(partesDoDano(g({ bruto: 17, final: 8 })).resultado, "8 de dano (17 antes da resistência)");
  assert.equal(partesDoDano(g({ bruto: 17, final: 17 })).resultado, "17 de dano");
});

test("cura segue com a metade", () => {
  assert.equal(partesDoDano(g({ bruto: 10, final: 5, tipo: "cura" })).resultado, "5 PV de cura (10 antes da metade)");
});
