// Achado jogando em 30/12: o caminho da ranqueada tinha dois nomes, "Jogar ranqueada" em Rankings e "Entrar na fila" em
// Duelos. O botão de Rankings só leva até a fila (jogarRanqueada abre Duelos e põe o foco em "Entrar na fila"); agora
// ele se chama "Ir para a fila", e "Jogar agora" (o nome do início rápido dos heróis prontos) saiu da Liga.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const rankings = await readFile(new URL("../../static/rankings.js", import.meta.url), "utf8");
const html = await readFile(new URL("../../static/index.html", import.meta.url), "utf8");

test("ranqueada: Rankings leva à fila com 'Ir para a fila', e a fila em Duelos segue 'Entrar na fila'", () => {
  assert.match(rankings, /const IR_PARA_A_FILA = "Ir para a fila";/);
  assert.equal((rankings.match(/textContent: IR_PARA_A_FILA/g) || []).length, 2, "os dois botões da Liga");
  assert.doesNotMatch(rankings, /textContent: "(Jogar ranqueada|Jogar agora)"/);
  assert.match(html, /id="ranqueada-entrar"[^>]*>Entrar na fila</);
  assert.match(rankings, /getElementById\("ranqueada-entrar"\)/, "o botão de Rankings leva ao 'Entrar na fila'");
});
