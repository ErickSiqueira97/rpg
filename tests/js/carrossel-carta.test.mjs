// Cartão do carrossel (rpgCarrossel.carta): bloqueado fica sob a névoa, com o rank em que libera e o que falta,
// e nunca mostra o botão de jogar; concluído mostra o selo e a recompensa ganha; selo de rank só com rank.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const carrossel = () => montarTela(require, ["../../static/carrossel.js"]).window.rpgCarrossel;
const textos = (el, sel) => el.querySelectorAll(sel).map((n) => n.textContent);

test("bloqueado: névoa, 'Liberada no rank C', o que falta sem título nem ações", () => {
  let jogou = false;
  let abriu = false;
  const carta = carrossel().carta({
    titulo: "O livro-caixa do Mercado de Sal", status: "bloqueada", rank: "C", rankMinimo: "C",
    faltam: ["chegar ao rank C", "chegar ao nível 5"],
    acao: { texto: "Jogar", aoClicar: () => { jogou = true; } }, detalhes: () => { abriu = true; }, detalhesId: "missao-detalhe",
  });
  assert.equal(carta.dataset.status, "bloqueada");
  assert.ok(carta.querySelector("span.carta-nevoa"));
  assert.deepEqual(textos(carta, "span.carta-status"), ["Sob a névoa"]);
  assert.deepEqual(textos(carta, "p.carta-trava-titulo"), ["Liberada no rank C"]);
  assert.deepEqual(textos(carta, "ul.carta-faltam li"), ["chegar ao nível 5"], "o rank está no título, não se repete");
  assert.equal(carta.querySelectorAll("button").length, 0);
  assert.equal(carta.querySelector(".carta-titulo"), null);
  assert.ok(!carta.textContent.includes("Mercado de Sal"));
  assert.ok(!abriu && !jogou);
});

test("concluído: selo 'Concluída', a recompensa ganha e sem névoa", () => {
  const carta = carrossel().carta({
    titulo: "O sinal do farol", status: "concluida", rank: "E", linha: "Você ganhou: Água do Relento + Poção de Cura",
    acao: { texto: "Jogar de novo", aoClicar() {} }, detalhes() {},
  });
  assert.deepEqual(textos(carta, "span.carta-status"), ["Concluída"]);
  assert.equal(carta.querySelector("span.carta-nevoa"), null);
  assert.equal(carta.querySelector("div.carta-trava"), null);
  assert.deepEqual(textos(carta, "p.carta-linha"), ["Você ganhou: Água do Relento + Poção de Cura"]);
  assert.deepEqual(carta.querySelectorAll("button").map((b) => b.textContent), ["Jogar de novo", "Detalhes"]);
});

test("disponível: rank em destaque, números e o botão de ação primeiro", () => {
  let jogou = false;
  const carta = carrossel().carta({
    titulo: "O sinal do farol", status: "disponivel", rank: "D", numeros: ["Nível 1", "", "Etapas 0/3"],
    acao: { texto: "Jogar", aoClicar: () => { jogou = true; } },
  });
  const selo = carta.querySelector("span.carta-rank");
  assert.equal(selo.textContent, "D");
  assert.equal(selo.getAttribute("aria-label"), "Rank D");
  assert.equal(carta.dataset.selo, undefined); // missão comum: nada de cor de evento
  assert.equal(selo.dataset.selo, undefined);
  assert.deepEqual(textos(carta, "p.carta-numeros span"), ["Nível 1", "Etapas 0/3"]);
  carta.querySelector("button.carta-acao").click();
  assert.ok(jogou);
});

test("missão de evento: o losango mostra a sigla ES e o cartão se marca como evento (cor própria); o rank de verdade fica no data-rank", () => {
  const carta = carrossel().carta({
    titulo: "A Longa Geada de Vau das Candeias", status: "disponivel", rank: "E", selo: "ES",
    acao: { texto: "Jogar", aoClicar() {} }, detalhes() {},
  });
  const selo = carta.querySelector("span.carta-rank");
  assert.equal(selo.textContent, "ES");
  assert.equal(selo.dataset.rank, "E");
  assert.equal(selo.dataset.selo, "ES");
  assert.equal(selo.getAttribute("aria-label"), "Especial: missão de evento");
  assert.equal(carta.dataset.rank, "E");
  assert.equal(carta.dataset.selo, "ES"); // o CSS troca --rank-cor por --evento-cor no cartão inteiro
});

test("sem rank no payload: nenhum selo de rank inventado", () => {
  const carta = carrossel().carta({ titulo: "x", status: "andamento" });
  assert.equal(carta.querySelector("span.carta-rank"), null);
  assert.deepEqual(textos(carta, "span.carta-status"), ["Em andamento"]);
});

test("bloqueado pela Prova: só 'Ir à Prova' (D1)", () => {
  let jogou = false;
  let foi = false;
  const carta = carrossel().carta({
    titulo: "A Colmeia de Bronze", status: "bloqueada", rank: "E", rankMinimo: "E", faltam: ["fazer a Prova da Guilda"],
    acao: { texto: "Jogar o Ato I", aoClicar: () => { jogou = true; } },
    desbloquear: { texto: "Ir à Prova", aoClicar: () => { foi = true; } }, detalhes() {}, detalhesId: "saga-detalhe",
  });
  const botoes = carta.querySelectorAll("button");
  assert.deepEqual(botoes.map((b) => b.textContent), ["Ir à Prova"]);
  assert.deepEqual(botoes.map((b) => b.className), ["carta-acao botao-selo"]); // UX5-06: as classes do sistema
  botoes[0].click();
  assert.ok(foi && !jogou);
});

test("disponível: o par é sempre 'Jogar' + 'Detalhes' com as mesmas classes (D1, regras 1 e 2)", () => {
  const carta = carrossel().carta({
    titulo: "O sinal do farol", status: "disponivel", rank: "E",
    acao: { texto: "Jogar", aoClicar() {} }, desbloquear: { texto: "Ir à Prova", aoClicar() {} }, detalhes() {},
  });
  const botoes = carta.querySelectorAll("button");
  assert.deepEqual(botoes.map((b) => b.textContent), ["Jogar", "Detalhes"]);
  assert.deepEqual(botoes.map((b) => b.className), ["carta-acao botao-selo", "carta-detalhes botao-contorno"]); // UX5-06: as classes do sistema
});

test("a chamada do evento fica sobre pintura e gravura apenas durante a janela, mesmo com selo ES", () => {
  const { window, document } = montarTela(require, ["../../static/carrossel.js"]);
  window.rpgBanner = { desenhar: (b) => document.createElement(b.imagem ? "img" : "svg") };
  for (const banner of [{ imagem: "capa.webp" }, { cena: "cidade" }]) {
    const item = { titulo: "Geada", rank: "A", selo: "ES", status: "andamento", banner };
    const carta = window.rpgCarrossel.carta({ ...item, eventoNoAr: true });
    const capa = carta.querySelector(".carta-capa");
    assert.equal(capa.children.at(-1).className, "carta-evento");
    assert.deepEqual(textos(capa, ".carta-evento"), ["Evento no ar · Todos os ranks"]);
    assert.deepEqual(textos(window.rpgCarrossel.carta(item), ".carta-evento"), []);
  }
});

// Cartão 174: o losango mostra o rank da missão e a trava o rank de entrada. Com os dois diferentes, um cartão B dizia
// "Rank C exigido" e um S dizia "Rank A exigido", como se contradissesse o losango. Agora a linha diz os dois papéis.
test("cartão 174: rank da missão e rank de entrada diferentes cabem num texto só", () => {
  const rpg = carrossel();
  const linha = (o) => textos(rpg.carta({ titulo: "x", status: "bloqueada", faltam: [], ...o }), "p.carta-trava-titulo")[0];
  assert.equal(linha({ rank: "B", rankMinimo: "C" }), "Missão B · liberada no rank C");
  assert.equal(linha({ rank: "S", rankMinimo: "A" }), "Missão S · liberada no rank A");
  assert.equal(linha({ rank: "S", rankMinimo: "A", tipo: "Saga" }), "Saga S · liberada no rank A");
  assert.equal(linha({ rank: "C", rankMinimo: "C" }), "Liberada no rank C");
  assert.equal(linha({ rankMinimo: "D" }), "Liberada no rank D", "sem rank da missão, só a entrada");
  assert.equal(linha({ rank: "B" }), "Ainda sob a névoa");
  for (const r of ["E", "D", "C", "B", "A", "S"]) assert.ok(!linha({ rank: r, rankMinimo: "C" }).includes("exigido"));
});

// Cartão 365 (auditoria R17): o herói no rank E via "Liberada no rank E" num cadeado cujo motivo era outro. O título é o
// motivo verdadeiro (o que o servidor manda em `faltam`); o rank vira título só quando ele é a trava.
test("cartão 365: o cadeado diz o motivo verdadeiro, não o rank que o herói já tem", () => {
  const rpg = carrossel();
  const ver = (o) => {
    const carta = rpg.carta({ titulo: "x", status: "bloqueada", rank: "E", rankMinimo: "E", ...o });
    return [textos(carta, "p.carta-trava-titulo")[0], textos(carta, "ul.carta-faltam li")];
  };
  assert.deepEqual(ver({ faltam: ["concluir a primeira missão"] }), ["Concluir a primeira missão", []]);
  assert.deepEqual(ver({ faltam: ["fazer a Prova da Guilda"] }), ["Fazer a Prova da Guilda", []]);
  assert.deepEqual(ver({ rank: "D", rankMinimo: "D", faltam: ["chegar ao rank D", "chegar ao nível 3"] }),
    ["Liberada no rank D", ["chegar ao nível 3"]]);
  assert.deepEqual(ver({ faltam: [] }), ["Liberada no rank E", []]);
  assert.deepEqual(rpg.motivoDaTrava("C", "C", null, ["fazer a Prova da Guilda"]), { titulo: "Fazer a Prova da Guilda", faltam: [] });
});
