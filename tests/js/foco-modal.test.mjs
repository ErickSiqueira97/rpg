// Modal prende o foco: Tab no último volta ao primeiro; Shift+Tab no primeiro vai ao último.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { alvoDoTab } = require("../../static/foco-modal.js");

const [a, b, c] = ["titulo", "continuar", "fechar"];

test("Tab no último elemento volta ao primeiro", () => {
  assert.equal(alvoDoTab([a, b, c], c, false), a);
});

test("Shift+Tab no primeiro vai ao último", () => {
  assert.equal(alvoDoTab([a, b, c], a, true), c);
});

test("no meio, o navegador segue sozinho (o próximo já está no modal)", () => {
  assert.equal(alvoDoTab([a, b, c], b, false), null);
  assert.equal(alvoDoTab([a, b, c], b, true), null);
});

test("foco fora do modal (fundo) é puxado para dentro", () => {
  assert.equal(alvoDoTab([a, b, c], "barra-de-baixo", false), a);
  assert.equal(alvoDoTab([a, b, c], "barra-de-baixo", true), c);
});

test("modal sem nada focável não mexe", () => {
  assert.equal(alvoDoTab([], a, false), null);
});
