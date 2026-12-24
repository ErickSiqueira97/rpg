// Fase D4 (arte): percorre o carrossel de missões (Prova, contratos e rotinas) em 360×640, 412×892 e 1280×800
// e falha se um cartão ficar sem pintura, se a pintura não carregar ou se duas missões repetirem a mesma imagem.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-d4.mjs [pasta-de-capturas] [360x640,412x892,1280x800]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-d4";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
const BASE = process.env.BASE || "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };

for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  const celular = w < 800;
  const { token } = await api("/api/cadastro", { usuario: "d4_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.removeItem("sagaId"); }, token);
  const p = await ctx.newPage();
  p.on("pageerror", (e) => falha(onde, String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1200); }
  await p.evaluate(() => document.querySelector("#tela-tab-herois").click());
  await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click());
  await p.waitForTimeout(1200);
  if (!(await p.evaluate(() => document.querySelector(".missao-carrossel").checkVisibility()))) falha(onde, "carrossel de missões escondido");
  const total = await p.evaluate(() => document.querySelectorAll(".missao-carrossel .carrossel-item").length);
  if (total < 11) falha(onde, "carrossel de missões com só " + total + " cartões");
  const vistas = new Map();
  for (let i = 0; i < total; i++) {
    await p.evaluate((i) => {
      const it = document.querySelectorAll(".missao-carrossel .carrossel-item")[i];
      it.scrollIntoView({ block: "center", inline: "center" });
    }, i);
    await p.waitForTimeout(500);
    const r = await p.evaluate(async (i) => {
      const it = document.querySelectorAll(".missao-carrossel .carrossel-item")[i];
      const titulo = (it.querySelector(".carta-titulo") || {}).textContent || "?";
      const img = it.querySelector("svg image");
      const href = img && (img.getAttribute("href") || img.dataset.href || "");
      let ok = false;
      if (href) ok = await new Promise((res) => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = href; });
      return { titulo: titulo.trim(), href, ok };
    }, i);
    if (!r.href) { falha(onde, `"${r.titulo}" sem pintura`); continue; }
    if (!r.ok) falha(onde, `"${r.titulo}": pintura não carrega (${r.href})`);
    if (vistas.has(r.href)) falha(onde, `"${r.titulo}" repete a pintura de "${vistas.get(r.href)}"`);
    vistas.set(r.href, r.titulo);
    if (i % 4 === 0) {
      await p.evaluate(() => scrollTo(0, scrollY + document.querySelector(".missao-carrossel").getBoundingClientRect().top - 60));
      await p.waitForTimeout(400);
      await p.screenshot({ path: `${out}/missoes-${i + 1}-${onde}.png` });
    }
  }
  console.log(onde + ": " + vistas.size + " pinturas em " + total + " cartões");
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
