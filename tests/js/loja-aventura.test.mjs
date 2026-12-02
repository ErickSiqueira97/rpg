// 1c: dentro de aventura ou duelo a Loja não mostra abas de Runas vazias. Abre em Visuais, com o
// aviso no topo e a prévia (só leitura) do que o comerciante do lugar vende.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window, document } = montarTela(require, ["../../static/inventario.js", "../../static/loja.js"]);
const loja = window.rpgLoja;

test("na cidade as abas de Runas aparecem e não há aviso", () => {
  const plano = loja.planoDaLoja({ naCidade: true, temPersonagem: true });
  assert.equal(plano.abasRunas, true);
  assert.equal(plano.aviso, "");
});

test("na aventura as abas de Runas somem e a Loja abre em Visuais", () => {
  const plano = loja.planoDaLoja({ naCidade: false, emDuelo: false, comerciante: ["Poção de Cura (50)", "Tônico Instável (50)"] });
  assert.equal(plano.abasRunas, false);
  assert.equal(plano.abaInicial, "loja-tab-mesa");
  assert.match(plano.aviso, /aventura/);
  assert.match(plano.aviso, /painel Missão/);
  assert.deepEqual(plano.comerciante, ["Poção de Cura (50)", "Tônico Instável (50)"]);
});

test("no duelo não há comerciante: só o aviso", () => {
  const plano = loja.planoDaLoja({ naCidade: false, emDuelo: true, comerciante: ["Poção de Cura (50)"] });
  assert.equal(plano.abasRunas, false);
  assert.equal(plano.comerciante, null);
  assert.match(plano.aviso, /duelo/);
});

test("o aviso mostra a prévia do comerciante e o botão leva ao painel Missão", () => {
  const host = document.createElement("div");
  host.hidden = true;
  let abriu = 0;
  const plano = loja.planoDaLoja({ naCidade: false, comerciante: ["Poção de Cura (50)", "Casa, descanso seguro (100)"] });
  loja.renderizarAviso(host, plano, () => { abriu += 1; });
  assert.equal(host.hidden, false);
  assert.match(host.textContent, /comerciante do lugar/);
  const itens = host.querySelectorAll("li").map((li) => li.textContent);
  assert.deepEqual(itens, ["Poção de Cura (50)", "Casa, descanso seguro (100)"]);
  // Prévia só de leitura: nenhum botão de compra na lista.
  assert.equal(host.querySelectorAll("li button").length, 0);
  const abrir = host.querySelector("button.loja-abrir-comerciante");
  assert.equal(abrir.textContent, "Abrir o comerciante");
  abrir.click();
  assert.equal(abriu, 1);
});

test("sem comerciante no local, o aviso diz isso e não oferece botão", () => {
  const host = document.createElement("div");
  loja.renderizarAviso(host, loja.planoDaLoja({ naCidade: false, comerciante: [] }), () => {});
  assert.match(host.textContent, /Não há comerciante neste local/);
  assert.equal(host.querySelector("button"), null);
});

test("de volta à cidade o aviso some", () => {
  const host = document.createElement("div");
  loja.renderizarAviso(host, loja.planoDaLoja({ naCidade: false, comerciante: [] }), null);
  loja.renderizarAviso(host, loja.planoDaLoja({ naCidade: true, temPersonagem: true }), null);
  assert.equal(host.hidden, true);
  assert.equal(host.childElementCount, 0);
});
