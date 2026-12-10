// UX5-05 (auditoria de UX de 09/12/2026): layout do desktop e espaços. Em 360×740, 390×844, 1440×900 e 1920×1080:
//   - HUD: uma barra de ~56 px com avatar, herói ativo (nível e XP), Diamantes, Runas, turnos do dia e o sino; sem
//     "RPG Multiverso", sem a linha "Plano teste · …" e sem o botão "Loja" escrito. No celular, o conteúdo da aba
//     começa até y=120;
//   - computador (≥1024 px): o lobby passa de 80rem (até ~1600 px) e Saga e Campanha mostram 3–4 cartões por linha;
//     abaixo disso, o carrossel;
//   - Herói: no celular, tocar no herói abre a tela dele com Mochila/Técnicas/Missão no topo, presas ao rolar e fora
//     da barra de baixo; no computador, heróis e hub lado a lado, com "Próximo passo" na coluna dos heróis (menos
//     quando ele é a Prova, que a faixa da Guilda do herói já mostra);
//   - Mochila sem limite: os itens e só 1 caixa vazia;
//   - sugestões da cena: nenhuma com meia largura sobrando no celular; 3 numa linha no computador;
//   - login: 2 colunas no computador; no celular, Discord e Grupo VIP não cobrem o formulário;
//   - âncoras: scroll-margin-bottom ≥ altura da barra de baixo no celular;
//   - vazio morto: nenhuma faixa vazia > 25% da altura da tela no meio ou no fim de uma tela com conteúdo
//     (Heróis, Saga, Aventuras, Duelos, Campanha, Amigos, login).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-ux5-layout.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-layout";
const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]];
const FAIXA_MAX = 0.25;
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(nome, heroi) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e3);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}
const A = await conta("ux5d", "Taro");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);

// ------------------------------------------------------------------ medidas (rodam na página)
// Maior faixa vertical vazia entre o topo e o fim do conteúdo (ou o fim da tela, se a página for mais curta).
function faixaVazia() {
  scrollTo(0, 0);
  const visivel = (el) => { const cs = getComputedStyle(el); return cs.visibility !== "hidden" && cs.display !== "none" && el.checkVisibility({ opacityProperty: true }); };
  const folhas = [...document.body.querySelectorAll("img, svg, canvas, button, input, select, textarea, a, h1, h2, h3, h4, p, li, label, summary, dt, dd, span, strong, small, figure")]
    .filter((el) => el.closest("dialog:not([open])") == null && visivel(el))
    .map((el) => el.getBoundingClientRect()).filter((r) => r.width > 2 && r.height > 2)
    .map((r) => [r.top + scrollY, r.bottom + scrollY]).sort((a, b) => a[0] - b[0]);
  const doc = Math.max(document.documentElement.scrollHeight, innerHeight);
  let fim = 0, maior = 0, onde = 0;
  for (const [t, b] of folhas) {
    if (t - fim > maior) { maior = t - fim; onde = fim; }
    fim = Math.max(fim, b);
  }
  const ateOFim = Math.min(doc, innerHeight) - fim;
  if (ateOFim > maior) { maior = ateOFim; onde = fim; }
  return { faixa: maior / innerHeight, onde: Math.round(onde) };
}
function colunasDe(sel) {
  const el = document.querySelector(sel);
  if (!el) return 0;
  const filhos = [...el.children].filter((c) => c.checkVisibility() && c.getBoundingClientRect().width > 0);
  if (!filhos.length) return 0;
  const topo = Math.round(filhos[0].getBoundingClientRect().top);
  return filhos.filter((c) => Math.abs(Math.round(c.getBoundingClientRect().top) - topo) <= 2).length;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 1024;
  const novo = async (token) => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { if (t) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token || "");
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(2000);
    return { ctx, p };
  };

  // ---------------------------------------------------------------- login
  {
    const { ctx, p } = await novo(null);
    const lg = await p.evaluate(() => {
      const v = document.querySelector("#auth .auth-vitrine").getBoundingClientRect();
      const a = document.querySelector("#auth .auth-acesso").getBoundingClientRect();
      const f = document.querySelector("#auth-form").getBoundingClientRect();
      const cobre = [...document.querySelectorAll("#auth .auth-grupo-flutuante")].some((g) => {
        const r = g.getBoundingClientRect(); return r.right > f.left && r.left < f.right && r.bottom > f.top && r.top < f.bottom;
      });
      return { lado: a.left >= v.right - 1 && a.top < v.bottom && v.top < a.bottom, cobre };
    });
    ok(celular ? !lg.lado : lg.lado, `${tam} login: ${celular ? "uma coluna" : "2 colunas (arte à esquerda, formulário à direita)"}`);
    ok(!lg.cobre, `${tam} login: Discord e Grupo VIP não cobrem o formulário`);
    const fl = await p.evaluate(faixaVazia);
    ok(fl.faixa <= FAIXA_MAX, `${tam} login: maior faixa vazia ${(fl.faixa * 100).toFixed(0)}% da tela (em y=${fl.onde})`);
    await p.screenshot({ path: `${out}/login-${tam}.png` });
    await ctx.close();
  }

  const { ctx, p } = await novo(A.token);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }
  const aba = async (id) => { await p.evaluate((i) => { document.querySelector("#tela-tab-" + i).click(); scrollTo(0, 0); }, id); await p.waitForTimeout(900); };

  // ---------------------------------------------------------------- HUD
  await aba("saga");
  const hud = await p.evaluate(() => {
    const barra = document.querySelector("body > .barra-superior").getBoundingClientRect();
    const vis = (s) => { const e = document.querySelector(s); return !!e && e.checkVisibility() && e.getBoundingClientRect().width > 0; };
    const textoVisivel = (re) => [...document.querySelectorAll("body *")].some((e) => e.children.length === 0 && re.test(e.textContent) && e.checkVisibility()
      && e.getBoundingClientRect().width > 2 && !e.closest(".visually-hidden, dialog:not([open]), details:not([open]) > :not(summary)"));
    const tela = document.querySelector("#lobby .lobby-tela:not([hidden])");
    const primeiro = [...tela.children].find((c) => c.checkVisibility() && c.getBoundingClientRect().height > 0);
    return { altura: barra.height, heroi: vis("#hud-heroi"), moedas: vis("#abrir-loja .hud-chip[data-moeda='diamantes']"), turnos: vis("#hud-turnos"), sino: vis("#avisos-sino"),
      avatar: vis("#avatar-conta"), titulo: textoVisivel(/^RPG Multiverso$/), plano: textoVisivel(/^Plano .*turnos hoje/), loja: textoVisivel(/^Loja$/),
      conteudo: primeiro ? primeiro.getBoundingClientRect().top : 9999 };
  });
  ok(hud.altura >= 44 && hud.altura <= 60, `${tam} HUD numa barra de ${Math.round(hud.altura)} px`);
  ok(hud.heroi && hud.moedas && hud.turnos && hud.sino && hud.avatar, `${tam} HUD com avatar, herói, Diamantes, turnos e sino`);
  ok(!hud.titulo && !hud.plano && !hud.loja, `${tam} sem "RPG Multiverso", sem a linha do plano e sem o "Loja" escrito`);
  if (celular) ok(hud.conteudo <= 120, `${tam} o conteúdo da aba começa em y=${Math.round(hud.conteudo)} (≤ 120)`);
  await p.screenshot({ path: `${out}/hud-${tam}.png`, clip: { x: 0, y: 0, width: w, height: Math.min(h, 200) } });

  // ---------------------------------------------------------------- grade no computador
  const grade = await p.evaluate(() => {
    const raiz = document.querySelector("#tela-saga .carrossel");
    return { grade: !!raiz && raiz.hasAttribute("data-grade"), lobby: document.querySelector("#lobby").getBoundingClientRect().width };
  });
  const colSaga = await p.evaluate(colunasDe, "#tela-saga .carrossel-trilho");
  if (celular) ok(!grade.grade, `${tam} Saga em carrossel (abaixo de 1024 px)`);
  else {
    ok(grade.grade && colSaga >= 3, `${tam} Saga em grade com ${colSaga} cartões por linha`);
    ok(grade.lobby > 1280 + 1 || grade.lobby >= w - 80, `${tam} o lobby passa de 80rem (${Math.round(grade.lobby)} px)`);
  }
  for (const t of ["saga", "aventuras", "duelos", "grupo", "amigos"]) {
    await aba(t);
    if (t === "grupo" && !celular) {
      const colCamp = await p.evaluate(colunasDe, "#tela-grupo .carrossel-trilho");
      ok(colCamp >= 3, `${tam} Campanha em grade com ${colCamp} cartões por linha`);
    }
    const fl = await p.evaluate(faixaVazia);
    ok(fl.faixa <= FAIXA_MAX, `${tam} ${t}: maior faixa vazia ${(fl.faixa * 100).toFixed(0)}% da tela (em y=${fl.onde})`);
    await p.screenshot({ path: `${out}/${t}-${tam}.png`, fullPage: true });
  }

  // ---------------------------------------------------------------- Herói
  await aba("herois");
  const flH = await p.evaluate(faixaVazia);
  ok(flH.faixa <= FAIXA_MAX, `${tam} herois: maior faixa vazia ${(flH.faixa * 100).toFixed(0)}% da tela (em y=${flH.onde})`);
  // Reteste do ajuste de 10/12: quando o próximo passo é a Prova, a faixa da Guilda do herói (ao lado) já diz o
  // mesmo, e o cartão sai; com rank, ele aparece na coluna dos heróis.
  const passo = await p.evaluate(() => ({ vis: document.querySelector("#proximo-passo").checkVisibility(),
    prova: document.querySelector("#proximo-passo").dataset.prova === "true", faixa: document.querySelector("#guilda-faixa").checkVisibility() }));
  // No celular a lista de heróis é uma tela só dela: lá o próximo passo continua.
  ok(passo.prova && !celular ? !passo.vis && passo.faixa : passo.vis,
    `${tam} "Próximo passo" na coluna dos heróis${passo.prova && !celular ? " (é a Prova: sai, e a faixa da Guilda do herói fica)" : ""}`);
  await p.screenshot({ path: `${out}/herois-${tam}.png`, fullPage: true });
  if (celular) {
    await p.evaluate(() => document.querySelector("#personagens .card-personagem").click()); await p.waitForTimeout(700);
    const tela = await p.evaluate(() => {
      const t = document.querySelector("#tela-herois");
      const abas = document.querySelector("#hub > [role=tablist]");
      const antes = abas.getBoundingClientRect().top;
      scrollTo(0, 700);
      const depois = abas.getBoundingClientRect();
      const nav = document.querySelector("#lobby .lobby-nav").getBoundingClientRect();
      return { vista: t.dataset.vista, lista: document.querySelector("#tela-herois .herois-fila").checkVisibility(), antes, depois: depois.top, foraDaBarra: depois.bottom <= nav.top || nav.top <= 0 };
    });
    ok(tela.vista === "heroi" && !tela.lista, `${tam} tocar no herói abre a tela do Herói`);
    ok(tela.antes <= 220 && tela.depois <= 60 && tela.foraDaBarra, `${tam} abas do Herói no topo (y=${Math.round(tela.antes)}) e presas ao rolar (y=${Math.round(tela.depois)})`);
    const margem = await p.evaluate(() => {
      const nav = document.querySelector("#lobby .lobby-nav").getBoundingClientRect().height;
      return { margem: parseFloat(getComputedStyle(document.querySelector("#hub-painel-missao")).scrollMarginBottom), nav };
    });
    ok(w >= 768 || margem.margem >= margem.nav - 1, `${tam} âncoras: scroll-margin-bottom ${margem.margem} px ≥ barra de baixo ${Math.round(margem.nav)} px`);
    await p.evaluate(() => scrollTo(0, 0));
    await p.screenshot({ path: `${out}/heroi-${tam}.png` });
  } else {
    const lado = await p.evaluate(() => {
      const f = document.querySelector("#tela-herois .herois-fila").getBoundingClientRect(), hb = document.querySelector("#hub").getBoundingClientRect();
      return hb.left >= f.right - 1 && hb.top < f.bottom;
    });
    ok(lado, `${tam} heróis e hub lado a lado`);
  }
  const livres = await p.evaluate(() => {
    const cont = document.querySelector("#cidade-inventario .inv-contagem");
    return { sem: !!cont && /sem limite/.test(cont.textContent), livres: document.querySelectorAll("#cidade-inventario .inv-livre").length };
  });
  if (livres.sem) ok(livres.livres === 1, `${tam} Mochila sem limite: só 1 caixa vazia (${livres.livres})`);

  // ---------------------------------------------------------------- sugestões da cena
  await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(1800);
  const sug = await p.evaluate(() => {
    const caixa = document.querySelector("#atalhos");
    if (!caixa || caixa.hidden) return null;
    const itens = [...caixa.querySelectorAll(".atalho")].filter((a) => a.checkVisibility());
    const larg = caixa.getBoundingClientRect().width;
    const linhas = new Map();
    itens.forEach((a) => { const r = a.getBoundingClientRect(); const k = Math.round(r.top); linhas.set(k, (linhas.get(k) || []).concat([r.width])); });
    const sobra = [...linhas.values()].some((ws) => ws.reduce((s, x) => s + x, 0) < larg * 0.9);
    return { n: itens.length, linhas: linhas.size, sobra };
  });
  if (sug && sug.n) {
    ok(!sug.sobra, `${tam} sugestões da cena: nenhuma linha com meia largura sobrando (${sug.n} em ${sug.linhas} linha(s))`);
    if (!celular && sug.n === 3) ok(sug.linhas === 1, `${tam} sugestões da cena: as 3 numa linha`);
    await p.screenshot({ path: `${out}/jogo-${tam}.png` });
  } else console.log(`PULADO ${tam} sugestões da cena: a cena não mostrou sugestões`);
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
