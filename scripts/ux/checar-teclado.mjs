// Cartão 222: com o teclado virtual aberto, o essencial da Cena fica à vista — campo, "Agir", PV/PE e a linha
// Objetivo·Falta — e a narração rola no que sobra. Ao fechar, a tela volta ao desenho normal (sem estado preso).
// Missão solo e mesa (componente único), em 360×640, 412×892 e 1366×768; teclado simulado como em
// checar-combate-celular.mjs: campo com foco e a janela encolhida em 45% (o que o Android faz com
// interactive-widget=resizes-content). Também confere a criação de herói e o chat da sala de espera.
//   DATABASE_PATH=<banco próprio> RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=<porta> python -m app.main
//   BASE=http://127.0.0.1:<porta> NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-teclado.mjs [capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "telas-222";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640], [412, 892], [1366, 768]];
const TECLADO = 0.45;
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
const conta = async (p) => (await api("/api/cadastro", { usuario: p + sufixo, senha: "senha-de-teste-123", termo: true })).token;
const heroi = (token, nome) => api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do cartão 222",
  atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, token);
const A = await conta("c222a");
const taro = await heroi(A, "Taro");
const B = await conta("c222b");
const rin = await heroi(B, "Rin");
ok(Boolean(taro.id && rin.id), "semente: dois heróis");
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, A);
const saga = await api("/api/sagas", { personagemId: taro.id }, A);
// Narração longa: com texto curto, a falta de espaço não aparece (memória do 31/12).
for (const texto of [null, "Olho o cais devagar.", "Pergunto ao pescador sobre o farol.", "Sigo as pegadas até o armazém."]) {
  await api(`/api/sagas/${saga.id}/turnos`, texto ? { texto } : { abertura: true }, A);
}
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: taro.id, convidados: [] }, A);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: taro.id }, A);
const { link } = await api(`/api/grupos/${sala.id}`, null, A);
await api("/api/salas/entrar", { token: link }, B);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: rin.id }, B);
const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A);
ok(iniciada.estado === "ativo", `semente: mesa com 2 heróis rolando (${iniciada.estado || iniciada.mensagem})`);
// Sala de espera (não iniciada), para o chat.
const C = await conta("c222c");
const kai = await heroi(C, "Kai");
const espera = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: kai.id, convidados: [] }, C);
await api(`/api/grupos/${espera.id}/aceitar`, { personagemId: kai.id }, C);
ok(Boolean(espera.id), "semente: sala de espera");

// O essencial, medido na página: inteiro dentro da janela (e, se estiver numa coluna que rola, dentro dela).
function medir(raiz) {
  const r = document.querySelector(raiz);
  const alto = Math.min(innerHeight, window.visualViewport ? window.visualViewport.height : innerHeight);
  const caixa = (el) => { if (!el || !el.checkVisibility() || !el.textContent.trim() && el.tagName !== "TEXTAREA") return null;
    const b = el.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom) }; };
  const pv = document.querySelector("#hud-missao .hud-barras") || r.querySelector(".cena-estado .hud-medidor[data-tipo=vida]");
  const pe = r.querySelector(".hud-pe") || r.querySelector(".cena-estado .hud-medidor[data-tipo=energia]");
  const log = r.querySelector(".mt-log");
  return { alto, largo: innerWidth, teclado: "teclado" in document.body.dataset, rolagemPagina: Math.round(scrollY),
    campo: caixa(r.querySelector(".mt-texto")), agir: caixa(r.querySelector(".mt-agir")), pv: caixa(pv), pe: caixa(pe),
    direcao: caixa(r.querySelector(".mt-direcao")), logAlto: log && log.checkVisibility() ? Math.round(log.getBoundingClientRect().height) : 0,
    logRola: log ? log.scrollHeight > log.clientHeight + 1 : false };
}
const dentro = (c, m) => Boolean(c) && c.t >= -0.5 && c.b <= m.alto + 0.5;
const fmt = (c) => (c ? `${c.t}–${c.b}` : "ausente");
function conferir(nome, m) {
  for (const peca of ["campo", "agir", "pv", "pe", "direcao"]) ok(dentro(m[peca], m), `${nome}: ${peca} inteiro na tela (${fmt(m[peca])} de ${Math.round(m.alto)})`);
  ok(m.logAlto >= 60, `${nome}: narração com espaço (${m.logAlto} px${m.logRola ? ", rola" : ""})`);
  ok(m.rolagemPagina === 0, `${nome}: a página não rolou (${m.rolagemPagina})`);
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TELAS) {
  const celular = w < 768;
  const tag = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  // A conta C (sala de espera) entra depois, num segundo goto: o token dela fica à mão na página.
  await ctx.addInitScript(([t, c]) => { window.__tokenC = c; if (!sessionStorage.getItem("trocou")) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, [A, C]);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => typeof window.rpgGrupo === "object" && typeof window.abrirSaga === "function" && document.querySelector("#lobby")?.hidden === false);
  await p.waitForTimeout(1500);
  ok(await p.evaluate(() => /interactive-widget=resizes-content/.test(document.querySelector("meta[name=viewport]").content)),
    `${tag}: o teclado do Android encolhe a página (interactive-widget=resizes-content)`);
  const abrir = {
    solo: async () => { await p.evaluate((id) => abrirSaga(id), saga.id);
      await p.waitForFunction(() => !document.querySelector("#jogo").hidden && document.querySelector("#cena-local")?.textContent.trim()); },
    mesa: async () => { await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
      await p.waitForFunction(() => !document.querySelector("#grupo-partida").hidden && document.querySelector("#grupo-cena-local")?.textContent.trim()); },
  };
  for (const [modo, raiz] of [["solo", "#jogo"], ["mesa", "#grupo-partida"]]) {
    await abrir[modo]();
    await p.waitForTimeout(2000);
    const antes = await p.evaluate(medir, raiz);
    conferir(`${tag} ${modo} fechado`, antes);
    await p.screenshot({ path: `${out}/${modo}-${tag}-fechado.png` });
    if (!celular) continue;
    await p.focus(raiz + " .mt-texto");
    await p.setViewportSize({ width: w, height: Math.round(h * (1 - TECLADO)) });
    await p.waitForTimeout(600);
    const aberto = await p.evaluate(medir, raiz);
    ok(aberto.teclado, `${tag} ${modo}: o jogo percebeu o teclado`);
    conferir(`${tag} ${modo} teclado aberto`, aberto);
    await p.screenshot({ path: `${out}/${modo}-${tag}-teclado.png` });
    await p.evaluate(() => document.activeElement.blur());
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(600);
    const depois = await p.evaluate(medir, raiz);
    ok(!depois.teclado, `${tag} ${modo}: teclado fechado, sem estado preso`);
    ok(["campo", "agir", "pv", "pe", "direcao"].every((k) => JSON.stringify(depois[k]) === JSON.stringify(antes[k])),
      `${tag} ${modo}: ao fechar, o desenho volta ao de antes (agir ${fmt(antes.agir)} → ${fmt(depois.agir)})`);
  }
  if (celular) {
    // Sala de espera (outra conta): o chat da sala com o teclado aberto fica à vista (campo e Enviar).
    await p.evaluate(() => { localStorage.setItem("token", window.__tokenC); sessionStorage.setItem("trocou", "1"); });
    await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => typeof window.rpgGrupo === "object" && document.querySelector("#lobby")?.hidden === false);
    await p.waitForTimeout(1000);
    await p.evaluate((id) => window.rpgGrupo.abrir(id), espera.id);
    await p.waitForFunction(() => !document.querySelector("#grupo-preparo").hidden);
    await p.evaluate(() => { document.querySelector("#saguao-chat").open = true; });
    await p.focus("#saguao-chat-texto");
    await p.setViewportSize({ width: w, height: Math.round(h * (1 - TECLADO)) });
    // O navegador do celular traz o campo com foco para a parte visível quando o teclado abre; o headless não.
    await p.evaluate(() => document.activeElement.scrollIntoView({ block: "nearest" }));
    await p.waitForTimeout(600);
    const chat = await p.evaluate(() => ["#saguao-chat-texto", "#saguao-chat-form button"].map((s) => { const b = document.querySelector(s).getBoundingClientRect(); return [b.top, b.bottom, innerHeight]; }));
    ok(chat.every(([t, bo, alto]) => t >= 0 && bo <= alto + 0.5), `${tag} sala de espera: campo e Enviar do chat à vista com o teclado (${chat.map(([t, bo]) => Math.round(t) + "–" + Math.round(bo)).join(", ")})`);
    await p.screenshot({ path: `${out}/sala-chat-${tag}-teclado.png` });
    await p.evaluate(() => document.activeElement.blur());
    await p.setViewportSize({ width: w, height: h });
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
