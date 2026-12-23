// Reteste do staging e53992b (10/12/2026), prompt 03: o título "Seus heróis" da coluna dos heróis tem o mesmo
// tamanho e a mesma altura nas três abas do hub (Mochila, Técnicas e Missão), em 1440×900 e 1920×1080. Antes eram
// 46 px em Mochila e Missão e 24 px em Técnicas. O tamanho é o token --fs-titulo-secao (1,45rem).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-hub-titulo.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/hub-titulo";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "hti" + Date.now().toString(36), senha: "senha-de-teste-123" });
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of [[1440, 900], [1920, 1080]]) {
  const tam = `${w}×${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  await p.goto(BASE + "/");
  await p.waitForSelector("#hub-tab-mochila", { state: "attached" });
  await p.waitForTimeout(1200);
  const medidas = {};
  for (const aba of ["mochila", "tecnicas", "missao"]) {
    await p.evaluate((a) => document.querySelector("#hub-tab-" + a).click(), aba);
    await p.waitForTimeout(800);
    medidas[aba] = await p.evaluate(() => {
      const e = document.querySelector("#sec-personagens");
      if (!e || !e.checkVisibility()) return null;
      const r = e.getBoundingClientRect();
      const token = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--fs-titulo-secao")) * parseFloat(getComputedStyle(document.documentElement).fontSize);
      return { fs: parseFloat(getComputedStyle(e).fontSize), top: Math.round(r.top + scrollY), token };
    });
    await p.screenshot({ path: `${out}/hub-titulo-${w}-${aba}.png` });
  }
  const [m, t, x] = [medidas.mochila, medidas.tecnicas, medidas.missao];
  const lista = Object.entries(medidas).map(([a, v]) => `${a} ${v ? v.fs + "px/top " + v.top : "-"}`).join(", ");
  ok(m && t && x && m.fs === t.fs && t.fs === x.fs, `${tam} "Seus heróis" do mesmo tamanho nas 3 abas (${lista})`);
  ok(m && t && x && Math.abs(m.top - t.top) <= 1 && Math.abs(t.top - x.top) <= 1, `${tam} "Seus heróis" na mesma altura nas 3 abas`);
  ok(m && m.token > 0 && Math.abs(m.fs - m.token) < 0.5, `${tam} o tamanho é o token --fs-titulo-secao (${m?.token}px)`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
