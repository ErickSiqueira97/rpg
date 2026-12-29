// Anime.js Onda 1, item 2b: a vitória na ranqueada (static/pos-partida.js). O cartão nasce inteiro no estado do
// servidor (depois); a vitória anima por cima, pelo ajudante (static/animar.js): os Fragmentos contam de antes até
// depois (os dois do servidor), a posição sobe na escada, e a promoção de divisão é a cerimônia do item 2
// (selo → barra → segmentos). Derrota: estado final seco. Toque e movimento reduzido: estado final.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");

Object.defineProperty(Elemento.prototype, "isConnected", {
  configurable: true,
  get() { let no = this; while (no.parentNode) no = no.parentNode; return no.tagName === "BODY"; },
});
Elemento.prototype.getClientRects = function () { return this.isConnected ? [{}] : []; };

const degrau = (posicaoNome, fragmentos, fragmentosPorDivisao = 3, liga = "andarilho") =>
  ({ liga, ligaNome: "Andarilho dos Mundos", posicaoNome, fragmentos, fragmentosPorDivisao });
const VITORIA = { id: 1, origem: "duelo", resultado: "vitoria", fragmentos: 1, escudo: null, subiu: null, caiu: null, protecao: null,
  antes: degrau("Andarilho dos Mundos III", 1), depois: degrau("Andarilho dos Mundos III", 2) };
const PROMOCAO = { ...VITORIA, id: 2, subiu: "divisao", antes: degrau("Andarilho dos Mundos III", 2), depois: degrau("Andarilho dos Mundos II", 0) };
const DERROTA = { ...VITORIA, id: 3, resultado: "derrota", fragmentos: -1, antes: degrau("Andarilho dos Mundos III", 2), depois: degrau("Andarilho dos Mundos III", 1) };
const QUEDA = { ...VITORIA, id: 4, resultado: "derrota", fragmentos: -1, caiu: "divisao", antes: degrau("Andarilho dos Mundos II", 0), depois: degrau("Andarilho dos Mundos III", 2) };
const LENDA = { ...VITORIA, id: 5, antes: degrau("Lendas Vivas", 14, null, "lendas"), depois: degrau("Lendas Vivas", 15, null, "lendas") };
const LIGA = { faltam: 1, proximaPosicao: "Andarilho dos Mundos II", trono: false };

// Uma página de mentira para o módulo (que lê document e window na hora da chamada). ajudante: "falso", "real" ou null.
function pagina({ ajudante = "falso", reduzido = false, anime = null } = {}) {
  const document = criarDocumento();
  document.head = new Elemento(document, "head");
  document.querySelector = (sel) => document.body.querySelector(sel);
  const ouvintes = {};
  document.addEventListener = (tipo, fn) => { ouvintes[tipo] = fn; };
  const window = { matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }), anime, api: () => Promise.resolve({}) };
  const chamadas = { contar: [], sequencia: [], preparar: 0 };
  window.rpgPrepararAnimacao = () => { chamadas.preparar += 1; return Promise.resolve(null); };
  if (ajudante === "falso") {
    window.rpgAnimar = {
      contar: (de, ate, escrever, opcoes) => { escrever(ate); chamadas.contar.push({ de, ate, opcoes, escrever }); return de !== ate; },
      sequencia: (passos, teto) => { chamadas.sequencia.push({ passos, teto }); return true; },
      encerrarTodas() {},
    };
  } else if (ajudante === "real") {
    const ctx = { window, document, matchMedia: window.matchMedia, setTimeout: () => 0, clearTimeout() {} };
    vm.runInNewContext(fonteAnimar, ctx);
  }
  globalThis.document = document;
  globalThis.window = window;
  const corpo = document.createElement("div");
  corpo.className = "pp-corpo";
  document.body.append(corpo);
  return { window, document, corpo, chamadas, ouvintes };
}

const { desenhar, animarVitoria, contagem } = await import("../../static/pos-partida.js");
const texto = (corpo, sel) => (corpo.querySelector(sel) || { textContent: null }).textContent;

test("estado primeiro: a promoção nasce com a posição nova, a barra nova, a frase e o selo, sem ajudante", () => {
  const { corpo } = pagina({ ajudante: null });
  const nos = desenhar(corpo, PROMOCAO, LIGA, 0, 1);
  assert.equal(texto(corpo, "p.pp-posicao"), "Andarilho dos Mundos II"); // o depois do servidor, desde a primeira pintura
  assert.equal(texto(corpo, "span.pp-conta"), "0/3");
  assert.equal(texto(corpo, "p.pp-delta"), "+1 Fragmento");
  assert.equal(nos.selo.hidden, false);
  assert.equal(texto(corpo, "p.pp-selo"), "Subiu para Andarilho dos Mundos II!");
  assert.ok(nos.marca.src.includes("/andarilho-256.webp"));
  assert.ok(!nos.delta.classList.contains("pp-escondido"));
  assert.equal(nos.extras.hidden, true); // vazio (o "faltam" some com o selo)
  assert.equal(animarVitoria(nos, PROMOCAO), false);
});

test("vitória sem trocar de divisão: os Fragmentos contam de antes até depois, os dois do servidor", () => {
  const { corpo, chamadas } = pagina();
  const nos = desenhar(corpo, VITORIA, LIGA, 0, 1);
  assert.equal(texto(corpo, "span.pp-conta"), "2/3");
  assert.equal(animarVitoria(nos, VITORIA), true);
  assert.equal(chamadas.contar.length, 1);
  const [c] = chamadas.contar;
  assert.deepEqual([c.de, c.ate], [1, 2]);
  c.escrever(1);
  assert.equal(texto(corpo, "span.pp-conta"), "1/3");
  c.escrever(2);
  assert.equal(texto(corpo, "span.pp-conta"), "2/3"); // termina no final do servidor
  assert.equal(texto(corpo, "p.pp-delta"), "+1 Fragmento"); // a frase não conta junto
});

test("vitória sem trocar de divisão: a posição sobe na escada (a frase sobe, o segmento novo acende), sem cerimônia", () => {
  const { corpo, chamadas } = pagina();
  const nos = desenhar(corpo, VITORIA, LIGA, 0, 1);
  animarVitoria(nos, VITORIA);
  assert.equal(chamadas.sequencia.length, 1);
  const { passos, teto } = chamadas.sequencia[0];
  assert.equal(passos.length, 2);
  const [frase, segmento] = passos;
  assert.equal(frase.alvos[0], nos.delta);
  assert.ok(frase.params.translateY.from > 0); // sobe até o lugar
  assert.ok(frase.params.opacity.from >= 0.3); // legível desde o primeiro quadro
  const segs = corpo.querySelectorAll("span.pp-pip");
  assert.equal(segmento.alvos[0], segs[1]); // o segundo segmento: o Fragmento que esta vitória trouxe
  assert.ok(segmento.em > frase.em);
  assert.ok(!passos.some((p) => p.alvos.includes(nos.selo))); // sem selo: não há cerimônia
  assert.ok(teto >= segmento.em + segmento.params.duration);
  assert.equal(chamadas.contar[0].opcoes.atraso, segmento.em); // a contagem anda junto do segmento
});

test("Lendas Vivas: o número de Fragmentos de Lenda conta de antes até depois", () => {
  const { corpo, chamadas } = pagina();
  const nos = desenhar(corpo, LENDA, { trono: false }, 0, 1);
  assert.equal(texto(corpo, "span.pp-lenda-num"), "15");
  animarVitoria(nos, LENDA);
  const [c] = chamadas.contar;
  assert.deepEqual([c.de, c.ate], [14, 15]);
  c.escrever(14);
  assert.equal(texto(corpo, "span.pp-lenda-num"), "14");
  assert.equal(chamadas.sequencia[0].passos[1].alvos[0].className, "pp-lenda-num");
});

test("sem o antes que feche com o servidor, o saldo fica parado e conta o +N da frase de 0", () => {
  const { corpo, chamadas } = pagina();
  const velha = { ...VITORIA, antes: degrau("Andarilho dos Mundos III", 0), depois: degrau("Andarilho dos Mundos III", 0) };
  assert.deepEqual(contagem(velha), { alvo: "delta", de: 0, ate: 1 });
  animarVitoria(desenhar(corpo, velha, LIGA, 0, 1), velha);
  const [c] = chamadas.contar;
  c.escrever(0);
  assert.equal(texto(corpo, "p.pp-delta"), "+0 Fragmento");
  assert.equal(texto(corpo, "span.pp-conta"), "0/3"); // o saldo não se mexe
  c.escrever(1);
  assert.equal(texto(corpo, "p.pp-delta"), "+1 Fragmento");
});

test("promoção de divisão: a posição nova sobe já legível e vem a cerimônia completa, selo → barra → segmentos", () => {
  const { corpo, chamadas } = pagina();
  const nos = desenhar(corpo, PROMOCAO, LIGA, 0, 1);
  assert.equal(animarVitoria(nos, PROMOCAO), true);
  assert.equal(chamadas.sequencia.length, 1);
  const { passos, teto } = chamadas.sequencia[0];
  const [frase, posicao, selo, barra, segmentos] = passos;
  assert.equal(frase.alvos[0], nos.delta);
  assert.deepEqual(posicao.alvos, [nos.marca, nos.nome]);
  assert.ok(posicao.params.translateY.from > 0); // a posição nova sobe até o lugar
  // Estado primeiro: a frase e a posição nunca somem, só sobem (o "from" vale já no primeiro quadro).
  assert.ok(frase.params.opacity.from >= 0.3 && posicao.params.opacity.from >= 0.3);
  assert.equal(selo.alvos[0], nos.selo);
  assert.equal(selo.params.scale.ease, "outBack(1.6)"); // a mola é da cerimônia
  assert.equal(barra.alvos[0], nos.barra);
  assert.ok(barra.params.scaleX.from > 0 && barra.params.scaleX.from < 1); // a barra nova se abre, sem sumir
  assert.equal(segmentos.alvos.length, 3);
  assert.ok(frase.em === posicao.em && posicao.em < selo.em && selo.em < barra.em && barra.em < segmentos.em);
  assert.ok(teto >= segmentos.em + 2 * 140 + 260);
  // A divisão mudou: o saldo fica no final (0/3) e conta o +1 da frase.
  assert.deepEqual(chamadas.contar.map((c) => [c.de, c.ate]), [[0, 1]]);
  assert.equal(texto(corpo, "span.pp-conta"), "0/3");
  for (const p of passos) {
    for (const prop of Object.keys(p.params)) {
      assert.ok(["opacity", "scale", "scaleX", "translateX", "translateY", "duration", "ease", "delay"].includes(prop), prop);
    }
  }
});

test("derrota, queda, abandono e decaimento: estado final seco, nada anima", () => {
  for (const p of [DERROTA, QUEDA, { ...DERROTA, resultado: "abandono" }, { ...DERROTA, origem: "decaimento", resultado: "decaimento" }]) {
    const { corpo, chamadas } = pagina();
    const nos = desenhar(corpo, p, LIGA, 0, 1);
    assert.equal(animarVitoria(nos, p), false);
    assert.equal(chamadas.contar.length + chamadas.sequencia.length, 0);
    assert.equal(texto(corpo, "p.pp-posicao"), p.depois.posicaoNome);
    assert.ok(!nos.delta.classList.contains("pp-escondido"));
  }
  const { corpo } = pagina();
  desenhar(corpo, QUEDA, LIGA, 0, 1);
  assert.equal(texto(corpo, "p.pp-selo"), "Desceu para Andarilho dos Mundos III."); // o selo da queda já está lá
  assert.equal(texto(corpo, "span.pp-conta"), "2/3");
});

test("movimento reduzido: estado final na hora, nada anima", () => {
  const { corpo, chamadas } = pagina({ reduzido: true });
  const nos = desenhar(corpo, PROMOCAO, LIGA, 0, 1);
  assert.equal(animarVitoria(nos, PROMOCAO), false);
  assert.equal(chamadas.contar.length + chamadas.sequencia.length, 0);
  assert.equal(texto(corpo, "p.pp-posicao"), "Andarilho dos Mundos II");
});

// Motor falso do Anime.js, com o ajudante de verdade.
function animeFalso() {
  const feitas = [];
  return {
    feitas,
    animate(alvos, params) { const a = { alvos, params, revertido: 0, revert() { this.revertido += 1; } }; feitas.push(a); return a; },
    createTimeline(params) {
      const l = { params, passos: [], revertido: 0, add(alvos, p, em) { this.passos.push({ alvos, p, em }); return this; }, revert() { this.revertido += 1; } };
      feitas.push(l);
      return l;
    },
  };
}

test("toque no meio: a contagem e a cerimônia caem no estado final do servidor de uma vez", () => {
  const anime = animeFalso();
  const { corpo, ouvintes } = pagina({ ajudante: "real", anime });
  const nos = desenhar(corpo, VITORIA, LIGA, 0, 1);
  assert.equal(animarVitoria(nos, VITORIA), true);
  assert.equal(texto(corpo, "span.pp-conta"), "1/3"); // animando: parte do antes do servidor
  ouvintes.pointerdown();
  assert.equal(texto(corpo, "span.pp-conta"), "2/3");
  assert.ok(anime.feitas.length === 2 && anime.feitas.every((a) => a.revertido === 1)); // nenhum estilo da animação sobra
});

test("ajudante sem o Anime.js (falhou a carga): o cartão fica no estado final", () => {
  const { corpo } = pagina({ ajudante: "real", anime: null });
  const nos = desenhar(corpo, PROMOCAO, LIGA, 0, 1);
  assert.equal(animarVitoria(nos, PROMOCAO), false);
  assert.equal(texto(corpo, "p.pp-posicao"), "Andarilho dos Mundos II");
  assert.equal(texto(corpo, "p.pp-delta"), "+1 Fragmento");
});
