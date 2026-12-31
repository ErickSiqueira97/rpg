// Cartão 72, válvula 4 (avisos): 75% e 90% do teto, uma vez por faixa no dia, e o chip honesto além do teto.
// Regras puras do static/hud-missao.js (avisoDeTurnos) e do static/cota.js (textoTurnos).
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const hud = require("../../static/hud-missao.js");
const cota = () => montarTela(require, ["../../static/cota.js"]).window.rpgCota;
const dia = "2026-12-31";

test("abaixo de 75% não há aviso; em 45/60 sai o de 75%", () => {
  assert.equal(hud.avisoDeTurnos({ usados: 44, limite: 60 }, dia), null);
  const a = hud.avisoDeTurnos({ usados: 45, limite: 60 }, dia);
  assert.deepEqual(a.chaves, ["hudFaixaTurnos:2026-12-31:60:75"]);
  assert.equal(a.texto, "Você já usou 45 dos 60 turnos de hoje. Restam 15.");
});

test("continuar na mesma faixa devolve a mesma chave: o aviso não repete", () => {
  const visto = new Set();
  const mostrados = [];
  for (let usados = 40; usados <= 52; usados++) {
    const a = hud.avisoDeTurnos({ usados, limite: 60 }, dia);
    if (!a || visto.has(a.chaves[0])) continue;
    a.chaves.forEach((c) => visto.add(c));
    mostrados.push(usados);
  }
  assert.deepEqual(mostrados, [45]);
});

test("em 54/60 sai o de 90%, uma vez, e ele marca o de 75% junto", () => {
  const a = hud.avisoDeTurnos({ usados: 54, limite: 60 }, dia);
  assert.deepEqual(a.chaves, ["hudFaixaTurnos:2026-12-31:60:90", "hudFaixaTurnos:2026-12-31:60:75"]);
  assert.match(a.texto, /^Restam 6 dos 60 turnos de hoje\. Se acabarem, a missão aberta ainda vai até o fim\.$/);
  assert.deepEqual(hud.avisoDeTurnos({ usados: 58, limite: 60 }, dia).chaves, a.chaves);
});

test("o último turno continua com o aviso dele e marca as duas faixas", () => {
  const a = hud.avisoDeTurnos({ usados: 59, limite: 60 }, dia);
  assert.equal(a.chaves[0], hud.chaveUltimoTurno({ usados: 59, limite: 60 }, dia));
  assert.deepEqual(a.chaves.slice(1), ["hudFaixaTurnos:2026-12-31:60:90", "hudFaixaTurnos:2026-12-31:60:75"]);
  assert.match(a.texto, /^Último turno de hoje\./);
});

test("dia novo libera os avisos de novo; sem teto ou sem turno restante, nada", () => {
  assert.notEqual(hud.avisoDeTurnos({ usados: 45, limite: 60 }, "2027-01-01").chaves[0],
    hud.avisoDeTurnos({ usados: 45, limite: 60 }, dia).chaves[0]);
  assert.equal(hud.avisoDeTurnos(null, dia), null);
  assert.equal(hud.avisoDeTurnos({ usados: 50, limite: null }, dia), null);
  assert.equal(hud.avisoDeTurnos({ usados: 60, limite: 60 }, dia), null);
  assert.equal(hud.avisoDeTurnos({ usados: 61, limite: 60 }, dia), null);
});

test("chip além do teto: o número é o real (61/60) e o rótulo explica que a missão aberta vai até o fim", () => {
  const c = cota();
  const v = c.visivel({ usados: 61, limite: 60, turnosIa: null, turnosIaLimite: null });
  assert.equal(c.valorChip(v), "61/60");
  assert.equal(c.textoTurnos(v), "turnos hoje 61/60: missão nova só depois da meia-noite; a aberta vai até o fim");
  assert.equal(c.textoTurnos(c.visivel({ usados: 60, limite: 60 })), "turnos hoje 60/60: missão nova só depois da meia-noite; a aberta vai até o fim");
  assert.equal(c.textoTurnos(c.visivel({ usados: 59, limite: 60 })), "turnos hoje 59/60");
});

// Parte 5b: o custo estimado no cartão da missão (app/estimativa_turnos.py) contra o que resta hoje.
const est = { min: 8, max: 17, noites: 1, etapas: [
  { nome: "começar", min: 0, max: 0 }, { nome: "rodadas", min: 7, max: 14 }, { nome: "resolução", min: 1, max: 3 }] };

test("cartão: custo por etapa e 'cabe' quando o que resta cobre o teto da estimativa", () => {
  const c = cota();
  const base = "Custo estimado: 8 a 17 turnos (começar 0, rodadas 7 a 14, resolução 1 a 3).";
  assert.equal(c.textoCustoMissao(est, null), base);
  assert.equal(c.textoCustoMissao(est, c.visivel({ usados: 40, limite: 60 })), base + " Cabe nos 20 que restam hoje.");
  assert.match(c.textoCustoMissao(est, c.visivel({ usados: 50, limite: 60 })), /Restam 10 hoje: pode não caber, mas a missão começada vai até o fim/);
  assert.match(c.textoCustoMissao(est, c.visivel({ usados: 60, limite: 60 })), /acabaram: dá para começar depois da meia-noite\.$/);
});

test("cartão: sem estimativa não escreve nada; campanha diz 'por noite'", () => {
  const c = cota();
  assert.equal(c.textoCustoMissao(null, null), "");
  assert.equal(c.textoCustoMissao({ min: 0, max: 0 }, null), "");
  assert.match(c.textoCustoMissao(Object.assign({}, est, { noites: 2 }), null), /^Custo estimado: 8 a 17 turnos por noite \(/);
});
