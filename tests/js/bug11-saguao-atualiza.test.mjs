// Bug 11 do playtest de 15/12: voltar da partida mostrou o herói com nível 1 e XP 60/300 até recarregar a página.
// "Voltar à cidade" da missão já recarregava os cartões; o duelo e a campanha em grupo voltavam ao saguão sem isso.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = (nome) => readFileSync(new URL(`../../static/${nome}`, import.meta.url), "utf8");

function corpoDoClique(codigo, seletor) {
  const inicio = codigo.indexOf(`$("${seletor}").addEventListener("click"`);
  assert.ok(inicio >= 0, `sem o clique de ${seletor}`);
  return codigo.slice(inicio, codigo.indexOf("\n  });", inicio));
}

test("bug 11: o saguão sabe se atualizar (cartões e cidade)", () => {
  const app = fonte("app.js");
  assert.match(app, /window\.atualizarSaguao = \(\) => carregarFichas\(\)\.then\(carregarCidade\)/);
});

test("bug 11: voltar do duelo atualiza o saguão", () => {
  assert.match(corpoDoClique(fonte("duelo-tela.js"), "#duelo-voltar"), /atualizarSaguao\(\)/);
});

test("bug 11: voltar da campanha em grupo atualiza o saguão", () => {
  assert.match(corpoDoClique(fonte("grupo.js"), "#grupo-voltar"), /atualizarSaguao\(\)/);
});
