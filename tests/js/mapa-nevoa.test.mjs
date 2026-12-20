// Névoa de exploração (static/mapa.js): o véu fica abaixo dos caminhos e dos rótulos, do tamanho da carta; o ponto
// coberto vira o losango numerado, sem nome na carta, e a lista junta os cobertos num item só.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela, Elemento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
Elemento.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; };
Elemento.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
Object.defineProperty(Elemento.prototype, "clientWidth", { get() { return 0; }, configurable: true });

const no = (id, tipo, titulo, estado, x, extra = {}) => ({ id, tipo, titulo, subtitulo: titulo, x, y: 300, estado, icone: tipo, objetivos: [], ...extra });
const coberto = (id, n, x) => no(id, "objetivo", "Terra incógnita " + n, "pendente", x, { icone: "nevoa", subtitulo: "Sob a névoa", rotuloEstado: "Inexplorado" });
function dados(nevoa, extras) {
  return {
    tipo: "missao", titulo: "O sinal do farol", lugar: "Porto", coord: { largura: 1000, altura: 700 }, nevoa, leyenda: [],
    arestas: [{ de: "entrada", para: "obj-a", tipo: "progresso", estado: "aberta" }],
    nos: [no("entrada", "local", "Cais", "pendente", 100, { visitado: true }), no("obj-a", "objetivo", "Investigar", "disponivel", 400), ...extras,
      no("jogador", "jogador", "Você está aqui", "atual", 100)],
  };
}
function montar(d) {
  const { window, document } = montarTela(require, ["../../static/mapa.js"]);
  window.matchMedia = () => ({ matches: false, addEventListener() {} });
  const alvo = document.createElement("section");
  document.body.append(alvo);
  window.rpgMapa.montar({ alvo, dados: d, onAcao() {} });
  return { alvo, mapa: window.rpgMapa, ponto: (id) => alvo.querySelectorAll("g").find((g) => g.getAttribute("data-id") === id) };
}
const DOIS = [coberto("obj-b", 1, 650), coberto("obj-c", 2, 900)];

test("o véu cobre a carta inteira, abaixo dos caminhos, dos pontos e de 'Você está aqui'", () => {
  const { alvo } = montar(dados({ raio: 120 }, DOIS));
  const veu = alvo.querySelector(".mp-veu");
  assert.deepEqual(["x", "y", "width", "height"].map((k) => veu.getAttribute(k)), ["0", "0", "1000", "700"]);
  const camadas = alvo.querySelector(".mp-svg").children.map((c) => c.className);
  assert.ok(camadas.indexOf("mp-camada-regiao") > camadas.indexOf("mp-camada-fundo"));
  for (const acima of ["aresta", "no", "objetivo", "jogador"]) assert.ok(camadas.indexOf("mp-camada-regiao") < camadas.indexOf("mp-camada-" + acima), acima);
  // Clareira só nos pontos revelados: a partida (inteira) e o próximo objetivo (menor).
  assert.deepEqual(alvo.querySelectorAll("mask circle").map((c) => [c.getAttribute("cx"), Number(c.getAttribute("r"))]), [["100", 120], ["400", 84]]);
  assert.equal(alvo.querySelectorAll(".mp-bruma").length, 2);
});

test("ponto coberto: losango numerado, sem nome na carta; o próximo objetivo mantém o rótulo", () => {
  const { alvo, ponto } = montar(dados({ raio: 120 }, DOIS));
  assert.equal(ponto("obj-b").querySelector(".mp-rotulo"), null);
  assert.ok(ponto("obj-b").querySelector(".mp-losango"));
  assert.equal(ponto("obj-c").querySelector(".mp-num").textContent, "2");
  assert.match(ponto("obj-a").querySelector(".mp-rotulo").textContent, /Investigar/);
  assert.match(ponto("entrada").querySelector(".mp-rotulo").textContent, /Cais/);
  assert.match(alvo.querySelector(".mp-lista").textContent, /2 regiões ainda inexploradas/);
  ponto("obj-b").dispatch("click");
  assert.match(alvo.querySelector(".mp-painel").textContent, /Terra incógnita 1.*A névoa abre conforme você explora/);
});

test("ao revelar, o redesenho tira a névoa; sem o campo nevoa (saga) não há véu", () => {
  const { alvo, mapa, ponto } = montar(dados({ raio: 120 }, DOIS));
  mapa.atualizar(alvo, dados(null, [no("obj-b", "objetivo", "Galeria", "pendente", 650, { visitado: true }), no("obj-c", "objetivo", "Topo", "pendente", 900, { visitado: true })]));
  assert.equal(alvo.querySelector(".mp-veu"), null);
  assert.match(ponto("obj-b").querySelector(".mp-rotulo").textContent, /Galeria/);
});
