// Fase 4 (S): testes de tela do CI. Em 375×812 e 1280×800, nos temas claro e escuro, abre login, Heróis,
// Tela do Herói (Mochila), Aventuras, Duelos, Loja, Rankings (perfil público e Minha vitrine) e a mesa de uma saga começada, e falha se:
//   - a página der erro de JavaScript ou erro no console (fora os pedidos externos, que ficam bloqueados);
//   - algo vazar para o lado (rolagem horizontal);
//   - a tela esperada não aparecer.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-ci.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
// Plano de 14/12, Fase B: axe-core em cada tela (WCAG 2.1 A e AA). AXE aponta para axe.min.js (o CI instala fora do
// repositório). Violação séria ou crítica que não está em docs/acessibilidade.json falha; a lista só pode diminuir.
const AXE = process.env.AXE ? fs.readFileSync(process.env.AXE, "utf8") : "";
const BASE_A11Y = JSON.parse(fs.readFileSync(path.join(process.cwd(), "docs/acessibilidade.json"), "utf8"));
const achadosA11y = {};
const out = process.argv[2] || "/tmp/telas-ci";
fs.mkdirSync(out, { recursive: true });

// Espera pela condição, não pelo relógio (fase checadores-espera): prazo generoso que só pesa quando algo está errado;
// estourado, o roteiro segue e a asserção de sempre decide.
const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
const montado = () => document.querySelector("#lobby")?.hidden === false || document.querySelector("#auth-form")?.checkVisibility() === true;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

const usuario = "telasci" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
await api(`/api/sagas/${saga.id}/turnos`, { texto: "Olho em volta do cais." }, token);
ok(Boolean(token && ficha.id && saga.id), `semente: conta, herói e saga (${saga.id || "sem saga"})`);

// Aventuras › Em andamento: o "Continuar" da aventura começada abre o resumo, e o "Continuar" do resumo abre a mesa.
async function emAndamento(p) {
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await esperar(p, () => document.querySelector("#aventuras-vista-andamento")?.checkVisibility());
  await p.evaluate(() => document.querySelector("#aventuras-vista-andamento").click());
  await esperar(p, () => [...document.querySelectorAll("#aventuras-painel button")].some((e) => /Continuar/.test(e.textContent) && e.checkVisibility()));
  await p.evaluate(() => [...document.querySelectorAll("#aventuras-painel button")].find((e) => /Continuar/.test(e.textContent) && e.checkVisibility())?.click());
  await p.waitForSelector("#retomar-dialog[open] [data-retomar=continuar]", { timeout: PRAZO }).catch(() => {});
  await p.evaluate(() => document.querySelector("#retomar-dialog[open] [data-retomar=continuar]")?.click());
}

// Mapa na frente da missão (16/12, PR #275): no computador, o painel (Missão com o mapa, Mochila, Técnicas, Diário) fica
// na coluna ao lado e nunca cobre a narração nem a ação. Caixa que não aparece é falha, não passe livre.
const corta = (a, b) => a.x < b.x + b.w - 1 && b.x < a.x + a.w - 1 && a.y < b.y + b.h - 1 && b.y < a.y + a.h - 1;
async function semSobreposicao(p, tag, largura) {
  await p.setViewportSize({ width: largura, height: 900 });
  await p.waitForTimeout(400);
  for (const aba of ["missao", "inventario", "tecnicas", "diario"]) {
    await p.evaluate((a) => document.querySelector("#tab-" + a)?.click(), aba);
    await p.waitForTimeout(250);
    const r = await p.evaluate((a) => {
      const caixa = (sel) => { const e = document.querySelector(sel); if (!e || !e.checkVisibility()) return null;
        const c = e.getBoundingClientRect(); return c.width && c.height ? { x: c.x, y: c.y, w: c.width, h: c.height } : null; };
      return { aba: caixa("#painel-" + a), log: caixa("#jogo .coluna-log"), painel: caixa("#coluna-painel"), acao: caixa("#acao"),
        narracao: caixa("#jogo .log-moldura"), mapa: caixa("#missao-mapa .mp-quadro") || caixa("#missao-mapa") };
    }, aba);
    const livre = (a) => Boolean(a && r.acao && r.narracao && !corta(a, r.acao) && !corta(a, r.narracao));
    const lado = Boolean(r.log && r.painel && r.painel.x >= r.log.x + r.log.w - 1);
    ok(r.aba, `${tag} mesa (${aba}): a aba abre no painel`);
    ok(lado, `${tag} mesa (${aba}): o painel fica na coluna ao lado da cena` + (lado ? "" : " " + JSON.stringify(r)));
    ok(livre(r.painel), `${tag} mesa (${aba}): o painel não cobre a narração nem a ação`);
    if (aba === "missao") ok(livre(r.mapa), `${tag} mesa: o mapa não cobre a narração nem a ação`);
  }
  await p.evaluate(() => document.querySelector("#tab-missao")?.click());
  await p.waitForTimeout(250);
  await p.screenshot({ path: `${out}/mesa-paineis-${tag}.png` });
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[375, 812], [1280, 800]]) for (const tema of ["light", "dark"]) {
  const tag = `${w}-${tema}`;
  const abrir = async (tok) => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { if (t) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, tok || "");
    const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
    const erros = [];
    p.on("pageerror", (e) => erros.push(e.message));
    p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
    // Sem esperar o "load" (todas as artes); a prontidão é o jogo montado (lobby à mostra ou formulário de entrar).
    await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO }); await esperar(p, montado);
    return { ctx, p, erros };
  };
  const tela = async (p, erros, nome, seletor) => {
    if (seletor) await esperar(p, (sel) => [...document.querySelectorAll(sel)].some((e) => e.checkVisibility()), seletor);
    await p.waitForTimeout(600);
    const m = await p.evaluate((sel) => ({
      visivel: !sel || [...document.querySelectorAll(sel)].some((e) => e.checkVisibility()),
      largura: document.documentElement.scrollWidth, janela: innerWidth,
    }), seletor);
    ok(m.visivel, `${tag} ${nome}: ${seletor} aparece`);
    ok(m.largura <= m.janela + 1, `${tag} ${nome}: nada vaza para o lado (${m.largura} ≤ ${m.janela})`);
    ok(!erros.length, `${tag} ${nome}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
    erros.length = 0;
    await p.screenshot({ path: `${out}/${nome.replace(/\W+/g, "-")}-${tag}.png` });
    if (AXE) await acessibilidade(p, nome);
  };
  const acessibilidade = async (p, nome) => {
    await p.evaluate(AXE);
    const r = await p.evaluate(() => window.axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] }, resultTypes: ["violations"] }));
    const graves = r.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    const permitidas = new Set(BASE_A11Y[nome] || []);
    const novas = graves.filter((v) => !permitidas.has(v.id));
    (achadosA11y[nome] ||= new Set());
    graves.forEach((v) => achadosA11y[nome].add(v.id));
    ok(!novas.length, `${tag} ${nome}: acessibilidade (axe)` + (novas.length ? " — " + novas.map((v) =>
      `${v.id} (${v.impact}): ${v.nodes.slice(0, 2).map((n) => n.target.join(" ")).join(", ")}`).join("; ") : ""));
  };
  { const { ctx, p, erros } = await abrir(null); await tela(p, erros, "login", "#auth"); await ctx.close(); }
  const { ctx, p, erros } = await abrir(token);
  const aba = async (t) => { await p.evaluate((t) => document.querySelector("#tela-tab-" + t)?.click(), t); };
  await aba("herois"); await tela(p, erros, "herois", "#lobby");
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true));
  await p.evaluate(() => document.querySelector("#hub-tab-mochila")?.click());
  await tela(p, erros, "mochila", "#hub");
  // Plano de 14/12, Fase B: o módulo das técnicas não vem na primeira tela; o hub de técnicas o baixa ao abrir. Desde a
  // virada da Árvore (A1, PR6) o módulo é o arvore.js e o que ele desenha é a teia (nós), não a mão do deck.
  const baixado = () => performance.getEntriesByType("resource").some((r) => r.name.includes("/static/arvore.js"));
  ok(!(await p.evaluate(baixado)), `${tag} técnicas: o arvore.js não vem antes de abrir a aba`);
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas")?.click());
  await esperar(p, () => document.querySelector("#tecnicas-hub .arv-no[data-no]"));
  const teia = await p.evaluate(() => ({ visivel: Boolean(document.querySelector("#tecnicas-hub .arvore")?.checkVisibility()),
    nos: document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length, mao: Boolean(document.querySelector("#tecnicas-hub .tec-mao")) }));
  ok((await p.evaluate(baixado)) && teia.visivel && teia.nos > 0 && !teia.mao,
    `${tag} técnicas: o hub baixa o arvore.js e mostra a teia, sem a mão do deck (${teia.nos} nós)`);
  ok(!erros.length, `${tag} técnicas: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  erros.length = 0;
  await p.evaluate(() => document.querySelector("#hub-tab-mochila")?.click());
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(false));
  // Fase 4.1: a aba Saga saiu; sagas, missões e contratos moram em Aventuras (Para jogar, uma seção por tipo).
  await aba("aventuras"); await p.evaluate(() => document.querySelector("#aventuras-vista-jogar")?.click());
  await tela(p, erros, "aventuras", "#aventuras-ranks");
  await p.evaluate(() => document.querySelector("#aventuras-vista-andamento")?.click());
  await esperar(p, () => document.querySelector("#aventuras-lista .carta-carrossel")?.checkVisibility());
  ok(await p.evaluate(() => Boolean(document.querySelector("#aventuras-lista .carta-carrossel")?.checkVisibility())),
    `${tag} aventuras: Em andamento mostra a aventura começada`);
  await p.evaluate(() => document.querySelector("#aventuras-vista-jogar")?.click());
  await aba("duelos"); await tela(p, erros, "duelos", "#tela-duelos");
  // Aba Loja da barra (#394) e regra do Erick (23/12): na cidade a Loja é uma tela do lobby, com a barra
  // de navegação à vista e tocável. Pela aba, abre visível e marcada no lugar de Duelos; tocar em Duelos
  // na barra fecha a Loja e volta a Duelos sem passar pelo X; pelo saldo do topo ela reabre visível.
  await p.evaluate(() => document.querySelector("#tela-tab-loja")?.click());
  await tela(p, erros, "loja", "#loja-dialog");
  const pelaAba = await p.evaluate(() => {
    const nav = document.querySelector("#lobby .lobby-nav");
    const r = nav ? nav.getBoundingClientRect() : null;
    return {
      loja: Boolean(document.querySelector("#loja-dialog")?.checkVisibility()),
      marcada: document.querySelector("#tela-tab-loja")?.getAttribute("aria-selected") === "true",
      barra: Boolean(nav?.checkVisibility()) && r.height > 0 && r.top < innerHeight && r.bottom > 0,
      semModal: !document.querySelector("#loja-dialog:modal"),
    };
  });
  ok(pelaAba.loja && pelaAba.marcada && pelaAba.barra && pelaAba.semModal, `${tag} aba Loja: abre a Loja visível e marcada, com a barra de navegação à vista (${JSON.stringify(pelaAba)})`);
  await aba("duelos"); await p.waitForTimeout(200);
  const depois = await p.evaluate(() => ({
    duelos: document.querySelector("#tela-tab-duelos")?.getAttribute("aria-selected") === "true" && !document.querySelector("#tela-duelos")?.hidden,
    fechada: !document.querySelector("#loja-dialog")?.open,
  }));
  await p.evaluate(() => document.querySelector("#abrir-loja")?.click());
  await esperar(p, () => document.querySelector("#loja-dialog")?.open);
  depois.reaberta = await p.evaluate(() => Boolean(document.querySelector("#loja-dialog")?.checkVisibility()));
  ok(depois.duelos && depois.fechada && depois.reaberta, `${tag} aba Loja: Duelos na barra fecha a Loja e volta a Duelos; a Loja reabre visível (${JSON.stringify(depois)})`);
  // Painel de Rankings (Fase 1): a aba, o perfil público (folha) e Minha vitrine.
  await aba("rankings"); await p.waitForTimeout(900); await tela(p, erros, "rankings", "#tela-rankings .rk-abas");
  await p.evaluate(() => document.querySelector("#rk-aba-nivel")?.click());
  await esperar(p, () => document.querySelector(".rk-podio-voce .rk-podio-botao, .rk-linha-voce .rk-linha-botao")?.checkVisibility());
  await p.evaluate(() => document.querySelector(".rk-podio-voce .rk-podio-botao, .rk-linha-voce .rk-linha-botao")?.click());
  await tela(p, erros, "perfil-publico", "dialog.rk-perfil[open]");
  await esperar(p, () => document.querySelector(".rk-vitrine-abrir")?.checkVisibility());
  await p.evaluate(() => document.querySelector(".rk-vitrine-abrir")?.click());
  await tela(p, erros, "minha-vitrine", "dialog.rk-vitrine[open] .rk-vitrine-previa");
  await ctx.close();
  const m = await abrir(token);
  // Redesenho de Heróis (19/12): o "Continuar" saiu do topo de Heróis; a aventura continua por Aventuras › Em andamento.
  await emAndamento(m.p);
  await esperar(m.p, () => document.querySelector("#jogo")?.checkVisibility());
  await m.p.waitForTimeout(1200);  // a mesa assenta (narração, mapa) antes da leitura, como antes
  await tela(m.p, m.erros, "mesa", "#jogo");
  if (w >= 1280) for (const largura of [1280, 1440]) await semSobreposicao(m.p, `${largura}-${tema}`, largura);
  await m.ctx.close();
}
// Bug 3 do playtest de 15/12: em 1920×959 o painel da missão ocupava a largura toda e o mapa cobria a narração e os
// botões. Na mesa da saga, nenhum botão à vista pode estar coberto por outro elemento.
{
  const ctx = await b.newContext({ viewport: { width: 1920, height: 959 }, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO }); await esperar(p, montado);
  await emAndamento(p);
  await esperar(p, () => document.querySelector("#jogo .coluna-log")?.checkVisibility() && document.querySelector("#jogo .coluna-painel")?.checkVisibility());
  await p.waitForTimeout(1800);  // a mesa assenta antes da leitura, como antes
  await p.evaluate(() => document.querySelector("#dicas-primeiro-turno-ok")?.click()); await p.waitForTimeout(300);
  const cobertos = await p.evaluate(() => [...document.querySelectorAll("#jogo button")].filter((e) => {
    const r = e.getBoundingClientRect();
    if (!e.checkVisibility() || !r.width || r.bottom < 0 || r.top > innerHeight) return false;
    const topo = document.elementFromPoint(r.x + r.width / 2, Math.min(r.y + r.height / 2, innerHeight - 1));
    return topo && topo !== e && !e.contains(topo);
  }).map((e) => e.id || e.textContent.trim().slice(0, 30)));
  ok(!cobertos.length, "1920 mesa: nenhum botão coberto pelo painel ou pelo mapa" + (cobertos.length ? " (" + cobertos.join(", ") + ")" : ""));
  const lado = await p.evaluate(() => {
    const log = document.querySelector("#jogo .coluna-log").getBoundingClientRect();
    const painel = document.querySelector("#jogo .coluna-painel").getBoundingClientRect();
    return painel.left >= log.right - 1 && log.height > 200;
  });
  ok(lado, "1920 mesa: o painel fica ao lado da narração, não por cima");
  await p.screenshot({ path: path.join(out, "mesa-1920.png") });
  await ctx.close();
}
await b.close();
if (AXE) {
  fs.writeFileSync(path.join(out, "acessibilidade.json"), JSON.stringify(Object.fromEntries(
    Object.entries(achadosA11y).map(([k, v]) => [k, [...v].sort()])), null, 1) + "\n");
  const sobrando = Object.entries(BASE_A11Y).flatMap(([nome, ids]) => ids.filter((id) => !achadosA11y[nome]?.has(id)).map((id) => `${nome}: ${id}`));
  // Só aviso (um achado pode depender do conteúdo sorteado da tela): quando some, tire da lista para travar o ganho.
  if (sobrando.length) console.log("AVISO acessibilidade: já não aparece, tire de docs/acessibilidade.json: " + sobrando.join(", "));
}
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
