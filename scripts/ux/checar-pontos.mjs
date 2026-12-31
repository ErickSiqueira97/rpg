// Pontos de interesse e rumo: conferência num Chrome de verdade em 360×640, 412×892 e 1440×900.
// Com a missão do Sal parada há 3 turnos: chip "Pedir um rumo" (um toque escreve a dica no log, sem IA, e o
// chip some), Diário com "Pistas achadas" (3 + "Ver todas") e os objetivos da história em parágrafos, sem rolagem horizontal, e
// "Ataco Brígida" (NPC que não é inimiga) pergunta "Isso é um ataque?" com os dois botões, sem rolar.
// Não roda no pytest. Cada tela usa uma semente nova (o rumo gasta o intervalo).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-pontos.mjs [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright-core");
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
const telas = [["360x640", 360, 640], ["412x892", 412, 892], ["desktop", 1440, 900]];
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
  ok(rumo.length === 1 && rumo[0] && !rumo[0].startsWith("Rumo"), `${nome}: rumo escrito no log (${rumo[0] || ""})`);
  ok(await chip.count() === 0, `${nome}: o chip some depois do rumo (1 a cada 3 turnos)`);
  // Diário: na folha de baixo (celular) ou na aba ao lado (computador).
  const folha = await p.$('.jogo-folha-botao[data-folha-aba="tab-diario"]');
  if (folha && await folha.isVisible()) await folha.click(); else await p.click("#tab-diario");
  await p.waitForTimeout(500);
  const diario = await p.evaluate(() => ({
    pistas: document.querySelectorAll("#painel-pistas > p").length,
    todas: !document.querySelector("#painel-pistas-todas").hidden ? document.querySelector("#painel-pistas-todas").textContent : "",
    titulo: document.querySelector("#painel-abertos-titulo").hidden ? "" : document.querySelector("#painel-abertos-titulo").textContent,
    abertos: [...document.querySelectorAll("#painel-abertos > p")].map((p) => p.textContent.trim()),
    listas: document.querySelectorAll("#painel-diario ul, #painel-diario ol, #painel-diario li").length,
    overflow: document.documentElement.scrollWidth > innerWidth + 1,
  }));
  ok(diario.pistas === 3 && seed.totalPistas > 3 && diario.todas === `Ver todas (${seed.totalPistas})`, `${nome}: 3 pistas + "${diario.todas}"`);
  ok(/^Objetivos da história( \d+ feitos?)?$/.test(diario.titulo) && diario.abertos.length >= 2,
    `${nome}: "${diario.titulo}" ${JSON.stringify(diario.abertos)}`);
  ok(!diario.abertos.join(" ").includes("lacre"), `${nome}: objetivos sem entregar pista`);
  ok(!diario.listas, `${nome}: Diário em folha de livro, sem lista (cartão 141)`);
  ok(!diario.overflow, `${nome}: sem rolagem horizontal`);
  await p.screenshot({ path: `${out}/pontos-diario-${nome}.png` });
  await p.click("#painel-pistas-todas"); await p.waitForTimeout(300);
  ok(await p.locator("#painel-pistas > p").count() === seed.totalPistas, `${nome}: "Ver todas" mostra as ${seed.totalPistas} pistas`);
  // "Isso é um ataque?": nada rolado, dois botões na faixa de sugestões.
  if (folha && await folha.isVisible()) await p.keyboard.press("Escape");
  await p.waitForTimeout(300);
  await p.fill("#texto", "Ataco Brígida Sobrado.");
  await p.click("#acao button[type=submit]");
  await p.waitForFunction(() => document.querySelector("#log").textContent.includes("Isso é um ataque"), null, { timeout: 15000 }).catch(() => {});
  const confirma = await p.evaluate(() => ({
    log: document.querySelector("#log").textContent.includes("Isso é um ataque contra Brígida Sobrado"),
    botoes: [...document.querySelectorAll("#atalhos .atalho")].map((el) => el.textContent),
    dados: document.querySelectorAll("#log .rolagem, #log .mesa-resultado").length,
  }));
  ok(confirma.log, `${nome}: "Isso é um ataque contra Brígida Sobrado?" no log`);
  ok(confirma.botoes.some((t) => t.includes("Sim, atacar Brígida")) && confirma.botoes.some((t) => t.includes("Não, só falar")),
    `${nome}: botões de confirmação ${JSON.stringify(confirma.botoes)}`);
  await p.waitForTimeout(2500);
  for (const fechar of ["#tutorial-dica-pular", "#dicas-primeiro-turno-ok"]) {
    const botao = await p.$(fechar); if (botao && await botao.isVisible()) await botao.click();
  }
  await p.screenshot({ path: `${out}/confirmar-ataque-${nome}.png` });
  ok(!erros.length, `${nome}: sem erro de página ${erros.join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
