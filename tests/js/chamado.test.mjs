// Chamado do Poço: a linha do HUD, o chip "Restauração do Poço" e o card da aba Técnicas.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const chamado = require("../../static/chamado.js");

test("faixa do HUD: 1/3 e a carga pronta", () => {
  assert.equal(chamado.faixaHud({ chamado: { feitos: 1, total: 3, carga: false } }), "Chamado do Poço 1/3");
  assert.equal(chamado.faixaHud({ chamado: { feitos: 3, total: 3, carga: true } }), "Chamado do Poço 3/3 · restauração pronta");
  assert.equal(chamado.faixaHud({}), "");
});

test("chip só quando o servidor sugere, e um toque envia", () => {
  const ideia = chamado.ideiaRestaurar({ chamado: { sugerirRestaurar: true } });
  assert.equal(ideia.rotulo, "Restauração do Poço");
  assert.match(ideia.nota, /restaura PV e PE/);
  assert.ok(ideia.enviar && ideia.texto === chamado.TEXTO_RESTAURAR);
  assert.equal(chamado.ideiaRestaurar({ chamado: { sugerirRestaurar: false, carga: true } }), null);
  assert.equal(chamado.ideiaRestaurar({}), null);
});

test("card da aba Técnicas: objetivos com XP, carga e Sistema", () => {
  const card = chamado.card({
    objetivos: [{ id: "vencer", titulo: "Vença um inimigo", feito: true, xp: 80 },
      { id: "pocao", titulo: "Use uma poção", feito: false, xp: 80 },
      { id: "fugir", titulo: "Fuja de uma luta com sucesso", feito: false, xp: 80 }],
    feitos: 1, total: 3, carga: { expira: "2026-12-17" }, sistema: true, xpPorObjetivo: 80,
  });
  assert.equal(card.titulo, "Hoje: 1/3");
  assert.deepEqual(card.objetivos.map((o) => o.texto), ["Vença um inimigo · cumprido", "Use uma poção · +80 XP", "Fuja de uma luta com sucesso · +80 XP"]);
  assert.match(card.carga, /carregada \(vale até 17\/12\)/);
  assert.match(card.extra, /Inspiração Heroica/);
  const vazio = chamado.card({ objetivos: [], feitos: 0, total: 3, carga: null });
  assert.match(vazio.carga, /cumpra os 3 objetivos/);
  assert.equal(vazio.extra, "");
});
