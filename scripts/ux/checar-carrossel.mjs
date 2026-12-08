// Carrossel da aba Saga num Chrome de verdade, em 360×640, 412×892 e 1280×800: a página não rola para o
// lado, o cartão do centro aparece inteiro, setas, bolinhas, teclado, arraste com o mouse e rolagem com o
// dedo trocam de cartão (com encaixe), alvos de toque ≥ 44 px. Tira uma captura de cada tamanho.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-carrossel.mjs [pasta-de-capturas] [360x640,412x892,1280x800]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-carrossel";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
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
const falha = (tam, texto) => { falhas++; console.log("FALHA " + tam + ": " + texto); };
for (const [w, h] of tamanhos) {
  const tam = w + "x" + h;
  const celular = w < 700;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/");
  await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#tela-tab-saga").click());
  await p.waitForSelector("#saga-lista .carrossel-item[data-atual]", { timeout: 8000 });
  await p.waitForTimeout(500);
  const atual = () => p.evaluate(() => [...document.querySelectorAll("#saga-lista .carrossel-item")].findIndex((f) => f.hasAttribute("data-atual")));
  const medir = () => p.evaluate(() => {
    const doc = document.documentElement;
    const faixa = document.querySelector("#saga-lista .carrossel-item[data-atual]");
    const trilho = document.querySelector("#saga-lista .carrossel-trilho");
    const r = faixa.getBoundingClientRect();
    const t = trilho.getBoundingClientRect();
    const pequenos = [...document.querySelectorAll("#saga-lista .carrossel-seta:not(:disabled), #saga-lista .carrossel-bolinha, #saga-lista .carrossel-item[data-atual] button")]
      .map((el) => [el.className, el.getBoundingClientRect()]).filter(([, b]) => b.width && (b.width < 44 || b.height < 44)).map(([c, b]) => c + " " + Math.round(b.width) + "×" + Math.round(b.height));
    return {
      larguraPagina: doc.scrollWidth, larguraTela: innerWidth,
      cartaoDentro: r.left >= t.left - 1 && r.right <= t.right + 1,
      centro: Math.abs((r.left + r.right) / 2 - (t.left + t.right) / 2),
      pequenos,
      total: document.querySelectorAll("#saga-lista .carrossel-item").length,
    };
  });
  let m = await medir();
  console.log(tam, JSON.stringify(m));
  if (m.larguraPagina > m.larguraTela) falha(tam, "a página rola para o lado (" + m.larguraPagina + " > " + m.larguraTela + ")");
  if (!m.cartaoDentro) falha(tam, "o cartão do centro sai do trilho");
  if (m.centro > 4) falha(tam, "cartão inicial fora do centro (" + Math.round(m.centro) + " px)");
  if (m.pequenos.length) falha(tam, "alvos de toque < 44 px: " + m.pequenos.join(", "));
  await p.screenshot({ path: `${out}/saga-${tam}.png` });
  const inicio = await atual();
  // Setas
  await p.click("#saga-lista .carrossel-proxima");
  await p.waitForTimeout(700);
  if ((await atual()) !== inicio + 1) falha(tam, "seta › não trocou de cartão");
  m = await medir();
  if (m.centro > 4) falha(tam, "depois da seta, o cartão não encaixou no centro (" + Math.round(m.centro) + " px)");
  await p.click("#saga-lista .carrossel-anterior");
  await p.waitForTimeout(700);
  if ((await atual()) !== inicio) falha(tam, "seta ‹ não voltou");
  // Bolinhas
  await p.click(`#saga-lista .carrossel-bolinha >> nth=${m.total - 1}`);
  await p.waitForTimeout(800);
  if ((await atual()) !== m.total - 1) falha(tam, "bolinha não levou ao último cartão");
  // Teclado
  await p.focus("#saga-lista .carrossel");
  await p.keyboard.press("Home");
  await p.waitForTimeout(700);
  if ((await atual()) !== 0) falha(tam, "Home não foi ao primeiro");
  await p.keyboard.press("ArrowRight");
  await p.waitForTimeout(700);
  if ((await atual()) !== 1) falha(tam, "→ não avançou");
  await p.keyboard.press("ArrowLeft");
  await p.waitForTimeout(700);
  // Rolagem do trilho (o que o dedo faz): encaixa no próximo cartão e o carrossel acompanha
  await p.evaluate(() => { const t = document.querySelector("#saga-lista .carrossel-trilho"); t.scrollBy({ left: t.clientWidth * 0.6, behavior: "auto" }); });
  await p.waitForTimeout(900);
  if ((await atual()) !== 1) falha(tam, "rolar o trilho não trocou de cartão");
  m = await medir();
  if (m.centro > 4) falha(tam, "rolagem não encaixou (" + Math.round(m.centro) + " px)");
  if (!celular) {
    // Arraste com o mouse, começando na capa do cartão do centro
    const capa = await p.locator("#saga-lista .carrossel-item[data-atual] .carta-capa").boundingBox();
    const y = capa.y + capa.height / 2;
    await p.mouse.move(capa.x + capa.width * 0.8, y);
    await p.mouse.down();
    for (let i = 1; i <= 10; i++) await p.mouse.move(capa.x + capa.width * 0.8 - i * 20, y);
    await p.mouse.up();
    await p.waitForTimeout(900);
    if ((await atual()) !== 2) falha(tam, "arrastar com o mouse não trocou de cartão (atual " + (await atual()) + ")");
    m = await medir();
    if (m.centro > 4) falha(tam, "arraste não encaixou (" + Math.round(m.centro) + " px)");
  }
  // Detalhes abrem embaixo, sem rolagem lateral
  await p.click("#saga-lista .carrossel-item[data-atual] .carta-detalhes");
  await p.waitForTimeout(800);
  const det = await p.evaluate(() => ({ aberto: !document.querySelector("#saga-detalhe").hidden, atos: document.querySelectorAll("#saga-detalhe .saga-ato").length, largura: document.documentElement.scrollWidth }));
  if (!det.aberto || !det.atos) falha(tam, "Detalhes não abriu os atos");
  if (det.largura > w) falha(tam, "com os detalhes abertos a página rola para o lado");
  await p.screenshot({ path: `${out}/saga-detalhes-${tam}.png`, fullPage: true });
  if (erros.length) falha(tam, "erros no console: " + erros.join(" | "));
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
