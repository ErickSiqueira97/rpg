// Excluir conta e dados pública (/excluir-conta). Em 360×640, 412×892 e 1366×768 confere:
//   - a página abre sem login, com o nome do app e do desenvolvedor e as 3 seções na ordem;
//   - as etapas trazem o e-mail e o nome de usuário; nada vaza para o lado;
//   - a dobra "Licença SRD" está no fim da página e abre;
//   - nenhum erro de JavaScript. Guarda as capturas na pasta pedida.
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-excluir-conta.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/excluir-conta";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const SECOES = ["Como pedir a exclusão", "O que é excluído", "O que pode ser mantido"];

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all([[360, 640], [412, 892], [1366, 768]].map(async ([w, h]) => {
  const tam = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::/.test(m.text())) erros.push(m.text()); });
  const resposta = await p.goto(BASE + "/excluir-conta");
  ok(resposta.status() === 200, `${tam} /excluir-conta responde 200 sem login`);
  await p.waitForSelector(".privacidade-corpo", { state: "visible" });
  await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/excluir-conta-${tam}.png` });

  const tela = await p.evaluate(() => ({
    titulo: document.querySelector("h1").textContent,
    intro: document.querySelector(".privacidade-intro").textContent,
    secoes: [...document.querySelectorAll(".privacidade-secao h2")].map((e) => e.textContent),
    etapas: [...document.querySelectorAll(".privacidade-secao ol li")].map((e) => e.textContent),
    vaza: document.documentElement.scrollWidth > innerWidth,
  }));
  ok(tela.titulo === "Excluir conta e dados", `${tam} título: ${tela.titulo}`);
  ok(tela.intro.includes("RPG Multiverso: Mestre de IA") && tela.intro.includes("Erick Siqueira"), `${tam} intro com o nome do app e do desenvolvedor`);
  ok(JSON.stringify(tela.secoes) === JSON.stringify(SECOES), `${tam} seções na ordem: ${tela.secoes.join(" · ")}`);
  ok(tela.etapas.length === 3 && tela.etapas[0].includes("ericklimaa97@gmail.com") && tela.etapas[1].includes("nome de usuário"), `${tam} etapas com e-mail e nome de usuário`);
  ok(!tela.vaza, `${tam} nada vazando para o lado`);

  const fim = await p.evaluate(() => {
    const d = document.querySelector("footer .credito-srd-dobra");
    d.scrollIntoView({ block: "end" });
    const r = d.getBoundingClientRect();
    return r.bottom <= innerHeight + 1 && r.top >= 0;
  });
  ok(fim, `${tam} o fim da página (Licença SRD) aparece inteiro ao rolar`);
  await p.click("footer .credito-srd-dobra > summary");
  ok(await p.locator("footer .credito-srd").isVisible(), `${tam} a dobra da Licença SRD abre`);
  await p.screenshot({ path: `${out}/excluir-conta-${tam}-fim.png` });
  ok(!erros.length, `${tam} sem erro de JavaScript ${erros.join(" | ")}`);
  await ctx.close();
}));
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
