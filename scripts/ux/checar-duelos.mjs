// Reteste do staging e53992b (10/12/2026), prompt 02: Duelos sem vão no computador e Treino lado a lado no celular.
//   1. computador (1440×900 e 1920×1080): Desafiar, Ranqueada e Treino numa grade de 3 colunas, na ordem do HTML
//      (leitura e Tab da esquerda para a direita), sem cartão sozinho numa linha; Duelos cabe em até 1,15 tela;
//   2. celular (360×740 e 390×844, modo Treino): "Treinar (com XP)" e "Arena (sem XP)" lado a lado, cada um com
//      pelo menos 44 px de altura; a diferença é uma linha curta ("Arena não dá XP") com um "?" que abre o texto
//      inteiro, e os dois botões continuam descritos por ele (aria-describedby);
//   3. nenhum tamanho rola na horizontal;
//   4. (polimento, reteste 14c5fb7) no computador cada cartão tem a altura do próprio conteúdo, sem vão interno.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-duelos.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/duelos";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "dlo" + Date.now().toString(36), senha: "senha-de-teste-123" });
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of [[360, 740], [390, 844], [1440, 900], [1920, 1080]]) {
  const tam = `${w}×${h}`;
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  await p.goto(BASE + "/");
  await p.waitForSelector("#tela-tab-duelos", { state: "attached" });
  await p.waitForTimeout(1000);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos").click());
  await p.waitForTimeout(1000);
  if (celular) { await p.evaluate(() => document.querySelector("#duelos-modo-treino").click()); await p.waitForTimeout(400); }
  const m = await p.evaluate(() => {
    const caixa = (s) => { const e = document.querySelector(s); if (!e || !e.checkVisibility()) return null; const r = e.getBoundingClientRect(); return { x: r.left, y: r.top + scrollY, w: r.width, h: r.height }; };
    const regra = document.querySelector("#treino .treino-regra");
    const desc = ["#treinar", "#arena"].map((s) => document.querySelector(s)?.getAttribute("aria-describedby"));
    return {
      sw: document.documentElement.scrollWidth, telas: document.documentElement.scrollHeight / innerHeight,
      desafio: caixa("#desafio-form"), ranq: caixa("#ranqueada"), treino: caixa("#treino"),
      treinar: caixa("#treinar"), arena: caixa("#arena"),
      resumo: regra?.querySelector("summary")?.textContent.replace(/\s+/g, " ").trim() || "",
      regraAlta: regra?.querySelector("summary")?.getBoundingClientRect().height || 0,
      dentro: !!regra && regra.contains(document.querySelector("#treino-diferenca")),
      texto: document.querySelector("#treino-diferenca")?.textContent || "", desc,
    };
  });
  ok(m.sw <= w, `${tam} Duelos sem rolagem horizontal (${m.sw}px)`);
  if (celular) {
    const lado = m.treinar && m.arena && Math.abs(m.treinar.y - m.arena.y) < 2 && m.arena.x >= m.treinar.x + m.treinar.w;
    ok(lado, `${tam} Treinar e Arena lado a lado`);
    ok(m.treinar && m.arena && m.treinar.h >= 44 && m.arena.h >= 44, `${tam} Treinar e Arena com 44 px ou mais (${m.treinar?.h}/${m.arena?.h})`);
    ok(/^Arena não dá XP/.test(m.resumo) && m.regraAlta <= 48, `${tam} a diferença numa linha curta: "${m.resumo}"`);
    // O "?" abre o texto inteiro.
    await p.evaluate(() => document.querySelector("#treino .treino-regra > summary")?.click());
    await p.waitForTimeout(200);
    const aberto = await p.evaluate(() => !!document.querySelector("#treino .treino-regra[open] #treino-diferenca")?.checkVisibility());
    ok(aberto, `${tam} o "?" abre o texto inteiro da diferença`);
  } else {
    const [d, r, t] = [m.desafio, m.ranq, m.treino];
    const linha = d && r && t && Math.abs(d.y - r.y) < 2 && Math.abs(r.y - t.y) < 2 && d.x < r.x && r.x < t.x;
    ok(linha, `${tam} Desafiar, Ranqueada e Treino em 3 colunas, nessa ordem`);
    ok(m.telas <= 1.15, `${tam} Duelos cabe em até 1,15 tela (${m.telas.toFixed(2)})`);
    // Polimento (reteste 14c5fb7): nenhum cartão esticado com vão por dentro ("Desafiar" tinha ~45% vazio).
    const vazios = await p.evaluate(() => ["#desafio-form", "#ranqueada", "#treino"].map((sel) => {
      // Maior faixa vertical sem nada dentro do cartão (entre dois blocos ou no fim), em fração da altura dele.
      const c = document.querySelector(sel), rc = c.getBoundingClientRect(), cs = getComputedStyle(c);
      const caixas = [...c.querySelectorAll("h3, h4, p, label, input, select, button, table, li, summary, span, strong")]
        .filter((e) => e.checkVisibility()).map((e) => e.getBoundingClientRect()).filter((r) => r.height > 0)
        .map((r) => [r.top, r.bottom]).sort((a, b) => a[0] - b[0]);
      let fim = rc.top + parseFloat(cs.paddingTop), maior = 0;
      for (const [t, b] of caixas) { maior = Math.max(maior, t - fim); fim = Math.max(fim, b); }
      maior = Math.max(maior, rc.bottom - parseFloat(cs.paddingBottom) - fim);
      return maior / rc.height;
    }));
    ok(vazios.every((v) => v <= 0.15), `${tam} cartões com a altura do conteúdo (vão interno: ${vazios.map((v) => Math.round(v * 100) + "%").join(", ")}; meta ≤ 15%)`);
  }
  ok(m.dentro && /Treinar dá XP/.test(m.texto) && /Arena não dá XP/.test(m.texto) && m.desc.every((x) => x === "treino-diferenca"),
    `${tam} o texto inteiro fica no "?" e descreve os dois botões`);
  await p.screenshot({ path: `${out}/duelos-${w}.png`, fullPage: true });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
