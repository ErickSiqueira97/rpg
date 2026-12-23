// Fase C9: abre a Loja em 360×640, 412×892 e 1280×800, toca em armas e confere que o detalhe mostra a
// Maestria da arma (SRD 5.2), sem rolar para o lado.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-c9.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-c9";
const tamanhos = [[360, 640], [412, 892], [1280, 800]];
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const ESPERADO = { "Maça": "Enfraquecer", "Bordão": "Derrubar", "Adaga": "Corte Ligeiro" };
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
  const { token } = await api("/api/cadastro", { usuario: "c9_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  p.on("pageerror", (e) => falha(onde, String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1200); }
  await p.evaluate(() => document.querySelector("#abrir-loja").click());
  await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#loja-tab-equipamentos").click());
  await p.waitForTimeout(800);
  for (const [nome, maestria] of Object.entries(ESPERADO)) {
    const busca = p.locator("#loja-painel-runas input[type=search], #loja-painel-runas input[type=text]").first();
    await busca.fill(nome); await p.waitForTimeout(500);
    const tocou = await p.evaluate((n) => {
      const b = [...document.querySelectorAll("#loja-painel-runas .loja-celula")]
        .find((c) => (c.querySelector(".inv-celula-nome")?.textContent || "").trim().toLocaleLowerCase("pt-BR") === n.toLocaleLowerCase("pt-BR"));
      if (b) b.click();
      return !!b;
    }, nome);
    if (!tocou) { falha(onde, `sem cartão "${nome}": ` + await p.evaluate(() => [...document.querySelectorAll("#loja-painel-runas .inv-celula-nome")].map((c) => c.textContent).join("; "))); continue; }
    await p.waitForTimeout(700);
    const r = await p.evaluate(() => ({ texto: (document.querySelector(".loja-detalhe")?.textContent || "").replace(/\s+/g, " "),
      largura: document.documentElement.scrollWidth - innerWidth }));
    if (!r.texto.includes("Maestria") || !r.texto.includes(maestria)) falha(onde, `${nome} sem "Maestria ${maestria}"`);
    else console.log(`${onde} ${nome}: Maestria ${maestria}`);
    if (r.largura > 1) falha(onde, `página rola ${r.largura}px para o lado`);
    if (nome === "Bordão") {
      await p.evaluate(() => document.querySelector(".loja-detalhe")?.scrollIntoView({ block: "start" }));
      await p.waitForTimeout(300);
      await p.screenshot({ path: `${out}/loja-maestria-${onde}.png` });
    }
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
