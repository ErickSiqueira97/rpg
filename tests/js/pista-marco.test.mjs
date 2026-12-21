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

const PISTA = "Pegadas frescas levam ao moinho velho";
const DICA = "Falta: seguir a pista, em Arredores de Véspera.";
const marcosConclusao = [{ id: "pistaSeguida", rotulo: "Pista do relicário seguida" }];
const antes = { pistas: [], marcosConclusao, progressoConclusao: { pistaSeguida: false } };
const depois = (extra) => ({ ...antes, pistas: [PISTA], dicaPendente: { marco: "pistaSeguida", texto: DICA }, ...extra });

test("pista nova sem crédito de marco é neutra e vem com o que falta", () => {
  assert.deepEqual(consequencias(antes, depois()), [
    { efeito: "neutro", texto: "Nova pista: " + PISTA },
    { efeito: "neutro", texto: DICA },
  ]);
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
