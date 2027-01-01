// 435: as entradas de eventos continuam acessíveis sem inflar as pendências.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { criarDocumento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function montar(eventos, grupo = 0) {
  const document = criarDocumento();
  // O DOM mínimo não entende "#id": duelos.js busca as peças do sino por id. As outras peças da tela de duelos
  // (botões, formulários) que ele liga ao carregar viram elementos soltos: o teste só olha o sino.
  const buscar = (sel) => (sel.startsWith("#") ? document.getElementById(sel.slice(1)) || document.createElement("div")
    : document.body.querySelector(sel));
  document.querySelector = (sel) => sel === '[data-contador="grupo"]' ? { textContent: String(grupo) } : buscar(sel);
  document.querySelectorAll = (sel) => document.body.querySelectorAll(sel);
  const peca = (tag, id, pai = document.body) => { const e = document.createElement(tag); e.id = id; pai.append(e); return e; };
  const sino = peca("details", "avisos");
  peca("summary", "avisos-sino", sino);
  const selo = peca("span", "avisos-contador", sino);
  const secao = peca("section", "avisos-eventos", sino);
  const listaEventos = peca("ul", "avisos-eventos-lista", secao);
  const lista = peca("ul", "avisos-lista", sino);
  peca("p", "avisos-vazio", sino);
  const abas = peca("div", "abas");
  abas.className = "lobby-abas";
  globalThis.document = document;
  globalThis.window = { document, rpgEventosNoAr: eventos, matchMedia: () => ({ matches: true, addEventListener() {} }) };
  const arquivo = require.resolve("../../static/duelos.js");
  delete require.cache[arquivo];
  require(arquivo);
  globalThis.window.rpgRenderizarSino();
  // Entradas são as linhas com botão (li.pendencia); o nome do evento (cartão 301) é cabeçalho, não entrada.
  const entradas = listaEventos.children.filter((li) => li.className === "pendencia");
  const itens = entradas.length + lista.children.length;
  return { selo: selo.hidden ? 0 : Number(selo.textContent || 0), itens, secao, rotulo: document.getElementById("avisos-sino").getAttribute("aria-label"), agregado: abas.dataset.agregado,
    linhas: listaEventos.children.map((li) => (li.className === "pendencia" ? li.children[0].textContent : "# " + li.textContent)) };
}

const GRIMDALE = { id: "grimdale-natal", titulo: "Grimdale", chamada: "Participe do evento de Natal", missaoId: "longa-geada",
  ate: "até 06/01", missoes: [{ id: "longa-geada", titulo: "A Longa Geada" }, { id: "grupo-krampus", titulo: "Os Sinos da Noite Longa" }] };

test("evento de duas missões aparece sem pendência", () => {
  const r = montar([GRIMDALE]);
  assert.equal(r.itens, 2);
  assert.equal(r.selo, 0);
  assert.equal(r.secao.hidden, false);
  assert.equal(r.rotulo, "Avisos: 1 evento no ar, 2 missões");
});

test("eventos mantêm todas as entradas sem criar pendências", () => {
  const solo = { id: "solo", titulo: "Solo", chamada: "Venha", missaoId: "m1", missoes: [{ id: "m1", titulo: "M1" }] };
  const antigo = { id: "antigo", titulo: "Antigo", chamada: "Venha", missaoId: "m9" }; // sem a lista de missões
  for (const [eventos, esperado] of [[[], 0], [[solo], 1], [[antigo], 1], [[solo, GRIMDALE], 3]]) {
    const r = montar(eventos);
    assert.equal(r.itens, esperado, JSON.stringify(eventos.map((e) => e.id)));
    assert.equal(r.selo, 0, JSON.stringify(eventos.map((e) => e.id)));
  }
});

// Cartão 106 (M20-D4): com mais de 2 pendências o sino agrega e os ícones do menu ficam sem selo.
test("mais de 2 pendências: o sino agrega e as abas ficam sem selo", () => {
  const solo = { id: "solo", titulo: "Solo", chamada: "Venha", missaoId: "m1", missoes: [{ id: "m1", titulo: "M1" }] };
  assert.equal(montar([GRIMDALE]).agregado, "false");
  assert.equal(montar([solo, GRIMDALE]).agregado, "false");
  assert.equal(montar([GRIMDALE], 1).selo, 1);
  const r = montar([solo, GRIMDALE], 3);
  assert.equal(r.agregado, "true");
  assert.match(r.rotulo, /^Avisos: 3 por resolver/);
});

// Cartão 301: o sino dizia "1 evento no ar" e a lista mostrava "Grimdale · Participe do evento de Natal" e
// "Grimdale · Os Sinos da Noite Longa", como se fossem dois eventos. Agora o evento aparece uma vez, em cima das
// missões dele, e cada missão vai com o próprio nome.
test("cartão 301: o evento aparece uma vez, com as missões dele embaixo", () => {
  const r = montar([GRIMDALE]);
  assert.deepEqual(r.linhas, ["# Grimdale · Participe do evento de Natal · até 06/01", "A Longa Geada", "Os Sinos da Noite Longa"]);
  assert.equal(r.linhas.filter((l) => l.includes("Grimdale")).length, 1);
  assert.match(r.rotulo, /1 evento no ar, 2 missões$/);
});

test("cartão 301: dois eventos, cada um com o seu cabeçalho; evento antigo sem lista usa a chamada", () => {
  const antigo = { id: "antigo", titulo: "Antigo", chamada: "Venha", missaoId: "m9", ate: "até 01/02" };
  const r = montar([antigo, GRIMDALE]);
  assert.deepEqual(r.linhas, ["# Antigo · Venha · até 01/02", "Venha",
    "# Grimdale · Participe do evento de Natal · até 06/01", "A Longa Geada", "Os Sinos da Noite Longa"]);
  assert.match(r.rotulo, /2 eventos no ar, 3 missões$/);
});
