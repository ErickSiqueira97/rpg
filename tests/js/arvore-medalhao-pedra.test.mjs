// Cartão 288 (Erick, 26/12 ~16:24): "a borda de pedra É a borda da imagem". O nó e a carta da Árvore recortam a pintura
// na borda de fora da pedra (mais as pontas das 4 gemas), medida por arte, e não no círculo inscrito do quadrado, que
// deixava um anel do fundo escuro em volta. Roda as funções de verdade de static/arvore.js numa VM com um DOM mínimo.
// A prova em navegador é a amostra de provas-cartao288 (capturas antes × depois).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

function elemento(tag) {
  return {
    tag, attrs: {}, filhos: [], ouvintes: {}, style: { props: {}, setProperty(k, v) { this.props[k] = v; } }, dataset: {},
    setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k]; },
    append(...fs) { this.filhos.push(...fs); }, addEventListener(tipo, f) { this.ouvintes[tipo] = f; },
  };
}
const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const contexto = { window: {}, document: { createElementNS: (_ns, tag) => elemento(tag), createElement: elemento }, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nObject.assign(globalThis, { contornoMedalhao, iconeNoNo, raioDasGemas, RAIO_ICONE, recorteCss, Teia });", contexto);
const { contornoMedalhao, iconeNoNo, raioDasGemas, RAIO_ICONE, recorteCss } = contexto;

const pontos = (d) => d.replace(/^M|z$/g, "").split("L").map((p) => p.split(" ").map(Number));
const ANTES = { pedra: 0.5, gemas: 0.5 };
const CENTELHA = { pedra: 0.366, gemas: 0.409 }; // medida de grimorio_centelha.webp

test("arvore.js: o recorte do nó é a pedra da arte no raio do nó, não o círculo inscrito do quadrado", () => {
  const r = 17;
  const [recorte, img] = iconeNoNo({ icone: "/x.webp", iconeBorda: CENTELHA }, r, "arv1-pedra-x");
  assert.equal(recorte.tag, "clipPath");
  assert.equal(recorte.attrs.clipPathUnits, "userSpaceOnUse");
  assert.equal(img.attrs["clip-path"], "url(#arv1-pedra-x)");
  // A arte cresce para a pedra cair no raio do nó (r + 4,5): lado = (r + 4,5) / pedra.
  const lado = RAIO_ICONE(r) / CENTELHA.pedra;
  assert.equal(Number(img.attrs.width), Number(lado.toFixed(2)));
  assert.equal(Number(img.attrs.x), Number((-lado / 2).toFixed(2)));
  const raios = pontos(recorte.filhos[0].attrs.d).map(([x, y]) => Math.hypot(x, y));
  // Nada do recorte passa das pontas das gemas, e fora delas ele é a pedra (nenhum ponto no raio 0,5 do quadrado).
  assert.ok(Math.max(...raios) <= raioDasGemas({ iconeBorda: CENTELHA }, r) + 0.02);
  assert.ok(Math.abs(Math.max(...raios) - CENTELHA.gemas * lado) < 0.02, "as 4 pontas das gemas ficam inteiras");
  assert.ok(Math.min(...raios) >= RAIO_ICONE(r) - 0.02);
  assert.ok(Math.max(...raios) < 0.5 * lado - 5, "o anel do fundo escuro (pedra → 0,5 do quadrado) fica de fora");
});

test("arvore.js: o contorno é a pedra nas diagonais e a ponta da gema nos 4 pontos cardeais", () => {
  const c = contornoMedalhao(CENTELHA);
  const raioEm = (graus) => {
    const alvo = (graus * Math.PI) / 180;
    const p = c.reduce((m, q) => (Math.abs(Math.atan2(q[1], q[0]) - alvo) < Math.abs(Math.atan2(m[1], m[0]) - alvo) ? q : m));
    return Math.hypot(...p);
  };
  for (const g of [45, 135, -45, -135]) assert.ok(Math.abs(raioEm(g) - CENTELHA.pedra) < 1e-9, `diagonal ${g}°`);
  for (const g of [0, 90, -90]) assert.ok(Math.abs(raioEm(g) - CENTELHA.gemas) < 1e-9, `gema em ${g}°`);
  // Sem gema para fora da pedra, é só o círculo.
  assert.ok(contornoMedalhao({ pedra: 0.4, gemas: 0.4 }).every(([x, y]) => Math.abs(Math.hypot(x, y) - 0.4) < 1e-9));
});

test("arvore.js: arte sem medida recorta como antes (círculo inscrito, mesmo tamanho do cartão 268)", () => {
  const r = 21;
  const [recorte, img] = iconeNoNo({ icone: "/x.webp" }, r, "arv1-pedra-y");
  assert.equal(Number(img.attrs.width), Number((2 * RAIO_ICONE(r)).toFixed(2)));
  const raios = pontos(recorte.filhos[0].attrs.d).map(([x, y]) => Math.hypot(x, y));
  raios.forEach((x) => assert.ok(Math.abs(x - RAIO_ICONE(r)) < 0.02));
  assert.equal(raioDasGemas({ iconeBorda: null }, r), RAIO_ICONE(r));
  // Medida inválida também cai no círculo inscrito.
  assert.equal(raioDasGemas({ iconeBorda: { pedra: 0.4, gemas: 0.3 } }, r), RAIO_ICONE(r));
  assert.ok(contornoMedalhao(ANTES).every(([x, y]) => Math.abs(Math.hypot(x, y) - 0.5) < 1e-9));
});

test("arvore.js: a carta usa a mesma forma em % da imagem, e a escala põe as gemas na borda da caixa", () => {
  const poli = recorteCss(CENTELHA);
  assert.match(poli, /^polygon\(/);
  const pts = poli.slice(8, -1).split(", ").map((p) => p.split(" ").map((v) => (parseFloat(v) - 50) / 100));
  assert.equal(pts.length, contornoMedalhao(CENTELHA).length);
  const raios = pts.map(([x, y]) => Math.hypot(x, y));
  assert.ok(Math.abs(Math.max(...raios) - CENTELHA.gemas) < 1e-3 && Math.abs(Math.min(...raios) - CENTELHA.pedra) < 1e-3);
  // O nó escolhido: o anel da seleção fica por fora das gemas.
  assert.ok(raioDasGemas({ iconeBorda: CENTELHA }, 17) > RAIO_ICONE(17));
});

test("arvore.js: a carta põe o recorte e a escala na <img> (CSSOM, a CSP barra o atributo style)", () => {
  const caixa = contexto.Teia.prototype.arteDaCarta.call({ seloDaCarta: () => elemento("svg") },
    { icone: "/x.webp", iconeBorda: CENTELHA, estado: "aceso", tronco: "grimorio" });
  const img = caixa.filhos[0];
  assert.equal(img.tag, "img");
  assert.equal(img.style.props["clip-path"], recorteCss(CENTELHA));
  assert.equal(img.style.props.transform, `scale(${(0.5 / CENTELHA.gemas).toFixed(4)})`);
});
