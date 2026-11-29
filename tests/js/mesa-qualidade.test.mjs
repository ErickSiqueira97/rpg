// Qualidade da mesa por aparelho: escolha do jogador, medição e palpite pelo hardware.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

const armazem = new Map();
globalThis.localStorage = {
  getItem: (k) => (armazem.has(k) ? armazem.get(k) : null),
  setItem: (k, v) => armazem.set(k, String(v)),
  removeItem: (k) => armazem.delete(k),
};
const hw = { hardwareConcurrency: 8, deviceMemory: 8 };
Object.defineProperty(globalThis, "navigator", { value: hw, configurable: true, writable: true });
globalThis.screen = { width: 1920, height: 1080 };

const { qualidadeDoAparelho, avaliarDesempenho } = await import("../../static/mesa/mesa.js");

beforeEach(() => {
  armazem.clear();
  hw.hardwareConcurrency = 8;
  globalThis.screen = { width: 1920, height: 1080 };
});

test("máquina boa começa em alta; fraca ou tela pequena começa leve", () => {
  assert.equal(qualidadeDoAparelho(), "alta");
  hw.hardwareConcurrency = 4;
  assert.equal(qualidadeDoAparelho(), "baixa");
  hw.hardwareConcurrency = 8;
  globalThis.screen = { width: 390, height: 844 };
  assert.equal(qualidadeDoAparelho(), "baixa");
});

test("lance lento em alta rebaixa para leve; leve muito lento vai para 2D", () => {
  avaliarDesempenho("alta", { fpsMedio: 55, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "alta");
  avaliarDesempenho("alta", { fpsMedio: 31, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "baixa");
  avaliarDesempenho("baixa", { fpsMedio: 15, quadros: 60 });
  assert.equal(qualidadeDoAparelho(), "2d");
});

test("poucos quadros não bastam para julgar", () => {
  avaliarDesempenho("alta", { fpsMedio: 10, quadros: 5 });
  assert.equal(qualidadeDoAparelho(), "alta");
});

test("a escolha do jogador manda e desliga o ajuste automático", () => {
  localStorage.setItem("mesaQualidade", "alta");
  avaliarDesempenho("alta", { fpsMedio: 20, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "alta");
  localStorage.setItem("mesaQualidade", "2d");
  assert.equal(qualidadeDoAparelho(), "2d");
  assert.equal(qualidadeDoAparelho("baixa"), "baixa"); // pedido explícito do código (protótipo) vence
});
