// Cartão 293 (Caju no Horto Borrado, 27/12): o anúncio de PV vale só para o turno em que o PV mudou; o reset do
// narrador e a falha da voz do servidor não aparecem para o jogador; o "N feitos" do Diário não gruda no título.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const app = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");

test("o 'Você perdeu 3 PV' sai da tela: o turno seguinte, que só fere o inimigo, não o herda", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { window, document } = montarTela(require, ["../../static/hud-missao.js"]);
  document.querySelector = (sel) => document.body.querySelector(sel); // o DOM mínimo só busca a partir de um elemento
  const proto = Object.getPrototypeOf(document.body);
  const todos = proto.querySelectorAll;
  proto.querySelectorAll = function (sel) { return todos.call(this, sel.replace(/#([\w-]+)/g, '[id="$1"]')); };
  proto.after = function (no) { const p = this.parentNode; p.childNodes.splice(p.childNodes.indexOf(this) + 1, 0, ...p._adotar([no])); };
  const hud = window.rpgHudMissao;
  hud.atualizar({ chave: "solo:1", vida: 12, vidaMax: 12, xp: 0 });
  hud.atualizar({ chave: "solo:1", vida: 9, vidaMax: 12, xp: 0 });
  const anuncio = document.querySelector("#hud-anuncio");
  assert.equal(anuncio.textContent, "Você perdeu 3 PV.");
  hud.atualizar({ chave: "solo:1", vida: 9, vidaMax: 12, xp: 0 }); // o mesmo turno redesenha: o anúncio fica
  assert.equal(anuncio.textContent, "Você perdeu 3 PV.");
  t.mock.timers.tick(5000);
  assert.equal(anuncio.textContent, "");
});

test("o reset do narrador volta à espera comum, sem 'perdeu o fio'", () => {
  assert.ok(!app.includes("perdeu o fio e recomeça"));
  // Cartão 290 (parte 2): o reset vira o estado de recuperação ("O narrador está pensando…"), não prosa.
  assert.match(app, /event === "troca" && data\.rascunho\) \{[^}]*mostrarRecuperacao\(atual\);/);
  assert.ok(app.includes('const TEXTO_RECUPERACAO = "O narrador está pensando…";'));
});

test("o 'N feitos' do Diário entra com espaço no texto do título", () => {
  assert.ok(app.includes('tituloAbertos.append(" ", Object.assign(document.createElement("span"), { className: "diario-feitos"'));
});

test("a folha de baixo do celular para embaixo da fileira Missão · Mochila · Árvore · Diário", () => {
  // Em 360×640 a folha (85dvh + padding fora da conta) subia até 71 px e cobria a fileira (64–118 px).
  const css = readFileSync(new URL("../../static/ux.css", import.meta.url), "utf8");
  const hud = readFileSync(new URL("../../static/hud-missao.js", import.meta.url), "utf8");
  assert.match(css, /\.tela-jogo \.coluna-painel \{\s*position: fixed;[^}]*box-sizing: border-box; max-height: calc\(100dvh - var\(--folhas-fim, 15dvh\)\);/);
  assert.ok(hud.includes('coluna.parentElement.style.setProperty("--folhas-fim", Math.round(folhas.getBoundingClientRect().bottom) + "px")'));
});
