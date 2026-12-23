// Fase C4: percorre o carrossel de sagas em 360×640, 412×892 e 1280×800 e falha se uma saga nova não aparecer,
// se aparecer liberada para quem não tem o rank, se a página rolar para o lado ou se der erro de página.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-c4.mjs [pasta-de-capturas] [titulo,titulo...]
// Fase C5/C6/C8: ABA=grupo (aba Campanha) confere o carrossel das campanhas em grupo; ABA=aventuras, o das missões solo (aba Heróis, painel Missão).
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-c4";
const titulos = (process.argv[3] || "O Cerco de Urdume").split(",");
const tamanhos = [[360, 640], [412, 892], [1280, 800]];
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const ABA = process.env.ABA || "saga";
const ITENS = ABA === "grupo" ? "#grupo-catalogo .carrossel-item"
  : ABA === "aventuras" ? "#prep-catalogo .carrossel-item" : "#tela-saga .carrossel-item";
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
  const { token } = await api("/api/cadastro", { usuario: "c4_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.removeItem("sagaId"); }, token);
  const p = await ctx.newPage();
  p.on("pageerror", (e) => falha(onde, String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1200); }
  // As missões solo ficam no hub do herói (aba Heróis, painel Missão), não na aba Aventuras.
  await p.evaluate((a) => document.querySelector("#tela-tab-" + (a === "aventuras" ? "herois" : a)).click(), ABA);
  await p.waitForTimeout(1500);
  if (ABA === "aventuras") { await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500); }
  for (const titulo of titulos) {
    const i = await p.evaluate(([t, sel]) => [...document.querySelectorAll(sel)]
      .findIndex((it) => (it.querySelector(".carta-titulo") || {}).textContent?.trim() === t), [titulo, ITENS]);
    if (i < 0) { falha(onde, `"${titulo}" fora do carrossel`); continue; }
    await p.evaluate(([i, sel]) => document.querySelectorAll(sel)[i].scrollIntoView({ block: "center", inline: "center" }), [i, ITENS]);
    await p.waitForTimeout(700);
    const r = await p.evaluate(([i, sel]) => {
      const it = document.querySelectorAll(sel)[i];
      const jogar = [...it.querySelectorAll("button")].some((bt) => /^jogar/i.test(bt.textContent.trim()) && !bt.disabled);
      return { jogar, texto: it.textContent.replace(/\s+/g, " ").slice(0, 160),
               largura: document.documentElement.scrollWidth - innerWidth };
    }, [i, ITENS]);
    if (r.jogar) falha(onde, `"${titulo}" oferece Jogar para herói sem o rank`);
    if (r.largura > 1) falha(onde, `página rola ${r.largura}px para o lado`);
    console.log(onde + " " + titulo + ": " + r.texto);
    await p.screenshot({ path: `${out}/${titulo.replace(/\W+/g, "-")}-${onde}.png` });
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
