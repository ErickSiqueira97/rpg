// Cartão 306 (Erick, 29/12): no desktop a vista inicial não corta a teia nas bordas. O palco largo (1366×768,
// 1920×959) usa zoomMin() — a teia inteira cabe com o herói no centro; no celular (360×640, 412×892) o
// enquadramento do primeiro anel fica intacto (cam.k maior que zoomMin()). Roda os métodos de verdade da Teia
// (static/arvore.js) numa VM, com `this` de mentira, sem DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const contexto = { window: {}, document: {}, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nglobalThis.Teia = Teia;", contexto);
const { Teia } = contexto;

const teia = (w, h) => {
  const t = Object.create(Teia.prototype);
  t.tamanho = () => ({ w, h });
  t.dados = { mundo: { raio: 1000, medalhao: 74 }, nos: [] };
  t.selosDasVias = {};
  t.cam = { k: 1, x: 0, y: 0 };
  t.mundo = { setAttribute() {} };
  t.raiz = { style: { setProperty() {} }, dataset: {} };
  t.pararDeslize = () => {};
  return t;
};

test("arvore.js: palco largo enquadra a teia inteira com o herói no centro", () => {
  const t1366 = teia(1366, 716);
  t1366.enquadrar();
  assert.equal(t1366.cam.k, t1366.zoomMin(), "1366×716: zoom é zoomMin()");
  assert.equal(t1366.cam.k, 716 / 2000, "1366×716: k = 716/2000");
  assert.equal(t1366.cam.x, 1366 / 2, "1366×716: x no centro do palco");
  assert.equal(t1366.cam.y, 716 / 2, "1366×716: y no centro do palco");

  const t1920 = teia(1920, 900);
  t1920.enquadrar();
  assert.equal(t1920.cam.k, t1920.zoomMin(), "1920×900: zoom é zoomMin()");
  assert.equal(t1920.cam.k, 900 / 2000, "1920×900: k = 900/2000");
  assert.equal(t1920.cam.x, 960, "1920×900: x = 960");
  assert.equal(t1920.cam.y, 450, "1920×900: y = 450");
});

test("arvore.js: celular mantém o enquadramento do primeiro anel (k maior que zoomMin)", () => {
  const t360 = teia(360, 588);
  t360.enquadrar();
  assert.ok(t360.cam.k > t360.zoomMin(), "360×588: k maior que zoomMin()");

  const t412 = teia(412, 840);
  t412.enquadrar();
  assert.ok(t412.cam.k > t412.zoomMin(), "412×840: k maior que zoomMin()");
});
