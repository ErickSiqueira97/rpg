// UX5-01: bloqueio único na Campanha. As campanhas em grupo não vêm com "liberada" por herói, então o
// cartão usa rpgCarrossel.acessoRank, a mesma conta de app/guilda.acesso. Herói sem rank nunca vê
// "Disponível" + "Abrir sala": vê "Bloqueada", o cadeado, "Rank E exigido" e "Ir à Prova".
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const carrossel = () => montarTela(require, ["../../static/carrossel.js"]).window.rpgCarrossel;

test("acessoRank: a mesma regra do servidor", () => {
  const { acessoRank } = carrossel();
  const novo = (rank) => ({ criadoNaGuilda: true, rank });
  assert.deepEqual(acessoRank(novo(null), "E"), { liberada: false, faltam: ["fazer a Prova da Guilda"] });
  assert.deepEqual(acessoRank(novo("E"), "E"), { liberada: true, faltam: [] });
  assert.deepEqual(acessoRank(novo("D"), "C"), { liberada: false, faltam: ["chegar ao rank C"] });
  assert.deepEqual(acessoRank(novo("S"), "A"), { liberada: true, faltam: [] });
  assert.equal(acessoRank(novo(null), null).liberada, true, "sem rank mínimo: livre");
  assert.equal(acessoRank({ rank: null }, "A").liberada, true, "herói antigo (antes da Guilda) não perde acesso");
  assert.equal(acessoRank(null, "E").liberada, true);
});

test("campanha bloqueada pela Prova: cadeado, 'Rank E exigido' e 'Ir à Prova', nunca 'Abrir sala'", () => {
  const rpg = carrossel();
  const acesso = rpg.acessoRank({ criadoNaGuilda: true, rank: null }, "E");
  let foi = false;
  const carta = rpg.carta({
    titulo: "O naufrágio do Corvo-Marinho", status: acesso.liberada ? "disponivel" : "bloqueada", rank: "E", rankMinimo: "E",
    faltam: acesso.faltam, acao: { texto: "Abrir sala", aoClicar: () => {} },
    desbloquear: { texto: "Ir à Prova", aoClicar: () => { foi = true; } }, detalhes: () => {},
  });
  assert.equal(carta.dataset.status, "bloqueada");
  assert.deepEqual(carta.querySelectorAll("span.carta-status").map((n) => n.textContent), ["Bloqueada"]);
  assert.deepEqual(carta.querySelectorAll("p.carta-trava-titulo").map((n) => n.textContent), ["Rank E exigido"]);
  assert.ok(carta.querySelector("svg.carta-cadeado") || carta.querySelector(".carta-cadeado"), "cadeado na trava");
  const botoes = carta.querySelectorAll("button").map((b) => b.textContent);
  assert.deepEqual(botoes, ["Ir à Prova", "Detalhes"]);
  carta.querySelectorAll("button")[0].click();
  assert.ok(foi);
});
