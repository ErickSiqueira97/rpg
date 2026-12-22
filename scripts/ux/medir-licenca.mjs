// Licença SRD no canto inferior direito: confere posição, sobreposição e o painel
// aberto nas telas principais × 3 tamanhos. Uso: BASE=http://127.0.0.1:8767 node medir-licenca.mjs [pasta]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || "/tmp/pw/node_modules", "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8767";
const out = process.argv[2] || "/tmp/licenca";
fs.mkdirSync(out, { recursive: true });

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}
const usuario = "lic" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const termo = await api("/api/termo");
await api("/api/eu/termo", { versao: termo.versao }, token);
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h } });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("rpg-tema", "dark"); }, token);
  const p = await ctx.newPage();
  await p.goto(BASE + "/");
  await p.waitForSelector("#lobby:not([hidden])", { timeout: 20000 });
  await p.waitForTimeout(600);
  const medir = () => p.evaluate(() => {
    const f = document.querySelector("body > footer");
    const s = f?.querySelector("summary");
    const r = s?.getBoundingClientRect();
    const visivel = !!f && f.checkVisibility() && getComputedStyle(f).position === "fixed";
    return { visivel, x: r ? Math.round(r.right) : 0, y: r ? Math.round(r.bottom) : 0, w: innerWidth, h: innerHeight,
      texto: s?.textContent.trim() || "" };
  });
  let m = await medir();
  ok(m.visivel && m.texto === "Licença SRD", `${w}×${h} herois: link fixo visível ("${m.texto}")`);
  ok(m.x >= m.w - 40 && m.x <= m.w, `${w}×${h} herois: canto direito (right=${m.x}/${m.w})`);
  if (w < 768) { const nav = await p.evaluate(() => Math.round(document.querySelector(".lobby-nav").getBoundingClientRect().top)); ok(m.y <= nav - 4, `${w}×${h} herois: acima da navegação (link bottom=${m.y}, nav top=${nav})`); }
  await p.screenshot({ path: `${out}/licenca-herois-${w}.png` });
  // Aberto: o texto legal aparece e segue o mesmo destino.
  await p.evaluate(() => document.querySelector("body > footer summary").click());
  await p.waitForTimeout(400);
  const aberto = await p.evaluate(() => {
    const t = document.querySelector("#credito-srd");
    const r = t?.getBoundingClientRect();
    return { aberto: !!t?.closest("details")?.open, visivel: !!t && t.checkVisibility(),
      dentro: !!r && r.left >= 0 && r.right <= innerWidth + 1 && r.top >= 0, href: t?.querySelector("a")?.href || "" };
  });
  ok(aberto.aberto && aberto.visivel && aberto.dentro && aberto.href.includes("dndbeyond.com/srd"), `${w}×${h} herois: painel aberto na tela, destino o mesmo (${aberto.href.slice(0, 40)})`);
  await p.screenshot({ path: `${out}/licenca-aberta-${w}.png` });
  await p.evaluate(() => document.querySelector("body > footer summary").click());
  // Rankings
  await p.click("#tela-tab-rankings");
  await p.waitForTimeout(1200);
  m = await medir();
  ok(m.visivel, `${w}×${h} rankings: link fixo visível`);
  await p.screenshot({ path: `${out}/licenca-rankings-${w}.png` });
  // Missão: o link SOME (o canto é da caixa de ação).
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForTimeout(1500);
  const naMissao = await p.evaluate(() => { const f = document.querySelector("body > footer"); return !!f && f.checkVisibility(); });
  ok(!naMissao, `${w}×${h} missao: link fora da tela da missão`);
  await ctx.close();
}
await browser.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
