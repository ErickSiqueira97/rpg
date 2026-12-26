// Cartão 180: a fileira de filtros do Bestiário num Chrome de verdade, em 360×640, 412×892 e 1366×768.
// As vistas (Seção/Mundo/Rank/Tipo) e o filtro "Sombras" saem no mesmo segmentado, com o mesmo topo, a mesma
// altura e nada cortado ou rolando para o lado. Ligado, o "Sombras" tem o fundo da vista selecionada e a grade
// fica só com as sombras. O /api/bestiario é o real; o script só marca `sombra` nas duas primeiras criaturas.
// Não roda no pytest (a estrutura está em tests/js/bestiario-filtros.test.mjs).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-bestiario-filtros.mjs [pasta-de-capturas]      (BASE=http://127.0.0.1:<porta> muda a porta)
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import fs from "node:fs";

const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux-bestiario-filtros"; fs.mkdirSync(out, { recursive: true });
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json();
}
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const telas = [["360x640", 360, 640], ["412x892", 412, 892], ["1366x768", 1366, 768]];

function medir(p) {
  return p.evaluate(() => {
    const linha = document.querySelector("#perfil-bestiario .bestiario-filtros");
    const seg = linha.querySelector(".bestiario-vistas");
    const caixa = seg.getBoundingClientRect();
    const botoes = [...linha.querySelectorAll("button")].map((x) => {
      const r = x.getBoundingClientRect();
      return { texto: x.textContent, pai: x.parentElement === seg, topo: Math.round(r.top), altura: Math.round(r.height),
        inteiro: r.left >= caixa.left - 0.5 && r.right <= caixa.right + 0.5, fundo: getComputedStyle(x).backgroundColor,
        ligado: x.getAttribute("aria-pressed") === "true" };
    });
    const dialogo = document.querySelector("#perfil-dialog");
    return { botoes, segRola: seg.scrollWidth > seg.clientWidth + 1, dialogoRola: dialogo.scrollWidth > dialogo.clientWidth + 1,
      cartas: [...document.querySelectorAll("#perfil-bestiario .bestiario-grupo:not([hidden]) .bestiario-grade > li")].length };
  });
}

function conferir(nome, estado, m) {
  const rotulos = m.botoes.map((x) => x.texto);
  ok(JSON.stringify(rotulos) === JSON.stringify(["Seção", "Mundo", "Rank", "Tipo", "Sombras"]), `${nome} ${estado}: os 5 botões, nessa ordem (${rotulos.join(", ")})`);
  ok(m.botoes.every((x) => x.pai), `${nome} ${estado}: todos no mesmo segmentado`);
  ok(new Set(m.botoes.map((x) => x.topo)).size === 1, `${nome} ${estado}: um topo só (${[...new Set(m.botoes.map((x) => x.topo))].join(", ")})`);
  ok(new Set(m.botoes.map((x) => x.altura)).size === 1, `${nome} ${estado}: uma altura só (${[...new Set(m.botoes.map((x) => x.altura))].join(", ")})`);
  ok(m.botoes.every((x) => x.inteiro) && !m.segRola, `${nome} ${estado}: nada cortado nem rolando na fileira`);
  ok(!m.dialogoRola, `${nome} ${estado}: o perfil não rola para o lado`);
}

for (const [nome, width, height] of telas) {
  const celular = width < 800;
  const { token } = await api("/api/cadastro", { usuario: "uxbf" + String(Date.now()).slice(-7), senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const ctx = await b.newContext({ viewport: { width, height }, isMobile: celular, hasTouch: celular, deviceScaleFactor: celular ? 2 : 1 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.route(/\/api\/bestiario$/, async (r) => {
    const resp = await r.fetch(); const j = await resp.json();
    let n = 0; j.grupos.forEach((g) => g.itens.forEach((c) => { if (n < 2) { c.sombra = true; n++; } }));
    await r.fulfill({ response: resp, json: j });
  });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.removeItem("sagaId"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(20000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  await p.evaluate(() => document.querySelector("#abrir-perfil").click()); await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#perfil-tab-bestiario").click());
  await p.waitForSelector("#perfil-bestiario .bestiario-filtros button"); await p.waitForTimeout(600);
  const fileira = p.locator("#perfil-bestiario .bestiario-filtros");
  await fileira.scrollIntoViewIfNeeded();
  const desligado = await medir(p);
  conferir(nome, "desligado", desligado);
  await p.screenshot({ path: `${out}/${nome}-desligado.png` });
  await fileira.screenshot({ path: `${out}/${nome}-desligado-fileira.png` });
  await p.locator("#perfil-bestiario .bestiario-so-sombras").click(); await p.waitForTimeout(400);
  const ligado = await medir(p);
  conferir(nome, "ligado", ligado);
  const s = ligado.botoes.find((x) => x.texto === "Sombras"); const sel = ligado.botoes.find((x) => x.texto === "Seção");
  ok(s && s.ligado && sel && s.fundo === sel.fundo, `${nome}: Sombras ligado com o fundo da vista selecionada (${s && s.fundo})`);
  ok(ligado.cartas === 2 && desligado.cartas > 2, `${nome}: o filtro deixa só as 2 sombras (${desligado.cartas} → ${ligado.cartas})`);
  await p.screenshot({ path: `${out}/${nome}-ligado.png` });
  await fileira.screenshot({ path: `${out}/${nome}-ligado-fileira.png` });
  ok(erros.length === 0, `${nome}: sem erro de página${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} conferência(s) falharam. Capturas em ${out}` : `Tudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
