// Cartão 386 (auditoria 108, F10 · Duelos e Ligas) nos Rankings:
//  - R58: as ligas numa escada vertical (Trono em cima, Recruta embaixo), sem carrossel de 7 pontos de 23 px;
//  - R59: abas e recortes numa faixa de uma linha que rola para o lado (antes, grade 3+3+1 com "Torre" sozinha);
//  - R60: a liga não é mais um cartão (caixa, sombra, fundo) dentro do painel: cada degrau é uma linha plana.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { criarDocumento } from "./dom-minimo.mjs";
import { escadaLigas, mostrarNaFaixa } from "../../static/rankings.js";

const css = readFileSync(new URL("../../static/rankings.css", import.meta.url), "utf8");
const js = readFileSync(new URL("../../static/rankings.js", import.meta.url), "utf8");
const semComentario = css.replace(/\/\*[^]*?\*\//g, "");
const regras = (seletor) => [...semComentario.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
  .filter(([, s]) => s.split(",").map((x) => x.trim()).includes(seletor)).map(([, , corpo]) => corpo).join(";");

const LIGAS = ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas"].map((id, i) => ({
  id, nome: "Liga " + id, divisoes: i < 5 ? ["III", "II", "I"] : [], fragmentosPorDivisao: i < 5 ? 2 + i : null, jogadores: i,
  voceEsta: id === "recruta", derrotaNaoTira: id === "recruta", recompensa: null,
})).concat([{ id: "trono", nome: "Trono Vazio", divisoes: [], fragmentosPorDivisao: null, jogadores: 0, vagas: 10, voceEsta: false, nomes: [], recompensa: null }]);

test("386 R58: a escada lista as 7 ligas de cima (Trono) para baixo (Recruta), sem carrossel", () => {
  globalThis.document = criarDocumento();
  globalThis.window = globalThis.window || {};
  const host = document.createElement("div");
  escadaLigas(host, { temporada: { id: "temporada-1" }, ligas: LIGAS });
  const escada = host.querySelector(".rk-escada");
  assert.ok(escada, "a escada é uma lista ordenada");
  assert.equal(escada.tagName, "OL");
  const degraus = escada.querySelectorAll(".rk-degrau");
  assert.equal(degraus.length, 7);
  assert.deepEqual(degraus.map((d) => d.querySelector(".rk-liga-carta").dataset.liga),
    ["trono", "lendas", "mestre", "veterano", "guardiao", "andarilho", "recruta"]);
  assert.equal(degraus.filter((d) => "atual" in d.dataset).length, 1);
  assert.equal(host.querySelector(".carrossel"), null);
  assert.doesNotMatch(js, /rpgCarrossel\.montar|carrosselLigas/);
});

test("386 R58/R60: nenhum resto do carrossel nem do cartão em caixa no CSS dos Rankings", () => {
  assert.doesNotMatch(css, /\.carrossel|data-grade/);
  const carta = regras(".rk-liga-carta");
  assert.match(carta, /border: 0/);
  assert.match(carta, /background: none/);
  assert.match(carta, /box-shadow: none/);
  assert.match(carta, /border-radius: 0/);
  assert.match(carta, /min-height: var\(--toque\)/, "cada degrau tem pelo menos a altura de toque");
  // A sua liga: traço simples de ouro (Regra do Dourado), sem caixa.
  assert.match(regras(".rk-liga-carta[data-atual]"), /border-left-color: var\(--ouro\)/);
  assert.doesNotMatch(regras(".rk-liga-carta[data-atual]"), /border: 2px/);
});

test("386 R59: abas e recortes rolam numa linha só, sem grade 3+3+1", () => {
  const faixa = regras(".rk-abas");
  assert.equal(faixa, regras(".rk-recortes"));
  for (const exigido of ["display: flex", "flex-wrap: nowrap", "overflow-x: auto"]) assert.ok(faixa.includes(exigido), exigido);
  assert.match(regras(".rk-abas > *"), /flex: 0 0 auto; white-space: nowrap/);
  assert.doesNotMatch(css, /\.rk-abas[^{]*\{[^}]*grid-template-columns/);
  assert.doesNotMatch(css, /nth-child\(3n \+ 1\)/);
  assert.doesNotMatch(css, /\.rk-recortes[^{]*\{[^}]*flex-wrap: wrap/);
});

test("386 R59: a escolhida entra à vista rolando só a faixa", () => {
  const caixa = (left, right) => ({ getBoundingClientRect: () => ({ left, right }) });
  const faixa = { scrollLeft: 0, getBoundingClientRect: () => ({ left: 0, right: 320 }) };
  mostrarNaFaixa(faixa, caixa(330, 400));
  assert.equal(faixa.scrollLeft, 88);
  faixa.scrollLeft = 200;
  mostrarNaFaixa(faixa, caixa(-40, 30));
  assert.equal(faixa.scrollLeft, 152);
  mostrarNaFaixa(faixa, caixa(10, 100));  // já à vista: não mexe
  assert.equal(faixa.scrollLeft, 152);
  assert.doesNotThrow(() => mostrarNaFaixa(faixa, null));
});
