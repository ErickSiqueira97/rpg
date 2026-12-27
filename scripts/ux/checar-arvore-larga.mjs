// Cartão 287 (Erick, 26/12 ~16:18): o palco da Árvore cobre a tela larga. Ajuste do 287 (Erick jogando, 27/12 02:18): a
// teia NÃO estica — esticar o x pela proporção do palco (#637) afastava os ícones vizinhos. Em toda régua a teia é a do
// servidor (um círculo) e os vizinhos ficam à distância de sempre. Em cada régua, na tela do herói em tela cheia:
//   (a) o palco cobre a janela abaixo da faixa fina;
//   (b) afastada ao máximo (botão −), a teia enche o lado menor do palco (em pé, a largura; deitada, a altura) e os
//       anéis são círculos (a caixa deles na tela é tão larga quanto alta);
//   (c) a vista inicial continua com a foto do herói no meio do palco;
//   (d) o espaço mínimo entre dois nós (em unidades de mundo) é exatamente o do servidor;
//   (e) cada nó fica exatamente onde o servidor pôs (x e y de mundo iguais aos da API), em pé E deitada;
//   (f) girar com um nó escolhido (412×892 → 892×412 → 412×892): os nós não saem do lugar, a seleção fica.
// Grava o JSON das medidas e as capturas na pasta dada (base × correção se comparam pelas capturas e pelo JSON).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 FEATURE_ARVORE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 ux_larga > /tmp/ux-arvore-larga.json
//   node scripts/ux/checar-arvore-larga.mjs /tmp/ux-arvore-larga.json [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const ESPERA = Number(process.env.ESPERA_MS || 8000);
const seed = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/ux-arvore-larga.json", "utf8"));
const out = process.argv[3] || "/tmp/telas-ci/arvore-larga";
fs.mkdirSync(out, { recursive: true });
const COBRE = 0.9;
const TOLERANCIA_CENTRO_PX = 6;
const ESPACO_MINIMO = 108;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

const H = { Authorization: "Bearer " + seed.token };
const api = await fetch(BASE + `/api/personagens/${seed.ficha}/arvore`, { headers: H }).then((r) => r.json());
const doServidor = Object.fromEntries(api.nos.map((n) => [n.id, [n.x, n.y]]));

const REGUAS = [
  { w: 360, h: 640, celular: true, emPe: true },
  { w: 412, h: 892, celular: true, emPe: true },
  { w: 640, h: 360, celular: true, emPe: false },
  { w: 1366, h: 768, celular: false, emPe: false },
  { w: 1920, h: 1080, celular: false, emPe: false },
];
const medidas = {};
const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
for (const r of REGUAS) {
  const tag = `${r.w}x${r.h}`;
  const ctx = await b.newContext({ viewport: { width: r.w, height: r.h }, isMobile: r.celular, hasTouch: r.celular, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (x) => x.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(ESPERA);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && window.rpgArvoreLigada, null, { timeout: ESPERA }).catch(() => {});
  await p.waitForTimeout(500);
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  if (r.celular) { await p.evaluate(() => document.querySelector("#personagens .card-personagem").click()); await p.waitForTimeout(400); }
  if (r.celular) await p.tap("#hub-tab-tecnicas"); else await p.click("#hub-tab-tecnicas");
  await p.waitForFunction(() => document.querySelectorAll("#hub-painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: ESPERA }).catch(() => {});
  await p.waitForTimeout(600);
  const medir = () => p.evaluate(() => {
    const painel = document.querySelector("#hub-painel-tecnicas");
    const palco = painel.querySelector(".arv-palco").getBoundingClientRect();
    const caixa = (els) => {
      const rs = [...els].map((e) => e.getBoundingClientRect()).filter((x) => x.width);
      if (!rs.length) return null;
      return { x0: Math.min(...rs.map((x) => x.left)), y0: Math.min(...rs.map((x) => x.top)), x1: Math.max(...rs.map((x) => x.right)), y1: Math.max(...rs.map((x) => x.bottom)) };
    };
    const foto = painel.querySelector(".arv-medalhao").getBoundingClientRect();
    const nos = {};
    painel.querySelectorAll(".arv-no[data-no]").forEach((g) => {
      const m = /translate\(([-\d.e]+) ([-\d.e]+)\)/.exec(g.getAttribute("transform"));
      nos[g.dataset.no] = [Number(m[1]), Number(m[2])];
    });
    return {
      janela: [innerWidth, innerHeight], palco: { x0: palco.left, y0: palco.top, x1: palco.right, y1: palco.bottom },
      nos: caixa(painel.querySelectorAll(".arv-no[data-no] .arv-moldura, .arv-no[data-no] .arv-icone, .arv-no[data-no] .arv-miolo")),
      aneis: caixa(painel.querySelectorAll(".arv-anel")),
      foto: [(foto.left + foto.right) / 2, (foto.top + foto.bottom) / 2], mundo: nos,
    };
  });
  const inicial = await medir();
  await p.screenshot({ path: `${out}/${tag}-inicial.png` });
  const menos = '#hub-painel-tecnicas .arv-zoom[aria-label="Afastar"]';
  for (let i = 0; i < 20; i++) { if (r.celular) await p.tap(menos); else await p.click(menos); }
  await p.waitForTimeout(300);
  const longe = await medir();
  await p.screenshot({ path: `${out}/${tag}-afastada.png` });
  const pw = longe.palco.x1 - longe.palco.x0;
  const ph = longe.palco.y1 - longe.palco.y0;
  const largura = longe.aneis ? (longe.aneis.x1 - longe.aneis.x0) / pw : 0;
  const altura = longe.aneis ? (longe.aneis.y1 - longe.aneis.y0) / ph : 0;
  const larguraNos = longe.nos ? (longe.nos.x1 - longe.nos.x0) / pw : 0;
  const ids = Object.keys(inicial.mundo);
  let minimo = Infinity;
  for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
    const [ax, ay] = inicial.mundo[ids[i]];
    const [bx, by] = inicial.mundo[ids[j]];
    minimo = Math.min(minimo, Math.hypot(ax - bx, ay - by));
  }
  let minimoServidor = Infinity;
  for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
    const [ax, ay] = doServidor[ids[i]];
    const [bx, by] = doServidor[ids[j]];
    minimoServidor = Math.min(minimoServidor, Math.hypot(ax - bx, ay - by));
  }
  const iguais = ids.every((id) => Math.abs(inicial.mundo[id][0] - doServidor[id][0]) < 0.06 && Math.abs(inicial.mundo[id][1] - doServidor[id][1]) < 0.06);
  const cx = (inicial.palco.x0 + inicial.palco.x1) / 2;
  const cy = (inicial.palco.y0 + inicial.palco.y1) / 2;
  medidas[tag] = { palco: longe.palco, janela: longe.janela, cobreLargura: +largura.toFixed(3), cobreAltura: +altura.toFixed(3), nosLargura: +larguraNos.toFixed(3),
    espacoMinimo: +minimo.toFixed(1), espacoMinimoServidor: +minimoServidor.toFixed(1), mundoIgualAoServidor: iguais, mundo: inicial.mundo };
  ok(inicial.palco.x0 <= 0.5 && inicial.palco.x1 >= r.w - 0.5 && inicial.palco.y1 >= r.h - 0.5, `${tag}: o palco vai de borda a borda e até o pé (${JSON.stringify(inicial.palco)})`);
  ok(Math.hypot(inicial.foto[0] - cx, inicial.foto[1] - cy) <= TOLERANCIA_CENTRO_PX, `${tag}: vista inicial com a foto do herói no meio do palco (${inicial.foto.map((v) => v.toFixed(0))} × ${cx.toFixed(0)},${cy.toFixed(0)})`);
  // Em pé a teia é a do servidor (um círculo): enche a largura, e a altura sobra por desenho (o celular em pé não muda).
  const redondo = longe.aneis ? (longe.aneis.x1 - longe.aneis.x0) / (longe.aneis.y1 - longe.aneis.y0) : 0;
  ok((r.emPe ? largura : altura) >= COBRE, `${tag}: afastada ao máximo, a teia enche o palco ${r.emPe ? "na largura" : "na altura"} (anéis em ${(largura * 100).toFixed(0)}% da largura e ${(altura * 100).toFixed(0)}% da altura; nós em ${(larguraNos * 100).toFixed(0)}% da largura)`);
  ok(Math.abs(redondo - 1) <= 0.02, `${tag}: os anéis são círculos, não elipses (largura/altura na tela = ${redondo.toFixed(3)})`);
  ok(Math.abs(minimo - minimoServidor) <= 0.06 && minimoServidor >= ESPACO_MINIMO - 0.5, `${tag}: o espaço mínimo entre nós é o do servidor (${minimo.toFixed(1)} = ${minimoServidor.toFixed(1)})`);
  ok(iguais, `${tag}: cada nó fica onde o servidor pôs (vizinhos à distância de sempre)`);
  ok(!erros.length, `${tag}: sem erro de página${erros.length ? " — " + erros.join(" | ") : ""}`);
  await ctx.close();
}
// (f) Girar com um nó escolhido: em pé → deitado → em pé. Os nós não saem do lugar do servidor; a seleção, a trilha e o
// pergaminho aberto ficam.
{
  const ctx = await b.newContext({ viewport: { width: 412, height: 892 }, isMobile: true, hasTouch: true, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (x) => x.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(ESPERA);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && window.rpgArvoreLigada, null, { timeout: ESPERA }).catch(() => {});
  await p.waitForTimeout(500);
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
  await p.waitForTimeout(400);
  await p.tap("#hub-tab-tecnicas");
  await p.waitForFunction(() => document.querySelectorAll("#hub-painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: ESPERA }).catch(() => {});
  await p.waitForTimeout(400);
  const alvo = api.nos.find((n) => n.estado === "aceso").id;
  await p.focus(`#hub-painel-tecnicas .arv-no[data-no="${alvo}"]`);
  await p.keyboard.press("Enter");
  await p.waitForTimeout(500);
  const estado = () => p.evaluate((id) => {
    const painel = document.querySelector("#hub-painel-tecnicas");
    const palco = painel.querySelector(".arv-palco").getBoundingClientRect();
    const nos = {};
    painel.querySelectorAll(".arv-no[data-no]").forEach((g) => {
      const m = /translate\(([-\d.e]+) ([-\d.e]+)\)/.exec(g.getAttribute("transform"));
      nos[g.dataset.no] = [Number(m[1]), Number(m[2])];
    });
    const el = painel.querySelector(`.arv-no[data-no="${id}"]`);
    return { w: palco.width, h: palco.height, nos, selecionado: el.hasAttribute("data-selecionado"), trilha: el.hasAttribute("data-trilha"),
      carta: !painel.querySelector(".arv-carta").hasAttribute("data-vazia"), quantos: painel.querySelectorAll(".arv-no[data-no]").length };
  }, alvo);
  const confere = (st, rotulo) => {
    const certos = Object.entries(st.nos).every(([id, [x, y]]) => Math.abs(x - doServidor[id][0]) < 0.06 && Math.abs(y - doServidor[id][1]) < 0.06);
    ok(certos && st.quantos === api.nos.length, `giro, ${rotulo}: ${st.quantos} nós no lugar do servidor (palco ${st.w.toFixed(0)}×${st.h.toFixed(0)})`);
    ok(st.selecionado && st.trilha && st.carta, `giro, ${rotulo}: o nó escolhido segue escolhido, com a trilha acesa e o pergaminho aberto`);
  };
  confere(await estado(), "em pé");
  await p.setViewportSize({ width: 892, height: 412 });
  await p.waitForTimeout(700);
  confere(await estado(), "deitado");
  await p.screenshot({ path: `${out}/giro-892x412-pergaminho.png` });
  await p.setViewportSize({ width: 412, height: 892 });
  await p.waitForTimeout(700);
  confere(await estado(), "de volta em pé");
  ok(!erros.length, `giro: sem erro de página${erros.length ? " — " + erros.join(" | ") : ""}`);
  await ctx.close();
}
await b.close();
fs.writeFileSync(`${out}/medidas.json`, JSON.stringify(medidas, null, 1));
console.log(falhas ? `\n${falhas} FALHA(S)` : "\nTUDO OK");
process.exit(falhas ? 1 : 0);
