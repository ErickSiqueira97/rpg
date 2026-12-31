// Pista não é marco (Wendel, 20/12): sem crédito de marco, a pista nova é informação, com a dica do que falta.
// Roda o código real: a função é recortada do static/app.js.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
const inicio = fonte.indexOf("function consequenciasDoTurno(");
assert.ok(inicio >= 0);
const codigo = fonte.slice(inicio, fonte.indexOf("\n}\n", inicio) + 2);
const consequencias = new Function(codigo + "; return consequenciasDoTurno;")();
const recorte = (nome) => { const i = fonte.indexOf("function " + nome + "("); return fonte.slice(i, fonte.indexOf("\n}\n", i) + 2); };
// Cartão 375: a linha de direção é a do componente único (static/missao-tela.js), a mesma no solo e na mesa.
const { linhaDeDirecao } = await import("../../static/missao-tela.js");
const direcao = (mundo) => linhaDeDirecao(mundo).texto;

const PISTA = "Pegadas frescas levam ao moinho velho";
const DICA = "Falta: seguir a pista, em Arredores de Véspera.";
const marcosConclusao = [{ id: "pistaSeguida", rotulo: "Pista do relicário seguida" }];
const antes = { pistas: [], marcosConclusao, progressoConclusao: { pistaSeguida: false } };
const depois = (extra) => ({ ...antes, pistas: [PISTA], dicaPendente: { marco: "pistaSeguida", texto: DICA }, ...extra });

// Cartão 318 (Erick, 29/12): o que falta não vira uma segunda caixa no lance; mora na linha de direção da cena.
test("pista nova sem crédito de marco é neutra, e o que falta vai para a linha de direção", () => {
  assert.deepEqual(consequencias(antes, depois()), [{ efeito: "neutro", texto: "Nova pista: " + PISTA }]);
  assert.equal(direcao(depois(), false), DICA);
});

test("pista nova com marco cumprido no turno continua boa, sem a dica", () => {
  assert.deepEqual(consequencias(antes, depois({ progressoConclusao: { pistaSeguida: true } })), [
    { efeito: "bom", texto: "Nova pista: " + PISTA },
    { efeito: "bom", texto: "Marco cumprido: Pista do relicário seguida" },
  ]);
});

test("marco pulado não é crédito: a pista fica neutra", () => {
  const lista = consequencias(antes, depois({ progressoConclusao: { pistaSeguida: "pulado (contornado pela história)" } }));
  assert.equal(lista[0].efeito, "neutro");
});

test("sem pista nova ou sem dica no estado, nenhuma linha extra", () => {
  assert.deepEqual(consequencias(antes, depois({ pistas: [] })), []);
  assert.deepEqual(consequencias(antes, depois({ dicaPendente: undefined })), [{ efeito: "neutro", texto: "Nova pista: " + PISTA }]);
});

// Cartão 318: nenhuma informação em duas caixas. A Vida está no HUD, o PV do inimigo na faixa do alvo e o PE, em
// combate, na linha do PE; fora da luta o PE não está na cena e continua aqui.
test("o lance não repete Vida, PV do inimigo nem PE em combate", () => {
  const guardiao = { id: "g", nome: "Guardião do Segundo Fundo", vida: 90, vidaMax: 90 };
  const a = { vida: 9, vidaMax: 9, pe: 3, peMax: 3, inimigos: [guardiao] };
  const d = { vida: 5, vidaMax: 9, pe: 2, peMax: 3, inimigos: [{ ...guardiao, vida: 72 }] };
  assert.deepEqual(consequencias(a, d), []);
  assert.deepEqual(consequencias({ ...a, inimigos: [] }, { ...d, inimigos: [] }), [{ efeito: "neutro", texto: "PE 3 → 2/3" }]);
  // O golpe que derruba encerra a luta: a linha do PE sai da cena, então o gasto entra no lance.
  assert.deepEqual(consequencias(a, { ...d, inimigos: [{ ...guardiao, vida: 0 }] }),
    [{ efeito: "neutro", texto: "PE 3 → 2/3" }, { efeito: "bom", texto: "Guardião do Segundo Fundo caiu." }]);
});

test("linha de direção: a primeira frase do que falta; sem pendência, o objetivo; encerrada, o desfecho", () => {
  const mundo = { objetivo: "Achar o caminho do fundo", objetivoStatus: "ativa" };
  assert.equal(direcao(mundo, false), "Objetivo: Achar o caminho do fundo");
  const dica = { marco: "g", texto: "Falta: encarar o Guardião, em Fundo da espiral. Vencer ou contornar pela espiral." };
  assert.equal(direcao({ ...mundo, dicaPendente: dica }, false), "Falta: encarar o Guardião, em Fundo da espiral.");
  assert.equal(direcao({ ...mundo, objetivoStatus: "concluida", dicaPendente: dica }, true), "Objetivo cumprido: Achar o caminho do fundo");
  assert.equal(direcao(null, false), "");
});
