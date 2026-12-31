// Cartão 202 (varredura visual): na missão (modo "usar") em retrato, a roda de Técnicas enquadra o ramo do herói
// em vez de centrar o anel dos selos (que deixava o terço de baixo do palco vazio), os nós de outros ramos que o
// herói não tem saem da teia no palco estreito, e o zoom e os "Dons do herói" viram docas ancoradas. Roda os métodos
// de verdade da Teia (static/arvore.js) numa VM, com `this` de mentira, sem DOM — como arvore-desktop-enquadra.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const css = await readFile(new URL("../../static/arvore.css", import.meta.url), "utf8");
const contexto = { window: {}, document: {}, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nglobalThis.Teia = Teia;", contexto);
const { Teia } = contexto;

const RAIO_MUNDO = 1965.4;
const RAIO_SELOS = (74 + 300) / 2 + 12;
const selos = () => Object.fromEntries(Array.from({ length: 11 }, (_, i) => {
  const a = (i / 11) * 2 * Math.PI - Math.PI / 2;
  return ["via" + i, { x: RAIO_SELOS * Math.cos(a), y: RAIO_SELOS * Math.sin(a), r: 30 }];
}));
// O ramo do herói (via0) sobe do selo de cima: camadas 0–2 a 260, 420 e 580 de raio.
const nosDoRamo = [0, 1, 2].flatMap((c) => [-0.18, 0, 0.18].map((d, j) => {
  const a = -Math.PI / 2 + d;
  const r = 260 + c * 160;
  return { id: `n${c}${j}`, tronco: "via0", camada: c, estado: c === 0 && j === 1 ? "aceso" : "livre", x: r * Math.cos(a), y: r * Math.sin(a) };
}));

const teia = (w, h, modo, dons = []) => {
  const t = Object.create(Teia.prototype);
  t.o = { modo };
  t.tamanho = () => ({ w, h });
  t.dados = { mundo: { raio: RAIO_MUNDO, medalhao: 74 }, nos: nosDoRamo, troncosProprios: ["via0"], viaId: "via0", dons };
  t.selosDasVias = selos();
  t.cam = { k: 1, x: 0, y: 0 };
  t.mundo = { setAttribute() {} };
  t.raiz = { style: { setProperty() {} }, dataset: {} };
  t.pararDeslize = () => {};
  return t;
};
const regraDoHub = (t) => Math.max(t.zoomMin(), 0.45, t.zoomQueCabe(t.caixaDoPrimeiroAnel()));

for (const [w, h] of [[360, 640], [412, 840]]) {
  test(`cartão 202: missão em ${w}×${h} enquadra o ramo do herói, com o herói inteiro no palco`, () => {
    const t = teia(w, h, "usar", [{ id: "d1" }]);
    t.enquadrar();
    const altUtil = h - 128;
    assert.ok(t.cam.k >= 0.45, "nunca mais longe que o zoom do toque");
    assert.equal(t.kAbertura, t.cam.k, "o zoom de abertura fica guardado (nomes das Vias crescem com o +)");
    // O ramo sobe: a câmera desce o mundo, e o centro do palco mira acima do herói.
    assert.ok(t.cam.y > altUtil / 2, "a vista desliza para o ramo, não fica no centro do anel");
    // O medalhão do herói (raio 74) segue inteiro dentro da altura útil (acima da doca dos dons).
    const yHeroi = t.cam.y;
    assert.ok(yHeroi + 74 * t.cam.k <= altUtil, "herói acima da doca dos dons");
    assert.ok(yHeroi - 74 * t.cam.k >= 0, "herói abaixo do topo");
  });
}

test("cartão 202: sem dons a altura útil é o palco inteiro", () => {
  const com = teia(360, 640, "usar", [{ id: "d1" }]);
  const sem = teia(360, 640, "usar", []);
  com.enquadrar();
  sem.enquadrar();
  assert.ok(sem.cam.y > com.cam.y, "sem a doca, o enquadramento usa a faixa de baixo também");
});

test("cartão 202: em paisagem e no hub a abertura segue a regra do centro (cartão 343)", () => {
  for (const [w, h, modo] of [[640, 360, "usar"], [1366, 716, "usar"], [360, 640, "progredir"]]) {
    const t = teia(w, h, modo);
    t.enquadrar();
    assert.equal(t.cam.k, regraDoHub(t), `${w}×${h} ${modo}`);
    assert.equal(t.cam.x, w / 2, `${w}×${h} ${modo}: herói no centro`);
  }
});

test("cartão 202: herói sem Via própria abre pela regra do centro", () => {
  const t = teia(360, 640, "usar");
  t.dados.troncosProprios = [];
  t.enquadrar();
  assert.equal(t.cam.k, regraDoHub(t));
});

test("cartão 202: nó de outro ramo some da teia da missão só no palco estreito, sem :is() depois do atributo", () => {
  const bloco = css.match(/@container arv-corpo \(max-width: 64rem\) \{\n(?:\s*\/\*[\s\S]*?\*\/\n)?\s*(\.arvore\[data-modo="usar"\][^\n]*\[data-fora\][^\n]*)\n\}/);
  assert.ok(bloco, "a regra do [data-fora] mora no container do palco estreito");
  assert.ok(!/\]\s*:is\(/.test(bloco[1]), "o minificador come o espaço antes de :is(");
  assert.match(bloco[1], /display: none/);
  assert.match(fonte, /this\.foraNaMissao = \(n\) => this\.o\.modo === "usar"/);
});

test("cartão 202: zoom e Dons do herói são docas ancoradas", () => {
  assert.match(css, /\.arvore \.arv-zooms \{[^}]*border: 1px solid[^}]*background:/, "o zoom mora numa caixa só, com fundo e borda");
  assert.match(css, /\.arvore \.arv-dons-botao \{[^}]*left: 50%; transform: translateX\(-50%\)/, "os dons ficam centrados no rodapé");
});
