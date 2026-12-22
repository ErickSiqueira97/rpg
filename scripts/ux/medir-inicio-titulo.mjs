// Item 4 do Erick (Início × título no desktop): mede a sobreposição entre o botão
// Início (#inicio) e o título da missão (#saga-titulo) na barra da tela da missão,
// em larguras de janela × zooms (deviceScaleFactor), com um título LONGO de missão.
// Uso: BASE=http://127.0.0.1:8767 node medir-inicio-titulo.mjs
import { createRequire } from "node:module";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || "/tmp/pw/node_modules", "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8767";

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}
const usuario = "inicio" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const termo = await api("/api/termo");
await api("/api/eu/termo", { versao: termo.versao }, token);
const ficha = await api("/api/personagens", { nome: "Ilsa", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
if (!token || !saga.id) { console.error("semente falhou", saga); process.exit(1); }

const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
let pior = 0;
for (const zoom of [1, 1.1, 1.25, 1.5]) {
  for (const largura of [800, 900, 1024, 1100, 1366, 1920]) {
    const ctx = await browser.newContext({ viewport: { width: largura, height: 900 }, deviceScaleFactor: zoom });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage();
    await p.goto(BASE + "/");
    await p.waitForTimeout(1200);
    await p.evaluate((id) => window.abrirSaga ? abrirSaga(id) : null, saga.id);
    await p.waitForTimeout(1500);
    const m = await p.evaluate(() => {
      // Título longo à força: o pior caso de texto que a barra pode receber.
      const titulo = document.querySelector("#saga-titulo");
      if (titulo) titulo.textContent = "A Longa Geada de Vau das Candeias e o Despertar do Cervo Espectral";
      const a = document.querySelector("#inicio")?.getBoundingClientRect();
      const b = titulo?.getBoundingClientRect();
      if (!a || !b) return { erro: "elementos ausentes", a: !!a, b: !!b };
      const cruza = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      return { inicio: [Math.round(a.left), Math.round(a.right)], titulo: [Math.round(b.left), Math.round(b.right)], cruza: Math.round(cruza) };
    });
    if (m.cruza > pior) pior = m.cruza;
    console.log(`zoom ${zoom} largura ${largura}:`, JSON.stringify(m), m.cruza > 0 ? "*** CRUZA ***" : "ok");
    await ctx.close();
  }
}
await browser.close();
console.log(pior > 0 ? `PIOR CRUZAMENTO: ${pior}px` : "nenhum cruzamento em nenhuma condição");
