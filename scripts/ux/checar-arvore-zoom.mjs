// Cartão 167 (auditoria 141-A8): o "+" da Árvore muda o que se lê, e o centro não se sobrepõe. Antes, o nome das Vias
// ficava preso em 10,5 px na tela até o zoom 0,875 (o 1º toque no "+" não mexia no texto, no celular) e, de perto, os
// nomes dos Dons ("Golpe Pleno", "Olho de Mestre") se sobrepunham e caíam em cima do aro da foto.
// Em 360×640, 412×892 e 1366×768, do zoom de abertura a 4 toques no "+", este checador prova:
//   (1) o nome das Vias nunca fica abaixo de 12 px na tela;
//   (2) cada toque no "+" aumenta o selo da Via E o nome dela (a escala muda de verdade);
//   (3) nenhum texto à vista se sobrepõe a outro (por linha: as duas linhas de um mesmo nome não contam);
//   (4) de perto, os nomes dos Dons aparecem e nenhum cobre a foto do herói nem outro Dom.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 ux_zoom > /tmp/ux-arvore-zoom.json
//   node scripts/ux/checar-arvore-zoom.mjs /tmp/ux-arvore-zoom.json [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/ux-arvore-zoom.json", "utf8"));
const pasta = process.argv[3] || "";
if (pasta) fs.mkdirSync(pasta, { recursive: true });
const MIN_PX = 12;
const TOQUES = 4;

let falhas = 0;
const ok = (cond, msg) => { console.log(`${cond ? "OK   " : "FALHA"} ${msg}`); if (!cond) falhas++; };

const medir = () => {
  const arv = document.querySelector("#tecnicas-hub .arvore");
  if (!arv) return null;
  const palco = arv.querySelector(".arv-palco").getBoundingClientRect();
  const k = Number(getComputedStyle(arv).getPropertyValue("--arv-k"));
  const dentro = (r) => r.width > 0 && r.right > palco.left && r.left < palco.right && r.bottom > palco.top && r.top < palco.bottom;
  const bate = (a, b) => !(a.right - 1 <= b.left || a.left + 1 >= b.right || a.bottom - 1 <= b.top || a.top + 1 >= b.bottom);
  const sel = ".arv-via-nome, .arv-no .arv-rotulo, .arv-dom-nome, .arv-portao text, .arv-camada-rotulo, .arv-via-rotulo";
  const linhas = [...arv.querySelectorAll(sel)].filter((t) => getComputedStyle(t).display !== "none" && t.checkVisibility())
    .flatMap((t) => (t.querySelector("tspan") ? [...t.querySelectorAll("tspan")] : [t]).map((e) => ({ e, texto: t, r: e.getBoundingClientRect() })))
    .filter((x) => dentro(x.r) && x.e.textContent.trim());
  const pares = [];
  for (let i = 0; i < linhas.length; i++) for (let j = i + 1; j < linhas.length; j++)
    if (linhas[i].texto !== linhas[j].texto && bate(linhas[i].r, linhas[j].r)) pares.push(`${linhas[i].e.textContent.trim()} × ${linhas[j].e.textContent.trim()}`);
  const foto = arv.querySelector(".arv-medalhao .arv-medalhao-aro").getBoundingClientRect();
  const fundosDons = [...arv.querySelectorAll(".arv-dom")].map((g) => ({ g, r: g.querySelector(".arv-dom-fundo").getBoundingClientRect() }));
  const nomesDons = linhas.filter((x) => x.texto.classList.contains("arv-dom-nome"));
  const donsCobrem = nomesDons.filter(({ e, r }) => bate(r, foto) || fundosDons.some(({ g, r: rf }) => !g.contains(e) && bate(r, rf)))
    .map(({ e }) => e.textContent.trim());
  const nomes = [...arv.querySelectorAll(".arv-via-nome")].filter((t) => t.checkVisibility());
  const via = nomes.length ? Math.min(...nomes.map((t) => parseFloat(getComputedStyle(t).fontSize) * k)) : 0;
  const aro = arv.querySelector(".arv-via-selo .arv-via-aro");
  return { k, via, selo: aro ? aro.getBoundingClientRect().width : 0, pares, nomesDons: nomesDons.length, donsCobrem,
    dons: fundosDons.length, perto: "perto" in arv.dataset };
};

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const celular = w < 1024;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage();
  p.setDefaultTimeout(8000);
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem"), null, { timeout: 10000 }).catch(() => {});
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  if (celular) await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
  await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
  await p.waitForFunction(() => document.querySelector("#tecnicas-hub .arvore .arv-medalhao .arv-medalhao-aro"), null, { timeout: 10000 }).catch(() => {});
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(600);
  const serie = [await p.evaluate(medir)];
  if (!serie[0]) { ok(false, `${tag}: a Árvore não abriu`); await ctx.close(); continue; }
  if (pasta) await p.screenshot({ path: path.join(pasta, `arvore-zoom-${tag}-0.png`) });
  for (let i = 1; i <= TOQUES; i++) {
    const mais = p.locator("#tecnicas-hub .arvore .arv-zoom", { hasText: "+" }).first();
    if (celular) await mais.tap(); else await mais.click();
    await p.waitForTimeout(350);
    serie.push(await p.evaluate(medir));
  }
  if (pasta) await p.screenshot({ path: path.join(pasta, `arvore-zoom-${tag}-mais${TOQUES}.png`) });
  const vias = serie.map((m) => m.via.toFixed(1));
  ok(serie.every((m) => m.via >= MIN_PX - 0.05), `${tag}: o nome das Vias nunca abaixo de ${MIN_PX} px (${vias.join(" → ")})`);
  const cresce = serie.slice(1).every((m, i) => m.k > serie[i].k && m.selo > serie[i].selo + 0.5 && m.via > serie[i].via + 0.5);
  ok(cresce, `${tag}: cada toque no "+" aumenta o selo (${serie.map((m) => m.selo.toFixed(0)).join(" → ")} px) e o nome da Via`);
  const pares = [...new Set(serie.flatMap((m) => m.pares))];
  ok(!pares.length, `${tag}: nenhum texto à vista sobre outro, do zoom de abertura a ${TOQUES} toques${pares.length ? ` (${pares.slice(0, 4).join("; ")})` : ""}`);
  const perto = serie.filter((m) => m.perto);
  if (serie[0].dons && serie[0].dons <= 2) {
    ok(perto.length && perto.every((m) => m.nomesDons > 0), `${tag}: de perto, os nomes dos ${serie[0].dons} Dons aparecem`);
  }
  const cobrem = [...new Set(serie.flatMap((m) => m.donsCobrem))];
  ok(!cobrem.length, `${tag}: nenhum nome de Dom cobre a foto do herói nem outro Dom${cobrem.length ? ` (${cobrem.join(", ")})` : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\ntudo certo");
process.exit(falhas ? 1 : 0);
