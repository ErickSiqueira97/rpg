import { test } from "node:test";
import assert from "node:assert/strict";
import { modeloDaMissao } from "../../static/missao-tela.js";

test("172 e 341: uma pista só no Diário, com o acontecimento distinto preservado", () => {
  const pistas = ["A chave sumiu", "A chave sumiu.", "  A CHAVE  sumiu! ", "", "Há pegadas"];
  const modelo = modeloDaMissao({
    mundo: { pistas },
    linhaDoTempo: ["Pista: A chave sumiu.", "O vigia encontrou a chave."],
    resumo: "- Nova pista: Há pegadas.\n- O vigia deixou pegadas.",
  });
  const itens = (id) => modelo.diario.find((s) => s.id === id).itens;
  assert.deepEqual(itens("pistas"), ["A chave sumiu", "Há pegadas"]);
  assert.deepEqual(itens("linha"), ["O vigia encontrou a chave."]);
  assert.deepEqual(modelo.ateAqui, ["O vigia deixou pegadas."]);
  assert.equal(pistas.length, 5);
});
