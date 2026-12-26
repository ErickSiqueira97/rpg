// Cartão 191 (Varredura Visual): respiro único da barra fixa de baixo.
// Em 360×640 e 412×892 confere, com o servidor falso:
//   - o token --respiro-barra-fixa existe e é maior que a altura real da barra
//     (.lobby-nav), com folga de pelo menos um passo da escala (--espaco-grupo);
//   - #lobby, body e o scroll-padding da página usam o mesmo valor do token;
//   - rolando até o fim de Heróis, Ficha (hub), Duelos, Treino e Conta-nova,
//     NENHUM elemento visível fica atrás da barra fixa (sobreposição = 0);
//   - no computador (1366×768) não há barra de baixo e o token não se aplica.
// Servidor local, modo falso e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-barra-fixa.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/barra-fixa";
fs.mkdirSync(out, { recursive: true });

const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: corpo ? JSON.stringify(corpo) : undefined, headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const t = await r.text(); try { return JSON.parse(t); } catch { return {}; }
}

const sufixo = Date.now().toString(36);
const contaHeroi = await api("/api/cadastro", { usuario: "bfcheca" + sufixo, senha: "segredo123" });
await api("/api/personagens", { nome: "Taro Barra", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "auditoria", atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, contaHeroi.token);
const contaNova = await api("/api/cadastro", { usuario: "bfnova" + sufixo, senha: "segredo123" });

const CHROME = process.env.CHROME || undefined;
const b = await chromium.launch(CHROME ? { executablePath: CHROME, args: ["--no-sandbox"] } : { args: ["--no-sandbox"] });

async function abrir(token, vw, vh) {
  const ctx = await b.newContext({ viewport: { width: vw, height: vh }, isMobile: vw < 800, hasTouch: vw < 800 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1)/, (r) => r.abort());
  await ctx.addInitScript((t) => localStorage.setItem("token", t), token);
  const p = await ctx.newPage();
  p.setDefaultTimeout(PRAZO);
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await esperar(p, () => document.querySelector("#lobby:not([hidden])") || [...document.querySelectorAll("button")].some((e) => /Li e aceito/.test(e.textContent) && e.getBoundingClientRect().height > 0));
  await p.evaluate(() => { const x = [...document.querySelectorAll("button")].find((e) => /Li e aceito/.test(e.textContent) && e.getBoundingClientRect().height > 0); if (x) x.click(); });
  await esperar(p, () => { const n = document.querySelector("#lobby"); return n && !n.hidden; });
  await p.waitForTimeout(700);
  return [ctx, p];
}

async function sobreposicao(p, seletorRaiz) {
  await p.evaluate(async () => {
    window.scrollTo(0, document.documentElement.scrollHeight);
    await new Promise((r) => setTimeout(r, 250));
    window.scrollTo(0, document.documentElement.scrollHeight);
  });
  await p.waitForTimeout(300);
  return p.evaluate((raizSel) => {
    const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility({ visibilityProperty: true }); };
    const nav = document.querySelector("#lobby .lobby-nav");
    const topoBarra = nav && vis(nav) ? nav.getBoundingClientRect().top : innerHeight;
    const raiz = document.querySelector(raizSel);
    if (!raiz || !vis(raiz)) throw new Error("Tela ausente: " + raizSel);
    let pior = 0;
    const andar = (el) => {
      for (const filho of el.children) {
        if (!vis(filho)) continue;
        const cs = getComputedStyle(filho);
        if (cs.position === "fixed" || cs.position === "sticky") { andar(filho); continue; }
        const r = filho.getBoundingClientRect();
        if (r.top < innerHeight) pior = Math.max(pior, Math.round(r.bottom - topoBarra));
        andar(filho);
      }
    };
    andar(raiz);
    return pior;
  }, seletorRaiz);
}

for (const [vw, vh, nome] of [[360, 640, "360"], [412, 892, "412"]]) {
  const [ctx, p] = await abrir(contaHeroi.token, vw, vh);
  const medidas = await p.evaluate(() => {
    const px = (v) => Math.round(parseFloat(v) || 0);
    return {
      token: px(getComputedStyle(document.querySelector("#lobby")).paddingBottom),
      body: px(getComputedStyle(document.body).paddingBottom),
      scroll: px(getComputedStyle(document.documentElement).scrollPaddingBottom),
      barra: Math.round(document.querySelector(".lobby-nav").getBoundingClientRect().height),
    };
  });
  ok(medidas.token > medidas.barra + 8, `${nome}: respiro do #lobby (${medidas.token}px) supera a barra (${medidas.barra}px) com folga`);
  ok(medidas.token === medidas.body && medidas.token === medidas.scroll, `${nome}: #lobby, body e scroll-padding no mesmo token (${medidas.token}px)`);
  ok(await sobreposicao(p, "#tela-herois") <= 0, `${nome}: Heróis rolado até o fim sem nada atrás da barra`);
  await p.screenshot({ path: `${out}/barra-fixa-${nome}-herois-fim.png` });
  await p.evaluate(() => window.scrollTo(0, 0));
  await p.locator("#tela-herois .card-personagem .ficha-nome").first().click();
  await p.locator("#hub").waitFor({ state: "visible" });
  await p.waitForTimeout(600);
  ok(await sobreposicao(p, "#hub") <= 0, `${nome}: Ficha (hub) rolada até o fim sem nada atrás da barra`);
  await p.screenshot({ path: `${out}/barra-fixa-${nome}-ficha-fim.png` });
  await p.evaluate(() => { const t = document.querySelector("#tela-tab-duelos"); if (t) t.click(); });
  await p.waitForTimeout(900);
  ok(await sobreposicao(p, "#tela-duelos") <= 0, `${nome}: Duelos/Treino rolados até o fim sem nada atrás da barra`);
  await p.screenshot({ path: `${out}/barra-fixa-${nome}-duelos-fim.png` });
  await ctx.close();

  const [ctx2, p2] = await abrir(contaNova.token, vw, vh);
  ok(await sobreposicao(p2, "#tela-herois") <= 0, `${nome}: Conta-nova rolada até o fim sem nada atrás da barra`);
  await p2.screenshot({ path: `${out}/barra-fixa-${nome}-conta-nova-fim.png` });
  await ctx2.close();
}

const [ctxD, pD] = await abrir(contaHeroi.token, 1366, 768);
const desktop = await pD.evaluate(() => {
  const nav = document.querySelector("#lobby .lobby-nav");
  return { navFixa: nav ? getComputedStyle(nav).position : "fixed", lobby: Math.round(parseFloat(getComputedStyle(document.querySelector("#lobby")).paddingBottom) || 0) };
});
ok(desktop.navFixa !== "fixed" && desktop.lobby <= 24, `desktop: sem barra fixa de baixo e sem respiro dela (nav=${desktop.navFixa}, padding=${desktop.lobby}px)`);
await ctxD.close();

await b.close();
console.log(falhas === 0 ? "BARRA FIXA: tudo OK" : `BARRA FIXA: ${falhas} FALHA(S)`);
process.exit(falhas === 0 ? 0 : 1);
