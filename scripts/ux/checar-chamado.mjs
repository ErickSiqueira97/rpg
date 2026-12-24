// Chamado do Poço: conferência num Chrome de verdade em 360×740, 390×844 e 1440×900.
// No meio da luta, com 1/3 e a carga: a linha "Chamado do Poço 1/3 · restauração pronta" no HUD, o chip
// "Restauração do Poço" (44 px de toque) e, ao tocar nele, a vida volta cheia no log. Sem rolagem horizontal.
// Não roda no pytest. Cada tela usa uma semente nova.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-chamado.mjs [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const out = process.argv[2] || "/tmp/ux-capturas"; fs.mkdirSync(out, { recursive: true });
const repo = process.env.REPO || path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const semear = (nome) => JSON.parse(execFileSync("python3", [path.join(repo, "scripts/ux/semear_chamado.py"), "http://127.0.0.1:8765", nome],
  { env: { ...process.env, DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ux/rpg.sqlite" } }).toString());
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const telas = [["360x740", 360, 740], ["390x844", 390, 844], ["desktop", 1440, 900]];
for (const [nome, width, height] of telas) {
  const seed = semear("uxc" + String(Date.now()).slice(-7));
  const ctx = await b.newContext({ viewport: { width, height } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto("http://127.0.0.1:8765/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500); }
  const dica = await p.$("#dicas-primeiro-turno-ok"); if (dica && await dica.isVisible()) await dica.click();
  const hud = await p.evaluate(() => {
    const el = document.querySelector("#cena-estado .hud-chamado");
    return el ? { texto: el.textContent, largura: el.scrollWidth, caixa: el.clientWidth, visivel: el.getBoundingClientRect().height > 0 } : null;
  });
  ok(hud && hud.visivel && hud.texto === "Chamado do Poço 1/3 · restauração pronta", `${nome}: linha do HUD (${hud && hud.texto})`);
  ok(hud && hud.largura <= hud.caixa + 1, `${nome}: a linha do HUD não vaza`);
  const chip = p.locator("#atalhos .atalho", { hasText: "Restauração do Poço" });
  ok(await chip.count() === 1 && await chip.isVisible(), `${nome}: chip "Restauração do Poço" na faixa de sugestões`);
  const nota = await chip.locator("small").textContent().catch(() => "");
  ok(nota.includes("restaura PV e PE"), `${nome}: nota do chip (${nota})`);
  const altura = await chip.evaluate((el) => el.getBoundingClientRect().height).catch(() => 0);
  ok(altura >= 44, `${nome}: chip com 44 px de toque (${altura})`);
  ok(!(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1)), `${nome}: sem rolagem horizontal`);
  await p.screenshot({ path: `${out}/chamado-combate-${nome}.png` });
  await chip.click();
  for (let i = 0; i < 20; i++) {
    const pular = await p.$("button:has-text('Pular')"); if (pular && await pular.isVisible()) await pular.click().catch(() => {});
    if ((await p.evaluate(() => document.querySelector("#log").textContent)).includes("Restauração do Poço: Vida")) break;
    await p.waitForTimeout(500);
  }
  const log = await p.evaluate(() => document.querySelector("#log").textContent);
  ok(log.includes("Restauração do Poço: Vida"), `${nome}: a restauração aparece no log`);
  ok(await p.locator("#atalhos .atalho", { hasText: "Restauração do Poço" }).count() === 0, `${nome}: o chip some depois do uso`);
  await p.screenshot({ path: `${out}/chamado-restaurado-${nome}.png` });
  ok(!erros.length, `${nome}: sem erro de página ${erros.join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
