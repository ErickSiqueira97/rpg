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

test("texturas e estúdio dos dados existem, são pequenos e versionados", async () => {
  const { TEXTURAS_DOS_DADOS, AMBIENTE_ALTA } = await import("../../static/mesa/temas.js");
  const { statSync } = await import("node:fs");
  for (const url of [...Object.values(TEXTURAS_DOS_DADOS), AMBIENTE_ALTA]) {
    assert.match(url, /\?v=\d+$/);
    const tamanho = statSync(new URL("../.." + url.split("?")[0], import.meta.url)).size;
    assert.ok(tamanho < 60_000, `${url}: ${tamanho} B`);
  }
  for (const [id, ap] of Object.entries(APARENCIAS)) if (ap.textura) assert.ok(TEXTURAS_DOS_DADOS[ap.textura], id);
});

test("Cristal Arcano é claro e translúcido, com arestas acesas e número escuro bem legível", async () => {
  const { luminancia } = await import("../../static/mesa/temas.js");
  const c = APARENCIAS.cristal_arcano;
  assert.ok(luminancia(c.face) > 0.35, "face clara, não azul-marinho");
  assert.ok(c.opacidade < 1 && c.arestas);
  assert.ok(c.fisico.transmissao <= 0.5, "transmissão leve: não escurece no fundo escuro");
  assert.ok(contraste(c.numero, c.face) >= 7);
  assert.ok(contraste(APARENCIAS.coral.numero, APARENCIAS.coral.face) >= 7);
});
