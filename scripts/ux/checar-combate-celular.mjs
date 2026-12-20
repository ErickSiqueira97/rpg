// Reteste de 10/12/2026 (Gustavo #1): o campo de texto e o "Agir" ficam SEMPRE inteiros dentro da tela.
// Contrato: #acao inteiro (sugestões, campo e "Agir") dentro de innerHeight e da largura, de 320×568 ao computador,
// em qualquer estado: fora de combate com 2 linhas de sugestões, EM COMBATE (Prova da Guilda, Boneco de Aferição,
// narrador falso) e com o teclado aberto (campo com foco e a tela encolhida pelo teclado). A última narração fica
// logo acima do campo (a coluna da cena rola até o fim quando falta altura).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-combate-celular.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/combate-celular";
const TAMANHOS = [[320, 568], [360, 640], [360, 740], [390, 844], [412, 892], [1366, 768], [1440, 900]];
const TECLADO = 0.45; // o teclado do celular cobre ~45% da altura
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa ter terminado.
  try { return JSON.parse(texto); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "comb" + Date.now().toString(36), senha: "senha-de-teste-123" });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
// Prova da Guilda até a luta com o Boneco de Aferição: chegada, teste de atributo e o combate começa.
const prova = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
const turno = (texto) => api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, token);
await turno(null);
await turno("Cumprimento Quitéria e olho o quadro de contratos.");
await turno("Faço a tentativa com cuidado.");
// Fora de combate: a missão do farol, com as sugestões completadas até 4 (2 linhas no celular).
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

function medir() {
  const caixa = (sel) => { const el = document.querySelector(sel); if (!el || !el.checkVisibility()) return null;
    const r = el.getBoundingClientRect(); return { t: r.top, b: r.bottom, l: r.left, r: r.right }; };
  const vv = window.visualViewport;
  const log = document.querySelector("#log");
  const ultima = log && log.lastElementChild ? log.lastElementChild.getBoundingClientRect() : null;
  const logCaixa = log ? log.getBoundingClientRect() : null;
  return {
    alto: vv ? Math.min(innerHeight, vv.height) : innerHeight, largo: innerWidth,
    acao: caixa("#acao"), texto: caixa("#texto"), agir: caixa("#acao button[type=submit]"),
    combate: !!document.querySelector("#cena-combate:not([hidden])"),
    linhasSugestoes: new Set([...document.querySelectorAll("#jogo .atalho")].filter((a) => a.checkVisibility()).map((a) => Math.round(a.getBoundingClientRect().top))).size,
    // A última narração aparece (ao menos em parte) entre o topo da narração e o campo.
    ultimaVisivel: !ultima || !logCaixa ? true : ultima.bottom > logCaixa.top && ultima.top < logCaixa.bottom,
    logAlto: logCaixa ? Math.round(logCaixa.height) : 0,
    combateAlto: (() => { const c = document.querySelector("#cena-combate:not([hidden])"); return c ? Math.round(c.getBoundingClientRect().height) : 0; })(),
  };
}
const dentro = (c, m) => c && c.t >= -0.5 && c.b <= m.alto + 0.5 && c.l >= -0.5 && c.r <= m.largo + 0.5;
const fmt = (c) => (c ? `${Math.round(c.t)}–${Math.round(c.b)}` : "ausente");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const celular = w < 768;
  for (const estado of ["fora", "combate", "combate-teclado", "fora-teclado"]) {
    if (!celular && estado.endsWith("teclado")) continue;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    await p.evaluate((id) => abrirSaga(id), estado.startsWith("combate") ? prova.id : saga.id); await p.waitForTimeout(1800);
    if (estado.startsWith("fora")) {
      // 4 sugestões, como numa saga real (2 linhas no celular).
      await p.evaluate(() => {
        const lista = document.querySelector("#jogo .atalhos-lista"); const caixa = document.querySelector("#jogo #atalhos");
        if (!lista || !caixa) return;
        caixa.hidden = false;
        const textos = ["Pergunto ao pescador sobre o farol", "Examino as redes rasgadas no cais", "Sigo as pegadas molhadas até o armazém", "Espero a maré baixar e observo"];
        while (lista.children.length < 4) {
          const bt = document.createElement("button"); bt.type = "button"; bt.className = "atalho"; bt.textContent = textos[lista.children.length]; lista.append(bt);
        }
      });
      await p.waitForTimeout(300);
    }
    if (estado.endsWith("teclado")) {
      await p.focus("#texto");
      await p.setViewportSize({ width: w, height: Math.round(h * (1 - TECLADO)) });
      await p.waitForTimeout(500);
    }
    const m = await p.evaluate(medir);
    const nome = `${w}x${h} ${estado}:`;
    if (estado.startsWith("combate")) ok(m.combate, `${nome} em combate com o Boneco de Aferição`);
    // Fase 2, item 14: no notebook (~1366×768) a caixa de combate fica compacta e a narração tem espaço.
    if (estado === "combate" && !celular && h <= 800) ok(m.combateAlto <= h * 0.2 && m.logAlto >= h * 0.3,
      `${nome} caixa de combate compacta (${m.combateAlto} px) e narração com ${m.logAlto} px`);
    if (estado === "fora" && celular) ok(m.linhasSugestoes >= 2, `${nome} sugestões em ${m.linhasSugestoes} linha(s)`);
    ok(dentro(m.acao, m), `${nome} #acao inteiro na tela (${fmt(m.acao)} de ${Math.round(m.alto)})`);
    ok(dentro(m.texto, m), `${nome} #texto inteiro na tela (${fmt(m.texto)})`);
    ok(dentro(m.agir, m), `${nome} "Agir" inteiro na tela (${fmt(m.agir)})`);
    ok(m.ultimaVisivel && m.logAlto >= 40, `${nome} última narração à vista, logo acima do campo (narração com ${m.logAlto} px)`);
    await p.screenshot({ path: `${out}/${estado}-${w}x${h}.png` });
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
