// Cartão 447 (trio QA, 01/01): um participante ficava no saguão com a mesa já jogando (Resgate da Ré, Contenção,
// Resgate, Cicatriz Ato II). A virada saguão→partida vinha no fim do renderizar (static/grupo.js), depois de blocos que
// podiam quebrar com o payload daquele assento, e o polling engolia o erro. Três mesas, cada cliente num tamanho de tela
// (360×640, 412×892 e 1366×768), o anfitrião inicia pela API e o cliente só descobre pelo polling:
//   1) três clientes: TODOS terminam na partida (#grupo-partida à vista, #grupo-preparo escondido);
//   2) um cliente com o HUD sabotado a lançar erro (window.rpgCarregarHudMissao): ele vira para a partida mesmo assim, e
//      o erro fica no console com o nome do bloco — é a regressão direta do defeito;
//   3) um cliente com a aba oculta no início: segue no saguão enquanto oculto e, ao voltar, consulta na hora e cai na
//      partida (sem esperar o ciclo de 3 s).
// GRUPO_JS=<caminho> serve outro static/grupo.js no lugar (a prova: o da main reprova a mesa 2 e a mesa 3).
//   DATABASE_PATH=<…sqlite> RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=100 PORT=8765 python -m app.main
//   BASE=http://127.0.0.1:8765 NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-mesa-inicio.mjs [capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/mesa-inicio";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640], [412, 892], [1366, 768]];
const PRAZO = 45000;
const MISSAO = "farol-de-vespera";  // aberta a herói novo, mesa de 8
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const GRUPO_JS = process.env.GRUPO_JS ? fs.readFileSync(process.env.GRUPO_JS, "utf8") : null;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36).slice(-5);
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do cartão 447",
    atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, token);
  ok(Boolean(token && ficha.id), `semente: conta ${usuario} com ${nome}${ficha.id ? "" : " (" + (ficha.mensagem || "") + ")"}`);
  return { usuario, nome, token, ficha: ficha.id };
}

// Espera pela condição, nunca por relógio; estourado o prazo, segue e a asserção reprova.
const esperar = (p, condicao, arg, prazo = PRAZO) => p.waitForFunction(condicao, arg, { timeout: prazo, polling: 100 }).then(() => true, () => false);
const NO_SAGUAO = () => document.querySelector("#grupo-preparo")?.checkVisibility() === true;
const NA_PARTIDA = () => document.querySelector("#grupo-partida")?.checkVisibility() === true
  && document.querySelector("#grupo-preparo")?.checkVisibility() !== true && Boolean(document.querySelector("#grupo-partida #grupo-acao"));
const estado = (p) => p.evaluate(() => ({ saguao: document.querySelector("#grupo-preparo")?.checkVisibility() === true,
  partida: document.querySelector("#grupo-partida")?.checkVisibility() === true }));

const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const abertos = [];
async function cliente(quem, [w, h]) {
  const ctx = await navegador.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  if (GRUPO_JS) await ctx.route(/\/static\/grupo\.js/, (r) => r.fulfill({ body: GRUPO_JS, contentType: "text/javascript; charset=utf-8" }));
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, quem.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [], avisos = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => {
    if (m.type() === "warning") avisos.push(m.text());
    if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text());
  });
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO });
  await esperar(p, () => typeof window.rpgGrupo === "object" && document.querySelector("#lobby")?.hidden === false);
  const c = { quem, ctx, p, erros, avisos, tag: w + "x" + h };
  abertos.push(c);
  return c;
}
// A sala em lobby com todos sentados; cada cliente abre a mesa e espera o saguão.
async function sala(pessoas) {
  const [anf, ...resto] = pessoas;
  const criada = await api("/api/grupos", { historiaId: MISSAO, personagemId: anf.ficha, convidados: [] }, anf.token);
  await api(`/api/grupos/${criada.id}/aceitar`, { personagemId: anf.ficha }, anf.token);
  const { link } = await api(`/api/grupos/${criada.id}`, null, anf.token);
  for (const q of resto) {
    await api("/api/salas/entrar", { token: link }, q.token);
    await api(`/api/grupos/${criada.id}/aceitar`, { personagemId: q.ficha }, q.token);
  }
  return criada.id;
}
async function entrar(c, id) {
  await c.p.evaluate((id) => window.rpgGrupo.abrir(id), id);
  ok(await esperar(c.p, NO_SAGUAO), `${c.tag}: ${c.quem.nome} abre a mesa e espera no saguão`);
}
async function iniciar(anf, id) {
  const d = await api(`/api/grupos/${id}/iniciar`, {}, anf.token);
  ok(d.estado === "ativo", `o anfitrião inicia a mesa (${d.estado || d.mensagem})`);
}

// ------------------------------------------------------------------ 1) três clientes, todos na partida
{
  const gente = [await conta("i447a", "Taro"), await conta("i447b", "Rin"), await conta("i447c", "Kael")];
  const id = await sala(gente);
  const cs = [];
  for (let i = 0; i < gente.length; i += 1) cs.push(await cliente(gente[i], TELAS[i]));
  for (const c of cs) await entrar(c, id);
  await iniciar(gente[0], id);
  for (const c of cs) {
    ok(await esperar(c.p, NA_PARTIDA), `mesa 1, ${c.tag}: ${c.quem.nome} sai do saguão e cai na partida (${JSON.stringify(await estado(c.p))})`);
    await c.p.screenshot({ path: `${out}/mesa1-${c.tag}.png` });
  }
}

// ------------------------------------------------------------------ 2) um subsistema sabotado não prende o jogador
{
  const gente = [await conta("s447a", "Iza"), await conta("s447b", "Bambu")];
  const id = await sala(gente);
  const a = await cliente(gente[0], TELAS[2]);
  const b = await cliente(gente[1], TELAS[0]);
  for (const c of [a, b]) await entrar(c, id);
  // O HUD da partida lança erro em todo desenho com a mesa em jogo (no saguão ele não é chamado).
  await b.p.evaluate(() => { window.rpgCarregarHudMissao = () => { throw new Error("HUD sabotado (checador 447)"); }; });
  await iniciar(gente[0], id);
  ok(await esperar(a.p, NA_PARTIDA), `mesa 2, ${a.tag}: o cliente sem sabotagem cai na partida`);
  ok(await esperar(b.p, NA_PARTIDA), `mesa 2, ${b.tag}: com o HUD quebrado, ${b.quem.nome} cai na partida mesmo assim (${JSON.stringify(await estado(b.p))})`);
  const campo = await b.p.evaluate(() => Boolean(document.querySelector("#grupo-texto")?.checkVisibility()));
  ok(campo, `mesa 2, ${b.tag}: o campo da ação está à vista para quem teve o bloco quebrado`);
  await b.p.waitForTimeout(7000);  // dois ciclos do polling com o HUD quebrado (o re-sync por abrir entra aqui)
  ok((await estado(b.p)).partida, `mesa 2, ${b.tag}: segue na partida depois de ciclos seguidos com o bloco quebrado`);
  ok(b.avisos.some((t) => /bloco "HUD" falhou/.test(t)), `mesa 2, ${b.tag}: o erro vai para o console com o nome do bloco (${b.avisos.filter((t) => /Mesa:/.test(t)).length} aviso(s))`);
  await b.p.screenshot({ path: `${out}/mesa2-sabotada-${b.tag}.png` });
}

// ------------------------------------------------------------------ 3) aba oculta no início volta e reconcilia na hora
{
  const gente = [await conta("o447a", "Lis"), await conta("o447b", "Quati")];
  const id = await sala(gente);
  const a = await cliente(gente[0], TELAS[1]);
  const b = await cliente(gente[1], TELAS[2]);
  for (const c of [a, b]) await entrar(c, id);
  await b.p.evaluate(() => {
    window.__abaOculta = true;
    Object.defineProperty(document, "hidden", { configurable: true, get: () => window.__abaOculta });
    Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (window.__abaOculta ? "hidden" : "visible") });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await iniciar(gente[0], id);
  ok(await esperar(a.p, NA_PARTIDA), `mesa 3, ${a.tag}: o cliente à vista cai na partida`);
  await b.p.waitForTimeout(4000);
  ok((await estado(b.p)).saguao, `mesa 3, ${b.tag}: com a aba oculta, o polling espera (segue no saguão)`);
  // Volta ao primeiro plano: a consulta sai na hora, não no próximo ciclo de 3 s.
  const pedido = b.p.waitForRequest((r) => new RegExp("/api/grupos/" + id + "$").test(r.url()), { timeout: 3500 }).then(() => Date.now(), () => null);
  const voltou = Date.now();
  await b.p.evaluate(() => { window.__abaOculta = false; document.dispatchEvent(new Event("visibilitychange")); });
  const saiu = await pedido;
  ok(saiu !== null && saiu - voltou <= 1000, `mesa 3, ${b.tag}: ao voltar à aba a mesa consulta na hora (${saiu === null ? "sem consulta" : saiu - voltou + " ms"})`);
  ok(await esperar(b.p, NA_PARTIDA), `mesa 3, ${b.tag}: e cai na partida (${JSON.stringify(await estado(b.p))})`);
  await b.p.screenshot({ path: `${out}/mesa3-volta-${b.tag}.png` });
}

for (const c of abertos) {
  ok(c.erros.length === 0, `${c.tag}, ${c.quem.nome}: nenhum erro de JavaScript (${c.erros.slice(0, 3).join(" | ")})`);
  await c.ctx.close();
}
await navegador.close();
console.log(falhas ? `${falhas} FALHA(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
