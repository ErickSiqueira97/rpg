// Playtest do carrossel (Fase 4): jogar uma missão a partir do cartão, voltar ao lobby, ver o cartão
// "Em andamento" e retomar com "Continuar"; medir a troca de cartão (quadros longos e tarefas longas).
// Roda em 360×640 e 412×892, num servidor local ou no staging (BASE=https://...).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/playtest-carrossel.mjs [pasta-de-capturas] [360x640,412x892]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-playtest";
const tamanhos = (process.argv[3] || "360x640,412x892").split(",").map((t) => t.split("x").map(Number));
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
const MISSAO = "farol-de-vespera";
for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  const usuario = "play" + Date.now().toString(36);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true });
  await ctx.addInitScript((t) => {
    localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d");
    // Tarefas longas (> 50 ms) durante a troca de cartão.
    window.__longas = [];
    try { new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__longas.push(Math.round(e.duration)))).observe({ type: "longtask", buffered: true }); } catch {}
  }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  const abrirMissoes = async (recarregar = true) => {
    if (recarregar) { await p.goto(BASE + "/"); await p.waitForTimeout(1500); }
    // Com missão aberta, o jogo volta direto para ela: "Início" leva ao lobby, como o jogador faria.
    if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }
    await p.evaluate(() => { document.querySelector("#tela-tab-herois").click(); document.querySelector("#hub-tab-missao").click(); });
    await p.waitForSelector("#prep-catalogo .carrossel-item[data-atual]", { timeout: 8000 });
    await p.waitForTimeout(500);
  };
  const cartao = (titulo) => p.evaluate((t) => {
    const itens = [...document.querySelectorAll("#prep-catalogo .carrossel-item")];
    const i = itens.findIndex((f) => f.querySelector(".carta-titulo").textContent === t);
    const c = itens[i] && itens[i].querySelector(".carta-carrossel");
    return c ? { i, status: c.dataset.status, botao: (c.querySelector(".carta-acao") || {}).textContent || "" } : null;
  }, titulo);
  await abrirMissoes();
  const titulo = await p.evaluate(async (id) => ((await (await fetch("/api/missoes")).json()).missoes.find((m) => m.id === id) || {}).titulo, MISSAO);
  let c = await cartao(titulo);
  if (!c) { falha(onde, "cartão da missão não apareceu"); await ctx.close(); continue; }
  // Transição: três trocas pelas setas, medindo quadros e tarefas longas.
  await p.evaluate(() => { window.__longas.length = 0; });
  const quadros = await p.evaluate(async () => {
    const tempos = [];
    let ultimo = performance.now();
    let rodando = true;
    const medir = (t) => { tempos.push(t - ultimo); ultimo = t; if (rodando) requestAnimationFrame(medir); };
    requestAnimationFrame(medir);
    const prox = document.querySelector("#prep-catalogo .carrossel-proxima");
    const ant = document.querySelector("#prep-catalogo .carrossel-anterior");
    document.querySelector("#prep-catalogo .carrossel-bolinha").click();
    await new Promise((r) => setTimeout(r, 500));
    for (const botao of [prox, prox, ant]) { if (!botao.disabled) botao.click(); await new Promise((r) => setTimeout(r, 600)); }
    rodando = false;
    const ordenados = tempos.slice(1).sort((x, y) => x - y);
    return { quadros: ordenados.length, p95: Math.round(ordenados[Math.floor(ordenados.length * 0.95)] || 0), pior: Math.round(ordenados[ordenados.length - 1] || 0) };
  });
  const longas = await p.evaluate(() => window.__longas.slice());
  console.log(onde, "transição", JSON.stringify(quadros), "tarefas longas", JSON.stringify(longas));
  if (quadros.p95 > 50) falha(onde, "troca de cartão engasgando (p95 de " + quadros.p95 + " ms por quadro)");
  // Jogar pelo cartão: escolhe, desce até "Preparar e iniciar" e inicia.
  c = await cartao(titulo);
  await p.click(`#prep-catalogo .carrossel-bolinha >> nth=${c.i}`);
  await p.waitForTimeout(700);
  await p.click("#prep-catalogo .carrossel-item[data-atual] .carta-acao");
  await p.waitForTimeout(800);
  const escolhida = await p.evaluate(() => document.querySelector("#prep-missao").value);
  if (escolhida !== MISSAO) falha(onde, "Jogar não escolheu a missão (" + escolhida + ")");
  await p.screenshot({ path: `${out}/1-jogar-${onde}.png` });
  await p.click("#prep-iniciar");
  await p.waitForTimeout(600);
  if (await p.evaluate(() => Boolean(document.querySelector("#jogar-aviso-deck[open]")))) await p.click("#jogar-aviso-deck [data-jogar-assim]");
  // Primeira vez no aparelho: "Começar agora? Isso gasta 1 turno com IA" (reteste do staging e53992b · 04).
  await p.waitForTimeout(400);
  if (await p.evaluate(() => Boolean(document.querySelector("#confirmar-titulo")?.closest("dialog[open]")))) await p.click('dialog[open] [data-resposta="sim"]');
  await p.waitForSelector("#jogo:not([hidden])", { timeout: 20000 }).catch(() => falha(onde, "a missão não abriu"));
  // Com narrador de verdade a abertura pode levar 20 s (ou recomeçar): só depois dela a aventura
  // fica salva e o cartão passa a "Em andamento".
  const t0 = Date.now();
  await p.waitForFunction(() => !document.querySelector("#jogo .narrando") && !/narrador est/.test(document.querySelector("#jogo").innerText), null, { timeout: 120000 }).catch(() => falha(onde, "abertura não terminou em 120 s"));
  console.log(onde, "abertura levou", Math.round((Date.now() - t0) / 1000), "s");
  await p.waitForTimeout(1500);
  await p.screenshot({ path: `${out}/2-missao-${onde}.png` });
  // Volta ao lobby pelo "Início": o cartão mostra "Em andamento" e "Continuar".
  await abrirMissoes(false);
  c = await cartao(titulo);
  console.log(onde, "depois de jogar:", JSON.stringify(c));
  if (!c || c.status !== "andamento" || c.botao !== "Continuar") falha(onde, "cartão não ficou Em andamento com Continuar");
  await p.click(`#prep-catalogo .carrossel-bolinha >> nth=${c.i}`);
  await p.waitForTimeout(700);
  await p.screenshot({ path: `${out}/3-em-andamento-${onde}.png` });
  await p.click("#prep-catalogo .carrossel-item[data-atual] .carta-acao");
  // O mesmo "Missão salva" de sempre: Continuar entra na missão.
  await p.waitForSelector("#retomar-dialog[open]", { timeout: 8000 }).catch(() => falha(onde, "Continuar não abriu o Missão salva"));
  await p.screenshot({ path: `${out}/4-missao-salva-${onde}.png` });
  await p.click('#retomar-dialog [data-retomar="continuar"]').catch(() => {});
  await p.waitForSelector("#jogo:not([hidden])", { timeout: 20000 }).catch(() => falha(onde, "Continuar não retomou a missão"));
  await p.waitForTimeout(1500);
  const largura = await p.evaluate(() => document.documentElement.scrollWidth);
  if (largura > w) falha(onde, "a tela da missão rola para o lado");
  await p.screenshot({ path: `${out}/5-retomada-${onde}.png` });
  if (erros.length) falha(onde, "erros no console: " + erros.join(" | "));
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
