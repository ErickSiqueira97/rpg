// Fase 1d (telas): rank com o mesmo nome em todas as telas, botão Ficha do hub e pós-partida só no fim da partida.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";
import { textoDoChip, valorDaLinha } from "../../static/rankings.js";

const require = createRequire(import.meta.url);
const ler = (arquivo) => readFileSync(new URL("../../static/" + arquivo, import.meta.url), "utf8");

test("bug 4: o chip da liga, a linha do ranking e a pílula do hub usam o mesmo nome (posicaoNome)", () => {
  for (const nome of ["Recruta da Guilda III", "Recruta da Guilda II", "Andarilho da Bruma I", "Guardião das Fendas II"]) {
    const l = { liga: nome.split(" ")[0].toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""), posicaoNome: nome, fragmentos: 1 };
    assert.equal(textoDoChip(l), nome);
    assert.equal(valorDaLinha("liga", l), nome);
  }
  // Nenhum formatador curto de liga sobrou no front ("Recruta III").
  for (const arquivo of ["rankings.js", "rankings-entrada.js", "duelos.js", "pos-partida.js"]) {
    assert.ok(!ler(arquivo).includes("LIGA_CURTA"), arquivo);
  }
  assert.match(ler("rankings-entrada.js"), /pilula\.textContent = liga\.posicaoNome/);
});

test("bug 5: o botão Ficha do hub abre a ficha privada do herói, não o perfil público", () => {
  const js = ler("app.js");
  const i = js.indexOf('querySelector("#hub-perfil").addEventListener');
  assert.ok(i > 0);
  const bloco = js.slice(i, js.indexOf("});", i));
  assert.ok(bloco.includes("rpgFichaAventura("), bloco);
  assert.ok(!bloco.includes("perfilPersonagem"), bloco);
  // O perfil público continua alcançável pelo painel de Rankings.
  assert.ok(ler("rankings.js").includes("export function abrirPerfil") || ler("rankings.js").includes("export async function abrirPerfil"));
});

function montarEntrada() {
  const { window, document } = montarTela(require, []);
  const faixa = document.createElement("div"); faixa.id = "guilda-faixa";
  const pilula = document.createElement("button"); pilula.id = "hub-liga";
  document.body.append(faixa, pilula);
  const chamadas = [];
  const observadores = [];
  globalThis.IntersectionObserver = class { constructor(fn) { this.fn = fn; observadores.push(this); } observe() {} };
  globalThis.MutationObserver = class { observe() {} };
  globalThis.api = (url) => { chamadas.push(url); return new Promise(() => {}); };
  delete require.cache[require.resolve("../../static/rankings-entrada.js")];
  require("../../static/rankings-entrada.js");
  return { window, chamadas, observadores };
}

test("bug 8: a faixa do hub aparecer (ao fechar a ficha) não abre o pós-partida residual", () => {
  const { window, chamadas, observadores } = montarEntrada();
  observadores.forEach((o) => o.fn([{ isIntersecting: true }]));
  assert.deepEqual(chamadas, ["/api/rankings/eu"]);
  // No fim da partida, a tela do duelo pede o pós-partida.
  window.rpgRankings.posPartida();
  assert.deepEqual(chamadas, ["/api/rankings/eu", "/api/rankings/pos-partida"]);
  delete globalThis.api; delete globalThis.IntersectionObserver; delete globalThis.MutationObserver;
});

test("bug 8: o fim do duelo pede o pós-partida uma vez por duelo, não a cada redesenho", () => {
  const js = ler("duelo-tela.js");
  const i = js.indexOf("function renderizarFimDuelo");
  const bloco = js.slice(i, js.indexOf("\n  }\n", i));
  assert.match(bloco, /!posPartidaMostrado\.has\(d\.id\)/);
  assert.match(bloco, /posPartidaMostrado\.add\(d\.id\)/);
});
