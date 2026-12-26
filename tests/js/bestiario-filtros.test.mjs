// Cartão 180: no Bestiário, o filtro "Sombras" mora no MESMO segmentado das vistas (Seção/Mundo/Rank/Tipo),
// depois de um separador. Quando ele nascia solto, como botao-contorno fora do segmentado, caía numa segunda
// linha no 360 e ficava desalinhado nas outras réguas (PR #592). Este teste trava a estrutura; o layout
// medido no Chrome fica com scripts/ux/checar-bestiario-filtros.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

const BESTIARIO = {
  encontradas: 3, total: 4, estudadas: 0, mundos: [], familias: [],
  grupos: [
    { rotulo: "Guilda do Arremate", itens: [
      { id: "lobo", nome: "Lobo Cinzento", encontrada: true, etapa: 2, mundo: "Véspera", rank: "E", tipo: "besta", sombra: true },
      { id: "urso", nome: "Urso", encontrada: true, etapa: 1, mundo: "Véspera", rank: "D", tipo: "besta", sombra: true },
      { id: "capanga", nome: "Capanga de Capuz", encontrada: true, etapa: 1, mundo: "Véspera", rank: "E", tipo: "humanoide" },
      { id: "x", encontrada: false, etapa: -1, mundo: "o Rasgo" },
    ] },
  ],
};

async function abrirBestiario() {
  const { window, document } = montarTela(require, ["../../static/bestiario.js"]);
  const raiz = document.createElement("section");
  ["perfil-bestiario", "bestiario-grupos", "bestiario-ficha"].forEach((id) => { const n = document.createElement("div"); n.id = id; raiz.append(n); });
  const conta = document.createElement("small"); conta.id = "bestiario-conta"; raiz.append(conta);
  document.body.append(raiz);
  document.querySelector = (sel) => (sel.startsWith("#") ? document.getElementById(sel.slice(1)) : document.body.querySelector(sel));
  globalThis.localStorage = { getItem: () => null, setItem() {} };
  globalThis.say = () => {};
  globalThis.api = async (caminho) => { assert.equal(caminho, "/api/bestiario"); return structuredClone(BESTIARIO); };
  await window.rpgBestiario.carregar();
  return document;
}

const fileira = (doc) => doc.querySelector(".bestiario-filtros");
const segmentado = (doc) => fileira(doc).children[0];
const sombras = (doc) => segmentado(doc).children.find((b) => b.textContent === "Sombras");
const cartasVisiveis = (doc) => doc.body.querySelectorAll("section.bestiario-grupo").filter((s) => !s.hidden)
  .flatMap((s) => s.querySelectorAll("li"));

test("a fileira de filtros é um segmentado só: as 4 vistas, o separador e o Sombras, nessa ordem", async () => {
  const doc = await abrirBestiario();
  assert.equal(fileira(doc).children.length, 1, "nada solto fora do segmentado");
  const seg = segmentado(doc);
  assert.ok(seg.classList.contains("segmentado") && seg.classList.contains("bestiario-vistas"));
  const filhos = seg.children.map((n) => (n.tagName === "BUTTON" ? n.textContent : n.className));
  assert.deepEqual(filhos, ["Seção", "Mundo", "Rank", "Tipo", "bestiario-separador", "Sombras"]);
});

test("o Sombras é botão do mesmo componente das vistas, não um botao-contorno solto", async () => {
  const doc = await abrirBestiario();
  const botao = sombras(doc);
  assert.equal(botao.parentNode, segmentado(doc));
  assert.ok(botao.classList.contains("bestiario-so-sombras"));
  assert.ok(!botao.classList.contains("botao-contorno"));
  assert.equal(botao.getAttribute("aria-pressed"), "false");
});

test("ligar o Sombras filtra a grade e o botão continua na fileira, ligado como a vista selecionada", async () => {
  const doc = await abrirBestiario();
  assert.equal(cartasVisiveis(doc).length, 4);
  sombras(doc).click();
  assert.equal(fileira(doc).children.length, 1);
  assert.equal(sombras(doc).parentNode, segmentado(doc));
  assert.equal(sombras(doc).getAttribute("aria-pressed"), "true");
  assert.deepEqual(cartasVisiveis(doc).map((li) => li.querySelector("span.bestiario-nome").textContent), ["Lobo Cinzento", "Urso"]);
  sombras(doc).click();
  assert.equal(sombras(doc).getAttribute("aria-pressed"), "false");
  assert.equal(cartasVisiveis(doc).length, 4);
});
