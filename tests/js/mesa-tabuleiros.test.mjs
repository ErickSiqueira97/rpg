// Etapa 4: mesas com textura só na mesa de verdade.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../../static/mesa/mesa.css", import.meta.url), "utf8");

test("textura de mesa só em regra com [data-textura] (a miniatura da loja não baixa nada)", () => {
  const regras = css.split("}").filter((r) => r.includes("/static/mesa/recursos/"));
  assert.ok(regras.length >= 5);
  for (const r of regras) assert.match(r.split("{")[0], /\[data-textura\]/, r.slice(0, 80));
});

