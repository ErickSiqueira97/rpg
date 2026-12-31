// Cartão 343 (Erick, 30/12): no desktop a Árvore abre no herói com o primeiro anel legível, como no celular. O #716
// (cartão 306) abria o palco largo com a teia inteira (zoomMin): na teia de raio ~1965 isso dá k ~0,15 e os 11 selos
// das Vias caíam num anel de ~30 px, com os nomes um em cima do outro. Roda os métodos de verdade da Teia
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

// A teia de hoje (app/arvore_tela.py, layout()): raio do mundo 1965,4; os selos das Vias num anel de raio ~199.
const RAIO_MUNDO = 1965.4;
const RAIO_SELOS = (74 + 300) / 2 + 12;
const selos = () => Object.fromEntries(Array.from({ length: 11 }, (_, i) => {
  const a = (i / 11) * 2 * Math.PI - Math.PI / 2;
  return ["via" + i, { x: RAIO_SELOS * Math.cos(a), y: RAIO_SELOS * Math.sin(a), r: 30 }];
}));

const teia = (w, h) => {
  const t = Object.create(Teia.prototype);
  t.tamanho = () => ({ w, h });
  t.o = { modo: "progredir" }; // o padrão de montar(): a teia do hub (a da missão, modo "usar", tem regra própria — cartão 202)
  t.dados = { mundo: { raio: RAIO_MUNDO, medalhao: 74 }, nos: [] };
  t.selosDasVias = selos();
  t.cam = { k: 1, x: 0, y: 0 };
  t.mundo = { setAttribute() {} };
  t.raiz = { style: { setProperty() {} }, dataset: {} };
  t.pararDeslize = () => {};
  return t;
};

for (const [w, h] of [[1366, 716], [1920, 900], [1280, 640]]) {
  test(`arvore.js: desktop ${w}×${h} abre no herói com os nomes das Vias legíveis`, () => {
    const t = teia(w, h);
    t.enquadrar();
    assert.ok(t.cam.k > t.zoomMin(), "não abre mais na teia inteira (zoomMin)");
    assert.ok(t.cam.k >= 0.45, "nunca mais longe que o zoom do toque");
    assert.equal(t.cam.x, w / 2, "herói no centro (x)");
    assert.equal(t.cam.y, h / 2, "herói no centro (y)");
    // O anel dos selos na tela: com 11 Vias, cada nome tem ao menos ~80 px de arco (no #716 eram ~17 px).
    const arco = (2 * Math.PI * RAIO_SELOS * t.cam.k) / 11;
    assert.ok(arco >= 80, `arco por Via na tela: ${arco.toFixed(0)} px`);
    // O primeiro anel inteiro (selos e nomes) cabe no palco.
    const caixa = t.caixaDoPrimeiroAnel();
    assert.ok(caixa.w * t.cam.k <= w && caixa.h * t.cam.k <= h, "primeiro anel cabe no palco");
  });
}

test("arvore.js: desktop e celular abrem pela mesma regra", () => {
  const regra = (t) => Math.max(t.zoomMin(), 0.45, t.zoomQueCabe(t.caixaDoPrimeiroAnel()));
  for (const [w, h] of [[360, 588], [412, 840], [1366, 716], [1920, 900]]) {
    const t = teia(w, h);
    t.enquadrar();
    assert.equal(t.cam.k, regra(t), `${w}×${h}`);
    assert.equal(t.kAbertura, t.cam.k, `${w}×${h}: o zoom de abertura fica guardado para os nomes crescerem com o "+"`);
  }
});

test("arvore.js: no desktop, o \"−\" ainda chega à teia inteira", () => {
  const t = teia(1366, 716);
  t.enquadrar();
  for (let i = 0; i < 40; i++) t.zoomEm(0.8, 683, 358);
  assert.equal(t.cam.k, t.zoomMin());
});
