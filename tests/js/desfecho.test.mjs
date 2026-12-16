// Fim de missão sem palavra mágica: chips do desfecho, aviso acima do campo, botão de encerrar e "Falta:".
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const desfecho = require("../../static/desfecho.js");

const NO_DESFECHO = {
  decisaoFinal: {
    ativa: true,
    decisao: "Destino do livro decidido",
    como: "diga o que o protagonista faz com o livro-caixa",
    opcoes: [
      { rotulo: "Devolver o livro à Guilda do Sal", texto: "Decido: devolver o livro à Guilda do Sal." },
      { rotulo: "Entregar o livro à guarda", texto: "Decido: entregar o livro à guarda." },
      { rotulo: "Queimar o livro-caixa", texto: "Decido: queimar o livro-caixa." },
    ],
    podeEncerrar: false,
    turnos: 1,
    falta: [],
  },
};

test("no desfecho, cada saída vira um chip que envia a frase na hora", () => {
  const ideias = desfecho.ideias(NO_DESFECHO);
  assert.equal(ideias.length, 3);
  assert.deepEqual(ideias[0], {
    rotulo: "Devolver o livro à Guilda do Sal", nota: "decide e encerra a missão",
    texto: "Decido: devolver o livro à Guilda do Sal.", enviar: true, desfecho: true,
  });
});

test("fora do desfecho não há chip nem aviso", () => {
  assert.deepEqual(desfecho.ideias({}), []);
  assert.deepEqual(desfecho.ideias({ decisaoFinal: { ativa: false, falta: ["Suspeito superado"] } }), []);
  assert.equal(desfecho.aviso({}), "");
  assert.equal(desfecho.aviso(null), "");
});

test("aviso fixo diz que falta uma decisão e como decidir", () => {
  assert.equal(desfecho.aviso(NO_DESFECHO),
    "Falta uma decisão para encerrar a missão. Diga o que o protagonista faz com o livro-caixa.");
});

test("o botão de encerrar só aparece quando o servidor libera", () => {
  assert.equal(desfecho.podeEncerrar(NO_DESFECHO), false);
  assert.equal(desfecho.podeEncerrar({ decisaoFinal: { ...NO_DESFECHO.decisaoFinal, podeEncerrar: true } }), true);
  assert.equal(desfecho.podeEncerrar({ decisaoFinal: { ativa: false, podeEncerrar: true } }), false);
  assert.match(desfecho.CONFIRMAR.texto, /Não gasta turno e não dá XP extra/);
});

test("painel Missão: 'Falta: rótulo — como' no marco final do desfecho e nos marcos da recusa", () => {
  const final = { id: "destinoDoLivro", rotulo: "Destino do livro decidido", tipo: "final" };
  assert.equal(desfecho.faltaDoMarco(NO_DESFECHO, final),
    "Falta: Destino do livro decidido — diga o que o protagonista faz com o livro-caixa");
  const recusa = { decisaoFinal: { ativa: false, falta: ["Suspeito superado"] } };
  assert.equal(desfecho.faltaDoMarco(recusa, { id: "suspeitoVencido", rotulo: "Suspeito superado", tipo: "inimigo" }),
    "Falta: Suspeito superado");
  assert.equal(desfecho.faltaDoMarco(recusa, final), "");
  assert.equal(desfecho.faltaDoMarco({}, final), "");
});

test("fim liberado: o aviso diz que a história já pode terminar", () => {
  const mundo = { decisaoFinal: { ...NO_DESFECHO.decisaoFinal, liberado: true, contornados: ["Quem viu o ladrão da Brasa descoberto"] } };
  assert.ok(desfecho.aviso(mundo).startsWith(desfecho.AVISO_LIBERADO));
  assert.equal(desfecho.ideias(mundo).length, 3);
  assert.ok(desfecho.aviso(NO_DESFECHO).startsWith(desfecho.AVISO));
});

test("travada sem marco impossível: o aviso é a dica do marco que falta (rede mínima, 15/12)", () => {
  const mundo = { decisaoFinal: { ativa: false, falta: [], dica: "Falta: chegar à Boca do Poço, em Salinas do Relento." } };
  assert.equal(desfecho.aviso(mundo), "Falta: chegar à Boca do Poço, em Salinas do Relento.");
  assert.deepEqual(desfecho.ideias(mundo), []);
});
