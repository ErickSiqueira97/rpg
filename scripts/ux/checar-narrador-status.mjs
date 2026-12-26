// Status do narrador e caixa de narração durante o turno (frente narrador-status, QA do Erick de 22/12 04:09).
// O print mostrava, ao mesmo tempo: "O narrador está escrevendo…" no topo, "O narrador está pensando…" mais abaixo,
// "O narrador perdeu o fio e recomeça" e uma caixa de narração vazia e gigante. Este checador abre a missão solo
// e PROVA, em cada estado do turno, que:
//   1. aparece UM status do narrador por vez (nunca dois empilhados), e ele diz o estado real do turno
//      (pensando → escrevendo → texto); quando a troca acontece de verdade, o rascunho sai e entra o estado de
//      recuperação (cartão 290, parte 2): pulso + "O narrador está pensando…", distinto da prosa e da espera comum,
//      sem o aviso antigo "perdeu o fio" — e ele some quando a cena nova chega;
//   2. a caixa de narração não reserva altura vazia: o espaço sem texto dentro da moldura fica abaixo de um teto.
// O turno não vai ao servidor: o fetch do POST /turnos devolve um fluxo SSE controlado pelo checador, então cada
// estado (antes do primeiro evento, "pensando" do árbitro, "pensando" do narrador, "troca" com rascunho, tokens,
// "done") é medido com calma. Roda a abertura (log vazio) e um turno comum, nos 3 tamanhos da casa.
//   DATABASE_PATH=/tmp/rpg-narr/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-narrador-status.mjs [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/narrador-status";
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];
// Espaço vazio tolerado dentro da moldura (px): uma "altura de espera discreta", não meia tela.
const VAZIO_MAX = 160;
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) },
    signal: AbortSignal.timeout(30000) });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// Conta nova com herói e duas missões: uma ainda sem abertura (log vazio) e outra já aberta (turno comum).
async function semear() {
  const usuario = "ns" + Date.now().toString(36);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  const termo = await api("/api/termo");
  await api("/api/eu/termo", { versao: termo.versao }, token);
  const ficha = await api("/api/personagens", { nome: "Ilsa Brandão", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  ok(!!token && !!ficha.id && !!saga.id, "conta, herói e missão semeados");
  return { token, saga: saga.id };
}

// Roda na página: troca o fetch do POST /turnos por um fluxo que o checador alimenta evento a evento.
function instalarFluxoControlado() {
  const original = window.fetch;
  window.__fluxo = null;
  window.fetch = (url, opcoes = {}) => {
    if (!/\/turnos$/.test(String(url)) || (opcoes.method || "GET") !== "POST") return original(url, opcoes);
    let controle;
    const corpo = new ReadableStream({ start(c) { controle = c; } });
    const cod = new TextEncoder();
    window.__fluxo = {
      evento: (nome, dados) => controle.enqueue(cod.encode(`event: ${nome}\ndata: ${JSON.stringify(dados)}\n\n`)),
      fim: () => controle.close(),
    };
    return Promise.resolve(new Response(corpo, { headers: { "content-type": "text/event-stream" } }));
  };
}

// Roda na página: os status do narrador VISÍVEIS agora e a medida da caixa de narração.
function medir() {
  const visivel = (el) => {
    if (!el || !el.isConnected) return false;
    for (let e = el; e; e = e.parentElement) {
      if (e.hidden) return false;
      const s = getComputedStyle(e);
      if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0) return false;
    }
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
  };
  // Qualquer folha de texto visível que fale do trabalho do narrador (pensando, escrevendo, perdeu o fio, espera o lance).
  const padrao = /narrador (está pensando|está escrevendo|perdeu o fio|espera o seu lance)/i;
  const status = [];
  for (const el of document.querySelectorAll("body *")) {
    if (el.children.length && [...el.children].some((f) => padrao.test(f.textContent))) continue;
    if (!padrao.test(el.textContent) || !visivel(el)) continue;
    status.push({ onde: el.id ? "#" + el.id : (el.closest("[id]") ? "#" + el.closest("[id]").id + " ." + (el.className || el.tagName.toLowerCase()) : el.tagName), texto: el.textContent.trim().slice(0, 80) });
  }
  const moldura = document.querySelector("#jogo .log-moldura");
  const log = document.querySelector("#log");
  const cs = getComputedStyle(log);
  const interno = log.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
  // Altura do que está escrito: do topo do primeiro filho ao pé do último (com as margens de dentro).
  const filhos = [...log.children].filter((f) => getComputedStyle(f).display !== "none");
  let conteudo = 0;
  if (filhos.length) {
    // A margem de cima do primeiro filho é a âncora (margin-top: auto), não texto: fica de fora.
    const topo = filhos[0].getBoundingClientRect().top;
    const ultimo = filhos[filhos.length - 1];
    const pe = ultimo.getBoundingClientRect().bottom + parseFloat(getComputedStyle(ultimo).marginBottom || 0);
    conteudo = Math.max(0, pe - topo);
  }
  // Se o texto rola por dentro, não há vazio.
  const vazio = log.scrollHeight > log.clientHeight + 1 ? 0 : Math.max(0, Math.round(interno - conteudo));
  return { status, moldura: Math.round(moldura.getBoundingClientRect().height), conteudo: Math.round(conteudo), vazio,
    agir: visivel(document.querySelector("#acao button[type=submit]")) };
}

async function conferir(p, rotulo, esperado) {
  await p.waitForTimeout(250);
  const m = await p.evaluate(medir);
  const textos = m.status.map((s) => `${s.onde}: "${s.texto}"`).join(" | ") || "nenhum";
  ok(m.status.length === 1, `${rotulo}: ${m.status.length} status do narrador visível(is) — ${textos}`);
  if (esperado) ok(m.status.length >= 1 && esperado.test(m.status[0].texto), `${rotulo}: o status diz o estado real (${esperado})`);
  ok(m.vazio <= VAZIO_MAX, `${rotulo}: caixa sem altura vazia gigante (moldura ${m.moldura}px, texto ${m.conteudo}px, vazio ${m.vazio}px ≤ ${VAZIO_MAX})`);
  ok(m.agir, `${rotulo}: "Agir" segue à vista`);
  return m;
}
async function conferirFim(p, rotulo) {
  await p.waitForTimeout(400);
  const m = await p.evaluate(medir);
  ok(m.status.length === 0, `${rotulo}: depois do "done" nenhum status do narrador fica na tela (${m.status.map((s) => s.texto).join(" | ") || "nenhum"})`);
  ok(m.vazio <= VAZIO_MAX, `${rotulo}: depois do "done" a caixa acompanha o texto (vazio ${m.vazio}px)`);
}

const seed = await semear();
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = `${w}×${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("rpgTutorialVisto", "1"); }, seed.token);
  await ctx.addInitScript(instalarFluxoControlado);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(600); }
  // O saguão termina de carregar sozinho depois do goto; a missão é aberta (de novo, se preciso) até ficar à vista.
  for (let i = 0; i < 4 && await p.$("#jogo[hidden]"); i++) {
    await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500);
  }
  ok(!(await p.$("#jogo[hidden]")), `${tam}: missão solo aberta`);
  for (const sel of ["#dicas-primeiro-turno-ok", "#tutorial-dica-pular"]) { const x = await p.$(sel + ":visible"); if (x) await x.click().catch(() => {}); }

  // ---- 1. Abertura com o log vazio (o caso da caixa vazia gigante).
  await p.evaluate(() => { document.querySelector("#log").replaceChildren(); });
  const abrindo = p.evaluate(() => envioDeAcao.enviar({ abertura: true }));
  await p.waitForFunction(() => window.__fluxo);
  await conferir(p, `${tam} abertura, antes do 1º evento`, /pensando/i);
  await p.screenshot({ path: `${out}/abertura-espera-${w}.png` });
  await p.evaluate(() => window.__fluxo.evento("pensando", { etapa: "narrador", texto: "O narrador está escrevendo…" }));
  await conferir(p, `${tam} abertura, narrador escrevendo`, /escrevendo/i);
  await p.evaluate(() => { const f = window.__fluxo; f.evento("token", { texto: "A névoa cobre o cais. " }); f.evento("done", { narrativa: "A névoa cobre o cais.", mundo: mundoAtual }); f.fim(); });
  await abrindo;
  await conferirFim(p, `${tam} abertura`);

  // ---- 2. Turno comum, com a troca de modelo no meio (volta a espera comum, cartão 293).
  await p.fill("#texto", "Olho em volta do cais.");
  await p.click("#acao button[type=submit]");
  await p.waitForFunction(() => window.__fluxo && document.querySelector("#log .lance[data-estado=pendente]"));
  await conferir(p, `${tam} turno, antes do 1º evento`, /pensando/i);
  await p.screenshot({ path: `${out}/turno-espera-${w}.png` });
  await p.evaluate(() => window.__fluxo.evento("pensando", { etapa: "arbitro", texto: "O narrador está pensando…" }));
  await conferir(p, `${tam} turno, árbitro pensando`, /pensando/i);
  await p.evaluate(() => window.__fluxo.evento("pensando", { etapa: "narrador", texto: "O narrador está escrevendo…" }));
  await conferir(p, `${tam} turno, narrador escrevendo`, /escrevendo/i);
  await p.screenshot({ path: `${out}/turno-escrevendo-${w}.png` });
  await p.evaluate(() => { window.__fluxo.evento("token", { texto: "Você olha o cais e " }); window.__fluxo.evento("troca", { rascunho: true }); });
  await conferir(p, `${tam} turno, troca de modelo com rascunho`, /^O narrador está pensando…$/);
  const rec = await p.evaluate(() => {
    const linha = document.querySelector("#log .lance[data-estado=pendente] .narrador-pensando");
    const pulso = linha && linha.querySelector(".pulso-narrador");
    const r = pulso && pulso.getBoundingClientRect();
    const sl = linha && getComputedStyle(linha);
    return { linha: Boolean(linha), pulso: Boolean(r && r.width > 0 && r.height > 0), anima: pulso ? getComputedStyle(pulso).animationName : "",
      italico: sl ? sl.fontStyle : "", borda: sl ? sl.borderTopStyle + "/" + sl.backgroundColor : "",
      rascunho: document.querySelector("#log").textContent.includes("Você olha o cais e"),
      aviso: /perdeu o fio/i.test(document.body.textContent) };
  });
  ok(rec.linha && rec.pulso, `${tam} recuperação: estado próprio com o pulso à vista`);
  ok(rec.anima === "pulso-narrador", `${tam} recuperação: o pulso anima (${rec.anima || "nenhuma"})`);
  ok(rec.italico === "normal", `${tam} recuperação: distinto da espera comum (texto reto, não itálico: ${rec.italico})`);
  ok(/^none\//.test(rec.borda) && /rgba\(0, 0, 0, 0\)|transparent/.test(rec.borda), `${tam} recuperação: plano, sem caixa (${rec.borda})`);
  ok(!rec.rascunho, `${tam} recuperação: o rascunho descartado saiu da tela`);
  ok(!rec.aviso, `${tam} recuperação: "perdeu o fio" não aparece em lugar nenhum`);
  await p.screenshot({ path: `${out}/turno-troca-${w}.png` });
  await p.click("#log .narrador-pensando");  // toque na própria linha (não acerta botão nenhum)
  ok(await p.evaluate(() => getComputedStyle(document.querySelector("#log .pulso-narrador")).animationName) === "none",
    `${tam} recuperação: um toque para o pulso`);
  await p.evaluate(() => window.__fluxo.evento("token", { texto: "Você olha o cais vazio. As tábuas rangem." }));
  await p.waitForTimeout(250);
  const comTexto = await p.evaluate(medir);
  ok(comTexto.status.length === 0, `${tam} turno, texto chegando: o texto é o sinal, nenhum status extra (${comTexto.status.map((s) => s.texto).join(" | ") || "nenhum"})`);
  ok(await p.evaluate(() => !document.querySelector("#log .narrador-pensando, #log .pulso-narrador")),
    `${tam} recuperação: a cena nova entra limpa (o estado e o pulso sumiram)`);
  await p.screenshot({ path: `${out}/turno-cena-nova-${w}.png` });
  await p.evaluate(() => { const f = window.__fluxo; f.evento("done", { narrativa: "Você olha o cais vazio. As tábuas rangem.", mundo: mundoAtual }); f.fim(); });
  await p.waitForFunction(() => !document.querySelector("#log .lance[data-estado=pendente]"));
  await conferirFim(p, `${tam} turno`);
  await p.screenshot({ path: `${out}/turno-fim-${w}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
