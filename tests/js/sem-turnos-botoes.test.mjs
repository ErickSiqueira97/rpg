import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Fase 1d: com 40/40, os botões que gastam turno ("Iniciar" em Aventuras, inclusive o dos atos) ficam desabilitados com o motivo.
const app = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
const aventuras = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
const hist = readFileSync(new URL("../../static/historias.js", import.meta.url), "utf8");

test("app.js trava os botões que gastam turno quando a cota acaba", () => {
  assert.match(app, /function travarSemTurnos\(botao\)/);
  assert.match(app, /travarBotoesSemTurnos\(\);/);
  assert.match(aventuras, /principal\.dataset\.gastaTurno = "";\s+travarSemTurnos\(principal\);/);
});

test("historias.js marca o botão do ato e chama a trava", () => {
  assert.match(hist, /b\.dataset\.gastaTurno = "true"/);
  assert.match(hist, /window\.rpgTravarSemTurnos\(b\)/);
});
