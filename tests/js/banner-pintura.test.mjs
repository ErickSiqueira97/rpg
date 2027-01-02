// A capa do cartão (static/banner.js): pintura em <img>, com a versão na URL, sem passar pela gravura antiga (Erick, 20/12).
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const tela = () => montarTela(require, ["../../static/banner.js", "../../static/carrossel.js"]).window;
const pintada = { cena: "torre", motivos: ["farol"], paleta: "vespera", semente: 7, imagem: "/static/art/banners/farol.webp", versao: "abc1234567" };
const dispara = (no, tipo) => (no.ouvintes[tipo] || []).forEach((f) => f({ target: no }));

test("com pintura, a capa nasce só com a imagem leve e versionada: nenhuma gravura de espera", () => {
  const capa = tela().rpgCarrossel.carta({ titulo: "O sinal do farol", status: "andamento", rank: "E", banner: pintada }).querySelector(".carta-capa");
  const arte = capa.children[0];
  assert.equal(arte.tagName, "IMG");
  assert.equal(arte.src, "/static/art/banners/farol-768.webp?v=abc1234567");
  assert.ok(!capa.children.some((n) => n.tagName === "SVG"));
});

test("a leve falhou: tenta a original; as duas falharam: aí sim entra a gravura", () => {
  const capa = tela().rpgCarrossel.carta({ titulo: "O sinal do farol", status: "andamento", rank: "E", banner: pintada }).querySelector(".carta-capa");
  const arte = capa.children[0];
  dispara(arte, "error");
  assert.equal(arte.src, "/static/art/banners/farol.webp?v=abc1234567");
  assert.equal(capa.children[0], arte);
  dispara(arte, "error");
  assert.equal(capa.children[0].tagName, "SVG");
});

test("sem pintura, ou sob a névoa, continua a gravura", () => {
  const { rpgBanner } = tela();
  assert.equal(rpgBanner.desenhar({ ...pintada, imagem: undefined }, {}).tagName, "SVG");
  assert.equal(rpgBanner.desenhar({ ...pintada, fechado: true }, {}).tagName, "SVG");
});

test("Abandonar só aparece quando pedido, depois do par, e chama a ação", () => {
  let saiu = 0;
  const carta = (abandonar) => tela().rpgCarrossel.carta({ titulo: "X", status: "andamento", acao: { texto: "Continuar", aoClicar() {} }, detalhes() {}, abandonar });
  assert.deepEqual(carta(null).querySelectorAll("button").map((b) => b.textContent), ["Continuar", "Detalhes"]);
  const botoes = carta(() => { saiu += 1; }).querySelectorAll("button");
  assert.deepEqual(botoes.map((b) => b.textContent), ["Continuar", "Detalhes", "Abandonar"]);
  botoes[2].click();
  assert.equal(saiu, 1);
});

test("456: Longa Geada aberta antes da conclusão mostra a vila nevada sem a pintura", () => {
  const arte = tela().rpgBanner.desenhar({ previaGeada: true, semente: 2 }, { titulo: "Longa Geada" });
  assert.equal(arte.querySelectorAll("g").length, 10);
  assert.equal(arte.querySelectorAll("img").length, 0);
});
