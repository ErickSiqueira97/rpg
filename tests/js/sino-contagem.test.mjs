// Cartão 168 (auditoria 141-A10): o selo do sino conta o que o painel mostra. Com o Grimdale no ar (uma missão
// solo e a mesa do Krampus), o painel tem 2 entradas e o selo dizia 1: somava eventos, não entradas.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { criarDocumento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function montar(eventos) {
  const document = criarDocumento();
  // O DOM mínimo não entende "#id": duelos.js busca as peças do sino por id. As outras peças da tela de duelos
  // (botões, formulários) que ele liga ao carregar viram elementos soltos: o teste só olha o sino.
  const buscar = (sel) => (sel.startsWith("#") ? document.getElementById(sel.slice(1)) || document.createElement("div")
    : document.body.querySelector(sel));
  document.querySelector = buscar;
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
  const itens = listaEventos.children.length + lista.children.length;
  return { selo: selo.hidden ? 0 : Number(selo.textContent || 0), itens, secao, rotulo: document.getElementById("avisos-sino").getAttribute("aria-label"), agregado: abas.dataset.agregado };
}

const GRIMDALE = { id: "grimdale-natal", titulo: "Grimdale", chamada: "Participe do evento de Natal", missaoId: "longa-geada",
  ate: "até 06/01", missoes: [{ id: "longa-geada", titulo: "A Longa Geada" }, { id: "grupo-krampus", titulo: "Os Sinos da Noite Longa" }] };

test("selo = número de entradas no painel, com evento de duas missões", () => {
  const r = montar([GRIMDALE]);
  assert.equal(r.itens, 2);
  assert.equal(r.selo, r.itens);
  assert.equal(r.secao.hidden, false);
  assert.match(r.rotulo, /^Avisos: 2 /);
});

test("selo = número de entradas com 0, 1 e 2 eventos", () => {
  const solo = { id: "solo", titulo: "Solo", chamada: "Venha", missaoId: "m1", missoes: [{ id: "m1", titulo: "M1" }] };
  const antigo = { id: "antigo", titulo: "Antigo", chamada: "Venha", missaoId: "m9" }; // sem a lista de missões
  for (const [eventos, esperado] of [[[], 0], [[solo], 1], [[antigo], 1], [[solo, GRIMDALE], 3]]) {
    const r = montar(eventos);
    assert.equal(r.itens, esperado, JSON.stringify(eventos.map((e) => e.id)));
    assert.equal(r.selo, r.itens, JSON.stringify(eventos.map((e) => e.id)));
  }
});

// Cartão 106 (M20-D4): com mais de 2 pendências o sino agrega e os ícones do menu ficam sem selo.
test("mais de 2 pendências: o sino agrega e as abas ficam sem selo", () => {
  const solo = { id: "solo", titulo: "Solo", chamada: "Venha", missaoId: "m1", missoes: [{ id: "m1", titulo: "M1" }] };
  assert.equal(montar([GRIMDALE]).agregado, "false");
  const r = montar([solo, GRIMDALE]);
  assert.equal(r.agregado, "true");
  assert.match(r.rotulo, /^Avisos: 3 por resolver/);
});
