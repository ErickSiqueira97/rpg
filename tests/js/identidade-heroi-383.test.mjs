// Cartão 383 (Auditoria 108 · Identidade do herói): fora da Ficha, o herói aparece com a gravura da raça no corpo
// escolhido; sem foto nem gravura, o capuz da vitrine (nunca o estudo de proporção, a não ser que o jogador o tenha
// escolhido na galeria). Na Torre, o recorde é do herói: o leitor de tela ouve o nome dele.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const SCRIPTS = ["../../static/arte.js", "../../static/arte-ia.js", "../../static/retrato.js"];
const href = (no) => (no.querySelector("image") ? no.querySelector("image").getAttribute("href") : "");
// O capuz é o vulto de duas manchas chapadas; o estudo tem as linhas-guia em traço (círculo de proporção).
const ehCapuz = (no) => !no.querySelector("image") && !no.querySelector("circle") && no.querySelectorAll("path").length >= 2;
const ehEstudo = (no) => !no.querySelector("image") && Boolean(no.querySelector("circle"));

test("avatar com semEstudo: sem gravura nem foto, o capuz; o Estudo escolhido na galeria continua o estudo", () => {
  const { window } = montarTela(require, SCRIPTS);
  const R = window.rpgRetrato;
  assert.ok(ehEstudo(R.avatar({ nome: "Sem raça" })), "o padrão do topo e dos Amigos não muda");
  assert.ok(ehCapuz(R.avatar({ nome: "Sem raça", semEstudo: true })));
  assert.ok(ehEstudo(R.avatar({ nome: "Estudo", retrato: { tipo: "galeria", id: "neutro" }, semEstudo: true })));
  assert.match(href(R.avatar({ nome: "Lia", racaId: "humano", corpo: "feminino", semEstudo: true })), /humano-feminino-192/);
});

test("a carta da vitrine respeita o Estudo escolhido na galeria", () => {
  const { window } = montarTela(require, SCRIPTS);
  const R = window.rpgRetrato;
  assert.ok(ehEstudo(R.cartaDoHeroi({ tipo: "galeria", id: "neutro" }, { nome: "Odete" })));
  assert.ok(ehCapuz(R.cartaDoHeroi(null, { nome: "Odete" })));
});

test("Torre: o rótulo da linha e do pódio diz o herói antes da conta; nas outras listas, a conta", async () => {
  const { rotuloDaLinha } = await import("../../static/rankings.js");
  assert.equal(rotuloDaLinha("torre", { posicao: 1, usuario: "bia", heroi: "Ciro", valor: 7 }), "1º, Ciro (bia), 7º andar. Ver perfil");
  assert.equal(rotuloDaLinha("torre", { posicao: 2, usuario: "bia", heroi: "", valor: 5 }), "2º, bia, 5º andar. Ver perfil");
  assert.equal(rotuloDaLinha("nivel", { posicao: 3, usuario: "bia", heroi: "Ciro", valor: 12 }), "3º, bia, Nível 12. Ver perfil");
});

test("os avatares dos Rankings pedem o capuz e o perfil mostra o herói principal com raça e corpo", () => {
  const rankings = readFileSync(new URL("../../static/rankings.js", import.meta.url), "utf8");
  assert.match(rankings, /rpgRetrato\.avatar\(\{ \.\.\.heroi, semEstudo: true \}\)/);
  const perfis = readFileSync(new URL("../../static/perfis.js", import.meta.url), "utf8");
  const funcao = (nome) => perfis.match(new RegExp("function " + nome + "\\([^]*?\\n  }"))[0];
  const principal = new Function(funcao("heroiPrincipal") + "\nreturn heroiPrincipal;")();
  assert.equal(principal([{ nome: "Alt", nivel: 1 }, { nome: "Lia", nivel: 6 }, { nome: "Novo", nivel: 2 }]).nome, "Lia");
  assert.equal(principal([{ nome: "Velho", nivel: 3 }, { nome: "Novo", nivel: 3 }]).nome, "Novo", "empate: o mais novo, como em app/amigos.py");
  assert.equal(principal([]), null);
  const identidade = new Function(funcao("identidade") + "\nreturn identidade;")();
  assert.deepEqual(identidade({ nome: "Lia", racaId: "humano", corpo: "feminino", classeId: "x" }),
    { nome: "Lia", racaId: "humano", corpo: "feminino", classeId: "x", semEstudo: true });
});
