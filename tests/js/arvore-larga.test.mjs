// Cartão 287, ajuste (Erick jogando, 27/12 02:18): a teia da Árvore NÃO estica em tela larga. O #637 multiplicava o x de
// mundo dos nós pela proporção do palco (até 2,2) e os ícones vizinhos ficaram longe uns dos outros; o Erick reprovou.
// Em qualquer régua os nós ficam no x e y do servidor, os anéis são círculos e o zoom mínimo é o do círculo no lado menor
// do palco. Roda os métodos de verdade da Teia (static/arvore.js) numa VM, com `this` de mentira, sem DOM. A prova em
// navegador é scripts/ux/checar-arvore-larga.mjs.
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
  t.dados = { mundo: { raio: 1000 }, nos: [] };
  return t;
};

test("arvore.js: nada estica o x dos nós pela proporção do palco", () => {
  assert.doesNotMatch(fonte, /esticar/i, "o fator esticar do #637 saiu");
  assert.doesNotMatch(fonte, /xServidor/, "os nós usam o x do servidor direto");
  assert.doesNotMatch(fonte, /s\("ellipse"/, "os anéis não viram elipses");
  assert.match(fonte, /s\("circle", \{ class: "arv-anel", r: meio\.toFixed\(1\) \}\)/, "anel de camada é círculo");
  assert.match(fonte, /s\("circle", \{ class: "arv-anel-portao", r: Number\(r\)\.toFixed\(1\) \}\)/, "anel de portão é círculo");
  assert.match(fonte, /const x = r \* Math\.cos\(a\);/, "portão no raio do servidor, sem fator no x");
});

test("arvore.js: o zoom mínimo é o do círculo no lado menor do palco, em pé e deitado", () => {
  assert.equal(teia(360, 588).zoomMin(), 360 / 2000);
  assert.equal(teia(412, 840).zoomMin(), 412 / 2000);
  // Deitado: o círculo cabe na altura. Na tela, a distância entre vizinhos fica na mesma proporção do tamanho do ícone
  // (o zoom é igual nos dois eixos), como era antes do #637.
  assert.equal(teia(1366, 716).zoomMin(), 716 / 2000);
  assert.equal(teia(640, 312).zoomMin(), 312 / 2000);
});
