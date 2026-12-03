// Etapa 2: numerais legíveis em todos os dados e material físico só onde faz sentido.
import { test } from "node:test";
import assert from "node:assert/strict";
import { APARENCIAS, contraste } from "../../static/mesa/temas.js";

test("o número de cada aparência contrasta com a face (WCAG AA, 4,5:1)", () => {
  for (const [id, ap] of Object.entries(APARENCIAS)) {
    const c = contraste(ap.numero, ap.face);
    assert.ok(c >= 4.5, `${id}: ${c.toFixed(2)}`);
  }
});

test("contraste segue a fórmula da WCAG", () => {
  assert.equal(contraste("#000000", "#ffffff").toFixed(0), "21");
  assert.equal(contraste("#777777", "#777777"), 1);
});

test("cristal e obsidiana usam material físico (vidro e verniz)", () => {
  const cristal = APARENCIAS.cristal_arcano.fisico;
  assert.ok(cristal.transmissao > 0 && cristal.ior > 1 && cristal.espessura > 0);
  const obsidiana = APARENCIAS.obsidiana_real.fisico;
  assert.ok(obsidiana.verniz > 0.5 && obsidiana.vernizRugosidade < 0.1);
  // Obsidiana é vidro vulcânico, não metal.
  assert.ok(APARENCIAS.obsidiana_real.metal < 0.3);
});
