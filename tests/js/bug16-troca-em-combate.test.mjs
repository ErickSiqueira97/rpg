// Bug 16 do playtest de 15/12 (noite): em combate, o detalhe da arma equipada diz por que não dá para trocar, em vez
// de o botão Desequipar sumir calado.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const poses = (corpo) => JSON.parse(readFileSync(new URL(`../../static/img/boneco/${corpo}/poses.json`, import.meta.url), "utf8"));

function abrirAdaga(extra) {
  const { window } = montarTela(require, ["../../static/inventario.js"]);
  globalThis.rpgArte = { urlArte: (c) => c };
  window.rpgArteIA = { versao: "t", boneco: { masculino: poses("masculino"), feminino: poses("feminino") } };
  const inv = window.rpgInventario;
  const host = document.createElement("section");
  const adaga = { id: "adaga", nome: "uma adaga", raridade: "comum", raridadeNome: "Comum" };
  inv.renderizar(host, {
    inventario: { espacos: inv.ESPACOS.map((e) => ({ slot: e.slot, nome: e.slot, item: e.slot === "arma" ? adaga : null })),
      mochila: [], grupos: [], corpo: "masculino" },
    ...extra,
  });
  host.querySelector('.inv-espaco[data-slot="arma"]').click();
  return host;
}

test("bug 16: em combate, sem Desequipar e com o motivo à vista", () => {
  const host = abrirAdaga({ acoes: { usar: () => {} }, avisoTroca: "Em combate, só Usar." });
  const botoes = host.querySelectorAll("button").map((b) => b.textContent);
  assert.ok(!botoes.includes("Desequipar"));
  assert.equal(host.querySelector(".inv-aviso-usar").textContent, "Em combate, só Usar.");
});

test("fora do combate, o Desequipar continua lá", () => {
  const host = abrirAdaga({ acoes: { desequipar: () => {} } });
  assert.ok(host.querySelectorAll("button").map((b) => b.textContent).includes("Desequipar"));
});
