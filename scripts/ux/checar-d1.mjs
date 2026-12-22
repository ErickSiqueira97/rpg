// Fase D1 (design): confere os três bloqueadores em 360×640 e 412×892 (e no computador, 1280×800).
//   1. Sugestões da cena inteiras dentro da tela, todas com a mesma altura.
//   2. Cada missão do carrossel com o próprio objetivo na preparação (nenhum repetido).
//   3. Bloqueado nunca oferece Jogar (cartão, detalhes da saga, preparação) e a Guilda fica a 1 toque do lobby.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-d1.mjs [pasta-de-capturas] [360x640,412x892,1280x800]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-d1";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
const BASE = process.env.BASE || "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };
for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  const { token } = await api("/api/cadastro", { usuario: "d1" + Date.now().toString(36), senha: "senha-de-teste-123" });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "farol-de-vespera" }, token);
  await api("/api/sagas/" + saga.id + "/turnos", { abertura: true }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 600, hasTouch: w < 600 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }

  // 3a. Guilda a 1 toque: a faixa está no hub e "Fazer a Prova" abre o cartão da Prova.
  // UX5-05: no celular o hub mora na Tela do Herói (o "Próximo passo" da lista saiu no redesenho de 19/12).
  if (!(await p.isVisible("#guilda-ir"))) await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true));
  const guilda = "#guilda-ir";
  if (!(await p.isVisible(guilda))) falha(onde, "faixa da Guilda não aparece no lobby");
  await p.click(guilda);
  await p.waitForSelector("#prep-catalogo .carrossel-item[data-atual]", { timeout: 8000 });
  await p.waitForTimeout(600);
  const naGuilda = await p.evaluate(() => document.querySelector("#prep-catalogo .carrossel-item[data-atual] .carta-titulo").textContent);
  if (naGuilda !== "A Prova da Guilda") falha(onde, "Fazer a Prova abriu " + naGuilda);
  await p.screenshot({ path: `${out}/guilda-${onde}.png` });

  // 2 e 3b. Cada cartão: objetivo próprio; bloqueado sem Jogar e com "Preparar e iniciar" desligado.
  const total = await p.evaluate(() => document.querySelectorAll("#prep-catalogo .carrossel-item").length);
  const objetivos = new Map();
  for (let i = 0; i < total; i++) {
    // Pela bolinha de cada cartão (no computador a rolagem da seta demora mais que a espera).
    await p.evaluate((i) => document.querySelectorAll("#prep-catalogo .carrossel-bolinha")[i].click(), i);
    await p.waitForFunction((i) => document.querySelectorAll("#prep-catalogo .carrossel-item")[i].hasAttribute("data-atual"), i, { timeout: 5000 })
      .catch(() => falha(onde, "o cartão " + (i + 1) + " não ficou no centro"));
    await p.waitForTimeout(200);
    const c = await p.evaluate(() => {
      const at = document.querySelector("#prep-catalogo .carrossel-item[data-atual]");
      const carta = at.querySelector(".carta-carrossel");
      return { titulo: carta.querySelector(".carta-titulo").textContent, status: carta.dataset.status,
        botoes: [...carta.querySelectorAll(".carta-acoes button")].map((x) => ({ t: x.textContent, h: Math.round(x.getBoundingClientRect().height) })),
        objetivo: document.querySelector("#prep-objetivo").textContent, iniciar: document.querySelector("#prep-iniciar").disabled };
    });
    if (objetivos.has(c.objetivo)) falha(onde, `"${c.titulo}" repete o objetivo de "${objetivos.get(c.objetivo)}"`);
    objetivos.set(c.objetivo, c.titulo);
    if (c.status === "bloqueada" && c.botoes.some((x) => /^(Jogar|Continuar)/.test(x.t))) falha(onde, c.titulo + ": bloqueada com Jogar");
    if (c.status === "bloqueada" && !c.iniciar) falha(onde, c.titulo + ": bloqueada com Preparar e iniciar ligado");
    if (new Set(c.botoes.map((x) => x.h)).size > 1) falha(onde, c.titulo + ": botões do cartão com alturas diferentes");
    if (c.status === "bloqueada" && i === total - 1) await p.screenshot({ path: `${out}/bloqueada-${onde}.png` });
  }
  console.log(onde + ": " + objetivos.size + " objetivos distintos em " + total + " cartões");

  // 3c. Saga bloqueada: nenhum Jogar nos detalhes, o ato diz "Bloqueado".
  await p.evaluate(() => document.querySelector("#tela-tab-saga").click());
  await p.waitForSelector("#saga-lista .carrossel-item", { timeout: 8000 });
  await p.waitForTimeout(600);
  const sagas = await p.evaluate(() => document.querySelectorAll("#saga-lista .carrossel-item").length);
  for (let i = 0; i < sagas; i++) {
    const s = await p.evaluate((i) => {
      const it = document.querySelectorAll("#saga-lista .carrossel-item")[i];
      const carta = it.querySelector(".carta-carrossel");
      return { titulo: carta.querySelector(".carta-titulo").textContent, status: carta.dataset.status };
    }, i);
    if (s.status !== "bloqueada") continue;
    await p.evaluate((i) => document.querySelectorAll("#saga-lista .carrossel-item")[i].querySelector(".carta-detalhes").click(), i);
    await p.waitForTimeout(700);
    const det = await p.evaluate(() => ({
      jogar: [...document.querySelectorAll("#saga-detalhe button")].filter((x) => /^Jogar|^Continuar/.test(x.textContent.trim())).length,
      selo: (document.querySelector("#saga-detalhe .saga-ato-selo") || {}).textContent,
    }));
    if (det.jogar) falha(onde, s.titulo + ": detalhes da saga bloqueada com Jogar");
    if (det.selo !== "Bloqueado") falha(onde, s.titulo + ": Ato I aparece como " + det.selo);
    await p.screenshot({ path: `${out}/saga-bloqueada-${onde}.png` });
    await p.evaluate((i) => document.querySelectorAll("#saga-lista .carrossel-item")[i].querySelector(".carta-detalhes").click(), i);
  }

  // 1. Sugestões da cena: todas dentro da tela, com a mesma altura.
  await p.evaluate(() => document.querySelector("#tela-tab-herois").click());
  await p.waitForTimeout(500);
  await p.evaluate(() => [...document.querySelectorAll("#pendencias button, #lobby button")].find((x) => x.textContent.trim() === "Continuar").click());
  await p.waitForSelector("#jogo:not([hidden]) .atalho", { timeout: 10000 });
  await p.waitForTimeout(800);
  const sug = await p.evaluate(() => [...document.querySelectorAll("#jogo .atalho")].filter((x) => x.offsetParent).map((x) => {
    const r = x.getBoundingClientRect(); return { t: x.textContent.trim(), l: r.left, r: r.right, h: Math.round(r.height) };
  }));
  if (sug.length < 2) falha(onde, "a cena mostrou " + sug.length + " sugestões");
  sug.forEach((s) => { if (s.l < 0 || s.r > w) falha(onde, `sugestão "${s.t}" sai da tela (${Math.round(s.l)}..${Math.round(s.r)})`); });
  if (new Set(sug.map((s) => s.h)).size > 1) falha(onde, "sugestões com alturas diferentes: " + sug.map((s) => s.h).join(", "));
  await p.evaluate(() => document.querySelector("#atalhos").scrollIntoView({ block: "center" }));
  await p.screenshot({ path: `${out}/sugestoes-${onde}.png` });
  if (erros.length) falha(onde, "erros na página: " + erros.join(" | "));
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
