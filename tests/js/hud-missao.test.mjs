// HUD enxuto da missão (Missão 13 do Astra; docs/fases/fase-hud-missao.md): as regras puras do static/hud-missao.js.
// O desenho na tela (alturas, cores, menu, faixas) é provado pelo checador scripts/ux/checar-hud-missao.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const hud = require("../../static/hud-missao.js");

test("HUD-11: XP grande abreviado em pt-BR; abaixo de 10 mil, o número inteiro", () => {
  assert.equal(hud.abreviar(12500), "12,5 mil");
  assert.equal(hud.abreviar(20000), "20 mil");
  assert.equal(hud.abreviar(9999), "9.999");
  assert.equal(hud.abreviar(300), "300");
  assert.equal(hud.abreviar(1250000), "1,3 mi");
  assert.equal(hud.numeroBr(12500), "12.500");
});

test("HUD-09: crítico em 25% ou menos da vida máxima (e no herói caído)", () => {
  assert.equal(hud.pvCritico(5, 20), true);
  assert.equal(hud.pvCritico(6, 20), false);
  assert.equal(hud.pvCritico(0, 9), true);
  assert.equal(hud.pvCritico(2, 9), true);
  assert.equal(hud.pvCritico(3, 9), false);
});

test("HUD-20: o aviso do último turno só existe com exatamente 1 restante, e a chave é por dia", () => {
  assert.equal(hud.chaveUltimoTurno({ usados: 39, limite: 40 }, "2026-12-23"), "hudUltimoTurno:2026-12-23:40");
  assert.equal(hud.chaveUltimoTurno({ usados: 38, limite: 40 }, "2026-12-23"), "");
  assert.equal(hud.chaveUltimoTurno({ usados: 40, limite: 40 }, "2026-12-23"), "");
  assert.equal(hud.chaveUltimoTurno(null, "2026-12-23"), "");
  assert.notEqual(hud.chaveUltimoTurno({ usados: 39, limite: 40 }, "2026-12-24"), hud.chaveUltimoTurno({ usados: 39, limite: 40 }, "2026-12-23"));
});

test("HUD-14: a faixa de combate mostra quem age agora e os 2 seguintes, dando a volta na rodada", () => {
  const ordem = [{ nome: "Você", voce: true }, { nome: "Lobo" }, { nome: "Corvo" }, { nome: "Rato" }];
  assert.deepEqual(hud.janelaIniciativa(ordem, 2).map((x) => [x.nome, x.agora]), [["Corvo", true], ["Rato", false], ["Você", false]]);
  assert.equal(hud.janelaIniciativa(ordem.slice(0, 2), 0).length, 2);
  assert.deepEqual(hud.janelaIniciativa([], 0), []);
});

test("HUD-16: o NPC da faixa de diálogo é o presente que a última ação cita pelo nome (sem acento nem caixa)", () => {
  const npcs = [{ nome: "Maíra", papel: "faroleira", presente: true }, { nome: "Guardião do Farol", presente: false }, { nome: "Rato", criatura: true }];
  assert.equal(hud.npcEmConversa(npcs, "Pergunto à maira sobre a caixa").nome, "Maíra");
  assert.equal(hud.npcEmConversa(npcs, "Falo com o Guardião do Farol"), null);  // fora da cena
  assert.equal(hud.npcEmConversa(npcs, "Chuto o rato"), null);  // criatura não conversa
  assert.equal(hud.npcEmConversa(npcs, "Observo o porto"), null);
  assert.equal(hud.npcEmConversa(npcs, ""), null);
});
