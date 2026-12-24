// Tela de carregamento do jogo (sugestão do Samuel, 22/12/2026): uma só, com o d20 e uma frase de clima, na abertura e
// nas trocas de tela que buscam dados. Em 360×640, 412×892 e 1366×768, confere:
//   1. Abertura lenta (o /api/personagens atrasado 1,5 s): o #carregando cobre a tela desde o começo (o login não
//      aparece), o dado surge depois de 300 ms, centrado e sem caixa (Regra 10), e a tela some só depois que o
//      saguão já está à vista — com fade, sem deixar a marca html[data-abrindo] para trás.
//   2. Carga instantânea simulada (100 ms) nunca mostra a tela; espera de 900 ms mostra e tira.
//   3. Entrar na missão com o /api/sagas/<id> atrasado: a mesma tela aparece e some quando a mesa abre.
//   4. (só em 360) Teto: com o teto encurtado para 1,5 s e a abertura presa, a tela sai sozinha, o login volta e a
//      barra de status traz o aviso amigável; quando a resposta chega, o saguão abre por cima.
// Prints de cada vista na pasta de capturas.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=8765 python -m app.main
//   playwright instalado fora do repositório e resolvido via NODE_PATH (o padrão da casa, igual ao checar-ci.mjs)
//   node scripts/ux/checar-carregando.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/carregando";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { ...(corpo ? { "content-type": "application/json" } : {}), ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ semente: uma conta com herói e uma missão
const usuario = "carga" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
ok(!!token, "conta criada");
const heroi = await api("/api/personagens", { nome: "Ivo Carga", origem: "Porto de Véspera", arquetipo: "Errante",
  conceito: "herói do checador do carregamento", atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, token);
ok(!!heroi.id, `herói criado${heroi.id ? "" : " (" + (heroi.mensagem || "") + ")"}`);
const saga = await api("/api/sagas", { personagemId: heroi.id }, token);
ok(!!saga.id, `missão criada${saga.id ? "" : " (" + (saga.mensagem || "") + ")"}`);

// Linha do tempo gravada na página: quando o saguão aparece, quando a tela some, se o login chegou a ficar à vista.
function gravarLinhaDoTempo() {
  window.__linha = { lobby: 0, saiu: 0, authVisto: false, amostras: 0 };
  const olhar = () => {
    const l = window.__linha;
    const c = document.querySelector("#carregando");
    const lobby = document.querySelector("#lobby");
    const auth = document.querySelector("#auth");
    if (c && lobby && auth) {
      l.amostras++;
      const ligado = getComputedStyle(c).display !== "none";
      if (!lobby.hidden && !l.lobby) l.lobby = performance.now();
      if (!ligado && l.amostras > 1 && !l.saiu && l.lobby) l.saiu = performance.now();
      if (!ligado && !auth.hidden && lobby.hidden) l.authVisto = true; // o login à vista, sem a tela por cima
    }
    if (!l.saiu) requestAnimationFrame(olhar);
  };
  requestAnimationFrame(olhar);
}

// Amostra, a cada quadro, se a tela de carregamento chegou a ficar ligada durante a promessa.
async function amostrar(p, ms) {
  return p.evaluate(async (ms) => {
    const c = document.querySelector("#carregando");
    let viu = false;
    let rodando = true;
    const olhar = () => { if (c.classList.contains("ativo") && getComputedStyle(c).display !== "none") viu = true; if (rodando) requestAnimationFrame(olhar); };
    requestAnimationFrame(olhar);
    await window.rpgCarregando.durante(new Promise((r) => setTimeout(r, ms)));
    await new Promise((r) => setTimeout(r, 450));
    rodando = false;
    return { viu, depois: c.classList.contains("ativo") };
  }, ms);
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  await ctx.addInitScript(gravarLinhaDoTempo);
  let atrasar = 1500;
  await ctx.route(/\/api\/personagens$/, async (r) => { if (atrasar) await espera(atrasar); r.continue(); });
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));

  // 1. Abertura lenta
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  const cedo = await p.evaluate(() => {
    const c = document.querySelector("#carregando");
    const meio = document.elementFromPoint(innerWidth / 2, innerHeight / 2);
    return { ligado: getComputedStyle(c).display !== "none", marca: document.documentElement.hasAttribute("data-abrindo"),
      cobre: Boolean(meio && meio.closest("#carregando")) };
  });
  ok(cedo.ligado && cedo.marca && cedo.cobre, `${tag}: na abertura a tela de carregamento já cobre tudo (marca ${cedo.marca}, cobre o meio ${cedo.cobre})`);
  await p.waitForTimeout(700);
  const meio = await p.evaluate(() => {
    const c = document.querySelector("#carregando");
    const dado = c.querySelector(".carregando-dado");
    const frase = c.querySelector(".carregando-frase");
    const r = dado.getBoundingClientRect();
    const bordas = [c, dado, frase].map((e) => getComputedStyle(e)).filter((s) => parseFloat(s.borderTopWidth) > 0 || parseFloat(s.borderLeftWidth) > 0).length;
    return { opacidade: Number(getComputedStyle(dado).opacity), carregou: dado.complete && dado.naturalWidth > 0,
      centro: r.left + r.width / 2, largura: innerWidth, alto: r.top, fundo: r.bottom, h: innerHeight,
      frase: frase.textContent, bordas, ativo: document.documentElement.hasAttribute("data-abrindo"),
      lobby: !document.querySelector("#lobby").hidden };
  });
  ok(meio.ativo && !meio.lobby, `${tag}: com a abertura presa, segue a tela de carregamento e o saguão ainda não apareceu`);
  ok(meio.opacidade > 0.95 && meio.carregou, `${tag}: o d20 apareceu depois de 300 ms (opacidade ${meio.opacidade.toFixed(2)}, imagem carregada ${meio.carregou})`);
  ok(Math.abs(meio.centro - meio.largura / 2) <= 1.5, `${tag}: o dado fica no centro (desvio ${(meio.centro - meio.largura / 2).toFixed(1)} px)`);
  ok(meio.alto > 0 && meio.fundo < meio.h, `${tag}: o dado cabe inteiro na tela`);
  ok(/…$/.test(meio.frase) && !/carregando|loading/i.test(meio.frase), `${tag}: frase de clima, não texto técnico ("${meio.frase}")`);
  ok(meio.bordas === 0, `${tag}: plano, sem caixa (Regra 10): ${meio.bordas} borda(s)`);
  await p.screenshot({ path: `${out}/abertura-${tag}.png` });
  await p.waitForFunction(() => window.__linha.saiu, null, { timeout: 10000 }).catch(() => {});
  const linha = await p.evaluate(() => ({ ...window.__linha, marca: document.documentElement.hasAttribute("data-abrindo"),
    ocupado: document.body.hasAttribute("aria-busy") }));
  ok(linha.lobby > 0 && linha.saiu >= linha.lobby, `${tag}: a tela some só depois do saguão à vista (saguão ${linha.lobby | 0} ms, saída ${linha.saiu | 0} ms)`);
  ok(linha.saiu - linha.lobby < 1500, `${tag}: some logo que o saguão fica pronto (${(linha.saiu - linha.lobby) | 0} ms de fade)`);
  ok(!linha.marca && !linha.ocupado, `${tag}: sem a marca data-abrindo nem aria-busy depois de abrir`);
  ok(!linha.authVisto, `${tag}: o formulário de login não piscou na abertura`);
  await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/saguao-${tag}.png` });

  // 2. Carga instantânea x espera de verdade
  atrasar = 0;
  const rapida = await amostrar(p, 100);
  ok(!rapida.viu && !rapida.depois, `${tag}: carga instantânea (100 ms) não mostra a tela`);
  const lenta = await amostrar(p, 900);
  ok(lenta.viu && !lenta.depois, `${tag}: espera de 900 ms mostra a tela e tira no fim`);

  // 3. Entrar na missão com a busca atrasada
  await ctx.route(new RegExp("/api/sagas/" + saga.id + "$"), async (r) => { await espera(1300); r.continue(); });
  await p.evaluate((id) => { window.__missao = abrirSaga(id).catch((e) => String(e)); }, saga.id);
  await p.waitForTimeout(800);
  const naMissao = await p.evaluate(() => {
    const c = document.querySelector("#carregando");
    return { ligado: c.classList.contains("ativo") && getComputedStyle(c).display !== "none",
      dado: Number(getComputedStyle(c.querySelector(".carregando-dado")).opacity) };
  });
  ok(naMissao.ligado && naMissao.dado > 0.95, `${tag}: entrar na missão mostra a mesma tela (dado ${naMissao.dado.toFixed(2)})`);
  await p.screenshot({ path: `${out}/missao-${tag}.png` });
  await p.evaluate(() => window.__missao);
  await p.waitForFunction(() => !document.querySelector("#jogo").hidden && !document.querySelector("#carregando").classList.contains("ativo"), null, { timeout: 5000 }).catch(() => {});
  const aberta = await p.evaluate(() => ({ jogo: !document.querySelector("#jogo").hidden, ativo: document.querySelector("#carregando").classList.contains("ativo") }));
  ok(aberta.jogo && !aberta.ativo, `${tag}: a missão abriu e a tela de carregamento saiu`);
  ok(!erros.length, `${tag}: sem erro de JS${erros.length ? " (" + erros.slice(0, 2).join(" | ") + ")" : ""}`);
  await ctx.close();
}

// 4. Teto: a abertura presa não trava a tela
{
  const ctx = await b.newContext({ viewport: { width: 360, height: 640 }, isMobile: true, hasTouch: true });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); window.RPG_CARREGANDO_TETO = 1500; }, token);
  await ctx.route(/\/api\/eu$/, async (r) => { await espera(4000); r.continue(); });
  const p = await ctx.newPage();
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2200);
  const teto = await p.evaluate(() => ({ ligado: getComputedStyle(document.querySelector("#carregando")).display !== "none",
    auth: !document.querySelector("#auth").hidden, status: document.querySelector("#status").textContent }));
  ok(!teto.ligado && teto.auth && /demorando/.test(teto.status),
    `teto: a tela sai sozinha em 1,5 s, o login volta e o aviso aparece ("${teto.status}")`);
  await p.screenshot({ path: `${out}/teto-360x640.png` });
  await p.waitForFunction(() => !document.querySelector("#lobby").hidden, null, { timeout: 12000 }).catch(() => {});
  const depois = await p.evaluate(() => ({ lobby: !document.querySelector("#lobby").hidden, auth: !document.querySelector("#auth").hidden,
    status: document.querySelector("#status").textContent }));
  ok(depois.lobby && !depois.auth && !/demorando/.test(depois.status), "teto: quando a resposta chega, o saguão abre, o login sai e o aviso some");
  await ctx.close();
}

await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
