// A carta da moldura "Na vitrine" (folha do jogador nos Rankings, QA do Erick de 24/12): dentro do arco vai o herói de
// verdade — a foto dele, a gravura da raça ou, sem nenhuma das duas, o capuz — com o nome e o nível dele. O estudo de
// proporção (o manequim de linhas-guia) não aparece mais ali. Sem herói (Loja, Coleção), a prévia segue como era.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function tela() {
  const { window } = montarTela(require, ["../../static/arte.js", "../../static/arte-ia.js", "../../static/retrato.js", "../../static/cosmeticos.js"]);
  return window;
}
const todos = (no, tag) => (no.tagName && no.tagName.toLowerCase() === tag ? [no] : []).concat(...(no.childNodes || []).map((f) => todos(f, tag)));
const textos = (no) => todos(no, "text").map((t) => t.textContent);
// O estudo se reconhece pelo círculo-guia de raio 96 em volta da cabeça.
const temEstudo = (no) => todos(no, "circle").some((c) => String(c.getAttribute("r")) === "96");

test("herói com foto: a foto dentro do arco, com o nome e o nível do herói", () => {
  const w = tela();
  const caixa = w.rpgCosmeticos.previa("moldura", "ouro_negro", { nome: "Tizas", nivel: 7, retrato: { tipo: "upload", url: "/api/retratos/abc.jpg" } });
  const imgs = todos(caixa, "image");
  assert.equal(imgs.length, 1);
  assert.equal(imgs[0].getAttribute("href"), "/api/retratos/abc.jpg");
  assert.deepEqual(textos(caixa), ["VII", "Tizas"]);
  assert.equal(temEstudo(caixa), false);
});

test("herói sem foto, com gravura de raça: a gravura, como no avatar do topo", () => {
  const w = tela();
  const caixa = w.rpgCosmeticos.previa("moldura", "estelar", { nome: "Lia", nivel: 2, retrato: null, racaId: "humano", corpo: "masculino" });
  assert.equal(todos(caixa, "image").length, 1);
  assert.equal(temEstudo(caixa), false);
});

test("herói sem foto e sem gravura: o capuz, nunca o manequim", () => {
  const w = tela();
  const caixa = w.rpgCosmeticos.previa("moldura", "carvalho", { nome: "Sem Rosto", nivel: 1, retrato: null, racaId: "", corpo: "" });
  assert.equal(todos(caixa, "image").length, 0);
  assert.equal(temEstudo(caixa), false);
  assert.deepEqual(textos(caixa), ["I", "Sem Rosto"]);
});

test("sem herói (Loja, Coleção): a carta de exemplo de sempre", () => {
  const w = tela();
  const caixa = w.rpgCosmeticos.previa("moldura", "ouro_negro");
  assert.equal(temEstudo(caixa), true);
  assert.deepEqual(textos(caixa), ["III", "Seu herói"]);
});

test("gravura que não carrega: volta o capuz, não o manequim", () => {
  const w = tela();
  const caixa = w.rpgCosmeticos.previa("moldura", "estelar", { nome: "Lia", nivel: 2, retrato: null, racaId: "humano", corpo: "masculino" });
  const [img] = todos(caixa, "image");
  (img.ouvintes.error || []).forEach((fn) => fn({ type: "error" }));
  assert.equal(todos(caixa, "image").length, 0);
  assert.equal(temEstudo(caixa), false);
});
