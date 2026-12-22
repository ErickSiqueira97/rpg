// O topo com a foto do herói ativo (ordem do Erick, 21/12): o círculo do topo mostra a foto do herói, a
// gravura da raça ou a inicial DO HERÓI. Quem decide "há imagem de verdade?" é rpgRetrato.temImagem —
// sem imagem (só o estudo de proporção), o topo cai na inicial do herói, não no desenho neutro.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function retrato() {
  const { window } = montarTela(require, ["../../static/arte.js", "../../static/arte-ia.js", "../../static/retrato.js"]);
  return window.rpgRetrato;
}

test("a foto enviada pelo jogador é imagem de verdade", () => {
  const R = retrato();
  assert.equal(R.temImagem({ tipo: "upload", url: "/api/retratos/abc.jpg" }, { nome: "Lia", racaId: "", corpo: "" }), true);
});

test("a gravura da raça é imagem de verdade, pelo retrato salvo ou pelo contexto", () => {
  const R = retrato();
  assert.equal(R.temImagem({ tipo: "galeria", id: "raca:humano" }, { nome: "Lia", racaId: "", corpo: "masculino" }), true);
  assert.equal(R.temImagem(null, { nome: "Lia", racaId: "humano", corpo: "" }), true);
  assert.equal(R.temImagem(null, { nome: "Lia", racaId: "humano", corpo: "feminino" }), true); // a outra gravura existe
});

test("sem foto e sem gravura, não há imagem: o topo usa a inicial do herói", () => {
  const R = retrato();
  assert.equal(R.temImagem(null, { nome: "Lia", racaId: "", corpo: "" }), false);
  assert.equal(R.temImagem(null, { nome: "Lia", racaId: "raca-que-nao-existe", corpo: "" }), false);
  assert.equal(R.temImagem({ tipo: "upload", url: "" }, { nome: "Lia", racaId: "", corpo: "" }), false);
  assert.equal(R.temImagem({ tipo: "galeria", id: "neutro" }, { nome: "Lia", racaId: "", corpo: "" }), false);
});
