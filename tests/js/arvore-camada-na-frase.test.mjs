// Cartão 117 (ARV4, sobra no cliente): a linha de baixo do título da carta dizia "Grimório · Golpe · camada I — Entrada";
// o travessão do rótulo de título no meio da frase quebrava a linha e deixava "— Entrada" sozinho. Agora a camada vai
// entre parênteses, como o camada_na_frase do servidor (app/arvore.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const contexto = { window: {}, document: {}, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nglobalThis.camadaNaFrase = camadaNaFrase;", contexto);

test("arvore.js: a camada na frase vai entre parênteses, sem travessão", () => {
  assert.equal(contexto.camadaNaFrase("I — Entrada"), "I (Entrada)");
  assert.equal(contexto.camadaNaFrase("III — Maestria inicial"), "III (Maestria inicial)");
  assert.equal(contexto.camadaNaFrase("IV"), "IV", "sem nome, só o número");
});

test("arvore.js: a carta do nó e a do portão não colam o rótulo de título na frase", () => {
  assert.doesNotMatch(fonte, /camada \$\{n\.camadaNome\}/);
  assert.doesNotMatch(fonte, /"Portão da camada " \+ m\.camadaNome/);
  assert.equal((fonte.match(/camadaNaFrase\((n|m)\.camadaNome\)/g) || []).length, 2);
});
