// Carrosséis das abas Saga, Missão (hub) e Campanha num Chrome de verdade, em 360×640, 412×892 e 1280×800:
// a página não rola para o lado, o cartão do centro aparece inteiro e encaixado, setas, bolinhas, teclado,
// arraste com o mouse e rolagem com o dedo trocam de cartão, alvos de toque ≥ 44 px e "Detalhes" abre
// embaixo. Tira uma captura de cada tamanho e alvo.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-carrossel.mjs [pasta-de-capturas] [360x640,412x892,1280x800] [saga,missao,grupo]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-carrossel";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
const ALVOS = {
  saga: { host: "#saga-lista", detalhe: "#saga-detalhe", abrir: ["#tela-tab-saga"] },
  missao: { host: "#prep-catalogo", detalhe: "#missao-detalhe", abrir: ["#tela-tab-herois", "#hub-tab-missao"] },
  grupo: { host: "#grupo-catalogo", detalhe: "#grupo-detalhe", abrir: ["#tela-tab-grupo"] },
};
const alvos = (process.argv[4] || "saga,missao,grupo").split(",");
const BASE = "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
const usuario = "car" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };
for (const [w, h] of tamanhos) {
  const celular = w < 700;
  for (const nome of alvos) {
    const A = ALVOS[nome];
    const onde = nome + " " + w + "x" + h;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage();
    const erros = [];
    p.on("pageerror", (e) => erros.push(String(e)));
    await p.goto(BASE + "/");
    await p.waitForTimeout(1500);
    // UX5-05: no celular o hub mora na Tela do Herói (abre ela antes de tocar nas abas).
    await p.evaluate((sels) => { window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true); sels.forEach((s) => document.querySelector(s).click()); }, A.abrir);
    await p.waitForSelector(A.host + " .carrossel-item[data-atual]", { timeout: 8000 });
    await p.locator(A.host + " .carrossel").scrollIntoViewIfNeeded();
    await p.waitForTimeout(600);
    const atual = () => p.evaluate((host) => [...document.querySelectorAll(host + " .carrossel-item")].findIndex((f) => f.hasAttribute("data-atual")), A.host);
    const medir = () => p.evaluate((host) => {
      const doc = document.documentElement;
      const faixa = document.querySelector(host + " .carrossel-item[data-atual]");
      const trilho = document.querySelector(host + " .carrossel-trilho");
      const r = faixa.getBoundingClientRect();
      const t = trilho.getBoundingClientRect();
      const pequenos = [...document.querySelectorAll(`${host} .carrossel-seta:not(:disabled), ${host} .carrossel-bolinha, ${host} .carrossel-item[data-atual] button`)]
        .map((el) => [el.className, el.getBoundingClientRect()]).filter(([, q]) => q.width && (q.width < 44 || q.height < 44))
        .map(([c, q]) => c + " " + Math.round(q.width) + "×" + Math.round(q.height));
      return {
        larguraPagina: doc.scrollWidth, larguraTela: innerWidth,
        cartaoDentro: r.left >= t.left - 1 && r.right <= t.right + 1,
        centro: Math.abs((r.left + r.right) / 2 - (t.left + t.right) / 2),
        pequenos, total: document.querySelectorAll(host + " .carrossel-item").length,
        ordem: [...document.querySelectorAll(host + " .carta-carrossel")].map((c) => ((c.querySelector(".carta-rank") || {}).textContent || "-") + ":" + c.dataset.status),
      };
    }, A.host);
    let m = await medir();
    console.log(onde, JSON.stringify(m));
    // UX5-05: no computador (≥ 64rem) o carrossel vira grade, sem setas nem cartão no centro; clicar escolhe.
    const grade = await p.evaluate((host) => document.querySelector(host + " .carrossel").hasAttribute("data-grade"), A.host);
    if (grade) {
      if (m.larguraPagina > m.larguraTela) falha(onde, "a página rola para o lado (" + m.larguraPagina + " > " + m.larguraTela + ")");
      const g = await p.evaluate((host) => { const t = [...document.querySelectorAll(host + " .carrossel-item")].slice(0, 6).map((f) => Math.round(f.getBoundingClientRect().top));
        const larg = document.querySelector(host + " .carrossel-trilho").getBoundingClientRect().width;
        return { cabem: Math.min(3, Math.floor(larg / 320)), porLinha: t.filter((y) => y === t[0]).length, setas: [...document.querySelectorAll(host + " .carrossel-seta")].some((s) => s.checkVisibility()) }; }, A.host);
      // Cartão de no mínimo 19rem: num painel estreito (Missão ao lado da lista) cabem 2; no resto, 3 ou mais.
      if (m.total >= 3 && g.porLinha < Math.max(2, g.cabem)) falha(onde, "grade com " + g.porLinha + " cartões por linha (cabem " + g.cabem + ")");
      if (g.setas) falha(onde, "setas visíveis na grade");
      if (m.total >= 2) {
        await p.evaluate((host) => document.querySelectorAll(host + " .carrossel-item")[1].click(), A.host);
        await p.waitForTimeout(500);
        if ((await atual()) !== 1) falha(onde, "clicar no cartão da grade não o escolheu");
      }
    }
    if (!grade) {
    if (m.larguraPagina > m.larguraTela) falha(onde, "a página rola para o lado (" + m.larguraPagina + " > " + m.larguraTela + ")");
    if (!m.cartaoDentro) falha(onde, "o cartão do centro sai do trilho");
    if (m.centro > 4) falha(onde, "cartão inicial fora do centro (" + Math.round(m.centro) + " px)");
    if (m.pequenos.length) falha(onde, "alvos de toque < 44 px: " + m.pequenos.join(", "));
    await p.screenshot({ path: `${out}/${nome}-${w}x${h}.png` });
    if (m.total >= 2) {
      // Com mais de 5 cartões (UX5-04) as bolinhas dão lugar ao contador "1/N": aí o teclado faz o papel delas.
      const muitos = await p.evaluate((host) => document.querySelector(host + " .carrossel").hasAttribute("data-muitos"), A.host);
      if (muitos) { await p.focus(A.host + " .carrossel"); await p.keyboard.press("Home"); }
      else await p.click(A.host + " .carrossel-bolinha >> nth=0");
      await p.waitForTimeout(700);
      await p.click(A.host + " .carrossel-proxima");
      await p.waitForTimeout(700);
      if ((await atual()) !== 1) falha(onde, "seta › não trocou de cartão");
      m = await medir();
      if (m.centro > 4) falha(onde, "depois da seta, o cartão não encaixou no centro (" + Math.round(m.centro) + " px)");
      await p.click(A.host + " .carrossel-anterior");
      await p.waitForTimeout(700);
      if ((await atual()) !== 0) falha(onde, "seta ‹ não voltou");
      if (muitos) {
        await p.focus(A.host + " .carrossel"); await p.keyboard.press("End");
        const cont = await p.evaluate((host) => { const c = document.querySelector(host + " .carrossel-contador"); return c.checkVisibility() ? c.textContent : ""; }, A.host);
        await p.waitForTimeout(800);
        if ((await atual()) !== m.total - 1) falha(onde, "End não levou ao último cartão");
        if (cont !== m.total + "/" + m.total) falha(onde, "contador não mostra " + m.total + "/" + m.total + " (" + cont + ")");
      } else {
        await p.click(`${A.host} .carrossel-bolinha >> nth=${m.total - 1}`);
        await p.waitForTimeout(800);
        if ((await atual()) !== m.total - 1) falha(onde, "bolinha não levou ao último cartão");
      }
      await p.focus(A.host + " .carrossel");
      await p.keyboard.press("Home");
      await p.waitForTimeout(700);
      if ((await atual()) !== 0) falha(onde, "Home não foi ao primeiro");
      await p.keyboard.press("ArrowRight");
      await p.waitForTimeout(700);
      if ((await atual()) !== 1) falha(onde, "→ não avançou");
      await p.keyboard.press("ArrowLeft");
      await p.waitForTimeout(700);
      // Rolagem do trilho (o que o dedo faz): encaixa no próximo cartão e o carrossel acompanha.
      await p.evaluate((host) => { const t = document.querySelector(host + " .carrossel-trilho"); t.scrollBy({ left: t.clientWidth * 0.6, behavior: "auto" }); }, A.host);
      await p.waitForTimeout(900);
      if ((await atual()) !== 1) falha(onde, "rolar o trilho não trocou de cartão");
      m = await medir();
      if (m.centro > 4) falha(onde, "rolagem não encaixou (" + Math.round(m.centro) + " px)");
      if (!celular && m.total >= 3) {
        const capa = await p.locator(A.host + " .carrossel-item[data-atual] .carta-capa").boundingBox();
        const y = capa.y + capa.height / 2;
        await p.mouse.move(capa.x + capa.width * 0.8, y);
        await p.mouse.down();
        for (let i = 1; i <= 10; i++) await p.mouse.move(capa.x + capa.width * 0.8 - i * 20, y);
        await p.mouse.up();
        await p.waitForTimeout(900);
        if ((await atual()) !== 2) falha(onde, "arrastar com o mouse não trocou de cartão (atual " + (await atual()) + ")");
        m = await medir();
        if (m.centro > 4) falha(onde, "arraste não encaixou (" + Math.round(m.centro) + " px)");
      }
    }
    }
    // Detalhes abrem embaixo, sem rolagem lateral
    await p.click(A.host + " .carrossel-item[data-atual] .carta-detalhes");
    await p.waitForTimeout(800);
    const det = await p.evaluate((sel) => ({ aberto: !document.querySelector(sel).hidden, linhas: document.querySelectorAll(sel + " .saga-ato").length,
      largura: document.documentElement.scrollWidth }), A.detalhe);
    if (!det.aberto || !det.linhas) falha(onde, "Detalhes não abriu os atos/etapas");
    if (det.largura > w) falha(onde, "com os detalhes abertos a página rola para o lado");
    await p.screenshot({ path: `${out}/${nome}-detalhes-${w}x${h}.png`, fullPage: true });
    if (erros.length) falha(onde, "erros no console: " + erros.join(" | "));
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
