// Pontos de interesse e rumo: conferência num Chrome de verdade em 360×740, 390×844 e 1440×900.
// Com a missão do Sal parada há 3 turnos: chip "Pedir um rumo" (um toque escreve a dica no log, sem IA, e o
// chip some), Diário com "Pistas achadas" (3 + "Ver todas") e "Em aberto", sem rolagem horizontal.
// Não roda no pytest. Cada tela usa uma semente nova (o rumo gasta o intervalo).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   node scripts/ux/checar-pontos.mjs [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const out = process.argv[2] || "/tmp/ux-capturas"; fs.mkdirSync(out, { recursive: true });
const repo = process.env.REPO || path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const semear = (nome) => JSON.parse(execFileSync("python3", [path.join(repo, "scripts/ux/semear_pontos.py"), "http://127.0.0.1:8765", nome],
  { env: { ...process.env, DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ux/rpg.sqlite" } }).toString());
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const telas = [["360x740", 360, 740], ["390x844", 390, 844], ["desktop", 1440, 900]];
for (const [nome, width, height] of telas) {
  const seed = semear("uxp" + String(Date.now()).slice(-7));
  const ctx = await b.newContext({ viewport: { width, height } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto("http://127.0.0.1:8765/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500); }
  const dica = await p.$("#dicas-primeiro-turno-ok"); if (dica && await dica.isVisible()) await dica.click();
  const chip = p.locator("#atalhos .atalho", { hasText: "Pedir um rumo" });
  ok(await chip.count() === 1 && await chip.isVisible(), `${nome}: chip "Pedir um rumo" na faixa de sugestões`);
  const altura = await chip.evaluate((el) => el.getBoundingClientRect().height).catch(() => 0);
  ok(altura >= 44, `${nome}: chip com 44 px de toque (${altura})`);
  await p.screenshot({ path: `${out}/pontos-rumo-${nome}.png` });
  await chip.click(); await p.waitForTimeout(800);
  const rumo = await p.evaluate(() => [...document.querySelectorAll("#log .rumo")].map((el) => el.textContent));
  ok(rumo.length === 1 && rumo[0].startsWith("Rumo: "), `${nome}: rumo escrito no log (${rumo[0] || ""})`);
  ok(await chip.count() === 0, `${nome}: o chip some depois do rumo (1 a cada 3 turnos)`);
  // Diário: na folha de baixo (celular) ou na aba ao lado (computador).
  const folha = await p.$('.jogo-folha-botao[data-folha-aba="tab-diario"]');
  if (folha && await folha.isVisible()) await folha.click(); else await p.click("#tab-diario");
  await p.waitForTimeout(500);
  const diario = await p.evaluate(() => ({
    pistas: document.querySelectorAll("#painel-pistas li").length,
    todas: !document.querySelector("#painel-pistas-todas").hidden ? document.querySelector("#painel-pistas-todas").textContent : "",
    titulo: document.querySelector("#painel-abertos-titulo").hidden ? "" : document.querySelector("#painel-abertos-titulo").textContent,
    abertos: [...document.querySelectorAll("#painel-abertos li")].map((li) => li.textContent.trim()),
    overflow: document.documentElement.scrollWidth > innerWidth + 1,
  }));
  ok(diario.pistas === 3 && diario.todas.startsWith("Ver todas"), `${nome}: 3 pistas + "${diario.todas}"`);
  ok(diario.titulo === "Em aberto: 1 ponto" && diario.abertos.length === 1, `${nome}: "${diario.titulo}" ${JSON.stringify(diario.abertos)}`);
  ok(!diario.abertos.join(" ").includes("lacre"), `${nome}: "Em aberto" só com rótulos`);
  ok(!diario.overflow, `${nome}: sem rolagem horizontal`);
  await p.screenshot({ path: `${out}/pontos-diario-${nome}.png` });
  await p.click("#painel-pistas-todas"); await p.waitForTimeout(300);
  ok(await p.locator("#painel-pistas li").count() === 4, `${nome}: "Ver todas" mostra as 4 pistas`);
  ok(!erros.length, `${nome}: sem erro de página ${erros.join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
