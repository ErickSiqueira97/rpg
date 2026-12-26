// Loja → Visuais enxuta (cartão 74, QA do Erick na chamada de 22/12 23:42–23:46; docs/fases/fase-mesa-tabuleiro-qa.md).
// Em 360×640, 412×892 e 1366×768, abre a Loja na aba Visuais, passa por TODOS os tipos de visual e confere:
//   1. a "Regras: SRD 5.2.1 · CC BY 4.0 · créditos" segue no pé da janela, mas a linha abraça o texto (não vai de lado a
//      lado: no máximo 75% da janela) e o toque no meio dela chega nela;
//   2. o nome de cada visual mora DENTRO da prévia, no topo e centrado; o cartão termina onde a prévia termina (sem a
//      fileira de título embaixo); o preço também fica dentro da prévia;
//   3. e 5. a prévia tem a mesma proporção em todos os cartões (4:5 no celular, quadrada no computador) e a moldura da
//      carta ocupa pelo menos 55% da altura do cartão (antes, um retrato de 78 px num cartão de 200 px);
//   4. os tipos de visual numa régua só: até 2 fileiras no celular e 1 no computador, cada tipo com 44 px de toque,
//      inteiro à vista, sem caixa em volta da régua (Regra 10: borda só no elemento folha) e nenhum coberto;
//   e, sempre: nada vaza para o lado, todo cartão à vista recebe o toque no meio dele, sem erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=50 PORT=8765 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-loja-visuais.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/loja-visuais";
fs.mkdirSync(out, { recursive: true });
const PRAZO = 45000;
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const usuario = "lojav" + Date.now().toString(36).slice(-6);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
ok(Boolean(token), "semente: conta com herói");

const medirRegua = () => {
  const regua = document.querySelector("#mesa-filtros");
  const cs = getComputedStyle(regua);
  const filtros = [...regua.querySelectorAll(":scope > .loja-filtro")];
  const caixa = document.querySelector("#loja-dialog").getBoundingClientRect();
  const fileiras = new Set(filtros.map((b) => Math.round(b.getBoundingClientRect().top))).size;
  const ruins = filtros.filter((b) => {
    const r = b.getBoundingClientRect();
    const alvo = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    return r.height < 43.5 || r.left < caixa.left || r.right > caixa.right + 0.5 || b.scrollWidth > b.clientWidth + 1 || !(alvo && b.contains(alvo));
  }).map((b) => b.textContent);
  const semCaixa = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(cs["border" + l + "Width"]) === 0) && cs.backgroundColor === "rgba(0, 0, 0, 0)";
  return { n: filtros.length, fileiras, ruins, semCaixa, altura: Math.round(regua.getBoundingClientRect().height) };
};

const medirGrade = () => {
  const dlg = document.querySelector("#loja-dialog");
  const cartoes = [...document.querySelectorAll("#mesa-encaixes > .loja-cartao:not(.loja-conjunto)")];
  const ruins = [];
  const proporcoes = new Set();
  let moldura = 1;
  for (const c of cartoes) {
    const nome = c.querySelector(".loja-cartao-nome").textContent;
    const mini = c.querySelector(".loja-miniatura").getBoundingClientRect();
    const r = c.getBoundingClientRect();
    const n = c.querySelector(".loja-cartao-nome").getBoundingClientRect();
    const selo = c.querySelector(".loja-cartao-selo").getBoundingClientRect();
    proporcoes.add((mini.width / mini.height).toFixed(2));
    const dentro = (e) => e.left >= mini.left - 0.5 && e.right <= mini.right + 0.5 && e.top >= mini.top - 0.5 && e.bottom <= mini.bottom + 0.5;
    if (!dentro(n)) ruins.push(nome + ": nome fora da prévia");
    if (n.top - mini.top > 14) ruins.push(nome + ": nome não está no topo");
    if (Math.abs((n.left + n.right) / 2 - (mini.left + mini.right) / 2) > 2) ruins.push(nome + ": nome fora do centro");
    if (!dentro(selo)) ruins.push(nome + ": preço fora da prévia");
    if (r.bottom - mini.bottom > 2) ruins.push(nome + ": fileira embaixo da prévia (" + Math.round(r.bottom - mini.bottom) + " px)");
    const retrato = c.querySelector(".cosmetico-previa > svg");
    if (retrato && document.querySelector('#mesa-filtros > [aria-pressed="true"]').textContent === "Moldura da carta") {
      moldura = Math.min(moldura, retrato.getBoundingClientRect().height / r.height);
    }
    // Toque: o cartão inteiramente à vista recebe o toque no meio da prévia.
    const vista = dlg.getBoundingClientRect();
    if (r.top >= vista.top && r.bottom <= vista.bottom) {
      const alvo = document.elementFromPoint((mini.left + mini.right) / 2, (mini.top + mini.bottom) / 2);
      if (!(alvo && c.querySelector(".loja-cartao-abrir").contains(alvo))) ruins.push(nome + ": toque não chega no cartão");
    }
  }
  return { n: cartoes.length, ruins, proporcoes: [...proporcoes], moldura: Number(moldura.toFixed(2)),
    vaza: document.documentElement.scrollWidth > innerWidth + 1 || dlg.scrollWidth > dlg.clientWidth + 1 };
};

const medirLicenca = () => {
  const dlg = document.querySelector("#loja-dialog").getBoundingClientRect();
  const link = document.querySelector("#credito-srd-loja > summary");
  if (!link && !document.querySelector("#credito-srd-loja, #credito-srd")) return null;
  const r = link.getBoundingClientRect();
  const alvo = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
  return { largura: Math.round(r.width), janela: Math.round(dlg.width), cabe: link.scrollWidth <= link.clientWidth + 1,
    pe: Math.round(dlg.bottom - r.bottom), toca: Boolean(alvo && link.contains(alvo)) };
};

const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tam = `${w}x${h}`;
  const celular = w < 768;
  const ctx = await navegador.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await esperar(p, () => document.querySelector("#abrir-loja")?.checkVisibility());
  await p.evaluate(() => document.querySelector("#abrir-loja").click());
  const abriu = await esperar(p, () => document.querySelectorAll("#mesa-filtros > .loja-filtro").length > 0 && document.querySelector("#mesa-encaixes .loja-cartao"));
  ok(abriu, `${tam} Loja → Visuais abre com os tipos e a grade`);
  if (!abriu) { await ctx.close(); continue; }

  const regua = await p.evaluate(medirRegua);
  ok(regua.n >= 8 && regua.fileiras <= (celular ? 2 : 1) && regua.semCaixa && !regua.ruins.length,
    `${tam} item 4: ${regua.n} tipos numa régua de ${regua.fileiras} fileira(s) (${regua.altura} px), sem caixa em volta, todos inteiros, com 44 px e tocáveis${regua.ruins.length ? " — ruins: " + regua.ruins.join(", ") : ""}`);

  const lic = await p.evaluate(medirLicenca);
  if (lic) ok(lic.largura <= lic.janela * 0.75 && lic.cabe && lic.pe >= 0 && lic.pe <= 16 && lic.toca,
    `${tam} item 1: licença no pé da janela abraçando o texto (${lic.largura} de ${lic.janela} px, ${lic.pe} px do pé, toque ${lic.toca ? "chega" : "NÃO chega"})`);

  const tipos = await p.evaluate(() => [...document.querySelectorAll("#mesa-filtros > .loja-filtro")].map((b) => b.textContent));
  for (let i = 0; i < tipos.length; i++) {
    await p.evaluate((i) => document.querySelectorAll("#mesa-filtros > .loja-filtro")[i].click(), i);
    await esperar(p, (i) => document.querySelectorAll("#mesa-filtros > .loja-filtro")[i].getAttribute("aria-pressed") === "true", i);
    if (tipos[i] === "Conjuntos") continue; // os conjuntos são cartões de texto, sem prévia
    const g = await p.evaluate(medirGrade);
    const proporcao = celular ? "0.80" : "1.00";
    ok(g.n > 0 && !g.ruins.length && g.proporcoes.length === 1 && g.proporcoes[0] === proporcao && !g.vaza,
      `${tam} itens 2 e 3 · ${tipos[i]}: ${g.n} cartões com o nome no topo da prévia, sem fileira embaixo, prévia ${g.proporcoes.join("/")} (esperado ${proporcao}), nada vaza${g.ruins.length ? " — " + g.ruins.slice(0, 4).join("; ") : ""}`);
    if (tipos[i] === "Moldura da carta") {
      ok(g.moldura >= 0.55, `${tam} item 5: a moldura da carta ocupa ${Math.round(g.moldura * 100)}% da altura do cartão (mínimo 55%)`);
      await p.screenshot({ path: `${out}/moldura-${tam}.png` });
    }
    if (i === 0) await p.screenshot({ path: `${out}/tabuleiro-${tam}.png` });
  }
  ok(!erros.length, `${tam} sem erro de JavaScript${erros.length ? ": " + erros.join(" | ") : ""}`);
  await ctx.close();
}
await navegador.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
