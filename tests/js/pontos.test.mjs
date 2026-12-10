// Pontos de interesse e rumo: chip "Pedir um rumo" e as seções "Pistas achadas" e "Em aberto" do Diário.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const pontos = require("../../static/pontos.js");

const MUNDO = {
  pistas: ["p1", "p2", "p3", "p4", "p5"],
  pontosDeInteresse: {
    abertos: [
      { id: "homem", rotulo: "O homem de capa encerada", estado: "visto" },
      { id: "porta", rotulo: "A porta dos fundos do armazém", estado: "oculto" },
    ],
    achados: 1,
    total: 3,
    rumo: true,
  },
};

test("chip 'Pedir um rumo' só quando o servidor libera", () => {
  assert.deepEqual(pontos.ideiaRumo(MUNDO), { rotulo: "Pedir um rumo", nota: "grátis · sem gastar turno", rumo: true });
  assert.equal(pontos.ideiaRumo({ pontosDeInteresse: { ...MUNDO.pontosDeInteresse, rumo: false } }), null);
  assert.equal(pontos.ideiaRumo({}), null);
});

test("Diário: as 3 pistas mais novas primeiro, e 'ver todas' mostra o resto", () => {
  assert.deepEqual(pontos.pistasDoDiario(MUNDO, false), { visiveis: ["p5", "p4", "p3"], total: 5, escondidas: 2 });
  assert.deepEqual(pontos.pistasDoDiario(MUNDO, true), { visiveis: ["p5", "p4", "p3", "p2", "p1"], total: 5, escondidas: 0 });
  assert.deepEqual(pontos.pistasDoDiario({ pistas: ["só uma"] }, false), { visiveis: ["só uma"], total: 1, escondidas: 0 });
});

test("Diário: 'Em aberto: N pontos' só com os rótulos, pontinho no visto e cadeado no oculto", () => {
  const aberto = pontos.emAberto(MUNDO);
  assert.equal(aberto.titulo, "Em aberto: 2 pontos");
  assert.deepEqual(aberto.itens, [
    { texto: "O homem de capa encerada", marca: "•", estado: "visto" },
    { texto: "A porta dos fundos do armazém", marca: "🔒", estado: "oculto" },
  ]);
  assert.equal(pontos.emAberto({ pontosDeInteresse: { abertos: [{ id: "a", rotulo: "X", estado: "visto" }] } }).titulo, "Em aberto: 1 ponto");
  assert.deepEqual(pontos.emAberto({}), { titulo: "", itens: [] });
});
