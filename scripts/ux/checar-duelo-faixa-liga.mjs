// Cartão 386 (Auditoria 108 · Duelos e Ligas): a faixa da liga sob o placar do duelo ranqueado. Duas contas entram na fila,
// o duelo ranqueado abre e a tela é conferida em 320, 360, 412 e 1366 px, claro e escuro. Falha se a faixa faltar, não
// disser a posição, os Fragmentos e o que a vitória e a derrota valem, sair da largura do placar, ficar acima dele, se a
// página rolar para o lado ou se houver erro de JavaScript.
// Servidor local, modo falso, banco temporário e a liga ligada:
//   DATABASE_PATH=/tmp/rpg-faixa.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-duelo-faixa-liga.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-faixa-liga";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const sufixo = Date.now().toString(36).slice(-5);
const contas = [];
for (const [i, nome] of [["a", "Taro Lâmina-de-Vento"], ["b", "Fausto Lúmen"]]) {
  const { token } = await api("/api/cadastro", { usuario: "fx" + i + sufixo, senha: "senha-de-teste-123", termo: true });
  const ch = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos: ATRIBUTOS }, token);
  contas.push({ token, personagem: ch.id });
}
await api("/api/ranqueada/fila", { personagemId: contas[0].personagem }, contas[0].token);
const { duelo } = await api("/api/ranqueada/fila", { personagemId: contas[1].personagem }, contas[1].token);
ok(Boolean(duelo), "semente: duelo ranqueado pareado pela fila");
const visto = await api("/api/duelos/" + duelo, null, contas[0].token);
ok(Boolean(visto.ligaEmJogo && visto.ligaEmJogo.vale), "a API do duelo traz a liga em jogo (a liga precisa estar ligada)");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[320, 640], [360, 640], [412, 892], [1366, 768]]) for (const tema of ["light", "dark"]) {
  const tag = `${w}x${h}-${tema}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, contas[0].token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click()); await p.waitForTimeout(600);
  await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo);
  await p.waitForSelector("#duelo:not([hidden]) #duelo-liga").catch(() => {});
  const m = await p.evaluate(() => {
    const f = document.querySelector("#duelo-liga");
    if (!f) return null;
    const r = f.getBoundingClientRect(), placar = document.querySelector("#duelo-placar").getBoundingClientRect();
    return { texto: f.textContent, rola: document.documentElement.scrollWidth > innerWidth,
      dentro: r.left >= placar.left - 1 && r.right <= placar.right + 1, abaixo: r.top >= placar.bottom - 1 };
  });
  ok(Boolean(m), `${tag}: a faixa da liga aparece no duelo ranqueado`);
  if (m) {
    ok(/Recruta da Guilda III · 0\/2 Fragmentos/.test(m.texto) && /Vitória: \+1 Fragmento\. Derrota: /.test(m.texto),
      `${tag}: posição, Fragmentos e o que a vitória e a derrota valem ("${m.texto}")`);
    ok(m.dentro && m.abaixo, `${tag}: a faixa fica sob o placar, na largura dele`);
    ok(!m.rola, `${tag}: nada rola para o lado`);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript ${erros.join(" | ")}`);
  await p.screenshot({ path: path.join(out, `faixa-liga-${tag}.png`) });
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s).` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
