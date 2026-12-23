// Fundo sólido da janela de detalhes e da Loja (lapidação de 22/12, conferência de produção das 02:27):
// a janela de detalhes de Aventuras apareceu semitransparente em produção — os cartões da lista apareciam
// por trás do texto. A causa: a janela não declarava o próprio fundo; pegava emprestado da regra
// compartilhada dialog.perfil (gravura.css), e quando ela não pinta (folha velha/divergente no cache,
// como no #388) o fundo some por completo. Este checador confere, em 360×640, 412×892 e 1366×768,
// nos temas claro e escuro:
//   - o fundo computado da janela de detalhes e da Loja é sólido (alfa 1);
//   - continua sólido com a regra compartilhada neutralizada (a simulação que reproduz o defeito);
//   - o painel do sininho abre ancorado logo abaixo da barra do topo e fecha ao clicar fora
//     (cobrir as abas enquanto aberto é o comportamento normal de painel suspenso — só registra);
//   - nenhum erro de JavaScript.
// Servidor local, modo falso e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-dialogo-fundo.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/dialogo-fundo";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const t = await r.text(); try { return JSON.parse(t); } catch { return {}; }
}
const alfa = (cor) => { const m = /rgba?\(([^)]+)\)/.exec(cor || ""); if (!m) return 0;
  const partes = m[1].split(",").map((x) => parseFloat(x)); return partes.length === 4 ? partes[3] : 1; };

const usuario = "dialogofundo" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Íris", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "lê sem véu",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
ok(Boolean(token && ficha.id), "semente: conta e herói");

const browser = await chromium.launch();
const TAMANHOS = [ { nome: "360x640", width: 360, height: 640 }, { nome: "412x892", width: 412, height: 892 }, { nome: "1366x768", width: 1366, height: 768 } ];
for (const tema of ["light", "dark"]) {
  for (const tam of TAMANHOS) {
    const rotulo = tema + " " + tam.nome;
    const ctx = await browser.newContext({ viewport: { width: tam.width, height: tam.height }, colorScheme: tema });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const page = await ctx.newPage();
    const erros = [];
    page.on("pageerror", (e) => erros.push(e.message));
    await page.goto(BASE + "/", { waitUntil: "networkidle" });
    await page.waitForFunction(() => { const l = document.querySelector("#lobby"); return l && !l.hidden; }, null, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(600);
    // Aventuras → um rank → detalhes do primeiro cartão.
    await page.evaluate(() => { const b = [...document.querySelectorAll("button, a")].find((x) => x.textContent.trim() === "Aventuras"); if (b) b.click(); });
    await page.waitForTimeout(1100);
    await page.evaluate(() => { const b = [...document.querySelectorAll("button")].find((x) => /^A$|Rank A/.test(x.textContent.trim())); if (b) b.click(); });
    await page.waitForTimeout(1100);
    await page.evaluate(() => { document.querySelector("#tela-aventuras li[data-conteudo] .carta-detalhes")?.click(); });
    await page.waitForTimeout(900);
    const fundoJanela = await page.evaluate(() => { const d = document.querySelector("#aventura-janela");
      return d && d.open ? getComputedStyle(d).backgroundColor : null; });
    ok(fundoJanela !== null && alfa(fundoJanela) === 1, rotulo + ": janela de detalhes com fundo sólido (" + fundoJanela + ")");
    await page.screenshot({ path: path.join(out, "janela-" + tema + "-" + tam.nome + ".png") });
    await page.keyboard.press("Escape"); await page.waitForTimeout(300);
    // Loja em condições normais.
    await page.evaluate(() => { document.querySelector("#abrir-loja")?.click(); });
    await page.waitForTimeout(900);
    const lojaNormal = await page.evaluate(() => { const d = document.querySelector("#loja-dialog");
      return d && d.open ? getComputedStyle(d).backgroundColor : null; });
    ok(lojaNormal !== null && alfa(lojaNormal) === 1, rotulo + ": Loja com fundo sólido (" + lojaNormal + ")");
    await page.keyboard.press("Escape"); await page.waitForTimeout(300);
    // A simulação do defeito: a regra compartilhada deixa de pintar; a janela tem que seguir sólida.
    await page.evaluate(() => { document.querySelector("#tela-aventuras li[data-conteudo] .carta-detalhes")?.click(); });
    await page.waitForTimeout(900);
    await page.addStyleTag({ content: "dialog.perfil { background: transparent; }" });
    await page.waitForTimeout(250);
    const fundoSobFalha = await page.evaluate(() => { const d = document.querySelector("#aventura-janela");
      return d && d.open ? getComputedStyle(d).backgroundColor : null; });
    ok(fundoSobFalha !== null && alfa(fundoSobFalha) === 1, rotulo + ": janela segue sólida sem a regra compartilhada (" + fundoSobFalha + ")");
    if (tam.width > 1000) await page.screenshot({ path: path.join(out, "janela-sob-falha-" + tema + ".png") });
    await page.keyboard.press("Escape"); await page.waitForTimeout(300);
    // Loja: o mesmo fundo próprio, nas mesmas condições.
    await page.evaluate(() => { document.querySelector("#abrir-loja")?.click(); });
    await page.waitForTimeout(900);
    const loja = await page.evaluate(() => { const d = document.querySelector("#loja-dialog");
      return d && d.open ? getComputedStyle(d).backgroundColor : null; });
    ok(loja !== null && alfa(loja) === 1, rotulo + ": Loja com fundo sólido, mesmo sem a regra compartilhada (" + loja + ")");
    if (tam.width > 1000) await page.screenshot({ path: path.join(out, "loja-" + tema + ".png") });
    await page.keyboard.press("Escape"); await page.waitForTimeout(300);
    await page.evaluate(() => { document.querySelectorAll("style").forEach((s) => { if (s.textContent.includes("dialog.perfil { background: transparent")) s.remove(); }); });
    // Sininho: painel suspenso pendurado na barra do topo (topo fixo de 3,25rem = 52px, dentro da tela)
    // e fecha ao clicar fora. Cobrir a linha de abas enquanto aberto é o comportamento normal desse
    // painel — a conferência de 22/12 registrou a sobreposição; a âncora é a do desenho, sem correção.
    const sino = await page.evaluate(() => {
      window.scrollTo(0, 0);
      document.querySelector("#avisos-sino")?.click();
      const painel = document.querySelector(".avisos-painel");
      const r = painel.getBoundingClientRect();
      return { visivel: getComputedStyle(painel).display !== "none" && r.height > 0, topo: Math.round(r.top),
        esquerda: Math.round(r.left), direita: Math.round(r.right), larguraTela: window.innerWidth };
    });
    await page.waitForTimeout(300);
    ok(sino.visivel && sino.topo >= 40 && sino.topo <= 72 && sino.esquerda >= 0 && sino.direita <= sino.larguraTela,
      rotulo + ": painel do sino pendurado no topo e dentro da tela (topo " + sino.topo + ", " + sino.esquerda + "–" + sino.direita + " de " + sino.larguraTela + ")");
    await page.screenshot({ path: path.join(out, "sino-" + tema + "-" + tam.nome + ".png") });
    await page.mouse.click(Math.round(tam.width / 2), tam.height - 30);
    await page.waitForTimeout(400);
    const fechou = await page.evaluate(() => { const d = document.querySelector(".avisos-painel")?.closest("details"); return d ? !d.open : true; });
    ok(fechou, rotulo + ": painel do sino fecha ao clicar fora");
    ok(erros.length === 0, rotulo + ": sem erro de JavaScript" + (erros.length ? " (" + erros[0] + ")" : ""));
    await ctx.close();
  }
}
await browser.close();
console.log(falhas === 0 ? "TUDO CERTO" : falhas + " FALHA(S)");
process.exit(falhas === 0 ? 0 : 1);
