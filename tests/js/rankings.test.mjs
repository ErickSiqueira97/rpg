// Painel de Rankings (Fase 1): o cliente só escreve o que o servidor mandou. O valor de cada linha sai
// do campo pronto (posicaoNome, valor) e nunca de conta feita aqui; nada de divisão antiga (Bronze, gemas).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pipsNovos, recorteQuadrado, textoDoChip, textoDoRival, valorDaLinha } from "../../static/rankings.js";

test("texto do valor de cada ranking", () => {
  assert.equal(valorDaLinha("liga", { posicaoNome: "Guardião das Fendas II", liga: "guardiao", fragmentos: 2 }), "Guardião das Fendas II");
  assert.equal(valorDaLinha("liga", { posicaoNome: "Lendas Vivas", liga: "lendas", fragmentos: 14 }), "Lendas Vivas · 14");
  assert.equal(valorDaLinha("nivel", { valor: 7 }), "Nível 7");
  assert.equal(valorDaLinha("poder", { valor: 120 }), "120 de poder");
  assert.equal(valorDaLinha("conquistas", { valor: 85 }), "85 de honra");
  assert.equal(valorDaLinha("bestiario", { valor: 1 }), "1 espécie");
  assert.equal(valorDaLinha("bestiario", { valor: 3 }), "3 espécies");
  assert.equal(valorDaLinha("duelos", { valor: 1 }), "1 vitória");
  assert.equal(valorDaLinha("torre", { valor: 12 }), "12º andar");
});

test("o painel não calcula ranking nem fala de divisão antiga", () => {
  const js = readFileSync(new URL("../../static/rankings.js", import.meta.url), "utf8");
  for (const proibido of ["Bronze", "gema", ".sort(", "farol", "litoral"]) assert.ok(!js.includes(proibido), proibido);
  assert.ok(js.includes('"/api/rankings/" + estado.ranking'));
  assert.ok(!js.includes("<select") && !js.includes('"table"') && !js.includes('"select"'));
});

test("só acende o pip do Fragmento que acabou de chegar", () => {
  assert.deepEqual(pipsNovos({ chave: "guardiao:1", fragmentos: 1 }, { chave: "guardiao:1", fragmentos: 3 }), [1, 2]);
  assert.deepEqual(pipsNovos({ chave: "guardiao:1", fragmentos: 2 }, { chave: "guardiao:1", fragmentos: 2 }), []);
  assert.deepEqual(pipsNovos({ chave: "guardiao:0", fragmentos: 2 }, { chave: "guardiao:1", fragmentos: 0 }), []);
  assert.deepEqual(pipsNovos(null, { chave: "guardiao:1", fragmentos: 1 }), []);
});

test("chip curto da liga e o texto do rival", () => {
  assert.equal(textoDoChip({ liga: "guardiao", posicaoNome: "Guardião das Fendas II" }), "Guardião II");
  assert.equal(textoDoChip({ liga: "lendas", posicaoNome: "Lendas Vivas", fragmentos: 4 }), "Lendas · 4");
  assert.equal(textoDoChip({ liga: "lendas", posicaoNome: "Trono Vazio", trono: true }), "Trono");
  assert.equal(textoDoChip({}), "");
  assert.equal(textoDoRival({ usuario: "wendel", faltam: 2 }), "Supere wendel por 2 Fragmentos");
  assert.equal(textoDoRival({ usuario: "wendel", faltam: 1 }), "Supere wendel por 1 Fragmento");
});

test("recorte em círculo: quadrado central, zoom e deslocamento sem sair da imagem", () => {
  assert.deepEqual(recorteQuadrado(800, 600, 1, 0, 0), { x: 100, y: 0, lado: 600 });
  assert.deepEqual(recorteQuadrado(800, 600, 2, 0, 0), { x: 250, y: 150, lado: 300 });
  assert.deepEqual(recorteQuadrado(800, 600, 2, 1, -1), { x: 500, y: 0, lado: 300 });
  const fora = recorteQuadrado(800, 600, 2, 9, 9);
  assert.ok(fora.x + fora.lado <= 800 && fora.y + fora.lado <= 600);
});
