import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
function placar(f) {
  const { window } = montarTela(createRequire(import.meta.url), ["../../static/arte.js", "../../static/arte-ia.js", "../../static/retrato.js"]);
  const funcao = (nome) => fonte.match(new RegExp("function " + nome + "\\([^]*?\\n  }"))[0];
  let perfil;
  window.rpgDuelos = { perfil: (p) => { perfil = p; } };
  const lado = new Function("rpgRetrato", funcao("el") + "\nreturn " + funcao("lado"))(window.rpgRetrato);
  const painel = lado({ vida: 10, vidaMax: 12, ...f }, false);
  const botao = painel.querySelector(".placar-retrato");
  return { painel, botao, perfil: () => perfil };
}

test("383: o placar anuncia a heroína, a conta fica só na ação de abrir o perfil", () => {
  const { painel, botao, perfil } = placar({ usuario: "conta123", nome: "Lia", racaId: "humano", corpo: "feminino" });
  assert.equal(botao.getAttribute("aria-label"), "Ver o perfil de Lia");
  assert.equal(painel.querySelector(".placar-quem").textContent, "Oponente");
  assert.equal(painel.querySelector(".placar-nome").textContent, "Lia");
  assert.match(botao.querySelector("image").getAttribute("href"), /humano-feminino-192/);
  botao.click();
  assert.equal(perfil(), "conta123");
});

test("386: o instrutor não oferece um perfil inexistente", () => {
  const { botao } = placar({ nome: "Instrutor", usuario: null });
  assert.equal(botao.disabled, true);
  assert.equal(botao.getAttribute("aria-label"), "Retrato de Instrutor");
  assert.ok(botao.querySelector("svg"));
});
