// Cartão 448: o botão da Torre solta com o resultado do motor; a cena do narrador chega depois (ação "narracao").
// Só a cena pedida pela vista mais nova entra na tela: uma resposta atrasada não pisa no turno seguinte.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const js = readFileSync(new URL("../../static/torre.js", import.meta.url), "utf8");
const funcao = (nome) => js.match(new RegExp("(?:async )?function " + nome + "\\([^]*?\\n}"))[0];

function montar() {
  const pedidos = [];
  const desenhos = [];
  const chamar = (caminho) => new Promise((ok) => pedidos.push({ caminho, ok }));
  const t = new Function("chamar", "desenharSubida", "window", "voltarAGuilda",
    "let ultimoFim, vez = 0, personagemId = 'h1', mt = {}; let estado = {}; const tela = { hidden: false };" +
    funcao("aplicar") + funcao("esperarCena") + "; return { aplicar, estado: () => estado };")(
    chamar, () => desenhos.push(1), {}, () => {});
  return { t, pedidos, desenhos };
}

test("a vista com a cena em escrita pede a cena e a põe na tela quando chega", async () => {
  const { t, pedidos } = montar();
  t.aplicar({ subida: { id: "s1", narrando: true, narracao: "velha" } });
  assert.equal(pedidos.length, 1);
  assert.equal(pedidos[0].caminho, "/api/torre/subidas/s1/narracao");
  pedidos[0].ok({ narracao: "O guardião recua." });
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(t.estado().subida.narracao, "O guardião recua.");
  assert.equal(t.estado().subida.narrando, false);
});

test("cena atrasada não entra depois de uma vista mais nova", async () => {
  const { t, pedidos } = montar();
  t.aplicar({ subida: { id: "s1", narrando: true } });
  t.aplicar({ subida: { id: "s1", narrando: false, narracao: "do andar novo" } });
  pedidos[0].ok({ narracao: "do turno velho" });
  await new Promise((r) => setTimeout(r, 0));
  assert.equal(t.estado().subida.narracao, "do andar novo");
});

test("vista sem cena em escrita não pede nada", () => {
  const { t, pedidos } = montar();
  t.aplicar({ subida: { id: "s1", narrando: false } });
  assert.equal(pedidos.length, 0);
});
