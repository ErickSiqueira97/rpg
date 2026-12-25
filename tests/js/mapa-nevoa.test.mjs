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
  assert.equal(alvo.querySelector(".mp-lista"), null, "sem 'Ver como lista' (21/12): os pontos sob a névoa são os losangos numerados na carta");
  ponto("obj-b").dispatch("click");
  assert.match(alvo.querySelector(".mp-painel").textContent, /Terra incógnita 1.*A névoa abre conforme você explora/);
});

// Cartão 167 (141-A8): a névoa se explica na própria tela, sem precisar achar e tocar um losango coberto. Com véu, a
// dica do painel diz o que é a névoa; sem véu (tudo explorado, saga), a dica volta a ser só a do toque.
test("com véu, a dica do painel explica a névoa; sem véu, fica só a dica do toque", () => {
  const { alvo, mapa, ponto } = montar(dados({ raio: 120 }, DOIS));
  const dica = () => alvo.querySelector(".mp-painel .mp-dica");
  assert.match(dica().textContent, /ainda não explorou fica sob a névoa e se abre conforme você avança/);
  assert.match(dica().textContent, /Toque num ponto do mapa/);
  ponto("obj-b").dispatch("click");
  ponto("obj-b").dispatch("click"); // tocar de novo desmarca: a dica volta com a explicação
  assert.match(dica().textContent, /sob a névoa/);
  mapa.atualizar(alvo, dados(null, [no("obj-b", "objetivo", "Galeria", "pendente", 650, { visitado: true })]));
  assert.equal(dica().textContent, "Toque num ponto do mapa para ver onde fica e o que falta fazer.");
});

test("ao revelar, o redesenho tira a névoa; sem o campo nevoa (saga) não há véu", () => {
  const { alvo, mapa, ponto } = montar(dados({ raio: 120 }, DOIS));
  mapa.atualizar(alvo, dados(null, [no("obj-b", "objetivo", "Galeria", "pendente", 650, { visitado: true }), no("obj-c", "objetivo", "Topo", "pendente", 900, { visitado: true })]));
  assert.equal(alvo.querySelector(".mp-veu"), null);
  assert.match(ponto("obj-b").querySelector(".mp-rotulo").textContent, /Galeria/);
});

// Névoa densa (docs/fases/fase-nevoa-densa.md): o inexplorado fica escondido, não só velado.
const caminhos = (alvo) => alvo.querySelectorAll(".mp-aresta").map((l) => l.getAttribute("x2") + ":" + l.getAttribute("data-estado"));
const comRotaFutura = (nevoa, extras) => {
  const d = dados(nevoa, extras);
  d.arestas.push({ de: "obj-a", para: "obj-b", tipo: "progresso", estado: "fechada" }, { de: "obj-b", para: "obj-c", tipo: "progresso", estado: "fechada" });
  return d;
};

test("com véu, o caminho fechado até um ponto sob a névoa não se desenha; o aberto segue", () => {
  const { alvo } = montar(comRotaFutura({ raio: 120 }, DOIS));
  assert.deepEqual(caminhos(alvo), ["400:aberta"]);
});

test("com véu, o caminho fechado entre pontos já revelados segue desenhado", () => {
  const revelados = [no("obj-b", "objetivo", "Galeria", "pendente", 650, { visitado: true }), coberto("obj-c", 1, 900)];
  const { alvo } = montar(comRotaFutura({ raio: 120 }, revelados));
  assert.deepEqual(caminhos(alvo), ["400:aberta", "650:fechada"]);
});

test("sem véu (saga, mapa-múndi), caminho fechado, rumor e pista seguem como informação", () => {
  const d = comRotaFutura(null, DOIS);
  d.arestas.push({ de: "entrada", para: "obj-c", tipo: "pista", estado: "rumor" });
  const { alvo } = montar(d);
  assert.deepEqual(caminhos(alvo), ["400:aberta", "650:fechada", "900:fechada", "900:rumor"]);
});

test("o véu é o mesmo papel, quase opaco: o desenho sob ele não se lê", async () => {
  const fs = await import("node:fs");
  const css = fs.readFileSync(new URL("../../static/mapa.css", import.meta.url), "utf8");
  const regra = css.match(/\.mp-veu\s*\{([^}]*)\}/)[1];
  assert.match(regra, /fill:\s*var\(--mp-papel\)/);
  const opacidade = Number(regra.match(/opacity:\s*([\d.]+)/)[1]);
  assert.ok(opacidade >= 0.98 && opacidade <= 1, "opacidade do véu: " + opacidade);
});

test("prévia da janela de Aventuras (só leitura): véu próprio em cada mapa da página, máscara no mesmo SVG", () => {
  // 21/12: a prévia nasce sob a névoa, como o começo da missão. Duas prévias na mesma página (as noites de uma campanha)
  // não podem dividir a máscara nem o degradê: cada véu aponta para a máscara do próprio SVG.
  const { window, document } = montarTela(require, ["../../static/mapa.js"]);
  window.matchMedia = () => ({ matches: false, addEventListener() {} });
  const previas = [0, 1].map(() => {
    const alvo = document.createElement("div");
    document.body.append(alvo);
    const d = dados({ raio: 90 }, DOIS);
    d.nos = d.nos.filter((n) => n.tipo !== "jogador");
    window.rpgMapa.montar({ alvo, dados: d, somenteLeitura: true, reduzirMovimento: true });
    return alvo;
  });
  const ids = previas.map((alvo) => {
    const veu = alvo.querySelector(".mp-veu");
    assert.ok(veu, "a prévia desenha o véu");
    const id = veu.getAttribute("mask").slice(5, -1);
    const mascara = alvo.querySelectorAll("mask").find((m) => m.getAttribute("id") === id);
    assert.ok(mascara, "a máscara do véu mora no mesmo SVG");
    assert.ok(alvo.querySelectorAll("radialGradient").some((g) => g.getAttribute("id") === id + "-g"));
    assert.equal(alvo.querySelectorAll(".mp-bruma").length, 2);
    return id;
  });
  assert.notEqual(ids[0], ids[1]);
});

// Revelação do mapa (mesa do Krampus, docs/fases/fase-krampus-mapa-plug.md): o servidor manda clareiras extras no véu
// quando a figura aparece na arte nova; a névoa se abre ali, além das clareiras dos pontos.
test("clareira da revelação abre a névoa onde o servidor mandar; sem ela, só as clareiras dos pontos", () => {
  const { alvo } = montar(dados({ raio: 120, clareiras: [{ x: 757, y: 142, raio: 150 }] }, DOIS));
  const circulos = alvo.querySelectorAll("mask circle").map((c) => [c.getAttribute("cx"), c.getAttribute("cy"), Number(c.getAttribute("r"))]);
  assert.deepEqual(circulos.at(-1), ["757", "142", 150]);
  assert.equal(circulos.length, 3);
  const { alvo: semRevelacao } = montar(dados({ raio: 120 }, DOIS));
  assert.equal(semRevelacao.querySelectorAll("mask circle").length, 2);
});
