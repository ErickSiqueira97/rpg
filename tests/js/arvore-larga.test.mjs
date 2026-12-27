// Cartão 287 (Erick, 26/12): a teia da Árvore enche a tela larga. O servidor põe a teia num círculo; o cliente multiplica
// o x de mundo pela proporção do palco (de 1 a ESTICAR_MAX). Em pé nada muda; deitada, a teia vai de lado a lado; o
// espaço entre nós só aumenta; girar redesenha sem perder a seleção. Roda os métodos de verdade da Teia (static/arvore.js)
// numa VM, com `this` de mentira — sem DOM. A prova em navegador é scripts/ux/checar-arvore-larga.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const contexto = { window: {}, document: {}, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nglobalThis.Teia = Teia; globalThis.ESTICAR_MAX = ESTICAR_MAX;", contexto);
const { Teia, ESTICAR_MAX } = contexto;

const teia = (w, h, nos = []) => {
  const t = Object.create(Teia.prototype);
  t.tamanho = () => ({ w, h });
  t.dados = { mundo: { raio: 1000 }, nos };
  t.esticar = 1;
  return t;
};

test("arvore.js: em pé o fator é 1; deitada, é a proporção do palco, com teto", () => {
  assert.equal(teia(360, 588).esticarDoPalco(), 1);
  assert.equal(teia(412, 840).esticarDoPalco(), 1);
  assert.equal(teia(500, 500).esticarDoPalco(), 1);
  assert.equal(teia(1366, 716).esticarDoPalco(), 1.91);
  assert.equal(teia(4000, 500).esticarDoPalco(), ESTICAR_MAX);
  assert.ok(ESTICAR_MAX >= 2 && ESTICAR_MAX <= 2.5, "o teto cobre 16:9 e 21:9 sem deformar demais");
});

test("arvore.js: esticar só mexe no x, guarda o do servidor e desestica de volta", () => {
  const nos = [{ id: "a", x: 120.5, y: -40 }, { id: "b", x: -300, y: 210.25 }];
  const t = teia(1366, 716, nos);
  t.esticar = 2;
  t.esticarNos();
  assert.deepEqual(nos.map((n) => [n.x, n.y]), [[241, -40], [-600, 210.25]]);
  t.esticar = 1.5; // girou para outra proporção: parte do x do servidor, não do esticado
  t.esticarNos();
  assert.deepEqual(nos.map((n) => n.x), [180.8, -450]);
  t.esticar = 1; // de volta em pé: exatamente o x do servidor
  t.esticarNos();
  assert.deepEqual(nos.map((n) => n.x), [120.5, -300]);
});

test("arvore.js: o espaço entre dois nós nunca diminui ao esticar", () => {
  const nos = Array.from({ length: 40 }, (_, i) => ({ id: "n" + i, x: Math.cos(i * 0.7) * (200 + i * 20), y: Math.sin(i * 0.7) * (200 + i * 20) }));
  const distancias = () => nos.flatMap((a, i) => nos.slice(i + 1).map((b) => Math.hypot(a.x - b.x, a.y - b.y)));
  const t = teia(1366, 716, nos);
  t.esticarNos();
  const antes = distancias();
  t.esticar = 1.91;
  t.esticarNos();
  distancias().forEach((d, i) => assert.ok(d >= antes[i] - 0.15, `par ${i}: ${d} < ${antes[i]}`));
});

test("arvore.js: afastada ao máximo, a teia esticada enche o palco nos dois eixos", () => {
  const t = teia(1366, 716);
  t.esticar = t.esticarDoPalco();
  const k = t.zoomMin();
  const larguraTela = 2 * 1000 * t.esticar * k;
  const alturaTela = 2 * 1000 * k;
  assert.ok(larguraTela <= 1366 + 0.5 && larguraTela >= 1366 * 0.99, `largura ${larguraTela}`);
  assert.ok(alturaTela <= 716 + 0.5 && alturaTela >= 716 * 0.99, `altura ${alturaTela}`);
  const emPe = teia(360, 588); // em pé, como antes do cartão: o círculo na largura
  assert.equal(emPe.zoomMin(), 360 / 2000);
});

test("arvore.js: o giro redesenha a teia quando a proporção muda e mantém a seleção", () => {
  assert.match(fonte, /const mudouProporcao = this\.esticarDoPalco\(\) !== esticarAntes;\n\s*if \(mudouProporcao\) this\.redesenharEsticado\(\);/);
  const corpo = fonte.slice(fonte.indexOf("  redesenharEsticado() {"), fonte.indexOf("  // Modo uso: a cada turno"));
  assert.match(corpo, /this\.desenharMundo\(\);/);
  ["elNos[sel]", "elSelos[sel.slice(4)]", "elPortoes[sel.slice(7)]", "elDons[sel.slice(4)]"].forEach((el) => assert.ok(corpo.includes(el), el));
  // Os anéis viram elipses com o mesmo fator; portões e rótulos de camada também usam o x esticado.
  assert.match(fonte, /s\("ellipse", \{ class: classe, rx: \(r \* e\)\.toFixed\(1\), ry: r\.toFixed\(1\) \}\)/);
  assert.match(fonte, /const x = r \* this\.esticar \* Math\.cos\(a\);/);
});
