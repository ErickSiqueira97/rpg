// Etapa 2: material físico só onde faz sentido.
import { test } from "node:test";
import assert from "node:assert/strict";
import { APARENCIAS } from "../../static/mesa/temas.js";

test("cristal e obsidiana usam material físico (vidro e verniz)", () => {
  const cristal = APARENCIAS.cristal_arcano.fisico;
  assert.ok(cristal.transmissao > 0 && cristal.ior > 1 && cristal.espessura > 0);
  const obsidiana = APARENCIAS.obsidiana_real.fisico;
  assert.ok(obsidiana.verniz > 0.5 && obsidiana.vernizRugosidade < 0.1);
  // Obsidiana é vidro vulcânico, não metal.
  assert.ok(APARENCIAS.obsidiana_real.metal < 0.3);
});
