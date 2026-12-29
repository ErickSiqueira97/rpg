// Cartão 282: a revelação do fim itemiza o XP com as parcelas que o servidor gravou na conclusão (missão, Chamado do
// Poço) e mostra à parte o que o guardião já deu na luta. Lista plana (regra 10), o texto é o do servidor.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const fonte = await readFile(new URL("../../static/recompensa.js", import.meta.url), "utf8");

function revelar(recompensa) {
  const document = criarDocumento();
  document.head = new Elemento(document, "head");
  document.querySelector = (sel) => document.body.querySelector(sel);
  const host = document.createElement("section");
  document.body.append(host);
  const window = { matchMedia: () => ({ matches: true }) };
  vm.runInNewContext(fonte, { window, document, matchMedia: window.matchMedia, Promise, setTimeout: () => 0 });
  window.rpgRecompensa.revelar(host, recompensa);
  return host;
}

const BASE = { runas: { ganho: 50, saldo: 50 }, diamantes: null, itens: [], nivel: null, eco: [], convite: null };

test("XP itemizado: cada parcela do servidor numa linha, e o guardião da luta à parte", () => {
  const host = revelar({ ...BASE, xp: { ganho: 55, antes: 43, total: 98, motivo: null,
    parcelas: [{ rotulo: "Missão de rank E", xp: 45 }, { rotulo: "Chamado do Poço", xp: 10 }],
    naLuta: { rotulo: "Guardião vencido", xp: 25 } } });
  assert.equal(host.querySelector("strong.rec-valor").textContent, "+55");
  const lista = host.querySelector("ul.rec-parcelas");
  assert.ok(lista, "a lista das parcelas aparece");
  assert.deepEqual(lista.querySelectorAll("li").map((li) => li.textContent),
    ["Missão de rank E +45", "Chamado do Poço +10", "Guardião vencido +25, já somado na luta"]);
  assert.equal(lista.querySelectorAll("li.rec-parcela-luta").length, 1);
});

test("uma parcela só e nada na luta: o número de cima basta, sem lista repetida", () => {
  const host = revelar({ ...BASE, xp: { ganho: 45, antes: 0, total: 45, motivo: null,
    parcelas: [{ rotulo: "Missão de rank E", xp: 45 }], naLuta: null } });
  assert.equal(host.querySelector("ul.rec-parcelas"), null);
});

test("recompensa gravada antes das parcelas: a revelação segue igual, sem lista", () => {
  const host = revelar({ ...BASE, xp: { ganho: 45, antes: 0, total: 45, motivo: null } });
  assert.equal(host.querySelector("strong.rec-valor").textContent, "+45");
  assert.equal(host.querySelector("ul.rec-parcelas"), null);
});
