// Cartão 424 (QA): "Rankings com as ligas vazias em produção". Sem RPG_LIGA_INICIO no servidor não há temporada, e
// /api/rankings/ligas manda as 7 ligas com 0 jogadores. A escada mostrava "0 jogadores nesta liga" em cada degrau e o
// Trono com "0 de 10 cadeiras ocupadas" e as 10 cadeiras apagadas: lia como ligas vazias, não como liga que ainda não
// começou. Sem temporada, cada degrau fica no nome e na regra; com temporada, a contagem volta.
import { test } from "node:test";
import assert from "node:assert/strict";
import { criarDocumento } from "./dom-minimo.mjs";
import { escadaLigas } from "../../static/rankings.js";

const LIGAS = ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas"].map((id, i) => ({
  id, nome: "Liga " + id, divisoes: i < 5 ? ["III", "II", "I"] : [], fragmentosPorDivisao: i < 5 ? 2 + i : null, jogadores: 0,
  voceEsta: false, derrotaNaoTira: id === "recruta", recompensa: null,
})).concat([{ id: "trono", nome: "Trono Vazio", divisoes: [], fragmentosPorDivisao: null, jogadores: 0, vagas: 10,
  voceEsta: false, nomes: [], recompensa: { banner: "Trono Vazio" } }]);

function desenhar(ligas) {
  globalThis.document = criarDocumento();
  globalThis.window = globalThis.window || {};
  const host = document.createElement("div");
  escadaLigas(host, ligas);
  return host;
}

const textos = (host) => host.querySelectorAll(".rk-liga-linha").map((p) => p.textContent);

test("424: sem temporada, a escada não conta jogadores nem mostra as cadeiras apagadas do Trono", () => {
  const host = desenhar({ temporada: null, ligas: LIGAS });
  assert.equal(host.querySelectorAll(".rk-degrau").length, 7, "as 7 ligas continuam na escada");
  const linhas = textos(host);
  assert.ok(linhas.length >= 7, "cada degrau mantém a regra");
  assert.ok(linhas.every((t) => !/jogador|cadeiras ocupadas/.test(t)), linhas.join(" | "));
  assert.ok(linhas.includes("2 Fragmentos por divisão"));
  assert.ok(linhas.includes("Os 10 primeiros das Lendas Vivas"));
  assert.equal(host.querySelector(".rk-assentos"), null);
});

test("424: com a temporada aberta, a contagem e as cadeiras do Trono voltam", () => {
  const host = desenhar({ temporada: { id: "temporada-1" }, ligas: LIGAS.map((c) => (c.id === "recruta" ? { ...c, jogadores: 3 } : c)) });
  const linhas = textos(host);
  assert.ok(linhas.includes("3 jogadores nesta liga"), linhas.join(" | "));
  assert.ok(linhas.includes("0 de 10 cadeiras ocupadas"));
  assert.ok(host.querySelector(".rk-assentos"));
});
