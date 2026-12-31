import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// No Treino não há campo de texto: a linha da Inspiração do motor ("escreva “uso minha inspiração”") aponta a carta.
const ler = (caminho) => readFileSync(new URL("../../" + caminho, import.meta.url), "utf8");
const src = ler("static/duelo-tela.js");
const ini = src.indexOf("  function textoDoTreino(");
const fim = src.indexOf("  // Crônica em lances", ini);
const textoDoTreino = new Function(src.slice(ini, fim) + "; return textoDoTreino;")();

const LINHA = "✨ Inspiração Heroica disponível: num teste que falhar, escreva “uso minha inspiração” para rolar o d20 de novo (uma vez).";

test("a linha da Inspiração aponta a carta, sem pedir comando escrito", () => {
  assert.equal(textoDoTreino(LINHA),
    "✨ Inspiração Heroica disponível: num teste que falhar, jogue a carta “Rerrolar com Inspiração” para rolar o d20 de novo (uma vez).");
});

test("no lance do instrutor a Inspiração é dele: não manda o jogador usar a carta", () => {
  assert.equal(textoDoTreino("Ataque: 13 + 5 = 18 vs CA 12 — acerto\n" + LINHA, "Garran"),
    "Ataque: 13 + 5 = 18 vs CA 12 — acerto\n✨ Garran ganhou Inspiração Heroica.");
});

test("as frases atuais do motor não chegam ao treino pedindo texto", () => {
  // Junta os literais Python vizinhos, como o motor faz ao montar a linha.
  const motor = (ler("app/engine/acao_vida.py") + ler("app/engine/acao_testes.py")).replace(/"\s*\n\s*"/g, "");
  assert.doesNotMatch(textoDoTreino(motor), /(escreva|diga|digite) [“"][^”"]*inspiração/i);
});

test("a carta citada existe com esse nome", () => {
  assert.ok(src.includes('rotulo: "Rerrolar com Inspiração"'));
});

test("o resto do registro e a jogada do herói ficam como são", () => {
  for (const t of ["Uso minha inspiração.", "Ataque: 14 + 5 = 19 vs CA 15 — acerto. Dano 7.", ""]) assert.equal(textoDoTreino(t), t);
});

test("só o treino troca o texto; o duelo, que tem campo de texto, mostra o do motor", () => {
  assert.match(src, /function renderizarLog\([^)]*\) \{\n\s*if \(treino\(\)\) d = \{ \.\.\.d, mensagens: d\.mensagens\.map\(.*textoDoTreino\(m\.texto, m\.assento === 1/);
  assert.equal(src.split("textoDoTreino(").length - 1, 2);
});
