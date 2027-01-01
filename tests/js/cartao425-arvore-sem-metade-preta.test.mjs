// Cartão 425 (QA, 01/01): a Árvore da missão abria com metade do palco vazio, só o fundo escuro. O #828 (cartão 202)
// tirava da teia da missão, no palco estreito, os nós dos ramos que não são do herói; como o ramo dele é uma fatia só
// da roda, o resto do palco ficava sem nada (36% a 78% vazio, em pé e deitado, conforme a Via). Agora a teia da missão
// desenha todos os nós (os dos outros ramos apagados pelo [data-ramo], como no hub) e a abertura de cada orientação
// deixa o palco cheio. Roda os métodos de verdade da Teia (static/arvore.js) numa VM, sem DOM, como o cartão 202.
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

test("cartão 425: nenhuma regra esconde nó ou fio da teia da missão", () => {
  assert.doesNotMatch(css, /data-fora/, "o [data-fora] do #828 saiu do CSS");
  assert.doesNotMatch(fonte, /foraNaMissao|dataset\.fora/, "e a marca saiu do JS");
  // Nenhuma regra com display: none mira o nó ou o fio inteiros (o rótulo do nó pode sumir; o nó, não).
  const regras = css.replace(/\/\*[\s\S]*?\*\//g, "").match(/[^{}]+\{[^{}]*\}/g) || [];
  const noOuFio = /(^|[\s>])\.arv-(no|fio)((\[[^\]]*\])|(:[\w-]+(\([^)]*\))?))*\s*$/;
  const escondem = regras.filter((r) => /display:\s*none/.test(r) && r.split("{")[0].split(",").some((sel) => noOuFio.test(sel.trim())));
  assert.deepEqual(escondem.map((r) => r.trim().split("{")[0].trim()), []);
});

// Uma roda inteira de mentira: 11 Vias, cada uma com 3 camadas de 5 nós num setor de 2π/11, do raio 260 ao 1100.
const RAIO_MUNDO = 1965.4;
const RAIO_SELOS = (74 + 300) / 2 + 12;
const VIAS = Array.from({ length: 11 }, (_, i) => "via" + i);
const angulo = (i) => (i / 11) * 2 * Math.PI - Math.PI / 2;
const selos = () => Object.fromEntries(VIAS.map((v, i) => [v, { x: RAIO_SELOS * Math.cos(angulo(i)), y: RAIO_SELOS * Math.sin(angulo(i)), r: 30 }]));
const roda = VIAS.flatMap((v, i) => [0, 1, 2, 3, 4, 5].flatMap((c) => [-2, -1, 0, 1, 2].map((j) => {
  const a = angulo(i) + j * 0.1;
  const r = 260 + c * 168;
  return { id: `${v}-${c}-${j}`, tronco: v, camada: c, estado: c === 0 && j === 0 ? "aceso" : "travado", x: r * Math.cos(a), y: r * Math.sin(a) };
})));

const teia = (w, h, via) => {
  const t = Object.create(Teia.prototype);
  t.o = { modo: "usar" };
  t.tamanho = () => ({ w, h });
  t.dados = { mundo: { raio: RAIO_MUNDO, medalhao: 74 }, nos: roda, troncosProprios: [via], viaId: via, dons: [{ id: "d1" }] };
  t.selosDasVias = selos();
  t.cam = { k: 1, x: 0, y: 0 };
  t.mundo = { setAttribute() {} };
  t.raiz = { style: { setProperty() {} }, dataset: {} };
  t.pararDeslize = () => {};
  return t;
};

// Fração do palco (células de 20 px) a mais de 60 px de qualquer coisa desenhada: o "preto".
const vazio = (t, w, h) => {
  const pts = [{ x: 0, y: 0 }, ...Object.values(t.selosDasVias), ...roda].map((p) => [t.cam.x + p.x * t.cam.k, t.cam.y + p.y * t.cam.k]);
  let vazias = 0;
  let total = 0;
  for (let y = 10; y < h; y += 20) for (let x = 10; x < w; x += 20) {
    total++;
    if (!pts.some(([px, py]) => Math.hypot(px - x, py - y) < 60)) vazias++;
  }
  return vazias / total;
};

for (const [w, h] of [[360, 592], [412, 844], [640, 312], [800, 312]]) {
  test(`cartão 425: missão em ${w}×${h} abre com o palco cheio, qualquer que seja a Via do herói`, () => {
    for (const via of VIAS) {
      const t = teia(w, h, via);
      t.enquadrar();
      const v = vazio(t, w, h);
      assert.ok(v < 0.3, `${via}: ${Math.round(v * 100)}% do palco vazio`);
    }
  });
}
