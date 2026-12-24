// Carrossel de sagas, missões e campanhas (static/carrossel.js): ordem E→S, cartão de abertura,
// setas, bolinhas, teclado e anúncio. O arraste e o encaixe de verdade são medidos num Chrome
// (scripts/ux/checar-carrossel.mjs), porque dependem de layout.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function carrossel() {
  const { window } = montarTela(require, ["../../static/carrossel.js"]);
  return { rpg: window.rpgCarrossel, document: window.document };
}

test("ordem: rank E→S; dentro do rank disponível, em andamento, concluída, bloqueada", () => {
  const { rpg } = carrossel();
  const itens = [
    { id: "s-disp", rank: "S", status: "disponivel" },
    { id: "e-bloq", rank: "E", status: "bloqueada" },
    { id: "c-conc", rank: "C", status: "concluida" },
    { id: "e-conc", rank: "E", status: "concluida" },
    { id: "e-and", rank: "E", status: "andamento" },
    { id: "e-disp", rank: "E", status: "disponivel" },
    { id: "d-disp", rank: "D", status: "disponivel" },
    { id: "a-bloq", rank: "A", status: "bloqueada" },
    { id: "b-disp", rank: "B", status: "disponivel" },
  ];
  assert.deepEqual(rpg.ordenar(itens).map((x) => x.id),
    ["e-disp", "e-and", "e-conc", "e-bloq", "d-disp", "c-conc", "b-disp", "a-bloq", "s-disp"]);
});

test("ordem: empate desfeito pelo nível e depois pela ordem do catálogo (estável)", () => {
  const { rpg } = carrossel();
  const itens = [
    { id: "x", rank: "E", status: "disponivel", nivel: 3, ordem: 0 },
    { id: "y", rank: "E", status: "disponivel", nivel: 1, ordem: 1 },
    { id: "z", rank: "E", status: "disponivel", nivel: 1, ordem: 2 },
  ];
  assert.deepEqual(rpg.ordenar(itens).map((x) => x.id), ["y", "z", "x"]);
  // sem rank no payload: conta como E, e a ordem do catálogo fica como está
  const semRank = [{ id: "a", status: "disponivel" }, { id: "b", status: "disponivel" }, { id: "c", status: "disponivel" }];
  assert.deepEqual(rpg.ordenar(semRank).map((x) => x.id), ["a", "b", "c"]);
});

test("abre no primeiro disponível do rank do herói, com as reservas na ordem combinada", () => {
  const { rpg } = carrossel();
  const itens = rpg.ordenar([
    { id: "e1", rank: "E", status: "concluida" },
    { id: "d1", rank: "D", status: "concluida" },
    { id: "d2", rank: "D", status: "disponivel" },
    { id: "c1", rank: "C", status: "disponivel" },
    { id: "b1", rank: "B", status: "bloqueada" },
  ]);
  assert.equal(itens[rpg.indiceInicial(itens, "C")].id, "c1");
  assert.equal(itens[rpg.indiceInicial(itens, "D")].id, "d2");
  // rank do herói sem nada disponível, ou herói sem rank: o primeiro disponível
  assert.equal(itens[rpg.indiceInicial(itens, "B")].id, "d2");
  assert.equal(itens[rpg.indiceInicial(itens, null)].id, "d2");
  // nada disponível: o primeiro em andamento; nem isso: o primeiro cartão
  assert.equal(rpg.indiceInicial([{ status: "concluida" }, { status: "andamento" }], "E"), 1);
  assert.equal(rpg.indiceInicial([{ status: "bloqueada" }, { status: "concluida" }], "E"), 0);
});

function montar(n = 3, inicio = 0) {
  const { rpg, document } = carrossel();
  const host = document.createElement("div");
  document.body.append(host);
  const mudou = [];
  const itens = Array.from({ length: n }, (_, i) => {
    const el = document.createElement("article");
    el.textContent = "cartão " + i;
    return { elemento: el, titulo: "Saga " + i };
  });
  const ctl = rpg.montar(host, { rotulo: "Sagas", itens, inicio, aoMudar: (i) => mudou.push(i) });
  const raiz = host.querySelector("section.carrossel");
  const faixas = raiz.querySelectorAll("div.carrossel-item");
  const bolinhas = raiz.querySelectorAll("button.carrossel-bolinha");
  const atual = () => faixas.findIndex((f) => "atual" in f.dataset);
  return { ctl, raiz, faixas, bolinhas, mudou, atual,
    anterior: raiz.querySelector("button.carrossel-anterior"), proxima: raiz.querySelector("button.carrossel-proxima"),
    aviso: raiz.querySelector("p[aria-live]") };
}

test("estrutura: região rotulada, cartões com 'n de total', vizinhos inertes, setas e bolinhas", () => {
  const t = montar(3, 1);
  assert.equal(t.raiz.getAttribute("aria-roledescription"), "carrossel");
  assert.equal(t.raiz.getAttribute("aria-label"), "Sagas");
  assert.equal(t.faixas.length, 3);
  assert.equal(t.faixas[0].getAttribute("aria-label"), "1 de 3: Saga 0");
  assert.equal(t.atual(), 1);
  assert.ok(t.faixas[0].hasAttribute("inert") && t.faixas[2].hasAttribute("inert"));
  assert.ok(!t.faixas[1].hasAttribute("inert"));
  assert.equal(t.bolinhas.length, 3);
  assert.equal(t.bolinhas[1].getAttribute("aria-current"), "true");
  assert.equal(t.bolinhas[0].getAttribute("aria-current"), null);
  assert.ok(!t.anterior.disabled && !t.proxima.disabled);
});

test("setas trocam de cartão e travam nas pontas", () => {
  const t = montar(3, 0);
  assert.ok(t.anterior.disabled);
  t.proxima.click();
  assert.equal(t.atual(), 1);
  t.proxima.click();
  assert.equal(t.atual(), 2);
  assert.ok(t.proxima.disabled);
  t.anterior.click();
  assert.equal(t.atual(), 1);
  assert.deepEqual(t.mudou, [1, 2, 1]);
  assert.equal(t.aviso.textContent, "Cartão 2 de 3: Saga 1");
});

test("bolinhas levam direto ao cartão", () => {
  const t = montar(4, 0);
  t.bolinhas[3].click();
  assert.equal(t.atual(), 3);
  assert.equal(t.bolinhas[3].getAttribute("aria-current"), "true");
  t.bolinhas[3].click(); // o mesmo: não chama aoMudar de novo
  assert.deepEqual(t.mudou, [3]);
});

test("teclado: setas, Home e End; dentro de campo de texto não rouba a tecla", () => {
  const t = montar(4, 1);
  const tecla = (key, alvo = t.raiz) => t.raiz.dispatch("keydown", { key, target: alvo });
  assert.ok(tecla("ArrowRight").defaultPrevented);
  assert.equal(t.atual(), 2);
  tecla("ArrowLeft");
  assert.equal(t.atual(), 1);
  tecla("End");
  assert.equal(t.atual(), 3);
  tecla("ArrowRight"); // já no fim
  assert.equal(t.atual(), 3);
  tecla("Home");
  assert.equal(t.atual(), 0);
  const campo = t.raiz.ownerDocument.createElement("input");
  t.faixas[0].append(campo);
  assert.ok(!tecla("ArrowRight", campo).defaultPrevented);
  assert.equal(t.atual(), 0);
  assert.ok(!tecla("Enter").defaultPrevented);
});

test("um cartão só: sem setas nem bolinhas (marcado como único)", () => {
  const t = montar(1, 0);
  assert.ok("unico" in t.raiz.dataset);
  assert.equal(t.atual(), 0);
});

test("início fora da faixa é corrigido", () => {
  assert.equal(montar(3, 9).atual(), 2);
  assert.equal(montar(3, -2).atual(), 0);
});

test("a faixa, a bolinha e o anúncio não entregam o título sob a névoa", () => {
  const { rpg, document } = carrossel();
  const host = document.createElement("div");
  document.body.append(host);
  const itens = ["disponivel", "bloqueada"].map((status) => ({
    titulo: "Segredo", elemento: rpg.carta({ status, titulo: "Segredo", rank: "B" }),
  }));
  rpg.montar(host, { itens });
  assert.equal(host.querySelectorAll("div.carrossel-item")[1].getAttribute("aria-label"), "2 de 2: Sob a névoa");
  assert.equal(host.querySelectorAll("button.carrossel-bolinha")[1].getAttribute("aria-label"), "Ir para o cartão 2: Sob a névoa");
  host.querySelector("button.carrossel-proxima").click();
  assert.equal(host.querySelector("p[aria-live]").textContent, "Cartão 2 de 2: Sob a névoa");
});
