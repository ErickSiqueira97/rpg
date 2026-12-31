// Fase D3 (design): percorre Saga, Aventuras, Campanha, Duelos, Amigos, Perfil, a missão (com a mesa de
// dados) e o mapa em 360×640, 412×892 e 1280×800 e falha se achar seta de carrossel sobre o cartão,
// botões do mesmo grupo com alturas ou larguras diferentes, texto cortado, losangos desiguais ou o dado
// escondido atrás da ação.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-d3.mjs [pasta-de-capturas] [360x640,412x892,1280x800]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-d3";
const tamanhos = (process.argv[3] || "360x640,412x892,1280x800").split(",").map((t) => t.split("x").map(Number));
const BASE = process.env.BASE || "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };

// Medidas dentro da página: grupos com a mesma altura (e, se pedido, a mesma largura), texto cortado,
// setas do carrossel por cima do cartão.
function medir({ grupos, larguras, raiz }) {
  const r = (el) => el.getBoundingClientRect();
  const visivel = (el) => el && el.checkVisibility() && r(el).width > 0;
  const achados = [];
  const comparar = (nome, seletores, medida) => {
    const els = seletores.flatMap((s) => [...document.querySelectorAll(s)]).filter(visivel);
    if (els.length < 2) { achados.push(`${nome}: só ${els.length} elemento(s) à vista`); return; }
    const v = els.map((e) => Math.round(r(e)[medida]));
    if (Math.max(...v) - Math.min(...v) > 1) achados.push(`${nome}: ${medida === "height" ? "alturas" : "larguras"} diferentes (${v.join(", ")})`);
  };
  Object.entries(grupos || {}).forEach(([nome, s]) => comparar(nome, s, "height"));
  Object.entries(larguras || {}).forEach(([nome, s]) => comparar(nome, s, "width"));
  document.querySelectorAll(raiz + " *").forEach((el) => {
    if (!visivel(el) || !el.textContent.trim() || el.closest(".visually-hidden, [aria-hidden=true], .carrossel-item:not([data-atual])")) return;
    const cs = getComputedStyle(el);
    if (cs.position === "absolute" && r(el).width <= 2) return;
    if (cs.textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1) achados.push("reticências: " + el.textContent.trim().slice(0, 40));
    if (cs.webkitLineClamp && cs.webkitLineClamp !== "none" && el.scrollHeight > el.clientHeight + 2) achados.push("texto cortado: " + el.textContent.trim().slice(0, 40));
  });
  document.querySelectorAll(raiz + " .carrossel").forEach((c) => {
    const carta = c.querySelector(".carrossel-item[data-atual] .carta-carrossel");
    if (!carta) return;
    const q = r(carta);
    c.querySelectorAll(".carrossel-seta").forEach((s) => {
      if (!visivel(s) || getComputedStyle(s).opacity === "0") return;
      const a = r(s);
      if (a.left < q.right - 1 && a.right > q.left + 1 && a.top < q.bottom - 1 && a.bottom > q.top + 1) achados.push("seta do carrossel por cima do cartão");
    });
    // Botões do cartão numa linha só.
    carta.querySelectorAll(".carta-acoes > button").forEach((bt) => {
      const linhas = Math.round((bt.scrollHeight - 8) / parseFloat(getComputedStyle(bt).lineHeight || 18));
      if (r(bt).height > 52) achados.push(`botão "${bt.textContent.trim()}" quebra em ${linhas} linhas`);
    });
  });
  return achados;
}

for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  const celular = w < 800;
  const { token } = await api("/api/cadastro", { usuario: "d3_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.removeItem("sagaId"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2500);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1200); }
  const tela = async (aba, nome, raiz, grupos = {}) => {
    await p.evaluate((a) => document.querySelector("#tela-tab-" + a).click(), aba);
    await p.waitForTimeout(1400);
    (await p.evaluate(medir, { grupos, raiz })).forEach((a) => falha(`${onde} ${nome}`, a));
    await p.evaluate((r) => document.querySelector(r).scrollIntoView({ block: "start" }), raiz);
    await p.screenshot({ path: `${out}/${nome}-${onde}.png` });
  };
  await tela("saga", "saga", "#tela-saga", { "par do cartão": ["#tela-saga .carrossel-item[data-atual] .carta-acoes > button"] });
  await tela("aventuras", "aventuras", "#tela-aventuras", { "par do cartão": ["#tela-aventuras .carrossel-item[data-atual] .carta-acoes > button"] });
  if (!(await p.evaluate(() => document.querySelector("#tela-aventuras .carrossel")))) falha(onde + " aventuras", "Aventuras não virou carrossel");
  // Campanha bloqueada pelo rank (PR #113): o cartão só tem "Detalhes", e o caminho é o aviso único da Prova. O par
  // "Abrir sala + Detalhes" só vale para cartão liberado.
  await p.evaluate(() => document.querySelector("#tela-tab-grupo").click()); await p.waitForTimeout(1400);
  const campBloq = await p.evaluate(() => !!document.querySelector('#tela-grupo .carrossel-item[data-atual] .carta-carrossel[data-status="bloqueada"]'));
  await tela("grupo", "campanha", "#tela-grupo", campBloq ? {} : { "par do cartão": ["#tela-grupo .carrossel-item[data-atual] .carta-acoes > button"] });
  const campanha = await p.evaluate(() => {
    const titulo = document.querySelector("#tela-grupo .carrossel-item[data-atual] .carta-titulo");
    const criar = document.querySelector("#grupo-form button[type=submit]");
    const achados = [];
    if (titulo && /Corvo-Marinho/.test(titulo.textContent) && !titulo.querySelector(".sem-quebra")) achados.push("\"Corvo-Marinho\" pode quebrar no hífen");
    if (criar && getComputedStyle(criar).position === "fixed") achados.push("\"Criar sala\" fixo por cima do cartão");
    return achados;
  });
  campanha.forEach((a) => falha(onde + " campanha", a));
  await tela("duelos", "duelos", "#tela-duelos");
  const duelos = await p.evaluate(() => {
    const achados = [];
    const gemas = [...document.querySelectorAll("#ranqueada-resumo .gema")].map((g) => g.getBoundingClientRect());
    if (!gemas.length) achados.push("ranqueada sem a barra de Fragmentos");
    if (new Set(gemas.map((g) => Math.round(g.width))).size > 1) achados.push("gemas de tamanhos diferentes");
    const vaos = gemas.slice(1).map((g, i) => Math.round(g.left - gemas[i].right));
    if (vaos.length && Math.max(...vaos) - Math.min(...vaos) > 1) achados.push("gemas com vãos diferentes: " + vaos.join(", "));
    const enviar = document.querySelector("#desafio-form button[type=submit]").getBoundingClientRect();
    const cartao = document.querySelector("#desafio-form").getBoundingClientRect();
    const esq = enviar.left - cartao.left, dir = cartao.right - enviar.right;
    if (innerWidth < 800 && Math.abs(esq - dir) > 2) achados.push(`"Enviar desafio" fora do centro (${Math.round(esq)} e ${Math.round(dir)})`);
    return achados;
  });
  duelos.forEach((a) => falha(onde + " duelos", a));
  await tela("amigos", "amigos", "#tela-amigos", { "Adicionar e o campo": ["#amigos-nome", "#amigos-form button[type=submit]"] });

  // Perfil: sublinhado da aba na largura do texto (UX5-06: ou pílula, que preenche o segmento); "1/5" no eixo da barra.
  await p.evaluate(() => document.querySelector("#abrir-perfil").click());
  await p.waitForTimeout(1500);
  const perfil = await p.evaluate(() => {
    const achados = [];
    const aba = document.querySelector("#perfil-abas [role=tab][aria-selected=true]");
    if (aba && !aba.closest(".abas-pilula")) {
      const cs = getComputedStyle(aba);
      if (parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) > 1) achados.push("sublinhado da aba mais largo que o texto");
    }
    const prog = document.querySelector("#perfil-dialog .medalha-progresso");
    if (prog) {
      const barra = prog.querySelector(".medalha-barra").getBoundingClientRect(), conta = prog.querySelector(".medalha-conta").getBoundingClientRect();
      const meio = (q) => q.top + q.height / 2;
      if (Math.abs(meio(barra) - meio(conta)) > 3) achados.push("\"1/5\" fora do eixo da barra");
      const cartao = prog.closest(".medalha").getBoundingClientRect();
      if (barra.left - cartao.left > 20) achados.push("barra de conquista não começa na margem do cartão");
    }
    return achados;
  });
  perfil.forEach((a) => falha(onde + " perfil", a));
  await p.screenshot({ path: `${out}/perfil-${onde}.png` });
  await p.keyboard.press("Escape");
  await p.waitForTimeout(400);

  // Missão: cabeçalho, quatro botões iguais, HUD do mesmo tamanho, e o dado à vista do lance ao fim.
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForTimeout(800);
  await p.evaluate(() => document.querySelector("#tela-aventuras .carrossel-item[data-atual] .carta-acao").click());
  await p.waitForTimeout(1500);
  // "Missão salva": o resumo de retomada pede Continuar.
  await p.evaluate(() => { const b = [...document.querySelectorAll("dialog[open] button")].find((x) => x.textContent.trim() === "Continuar"); if (b) b.click(); });
  await p.waitForTimeout(2000);
  for (let k = 0; k < 3; k++) {
    await p.evaluate(() => { for (const s of ["#tutorial-dica-pular", "#dicas-primeiro-turno-ok"]) { const e = document.querySelector(s); if (e && e.checkVisibility()) e.click(); } });
    await p.waitForTimeout(250);
  }
  const grupos = { "cabeçalho (Início, Ficha, ⋯)": ["#inicio", "#abrir-ficha-aventura", "#jogo .jogo-menu > summary"], "HUD": ["#cena-estado .hud-medidor .barra-pequena"] };
  const larguras = celular ? { "Mapa, Missão, Mochila, Diário": [".jogo-folha-botao"] } : {};
  (await p.evaluate(medir, { grupos, larguras, raiz: "#jogo .coluna-log" })).forEach((a) => falha(onde + " missão", a));
  const xp = await p.evaluate(() => (document.querySelector('#cena-estado .hud-medidor[data-tipo="xp"]') || {}).textContent || "");
  if (xp && !/até o nível \d/.test(xp)) falha(onde + " missão", "XP sem \"até o nível\": " + xp);
  await p.screenshot({ path: `${out}/missao-${onde}.png` });
  await p.fill("#texto", "Ataco o guarda com a espada");
  await p.click("#acao button[type=submit]");
  await p.waitForTimeout(4500);
  const lancar = await p.$("#log .mesa-jogo-lancar");
  if (lancar) {
    const antes = await p.evaluate(() => {
      const achados = [];
      const b = document.querySelector("#log .mesa-jogo-lancar").getBoundingClientRect();
      const mesa = document.querySelector("#log .mesa-jogo").getBoundingClientRect();
      if (Math.abs((b.left - mesa.left) - (mesa.right - b.right)) > 3) achados.push("\"Lançar o d20\" fora do centro");
      const log = document.querySelector("#log").getBoundingClientRect();
      const dados = document.querySelector("#log .mesa-jogo .mesa-dados");
      if (dados) {
        const q = dados.getBoundingClientRect();
        if (q.height > log.height) achados.push("a mesa de dados não cabe na narração");
      }
      return achados;
    });
    antes.forEach((a) => falha(onde + " mesa", a));
    await p.screenshot({ path: `${out}/mesa-${onde}.png` });
    await lancar.click();
    await p.waitForTimeout(1500);
    const rolando = await p.evaluate(() => {
      const achados = [];
      const dados = document.querySelector("#log .mesa-jogo .mesa-dados");
      const campo = document.querySelector("#jogo .acao-campo");
      if (dados && !dados.checkVisibility()) achados.push("o dado some logo depois do lance");
      if (campo && campo.checkVisibility() && innerWidth < 800) achados.push("a ação volta antes do dado parar");
      return achados;
    });
    rolando.forEach((a) => falha(onde + " mesa", a));
    await p.screenshot({ path: `${out}/mesa-rolando-${onde}.png` });
    await p.waitForTimeout(6000);
  } else {
    falha(onde + " mesa", "o ataque não abriu a mesa de dados");
  }

  // Mapa em tela cheia: no celular, a carta ocupa a altura toda (sem faixa escura em cima e embaixo).
  await p.evaluate(() => { for (const s of ["#tutorial-dica-pular", "#dicas-primeiro-turno-ok"]) { const e = document.querySelector(s); if (e && e.checkVisibility()) e.click(); } });
  await p.evaluate(() => (innerWidth < 960 ? document.querySelector("#missao-mapa-tela") : document.querySelector("#missao-mapa .mp-expandir")).click());
  await p.waitForTimeout(1500);
  const mapa = await p.evaluate(() => {
    const achados = [];
    const svg = document.querySelector("dialog.mp-tela-cheia .mp-svg");
    if (!svg) return ["o mapa não abriu"];
    const [, , vw, vh] = svg.getAttribute("viewBox").split(" ").map(Number);
    const img = svg.querySelector("image");
    const H = img ? Number(img.getAttribute("height")) : vh;
    const q = svg.getBoundingClientRect();
    if (q.height > q.width && vh > H * 1.02) achados.push(`faixas vazias em cima e embaixo do mapa (mostra ${Math.round(vh)} de ${H} de altura)`);
    const enq = document.querySelector("dialog.mp-tela-cheia .mp-enquadrar");
    if (enq && enq.scrollWidth > enq.clientWidth + 1) achados.push("\"Enquadrar\" cortado");
    return achados;
  });
  mapa.forEach((a) => falha(onde + " mapa", a));
  await p.screenshot({ path: `${out}/mapa-${onde}.png` });
  if (erros.length) falha(onde, "erros na página: " + erros.join(" | "));
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
