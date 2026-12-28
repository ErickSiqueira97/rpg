// Cartão 212 (veredito do Quati na mesa): com dois inimigos na luta, o jogador passa a atacar o segundo e a faixa
// "Alvo" do topo seguia no primeiro, com o PV parado dele. O servidor (app/engine/acao_fontes._pick_target) acerta o
// inimigo citado na ação e só cai no primeiro vivo quando a ação não cita ninguém; a faixa segue a mesma regra.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const hudMissao = (await import("../../static/hud-missao.js")).default;
const trecho = (inicio) => {
  const i = app.indexOf(inicio);
  assert.ok(i >= 0, "não achei: " + inicio);
  return app.slice(i, app.indexOf("\n}\n", i) + 3);
};
const inimigosEmCombate = new Function(trecho("function inimigosEmCombate(") + "return inimigosEmCombate;")();
const contextoDaCena = new Function("window", "missaoEncerrada", "inimigosEmCombate", "nomeCondicao",
  trecho("function contextoDaCena(") + "return contextoDaCena;")(
  { rpgHudMissao: hudMissao }, () => false, inimigosEmCombate, (_a, c) => c);

const mundo = () => ({ npcs: [], inimigos: [
  { id: "capanga_1", nome: "Capanga 1", vida: 7, vidaMax: 7, ca: 11, ativo: true },
  { id: "capanga_2", nome: "Capanga 2", vida: 3, vidaMax: 7, ca: 11, ativo: true },
  { id: "lobo", nome: "Lobo Cinzento", vida: 9, vidaMax: 11, ca: 13, ativo: true },
] });

test("a faixa mostra o inimigo que a ação atacou, não o primeiro da lista", () => {
  const alvo = contextoDaCena(mundo(), "Ataco o capanga 2 com a espada").alvo;
  assert.deepEqual([alvo.nome, alvo.vida, alvo.ca], ["Capanga 2", 3, 11]);
  assert.equal(contextoDaCena(mundo(), "Golpeio o LOBO de novo").alvo.nome, "Lobo Cinzento");
});

test("sem inimigo citado, a faixa fica no primeiro vivo (o mesmo do servidor)", () => {
  assert.equal(contextoDaCena(mundo(), "Defendo-me").alvo.nome, "Capanga 1");
  const semPrimeiro = mundo();
  semPrimeiro.inimigos[0].vida = 0;
  assert.equal(contextoDaCena(semPrimeiro, "Ataco o capanga 1").alvo.nome, "Capanga 2");
});
