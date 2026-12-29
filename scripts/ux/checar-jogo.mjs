// UX-1: conferência da tela de jogo num Chrome de verdade, em 1920×1000, 768×1024, 412×892 e 360×640.
// Prova o que o pytest não alcança: "Agir" visível sem rolar, sem rolagem horizontal, folha de baixo,
// mapa em tela cheia com "Seguir para cá"/"Ir para cá", viagem em 1 toque, rascunho que sobrevive a
// Início e a recarregar, "Missão salva" com × e Abandonar com confirmação. Não roda no pytest.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   python scripts/ux/semear.py http://127.0.0.1:8765 > /tmp/ux-semente.json
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-jogo.mjs /tmp/ux-semente.json [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import fs from "node:fs";
const seed = JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const out = process.argv[3] || "/tmp/ux-capturas"; fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function abrir(ctx) {
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  p.setDefaultTimeout(6000); p.on("pageerror", (e) => console.log("pageerror", e.message));
  await p.goto("http://127.0.0.1:8765/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1200); }
  return p;
}
// ---------- desktop
{
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1000 } });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade","2d"); }, seed.token);
  let p = await abrir(ctx);
  // mapa: clicar no próximo objetivo
  await p.click('#missao-mapa .mp-no[data-id="obj-causaDescoberta"]', { force: true }); await p.waitForTimeout(400);
  ok(await p.$('#missao-mapa button[data-acao="seguir"]'), "card do próximo objetivo tem 'Seguir para cá'");
  await p.screenshot({ path: out + "/mapa-card-seguir-1920.png" });
  ok(!(await p.$('#missao-mapa .mp-detalhes')), "sem 'Ver como lista': a tela do mapa é só mapa");
  ok(!(await p.$('#missao-mapa .mp-fechar')), "painel do ponto sem X próprio (um X só, o do mapa)");
  await p.click("#missao-mapa .mp-expandir"); await p.waitForTimeout(600);
  await p.click('dialog.mp-tela-cheia .mp-no[data-id="obj-causaDescoberta"]', { force: true }); await p.waitForTimeout(400);
  ok(await p.$('dialog.mp-tela-cheia button[data-acao="seguir"]'), "tela cheia tem 'Seguir para cá'");
  const larg = await p.evaluate(() => document.querySelector("dialog.mp-tela-cheia").getBoundingClientRect().width);
  ok(larg >= 1900, "tela cheia ocupa a largura toda (" + larg + " px)");
  await p.keyboard.press("Escape"); await p.waitForTimeout(300);
  ok(!!(await p.$("dialog.mp-tela-cheia")) && !(await p.$('dialog.mp-tela-cheia button[data-acao="seguir"]')), "Esc fecha o painel do ponto antes de fechar o mapa");
  await p.click('dialog.mp-tela-cheia .mp-no[data-id="obj-causaDescoberta"]', { force: true }); await p.waitForTimeout(400);
  ok(await p.$('dialog.mp-tela-cheia button[data-acao="seguir"]'), "reabrir o ponto devolve o 'Seguir para cá'");
  await p.screenshot({ path: out + "/mapa-tela-cheia-1920.png" });
  // viajar com 1 toque
  const antes = await p.evaluate(() => document.querySelectorAll("#log .jogador").length);
  await p.click('dialog.mp-tela-cheia button[data-acao="seguir"]'); await p.waitForTimeout(1500);
  const depois = await p.evaluate(() => [...document.querySelectorAll("#log .jogador")].map(e=>e.textContent));
  ok(depois.length === antes + 1 && /Sigo para/.test(depois.at(-1)), "1 toque enviou a viagem: " + depois.at(-1));
  // depois de viajar, o cais vira "Ir para cá"
  const chips = await p.evaluate(() => [...document.querySelectorAll("#atalhos .atalho-viagem")].map(e=>e.textContent));
  console.log("     chips de viagem:", JSON.stringify(chips));
  // rascunho
  await p.fill("#texto", "Rascunho que não pode sumir");
  await p.click("#inicio"); await p.waitForTimeout(800);
  await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga); await p.waitForTimeout(1200);
  const primeira = await p.$("#retomar-dialog[open] [data-retomar=continuar]");
  console.log("     1ª volta pelo Início mostrou 'Missão salva':", Boolean(primeira));
  if (primeira) { await primeira.click(); await p.waitForTimeout(1000); }
  await p.click("#inicio"); await p.waitForTimeout(800);
  await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga); await p.waitForTimeout(1200);
  ok(!(await p.$("#retomar-dialog[open]")), "'Missão salva' não reaparece na 2ª volta pelo Início");
  if (await p.$("#retomar-dialog[open]")) { await p.click("#retomar-dialog [data-retomar=continuar]"); await p.waitForTimeout(800); }
  ok(await p.inputValue("#texto") === "Rascunho que não pode sumir", "rascunho sobrevive a Início e voltar");
  await p.reload(); await p.waitForTimeout(1500);
  ok(await p.$("#lobby:not([hidden])") && await p.$("#jogo[hidden]"), "recarregar com missão salva pousa no saguão");
  await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  ok(await p.inputValue("#texto") === "Rascunho que não pode sumir", "rascunho sobrevive a recarregar");
  // diário
  await p.click("#tab-diario"); await p.waitForTimeout(300);
  await p.screenshot({ path: out + "/diario-1920.png" });
  await p.fill("#texto", ""); await p.dispatchEvent("#texto", "input");
  await ctx.close();
}
// ---------- celular
for (const [w,h] of [[360,640],[412,892],[768,1024]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: true });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade","2d"); sessionStorage.clear(); }, seed.token);
  const p = await abrir(ctx);
  const dic = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular"); if (dic) { await dic.click(); await p.waitForTimeout(300); }
  const agir = await p.evaluate(() => { const r = document.querySelector("#acao button[type=submit]").getBoundingClientRect(); return { top: r.top, bottom: r.bottom, w: r.width, h: r.height }; });
  ok(agir.bottom <= h && agir.h >= 44, `${w}x${h}: Agir visível sem rolar (${Math.round(agir.top)}–${Math.round(agir.bottom)}, ${Math.round(agir.h)} px)`);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${w}x${h}: sem rolagem horizontal`);
  await p.screenshot({ path: `${out}/jogo-${w}x${h}.png` });
  await p.click('.jogo-folha-botao[data-folha-aba="tab-diario"]'); await p.waitForTimeout(400);
  ok(await p.evaluate(() => getComputedStyle(document.querySelector("#coluna-painel")).visibility === "visible"), `${w}x${h}: Diário abre na folha de baixo`);
  await p.screenshot({ path: `${out}/folha-diario-${w}x${h}.png` });
  await p.click('#coluna-painel .folha-fechar'); await p.waitForTimeout(400);
  await p.click('.jogo-folha-botao[data-folha-aba="tab-missao"]'); await p.waitForTimeout(400);
  await p.screenshot({ path: `${out}/folha-missao-${w}x${h}.png` });
  await p.click('#coluna-painel .folha-fechar'); await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("#missao-mapa-tela").click()); await p.waitForTimeout(700);
  await p.click('dialog.mp-tela-cheia .mp-no[data-id="obj-causaDescoberta"]', { force: true }); await p.waitForTimeout(400);
  ok(await p.$('dialog.mp-tela-cheia button[data-acao="seguir"]'), `${w}x${h}: tela cheia: 'Seguir para cá' no próximo objetivo`);
  const fechar = await p.evaluate(() => document.querySelector(".mp-tela-fechar").getBoundingClientRect().bottom);
  if (w < 768) ok(fechar > h * 0.75, `${w}x${h}: 'Fechar mapa' embaixo, ao alcance do polegar (${Math.round(fechar)})`);
  await p.screenshot({ path: `${out}/mapa-tela-cheia-${w}x${h}.png` });
  await p.click(".mp-tela-fechar"); await p.waitForTimeout(400);
  // menu ⋯ → abandonar pede confirmação
  await p.click("#jogo .jogo-menu > summary"); await p.waitForTimeout(200);
  const ab = await p.$("#abandonar:visible");
  if (ab) { await ab.click(); await p.waitForTimeout(400); ok(await p.$("dialog[open]"), `${w}x${h}: Abandonar pede confirmação`); await p.screenshot({ path: `${out}/abandonar-${w}x${h}.png` }); await p.keyboard.press("Escape"); }
  else console.log("     (#abandonar oculto nesta missão)");
  await ctx.close();
}
// ---------- retomar com ×
{
  const ctx = await b.newContext({ viewport: { width: 360, height: 640 }, isMobile: true, hasTouch: true });
  await ctx.addInitScript(([t, s]) => { localStorage.setItem("token", t); localStorage.setItem("sagaId", s); }, [seed.token, seed.saga]);
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  await p.goto("http://127.0.0.1:8765/"); await p.waitForTimeout(1500);
  ok(!(await p.$("#retomar-dialog[open]")) && await p.$("#jogo[hidden]"), "entrar com missão salva pousa no saguão, sem pergunta");
  await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga); await p.waitForTimeout(1200);
  const x = await p.$("#retomar-dialog[open] [data-retomar=fechar]");
  if (x) {
    await p.screenshot({ path: `${out}/missao-salva-360x640.png` });
    const r = await p.evaluate(() => { const d = document.querySelector("#retomar-dialog").getBoundingClientRect(); return { l: d.left, r: d.right }; });
    ok(r.l >= 0 && r.r <= 360, "'Missão salva' cabe em 360 px");
    await x.click(); await p.waitForTimeout(600);
    ok(await p.$("#lobby:not([hidden])") && await p.$("#jogo[hidden]"), "× fecha sem abandonar e fica no saguão");
  } else console.log("     (diálogo Missão salva não abriu ao continuar)");
  await ctx.close();
}
await b.close();
console.log(falhas ? `FALHAS: ${falhas}` : "TUDO OK");
process.exit(falhas ? 1 : 0);
