// Cartão 272 (Loja não usa a tela cheia, varredura e conserto): trava o que a varredura consertou e o R21.
// Abre a Loja de verdade em 360×640, 412×892 e 1366×768 e confere:
//   1. R21: tocar nas moedas do topo durante o carregamento (antes de o saguão aparecer) abre a Loja como tela da
//      cidade quando o saguão chega: sem modal, aba Loja marcada, abas de Runas à vista e sem o aviso
//      "Você está numa aventura" (antes ela caía na Loja-janela de aventura, só com Visuais e Diamantes);
//   2. cidade (L1, cartão 200 F1): a Loja ocupa a régua inteira do saguão (as bordas coincidem com as de Heróis),
//      e título, abas e conteúdo começam no mesmo recuo (antes o conteúdo vinha 16 px mais para dentro no celular);
//   3. missão (L3, cartão 200 F1): a Loja-janela cobre a tela inteira, nos três tamanhos (antes, no computador,
//      era uma caixa de 1056×704 no meio do HUD), com o mesmo recuo para título, abas e conteúdo;
//   4. nada transborda para o lado, e nenhum erro de JavaScript.
// Uso: NODE_PATH=/tmp/pw/node_modules BASE=http://127.0.0.1:8765 node scripts/ux/checar-loja-tela-cheia.mjs /tmp/telas-loja-tela-cheia
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-loja-tela-cheia";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
const nota = (m) => console.log("  ..    " + m);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

// Roda na página: onde a Loja está e onde começam título, abas e conteúdo do painel aberto.
function medir() {
  const d = document.querySelector("#loja-dialog");
  const r = d.getBoundingClientRect();
  const titulo = d.querySelector("#loja-titulo").getBoundingClientRect();
  const abas = d.querySelector(".loja-abas").getBoundingClientRect();
  const painel = [...d.querySelectorAll(":scope > .loja-painel")].find((p) => !p.hidden && p.checkVisibility());
  const filhos = painel ? [...painel.children].filter((e) => e.checkVisibility() && e.getBoundingClientRect().width > 0) : [];
  const conteudo = filhos.length ? Math.min(...filhos.map((e) => e.getBoundingClientRect().left)) : NaN;
  const aviso = d.querySelector("#loja-aviso-aventura");
  const runas = d.querySelector("#loja-tab-equipamentos");
  return {
    vw: innerWidth, vh: innerHeight, docW: document.documentElement.scrollWidth,
    aberta: d.open, modal: d.matches(":modal"), modo: d.dataset.modo || "",
    caixa: { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) },
    titulo: Math.round(titulo.left), abas: Math.round(abas.left), conteudo: Math.round(conteudo), painel: painel ? painel.id : "",
    aviso: Boolean(aviso && !aviso.hidden && aviso.checkVisibility()),
    abasRunas: Boolean(runas && !runas.hidden && runas.checkVisibility()),
    marcada: document.querySelector("#tela-tab-loja")?.getAttribute("aria-selected") === "true",
    saguao: !document.querySelector("#lobby").hidden,
  };
}
const mesmoRecuo = (m) => Math.abs(m.abas - m.titulo) <= 1 && Math.abs(m.conteudo - m.titulo) <= 1;
const recuo = (m) => `título ${m.titulo}, abas ${m.abas}, conteúdo ${m.conteudo} (${m.painel})`;

const usuario = "lojacheia" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
if (!token || !ficha.id) { console.error("semente falhou", ficha); process.exit(2); }
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
if (!saga.id) { console.error("semente da missão falhou", saga); process.exit(2); }

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const movel = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => {
    localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("lobbyTela", "herois");
    // R21: toca nas moedas do topo no instante em que elas aparecem, antes de o saguão abrir.
    document.addEventListener("DOMContentLoaded", () => {
      const moedas = document.querySelector("#abrir-loja");
      if (!moedas) return;
      const tocar = () => {
        if (moedas.hidden || window.__r21) return;
        window.__r21 = { saguaoEscondido: document.querySelector("#lobby").hidden };
        moedas.click();
      };
      new MutationObserver(tocar).observe(moedas, { attributes: true, attributeFilter: ["hidden"] });
      tocar();
    });
  }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));

  // 1. R21: o toque cedo vira a Loja da cidade.
  await p.goto(BASE + "/");
  await p.waitForSelector("#lobby:not([hidden])");
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(1200);
  const r21 = await p.evaluate(() => window.__r21 || null);
  const cedo = await p.evaluate(medir);
  await p.screenshot({ path: `${out}/loja-toque-cedo-${tag}.png` });
  nota(`${tag} R21: toque com o saguão ${r21 && r21.saguaoEscondido ? "ainda escondido (a corrida aconteceu)" : "já à vista (a corrida não aconteceu nesta rodada)"}`);
  ok(Boolean(r21), `${tag} R21: as moedas do topo foram tocadas assim que apareceram`);
  ok(cedo.aberta && !cedo.modal && cedo.modo === "tela" && cedo.marcada,
    `${tag} R21: tocar nas moedas durante o carregamento abre a Loja como tela da cidade (modal=${cedo.modal}, modo=${cedo.modo || "-"}, aba Loja marcada=${cedo.marcada})`);
  ok(cedo.abasRunas && !cedo.aviso, `${tag} R21: abas de Runas à vista e sem o aviso de aventura (Runas=${cedo.abasRunas}, aviso=${cedo.aviso})`);

  // 2. Cidade: régua inteira do saguão e um recuo só.
  await p.click("#tela-tab-herois");
  await p.waitForSelector("#tela-herois:not([hidden])");
  await p.waitForTimeout(400);
  const regua = await p.evaluate(() => { const r = document.querySelector("#tela-herois").getBoundingClientRect(); return { left: Math.round(r.left), right: Math.round(r.right) }; });
  await p.click("#tela-tab-loja");
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(800);
  for (const [nome, id] of [["visuais", "loja-tab-mesa"], ["equipamentos", "loja-tab-equipamentos"]]) {
    await p.click("#" + id);
    await p.waitForTimeout(600);
    const m = await p.evaluate(medir);
    await p.screenshot({ path: `${out}/loja-cidade-${nome}-${tag}.png` });
    ok(m.modo === "tela" && Math.abs(m.caixa.left - regua.left) <= 1 && Math.abs(m.caixa.right - regua.right) <= 1,
      `${tag} cidade ${nome}: a Loja ocupa a régua do saguão (${m.caixa.left}..${m.caixa.right} × Heróis ${regua.left}..${regua.right})`);
    ok(mesmoRecuo(m), `${tag} cidade ${nome}: título, abas e conteúdo no mesmo recuo (${recuo(m)})`);
    ok(m.docW <= m.vw, `${tag} cidade ${nome}: sem transbordo lateral (${m.docW} ≤ ${m.vw})`);
  }

  // 3. Missão: a Loja-janela cobre a tela.
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForSelector("#jogo:not([hidden])");
  await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#abrir-loja")?.click());
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(800);
  const missao = await p.evaluate(medir);
  await p.screenshot({ path: `${out}/loja-missao-${tag}.png` });
  ok(missao.modal && !missao.modo, `${tag} missão: a Loja abre como janela (modal=${missao.modal}, modo=${missao.modo || "-"})`);
  ok(missao.caixa.left <= 1 && missao.caixa.top <= 1 && missao.caixa.right >= missao.vw - 1 && missao.caixa.bottom >= missao.vh - 1,
    `${tag} missão: a Loja cobre a tela inteira (${missao.caixa.left},${missao.caixa.top} → ${missao.caixa.right},${missao.caixa.bottom} em ${missao.vw}×${missao.vh})`);
  ok(mesmoRecuo(missao), `${tag} missão: título, abas e conteúdo no mesmo recuo (${recuo(missao)})`);
  ok(missao.docW <= missao.vw, `${tag} missão: sem transbordo lateral (${missao.docW} ≤ ${missao.vw})`);

  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
