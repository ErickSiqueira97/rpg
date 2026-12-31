// Névoa de exploração no mapa da missão, num Chrome de verdade em 360×640, 412×892 e 1366×768.
// Em três momentos (começo, explorando, toda explorada): o ponto coberto não tem nome na tela, "Você está aqui" e o
// próximo objetivo têm rótulo à vista, a carta inteira cabe no quadro, e recarregar a página não muda nada.
// Não roda no pytest.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=200 python -m app.main
//   NODE_PATH=<node_modules com playwright> node scripts/ux/checar-nevoa.mjs [pasta-de-capturas] [roteiro]
// Sai com código 1 se alguma conferência falhar.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const { chromium } = createRequire(import.meta.url)("playwright");
const out = process.argv[2] || "/tmp/ux-capturas/nevoa";
const roteiro = process.argv[3] || "labirinto-dos-espelhos-quebrados";
fs.mkdirSync(out, { recursive: true });
const repo = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const semente = JSON.parse(execFileSync("python", [path.join(repo, "scripts/ux/semear_nevoa.py"), BASE, "nev" + String(Date.now()).slice(-8), roteiro],
  { env: { ...process.env, DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ux/rpg.sqlite" } }).toString());
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

// O que se vê no mapa dentro de `raiz` (o diálogo em tela cheia ou o painel).
const rumo = (l) => [l.nos.find((n) => n.aqui), l.nos.find((n) => n.estado === "disponivel")].every((n) => n && !n.coberto && n.rotulo);
const ler = (p, raiz) => p.evaluate((sel) => {
  const alvo = document.querySelector(sel), svg = alvo.querySelector(".mp-svg"), quadro = svg.getBoundingClientRect();
  const [x, y, w, h] = svg.getAttribute("viewBox").split(" ").map(Number);
  const visivel = (g) => { const r = g && g.querySelector(".mp-rotulo"); return Boolean(r && r.getBoundingClientRect().width); };
  const nos = [...alvo.querySelectorAll(".mp-no[role]")].map((g) => ({ id: g.dataset.id, estado: g.dataset.estado, aqui: g.dataset.aqui === "true",
    coberto: g.getAttribute("aria-label").startsWith("Terra incógnita"), rotulo: visivel(g), nome: g.getAttribute("aria-label") }));
  return { nos, veu: Boolean(svg.querySelector(".mp-veu")), inteira: x <= 0.5 && y <= 0.5 && x + w >= 999.5 && y + h >= 699.5,
    dentro: quadro.left >= -1 && quadro.right <= innerWidth + 1, jogador: Boolean(svg.querySelector('[data-tipo="jogador"]')),
    overflow: document.documentElement.scrollWidth > innerWidth + 1 };
}, raiz);

for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tela = `${w}x${h}`;
  for (const momento of ["comeco", "explorando", "explorado"]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce" });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, semente.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    const erros = []; p.on("pageerror", (e) => erros.push(e.message));
    const abrir = async () => {
      await p.goto(BASE + "/"); await p.waitForTimeout(1200);
      await p.evaluate((id) => abrirSaga(id, { retomando: false }), semente[momento]); await p.waitForTimeout(1300);
      await p.evaluate(() => document.querySelectorAll("dialog[open]").forEach((d) => d.close()));
      await p.evaluate(() => document.querySelector("#missao-mapa-tela").click()); await p.waitForTimeout(700);
      return ler(p, "dialog.mp-tela-cheia");
    };
    const a = await abrir();
    const cobertos = a.nos.filter((n) => n.coberto), atual = a.nos.find((n) => n.aqui), proximo = a.nos.find((n) => n.estado === "disponivel");
    ok(a.veu === (momento !== "explorado") && Boolean(cobertos.length) === a.veu, `${tela} ${momento}: véu e ${cobertos.length} ponto(s) sob a névoa`);
    ok(cobertos.every((n) => !n.rotulo), `${tela} ${momento}: ponto coberto sem nome na carta`);
    ok(a.jogador && atual && !atual.coberto && atual.rotulo, `${tela} ${momento}: você está aqui, com rótulo (${atual && atual.nome})`);
    ok(proximo && !proximo.coberto && proximo.rotulo, `${tela} ${momento}: próximo objetivo com rótulo (${proximo && proximo.nome})`);
    ok(a.dentro && !a.overflow, `${tela} ${momento}: quadro dentro da tela, sem rolagem lateral`);
    await p.screenshot({ path: `${out}/${momento}-cheia-${tela}.png` });
    await p.click("dialog.mp-tela-cheia .mp-enquadrar"); await p.waitForTimeout(250);
    const enquadrada = await ler(p, "dialog.mp-tela-cheia");
    ok(enquadrada.inteira && rumo(enquadrada), `${tela} ${momento}: "Enquadrar" mostra a carta inteira, com os rótulos do ponto atual e do próximo objetivo`);
    await p.screenshot({ path: `${out}/${momento}-enquadrada-${tela}.png` });
    if (cobertos.length) {
      await p.evaluate((id) => document.querySelector(`dialog.mp-tela-cheia .mp-no[data-id="${id}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true })), cobertos[0].id);
      await p.waitForTimeout(250);
      const card = await p.textContent("dialog.mp-tela-cheia .mp-painel");
      ok(/Sob a névoa/.test(card) && !(await p.$("dialog.mp-tela-cheia .mp-painel [data-acao]")), `${tela} ${momento}: o cartão do ponto coberto não entrega nada`);
      await p.screenshot({ path: `${out}/${momento}-cartao-${tela}.png` });
    }
    const de_novo = await abrir();
    ok(JSON.stringify(de_novo.nos) === JSON.stringify(a.nos), `${tela} ${momento}: recarregar a página não muda a névoa`);
    await p.click("dialog.mp-tela-cheia .mp-tela-fechar"); await p.waitForTimeout(400);
    // Cartão do mapa no painel da missão (no celular, a folha de baixo).
    await p.evaluate(() => { if (matchMedia("(max-width: 48rem)").matches) abrirFolha("tab-missao"); document.querySelector("#missao-mapa").scrollIntoView({ block: "center" }); });
    await p.waitForTimeout(500);
    const painel = await ler(p, "#missao-mapa");
    ok(painel.inteira && painel.dentro && painel.veu === a.veu && rumo(painel), `${tela} ${momento}: no painel a carta inteira cabe no cartão, com a mesma névoa e os dois rótulos`);
    await p.screenshot({ path: `${out}/${momento}-painel-${tela}.png` });
    ok(!erros.length, `${tela} ${momento}: sem erro de página ${erros.join(" | ")}`);
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "Tudo certo");
process.exit(falhas ? 1 : 0);
