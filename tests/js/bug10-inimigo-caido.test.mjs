// Bug 10 do playtest de 15/12 (noite): o inimigo que cai no golpe aparece com 0 PV e CA, em vez de sumir sem nunca
// ter mostrado a vida (o Guardião do farol tem 8 PV e espera fora da luta até o primeiro golpe).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const fonte = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const trecho = (nome) => fonte.slice(fonte.indexOf("function " + nome), fonte.indexOf("\n}\n", fonte.indexOf("function " + nome)) + 2);
const caidosNestaAcao = new Function(trecho("caidosNestaAcao") + "; return caidosNestaAcao;")();
const estadoDoInimigo = new Function(trecho("estadoDoInimigo") + "; return estadoDoInimigo;")();

test("bug 10: quem caiu nesta ação fica no painel com 0 PV e estado Caído", () => {
  const guardiao = { nome: "Guardião do Farol de Véspera", vida: 0, vidaMax: 8, ca: 12, ativo: true };
  const antigo = { nome: "Rato", vida: 0, vidaMax: 4, ca: 10, ativo: true };
  const mundo = { inimigos: [guardiao, antigo], ultimaLinhas: ["⚔️ Você inicia o combate contra Guardião do Farol de Véspera.", "⚔️ Ataque: 17 vs CA 12 — acerto"] };
  assert.deepEqual(caidosNestaAcao(mundo), [guardiao]);
  assert.equal(estadoDoInimigo(0, 8).nome, "Caído");
  assert.equal(estadoDoInimigo(8, 8).nome, "Ileso");
});
