// Espaços do boneco, ícones e mochila (pedido de 02/12): tipo → ícone com reserva, estados dos
// espaços, ordem do corpo, tooltip da mochila, arrastar para o espaço e ícones no corpo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const poses = (corpo) => JSON.parse(readFileSync(new URL(`../../static/img/boneco/${corpo}/poses.json`, import.meta.url), "utf8"));

function tela() {
  const { window } = montarTela(require, ["../../static/inventario.js"]);
  globalThis.rpgArte = { urlArte: (c) => c };
  window.rpgArteIA = { versao: "t", boneco: { masculino: poses("masculino"), feminino: poses("feminino") } };
  return window.rpgInventario;
}

test("tipo → ícone: cada tipo base tem o seu, e todo item cai numa reserva", () => {
  const { iconeDoItem } = tela().pecas;
  const casos = [
    [{ id: "rapieira", slot: "arma" }, "rapieira"],
    [{ id: "adaga", slot: "arma" }, "adaga"],
    [{ id: "maca", slot: "arma" }, "maca"],
    [{ id: "machado_grande", slot: "arma" }, "machado"],
    [{ id: "bordao", slot: "arma" }, "bordao"],
    [{ id: "arco_curto", slot: "distancia" }, "arco"],
    [{ id: "besta_leve", slot: "distancia" }, "besta"],
    [{ id: "anel_giz", slot: "acessorio" }, "anel"],
    [{ id: "x", slot: "escudo" }, "escudo"],
    [{ id: "x", slot: "armadura" }, "armadura"],
    [{ id: "x", slot: "cabeca" }, "elmo"],
    [{ id: "x", slot: "maos" }, "luvas"],
    [{ id: "x", slot: "pes" }, "botas"],
    [{ id: "x", slot: "manto" }, "manto"],
    [{ id: "x", categoria: "consumivel" }, "pocao"],
    [{ id: "x", categoria: "livro" }, "pergaminho"],
    [{ id: "x", slot: "arma" }, "espada"],
    // sem nada conhecido: reserva da categoria, e por fim a bolsa
    [{ id: "pedra", categoria: "servico" }, "casa"],
    [{ id: "pedra" }, "bolsa"],
    [null, "bolsa"],
  ];
  for (const [item, esperado] of casos) assert.equal(iconeDoItem(item), esperado, JSON.stringify(item));
});

function renderizar(inv, espacos, extra = {}) {
  const host = document.createElement("section");
  const equipados = [];
  inv.renderizar(host, {
    inventario: {
      espacos: inv.ESPACOS.map((e) => ({ slot: e.slot, nome: e.slot, item: espacos[e.slot] || null })),
      mochila: extra.mochila || [], grupos: [{ id: "armas", nome: "Armas" }], corpo: "masculino",
    },
    bloqueado: extra.bloqueado || false,
    acoes: { equipar: (nome) => equipados.push(nome) },
  });
  return { host, equipados };
}

test("espaços na ordem do corpo: cabeça até pés, depois acessório e armas (ordem do Tab)", () => {
  const inv = tela();
  const { host } = renderizar(inv, {});
  assert.deepEqual(host.querySelectorAll(".inv-espaco").map((b) => b.dataset.slot),
    ["cabeca", "manto", "armadura", "maos", "pes", "acessorio", "arma", "escudo", "distancia"]);
});

test("estado de cada espaço: vazio, ocupado com nome curto, bloqueado com motivo", () => {
  const inv = tela();
  const elmo = { id: "elmo_vigia", nome: "o elmo do vigia", raridade: "raro", raridadeNome: "Raro" };
  const { host } = renderizar(inv, { cabeca: elmo });
  const cabeca = host.querySelector('.inv-espaco[data-slot="cabeca"]');
  assert.equal(cabeca.dataset.estado, "ocupado");
  assert.equal(cabeca.dataset.raridade, "raro");
  assert.equal(cabeca.querySelector(".inv-espaco-rotulo").textContent, "Elmo do vigia");
  assert.ok(cabeca.querySelector(".inv-espaco-rotulo").classList.contains("inv-espaco-item"));
  assert.equal(cabeca.title, "Elmo do vigia (Raro)");
  assert.equal(cabeca.getAttribute("aria-label"), "cabeca: Elmo do vigia, Raro");
  const pes = host.querySelector('.inv-espaco[data-slot="pes"]');
  assert.equal(pes.dataset.estado, "vazio");
  assert.equal(pes.querySelector(".inv-espaco-rotulo").textContent, "Pés");
  assert.equal(pes.getAttribute("aria-label"), "pes: vazio");

  const bloq = renderizar(inv, { cabeca: elmo }, { bloqueado: true }).host.querySelector('.inv-espaco[data-slot="cabeca"]');
  assert.equal(bloq.dataset.estado, "bloqueado");
  assert.equal(bloq.getAttribute("aria-disabled"), "true");
  assert.match(bloq.title, /troque o equipamento na cidade/);
  assert.match(bloq.getAttribute("aria-label"), /troque o equipamento na cidade/);
});

test("mãos, acessório e distância aparecem como ícone no corpo; porte marcado para o futuro", () => {
  const inv = tela();
  const { host } = renderizar(inv, { maos: { nome: "as luvas" , slot: "maos" }, acessorio: { nome: "o anel", id: "anel_giz" } });
  const caixa = host.querySelector(".inv-boneco");
  assert.deepEqual(caixa.querySelectorAll(".inv-boneco-icone").map((m) => m.dataset.espaco), ["maos", "acessorio"]);
  assert.equal(caixa.dataset.porte, "medio");
  for (const corpo of ["masculino", "feminino"]) {
    const a = poses(corpo).ancoras;
    assert.deepEqual(Object.keys(a).sort(), inv.ESPACOS.map((e) => e.slot).sort());
  }
});

const RAPIEIRA = {
  nome: "uma rapieira", chaveTela: "rapieira", raridade: "comum", raridadeNome: "Comum", grupo: "armas",
  equipar: { slot: "arma", slotNome: "Arma", permitido: true, comparacao: { atual: { nome: "uma adaga" }, linhas: [{ rotulo: "Dano", antes: "1d4", depois: "1d8", delta: 2 }] } },
};

test("tooltip da mochila: nome, raridade, tipo e a troca com seta e palavra", () => {
  const inv = tela();
  const { host } = renderizar(inv, {}, { mochila: [RAPIEIRA] });
  const celula = host.querySelector(".inv-celula");
  const dica = host.querySelector(".inv-dica-item");
  assert.equal(celula.getAttribute("aria-describedby"), dica.id);
  assert.equal(dica.getAttribute("role"), "tooltip");
  assert.match(dica.textContent, /Rapieira/);
  assert.match(dica.textContent, /Comum · Armas/);
  assert.match(dica.textContent, /Contra Adaga:/);
  assert.match(dica.textContent, /Dano: 1d4 → 1d8 ↑ melhora/);
  // espaços livres da mochila têm o ícone fantasma
  assert.ok(host.querySelector(".inv-livre .inv-fantasma"));
});

test("arrastar da mochila: só o espaço compatível aceita, e soltar usa a mesma ação de equipar", () => {
  const inv = tela();
  const { host, equipados } = renderizar(inv, {}, { mochila: [RAPIEIRA] });
  const celula = host.querySelector(".inv-celula");
  assert.equal(celula.draggable, true);
  celula.dispatch("dragstart", { dataTransfer: { setData() {} } });
  const arma = host.querySelector('.inv-espaco[data-slot="arma"]');
  const escudo = host.querySelector('.inv-espaco[data-slot="escudo"]');
  assert.equal(arma.dataset.compativel, "true");
  assert.equal(escudo.dataset.compativel, undefined);
  assert.equal(escudo.dispatch("dragover").defaultPrevented, false);
  assert.equal(arma.dispatch("dragover").defaultPrevented, true);
  escudo.dispatch("drop");
  assert.deepEqual(equipados, []);
  arma.dispatch("drop");
  assert.deepEqual(equipados, ["uma rapieira"]);
});

test("sem arrastar quando a classe não usa ou a tela está bloqueada", () => {
  const inv = tela();
  const naoUsa = { ...RAPIEIRA, equipar: { ...RAPIEIRA.equipar, permitido: false } };
  assert.notEqual(renderizar(inv, {}, { mochila: [naoUsa] }).host.querySelector(".inv-celula").draggable, true);
  assert.notEqual(renderizar(inv, {}, { mochila: [RAPIEIRA], bloqueado: true }).host.querySelector(".inv-celula").draggable, true);
});

test("276: Esc volta do detalhe ao item antes de fechar a folha", () => {
  const { host } = renderizar(tela(), {}, { mochila: [RAPIEIRA] });
  host.querySelector(".inv-celula").click();
  assert.equal(document.activeElement?.classList.contains("fechar-detalhe"), true);
  assert.equal(document.activeElement.dispatch("keydown", { key: "Escape" }).defaultPrevented, true);
  assert.equal(host.querySelector(".fechar-detalhe"), null);
  assert.equal(document.activeElement === host.querySelector(".inv-celula"), true);
  assert.equal(document.activeElement.dispatch("keydown", { key: "Escape" }).defaultPrevented, false);
});
