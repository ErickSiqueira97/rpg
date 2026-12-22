// Despeja a estrutura de #tela-rankings com as bordas calculadas dos blocos:
// quem tem border-top/bottom atravessando a largura (as "linhas" do Erick).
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
const usuario = "rk" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const termo = await api("/api/termo");
await api("/api/eu/termo", { versao: termo.versao }, token);
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);

const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const pagina = await browser.newPage({ viewport: { width: 412, height: 892 } });
await pagina.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("rpg-tema", "dark"); }, token);
await pagina.goto(BASE + "/");
await pagina.waitForSelector("#lobby:not([hidden])", { timeout: 20000 });
await pagina.click("#tela-tab-rankings");
await pagina.waitForTimeout(1500);
const dump = await pagina.evaluate(() => {
  const painel = document.querySelector("#tela-rankings");
  const base = painel.getBoundingClientRect();
  const linhas = [];
  const vistos = new Set();
  const descreve = (e, prof) => {
    if (vistos.has(e)) return;
    vistos.add(e);
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    const bt = parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== "none" ? s.borderTopWidth + "/" + s.borderTopColor : "";
    const bb = parseFloat(s.borderBottomWidth) > 0 && s.borderBottomStyle !== "none" ? s.borderBottomWidth + "/" + s.borderBottomColor : "";
    const sombra = s.boxShadow !== "none" ? s.boxShadow.slice(0, 40) : "";
    linhas.push({ prof, tag: e.tagName.toLowerCase(), id: e.id, cls: String(e.className).slice(0, 50),
      y: Math.round(r.top - base.top), h: Math.round(r.height), w: Math.round(r.width), bt, bb, sombra,
      bg: s.backgroundColor, texto: (e.textContent || "").trim().slice(0, 25) });
    if (prof < 4) for (const f of e.children) descreve(f, prof + 1);
  };
  for (const f of painel.children) descreve(f, 0);
  return { larguraPainel: Math.round(base.width), linhas };
});
console.log("largura do painel:", dump.larguraPainel);
for (const l of dump.linhas) {
  if (l.bt || l.bb || l.sombra) console.log(`prof${l.prof} y=${l.y} h=${l.h} w=${l.w} bt=[${l.bt}] bb=[${l.bb}] sombra=[${l.sombra}] ${l.tag}#${l.id}.${l.cls} | ${l.texto}`);
}
console.log("--- blocos principais ---");
for (const l of dump.linhas) {
  if (/rk-(abas|recortes|lista|podio|cabeca|minha)|^h[23]$/.test(l.cls + " " + l.tag)) console.log(`prof${l.prof} y=${l.y} h=${l.h} bt=[${l.bt}] bb=[${l.bb}] ${l.tag}.${l.cls} | ${l.texto}`);
}
await browser.close();
