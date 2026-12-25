// Pontos de interesse e rumo: chip "Pedir um rumo" e as seções "Pistas achadas" e "Objetivos da história" do Diário.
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

test("Diário: 'Em aberto: N pontos' só com os rótulos, cada um frase da folha; o não encontrado diz isso no texto", () => {
  const aberto = pontos.emAberto(MUNDO);
  assert.equal(aberto.titulo, "Em aberto: 2 pontos");
  assert.equal(aberto.contagem, "");
  assert.deepEqual(aberto.itens, [
    { texto: "O homem de capa encerada.", estado: "visto" },
    { texto: "A porta dos fundos do armazém (ainda não encontrado).", estado: "oculto" },
  ]);
  assert.equal(pontos.emAberto({ pontosDeInteresse: { abertos: [{ id: "a", rotulo: "X", estado: "visto" }] } }).titulo, "Em aberto: 1 ponto");
  assert.deepEqual(pontos.emAberto({}), { titulo: "", contagem: "", itens: [] });
});

const OBJETIVOS = [
  { id: "registros", feito: true, texto: "Registros da Clepsidra examinados", onde: "", como: "" },
  { id: "poco", feito: false, texto: "Chegar à Boca do Poço", onde: "Salinas do Relento", como: "" },
  { id: "caderno", feito: false, texto: "Decidir o destino do caderno", onde: "Boca do Poço do Avesso", como: "entrar, levar ou negociar" },
];

test("Diário: com objetivos da história, cada um é uma frase da folha, sem marcador (cartão 141)", () => {
  const aberto = pontos.emAberto({ pontosDeInteresse: { ...MUNDO.pontosDeInteresse, objetivos: OBJETIVOS } });
  assert.equal(aberto.titulo, "Objetivos da história");
  assert.deepEqual(aberto.itens.map((i) => i.estado), ["feito", "visto", "visto"]);
  assert.ok(aberto.itens.every((i) => !("marca" in i) && !/^[•✓◇]/.test(i.texto)));
  assert.equal(aberto.itens[0].texto, "Registros da Clepsidra examinados.");
  assert.equal(aberto.itens[1].texto, "Chegar à Boca do Poço (Salinas do Relento).");
  assert.equal(aberto.itens[2].texto, "Decidir o destino do caderno (Boca do Poço do Avesso). Entrar, levar ou negociar.");
});

test("Diário (M31): o título não conta o total; só 'N feitos', com plural, e sem feitos não há contagem", () => {
  const com = (feitos) => pontos.emAberto({ pontosDeInteresse: { objetivos: OBJETIVOS.map((o, i) => ({ ...o, feito: i < feitos })) } });
  assert.equal(com(0).contagem, "");
  assert.equal(com(1).contagem, "1 feito");
  assert.equal(com(2).contagem, "2 feitos");
  for (const n of [0, 1, 2, 3]) assert.ok(!/\d+ de \d+/.test(com(n).titulo + " " + com(n).contagem));
});

test("Diário (M31): o objetivo guardado pelo servidor sai só como 'Por descobrir.', sem lugar nem 'como'", () => {
  const guardado = { id: "chefe", feito: false, texto: "Por descobrir.", onde: "", como: "" };
  const aberto = pontos.emAberto({ pontosDeInteresse: { objetivos: [guardado] } });
  assert.deepEqual(aberto.itens, [{ texto: "Por descobrir.", estado: "visto" }]);
});

test("frase da folha: termina em ponto sem dobrar a pontuação", () => {
  assert.equal(pontos.frase("Óleo na escada"), "Óleo na escada.");
  assert.equal(pontos.frase("Quem roubou?"), "Quem roubou?");
  assert.equal(pontos.frase("Saiu…"), "Saiu…");
  assert.equal(pontos.frase(""), "");
});

test("Linha do tempo: só marcos cumpridos e decisões do motor, na ordem; o resumo da IA não entra", () => {
  const mundo = { diarioGuilda: [
    { tipo: "pista", texto: "Óleo fresco na escada.", turno: 2 },
    { tipo: "decisao", texto: "Destino da caixa decidido: Escondo a caixa.", turno: 12 },
    { tipo: "npc", texto: "Maíra (dona da caixa)", turno: 1 },
    { tipo: "marco", texto: "Guardião superado (cumprido em combate: Elói Varela caiu)", turno: 12 },
    { tipo: "marco", texto: "Causa do farol descoberta (cumprido pelas pistas)", turno: 5 },
    { tipo: "marco", texto: "Porta do cais aberta (pulado)", turno: 9 },
  ] };
  assert.deepEqual(pontos.linhaDoTempo(mundo), [
    "Causa do farol descoberta (cumprido pelas pistas)",
    "Guardião superado (cumprido em combate: Elói Varela caiu)",
    "Destino da caixa decidido: Escondo a caixa.",
  ]);
  assert.deepEqual(pontos.linhaDoTempo({ diarioGuilda: [] }), []);
  assert.equal(pontos.linhaDoTempo({}), null); // save anterior ao Diário: a tela cai no resumo
});
