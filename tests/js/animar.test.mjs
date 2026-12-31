// Anime.js PR 1 (cartão 135): o ajudante static/animar.js, o número do dano flutuante (app.js) e a chave da cascata
// das cartas de Aventuras (aventuras.js). A animação é enfeite: sem o Anime.js ou com movimento reduzido nada se move,
// o toque leva tudo ao estado final, e o dano é sempre o PV que o servidor tirou.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");
const fonteApp = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
const fonteAventuras = await readFile(new URL("../../static/aventuras.js", import.meta.url), "utf8");

function no(tag) {
  const el = {
    tagName: tag, filhos: [], atributos: {}, pai: null, isConnected: true, retangulos: 1, textContent: "", className: "",
    setAttribute(k, v) { this.atributos[k] = String(v); },
    append(filho) { filho.pai = this; filho.isConnected = true; this.filhos.push(filho); },
    remove() { if (this.pai) this.pai.filhos = this.pai.filhos.filter((x) => x !== this); this.pai = null; this.isConnected = false; },
    getClientRects() { return { length: this.retangulos }; },
  };
  return el;
}

// Carrega o ajudante num mundo falso. anime: o motor falso (ou null); reduzido: prefers-reduced-motion.
function mundo({ anime = null, reduzido = false } = {}) {
  const ouvintes = {};
  const relogios = [];
  const cabeca = no("head");
  const doc = {
    hidden: false, head: cabeca,
    createElement: (tag) => no(tag),
    addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; },
  };
  const win = {
    anime,
    matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }),
  };
  const ctx = {
    window: win, document: doc, matchMedia: win.matchMedia,
    setTimeout: (fn, ms) => { relogios.push({ fn, ms }); return relogios.length; },
    clearTimeout: (id) => { if (relogios[id - 1]) relogios[id - 1].fn = null; },
  };
  vm.runInNewContext(fonteAnimar, ctx);
  return { api: win.rpgAnimar, ouvintes, relogios, cabeca, doc };
}

function animeFalso() {
  const chamadas = [];
  return {
    chamadas,
    animate(alvos, params) {
      const anim = { alvos, params, revertido: 0, revert() { this.revertido += 1; return this; } };
      chamadas.push(anim);
      return anim;
    },
    createTimeline(params) {
      const linha = { params, passos: [], revertido: 0, add(alvos, p, em) { this.passos.push({ alvos, params: p, em }); return this; },
        revert() { this.revertido += 1; return this; } };
      chamadas.push(linha);
      return linha;
    },
  };
}

test("sem o Anime.js nada se anima e nada entra na tela", () => {
  const { api } = mundo();
  const carta = no("li");
  const alvo = no("article");
  assert.equal(api.cascata([carta]), false);
  assert.equal(api.danoFlutuante(alvo, 7), false);
  assert.equal(alvo.filhos.length, 0);
  const escritos = [];
  assert.equal(api.contar(0, 42, (v) => escritos.push(v)), false);
  assert.deepEqual(escritos, [42]); // o valor do servidor, de primeira
  assert.equal(api.sequencia([{ alvos: [carta], params: { opacity: { from: 0 } } }], 500), false);
});

test("movimento reduzido: estado final na hora, e o Anime.js nem é baixado", async () => {
  const anime = animeFalso();
  const { api, cabeca } = mundo({ anime, reduzido: true });
  assert.equal(api.cascata([no("li")]), false);
  assert.equal(api.danoFlutuante(no("article"), 5), false);
  const escritos = [];
  assert.equal(api.contar(0, 30, (v) => escritos.push(v)), false);
  assert.deepEqual(escritos, [30]);
  assert.equal(api.sequencia([{ alvos: [no("p")], params: {} }], 500), false);
  assert.equal(anime.chamadas.length, 0);
  const semMotor = mundo({ reduzido: true });
  await semMotor.api.preparar();
  assert.equal(semMotor.cabeca.filhos.length, 0);
});

test("preparar baixa o bundle local uma vez só, sem CDN", () => {
  const { api, cabeca } = mundo();
  api.preparar();
  api.preparar();
  assert.equal(cabeca.filhos.length, 1);
  assert.match(cabeca.filhos[0].src, /^\/static\/vendor\/anime\.umd\.min\.js\?v=/);
});

test("cascata: 45 ms entre cartas e tudo chega em até 600 ms", () => {
  const anime = animeFalso();
  const { api } = mundo({ anime });
  const cartas = Array.from({ length: 14 }, () => no("li"));
  assert.equal(api.cascata(cartas), true);
  const { params } = anime.chamadas[0];
  const atrasos = cartas.map((c, i) => params.delay(c, i));
  assert.equal(atrasos[1] - atrasos[0], 45);
  assert.ok(Math.max(...atrasos) + params.duration <= 600);
  assert.equal(JSON.stringify(params.opacity), JSON.stringify({ from: 0 })); // parte do invisível e termina no CSS normal (nunca preso em 0)
});

test("cascata desfaz o estilo ao terminar, no toque e pela rede de segurança", () => {
  const anime = animeFalso();
  const { api, ouvintes, relogios } = mundo({ anime });
  api.cascata([no("li")]);
  anime.chamadas[0].params.onComplete();
  assert.equal(anime.chamadas[0].revertido, 1);
  api.cascata([no("li")]);
  ouvintes.pointerdown();
  assert.equal(anime.chamadas[1].revertido, 1);
  ouvintes.pointerdown(); // já encerrada: não reverte duas vezes
  assert.equal(anime.chamadas[1].revertido, 1);
  api.cascata([no("li")]);
  relogios.at(-1).fn();
  assert.equal(anime.chamadas[2].revertido, 1);
});

test("dano flutuante: o número passado, decorativo, e some sozinho ou no toque", () => {
  const anime = animeFalso();
  const { api, ouvintes } = mundo({ anime });
  const alvo = no("article");
  assert.equal(api.danoFlutuante(alvo, 7), true);
  const marca = alvo.filhos[0];
  assert.equal(marca.textContent, "−7");
  assert.equal(marca.className, "dano-flutuante");
  assert.equal(marca.atributos["aria-hidden"], "true");
  anime.chamadas[0].params.onComplete();
  assert.equal(alvo.filhos.length, 0);
  api.danoFlutuante(alvo, 3);
  ouvintes.pointerdown();
  assert.equal(alvo.filhos.length, 0);
  assert.equal(api.danoFlutuante(alvo, 0), false); // sem dano, sem número
  const escondido = no("article");
  escondido.retangulos = 0;
  assert.equal(api.danoFlutuante(escondido, 4), false); // tela fora de vista: nada
});

test("contagem: parte do início, termina no valor do servidor no fim, no toque e pela rede", () => {
  const anime = animeFalso();
  const { api, ouvintes, relogios } = mundo({ anime });
  let texto = null;
  const escrever = (v) => { texto = v; };
  assert.equal(api.contar(0, 42, escrever, { duracao: 900, atraso: 90 }), true);
  assert.equal(texto, 0); // animando: o texto volta ao começo e conta
  const { alvos, params } = anime.chamadas[0];
  assert.equal(params.n, 42);
  assert.equal(params.delay, 90);
  alvos.n = 17;
  params.onUpdate();
  assert.equal(texto, 17);
  params.onComplete();
  assert.equal(texto, 42);
  api.contar(0, 42, escrever);
  ouvintes.pointerdown(); // toque no meio
  assert.equal(texto, 42);
  api.contar(0, 42, escrever);
  relogios.at(-1).fn(); // quadro travado
  assert.equal(texto, 42);
  assert.equal(api.contar(42, 42, escrever), false); // nada a contar: só o final
});

test("sequência: uma linha do tempo, passos na ordem, e o toque leva tudo ao fim de uma vez", () => {
  const anime = animeFalso();
  const { api, ouvintes } = mundo({ anime });
  const selo = no("strong");
  const fora = no("span");
  fora.isConnected = false;
  const ponto = no("li");
  assert.equal(api.sequencia([
    { alvos: selo, params: { scale: { from: 0.9 } }, em: 0 },
    { alvos: [fora], params: { scaleX: { from: 0 } }, em: 300 },
    { alvos: [ponto], params: { opacity: { from: 0 } }, em: 900 },
  ], 1400), true);
  assert.equal(anime.chamadas.length, 1);
  const linha = anime.chamadas[0];
  assert.deepEqual(linha.passos.map((p) => p.em), [0, 900]); // o passo sem alvo à vista sai, os outros não mudam de lugar
  assert.equal(linha.passos[0].alvos[0], selo);
  ouvintes.pointerdown();
  assert.equal(linha.revertido, 1);
  assert.equal(api.sequencia([{ alvos: [fora], params: {} }], 500), false);
});

// --- app.js: o número do dano vem do PV do cartão, antes e depois.
const trecho = (fonte, nome) => {
  const i = fonte.indexOf("function " + nome);
  return fonte.slice(i, fonte.indexOf("\n}\n", i) + 2);
};
const linha = (fonte, inicio) => fonte.slice(fonte.indexOf(inicio), fonte.indexOf("\n", fonte.indexOf(inicio)) + 1);
const danosDoDesenho = new Function("prepararAnimacao",
  linha(fonteApp, "const pvDoDesenho") + linha(fonteApp, "const chaveDoInimigo") + trecho(fonteApp, "danosDoDesenho")
  + "; return danosDoDesenho;")(() => null);

test("dano flutuante: só a queda de PV vista ao vivo, com o número do servidor", () => {
  const bloco = {};
  const lobo = (vida) => ({ id: "e1", nome: "Lobo da Geada", vida, vidaMax: 14 });
  assert.equal(danosDoDesenho(bloco, [lobo(14)]).size, 0); // primeiro desenho (recarga): nada
  assert.deepEqual([...danosDoDesenho(bloco, [lobo(9)])], [["e1|Lobo da Geada|14", 5]]);
  assert.equal(danosDoDesenho(bloco, [lobo(9)]).size, 0); // o mesmo estado de novo: nada repete
  assert.equal(danosDoDesenho(bloco, [lobo(12)]).size, 0); // cura não é dano
  assert.deepEqual([...danosDoDesenho(bloco, [lobo(0)]).values()], [12]); // o golpe que derruba
  assert.equal(danosDoDesenho(bloco, []).size, 0); // fim do combate zera a memória
  assert.equal(danosDoDesenho(bloco, [{ id: "e1", nome: "Outro", vida: 3, vidaMax: 20 }]).size, 0);
});

// --- aventuras.js: a cascata só na primeira abertura do rank e na troca de rank.
const cascataDoRank = (() => {
  const chamadas = [];
  const fn = new Function("window", linha(fonteAventuras, "let cascataFeita") + trecho(fonteAventuras, "cascataDoRank")
    + "; return cascataDoRank;")({ rpgAnimar: { cascata: (nos) => chamadas.push(nos.length) } });
  return { fn, chamadas };
})();

test("cascata das cartas: primeira abertura e troca de rank, sem repetir ao reentrar", () => {
  const { fn, chamadas } = cascataDoRank;
  const secao = { getClientRects: () => ({ length: 1 }) };
  const oculta = { getClientRects: () => ({ length: 0 }) };
  const cartas = [{}, {}, {}];
  fn("jogar", null, cartas, secao); // sem rank aberto: não há lista
  fn("jogar", "E", cartas, oculta); // aba fora de vista
  assert.deepEqual(chamadas, []);
  fn("jogar", "E", cartas, secao);
  fn("jogar", "E", cartas, secao); // reentrar / recarregar no mesmo rank
  fn("jogar", "D", cartas, secao);
  fn("jogar", "D", [], secao);
  assert.deepEqual(chamadas, [3, 3]);
});
