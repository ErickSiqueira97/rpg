// Duelos em cartões de modo (21/12/2026, ordem do Erick): a aba segue o padrão das missões — grade de cartões
// com a pintura de cada modo; apertou, o cartão abre com animação e mostra o formulário inteiro.
//   1. a aba abre com os três cartões FECHADOS (Desafiar, Ranqueada, Treino), cada um com a sua pintura do #365
//      (versão leve -768, alt descritivo, encostada nas bordas do cartão, sem borda própria) e o resumo na cara:
//      a Ranqueada mostra o posto/o que falta; o Treino, a configuração atual (que acompanha os chips);
//   2. sanfona: abrir um cartão fecha o que estava aberto; tocar no aberto fecha; o formulário aberto é o de
//      sempre, inteiro (Desafiar: nome + personagem + recentes; Ranqueada: placa + entrar na fila + painel;
//      Treino: nível/dificuldade/oponente + Treinar e Arena lado a lado, 44 px, com a diferença no "?");
//   3. alturas da aba fechada (a tela que sobra para os outros modos): 360×640 ≤ 1,45 tela (antes: 1,44 com o
//      formulário do Amistoso sempre aberto), 412×892 ≤ 1,10 (antes: 1,05), 1366×768 ≤ 1,05 (antes: 1,33) e
//      1440×900 ≤ 1,15 (a meta do PR #118); no computador, os cartões fechados dividem a primeira linha na
//      ordem do HTML e o aberto ocupa a largura inteira;
//   4. nenhum tamanho rola na horizontal, fechado ou aberto.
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
const MODOS = { amistoso: "duelo-amistoso", ranqueada: "duelo-ranqueada", treino: "duelo-treino" };
const TETOS = { "360×640": 1.45, "412×892": 1.10, "1366×768": 1.05, "1440×900": 1.15 };

// A pintura do cartão fechado: dentro do botão do cartão, carregada, a leve de 768, encostada no topo e nas
// laterais do cartão, sem borda própria; 3:1 no computador, faixa central de 4,5:1 no celular.
async function conferirBanner(p, tam, modo, slug, celular) {
  const cartao = `#duelos .duelo-modo[data-modo="${modo}"]`;
  await p.waitForFunction((sel) => document.querySelector(sel + " .duelo-capa")?.naturalWidth > 0, cartao, { timeout: 8000 }).catch(() => {});
  const r = await p.evaluate((sel) => {
    const c = document.querySelector(sel), img = c?.querySelector(".duelo-capa");
    if (!img) return null;
    const ri = img.getBoundingClientRect(), rc = c.getBoundingClientRect(), cs = getComputedStyle(img), cc = getComputedStyle(c);
    const bordaCartao = parseFloat(cc.borderLeftWidth) + parseFloat(cc.borderRightWidth);
    return { src: img.currentSrc, natural: img.naturalWidth, alt: img.alt.trim(),
      razao: ri.width / ri.height, largura: ri.width, interna: rc.width - bordaCartao,
      topo: ri.top - rc.top - parseFloat(cc.borderTopWidth),
      borda: ["Top", "Right", "Bottom", "Left"].some((l) => parseFloat(cs[`border${l}Width`]) > 0) };
  }, cartao);
  ok(r && r.natural === 768 && r.src.includes(`/static/art/banners/${slug}-768.webp`),
    `${tam} ${modo}: pintura ${slug}-768 carregada no cartão (${r ? r.src.split("/").pop() : "sem pintura"})`);
  const razao = celular ? 4.5 : 3;
  ok(r && Math.abs(r.razao - razao) < 0.08 && Math.abs(r.largura - r.interna) < 1.5 && Math.abs(r.topo) < 1.5 && !r.borda,
    `${tam} ${modo}: pintura ${celular ? "4,5:1 recortada" : "3:1"} encostada nas bordas do cartão e sem borda própria (${r ? r.razao.toFixed(2) : "-"})`);
  ok(r && r.alt.length >= 30, `${tam} ${modo}: pintura com alt descritivo`);
}

const estado = (p) => p.evaluate(() => {
  const cartoes = [...document.querySelectorAll("#duelos .duelo-modo")].map((c) => ({
    modo: c.dataset.modo, aberto: c.dataset.dueloAberto === "true",
    oculto: c.querySelector(".duelo-modo-corpo").hidden,
    x: Math.round(c.getBoundingClientRect().left), y: Math.round(c.getBoundingClientRect().top + scrollY),
    largura: Math.round(c.getBoundingClientRect().width),
    resumo: (c.querySelector(".duelo-modo-resumo")?.textContent || "").trim(),
  }));
  return { cartoes, telas: document.documentElement.scrollHeight / innerHeight, sw: document.documentElement.scrollWidth };
});
// Select de personagem com um herói só some e vira a frase "Com <herói>" (selecaoUnica): um dos dois à vista.
const personagemVisivel = (p, sel) => p.evaluate((s) => {
  const e = document.querySelector(s);
  if (!e) return false;
  if (e.checkVisibility()) return true;
  const frase = e.nextElementSibling;
  return Boolean(frase?.classList.contains("selecao-unica") && frase.checkVisibility());
}, sel);

for (const [w, h] of [[360, 640], [412, 892], [1366, 768], [1440, 900]]) {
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
  await p.waitForFunction(() => document.querySelector(".duelo-modo")?.getBoundingClientRect().height > 50, null, { timeout: 15000 });
  await p.waitForTimeout(800);

  let e = await estado(p);
  ok(e.cartoes.length === 3 && e.cartoes.every((c) => !c.aberto && c.oculto), `${tam} abre com os três cartões de modo fechados`);
  ok(e.sw <= w, `${tam} Duelos fechado sem rolagem horizontal (${e.sw}px)`);
  ok(e.telas <= TETOS[tam], `${tam} Duelos fechado cabe em até ${String(TETOS[tam]).replace(".", ",")} tela (${e.telas.toFixed(2)})`);
  for (const [modo, slug] of Object.entries(MODOS)) await conferirBanner(p, tam, modo, slug, celular);
  const ranq = e.cartoes.find((c) => c.modo === "ranqueada");
  const treino0 = e.cartoes.find((c) => c.modo === "treino");
  ok(ranq.resumo.length > 0, `${tam} resumo da Ranqueada na cara do cartão: "${ranq.resumo}"`);
  ok(/Nível 5/.test(treino0.resumo) && /Padrão/.test(treino0.resumo) && /Espelho/.test(treino0.resumo),
    `${tam} resumo do Treino na cara do cartão: "${treino0.resumo}"`);
  if (!celular) {
    const [a, r, t] = e.cartoes;
    ok(Math.abs(a.y - r.y) < 2 && Math.abs(r.y - t.y) < 2 && a.x < r.x && r.x < t.x,
      `${tam} cartões fechados dividem a primeira linha, na ordem Desafiar, Ranqueada, Treino`);
  }
  await p.screenshot({ path: `${out}/duelos-${w}x${h}-fechado.png`, fullPage: false });

  // Treino abre: formulário inteiro, Treinar e Arena lado a lado com 44 px, a diferença no "?".
  await p.evaluate(() => document.querySelector("#duelo-modo-treino").click());
  await p.waitForTimeout(700);
  e = await estado(p);
  const t1 = e.cartoes.find((c) => c.modo === "treino");
  ok(t1.aberto && !t1.oculto && e.cartoes.filter((c) => c.aberto).length === 1, `${tam} apertou, o Treino abriu (um só aberto)`);
  if (!celular) ok(t1.largura > w * 0.8, `${tam} o cartão aberto ocupa a largura (${t1.largura}px de ${w})`);
  if (w <= 412) {
    const grupos = await p.evaluate(() => [...document.querySelectorAll("#treino .chips-escolha")].map((grupo) => {
      const botoes = [...grupo.querySelectorAll("button")];
      const linhas = new Map();
      for (const botao of botoes) linhas.set(botao.offsetTop, (linhas.get(botao.offsetTop) || 0) + 1);
      return { linhas: [...linhas.values()].join("+"), cabe: botoes.every((b) => b.scrollWidth <= b.clientWidth + 1) };
    }));
    ok(grupos.map((g) => g.linhas).join("/") === "3/3/2+2+2" && grupos.every((g) => g.cabe),
      `${tam} opções da Arena em fileiras completas e sem corte: ${JSON.stringify(grupos)}`);
  }
  const m = await p.evaluate(() => {
    const caixa = (s) => { const el = document.querySelector(s); if (!el || !el.checkVisibility()) return null; const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
    const regra = document.querySelector("#treino .treino-regra");
    return { treinar: caixa("#treinar"), arena: caixa("#arena"),
      resumo: regra?.querySelector("summary")?.textContent.replace(/\s+/g, " ").trim() || "",
      dentro: !!regra && regra.contains(document.querySelector("#treino-diferenca")),
      texto: document.querySelector("#treino-diferenca")?.textContent || "",
      desc: ["#treinar", "#arena"].map((s) => document.querySelector(s)?.getAttribute("aria-describedby")) };
  });
  const lado = m.treinar && m.arena && Math.abs(m.treinar.y - m.arena.y) < 2 && m.arena.x >= m.treinar.x + m.treinar.w;
  ok(lado, `${tam} Treinar e Arena lado a lado no cartão aberto`);
  ok(m.treinar && m.arena && m.treinar.h >= 44 && m.arena.h >= 44, `${tam} Treinar e Arena com 44 px ou mais (${m.treinar?.h}/${m.arena?.h})`);
  ok(/^Nenhum dá XP/.test(m.resumo), `${tam} a diferença numa linha curta: "${m.resumo}"`);
  ok(m.dentro && /Treino/.test(m.texto) && /Arena/.test(m.texto) && m.desc.every((x) => x === "treino-diferenca"),
    `${tam} o texto inteiro da diferença fica no "?" e descreve os dois botões`);
  // O resumo do cartão acompanha a configuração: trocar o nível pelos chips muda a cara do cartão.
  await p.evaluate(() => [...document.querySelectorAll("#treino .chips-escolha button")].find((x) => x.dataset.valor === "11")?.click());
  await p.waitForTimeout(300);
  e = await estado(p);
  ok(/Nível 11/.test(e.cartoes.find((c) => c.modo === "treino").resumo), `${tam} resumo do Treino acompanha a troca de nível`);
  await p.screenshot({ path: `${out}/duelos-${w}x${h}-treino.png`, fullPage: false });

  // Sanfona: abrir a Ranqueada fecha o Treino; o formulário dela é o de sempre.
  await p.evaluate(() => document.querySelector("#duelo-modo-ranqueada").click());
  await p.waitForTimeout(700);
  e = await estado(p);
  ok(e.cartoes.filter((c) => c.aberto).length === 1 && e.cartoes.find((c) => c.modo === "ranqueada").aberto
    && e.cartoes.find((c) => c.modo === "treino").oculto, `${tam} sanfona: abrir a Ranqueada fechou o Treino`);
  const ranqVis = await p.evaluate(() => ["#ranqueada-resumo", "#ranqueada-entrar", "#ranqueada-painel"].every((s) => document.querySelector(s)?.checkVisibility()));
  ok(ranqVis && await personagemVisivel(p, "#ranqueada-personagem"), `${tam} formulário da Ranqueada inteiro no cartão aberto`);
  // Tocar no aberto fecha; o Desafiar abre com o formulário dele.
  await p.evaluate(() => document.querySelector("#duelo-modo-ranqueada").click());
  await p.waitForTimeout(700);
  e = await estado(p);
  ok(e.cartoes.every((c) => !c.aberto && c.oculto), `${tam} tocar no cartão aberto fecha`);
  await p.evaluate(() => document.querySelector("#duelo-modo-amistoso").click());
  await p.waitForTimeout(700);
  const desafioVis = await p.evaluate(() => ["#desafio-nome", "#desafio-form button[type=submit]", "#desafio-recentes-lista"].every((s) => document.querySelector(s)?.checkVisibility()));
  ok(desafioVis && await personagemVisivel(p, "#desafio-personagem"), `${tam} formulário do Desafiar inteiro no cartão aberto`);
  ok(e.sw <= w && (await estado(p)).sw <= w, `${tam} sem rolagem horizontal com cartão aberto`);
  await p.screenshot({ path: `${out}/duelos-${w}x${h}.png`, fullPage: true });
  // Cartão 275: o atalho dos Rankings abre a fila mesmo com outro modo aberto.
  for (const origem of ["Desafiar", "Ranqueada"]) {
    await p.evaluate(async () => {
      const { jogarRanqueada } = await import("/static/rankings.js");
      jogarRanqueada();
    });
    await p.waitForTimeout(700);
    ok(await p.evaluate(() => document.activeElement.id === "ranqueada-entrar"
      && document.activeElement.checkVisibility()), `${tam} atalho dos Rankings com ${origem} aberto mostra e foca a fila`);
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
