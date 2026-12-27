// Créditos no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - o menu da conta abre inteiro na tela, com "Créditos" uma vez e todos os itens de antes, tocáveis;
//   - tocar em "Créditos" fecha o menu e abre a folha com os blocos e os nomes de app/dados/creditos.json, na ordem;
//   - todo nome cabe na largura, dá para rolar até o último e nada vaza para o lado;
//   - fechar (× e Esc) devolve o foco ao avatar; o crédito SRD mora na folha e NÃO há dobra solta no rodapé (cartão 186);
//   - nenhum erro de JavaScript. Guarda as capturas na pasta pedida.
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-creditos.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/creditos";
fs.mkdirSync(out, { recursive: true });
const esperado = JSON.parse(fs.readFileSync(new URL("../../app/dados/creditos.json", import.meta.url), "utf-8")).blocos;
esperado.push({ titulo: "Regras e licença", nomes: [] });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const resposta = await fetch(BASE + "/api/cadastro", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ usuario: "cred" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true }) });
const { token } = await resposta.json();
ok(Boolean(token), "semente: conta");

const ITENS = ["Perfil", "Aparência", "Voz do narrador", "Fale com a gente", "Novidades", "Créditos", "Sair"];
const lerMenu = (p) => p.evaluate(() => [...document.querySelectorAll("#menu-conta .menu-conta-lista > :is(button, a)")]
  .filter((e) => e.checkVisibility()).map((e) => {
    const r = e.getBoundingClientRect();
    return { texto: e.textContent.trim(), alto: r.height >= 44, naTela: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight,
      toca: e.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)) };
  }));

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all([[360, 640], [412, 892], [1366, 768]].map(async ([w, h]) => {
  const tam = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  await p.waitForSelector("#lobby", { state: "visible" });
  await p.waitForTimeout(600);

  await p.click("#menu-conta > summary");
  const menu = await lerMenu(p);
  ok(menu.map((i) => i.texto).join() === ITENS.join(), `${tam} menu: ${menu.map((i) => i.texto).join(", ")}`);
  ok(menu.every((i) => i.alto && i.naTela && i.toca), `${tam} menu: todos os itens inteiros na tela e tocáveis`);
  await p.screenshot({ path: `${out}/menu-${tam}.png` });

  await p.click("#abrir-creditos");
  await p.waitForSelector("dialog.creditos[open]");
  await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/creditos-${tam}.png` });
  ok(await p.locator("dialog.creditos .creditos-srd-texto").count() === 1, `${tam} créditos: o bloco da licença SRD aparece uma vez, dentro da folha (cartão 186)`);
  const tela = await p.evaluate(() => {
    const d = document.querySelector("dialog.creditos"), r = d.getBoundingClientRect();
    return { titulo: d.querySelector("h2").textContent, menuFechado: !document.querySelector("#menu-conta").open,
      dentro: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight + 1,
      vaza: d.scrollWidth > d.clientWidth || document.documentElement.scrollWidth > innerWidth,
      estilo: getComputedStyle(d.querySelector(".creditos-pagina")).textAlign === "center",
      blocos: [...d.querySelectorAll(".creditos-bloco")].map((s) => ({ titulo: s.querySelector("h3").textContent, nomes: [...s.querySelectorAll("li")].map((l) => l.textContent) })) };
  });
  ok(tela.titulo === "Créditos" && tela.menuFechado, `${tam} créditos: a folha abre e o menu fecha`);
  ok(JSON.stringify(tela.blocos) === JSON.stringify(esperado), `${tam} créditos: ${tela.blocos.map((x) => `${x.titulo} (${x.nomes.length})`).join(" e ")}, nomes na ordem do arquivo e licença no fim`);
  ok(tela.dentro && !tela.vaza && tela.estilo, `${tam} créditos: a folha cabe na tela, com o estilo, sem vazar para o lado`);
  const ultimo = await p.evaluate(() => {
    const d = document.querySelector("dialog.creditos");
    d.scrollTo({ top: d.scrollHeight, behavior: "instant" });
    const l = [...document.querySelectorAll("dialog.creditos li")].pop(), r = l.getBoundingClientRect();
    return r.bottom <= innerHeight && l.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
  });
  ok(ultimo, `${tam} créditos: o último nome aparece inteiro`);
  await p.screenshot({ path: `${out}/creditos-${tam}-fim.png` });

  const noAvatar = () => p.evaluate(() => !document.querySelector("dialog.creditos[open]") && document.activeElement === document.querySelector("#menu-conta > summary"));
  await p.click("dialog.creditos .fechar-x");
  ok(await noAvatar(), `${tam} fechar pelo ×: o foco volta ao avatar`);
  await p.click("#menu-conta > summary");
  ok((await lerMenu(p)).length === ITENS.length, `${tam} menu: abre de novo, inteiro`);
  await p.click("#abrir-creditos");
  await p.waitForSelector("dialog.creditos[open]");
  ok(await p.locator("dialog.creditos li").count() === esperado.flatMap((x) => x.nomes).length, `${tam} créditos: abrir de novo não repete nomes`);
  await p.keyboard.press("Escape");
  ok(await noAvatar(), `${tam} fechar pelo Esc: o foco volta ao avatar`);
  ok(!(await p.evaluate(() => document.querySelector("body > footer, .credito-srd-dobra"))), `${tam} sem rodapé nem dobra da Licença SRD solta na tela (cartão 186)`);
  ok(!erros.length, `${tam} sem erro de JavaScript ${erros.join(" | ")}`);
  await ctx.close();
}));
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
