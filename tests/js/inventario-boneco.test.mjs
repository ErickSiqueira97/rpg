// Boneco de pé (docs/arte/boneco-albion.md): camadas pelo poses.json, visual pelo conjunto de
// armadura, ordem de camadas fixa e volta ao vitruviano em SVG quando falta a arte.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const poses = (corpo) => JSON.parse(readFileSync(new URL(`../../static/img/boneco/${corpo}/poses.json`, import.meta.url), "utf8"));
const ORDEM = ["manto", "base", "perneiras", "bota-esq", "bota-dir", "espada", "peitoral", "elmo", "escudo"];

function tela(comArte = true) {
  const { window } = montarTela(require, ["../../static/inventario.js"]);
  globalThis.rpgArte = { urlArte: (c) => c, adiarImg: (img, src) => { img.src = src; } };
  window.rpgArteIA = comArte ? { versao: "t", boneco: { masculino: poses("masculino"), feminino: poses("feminino") } } : { versao: "t" };
  return window.rpgInventario;
}

const PESADO = {
  armadura: { nome: "uma armadura de placas", tipoArmadura: "pesada" },
  cabeca: { nome: "o elmo do bastião" },
  manto: { nome: "o manto do vigia" },
  pes: { nome: "as botas do vigia" },
  arma: { nome: "uma rapieira" },
  escudo: { nome: "o escudo do bastião" },
  maos: { nome: "as manoplas" },
};
// Só as camadas do corpo: a gravura de um item no ponto do corpo (.inv-boneco-icone) também é <img>.
const camadas = (caixa) => caixa.querySelectorAll("img").filter((i) => i.className === "inv-boneco-camada").map((i) => i.dataset.camada);

test("sem equipamento mostra só o corpo base, com texto alternativo", () => {
  const inv = tela();
  const vitrine = inv.bonecoDePe({}, {}, null, "masculino", [], null);
  const caixa = vitrine.querySelector(".inv-boneco");
  assert.deepEqual(camadas(caixa), ["base"]);
  assert.equal(caixa.dataset.visual, "sem_armadura");
  assert.equal(caixa.getAttribute("aria-label"), "Seu herói, de pé, de roupa simples");
  const base = caixa.querySelector("img");
  assert.equal(base.src, "/static/img/boneco/masculino/base.webp");
  assert.equal(base.decoding, "async");
  assert.ok(base.width > 0 && base.height > 0);
  assert.equal(base.alt, "Seu herói, de pé, de roupa simples");
});

test("armadura pesada esconde a base e as peças seguem a ordem de camadas", () => {
  const inv = tela();
  for (const corpo of ["masculino", "feminino"]) {
    const caixa = inv.bonecoDePe(PESADO, {}, null, corpo, [], null).querySelector(".inv-boneco");
    assert.deepEqual(camadas(caixa), ORDEM.filter((c) => c !== "base"));
    assert.equal(caixa.dataset.corpo, corpo);
    assert.equal(caixa.getAttribute("aria-label"), "Seu herói, de pé, vestindo armadura pesada, elmo, manto, botas, arma e escudo");
    // mãos, acessório e distância ficam só no espaço
    assert.ok(!caixa.querySelectorAll("img").some((i) => ["maos", "acessorio", "distancia"].includes(i.dataset.espaco)));
  }
});

test("só elmo e escudo: frase do pedido e nada de peça sem item", () => {
  const inv = tela();
  const vestido = { armadura: PESADO.armadura, cabeca: PESADO.cabeca, escudo: PESADO.escudo };
  const caixa = inv.bonecoDePe(vestido, {}, null, "masculino", [], null).querySelector(".inv-boneco");
  assert.deepEqual(camadas(caixa), ["perneiras", "peitoral", "elmo", "escudo"]);
  assert.equal(caixa.getAttribute("aria-label"), "Seu herói, de pé, vestindo armadura pesada, elmo e escudo");
});

test("leve e média usam a pesada com tom (TODO arte); visual vem do conjunto, não do item", () => {
  const inv = tela();
  for (const tipo of ["leve", "media"]) {
    const caixa = inv.bonecoDePe({ armadura: { nome: "x", tipoArmadura: tipo } }, {}, null, "feminino", [], null).querySelector(".inv-boneco");
    assert.equal(caixa.dataset.visual, tipo);
    assert.equal(caixa.dataset.tom, tipo);
    assert.deepEqual(camadas(caixa), ["perneiras", "peitoral"]);
  }
});

test("posições vêm do poses.json, em porcentagem da prancha", () => {
  const inv = tela();
  const p = poses("masculino");
  const base = inv.bonecoDePe({}, {}, null, "masculino", [], null).querySelector("img");
  assert.equal(base.style.left, (100 * p.camadas.base.x / p.largura).toFixed(3) + "%");
  assert.equal(base.style.height, (100 * p.camadas.base.h / p.altura).toFixed(3) + "%");
});

test("sem a arte no mapa, renderizar usa o vitruviano em SVG", () => {
  const inv = tela(false);
  assert.equal(inv.bonecoDePe({}, {}, null, "masculino", [], null), null);
  const host = document.createElement("section");
  inv.renderizar(host, { inventario: { espacos: [], mochila: [], corpo: "masculino" } });
  assert.ok(host.querySelector(".inv-figura"));
  assert.equal(host.querySelector(".inv-boneco"), null);
  assert.equal(host.querySelector(".inv-palco").dataset.boneco, "vitruviano");
});

test("com a arte, renderizar usa o boneco de pé; se o corpo falhar ao carregar, volta ao SVG", () => {
  const inv = tela();
  const host = document.createElement("section");
  inv.renderizar(host, { inventario: { espacos: [], mochila: [], corpo: "feminino" } });
  assert.equal(host.querySelector(".inv-palco").dataset.boneco, "pe");
  assert.equal(host.querySelector(".inv-boneco").dataset.corpo, "feminino");
  host.querySelector(".inv-boneco img").dispatch("error");
  assert.equal(host.querySelector(".inv-boneco"), null);
  assert.ok(host.querySelector(".inv-figura"));
});

test("trocar o corpo redesenha com o mesmo equipamento", () => {
  const inv = tela();
  const host = document.createElement("section");
  inv.renderizar(host, { inventario: { espacos: [], mochila: [], corpo: "masculino" } });
  inv.trocarCorpo(host, "feminino");
  assert.equal(host.querySelector(".inv-boneco").dataset.corpo, "feminino");
});

// Cartão 192: a peça desenhada vale só para o item que ela representa. A Azagaia (haste) virava a espada
// genérica; o capuz virava elmo. O item que não tem peça própria aparece pela gravura dele, no ponto do corpo.
const icones = (caixa) => caixa.querySelectorAll(".inv-boneco-icone").map((s) => s.dataset.espaco);

test("arma que não é espada não vira a espada genérica: a gravura dela fica na mão", () => {
  const inv = tela();
  for (const corpo of ["masculino", "feminino"]) {
    const azagaia = { arma: { id: "azagaia", nome: "uma azagaia", slot: "arma", genero: "hastes", arte: "armas/bordao" } };
    const caixa = inv.bonecoDePe(azagaia, {}, null, corpo, [], null).querySelector(".inv-boneco");
    assert.deepEqual(camadas(caixa), ["base"]);
    assert.deepEqual(icones(caixa), ["arma"]);
    assert.equal(caixa.getAttribute("aria-label"), "Seu herói, de pé, de roupa simples, com arma");
  }
});

test("espada continua com a peça desenhada, sem ícone por cima", () => {
  const inv = tela();
  const espada = { arma: { id: "espada_curta", nome: "uma espada curta", slot: "arma", genero: "espadas" } };
  const caixa = inv.bonecoDePe(espada, {}, null, "masculino", [], null).querySelector(".inv-boneco");
  assert.deepEqual(camadas(caixa), ["base", "espada"]);
  assert.deepEqual(icones(caixa), []);
});

test("capuz e chapéu não viram elmo; o elmo fechado segue com a peça", () => {
  const inv = tela();
  const capuz = { cabeca: { id: "capuz", nome: "um capuz", slot: "cabeca", genero: "cabeca", forma: "capuz" } };
  let caixa = inv.bonecoDePe(capuz, {}, null, "masculino", [], null).querySelector(".inv-boneco");
  assert.deepEqual(camadas(caixa), ["base"]);
  assert.deepEqual(icones(caixa), ["cabeca"]);
  const elmo = { cabeca: { id: "elmo", nome: "o elmo do bastião", slot: "cabeca", genero: "cabeca", forma: "elmo_fechado" } };
  caixa = inv.bonecoDePe(elmo, {}, null, "masculino", [], null).querySelector(".inv-boneco");
  assert.deepEqual(camadas(caixa), ["base", "elmo"]);
  assert.deepEqual(icones(caixa), []);
});

test("a prévia de uma haste também aparece pela gravura, marcada como prévia", () => {
  const inv = tela();
  const previa = { slot: "arma", id: "lanca", nome: "uma lança", genero: "hastes" };
  const caixa = inv.bonecoDePe({}, {}, previa, "masculino", [], null).querySelector(".inv-boneco");
  const marca = caixa.querySelector(".inv-boneco-icone");
  assert.equal(marca.dataset.espaco, "arma");
  assert.ok(marca.classList.contains("inv-previa"));
});
