// A Árvore abre CENTRADA NO HERÓI (QA do Erick, print de 23/12 17:29). Antes, a vista inicial mirava o meio das raízes
// da Via do herói, que ficam num lado só do primeiro anel, e a foto caía fora do meio (no terço esquerdo, em paisagem).
// Este checador prova a regra nova, sozinho e rápido, em 360×640, 412×892 e 1366×768 (e nas duas paisagens):
//   (1) ao abrir, o meio da foto do herói fica no meio do palco, a ≤ TOLERANCIA_PX;
//   (2) o zoom mostra o centro e o primeiro anel: os 11 selos (10 Vias e Qualquer Via) inteiros no palco;
//   (3) sem o jogador mexer, girar o aparelho (a janela troca de lado) refaz a vista: segue centrada;
//   (4) no celular, depois de arrastar, girar não puxa a vista de volta (o ponto do meio segue no meio). No computador
//       não há giro; a janela de 1366 trocada por 768×1366 depois de um arrasto não segue esta regra (anotado no
//       RESUMO da frente; fora do pedido, que é a vista de abertura).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 FEATURE_ARVORE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 ux_centro > /tmp/ux-arvore-centro.json
//   node scripts/ux/checar-arvore-centro.mjs /tmp/ux-arvore-centro.json [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/ux-arvore-centro.json", "utf8"));
const out = process.argv[3] || "/tmp/telas-ci/arvore-centro";
fs.mkdirSync(out, { recursive: true });

// A vista centra pela conta exata (arvore.js: centrarEm(0, 0, k)): a folga é só o arredondamento do transform (0,1 px)
// e o meio-pixel do traço do aro da foto.
const TOLERANCIA_PX = 2;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

const medir = () => {
  const arv = document.querySelector("#hub-painel-tecnicas .arvore");
  if (!arv) return null;
  const R = (e) => e.getBoundingClientRect();
  const p = R(arv.querySelector(".arv-palco"));
  const f = R(arv.querySelector(".arv-medalhao .arv-medalhao-aro"));
  const dx = f.left + f.width / 2 - (p.left + p.width / 2);
  const dy = f.top + f.height / 2 - (p.top + p.height / 2);
  const dentro = (r) => r.left >= p.left - 0.5 && r.right <= p.right + 0.5 && r.top >= p.top - 0.5 && r.bottom <= p.bottom + 0.5;
  const aros = [...arv.querySelectorAll(".arv-via-selo .arv-via-aro")].map(R);
  return { dx: Math.round(dx * 10) / 10, dy: Math.round(dy * 10) / 10, erro: Math.hypot(dx, dy), w: Math.round(p.width), h: Math.round(p.height),
    selos: aros.length, inteiros: aros.filter(dentro).length };
};

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h, celular] of [[360, 640, true], [412, 892, true], [1366, 768, false], [640, 360, true], [892, 412, true]]) {
  const tag = `${w}×${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  // Sem tela cheia de elemento (como o iPhone): a janela é do checador, que a gira à mão.
  await ctx.addInitScript((t) => {
    localStorage.setItem("token", t);
    localStorage.setItem("mesaQualidade", "2d");
    Object.defineProperty(Element.prototype, "requestFullscreen", { value: undefined, configurable: true });
    Object.defineProperty(Document.prototype, "fullscreenEnabled", { get: () => false, configurable: true });
  }, seed.token);
  const p = await ctx.newPage();
  p.setDefaultTimeout(8000);
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && window.rpgArvoreLigada, null, { timeout: 45000 }).catch(() => {});
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  if (celular) await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
  await p.waitForTimeout(300);
  if (celular) await p.tap("#hub-tab-tecnicas"); else await p.click("#hub-tab-tecnicas");
  await p.waitForFunction(() => document.querySelector("#hub-painel-tecnicas .arv-medalhao .arv-medalhao-aro"), null, { timeout: 45000 }).catch(() => {});
  await p.waitForTimeout(500);
  const m = await p.evaluate(medir);
  if (!m) { ok(false, `${tag}: a Árvore não abriu`); await ctx.close(); continue; }
  await p.screenshot({ path: `${out}/centro-${w}x${h}.png` });
  ok(m.erro <= TOLERANCIA_PX, `${tag}: ao abrir, a foto do herói a ${m.dx} px, ${m.dy} px do meio do palco ${m.w}×${m.h} (≤ ${TOLERANCIA_PX} px)`);
  ok(m.selos === 11 && m.inteiros === 11, `${tag}: o zoom de abertura mostra o primeiro anel inteiro (${m.inteiros}/${m.selos} selos no palco)`);
  // Girar sem ter mexido: a vista inicial é refeita no tamanho novo.
  await p.setViewportSize({ width: h, height: w });
  await p.waitForTimeout(500);
  const g = await p.evaluate(medir);
  ok(g.erro <= TOLERANCIA_PX && g.inteiros === 11, `${tag} girado (${h}×${w}): segue centrada (${g.dx} px, ${g.dy} px; ${g.inteiros}/11 selos)`);
  await p.setViewportSize({ width: w, height: h });
  await p.waitForTimeout(500);
  // Depois de arrastar, girar não puxa a vista de volta para o herói: o jogador escolheu outro ponto.
  if (!celular) { await ctx.close(); continue; }
  await p.evaluate(() => {
    const svg = document.querySelector("#hub-painel-tecnicas .arv-palco svg");
    const r = svg.getBoundingClientRect();
    const x = r.left + 20, y = r.top + 20;
    const ev = (tipo, px, py) => svg.dispatchEvent(new PointerEvent(tipo, { pointerId: 3, clientX: px, clientY: py, bubbles: true, isPrimary: true }));
    ev("pointerdown", x, y); ev("pointermove", x + 40, y + 15); ev("pointermove", x + 90, y + 35); ev("pointerup", x + 90, y + 35);
  });
  await p.waitForTimeout(200);
  const a = await p.evaluate(medir);
  await p.setViewportSize({ width: h, height: w });
  await p.waitForTimeout(500);
  const d = await p.evaluate(medir);
  ok(Math.abs(a.dx - 90) <= 3 && Math.abs(d.dx - a.dx) <= 3 && Math.abs(d.dy - a.dy) <= 3,
    `${tag}: depois de arrastar (${a.dx} px, ${a.dy} px), girar mantém o ponto escolhido no meio (${d.dx} px, ${d.dy} px)`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
