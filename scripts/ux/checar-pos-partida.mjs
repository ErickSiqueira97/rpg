// Pós-partida da Liga Ranqueada (Fase 2): o cartão do +1/−1 Fragmento depois de um duelo ranqueado.
// Em 360×640, 412×892 e 1280×800, claro e escuro. Falha se o cartão não abrir, vazar da tela, precisar rolar no
// celular, não mostrar a subida de divisão, ou abrir de novo depois de visto.
// Servidor local, modo falso, banco temporário e a liga ligada:
//   DATABASE_PATH=/tmp/rpg-pp.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-pos-partida.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-pos-partida";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));

// Um vencedor por tela: vence 2 duelos ranqueados (contra 2 contas diferentes) e sobe para Recruta da Guilda II.
async function semente(i) {
  const contas = [];
  for (const papel of ["v", "a", "b"]) {
    const { token } = await api("/api/cadastro", { usuario: "pp" + papel + i + Date.now().toString(36).slice(-4), senha: "senha-de-teste-123" });
    const ficha = await api("/api/personagens", { nome: "Herói " + papel, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos: ATRIBUTOS }, token);
    contas.push({ token, ficha: ficha.id });
  }
  const [v, ...outros] = contas;
  for (const o of outros) {
    await api("/api/ranqueada/fila", { personagemId: v.ficha }, v.token);
    const r = await api("/api/ranqueada/fila", { personagemId: o.ficha }, o.token);
    await api("/api/duelos/" + r.duelo + "/render", {}, o.token);
  }
  return v.token;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
let n = 0;
for (const [w, h] of [[360, 640], [412, 892], [1280, 800]]) for (const tema of ["light", "dark"]) {
  const tag = `${w}x${h}-${tema}`;
  const token = await semente(n++);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  await p.evaluate(() => window.rpgRankings.posPartida());
  await p.waitForSelector("dialog.pp[open]");
  await p.waitForTimeout(700);
  await p.screenshot({ path: path.join(out, `${tag}-1-animando.png`) });
  await p.waitForTimeout(1500);
  const m1 = await p.evaluate(() => {
    const d = document.querySelector("dialog.pp"); const r = d.getBoundingClientRect();
    return { origem: d.querySelector(".pp-origem").textContent, titulo: d.querySelector(".pp-titulo").textContent,
      delta: d.querySelector(".pp-delta").textContent, cheios: d.querySelectorAll(".pp-pip-cheio").length,
      cabe: r.top >= 0 && r.bottom <= innerHeight + 1 && r.left >= 0 && r.right <= innerWidth + 1, rola: d.scrollHeight > d.clientHeight + 1 };
  });
  ok(/1 de 2/.test(m1.origem) && m1.titulo === "Vitória!" && m1.delta === "+1 Fragmento" && m1.cheios === 1, `${tag}: 1º cartão, vitória com 1 pip aceso`);
  ok(m1.cabe && !m1.rola, `${tag}: o cartão cabe na tela sem rolar`);
  await p.screenshot({ path: path.join(out, `${tag}-2-vitoria.png`) });
  await p.click("dialog.pp .pp-seguir");
  await p.waitForTimeout(2600);
  const m2 = await p.evaluate(() => {
    const d = document.querySelector("dialog.pp");
    return { origem: d.querySelector(".pp-origem").textContent, posicao: d.querySelector(".pp-posicao").textContent,
      selo: d.querySelector(".pp-selo:not([hidden])")?.textContent || "", painel: !!d.querySelector(".pp-painel") };
  });
  ok(/2 de 2/.test(m2.origem) && m2.posicao === "Recruta da Guilda II" && /Subiu para Recruta da Guilda II/.test(m2.selo) && m2.painel,
    `${tag}: 2º cartão, subida para Recruta da Guilda II com "Ver o painel"`);
  await p.screenshot({ path: path.join(out, `${tag}-3-subiu.png`) });
  await p.click("dialog.pp .pp-seguir");
  await p.waitForTimeout(300);
  ok(!(await p.$("dialog.pp")), `${tag}: Continuar fecha o cartão`);
  await p.waitForTimeout(5200);
  await p.evaluate(() => window.rpgRankings.posPartida());
  await p.waitForTimeout(800);
  ok(!(await p.$("dialog.pp")), `${tag}: visto não abre de novo`);
  ok(!erros.length, `${tag}: sem erro no console${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
