// A história do herói em partes (item 19 do Samuel): onde o texto quebra, e que nenhuma palavra some.
import { test } from "node:test";
import assert from "node:assert/strict";
import "../../static/lore.js";

const { partes } = globalThis.rpgLore;
const palavras = (t) => t.split(/\s+/).filter(Boolean).join(" ");
const juntar = (ps) => palavras(ps.flatMap((p) => p.paragrafos).join(" "));

test("vazio não vira parte nenhuma", () => {
  for (const t of ["", null, undefined, " \n \n"]) assert.deepEqual(partes(t), []);
});

test("os parágrafos do jogador são respeitados, sem subtítulo inventado", () => {
  assert.deepEqual(partes("Nasci no cais.\n\nFugi aos dez."), [{ titulo: "", paragrafos: ["Nasci no cais.", "Fugi aos dez."] }]);
});

test("texto corrido quebra em blocos de frases inteiras e não perde palavra", () => {
  const t = Array.from({ length: 12 }, (_, i) => `A frase de número ${i} conta um pedaço da vida dela.`).join(" ");
  const ps = partes(t);
  assert.equal(ps.length, 1);
  assert.ok(ps[0].paragrafos.length >= 3);
  ps[0].paragrafos.forEach((p) => { assert.ok(p.length <= 240, p); assert.match(p, /\.$/); });
  assert.equal(juntar(ps), t);
});

test("linha-título vira subtítulo nas três formas", () => {
  for (const marca of ["## Infância", "**Infância**", "Infância:"]) {
    assert.deepEqual(partes(marca + "\nNasci no cais."), [{ titulo: "Infância", paragrafos: ["Nasci no cais."] }]);
  }
});

test("rótulos no meio do texto corrido viram subtítulos", () => {
  assert.deepEqual(partes("Sou Mara. Infância: nasci no cais. Era frio. A guerra: perdi tudo."), [
    { titulo: "", paragrafos: ["Sou Mara."] },
    { titulo: "Infância", paragrafos: ["nasci no cais. Era frio."] },
    { titulo: "A guerra", paragrafos: ["perdi tudo."] },
  ]);
});

test("um rótulo solto e falas entre aspas ficam como o jogador escreveu", () => {
  for (const t of ["Lembrei: era tarde. Corri.", 'Ela disse: "vai". Eu disse: "não".']) {
    assert.deepEqual(partes(t), [{ titulo: "", paragrafos: [t] }]);
  }
});

test("abreviatura não encerra a frase", () => {
  const longa = "Servi por muitos anos na casa escura da colina, calado, contando as noites, os sinos e os passos do velho Sr. ";
  const t = longa.repeat(3) + "Aldo.";
  assert.deepEqual(partes(t)[0].paragrafos, [t]);
});
