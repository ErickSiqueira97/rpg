// Cartão 212 (veredito do Quati na mesa): com dois inimigos na luta, o jogador passa a atacar o segundo e a faixa
// "Alvo" do topo seguia no primeiro, com o PV parado dele. E a caixa "Em combate" escondia sempre o 1º da lista: com a
// faixa no 2º, o 2º aparecia duas vezes (faixa e caixa) e o 1º sumia dos dois lugares. A regra única (alvoDaCena,
// static/app.js) escolhe o alvo pela ação, como o servidor (app/engine/acao_fontes._pick_target), e a faixa e o cartão
// escondido usam a MESMA escolha.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { criarDocumento } from "./dom-minimo.mjs";

const app = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const grupo = await readFile(new URL("../../static/grupo.js", import.meta.url), "utf8");
const trecho = (fonte, inicio) => {
  const i = fonte.indexOf(inicio);
  assert.ok(i >= 0, "não achei: " + inicio);
  return fonte.slice(i, fonte.indexOf("\n}\n", i) + 3);
};
const funcao = (nome, deps = [], valores = []) =>
  new Function(...deps, trecho(app, "function " + nome + "(") + "return " + nome + ";")(...valores);

const inimigosEmCombate = funcao("inimigosEmCombate");
const alvoDaCena = funcao("alvoDaCena");
const contextoDaCena = funcao("contextoDaCena", ["window", "missaoEncerrada", "inimigosEmCombate", "nomeCondicao", "alvoDaCena"],
  [{ rpgHudMissao: { npcEmConversa: () => null } }, () => false, inimigosEmCombate, (_a, c) => c, alvoDaCena]);

const mundo = (extra = {}) => ({ npcs: [], inimigos: [
  { id: "capanga_1", nome: "Capanga 1", vida: 7, vidaMax: 7, ca: 11, ativo: true },
  { id: "capanga_2", nome: "Capanga 2", vida: 3, vidaMax: 7, ca: 11, ativo: true },
  { id: "lobo_cinzento", nome: "Lobo Cinzento", vida: 9, vidaMax: 11, ca: 13, ativo: true },
], ...extra });

// O bloco "Em combate" de verdade (desenharCombate do app.js) num DOM mínimo; o resto da casa entra como dublê.
function caixaDeCombate(m, acao) {
  const document = criarDocumento();
  const desenhar = funcao("desenharCombate",
    ["document", "window", "inimigosEmCombate", "caidosNestaAcao", "danosDoDesenho", "recursosDoTurno", "estadoDoInimigo",
      "barraPequena", "nomeCondicao", "blocoIniciativa", "chaveDoInimigo", "alvoDaCena"],
    [document, {}, inimigosEmCombate, () => [], () => new Map(), () => null, () => ({ id: "ferido" }),
      () => document.createElement("span"), (_a, c) => c, () => null, (i) => i.nome, alvoDaCena]);
  const caixa = document.createElement("div");
  desenhar(caixa, m, inimigosEmCombate(m), null, acao);
  return caixa.querySelectorAll(".cena-inimigo").map((c) => ({
    nome: c.querySelector(".cena-inimigo-nome").textContent, alvo: c.dataset.alvo != null }));
}

test("a faixa mostra o inimigo que a ação atacou, não o primeiro da lista", () => {
  const alvo = contextoDaCena(mundo(), "Ataco o capanga 2 com a espada").alvo;
  assert.deepEqual([alvo.nome, alvo.vida, alvo.ca], ["Capanga 2", 3, 11]);
  // Uma palavra do nome basta, sem acento e sem caixa.
  assert.equal(contextoDaCena(mundo(), "Golpeio o LOBO de novo").alvo.nome, "Lobo Cinzento");
});

test("sem nome na ação, vale o inimigo que o último golpe acertou (a chave do servidor)", () => {
  const m = mundo({ ultimaRolagem: { tipo: "ataque", resultado: "sucesso", alvoChave: "capanga_2" } });
  assert.equal(contextoDaCena(m, "Ataco de novo").alvo.nome, "Capanga 2");
  // Golpes múltiplos: a chave vem no primeiro golpe.
  const extra = mundo({ ultimaRolagem: { tipo: "ataque", golpes: [{ alvoChave: "lobo_cinzento" }] } });
  assert.equal(alvoDaCena(extra, inimigosEmCombate(extra), "").nome, "Lobo Cinzento");
  // O nome escrito na ação vence a rolagem antiga.
  assert.equal(contextoDaCena(m, "Ataco o capanga 1").alvo.nome, "Capanga 1");
});

test("sem inimigo citado nem golpe, fica o primeiro vivo (o mesmo do servidor)", () => {
  assert.equal(contextoDaCena(mundo(), "Defendo-me").alvo.nome, "Capanga 1");
  const semPrimeiro = mundo();
  semPrimeiro.inimigos[0].vida = 0;
  assert.equal(contextoDaCena(semPrimeiro, "Ataco o capanga 1").alvo.nome, "Capanga 2");
  // A chave de quem já caiu não segura a faixa.
  semPrimeiro.ultimaRolagem = { alvoChave: "capanga_1" };
  assert.equal(contextoDaCena(semPrimeiro, "").alvo.nome, "Capanga 2");
});

test("a caixa esconde o MESMO inimigo da faixa: nenhum aparece duas vezes, nenhum some", () => {
  for (const [acao, extra] of [["Ataco o capanga 2", {}], ["Golpeio o lobo", {}], ["Ataco de novo", { ultimaRolagem: { alvoChave: "capanga_2" } }], ["", {}]]) {
    const m = mundo(extra);
    const faixa = contextoDaCena(m, acao).alvo.nome;
    const cartoes = caixaDeCombate(m, acao);
    assert.deepEqual(cartoes.filter((c) => c.alvo).map((c) => c.nome), [faixa], `ação «${acao}»`);
    assert.deepEqual(cartoes.map((c) => c.nome), ["Capanga 1", "Capanga 2", "Lobo Cinzento"], "todos os inimigos seguem na caixa");
  }
});

test("solo e mesa passam ao bloco de combate a mesma ação que escolhe a faixa", () => {
  assert.match(app, /desenharCombate\(combate, mundo, inimigos, null, ultimaAcaoSolo\);/);
  assert.match(app, /hud\.contexto\(contextoDaCena\(mundo, ultimaAcaoSolo\)\);/);
  assert.match(grupo, /window\.rpgDesenharCombate\(host, d\.meuMundo, undefined, ordem, minhaUltimaAcao\(d\)\);/);
  assert.match(grupo, /window\.rpgContextoDaCena\(mundo, minhaUltimaAcao\(d\), ordemDaMesa\(d\)\)/);
});
