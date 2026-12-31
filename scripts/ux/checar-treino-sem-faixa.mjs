// Treino sem a faixa do duelo (cartão 278, desdobramento do 145): em 360×640, 412×892 e 1366×768, a conta duela,
// se rende, volta ao início e toca em "Treinar". O Treino usa a mesma tela do duelo e não pode herdar dele a faixa de
// painéis (celular) nem as abas do herói (computador). Depois, no duelo seguinte, a faixa volta.
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-treino-sem-faixa.mjs [pasta-de-capturas]   (BASE= opcional)
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/treino-sem-faixa";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(c, corpo, token) {
  const r = await fetch(BASE + c, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const t = await r.text(); try { return JSON.parse(t); } catch { return { t }; }
}
const suf = Date.now().toString(36); let n = 0;
async function conta(pre, nome) {
  const usuario = pre + suf + (n++);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "bancada",
    atributos: { forca: 15, agilidade: 13, vigor: 14, percepcao: 12, intelecto: 8, essencia: 10 } }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true, pularAnimacao: true, ritmoMesa: "rapido" }, token);
  return { usuario, token, ficha: f.id };
}
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const estado = (p) => p.evaluate(() => ({
  modo: document.querySelector("#duelo")?.dataset.modo,
  faixa: Boolean(document.querySelector("#duelo .jogo-folhas")?.checkVisibility()),
  abas: Boolean(document.querySelector("#duelo [role=tablist]")?.checkVisibility()),
  telaJogo: document.querySelector("#duelo")?.classList.contains("tela-jogo"),
}));
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`; const cel = w < 768;
  const A = await conta("ana", "Taro"), B = await conta("bia", "Rin");
  const d = await api("/api/duelos", { adversario: B.usuario, personagemId: A.ficha }, A.token);
  await api(`/api/duelos/${d.id}/aceitar`, { personagemId: B.ficha }, B.token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: cel, hasTouch: cel, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(30000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForSelector("#tela-tab-duelos", { state: "attached" }); await p.waitForTimeout(1000);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos").click());
  await p.waitForFunction(() => window.rpgDuelos); await p.waitForTimeout(800);
  await p.evaluate((id) => window.rpgDuelos.abrir(id), d.id);
  await p.waitForFunction(() => document.querySelector("#duelo .jogo-folhas") || document.querySelector("#duelo [role=tablist]"));
  const noDuelo = await estado(p);
  ok(cel ? noDuelo.faixa : noDuelo.abas, `${tag} duelo: ${cel ? "a faixa de painéis" : "as abas do herói"} à vista (${JSON.stringify(noDuelo)})`);
  await p.screenshot({ path: `${out}/1-duelo-${tag}.png` });
  await api(`/api/duelos/${d.id}/render`, {}, A.token);
  await p.evaluate((id) => window.rpgDuelos.abrir(id), d.id); await p.waitForTimeout(1000);
  await p.screenshot({ path: `${out}/2-duelo-fim-${tag}.png` });
  // Volta ao saguão como o jogador (botão de voltar do duelo) e abre o Treino.
  await p.evaluate(() => { const v = document.querySelector("#duelo-voltar"); if (v) v.click(); });
  await p.waitForTimeout(800);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos").click()); await p.waitForTimeout(800);
  if (cel) await p.evaluate(() => document.querySelector("#duelos-modo-treino")?.click());
  await p.waitForFunction(() => !document.querySelector("#treinar").disabled);
  let abriu = false;
  for (let i = 0; i < 4 && !abriu; i++) {
    await p.evaluate(() => document.querySelector("#treinar").click());
    abriu = await p.waitForFunction(() => !document.querySelector("#duelo").hidden && document.querySelector("#duelo").dataset.modo === "treino", null, { timeout: 7000 }).then(() => true, () => false);
  }
  ok(abriu, `${tag}: o Treino abriu depois do duelo`);
  await p.waitForTimeout(1500);
  const noTreino = await estado(p);
  await p.screenshot({ path: `${out}/3-treino-${tag}.png` });
  ok(!noTreino.faixa && !noTreino.abas && !noTreino.telaJogo, `${tag} treino: sem a faixa nem as abas do duelo (${JSON.stringify(noTreino)})`);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag} treino: nada vaza para o lado`);
  // O duelo seguinte monta a faixa de novo (o Treino não a apagou de vez).
  await p.evaluate(() => document.querySelector("#duelo-voltar")?.click()); await p.waitForTimeout(600);
  const d2 = await api("/api/duelos", { adversario: B.usuario, personagemId: A.ficha }, A.token);
  await api(`/api/duelos/${d2.id}/aceitar`, { personagemId: B.ficha }, B.token);
  await p.evaluate((id) => window.rpgDuelos.abrir(id), d2.id);
  const voltou = await p.waitForFunction((c) => document.querySelector(c ? "#duelo .jogo-folhas" : "#duelo [role=tablist]")?.checkVisibility(), cel, { timeout: 15000 }).then(() => true, () => false);
  await p.screenshot({ path: `${out}/4-duelo-de-novo-${tag}.png` });
  ok(voltou, `${tag} duelo seguinte: ${cel ? "a faixa" : "as abas"} de volta`);
  await api(`/api/duelos/${d2.id}/render`, {}, A.token);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
