// Rejogada do Caju (28/12, Horto Borrado): beber a poção pela Mochila na missão, em 360×640, 412×892 e 1366×768.
// 1. O botão "Poço x/3" da fileira (Missão · Mochila · Árvore · Diário) sobe na hora: 1/3 → 2/3, sem esperar turno.
// 2. O aviso rápido (toast) da poção nunca cobre a fileira de abas enquanto aparece.
// Não roda no pytest. Cada tela usa uma semente nova (scripts/ux/semear_chamado.py com SEMEAR_POCAO=1).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-poco-aviso.mjs [pasta-de-capturas]      (BASE= muda o servidor)
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux-poco-aviso"; fs.mkdirSync(out, { recursive: true });
const repo = process.env.REPO || path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const semear = (nome) => JSON.parse(execFileSync(process.env.PYTHON || "python3", [path.join(repo, "scripts/ux/semear_chamado.py"), BASE, nome],
  { env: { ...process.env, SEMEAR_POCAO: "1", DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ux/rpg.sqlite" } }).toString());
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const telas = [["360x640", 360, 640], ["412x892", 412, 892], ["1366x768", 1366, 768]];
for (const [nome, width, height] of telas) {
  const seed = semear("uxp" + String(Date.now()).slice(-7));
  const ctx = await b.newContext({ viewport: { width, height } });
  await ctx.route((url) => !url.href.startsWith(BASE), (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage();
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  const POCO = "#jogo:not([hidden]) .jogo-folha-poco:not([hidden])";
  const numPoco = () => p.evaluate((s) => { const n = document.querySelector(s + " .jogo-folha-poco-num"); return n ? n.textContent.trim() : null; }, POCO);
  // A carga inicial do saguão pode chegar depois e esconder a missão: abre de novo até ela ficar.
  for (let i = 0; i < 3 && !(await p.$(POCO)); i++) {
    if (await p.$("#jogo[hidden]")) await p.evaluate((id) => abrirSaga(id), seed.saga);
    await p.waitForSelector(POCO, { timeout: 10000 }).catch(() => {});
    await p.waitForTimeout(1500);
  }
  ok(await numPoco() === "1/3", `${nome}: antes da poção, o botão mostra Poço 1/3 (${await numPoco()})`);
  // O caminho real do botão "Usar" da Mochila na missão (app.js: acaoMissao → preencherPainel + aviso rápido).
  await p.evaluate(() => acaoMissao("/usar", { item: "Poção de Cura" }));
  await p.waitForSelector("#aviso-rapido:not([hidden])", { timeout: 15000 }).catch(() => {});
  await p.waitForTimeout(300); // a entrada do aviso (200 ms)
  ok(await numPoco() === "2/3", `${nome}: depois da poção, o botão mostra Poço 2/3 sem esperar turno (${await numPoco()})`);
  // A fileira: o botão Poço e as abas Missão · Mochila · Árvore · Diário (no computador, no topo da coluna da direita).
  const medir = () => p.evaluate(() => {
    const aviso = document.querySelector("#aviso-rapido:not([hidden])");
    const abas = [...document.querySelectorAll("#jogo:not([hidden]) .coluna-painel > .jogo-folha-poco, #jogo:not([hidden]) .jogo-folhas > button, #jogo:not([hidden]) .jogo-folhas [role=tab], #tab-missao, #tab-inventario, #tab-tecnicas, #tab-diario")]
      .filter((e) => !e.hidden && e.getClientRects().length);
    if (!aviso || abas.length < 5) return { aviso: !!aviso, abas: abas.length };
    const a = aviso.getBoundingClientRect();
    const cobertas = abas.filter((e) => { const f = e.getBoundingClientRect(); return a.left < f.right && f.left < a.right && a.top < f.bottom && f.top < a.bottom; })
      .map((e) => e.textContent.trim());
    return { aviso: true, abas: abas.length, cobertas, a: [a.top, a.bottom, a.left, a.right].map(Math.round),
      dentro: a.top >= 0 && a.bottom <= innerHeight && a.left >= 0 && a.right <= innerWidth };
  });
  const conferir = (m, quando) => {
    ok(m.aviso && m.abas >= 5, `${nome}: ${quando}: aviso e as 5 abas da fileira na tela (${m.abas})`);
    ok(m.cobertas && !m.cobertas.length, `${nome}: ${quando}: o aviso não cobre aba nenhuma (aviso ${m.a} · cobre ${m.cobertas})`);
    ok(m.dentro, `${nome}: ${quando}: o aviso cabe inteiro na tela`);
  };
  conferir(await medir(), "aviso da poção");
  await p.screenshot({ path: path.join(out, `poco-aviso-${nome}.png`) });
  // O outro lado: um botão de ação no lugar padrão do aviso o manda para o lado oposto (no celular, para cima).
  await p.evaluate(() => {
    const a = document.querySelector("#aviso-rapido").getBoundingClientRect();
    const alvo = Object.assign(document.createElement("button"), { textContent: "alvo" });
    alvo.setAttribute("data-evitar-aviso", "");
    alvo.style.cssText = `position:fixed;left:${a.left}px;top:${a.top}px;width:${a.width}px;height:${a.height}px;opacity:0;pointer-events:none`;
    document.body.append(alvo);
    window.rpgAviso.mostrar("Aviso de teste no lado oposto.");
  });
  await p.waitForTimeout(300);
  conferir(await medir(), "aviso no lado oposto");
  await p.screenshot({ path: path.join(out, `poco-aviso-oposto-${nome}.png`) });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
