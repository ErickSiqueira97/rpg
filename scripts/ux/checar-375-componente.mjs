// Cartão 375, etapa 3: a mesa em grupo renderiza pelo componente ÚNICO da tela de missão (static/missao-tela.js).
// Em 360×640, 412×892 e 1366×768, a mesma conta abre a missão solo e depois a mesa ativa, e confere no navegador:
//   - a mesa monta o componente em #grupo-partida (.missao-tela) e a árvore dele tem TODOS os ids da missão solo
//     (com o prefixo grupo-), fora a presença;
//   - as peças comuns têm o MESMO estilo computado no solo e na mesa (Cena, PV/PE/XP, narração, campo, Agir/Pronto,
//     faixa do celular, painel): fonte, tamanho, cor, borda, display e largura;
//   - Regra 10: nada de caixa dentro de caixa na partida da mesa; nada vaza para o lado; sem erro de JS.
// Capturas: missão e mesa, e a folha Missão aberta no celular, nas 3 telas.
//   DATABASE_PATH=<…rpg-ux…sqlite> RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=8937 python -m app.main
//   BASE=http://127.0.0.1:8937 NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-375-componente.mjs [capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "telas-375";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640, "360x640"], [412, 892, "412x892"], [1366, 768, "1366x768"]];
const PRAZO = 45000;
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36);
async function conta(prefixo) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  return { usuario, token };
}
async function heroi(dono, nome) {
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do cartão 375",
    atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, dono.token);
  ok(Boolean(f.id), `semente: herói ${nome}${f.id ? "" : " (" + (f.mensagem || "") + ")"}`);
  return f;
}
const A = await conta("c375a");
const taro = await heroi(A, "Taro");
const B = await conta("c375b");
const rin = await heroi(B, "Rin");
const saga = await api("/api/sagas", { personagemId: taro.id }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: taro.id, convidados: [] }, A.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: taro.id }, A.token);
const { link } = await api(`/api/grupos/${sala.id}`, null, A.token);
await api("/api/salas/entrar", { token: link }, B.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: rin.id }, B.token);
const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
ok(iniciada.estado === "ativo", `semente: mesa com 2 heróis rolando (${iniciada.estado || iniciada.mensagem})`);

// Ids da árvore (sem prefixo) e estilo computado das peças comuns, lidos na página.
function ler([raiz, prefixo]) {
  const r = document.querySelector(raiz);
  // Só a árvore montada: os ids que a Árvore, o mapa e a Mochila geram ao desenhar dependem do herói e do mapa.
  const ids = [...r.querySelectorAll(".mesa [id]")].filter((e) => !e.closest("[data-presenca], .arvore, .inventario, svg, #hud-contexto, #" + prefixo + "missao-mapa")
    && !e.id.startsWith("voz-") && e.id !== "hud-contexto")
    .map((e) => e.id.slice(prefixo.length)).sort();
  const pecas = { lugar: ".cena-local", direcao: ".cena-objetivo", estado: ".cena-estado", log: ".log-moldura", campo: "textarea",
    agir: "form button[type=submit]", folhas: ".jogo-folhas > .jogo-folha-botao:not(.jogo-folha-poco)", painel: ".coluna-painel", tab: '.coluna-painel [role="tab"]' };
  const estilo = {};
  for (const [nome, sel] of Object.entries(pecas)) {
    const el = r.querySelector(".mesa " + sel);
    if (!el) { estilo[nome] = "sumiu"; continue; }
    const c = getComputedStyle(el);
    // A largura do campo e do botão segue o rótulo do envio (Agir × Marcar pronto, classe b): fica fora da comparação.
    // A faixa do celular: o solo pode ter o Poço a mais (M3, a mesa não tem hoje): conta os botões sem ele.
    const largura = ["agir", "campo"].includes(nome) ? "" : nome === "folhas" ? r.querySelectorAll(".mesa " + sel).length + " botões"
      : Math.round(el.getBoundingClientRect().width);
    estilo[nome] = [c.display, c.fontFamily, c.fontSize, c.fontStyle, c.color, c.borderTopWidth, c.borderTopStyle, c.position,
      el.checkVisibility() ? largura : "oculto"].join(" | ");
  }
  return { ids, estilo };
}
function caixaEmCaixa(raiz) {
  const temBorda = (el) => { const c = getComputedStyle(el); return ["Top", "Right", "Bottom", "Left"].filter((l) => parseFloat(c["border" + l + "Width"]) > 0 && c["border" + l + "Style"] !== "none").length >= 3; };
  const achados = [];
  document.querySelectorAll(raiz + " .coluna-log *").forEach((el) => {
    if (!el.checkVisibility() || !temBorda(el)) return;
    for (let pai = el.parentElement; pai && pai.matches(raiz + " *"); pai = pai.parentElement) {
      if (pai.checkVisibility() && temBorda(pai)) { achados.push((pai.id || pai.className) + " > " + (el.id || el.className)); break; }
    }
  });
  return achados;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h, tag] of TELAS) {
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => typeof window.rpgGrupo === "object" && typeof window.abrirSaga === "function" && document.querySelector("#lobby")?.hidden === false);
  await p.waitForTimeout(1500);

  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForFunction(() => !document.querySelector("#jogo").hidden && document.querySelector("#lobby").hidden && document.querySelector("#cena-local")?.textContent.trim());
  await p.waitForTimeout(1500);
  const solo = await p.evaluate(ler, ["#jogo", ""]);
  await p.screenshot({ path: `${out}/missao-${tag}.png` });
  if (celular) {
    await p.click('#jogo .jogo-folhas [data-folha-aba="tab-missao"]');
    await p.waitForTimeout(600);
    await p.screenshot({ path: `${out}/missao-folha-${tag}.png` });
    await p.click("#jogo .coluna-painel .folha-fechar");
  }

  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  await p.waitForFunction(() => !document.querySelector("#grupo-mesa").hidden && document.querySelector("#grupo-partida .mesa")
    && !document.querySelector("#grupo-partida").hidden && document.querySelector("#grupo-cena-local")?.textContent.trim());
  await p.waitForTimeout(2000);
  const mesa = await p.evaluate(ler, ["#grupo-partida", "grupo-"]);
  await p.screenshot({ path: `${out}/mesa-${tag}.png` });
  if (celular) {
    await p.click('#grupo-partida .jogo-folhas [data-folha-aba="grupo-tab-missao"]');
    await p.waitForTimeout(600);
    await p.screenshot({ path: `${out}/mesa-folha-${tag}.png` });
    await p.click("#grupo-partida .coluna-painel .folha-fechar");
  }
  ok(await p.evaluate(() => document.querySelector("#grupo-partida").classList.contains("missao-tela")), `${tag}: a mesa monta o componente (.missao-tela)`);
  // O que fazer agora: as MESMAS opções no solo e na mesa (na mesa, a escolha consequente vira voto).
  const opcoes = await p.evaluate(() => ["#atalhos", "#grupo-atalhos"].map((s) => [...document.querySelectorAll(s + " .atalho")].map((b) => b.getAttribute("aria-label")).sort().join(" | ")));
  ok(opcoes[0] === opcoes[1], `${tag}: as mesmas opções em "O que fazer agora" (solo: ${opcoes[0]} · mesa: ${opcoes[1]})`);
  const faltam = solo.ids.filter((i) => !mesa.ids.includes(i));
  ok(!faltam.length, `${tag}: a árvore da mesa tem todos os ids da missão solo${faltam.length ? " (faltam: " + faltam.join(", ") + ")" : ""}`);
  for (const nome of Object.keys(solo.estilo)) {
    ok(solo.estilo[nome] === mesa.estilo[nome], `${tag}: ${nome} igual no solo e na mesa${solo.estilo[nome] === mesa.estilo[nome] ? "" : "\n      solo: " + solo.estilo[nome] + "\n      mesa: " + mesa.estilo[nome]}`);
  }
  const caixas = await p.evaluate(caixaEmCaixa, "#grupo-partida");
  ok(!caixas.length, `${tag}: Regra 10 na partida da mesa${caixas.length ? " (" + caixas.slice(0, 4).join("; ") + ")" : ""}`);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: nada vaza para o lado`);
  ok(!erros.length, `${tag}: sem erro de JS${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
