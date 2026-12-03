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

const { qualidadeDoAparelho, avaliarDesempenho, qualidadeAtiva, palpiteDoHardware } = await import("../../static/mesa/mesa.js");

beforeEach(() => {
  armazem.clear();
  hw.hardwareConcurrency = 8;
  hw.deviceMemory = 8;
  globalThis.screen = { width: 1920, height: 1080 };
});

test("máquina boa começa em alta; celular em média; só aparelho fraco de verdade em leve", () => {
  assert.equal(qualidadeDoAparelho(), "alta");
  hw.hardwareConcurrency = 4;
  assert.equal(qualidadeDoAparelho(), "media");
  hw.hardwareConcurrency = 8;
  globalThis.screen = { width: 390, height: 844 };
  assert.equal(qualidadeDoAparelho(), "media");
  hw.deviceMemory = 2;
  assert.equal(qualidadeDoAparelho(), "baixa");
  hw.deviceMemory = undefined;
  hw.hardwareConcurrency = 2;
  assert.equal(qualidadeDoAparelho(), "baixa");
  // Sem informação de hardware (iPhone): decide pela tela e depois pela medição.
  hw.hardwareConcurrency = undefined;
  assert.equal(palpiteDoHardware(), "media");
});

test("lance lento desce um nível por vez: alta, média, leve, 2D", () => {
  avaliarDesempenho("alta", { fpsMedio: 55, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "alta");
  avaliarDesempenho("alta", { fpsMedio: 31, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "media");
  avaliarDesempenho("media", { fpsMedio: 25, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "baixa");
  avaliarDesempenho("baixa", { fpsMedio: 15, quadros: 60 });
  assert.equal(qualidadeDoAparelho(), "2d");
});

test("três lances folgados sobem um nível, mas nunca de volta para um que já foi lento", () => {
  globalThis.screen = { width: 390, height: 844 };
  assert.equal(qualidadeDoAparelho(), "media");
  for (let i = 0; i < 2; i++) avaliarDesempenho("media", { fpsMedio: 60, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "media");
  avaliarDesempenho("media", { fpsMedio: 60, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "alta");
  avaliarDesempenho("alta", { fpsMedio: 30, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "media");
  for (let i = 0; i < 5; i++) avaliarDesempenho("media", { fpsMedio: 60, quadros: 90 });
  assert.equal(qualidadeDoAparelho(), "media");
});

test("qualidade ativa diz o nome e se é automática", () => {
  assert.deepEqual(qualidadeAtiva(), { qualidade: "alta", nome: "Alta", automatica: true });
  localStorage.setItem("mesaQualidade", "media");
  assert.deepEqual(qualidadeAtiva(), { qualidade: "media", nome: "Média", automatica: false });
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
