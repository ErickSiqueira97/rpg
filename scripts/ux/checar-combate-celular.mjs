// Reteste de 10/12/2026 (Gustavo #1): o campo de texto e o "Agir" ficam SEMPRE inteiros dentro da tela.
// Contrato: #acao inteiro (sugestões, campo e "Agir") dentro de innerHeight e da largura, de 320×568 ao computador,
// em qualquer estado: fora de combate com 2 linhas de sugestões, EM COMBATE (Prova da Guilda, Boneco de Aferição,
// narrador falso) e com o teclado aberto (campo com foco e a tela encolhida pelo teclado). A última narração fica
// logo acima do campo (a coluna da cena rola até o fim quando falta altura).
// Entrada (22/12): o caminho do jogador novo — cadastro com o aceite do termo, herói, o Farol (primeira missão, fora de
// combate), a conclusão do Farol e, só então, a Prova da Guilda (o portão de rank do servidor) até a luta com o Boneco.
// Servidor local, modo falso e banco temporário (o mesmo DATABASE_PATH nos dois lados: a conclusão do Farol entra nele):
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm install --no-save --prefix /tmp/pw playwright  (fora do repositório, como no CI)
//   DATABASE_PATH=/tmp/rpg-ci.sqlite NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-combate-celular.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const BANCO = process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite";
const out = process.argv[2] || "/tmp/combate-celular";
const TAMANHOS = [[320, 568], [360, 640], [360, 740], [390, 844], [412, 892], [768, 1024], [1024, 768], [1366, 768], [1440, 900]];
const TECLADO = 0.45; // o teclado do celular cobre ~45% da altura
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa ter terminado.
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}
// Semente que não chega aonde deve é falha e para aqui: medir layout de uma mesa vazia seria passe livre.
const semente = (c, m, r) => { ok(c, `semente: ${m}` + (c ? "" : ` (${r ? r.status + " " + (r.codigo || "") + " " + (r.mensagem || r.detail || "") : "sem resposta"})`));
  if (!c) { console.log(`${falhas} falha(s)`); process.exit(1); } };
const cadastro = await api("/api/cadastro", { usuario: "comb" + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123", termo: true });
const { token } = cadastro;
semente(Boolean(token), "conta nova com o termo de conduta aceito no cadastro", cadastro);
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
semente(Boolean(ficha.id), "herói criado", ficha);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
// Fora de combate: o Farol, a primeira missão do herói novo (a única aberta antes da Guilda), com a abertura narrada.
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
semente(saga.status === 200 && saga.roteiroId === "farol-de-vespera", "o Farol abre para o herói novo", saga);
const abertura = await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
semente(abertura.status === 200, "a abertura do Farol é narrada (termo aceito)", abertura);
// O portão é do servidor: sem a primeira missão concluída, a Prova não abre.
const cedo = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
semente(cedo.status === 409 && cedo.codigo === "rank_insuficiente", "antes de concluir o Farol, a Prova fica no portão de rank", cedo);
// Conclusão do Farol (padrão de checar-aventuras.mjs): o narrador falso não fecha missão, então o contador que o motor
// grava ao concluir (conclusoesXp, lido por app/guilda.descobriu_guilda) entra direto no banco do servidor local.
execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1] + " (use o mesmo DATABASE_PATH do servidor)")
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
ficha["conclusoesXp"] = {"farol-de-vespera": 1}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, BANCO, ficha.id], { stdio: "inherit" });
// Prova da Guilda até a luta com o Boneco de Aferição: chegada, teste de atributo e o combate começa.
const prova = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
semente(prova.status === 200 && Boolean(prova.id), "com o Farol concluído, a Prova da Guilda abre", prova);
const turno = (texto) => api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, token);
for (const texto of [null, "Cumprimento Quitéria e olho o quadro de contratos.", "Faço a tentativa com cuidado."]) {
  const r = await turno(texto);
  semente(r.status === 200, `turno da Prova narrado: ${texto || "abertura"}`, r);
}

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
    // Combate ativo (a caixa sem [hidden]) e, fora do teclado, À VISTA: com a mesa atrás do saguão, isto falha.
    combate: Boolean(document.querySelector("#cena-combate:not([hidden])")),
    combateVisivel: Boolean(document.querySelector("#cena-combate:not([hidden])")?.checkVisibility()),
    teclado: "teclado" in document.body.dataset,
    mesa: Boolean(document.querySelector("#jogo")?.checkVisibility()) && !document.querySelector("#lobby")?.checkVisibility(),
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
    await p.goto(BASE + "/");
    // A entrada termina pousando no saguão (app.js::abrirJogo chama mostrarLobby() por último, depois de várias chamadas
    // à API). Abrir a missão antes disso deixava o saguão cobrir a mesa logo depois (corrida vista em 1440×900, 22/12).
    await p.locator("#lobby").waitFor({ timeout: 10000 }).catch(() => {});
    await p.evaluate((id) => abrirSaga(id), estado.startsWith("combate") ? prova.id : saga.id);
    await p.waitForFunction(() => document.querySelector("#jogo")?.checkVisibility(), null, { timeout: 8000 }).catch(() => {});
    await p.waitForTimeout(1800);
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
    ok(m.mesa, `${nome} a mesa da missão está aberta (não o saguão)`);
    if (estado === "combate") ok(m.combate && m.combateVisivel, `${nome} em combate com o Boneco de Aferição, caixa de combate à vista`);
    // Com o teclado aberto, o jogo esconde a caixa de combate de propósito (ux.css, body[data-teclado]: só narração e
    // ação). Aqui vale: o combate segue ativo e o jogo percebeu o teclado.
    if (estado === "combate-teclado") ok(m.combate && m.teclado, `${nome} em combate com o Boneco de Aferição, teclado percebido (caixa recolhida)`);
    // Fase 2, item 14: no notebook (~1366×768) a caixa de combate fica compacta e a narração tem espaço.
    if (estado === "combate" && !celular && h <= 800) ok(m.combateAlto <= h * 0.2 && m.logAlto >= h * 0.3,
      `${nome} caixa de combate compacta (${m.combateAlto} px) e narração com ${m.logAlto} px`);
    if (estado === "fora-teclado") ok(m.teclado, `${nome} o jogo percebeu o teclado aberto`);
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
