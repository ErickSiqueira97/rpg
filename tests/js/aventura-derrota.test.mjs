import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Cartão 169 (141-A9), item 3: a aventura perdida não fica em "Em andamento" com Continuar.
// As regras da lista (rótulo, encerrada, feita) saem do próprio aventuras.js e rodam aqui com dados da API.
const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
const trecho = (re) => {
  const m = fonte.match(re);
  assert.ok(m, "trecho não achado em aventuras.js: " + re);
  return m[0];
};
const regras = new Function(
  [trecho(/const ROTULO_PARTIDA = [^\n]+/), trecho(/const ENCERRADA = [^\n]+/), trecho(/const soloAberta = [^\n]+/),
    "return { ROTULO_PARTIDA, soloAberta };"].join("\n"),
)();

test("a derrotada (encerrada pelo servidor) não é aberta e o selo diz Derrota", () => {
  const perdida = { objetivoStatus: "falhou", encerrada: true, vida: 10, vidaMax: 10 };
  assert.equal(regras.soloAberta(perdida), false);
  assert.equal(regras.ROTULO_PARTIDA[perdida.objetivoStatus], "Derrota");
  assert.equal(regras.soloAberta({ objetivoStatus: "ativa", encerrada: false }), true);
});

test("servidor antigo, sem o campo encerrada: o status falhou também fecha; qualquer um dos dois fecha", () => {
  assert.equal(regras.soloAberta({ objetivoStatus: "concluida", encerrada: false }), false);
  assert.equal(regras.soloAberta({ objetivoStatus: "ativa", encerrada: true }), false);
  assert.equal(regras.soloAberta({ objetivoStatus: "falhou" }), false);
  assert.equal(regras.soloAberta({ objetivoStatus: "concluida" }), false);
  assert.equal(regras.soloAberta({ objetivoStatus: "desviada" }), true);
  assert.equal(regras.soloAberta({}), true);
});

test("a derrota não conta como feita: a aventura volta a Para jogar", () => {
  assert.match(fonte, /p\.solo \? p\.solo\.objetivoStatus === "concluida" : p\.mesa\.resultado === "vitoria"/);
  assert.match(fonte, /aberta: soloAberta\(s\) \}\)\);/);
});
