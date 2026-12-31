// Cartão 391 (defeitos do Erick na mesa, 31/12): na missão solo e na mesa, em 360×640, 412×892 e 1366×768,
// (1) a barra de técnicas está à vista (e continua com o d20 esperando o toque), (2) o aviso de ligar a voz
// some sozinho e o estado fica no botão, (3) a linha "Falta:" mora no painel Missão (fora da Cena) e não corta com reticências.
//   DATABASE_PATH=<banco próprio> RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=<porta> python -m app.main
//   BASE=http://127.0.0.1:<porta> NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-391-componente.mjs [capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "telas-391";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640], [412, 892], [1366, 768]];
const PRAZO = 45000;
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const LONGA = "Falta: encontrar a passagem escondida ao sul do farol antes que a maré suba e cubra a escada de pedra.";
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
const heroi = (token, nome) => api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do cartão 391",
  atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, token);
const A = await conta("c391a");
const taro = await heroi(A, "Taro");
const B = await conta("c391b");
const rin = await heroi(B, "Rin");
ok(Boolean(taro.id && rin.id), "semente: dois heróis");
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, A);
const saga = await api("/api/sagas", { personagemId: taro.id }, A);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A);
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: taro.id, convidados: [] }, A);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: taro.id }, A);
const { link } = await api(`/api/grupos/${sala.id}`, null, A);
await api("/api/salas/entrar", { token: link }, B);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: rin.id }, B);
const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A);
ok(iniciada.estado === "ativo", `semente: mesa com 2 heróis rolando (${iniciada.estado || iniciada.mensagem})`);

async function conferir(p, raiz, prefixo, tag, nome) {
  const barra = await p.evaluate(([r, pre]) => {
    const b = document.querySelector(r + " #" + pre + "tecnicas-cena");
    return { n: b ? b.childElementCount : -1, visivel: Boolean(b && b.checkVisibility()) };
  }, [raiz, prefixo]);
  ok(barra.n > 0 && barra.visivel, `${tag} ${nome}: barra de técnicas à vista (${barra.n} técnica(s))`);
  // O d20 esperando o toque: a barra continua (antes o CSS a escondia).
  const comDado = await p.evaluate(([r, pre]) => {
    const dado = document.querySelector(r + " #" + pre + "acao-dado");
    dado.hidden = false; dado.textContent = "Toque no dado.";
    const vis = document.querySelector(r + " #" + pre + "tecnicas-cena").checkVisibility();
    dado.hidden = true; dado.textContent = "";
    return vis;
  }, [raiz, prefixo]);
  ok(comDado, `${tag} ${nome}: a barra fica com o d20 esperando o toque`);
  // A linha "Falta:" mora no painel Missão (Erick, 18:42): fora da Cena e inteira, sem reticências.
  const linha = await p.evaluate(([r, pre, texto]) => {
    const d = document.querySelector(r + " #" + pre + "missao-falta");
    if (!d) return { ausente: true };
    const antes = [d.textContent, d.hidden];
    d.textContent = texto; d.hidden = false;
    const c = getComputedStyle(d);
    const res = { naCena: Boolean(document.querySelector(r + " #" + pre + "cena").contains(d)),
      noPainel: Boolean(d.closest("#" + pre + "painel-missao")), corta: d.scrollWidth > d.clientWidth + 1 || c.textOverflow === "ellipsis",
      velho: Boolean(document.querySelector(r + " #" + pre + "cena-objetivo")) };
    d.textContent = antes[0]; d.hidden = antes[1];
    return res;
  }, [raiz, prefixo, LONGA]);
  await p.screenshot({ path: `${out}/${nome}-${tag}.png` });
  ok(!linha.ausente && linha.noPainel && !linha.naCena && !linha.velho, `${tag} ${nome}: "Falta:" no painel Missão, fora da Cena`);
  ok(!linha.ausente && !linha.corta, `${tag} ${nome}: direção longa inteira, sem reticências`);
}

async function voz(p, botao, tag, nome) {
  await p.evaluate((s) => document.querySelector(s).click(), botao);
  const logo = await p.evaluate((b) => ({ status: document.querySelector("#status").textContent, pressed: document.querySelector(b).getAttribute("aria-pressed"),
    title: document.querySelector(b).title }), botao);
  const ligou = /ligada/.test(logo.status) || /sem suporte|não/.test(logo.status);
  ok(ligou, `${tag} ${nome}: o aviso da voz aparece ao tocar ("${logo.status.slice(0, 40)}")`);
  await p.waitForTimeout(4600);
  const depois = await p.evaluate(() => document.querySelector("#status").textContent);
  ok(!/Voz do narrador/.test(depois), `${tag} ${nome}: o aviso da voz some sozinho (status: "${depois}")`);
  if (logo.pressed === "true") ok(/ligada/.test(logo.title), `${tag} ${nome}: o botão guarda o estado (title "${logo.title}")`);
  await p.evaluate((s) => document.querySelector(s).click(), botao);
  await p.waitForTimeout(4600);
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TELAS) {
  const tag = w + "x" + h;
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => typeof window.rpgGrupo === "object" && typeof window.abrirSaga === "function" && document.querySelector("#lobby")?.hidden === false);
  await p.waitForTimeout(1500);
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForFunction(() => !document.querySelector("#jogo").hidden && document.querySelector("#cena-local")?.textContent.trim());
  await p.waitForFunction(() => document.querySelector("#tecnicas-cena")?.childElementCount > 0).catch(() => {});
  await p.waitForTimeout(1200);
  await conferir(p, "#jogo", "", tag, "solo");
  await voz(p, "#voz-alternar", tag, "solo");

  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  await p.waitForFunction(() => !document.querySelector("#grupo-mesa").hidden && document.querySelector("#grupo-partida .mesa")
    && !document.querySelector("#grupo-partida").hidden && document.querySelector("#grupo-cena-local")?.textContent.trim());
  await p.waitForFunction(() => document.querySelector("#grupo-tecnicas-cena")?.childElementCount > 0).catch(() => {});
  await p.waitForTimeout(1500);
  await conferir(p, "#grupo-partida", "grupo-", tag, "mesa");
  await voz(p, "#grupo-voz-alternar", tag, "mesa");
  ok(!erros.length, `${tag}: sem erro de JS${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
