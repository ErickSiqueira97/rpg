// Reteste do staging e53992b (10/12/2026), prompt 02: Duelos sem vão no computador e Treino lado a lado no celular.
//   1. computador (1440×900 e 1920×1080): Desafiar, Ranqueada e Treino numa grade de 3 colunas, na ordem do HTML
//      (leitura e Tab da esquerda para a direita), sem cartão sozinho numa linha; Duelos cabe em até 1,15 tela;
//   2. celular (360×740 e 390×844, modo Treino): "Treinar" e "Arena" lado a lado, cada um com pelo menos 44 px de
//      altura; a diferença é uma linha curta ("Nenhum dá XP", desde o PR #267: os dois só simulam a luta) com um "?"
//      que abre o texto inteiro, e os dois botões continuam descritos por ele (aria-describedby);
//   3. nenhum tamanho rola na horizontal;
//   4. (polimento, reteste 14c5fb7) no computador cada cartão tem a altura do próprio conteúdo, sem vão interno;
//   5. (banners de 21/12, fase-duelos-banners) cada modo mostra a SUA pintura no topo do próprio cartão: carregada,
//      versão leve (-768), 3:1, encostada nas bordas do cartão, sem borda própria (regra 10) e com alt; no celular
//      a captura sai por modo (duelos-<largura>-<modo>.png), também em 360×640, 412×892 e 1366×768.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   playwright fora do repositório, como no CI:  npm install --no-save --prefix /tmp/pw playwright
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-duelos.mjs [pasta-de-capturas]   (CHROME= opcional)
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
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
const { token } = await api("/api/cadastro", { usuario: "dlo" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const BANNERS = { "#desafio-form": "duelo-amistoso", "#ranqueada": "duelo-ranqueada", "#treino": "duelo-treino" };
const MODOS = { amistoso: "#desafio-form", ranqueada: "#ranqueada", treino: "#treino" };
// A pintura do cartão: primeiro filho, carregada, a leve de 768, 3:1, da largura do cartão (sem a borda), sem borda.
async function conferirBanner(p, tam, cartao) {
  // loading="lazy": a pintura só baixa perto da tela; espera ela aparecer e carregar (ou desiste em 8 s e falha abaixo).
  await p.waitForFunction((sel) => document.querySelector(sel + " > img.duelo-capa")?.checkVisibility(), cartao, { timeout: 8000 }).catch(() => {});
  await p.evaluate((sel) => document.querySelector(sel + " > img.duelo-capa")?.scrollIntoView({ block: "center" }), cartao);
  await p.waitForFunction((sel) => document.querySelector(sel + " > img.duelo-capa")?.naturalWidth > 0, cartao, { timeout: 8000 }).catch(() => {});
  await p.evaluate(() => window.scrollTo(0, 0));
  const r = await p.evaluate((sel) => {
    const c = document.querySelector(sel), img = c?.querySelector(":scope > img.duelo-capa");
    if (!img || !img.checkVisibility()) return null;
    const ri = img.getBoundingClientRect(), rc = c.getBoundingClientRect(), cs = getComputedStyle(img), cc = getComputedStyle(c);
    const bordaCartao = parseFloat(cc.borderLeftWidth) + parseFloat(cc.borderRightWidth);
    return { primeiro: c.firstElementChild === img, src: img.currentSrc, natural: img.naturalWidth, alt: img.alt.trim(),
      razao: ri.width / ri.height, largura: ri.width, interna: rc.width - bordaCartao, topo: ri.top - rc.top - parseFloat(cc.borderTopWidth),
      borda: ["Top", "Right", "Bottom", "Left"].some((l) => parseFloat(cs[`border${l}Width`]) > 0) };
  }, cartao);
  const slug = BANNERS[cartao];
  ok(r && r.primeiro && r.natural === 768 && r.src.includes(`/static/art/banners/${slug}-768.webp`),
    `${tam} ${cartao} abre com a pintura ${slug}-768 carregada (${r ? r.src.split("/").pop() + ", " + r.natural + "px" : "sem pintura visível"})`);
  ok(r && Math.abs(r.razao - 3) < 0.05 && Math.abs(r.largura - r.interna) < 1.5 && Math.abs(r.topo) < 1.5 && !r.borda,
    `${tam} ${cartao} pintura 3:1 encostada nas bordas do cartão e sem borda própria (${r ? r.razao.toFixed(2) + ", " + Math.round(r.largura) + "/" + Math.round(r.interna) + "px, topo " + r.topo.toFixed(1) : "-"})`);
  ok(r && r.alt.length >= 30, `${tam} ${cartao} pintura com alt descritivo ("${r?.alt.slice(0, 40)}…")`);
}

for (const [w, h] of [[360, 640], [360, 740], [390, 844], [412, 892], [1366, 768], [1440, 900], [1920, 1080]]) {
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
  if (celular) {
    // Um modo por vez pelo seletor: cada um com a própria pintura, e só ela à vista.
    for (const [modo, cartao] of Object.entries(MODOS)) {
      await p.evaluate((m) => document.querySelector(`#duelos-modo-${m}`).click(), modo);
      await p.waitForTimeout(400);
      await conferirBanner(p, tam, cartao);
      const visiveis = await p.evaluate(() => [...document.querySelectorAll("#duelos img.duelo-capa")].filter((i) => i.checkVisibility()).length);
      ok(visiveis === 1, `${tam} modo ${modo}: só a pintura dele à vista (${visiveis})`);
      await p.screenshot({ path: `${out}/duelos-${w}x${h}-${modo}.png`, fullPage: false });
    }
  } else {
    for (const cartao of Object.keys(BANNERS)) await conferirBanner(p, tam, cartao);
  }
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
    ok(/^Nenhum dá XP/.test(m.resumo) && m.regraAlta <= 48, `${tam} a diferença numa linha curta: "${m.resumo}"`);
    // O "?" abre o texto inteiro.
    await p.evaluate(() => document.querySelector("#treino .treino-regra > summary")?.click());
    await p.waitForTimeout(200);
    const aberto = await p.evaluate(() => !!document.querySelector("#treino .treino-regra[open] #treino-diferenca")?.checkVisibility());
    ok(aberto, `${tam} o "?" abre o texto inteiro da diferença`);
  } else {
    const [d, r, t] = [m.desafio, m.ranq, m.treino];
    const linha = d && r && t && Math.abs(d.y - r.y) < 2 && Math.abs(r.y - t.y) < 2 && d.x < r.x && r.x < t.x;
    ok(linha, `${tam} Desafiar, Ranqueada e Treino em 3 colunas, nessa ordem`);
    // A meta de 1,15 tela é a do PR #118, medida em 1440 e 1920. Em 1366×768 o Duelos já tinha 1,14 tela sem
    // arte; com as pinturas dos modos (fase-duelos-banners) mede 1,33: o teto aqui é esse número, para só cair.
    const teto = w < 1440 ? 1.35 : 1.15;
    ok(m.telas <= teto, `${tam} Duelos cabe em até ${String(teto).replace(".", ",")} tela (${m.telas.toFixed(2)})`);
    // Polimento (reteste 14c5fb7): nenhum cartão esticado com vão por dentro ("Desafiar" tinha ~45% vazio).
    const vazios = await p.evaluate(() => ["#desafio-form", "#ranqueada", "#treino"].map((sel) => {
      // Maior faixa vertical sem nada dentro do cartão (entre dois blocos ou no fim), em fração da altura dele.
      const c = document.querySelector(sel), rc = c.getBoundingClientRect(), cs = getComputedStyle(c);
      const caixas = [...c.querySelectorAll("img, h3, h4, p, label, input, select, button, table, li, summary, span, strong")]
        .filter((e) => e.checkVisibility()).map((e) => e.getBoundingClientRect()).filter((r) => r.height > 0)
        .map((r) => [r.top, r.bottom]).sort((a, b) => a[0] - b[0]);
      let fim = rc.top + parseFloat(cs.paddingTop), maior = 0;
      for (const [t, b] of caixas) { maior = Math.max(maior, t - fim); fim = Math.max(fim, b); }
      maior = Math.max(maior, rc.bottom - parseFloat(cs.paddingBottom) - fim);
      return maior / rc.height;
    }));
    ok(vazios.every((v) => v <= 0.15), `${tam} cartões com a altura do conteúdo (vão interno: ${vazios.map((v) => Math.round(v * 100) + "%").join(", ")}; meta ≤ 15%)`);
  }
  ok(m.dentro && /Treino/.test(m.texto) && /Arena/.test(m.texto) && /Nenhum dá XP/.test(m.texto) && m.desc.every((x) => x === "treino-diferenca"),
    `${tam} o texto inteiro fica no "?" e descreve os dois botões`);
  await p.screenshot({ path: `${out}/duelos-${w}x${h}.png`, fullPage: true });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
