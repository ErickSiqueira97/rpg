// Fase C1 (Bestiário): enfrenta o Guardião do Farol pela API, abre Perfil > Bestiário em 360×640, 412×892 e
// 1280×800 e falha se a grade não tiver 4 colunas no celular e 8 no desktop (UX5-04: grade densa), se os cartões tiverem alturas
// diferentes, se um "?" mostrar nome, se a ficha não abrir com PV, CA, ataque e dano, ou se a página rolar
// para o lado.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-c1.mjs [pasta-de-capturas] [360x640,412x892,1280x800]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-c1";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
const BASE = process.env.BASE || "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", accept: "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };

for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  const celular = w < 800;
  const { token } = await api("/api/cadastro", { usuario: "c1_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "farol-de-vespera" }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { texto: "Ataco o Guardião do Farol de Véspera com a espada." }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.removeItem("sagaId"); }, token);
  const p = await ctx.newPage();
  p.on("pageerror", (e) => falha(onde, String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1200); }
  await p.evaluate(() => document.querySelector("#abrir-perfil").click());
  await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#perfil-tab-bestiario").click());
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => {
    const achados = [];
    const conta = document.querySelector("#bestiario-conta").textContent;
    if (!/^1 de \d+ encontradas$/.test(conta)) achados.push("contador estranho: " + conta);
    const grades = [...document.querySelectorAll(".bestiario-grade")].filter((g) => g.checkVisibility());
    const colunas = new Set(grades.map((g) => getComputedStyle(g).gridTemplateColumns.split(" ").length));
    const alturas = new Set([...document.querySelectorAll(".bestiario-grade > li")].filter((li) => li.checkVisibility()).map((li) => Math.round(li.getBoundingClientRect().height)));
    if (alturas.size > 1) achados.push("cartões com alturas diferentes: " + [...alturas].join(", "));
    document.querySelectorAll(".bestiario-carta.oculta").forEach((c) => {
      // UX5-04: a não encontrada é uma silhueta sem texto, lida como "Ainda não encontrada".
      if (c.textContent.trim() || c.getAttribute("aria-label") !== "Ainda não encontrada") achados.push("\"?\" mostra algo: " + c.textContent);
    });
    document.querySelectorAll("#perfil-bestiario *").forEach((el) => {
      if (getComputedStyle(el).textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1) achados.push("reticências: " + el.textContent.trim().slice(0, 40));
    });
    const dialogo = document.querySelector("#perfil-dialog");
    if (dialogo.scrollWidth > dialogo.clientWidth + 1) achados.push("o perfil rola para o lado");
    // Nome partido no meio da palavra ("Contrabandis/ta"): cada palavra cabe inteira na largura do cartão.
    document.querySelectorAll(".bestiario-nome").forEach((n) => {
      const r = document.createRange(); r.selectNodeContents(n);
      const linhas = new Set([...r.getClientRects()].map((q) => Math.round(q.top))).size;
      const palavras = n.textContent.trim().split(/\s+/).length;
      if (linhas > palavras) achados.push("nome partido no meio da palavra: " + n.textContent);
    });
    return { achados, colunas: [...colunas] };
  });
  r.achados.forEach((a) => falha(onde, a));
  const esperadas = celular ? 4 : 8;
  if (r.colunas.length !== 1 || r.colunas[0] !== esperadas) falha(onde, `grade com ${r.colunas.join("/")} colunas (esperado ${esperadas})`);
  await p.screenshot({ path: `${out}/bestiario-${onde}.png` });
  await p.evaluate(() => document.querySelector("button.bestiario-carta").click());
  await p.waitForTimeout(800);
  const f = await p.evaluate(() => {
    // UX5-04: a ficha abre na folha de baixo (rpgFolha).
    const ficha = document.querySelector("dialog.folha-bestiario[open] .bestiario-ficha") || document.querySelector("#bestiario-ficha .bestiario-ficha");
    if (!ficha || ficha.closest("[hidden]")) return "a ficha não abriu";
    const rotulos = [...ficha.querySelectorAll("dt")].map((d) => d.textContent);
    const faltam = ["PV", "CA", "Ataque", "Dano", "Resistências", "Mundo", "Onde aparece"].filter((x) => !rotulos.includes(x));
    return faltam.length ? "ficha sem " + faltam.join(", ") : "";
  });
  if (f) falha(onde, f);

  await p.screenshot({ path: `${out}/bestiario-ficha-${onde}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
