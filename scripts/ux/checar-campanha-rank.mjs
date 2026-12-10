// Reteste de 10/12/2026: a trava de rank da Campanha. O cartão lê a Guilda resumida que o servidor manda em cada
// herói de GET /api/personagens (`guilda`: rank, semRank, criadoNaGuilda, heroiAntigo), a mesma conta de
// app/guilda.acesso. Em 360×740 e 1440×900:
//   1. herói criado na Guilda, sem rank: os 12 cartões "Bloqueada", com cadeado e "Rank X exigido", nenhum "Abrir
//      sala", e um aviso único "Faça a Prova da Guilda para liberar 12 campanhas" + "Ir à Prova";
//   2. o mesmo herói com a ficha no formato do staging (sem o bloco "guilda" dentro de `ficha`): continua travado;
//   3. herói antigo (sem criadoNaGuilda): tudo liberado, com "Abrir sala" e sem aviso (regra: herói antigo não perde
//      acesso; só os contratos da Guilda pedem rank);
//   4. herói com rank E (fez a Prova): o Corvo-Marinho (E) liberado; os de rank D para cima travados, sem aviso de Prova;
//   5. o servidor continua juiz: abrir sala sem rank dá 409 "rank_insuficiente" com "Esta campanha pede rank …".
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-campanha-rank.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/campanha-rank";
const TAMANHOS = [[360, 740], [1440, 900]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  let dados = {};
  try { dados = JSON.parse(texto); } catch { /* turno em fluxo */ }
  return { status: r.status, ...dados };
}
async function conta(prefixo) {
  const { token } = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e3), senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { token, ficha: f.id };
}

// 5. O servidor é o juiz.
const semRank = await conta("crk");
const lista = await api("/api/personagens", null, semRank.token);
const card = lista[0] || {}; // a lista chega como { status, 0: herói, ... }
ok(card.guilda && card.guilda.semRank === true && card.guilda.criadoNaGuilda === true && card.guilda.heroiAntigo === false,
  `GET /api/personagens traz a Guilda resumida: ${JSON.stringify(card.guilda)}`);
const { historias = [] } = await api("/api/grupos", null, semRank.token);
const corvo = historias.find((h) => h.rankMinimo === "E");
const recusa = await api("/api/grupos", { historiaId: corvo.id, personagemId: semRank.ficha, convidados: [] }, semRank.token);
ok(recusa.status === 409 && recusa.codigo === "rank_insuficiente" && /^Esta campanha pede rank E da Guilda do Arremate/.test(recusa.mensagem || ""),
  `servidor recusa a sala sem rank: ${recusa.status} ${recusa.codigo} "${recusa.mensagem}"`);

// 4. Herói que fez a Prova (rank E ou mais).
const comRank = await conta("crr");
const prova = await api("/api/sagas", { personagemId: comRank.ficha, roteiroId: "prova-da-guilda" }, comRank.token);
const turno = (texto) => api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, comRank.token);
await turno(null);
await turno("Cumprimento Quitéria e olho o quadro de contratos.");
await turno("Faço a tentativa com cuidado.");
for (let i = 0; i < 6; i++) {
  const r = await turno("Ataco o Boneco de Aferição com a espada.");
  if (r.mundo && r.mundo.progressoConclusao && r.mundo.progressoConclusao.provaCombate) break;
}
await turno("Levanto a viga e protejo o recruta primeiro.");
const g = await api(`/api/personagens/${comRank.ficha}/guilda`, null, comRank.token);
const rankDepois = g.rank;

// Na página: os cartões da Campanha e o aviso.
function lerCampanha() {
  const cartas = [...document.querySelectorAll("#grupo-catalogo .carta-carrossel")].map((c) => ({
    titulo: c.querySelector(".carta-titulo").textContent, status: c.dataset.status,
    botoes: [...c.querySelectorAll(".carta-acoes button")].map((x) => x.textContent),
    trava: (c.querySelector(".carta-trava-titulo") || {}).textContent || "", cadeado: !!c.querySelector(".carta-cadeado"),
  }));
  const a = document.querySelector("#tela-grupo .aviso-prova[data-de='grupo-catalogo']");
  return { cartas, aviso: a && a.checkVisibility() ? a.querySelector("p").textContent : "", avisos: document.querySelectorAll("#tela-grupo .aviso-prova").length };
}
const ORDEM = ["E", "D", "C", "B", "A", "S"];
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = `${w}x${h}`;
  const casos = [
    { nome: "sem rank (criado na Guilda)", token: semRank.token },
    // Formato do staging: a ficha sem o bloco "guilda"; o resumo do servidor basta.
    { nome: "sem rank, ficha sem o bloco guilda", token: semRank.token, mudar: (l) => l.map((f) => { const ficha = { ...f.ficha }; delete ficha.guilda; return { ...f, ficha }; }) },
    // Herói antigo: sem criadoNaGuilda, como os criados antes da Prova (ex.: 04/12).
    { nome: "herói antigo", token: semRank.token, mudar: (l) => l.map((f) => { const ficha = { ...f.ficha }; delete ficha.guilda;
      return { ...f, ficha, guilda: { rank: null, semRank: true, criadoNaGuilda: false, heroiAntigo: true } }; }) },
    { nome: `com rank ${rankDepois}`, token: comRank.token },
  ];
  for (const caso of casos) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (caso.mudar) await ctx.route(/\/api\/personagens$/, async (r) => {
      if (r.request().method() !== "GET") return r.continue();
      const resp = await r.fetch(); const corpo = await resp.json();
      await r.fulfill({ response: resp, json: Array.isArray(corpo) ? caso.mudar(corpo) : corpo });
    });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, caso.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    await p.evaluate(() => document.querySelector("#tela-tab-grupo").click());
    await p.waitForSelector("#grupo-catalogo .carta-carrossel"); await p.waitForTimeout(600);
    const m = await p.evaluate(lerCampanha);
    const nome = `${tam} ${caso.nome}:`;
    const bloqueadas = m.cartas.filter((c) => c.status === "bloqueada");
    if (caso.nome.startsWith("sem rank")) {
      ok(m.cartas.length === 12 && bloqueadas.length === 12, `${nome} ${bloqueadas.length}/${m.cartas.length} cartões bloqueados`);
      ok(bloqueadas.every((c) => c.cadeado && /^Rank [EDCBAS] exigido$/.test(c.trava) && !c.botoes.includes("Abrir sala") && !c.botoes.includes("Ir à Prova")),
        `${nome} cadeado + "Rank X exigido", sem "Abrir sala" nem botão no cartão`);
      ok(m.aviso === "Faça a Prova da Guilda para liberar 12 campanhas." && m.avisos === 1, `${nome} aviso único: "${m.aviso}"`);
    } else if (caso.nome === "herói antigo") {
      ok(bloqueadas.length === 0 && m.cartas.every((c) => c.botoes.includes("Abrir sala")), `${nome} tudo liberado, com "Abrir sala" (${m.cartas.length} cartões)`);
      ok(m.aviso === "", `${nome} sem aviso de Prova`);
    } else {
      const i = ORDEM.indexOf(rankDepois);
      ok(i >= 0, `${nome} rank depois da Prova: ${rankDepois}`);
      const erradas = m.cartas.filter((c) => {
        const h = historias.find((x) => x.titulo === c.titulo); if (!h) return false;
        const liberada = ORDEM.indexOf(h.rankMinimo) <= i;
        return liberada ? c.status === "bloqueada" : c.status !== "bloqueada" || c.botoes.includes("Abrir sala");
      });
      ok(erradas.length === 0, `${nome} até o rank ${rankDepois} liberado, acima travado${erradas.length ? " (erradas: " + erradas.map((c) => c.titulo).join(", ") + ")" : ""}`);
      ok(m.aviso === "", `${nome} sem aviso de Prova (o que falta é subir de rank)`);
    }
    await p.evaluate(() => document.querySelector("#tela-grupo").scrollIntoView({ block: "start" }));
    await p.screenshot({ path: `${out}/campanha-${caso.nome.replace(/[^a-z0-9]+/gi, "-")}-${tam}.png` });
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
