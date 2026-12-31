// Cartão 215: a seção da Torre Infinita na aba Rankings, em 360×640, 412×892 e 1366×768. Confere:
//   - a aba «Torre» nasce do catálogo do servidor, ao lado das outras, e abre a lista sem erro de JavaScript;
//   - o pódio e a lista na ordem do quadro (andar → turnos → data), com «Nº andar» e herói · Via/classe · nível;
//   - a minha linha marcada; nenhum recorte (Mundo, Guilda, Amigos) na Torre; o texto "null" nunca aparece;
//   - nada rola de lado e nenhuma caixa dentro de caixa (regra 10).
// Servidor local, modo falso, banco temporário e a liga ligada:
//   DATABASE_PATH=$TMPDIR/rpg-rk-torre/rpg.sqlite RPG_LLM_FAKE=1 PORT=8792 RPG_LIGA_INICIO=2026-12-01 \
//       CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=$TMPDIR/rpg-rk-torre/rpg.sqlite RPG_LIGA_INICIO=2026-12-01 \
//       python scripts/ux/semear_rankings_torre.py http://127.0.0.1:8792 > semente.json
//   BASE=http://127.0.0.1:8792 node scripts/ux/checar-rankings-torre.mjs semente.json [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = process.argv[3] || "telas-rankings-torre";
fs.mkdirSync(out, { recursive: true });
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

// Caixa = borda nos quatro lados; controles (folhas) e peças redondas não contam. A mesma régua do checar-arvore.
function caixasAninhadas(sel) {
  const caixa = (e) => {
    if (!e.checkVisibility || !e.checkVisibility() || e instanceof SVGElement) return false;
    const st = getComputedStyle(e);
    const lados = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(st["border" + l + "Width"]) > 0
      && st["border" + l + "Style"] !== "none" && st["border" + l + "Color"] !== "rgba(0, 0, 0, 0)");
    if (!lados) return false;
    const r = e.getBoundingClientRect();
    return r.height >= 16 && (parseFloat(st.borderTopLeftRadius) || 0) < 0.4 * Math.min(r.width, r.height);
  };
  const folha = (e) => e.matches("button, input, select, textarea, summary");
  const raiz = document.querySelector(sel);
  const achados = [];
  if (!raiz) return achados;
  raiz.querySelectorAll("*").forEach((e) => {
    if (!caixa(e) || folha(e)) return;
    for (let pai = e.parentElement; pai && pai !== raiz.parentElement; pai = pai.parentElement) {
      if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
    }
  });
  return [...new Set(achados)];
}

const eu = seed.contas[0];
const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
try {
  for (const [w, h] of TAMANHOS) {
    const tag = `${w}x${h}`;
    const celular = w < 800;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("lobbyTela", "herois"); }, eu.token);
    const p = await ctx.newPage();
    const erros = [];
    p.on("pageerror", (e) => erros.push(e.message));
    await p.goto(BASE + "/");
    await p.waitForSelector("#lobby:not([hidden])", { timeout: 45000 });
    await p.click("#tela-tab-rankings");
    await p.waitForSelector("#rk-aba-torre", { timeout: 45000 });
    const abas = await p.$$eval(".rk-abas [role=tab]", (l) => l.map((a) => a.textContent));
    ok(abas.at(-1) === "Torre" && abas.length === 7, tag + ": aba Torre no fim das abas do catálogo — " + abas.join(", "));
    // Simetria: no computador as 7 numa linha; no celular (3 colunas) a Torre, sozinha na 3ª linha, ocupa a linha toda.
    const g = await p.evaluate(() => {
      const r = (sel) => document.querySelector(sel).getBoundingClientRect();
      const lista = r(".rk-abas");
      return { mesmaLinha: Math.abs(r("#rk-aba-torre").top - r("#rk-aba-liga").top) < 2,
        linhaToda: Math.abs(r("#rk-aba-torre").width - lista.width) < 2 };
    });
    ok(w >= 800 ? g.mesmaLinha : g.linhaToda, tag + (w >= 800 ? ": as 7 abas numa linha" : ": a aba Torre ocupa a linha inteira"));
    await p.click("#rk-aba-torre");
    await p.waitForFunction(() => document.querySelector("#rk-lista[aria-labelledby=rk-aba-torre]"), null, { timeout: 45000 });
    await p.waitForFunction(() => !document.querySelector(".rk-area-lista[aria-busy]"), null, { timeout: 45000 });
    const m = await p.evaluate(() => {
      const area = document.querySelector(".rk-area-lista");
      return {
        cab: area.querySelector(".rk-lista-cabeca").textContent,
        podio: [...area.querySelectorAll(".rk-podio-valor")].map((e) => e.textContent),
        linhas: [...area.querySelectorAll(".rk-lista:not(.rk-lista-ancora) .rk-linha")].map((e) => e.textContent),
        nomes: [...area.querySelectorAll(".rk-podio-nome, .rk-lista:not(.rk-lista-ancora) .rk-nome strong")].map((e) => e.textContent),
        voce: !!area.querySelector(".rk-linha-voce, .rk-podio-voce"),
        recortes: area.querySelectorAll(".rk-recortes").length,
        nulo: /\bnull\b|undefined/.test(area.textContent),
        largura: document.documentElement.scrollWidth <= innerWidth + 1,
      };
    });
    ok(/Torre Infinita/.test(m.cab) && /5 heróis/.test(m.cab), tag + ": cabeçalho — " + m.cab);
    ok(m.podio.join("|") === "15º andar|11º andar|7º andar", tag + ": pódio na ordem do quadro — " + m.podio.join(", "));
    ok(m.linhas.length === 2 && m.linhas.every((t) => /º andar/.test(t) && /nv \d+/.test(t)), tag + ": 4º e 5º com andar e herói · Via · nível — " + m.linhas.join(" / "));
    ok(m.voce && m.linhas.some((t) => t.includes("(você)") && t.includes(eu.heroi)), tag + ": a minha linha marcada");
    ok(m.recortes === 0, tag + ": a Torre não mostra recortes");
    ok(!m.nulo, tag + ": nenhum null/undefined no texto");
    ok(m.largura, tag + ": nada rola de lado");
    ok(!(await p.evaluate(caixasAninhadas, ".rk-area-lista")).length, tag + ": sem caixa dentro de caixa — " + (await p.evaluate(caixasAninhadas, ".rk-area-lista")).join(", "));
    await p.locator(".rk-area-lista").scrollIntoViewIfNeeded();
    await p.screenshot({ path: path.join(out, `rankings-torre-${w}x${h}.png`), fullPage: true });
    ok(!erros.length, tag + ": sem erro de JavaScript " + erros.join(" | "));
    await ctx.close();
  }
} finally {
  await b.close();
}
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
