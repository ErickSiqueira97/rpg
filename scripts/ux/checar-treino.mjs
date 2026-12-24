// Treino jogável (Pátio de Treinamento, P0): "Treinar" abre a luta turno a turno na mesa do duelo, sem resolver na
// entrada. Em 360×640, 412×892 e 1366×768:
//   1. a mesa abre com só a iniciativa na crônica (nenhum golpe), placar com o instrutor e as cartas à vista;
//   2. no treino não há campo de texto nem "Enviar jogada" (só cartas: nada passa pela IA) e há Pausar, Reiniciar e
//      "Sair do treino";
//   3. jogar uma carta faz o lance do herói e, em seguida, o do instrutor (dois lados na crônica);
//   4. Pausar esconde as cartas e Continuar as devolve; Reiniciar volta a crônica ao começo;
//   5. a luta vai até o fim só com cartas, e o fim fala do Caderno de Treino;
//   6. nenhum tamanho rola na horizontal.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-treino.mjs [pasta-de-capturas]   (BASE= e CHROME= opcionais)
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/treino";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const PRAZO = 45000;
const visivel = (p, sel) => p.evaluate((s) => !!document.querySelector(s)?.checkVisibility(), sel);
const lances = (p) => p.evaluate(() => [...document.querySelectorAll("#duelo-log .lance")].map((l) => l.dataset.autor || ""));
// No computador o dado do herói espera o "Lançar o d20" (como no duelo): o checador clica nele enquanto espera.
async function clicarLancar(p) {
  const vigia = setInterval(() => p.evaluate(() => {
    const b = [...document.querySelectorAll("#duelo-log .mesa-jogo-lancar")].find((x) => x.checkVisibility());
    if (b) b.click();
  }).catch(() => {}), 300);
  return () => clearInterval(vigia);
}
const semRolagemHorizontal = (p) => p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);

for (const [w, h] of [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]]) {
  const tam = `${w}×${h}`;
  const celular = w < 768;
  const { token } = await api("/api/cadastro", { usuario: "trn" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "treina no pátio",
    atributos: { forca: 15, agilidade: 13, vigor: 14, percepcao: 12, intelecto: 8, essencia: 10 } }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true, pularAnimacao: true, ritmoMesa: "rapido" }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const pararLancar = await clicarLancar(p);
  p.on("pageerror", (e) => ok(false, `${tam} erro de página: ${e.message}`));
  await p.goto(BASE + "/");
  await p.waitForSelector("#tela-tab-duelos", { state: "attached" });
  await p.waitForTimeout(1000);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos").click());
  await p.waitForTimeout(800);
  if (celular) await p.evaluate(() => document.querySelector("#duelos-modo-treino")?.click());
  await p.waitForFunction(() => !document.querySelector("#treinar").disabled, null, { timeout: PRAZO });
  // Logo depois da carga o clique pode se perder (o herói ainda chega): se a mesa não abre, toca de novo.
  for (let i = 0; i < 4; i++) {
    await p.evaluate(() => document.querySelector("#treinar").click());
    if (await p.waitForFunction(() => !document.querySelector("#duelo").hidden && document.querySelector("#duelo").dataset.modo === "treino", null, { timeout: PRAZO / 4 }).then(() => true, () => false)) break;
  }
  // Se o instrutor ganhou a iniciativa, ele joga logo ao abrir: espera as cartas do herói aparecerem.
  await p.waitForFunction(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO });
  const abertura = await p.evaluate(() => ({
    golpes: [...document.querySelectorAll("#duelo-log .lance")].filter((l) => l.dataset.autor === "voce").length,
    sistema: document.querySelectorAll("#duelo-log .sistema").length,
    placar: document.querySelector("#duelo-placar").textContent,
    meta: document.querySelector("#duelo-meta").textContent,
  }));
  ok(abertura.golpes === 0 && abertura.sistema >= 1 && /Garran/.test(abertura.placar) && /Pátio de Treinamento/.test(abertura.meta),
    `${tam} a mesa abre sem golpe do herói, com a iniciativa e o instrutor no placar ("${abertura.meta}")`);
  ok(!(await visivel(p, "#duelo-texto")) && !(await visivel(p, "#duelo-acao .acao-botoes")) && !(await visivel(p, "#duelo-ficha")),
    `${tam} sem campo de texto, sem "Enviar jogada" e sem Ficha do duelo (só cartas)`);
  ok(await visivel(p, "#duelo-pausar") && await visivel(p, "#duelo-reiniciar") && /Sair do treino/.test(await p.textContent("#duelo-render")),
    `${tam} Pausar, Reiniciar e "Sair do treino" à vista`);
  ok(await semRolagemHorizontal(p), `${tam} sem rolagem horizontal na mesa do treino`);
  await p.screenshot({ path: `${out}/treino-${w}x${h}-abertura.png` });

  // Pausar e continuar.
  await p.evaluate(() => document.querySelector("#duelo-pausar").click());
  await p.waitForFunction(() => document.querySelector("#duelo-pausar").textContent === "Continuar", null, { timeout: PRAZO });
  ok(!(await visivel(p, "#duelo-atalhos")) && /pausado/i.test(await p.textContent("#duelo-turno")), `${tam} pausado: cartas somem e o aviso diz "pausado"`);
  await p.screenshot({ path: `${out}/treino-${w}x${h}-pausado.png` });
  await p.evaluate(() => document.querySelector("#duelo-pausar").click());
  await p.waitForFunction(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO });
  ok(true, `${tam} continuar devolve as cartas`);

  // Uma carta: o lance do herói e, em seguida, o do instrutor. Se o herói errar e o motor oferecer a Inspiração, a
  // vez fica com ele (como na ranqueada): mais uma carta (Rerrolar ou Manter) e o instrutor responde.
  const livre = () => p.waitForFunction(() => !document.querySelector("#duelo-pausar").disabled
    && (!document.querySelector("#duelo-fim").hidden || !!document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility()),
  null, { timeout: PRAZO });
  const respondeu = async () => {
    const l = await lances(p);
    const i = l.indexOf("voce");
    return i >= 0 && l.slice(i + 1).includes("oponente");
  };
  for (let i = 0; i < 4 && !(await respondeu()) && await p.evaluate(() => document.querySelector("#duelo-fim").hidden); i++) {
    await p.evaluate(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])").click());
    await p.waitForFunction(() => document.querySelector("#duelo-pausar").disabled || !document.querySelector("#duelo-fim").hidden, null, { timeout: PRAZO }).catch(() => {});
    await livre();
  }
  // No nível 1 a primeira carta pode derrubar o instrutor, e aí não há resposta a cobrar: abre outro treino e joga de novo.
  for (let tentativa = 0; tentativa < 6 && !(await respondeu()) && await p.evaluate(() => !document.querySelector("#duelo-fim").hidden); tentativa++) {
    await p.evaluate(() => document.querySelector("#duelo-fim-voltar").click());
    await p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
    if (celular) await p.evaluate(() => document.querySelector("#duelos-modo-treino")?.click());
    await p.evaluate(() => document.querySelector("#treinar").click());
    await p.waitForFunction(() => !document.querySelector("#duelo").hidden && document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO });
    await p.evaluate(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])").click());
    await p.waitForFunction(() => !document.querySelector("#duelo-pausar").disabled
      && (!document.querySelector("#duelo-fim").hidden || !!document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility()), null, { timeout: PRAZO });
  }
  const depois = await lances(p);
  ok(await respondeu(), `${tam} carta do herói e, depois, o lance do instrutor na crônica (${depois.join(",")})`);
  await p.screenshot({ path: `${out}/treino-${w}x${h}-lance.png` });

  // Reiniciar (com a confirmação do jogo). No nível 1 a luta pode acabar em 2 golpes: se acabou, abre outro treino
  // (de volta ao início, "Treinar") e joga uma carta nele antes de reiniciar.
  for (let tentativa = 0; tentativa < 6 && await p.evaluate(() => !document.querySelector("#duelo-fim").hidden); tentativa++) {
    await p.evaluate(() => document.querySelector("#duelo-fim-voltar").click());
    await p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
    if (celular) await p.evaluate(() => document.querySelector("#duelos-modo-treino")?.click());
    await p.evaluate(() => document.querySelector("#treinar").click());
    await p.waitForFunction(() => !document.querySelector("#duelo").hidden && document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO });
    await p.evaluate(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])").click());
    await p.waitForFunction(() => !document.querySelector("#duelo-pausar").disabled
      && (!document.querySelector("#duelo-fim").hidden || !!document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility()), null, { timeout: PRAZO });
  }
  const golpesAntes = await p.evaluate(() => [...document.querySelectorAll("#duelo-log .lance")].filter((l) => l.dataset.autor === "voce").length);
  await p.evaluate(() => document.querySelector("#duelo-reiniciar").click());
  await p.waitForSelector("dialog[open] button", { timeout: PRAZO });
  await p.evaluate(() => [...document.querySelectorAll("dialog[open] button")].find((x) => x.textContent.trim() === "Reiniciar")?.click());
  // Na rodada 1 a meta e as cartas já estavam assim antes de reiniciar: espera também a crônica limpa (a asserção decide).
  await p.waitForFunction(() => document.querySelector("#duelo-meta").textContent.includes("rodada 1")
    && ![...document.querySelectorAll("#duelo-log .lance")].some((l) => l.dataset.autor === "voce")
    && document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO }).catch(() => {});
  const reiniciado = await p.evaluate(() => [...document.querySelectorAll("#duelo-log .lance")].filter((l) => l.dataset.autor === "voce").length);
  ok(golpesAntes > 0 && reiniciado === 0, `${tam} reiniciar volta a crônica ao começo (golpes do herói: ${golpesAntes} → ${reiniciado})`);

  // Até o fim, só com cartas de ataque.
  for (let i = 0; i < 80; i++) {
    if (await p.evaluate(() => !document.querySelector("#duelo-fim").hidden)) break;
    await p.waitForFunction(() => !document.querySelector("#duelo-fim").hidden || document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(), null, { timeout: PRAZO });
    if (await p.evaluate(() => !document.querySelector("#duelo-fim").hidden)) break;
    await p.evaluate(() => document.querySelector("#duelo-atalhos .atalho:not([disabled])").click());
    await p.waitForFunction(() => document.querySelector("#duelo-pausar").disabled || !document.querySelector("#duelo-fim").hidden, null, { timeout: PRAZO }).catch(() => {});
  }
  const fim = await p.evaluate(() => document.querySelector("#duelo-fim").hidden ? "" : document.querySelector("#duelo-fim-texto").textContent);
  ok(/Caderno de Treino/.test(fim) && /ficha não mudou/.test(fim), `${tam} a luta acaba só com cartas e o fim fala do Caderno ("${fim}")`);
  ok(await semRolagemHorizontal(p), `${tam} sem rolagem horizontal no fim`);
  await p.screenshot({ path: `${out}/treino-${w}x${h}-fim.png` });

  // De volta ao início: o Caderno lista a sessão.
  await p.evaluate(() => document.querySelector("#duelo-fim-voltar").click());
  await p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
  if (celular) await p.evaluate(() => document.querySelector("#duelos-modo-treino")?.click());
  // A primeira linha do Caderno é a desta luta (a lista pode estar com a de uma luta anterior até a resposta chegar).
  const palavra = fim.startsWith("Vitória") ? "Vitória" : "Derrota";
  await p.waitForFunction((pal) => (document.querySelector("#treino-caderno-lista li")?.textContent || "").startsWith(pal), palavra, { timeout: PRAZO }).catch(() => {});
  const caderno = await p.evaluate(() => document.querySelector("#treino-caderno-lista li")?.textContent || "");
  ok(caderno.startsWith(palavra) && /Garran/.test(caderno), `${tam} o Caderno de Treino lista esta sessão primeiro ("${caderno}")`);
  await p.evaluate(() => { document.querySelector("#treino-caderno").open = true; document.querySelector("#treino-caderno").scrollIntoView({ block: "center" }); });
  await p.screenshot({ path: `${out}/treino-${w}x${h}-caderno.png` });
  pararLancar();
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
