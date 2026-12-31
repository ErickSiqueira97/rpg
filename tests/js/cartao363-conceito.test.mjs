// Cartão 363 (Nota 91, frente Criação): a frase de "Ou descreva o herói que você imagina" vai para o Conceito, que o
// narrador lê. Antes, o Sugerir punha no Conceito a descrição do ARQUÉTIPO e a frase do jogador (com o detalhe que ele
// citou) sumia. Agora a frase do jogador entra no Conceito, e a descrição de um arquétipo nunca a cobre.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const inicio = app.indexOf("let conceitoPosto = null;");
const fim = app.indexOf("function preencherFichaSugerida(");
assert.ok(inicio >= 0 && fim > inicio, "não achei o bloco do Conceito");

function montar(valorInicial = "") {
  const campo = { value: valorInicial, maxLength: 400 };
  const document = { querySelector: (sel) => (sel === "#conceito" ? campo : null) };
  const f = new Function("document", app.slice(inicio, fim) + "return { fraseDoJogador, porNoConceito, descricaoNoConceito };")(document);
  return { campo, ...f };
}

const ARQUETIPO = "Guardião de muralha que segura a linha.";

test("a descrição do jogador vira a frase do Conceito, com o detalhe citado", () => {
  const { campo, fraseDoJogador, porNoConceito, descricaoNoConceito } = montar();
  assert.equal(fraseDoJogador("  sentinela com a lança  do avô "), "Sentinela com a lança do avô.");
  assert.equal(fraseDoJogador("Caçador que achou um grimório!"), "Caçador que achou um grimório!");
  porNoConceito(fraseDoJogador("sentinela com a lança do avô"), true);
  porNoConceito(ARQUETIPO, false); // o preencher da sugestão vem logo depois
  assert.equal(campo.value, "Sentinela com a lança do avô.");
  assert.equal(descricaoNoConceito(), true);
});

test("a descrição do arquétipo entra no campo vazio e sai quando o jogador descreve", () => {
  const { campo, fraseDoJogador, porNoConceito } = montar();
  porNoConceito(ARQUETIPO, false); // cartão de arquétipo
  assert.equal(campo.value, ARQUETIPO);
  porNoConceito("Lâmina de aluguel do porto.", false); // outro cartão troca a frase do arquétipo
  assert.equal(campo.value, "Lâmina de aluguel do porto.");
  porNoConceito(fraseDoJogador("caçadora que achou um grimório"), true);
  assert.equal(campo.value, "Caçadora que achou um grimório.");
});

test("o que o jogador escreveu no Conceito fica, e a descrição entra depois", () => {
  const { campo, fraseDoJogador, porNoConceito, descricaoNoConceito } = montar("Filho de pescador");
  porNoConceito(ARQUETIPO, false);
  assert.equal(campo.value, "Filho de pescador");
  porNoConceito(fraseDoJogador("sentinela com a lança do avô"), true);
  assert.equal(campo.value, "Filho de pescador. Sentinela com a lança do avô.");
  // Descrever de novo troca só a descrição; o texto dele continua.
  porNoConceito(fraseDoJogador("sentinela de maça"), true);
  assert.equal(campo.value, "Filho de pescador. Sentinela de maça.");
  // Mexeu à mão: o texto é dele agora.
  campo.value = "Filho de pescador. Sentinela de maça e escudo.";
  assert.equal(descricaoNoConceito(), false);
  porNoConceito(ARQUETIPO, false);
  assert.equal(campo.value, "Filho de pescador. Sentinela de maça e escudo.");
});

test("sem espaço no limite do campo, o texto do jogador fica inteiro", () => {
  const longo = "a".repeat(390) + ".";
  const { campo, fraseDoJogador, porNoConceito } = montar(longo);
  porNoConceito(fraseDoJogador("sentinela com a lança do avô"), true);
  assert.equal(campo.value, longo);
});
