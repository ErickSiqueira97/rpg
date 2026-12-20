import { test } from "node:test";
import assert from "node:assert/strict";
import { partesDoDano } from "../../static/mesa/mesa-jogo.js";

// Fase 1d (mesa de dados): PV temporário e cura não aparecem como "dano"; o valor é o do motor.
const g = (tipo, final, bruto = final) => ({ dados: [{ tipo: "d4", valor: 2 }, { tipo: "d4", valor: 3 }], danoConta: { mod: 4, bruto, final, tipo } });

test("PV temporários com o rótulo certo", () => {
  assert.equal(partesDoDano(g("PV temporários", 9)).resultado, "9 PV temporários");
});

test("cura soma o modificador (valor do motor)", () => {
  assert.equal(partesDoDano(g("cura", 9)).resultado, "9 PV de cura");
});

test("dano segue como antes", () => {
  assert.equal(partesDoDano(g("cortante", 9)).resultado, "9 de dano");
});
