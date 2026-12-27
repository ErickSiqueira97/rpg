// Cartão 271: o carimbo no chip de Ação/Bônus/Reação gasto NESTA resposta (static/animar.js, gasto). O motor zera os
// recursos a cada rodada e conta as rodadas (mundo.rodadaDoTurno); o chip carimba quando está usado na rodada seguinte
// à do último desenho ou quando passou de livre para usado na mesma rodada. Primeiro desenho, redesenho, recusa sem
// rodada e salto de rodada não carimbam. O estado (data-usada) já vem pronto; a animação é só por cima.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");
const fonteApp = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");

function animeFalso() {
  const chamadas = [];
  return {
    chamadas,
    animate(alvos, params) {
      const anim = { alvos, params, revertido: 0, revert() { this.revertido += 1; return this; } };
      chamadas.push(anim);
      return anim;
    },
  };
}

function carregar({ anime = animeFalso(), reduzido = false } = {}) {
  const ouvintes = {};
  const doc = { hidden: false, head: { append() {} }, createElement: () => ({}), addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; } };
  const win = { anime, matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }) };
  vm.runInNewContext(fonteAnimar, {
    window: win, document: doc, matchMedia: win.matchMedia, setTimeout: () => 0, clearTimeout: () => {}, Promise,
  });
  return { api: win.rpgAnimar, anime, ouvintes };
}

// O bloco de combate como o app.js desenha: um <li class="turno-recurso" data-usada> por recurso presente, na ordem
// ação, bônus, reação.
function bloco() {
  return {
    chips: [],
    querySelectorAll(sel) { return sel === ".turno-recurso" ? this.chips : []; },
    desenhar(mundo) {
      this.chips = ["acao", "bonus", "reacao"].filter((id) => mundo.turno && mundo.turno[id])
        .map((id) => ({ id, dataset: { usada: mundo.turno[id].usada ? "true" : "false" }, getClientRects: () => ({ length: 1 }) }));
    },
  };
}

const mundo = (rodada, usadas) => ({
  rodadaDoTurno: rodada,
  turno: Object.fromEntries(["acao", "bonus", "reacao"].map((id) => [id, { usada: usadas.includes(id), em: "" }])),
});

// Um desenho: como o app.js, chama gasto() e desenha os chips em seguida (síncrono); devolve os ids carimbados.
async function desenho(api, anime, combate, m) {
  const antes = anime.chamadas.length;
  const pronto = api.gasto(combate, m);
  combate.desenhar(m);
  const animou = await pronto;
  const nova = anime.chamadas.slice(antes);
  assert.equal(animou, nova.length > 0);
  return nova.flatMap((c) => c.alvos.map((chip) => chip.id)).sort();
}

test("primeiro desenho (recarga, volta à missão) não carimba", async () => {
  const { api, anime } = carregar();
  assert.deepEqual(await desenho(api, anime, bloco(), mundo(4, ["acao", "bonus"])), []);
});

test("ataque seguido de ataque: a Ação carimba de novo na rodada seguinte", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(4, ["acao"]));
  assert.deepEqual(await desenho(api, anime, combate, mundo(5, ["acao"])), ["acao"]);
  assert.deepEqual(await desenho(api, anime, combate, mundo(6, ["acao", "bonus", "reacao"])), ["acao", "bonus", "reacao"]);
});

test("redesenho da mesma resposta e recusa sem rodada não carimbam", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(5, ["acao", "reacao"]));
  assert.deepEqual(await desenho(api, anime, combate, mundo(5, ["acao", "reacao"])), []);
});

test("na mesma rodada, só o que passou de livre para usado carimba", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(5, ["acao"]));
  assert.deepEqual(await desenho(api, anime, combate, mundo(5, ["acao", "reacao"])), ["reacao"]);
});

test("salto de rodada (outra missão, volta depois de muito tempo) não carimba", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(5, []));
  assert.deepEqual(await desenho(api, anime, combate, mundo(9, ["acao"])), []);
  assert.deepEqual(await desenho(api, anime, combate, mundo(2, ["acao", "bonus"])), []);
});

test("o primeiro golpe da luta carimba: fora da luta o retrato também anda", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  const explorando = { rodadaDoTurno: 7 }; // sem inimigos o app.js não desenha chips, mas chama gasto()
  await desenho(api, anime, combate, explorando);
  assert.deepEqual(await desenho(api, anime, combate, mundo(8, ["acao"])), ["acao"]);
});

test("mundo sem contador (save antigo) cai no livre → usado", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  const semRodada = (usadas) => ({ turno: mundo(0, usadas).turno });
  await desenho(api, anime, combate, semRodada(["acao"]));
  assert.deepEqual(await desenho(api, anime, combate, semRodada(["acao"])), []);
  assert.deepEqual(await desenho(api, anime, combate, semRodada(["acao", "bonus"])), ["bonus"]);
});

test("chip livre nunca carimba", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(5, ["acao", "bonus"]));
  assert.deepEqual(await desenho(api, anime, combate, mundo(6, [])), []);
});

test("o carimbo: só scale e opacity, curto, parte de fora e assenta no CSS (o estado gasto)", async () => {
  const { api, anime } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(1, []));
  await desenho(api, anime, combate, mundo(2, ["acao", "bonus", "reacao"]));
  const { params } = anime.chamadas[0];
  const animadas = Object.keys(params).filter((k) => !["duration", "ease", "delay", "onComplete"].includes(k));
  assert.deepEqual(animadas.sort(), ["opacity", "scale"]);
  assert.ok("from" in params.scale && !("to" in params.scale)); // termina no valor do CSS, nunca preso
  assert.ok("from" in params.opacity && !("to" in params.opacity));
  assert.ok(params.delay(null, 2) + params.duration <= 600);
  assert.ok(!params.loop, "sem loop decorativo");
});

test("toque pula: o pointerdown leva o carimbo ao fim (revert devolve o chip ao CSS)", async () => {
  const { api, anime, ouvintes } = carregar();
  const combate = bloco();
  await desenho(api, anime, combate, mundo(1, []));
  await desenho(api, anime, combate, mundo(2, ["acao"]));
  ouvintes.pointerdown();
  assert.equal(anime.chamadas[0].revertido, 1);
});

test("movimento reduzido e sem o Anime.js: nada se move, o chip fica no estado do servidor", async () => {
  for (const opcoes of [{ reduzido: true }, { anime: null }]) {
    const { api } = carregar(opcoes);
    const combate = bloco();
    api.gasto(combate, mundo(1, []));
    combate.desenhar(mundo(1, []));
    const pronto = api.gasto(combate, mundo(2, ["acao"]));
    combate.desenhar(mundo(2, ["acao"]));
    assert.equal(await pronto, false);
    assert.equal(combate.chips[0].dataset.usada, "true");
  }
});

test("app.js chama o carimbo a cada desenho do bloco, antes do retorno sem inimigos", () => {
  const inicio = fonteApp.indexOf("function desenharCombate(");
  const corpo = fonteApp.slice(inicio, fonteApp.indexOf("\n}\n", inicio));
  const chamada = corpo.indexOf("rpgAnimar.gasto(combate, mundo)");
  assert.ok(chamada > 0);
  assert.ok(chamada < corpo.indexOf("if (!inimigos.length) return;"));
});
