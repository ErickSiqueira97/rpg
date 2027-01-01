// A Loja mantém o menu de navegação (regra do Erick, 23/12: "Tem que ter o menu de navegação no celular").
// Item 6 do testador Samuel: desde o #394 a Loja abria modal em tela cheia e a barra de baixo sumia, ficando só o X.
// Abre a Loja de verdade em 360×640, 412×892 e 1366×768 e confere:
//   1. pela aba Loja da barra, a Loja abre como tela do lobby (sem modal), com a aba Loja marcada;
//   2. em TODAS as abas da Loja (Visuais incluída) a barra de navegação está à vista, dentro da tela e tocável:
//      o ponto do meio de cada aba da barra cai na própria aba (nada por cima), e a Loja não passa por baixo dela
//      sem espaço para rolar (no celular, a página reserva a altura da barra);
//   3. sem redundância: o X da Loja não aparece com a barra presente; com um detalhe de item aberto (a folha
//      que sobe no celular) a barra segue tocável, e Esc fecha só o detalhe;
//   4. plano (regra 10): o diálogo em modo tela não tem moldura, sombra nem fundo próprio;
//   5. mesma régua das outras telas: as bordas esquerda/direita da Loja coincidem com as da tela de Heróis;
//   6. tocar noutra aba da barra a partir da Loja leva direto à tela tocada (Duelos e Rankings) e fecha a Loja;
//   7. dentro da missão nada muda: a Loja abre modal (com o X), e a barra do lobby fica fora.
// Uso: NODE_PATH=/tmp/pw/node_modules BASE=http://127.0.0.1:8765 node scripts/ux/checar-loja-nav.mjs /tmp/telas-loja-nav
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-loja-nav";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

const ABAS = [["visuais", "loja-tab-mesa"], ["equipamentos", "loja-tab-equipamentos"], ["alquimia", "loja-tab-pocoes"],
  ["pergaminhos", "loja-tab-pergaminhos"], ["aventura", "loja-tab-aventura"], ["servicos", "loja-tab-servicos"], ["diamantes", "loja-tab-diamantes"]];

// Roda na página: a barra está à vista e cada aba dela recebe o toque no ponto do meio?
function medirBarra() {
  const nav = document.querySelector("#lobby .lobby-nav");
  const d = document.querySelector("#loja-dialog");
  const abas = nav ? [...nav.querySelectorAll('[role="tab"]')] : [];
  const r = nav ? nav.getBoundingClientRect() : { top: 0, bottom: 0, height: 0 };
  const tocaveis = abas.map((a) => {
    const b = a.getBoundingClientRect();
    const x = b.left + b.width / 2, y = b.top + b.height / 2;
    const dentro = b.width > 0 && b.height >= 40 && x >= 0 && x <= innerWidth && y >= 0 && y <= innerHeight;
    const alvo = dentro ? document.elementFromPoint(x, y) : null;
    return { id: a.id, ok: dentro && Boolean(alvo) && a.contains(alvo), alvo: alvo ? alvo.tagName.toLowerCase() + (alvo.id ? "#" + alvo.id : "") : null };
  });
  const s = getComputedStyle(d);
  const x = d.querySelector("#fechar-loja");
  // Rolando até o fim, o último elemento da Loja fica acima da barra fixa do celular (nada preso embaixo dela).
  const fixa = nav && getComputedStyle(nav).position === "fixed";
  return {
    visivel: Boolean(nav && nav.checkVisibility()) && r.height > 0 && r.top >= -1 && r.bottom <= innerHeight + 1,
    fixa, tocaveis, n: abas.length,
    modal: d.matches(":modal"), modo: d.dataset.modo || "",
    marcada: document.querySelector("#tela-tab-loja")?.getAttribute("aria-selected") === "true",
    xVisivel: Boolean(x && x.checkVisibility()),
    moldura: { borda: s.borderTopStyle !== "none" && parseFloat(s.borderTopWidth) > 0, sombra: s.boxShadow !== "none", fundo: s.backgroundImage !== "none" || s.backgroundColor !== "rgba(0, 0, 0, 0)" },
    loja: (() => { const b = d.getBoundingClientRect(); return { left: Math.round(b.left), right: Math.round(b.right) }; })(),
    vw: innerWidth, docW: document.documentElement.scrollWidth,
  };
}

const usuario = "lojanav" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
if (!token || !ficha.id) { console.error("semente falhou", ficha); process.exit(2); }
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const movel = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("lobbyTela", "herois"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  const termo = p.locator("dialog.termo[open] button", { hasText: "Li e aceito" });
  if (await termo.count()) { await termo.click(); await p.waitForTimeout(500); }
  await p.waitForSelector("#tela-herois:not([hidden])");
  await p.waitForSelector("#herois-amigos-vazio");
  ok(await p.isVisible("#tela-tab-amigos") && !(await p.isVisible("#herois-amigos-vazio button")),
    `${tag} Heróis: a aba Amigos continua disponível sem botão repetido no estado vazio`);
  const reguaHerois = await p.evaluate(() => { const r = document.querySelector("#tela-herois").getBoundingClientRect(); return { left: Math.round(r.left), right: Math.round(r.right) }; });

  // 1–5: pela aba Loja, todas as abas da Loja.
  await p.click("#tela-tab-loja");
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(1200);
  ok(!(await p.isVisible("#credito-srd-loja summary")) && !(await p.isVisible("body > footer .credito-srd-dobra summary")),
    `${tag} Loja integrada: nenhum crédito SRD solto na vitrine nem no rodapé (cartão 186)`);
  for (const [nome, id] of ABAS) {
    await p.click("#" + id);
    await p.waitForTimeout(600);
    const m = await p.evaluate(medirBarra);
    await p.screenshot({ path: `${out}/loja-${nome}-${tag}.png` });
    const presas = m.tocaveis.filter((t) => !t.ok);
    ok(!m.modal && m.modo === "tela" && m.marcada, `${tag} ${nome}: Loja como tela do lobby, sem modal, aba Loja marcada (modal=${m.modal}, modo=${m.modo}, marcada=${m.marcada})`);
    ok(m.visivel && m.n === 7 && presas.length === 0, `${tag} ${nome}: barra de navegação à vista e as ${m.n} abas tocáveis` + (presas.length ? " → cobertas: " + presas.map((t) => `${t.id} (${t.alvo})`).join(", ") : ""));
    ok(!m.xVisivel, `${tag} ${nome}: sem o X (a barra já leva para fora)`);
    ok(!m.moldura.borda && !m.moldura.sombra && !m.moldura.fundo, `${tag} ${nome}: plano, sem moldura/sombra/fundo próprio (${JSON.stringify(m.moldura)})`);
    ok(Math.abs(m.loja.left - reguaHerois.left) <= 1 && Math.abs(m.loja.right - reguaHerois.right) <= 1,
      `${tag} ${nome}: mesma régua de Heróis (${m.loja.left}..${m.loja.right} × ${reguaHerois.left}..${reguaHerois.right})`);
    ok(m.docW <= m.vw, `${tag} ${nome}: sem transbordo lateral (${m.docW} ≤ ${m.vw})`);
    if (movel) ok(m.fixa, `${tag} ${nome}: barra fixa embaixo, como nas outras telas`);
  }
  // Detalhe de item aberto (no celular, a folha que sobe): a barra segue tocável; Esc fecha só o detalhe.
  await p.click("#loja-tab-equipamentos"); await p.waitForTimeout(600);
  await p.locator("#loja-runas .loja-celula").first().click(); await p.waitForTimeout(600);
  const comDetalhe = await p.evaluate(medirBarra);
  const aberto = await p.evaluate(() => document.querySelector("#loja-runas").dataset.selecionado === "true");
  await p.screenshot({ path: `${out}/loja-detalhe-${tag}.png` });
  const cobertas = comDetalhe.tocaveis.filter((t) => !t.ok);
  ok(aberto && comDetalhe.visivel && cobertas.length === 0, `${tag} detalhe aberto: a barra segue à vista e tocável` + (cobertas.length ? " → cobertas: " + cobertas.map((t) => `${t.id} (${t.alvo})`).join(", ") : ""));
  await p.keyboard.press("Escape"); await p.waitForTimeout(400);
  const posEsc = await p.evaluate(() => ({ detalhe: document.querySelector("#loja-runas").dataset.selecionado, loja: document.querySelector("#loja-dialog").open }));
  ok(posEsc.detalhe === "false" && posEsc.loja, `${tag} detalhe: Esc fecha só o detalhe e a Loja fica (${JSON.stringify(posEsc)})`);
  // No celular, rolando até o fim, o pé da Loja não fica preso atrás da barra fixa.
  if (movel) {
    await p.click("#loja-tab-mesa"); await p.waitForTimeout(500);
    await p.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await p.waitForTimeout(300);
    const pe = await p.evaluate(() => {
      const nav = document.querySelector("#lobby .lobby-nav").getBoundingClientRect();
      const fim = document.querySelector("#loja-dialog").getBoundingClientRect();
      return { fim: Math.round(fim.bottom), nav: Math.round(nav.top) };
    });
    await p.screenshot({ path: `${out}/loja-fim-${tag}.png` });
    ok(pe.fim <= pe.nav + 1, `${tag}: rolando até o fim, o pé da Loja fica acima da barra (${pe.fim} ≤ ${pe.nav})`);
    await p.evaluate(() => window.scrollTo(0, 0));
  }

  await p.keyboard.press("Escape");
  await p.waitForSelector("#loja-dialog", { state: "hidden", timeout: 3000 });
  ok(await p.evaluate(() => document.activeElement.id === "tela-tab-herois" && !document.querySelector("#tela-herois").hidden),
    `${tag} 436: segundo Escape fecha a Loja e devolve o foco a Heróis`);

  // 6: da Loja direto para outra área pela barra, sem passar pelo X.
  for (const destino of ["duelos", "rankings"]) {
    if (!(await p.evaluate(() => document.querySelector("#loja-dialog").open))) {
      await p.click("#tela-tab-loja"); await p.waitForSelector("#loja-dialog[open]"); await p.waitForTimeout(500);
    }
    await p.click("#tela-tab-" + destino);
    await p.waitForTimeout(500);
    const r = await p.evaluate((d) => ({
      fechada: !document.querySelector("#loja-dialog").open,
      tela: !document.querySelector("#tela-" + d).hidden && document.querySelector("#tela-" + d).checkVisibility(),
      marcada: document.querySelector("#tela-tab-" + d).getAttribute("aria-selected") === "true",
      loja: document.querySelector("#tela-tab-loja").getAttribute("aria-selected") === "true",
    }), destino);
    await p.screenshot({ path: `${out}/da-loja-para-${destino}-${tag}.png` });
    ok(!(await p.isVisible("body > footer .credito-srd-dobra summary")), `${tag} ${destino}: ao sair da Loja, nenhum crédito SRD solto aparece (cartão 186)`);
    ok(r.fechada && r.tela && r.marcada && !r.loja, `${tag}: da Loja, tocar em ${destino} na barra vai direto para ${destino} (${JSON.stringify(r)})`);
  }

  // 7: na missão a Loja segue modal e a barra do lobby fica fora.
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForSelector("#jogo:not([hidden])");
  await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#abrir-loja")?.click());
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(800);
  const missao = await p.evaluate(() => {
    const d = document.querySelector("#loja-dialog");
    return { modal: d.matches(":modal"), modo: d.dataset.modo || "", x: Boolean(document.querySelector("#fechar-loja")?.checkVisibility()),
      barra: Boolean(document.querySelector("#lobby .lobby-nav")?.checkVisibility()), visivel: d.checkVisibility() };
  });
  await p.screenshot({ path: `${out}/loja-na-missao-${tag}.png` });
  ok(missao.modal && missao.visivel && !missao.modo && missao.x && !missao.barra, `${tag} missão: a Loja abre modal com o X e a barra do lobby fica fora (${JSON.stringify(missao)})`);
  await p.click("#fechar-loja");
  await p.waitForTimeout(300);
  ok(await p.evaluate(() => !document.querySelector("#loja-dialog").open), `${tag} missão: o X fecha a Loja`);

  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
