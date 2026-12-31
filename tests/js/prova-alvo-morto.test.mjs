// Print do Erick (27/12, produção): na Prova da Guilda, depois de aguentar as rodadas, o servidor tira o Boneco de
// Aferição da luta (ativo: false, recuou: true, ferido 9/20), mas a tela o ressuscitava: faixa "Alvo" no topo e
// "Atacar o Boneco de Aferição" / "Técnica" / "Esconder-me" nas sugestões. A regra "ferido = em combate" ignorava o
// recuou que o servidor usa (app/engine/acao_comum._active_enemy). O estado abaixo é o que app/engine/prova.depois grava
// (tests/test_prova_alvo_morto.py confere esse contrato do lado do servidor).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const trecho = (fonte, inicio) => {
  const i = fonte.indexOf(inicio);
  assert.ok(i >= 0, "não achei: " + inicio);
  return fonte.slice(i, fonte.indexOf("\n}\n", i) + 3);
};
const inimigosEmCombate = new Function(trecho(app, "function inimigosEmCombate(") + "return inimigosEmCombate;")();

const bonecoQueTravou = () => ({ id: "boneco_afericao", nome: "Boneco de Aferição", vida: 9, vidaMax: 20, ca: 12,
  ativo: false, recuou: true, final: true, naoLetal: true });
const mundoNaDecisao = () => ({ roteiroId: "prova-da-guilda", prova: { etapa: "decisao" }, inimigos: [bonecoQueTravou()],
  local: "Corredor do poço", npcs: [] });

test("prova superada: o boneco que recuou, mesmo ferido, não está mais em combate", () => {
  assert.deepEqual(inimigosEmCombate(mundoNaDecisao()), []);
  // A regra antiga continua para quem não recuou: inimigo ferido sem a marca ativo segue na luta (saves antigos).
  const ferido = { ...bonecoQueTravou(), recuou: undefined };
  assert.equal(inimigosEmCombate({ inimigos: [ferido] }).length, 1);
  assert.equal(inimigosEmCombate({ inimigos: [{ ...bonecoQueTravou(), recuou: undefined, ativo: true }] }).length, 1);
});

test("prova superada: sem faixa \"Alvo\" no topo", () => {
  const alvoDaCena = new Function(trecho(app, "function alvoDaCena(") + "return alvoDaCena;")();
  const contextoDaCena = new Function("window", "missaoEncerrada", "inimigosEmCombate", "nomeCondicao", "alvoDaCena",
    trecho(app, "function contextoDaCena(") + "return contextoDaCena;")(
    { rpgHudMissao: { npcEmConversa: () => null } }, () => false, inimigosEmCombate, (_a, c) => c, alvoDaCena);
  assert.equal(contextoDaCena(mundoNaDecisao(), ""), null);
  // Controle: com o boneco ainda na luta, a faixa aparece com ele como alvo.
  const naLuta = { ...mundoNaDecisao(), inimigos: [{ ...bonecoQueTravou(), ativo: true, recuou: undefined }] };
  assert.equal(contextoDaCena(naLuta, "").alvo.nome, "Boneco de Aferição");
});

test("prova superada: a mesa não sugere atacar nem esconder-se do boneco", async () => {
  // Cartão 375: a mesa sugere pelo componente único (static/missao-tela.js), o mesmo do solo.
  const { opcoesDaCena } = await import("../../static/missao-tela.js");
  const rotulos = opcoesDaCena(mundoNaDecisao(), { presenca: { votacao: null } }).opcoes.map((i) => i.rotulo);
  assert.ok(!rotulos.some((r) => /Boneco/.test(r)), rotulos.join(" | "));
});
