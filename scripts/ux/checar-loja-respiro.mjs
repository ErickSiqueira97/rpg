// Loja com respiro (QA do Erick, 22/12): sem "Comprando para", sem divisória sob o cabeçalho,
// abas e sub-abas de Visuais numa linha só no computador, e nada quebrado no celular.
// Abre a Loja de verdade em 360×640, 412×892 e 1366×768 e confere:
//   1. nenhum texto "Comprando para" visível em nenhuma aba;
//   2. nenhuma borda horizontal entre o pé do cabeçalho e o topo das abas (nem border-bottom do cabeçalho);
//   3. computador: todas as abas na mesma linha, sem rolagem nem corte; idem as sub-abas de Visuais;
//      fonte das abas não encolhe (>= 14 px);
//   4. todas as vistas: documento sem transbordo lateral e o painel dentro da tela;
//   5. computador: a grade de Visuais com 4 colunas.
// Uso: NODE_PATH=/tmp/pw/node_modules BASE=http://127.0.0.1:8765 node scripts/ux/checar-loja-respiro.mjs /tmp/telas-loja-respiro
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-loja-respiro";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
const nota = (m) => console.log("  ..    " + m);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

const ABAS = [["visuais", "loja-tab-mesa"], ["equipamentos", "loja-tab-equipamentos"], ["alquimia", "loja-tab-pocoes"],
  ["pergaminhos", "loja-tab-pergaminhos"], ["aventura", "loja-tab-aventura"], ["servicos", "loja-tab-servicos"], ["diamantes", "loja-tab-diamantes"]];

function medir() {
  const d = document.querySelector("#loja-dialog");
  const cab = d.querySelector(".loja-cabecalho"), abas = d.querySelector(".loja-abas");
  const rc = cab.getBoundingClientRect(), ra = abas.getBoundingClientRect();
  const temBorda = (s, lado) => s["border" + lado + "Style"] !== "none" && parseFloat(s["border" + lado + "Width"]) > 0;
  // Linhas horizontais entre o pé do cabeçalho e o topo das abas: borda de baixo do cabeçalho,
  // ou borda de cima/baixo de qualquer elemento visível que caia nessa faixa (inclui ::before/::after do cabeçalho).
  const linhas = [];
  const sCab = getComputedStyle(cab);
  if (temBorda(sCab, "Bottom")) linhas.push("header.loja-cabecalho border-bottom");
  for (const pseudo of ["::before", "::after"]) {
    const s = getComputedStyle(cab, pseudo);
    if (s.content !== "none" && s.content !== "normal" && (temBorda(s, "Bottom") || temBorda(s, "Top") || (parseFloat(s.height) <= 3 && s.backgroundColor !== "rgba(0, 0, 0, 0)")))
      linhas.push("header.loja-cabecalho" + pseudo);
  }
  for (const e of d.querySelectorAll("*")) {
    if (!e.checkVisibility() || e === abas || abas.contains(e) || cab.contains(e)) continue;
    const r = e.getBoundingClientRect();
    if (r.top >= rc.bottom - 2 && r.bottom <= ra.top + 2) {
      const s = getComputedStyle(e);
      if (temBorda(s, "Top") || temBorda(s, "Bottom") || (r.height <= 3 && r.width > 40)) linhas.push(e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + "." + e.className);
    }
  }
  const botoes = [...abas.querySelectorAll('[role="tab"]')].filter((b) => b.checkVisibility());
  const topos = new Set(botoes.map((b) => Math.round(b.getBoundingClientRect().top)));
  const rotulosQuebrados = botoes.filter((b) => { const l = b.querySelector(".aba-rotulo") || b; return l.getClientRects().length > 1 || l.getBoundingClientRect().height > parseFloat(getComputedStyle(l).lineHeight || "20") * 1.6; }).map((b) => b.textContent.trim());
  const filtros = d.querySelector("#mesa-filtros");
  const subs = filtros && filtros.checkVisibility() ? [...filtros.children].filter((b) => b.checkVisibility()) : [];
  const toposSubs = new Set(subs.map((b) => Math.round(b.getBoundingClientRect().top)));
  const painel = [...d.querySelectorAll(".loja-painel")].find((p) => !p.hidden);
  const grade = painel && painel.querySelector(".loja-grade, .inv-grade");
  const dr = d.getBoundingClientRect();
  const cs = getComputedStyle(d);
  const para = [...d.querySelectorAll("*")].filter((e) => e.checkVisibility() && e.children.length === 0 && /Comprando para/i.test(e.textContent));
  return {
    vw: innerWidth, docW: document.documentElement.scrollWidth,
    dialogo: { left: Math.round(dr.left), right: Math.round(dr.right), width: Math.round(dr.width), padL: cs.paddingLeft, padR: cs.paddingRight },
    linhas, para: para.length,
    abas: { n: botoes.length, linhas: topos.size, rola: abas.scrollWidth > abas.clientWidth + 1, quebrados: rotulosQuebrados,
      fonte: botoes[0] ? parseFloat(getComputedStyle(botoes[0]).fontSize) : 0, largura: Math.round(ra.width) },
    subs: { n: subs.length, linhas: toposSubs.size, rola: filtros ? filtros.scrollWidth > filtros.clientWidth + 1 : false,
      fonte: subs[0] ? parseFloat(getComputedStyle(subs[0]).fontSize) : 0 },
    colunas: grade ? getComputedStyle(grade).gridTemplateColumns.split(" ").length : 0,
    margemConteudo: Math.round(ra.left - dr.left),
  };
}

const usuario = "respiro" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
if (!token || !ficha.id) { console.error("semente falhou", ficha); process.exit(2); }

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const resumo = {};
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const movel = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  const termo = p.locator("dialog.termo[open] button", { hasText: "Li e aceito" });
  if (await termo.count()) { await termo.click(); await p.waitForTimeout(500); }
  await p.evaluate(() => document.querySelector("#abrir-loja")?.click());
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(1200);
  resumo[tag] = {};
  for (const [nome, id] of ABAS) {
    await p.evaluate((i) => document.getElementById(i)?.click(), id);
    await p.waitForTimeout(700);
    const m = await p.evaluate(medir);
    resumo[tag][nome] = m;
    await p.screenshot({ path: `${out}/loja-${nome}-${tag}.png` });
    ok(m.para === 0, `${tag} ${nome}: sem "Comprando para"`);
    ok(m.linhas.length === 0, `${tag} ${nome}: sem divisória entre cabeçalho e abas` + (m.linhas.length ? " → " + m.linhas.join(", ") : ""));
    ok(m.docW <= m.vw && m.dialogo.left >= 0 && m.dialogo.right <= m.vw, `${tag} ${nome}: sem transbordo lateral (doc ${m.docW}/${m.vw}, painel ${m.dialogo.left}..${m.dialogo.right})`);
    if (!movel) {
      ok(m.abas.linhas === 1 && !m.abas.rola && m.abas.quebrados.length === 0, `${tag} ${nome}: ${m.abas.n} abas numa linha, sem rolar nem quebrar rótulo` + (m.abas.quebrados.length ? " → " + m.abas.quebrados.join(", ") : ""));
      ok(m.abas.fonte >= 14, `${tag} ${nome}: fonte das abas legível (${m.abas.fonte}px)`);
      if (nome === "visuais") {
        ok(m.subs.n > 0 && m.subs.linhas === 1 && !m.subs.rola, `${tag} visuais: ${m.subs.n} sub-abas numa linha (linhas=${m.subs.linhas}, rola=${m.subs.rola})`);
        ok(m.subs.fonte >= 14, `${tag} visuais: fonte das sub-abas legível (${m.subs.fonte}px)`);
        ok(m.colunas === 4, `${tag} visuais: grade com ${m.colunas} colunas`);
      }
    }
    nota(`${tag} ${nome}: painel ${m.dialogo.width}px (pad ${m.dialogo.padL}/${m.dialogo.padR}), margem do conteúdo ${m.margemConteudo}px, abas ${m.abas.largura}px em ${m.abas.linhas} linha(s), sub-abas ${m.subs.n} em ${m.subs.linhas} linha(s), colunas ${m.colunas}`);
  }
  ok(erros.length === 0, `${tag}: sem erro de página` + (erros.length ? " → " + erros.slice(0, 2).join(" | ") : ""));
  await ctx.close();
}
await b.close();
fs.writeFileSync(path.join(out, "medidas.json"), JSON.stringify(resumo, null, 1));
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo");
process.exit(falhas ? 1 : 0);
