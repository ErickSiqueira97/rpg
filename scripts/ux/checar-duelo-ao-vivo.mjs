// Fase 4 (T): um duelo amistoso inteiro jogado no navegador por duas contas, A no celular (375×812) e B no
// computador (1280×800). A desafia B pelo formulário, B aceita na lista, e cada um joga na sua vez até o fim.
// Confere a cada turno: só quem tem a vez vê o campo de jogada, o placar dos dois lados mostra a mesma vida,
// a vez passa para o outro sem recarregar a página (a tela espia o duelo), e no fim um vê Vitória e o outro
// Derrota. Falha também com erro de JavaScript ou rolagem para o lado.
//   DATABASE_PATH=/tmp/rpg-duelo.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-duelo-ao-vivo.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/duelo-ao-vivo";
fs.mkdirSync(out, { recursive: true });
// Espera pela condição, não pelo relógio (fase checadores-espera): prazo generoso que só pesa quando algo está errado;
// estourado, o roteiro segue e a asserção de sempre decide.
const PRAZO = 45000;
const PASSOS = PRAZO / 500;  // laços que espiam a cada 500 ms
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
const montado = () => document.querySelector("#lobby")?.hidden === false;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(prefixo, heroi, classe) {
  const usuario = prefixo + Date.now().toString(36).slice(-5);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: classe, conceito: "duela pelo farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}
const A = await conta("duelA", "Taro", "Errante");
const B = await conta("duelB", "Iara", "Errante");
ok(A.token && B.token && A.ficha && B.ficha, `duas contas com herói (${A.usuario} e ${B.usuario})`);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function abrir(c, w, h) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, c.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  p.on("dialog", (d) => d.dismiss());
  // Sem esperar o "load" (todas as artes); pronto é o jogo montado e a aba Duelos à mostra.
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO }); await esperar(p, montado);
  await p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
  await esperar(p, () => document.querySelector("#desafio-form")?.checkVisibility());
  return { ctx, p, erros, ...c };
}
const pa = await abrir(A, 375, 812);
const pb = await abrir(B, 1280, 800);

// A desafia B pelo formulário.
// Grade de cartões dos Duelos (#385): o formulário mora no cartão Desafiar, que nasce fechado
// (corpo inert+hidden) — abrir o cartão antes de preencher, como o jogador faz.
await pa.p.locator("#duelo-modo-amistoso").click();
await pa.p.waitForSelector("#desafio-nome >> visible=true");
await pa.p.fill("#desafio-nome", B.usuario);
await pa.p.evaluate(() => document.querySelector("#desafio-form").requestSubmit());
// O convite chega pelo servidor: espia a lista de B até ele aparecer (ou o prazo acabar).
let convite;
for (let t = 0; t < PASSOS && !convite; t++) {
  const lista = await api("/api/duelos", null, B.token);
  convite = (lista.duelos || lista).find?.((d) => d.estado === "convite");
  if (!convite) await pa.p.waitForTimeout(500);
}
ok(Boolean(convite), "o desafio feito pela tela chega como convite para B");

// B vê o convite (a lista recarrega ao abrir a aba) e aceita.
await pb.p.evaluate(() => document.querySelector("#tela-tab-herois")?.click()); await pb.p.waitForTimeout(400);
await pb.p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
await esperar(pb.p, () => [...document.querySelectorAll("button.botao-selo")].some((e) => /Aceitar/.test(e.textContent) && e.checkVisibility()));
const aceitar = pb.p.locator("button.botao-selo", { hasText: "Aceitar" }).first();
ok(await aceitar.isVisible(), "B vê o botão Aceitar na tela de duelos");
await aceitar.click(); await esperar(pb.p, () => document.querySelector("#duelo")?.checkVisibility());
ok(await pb.p.locator("#duelo").isVisible(), "aceitar abre a tela do duelo para B");

// A abre o duelo pela lista (Sua vez e convites / Seus duelos).
await pa.p.evaluate(() => document.querySelector("#tela-tab-herois")?.click()); await pa.p.waitForTimeout(400);
await pa.p.evaluate(() => document.querySelector("#tela-tab-duelos")?.click());
// A lista recarrega ao abrir a aba; a velha (o convite "Aguardando aceitar") já está à mostra, então a condição é o
// botão de abrir o duelo ativo, que só existe na lista nova.
await esperar(pa.p, () => [...document.querySelectorAll("#duelos-agora-lista button, #duelos-lista button")]
  .some((e) => /Abrir|Jogar|Continuar|Ver/.test(e.textContent) && e.checkVisibility()));
const abrirA = pa.p.locator("#duelos-agora-lista button, #duelos-lista button", { hasText: /Abrir|Jogar|Continuar|Ver/ }).first();
if (await abrirA.isVisible().catch(() => false)) await abrirA.click();
else await pa.p.evaluate(() => document.querySelector("#duelos-agora-lista li, #duelos-lista li")?.click());
await esperar(pa.p, () => document.querySelector("#duelo")?.checkVisibility());
ok(await pa.p.locator("#duelo").isVisible(), "A abre o duelo pela lista");
// O título do confronto tem linha própria (22/12): nos dois lados, da largura do cabeçalho e numa linha só.
for (const [quem, x] of [["celular", pa], ["computador", pb]]) {
  await x.p.evaluate(() => {
    const tocar = window.rpgTom;
    window.trocas = 0;
    window.rpgTom = (nome) => {
      if (nome === "turno") window.trocas++;
      return tocar(nome);
    };
  });
  const t = await x.p.evaluate(() => { const h = document.querySelector("#duelo-titulo"); return { l: h.clientWidth, topo: h.parentElement.clientWidth, alt: h.clientHeight, fonte: parseFloat(getComputedStyle(h).fontSize), texto: h.textContent }; });
  ok(t.l >= t.topo * 0.95 && t.alt < t.fonte * 1.8 && t.texto.includes(" × "), `no ${quem}, "${t.texto}" numa linha só, da largura do cabeçalho (${t.l} de ${t.topo} px, ${t.alt} px de altura)`);
}

const estado = async (x) => x.p.evaluate(() => ({
  tempo: document.querySelector("#duelo-placar [role=timer]")?.textContent,
  lado: document.querySelector(".placar-centro")?.dataset.vez,
  trocas: window.trocas,
  acao: !document.querySelector("#duelo-acao").hidden,
  vidas: [...document.querySelectorAll("#duelo-placar .placar-lado")].map((l) => ({ voce: l.dataset.voce === "true", pv: l.querySelector(".placar-pv strong")?.textContent })),
  fim: !document.querySelector("#duelo-fim").hidden ? document.querySelector("#duelo-fim-texto").textContent : "",
  largura: document.documentElement.scrollWidth, janela: innerWidth,
}));
let vezAnterior, trocas = 0;
let lances = 0, turnos = 0, encerrado = false, vezErrada = 0, placarDiferente = 0, vazou = 0;
for (; turnos < 60 && !encerrado; turnos++) {
  // Espera a vez de alguém aparecer na tela (a tela espia a cada 2,5 s; o laço, até o PRAZO).
  let ea, eb;
  for (let t = 0; t < PASSOS; t++) {
    [ea, eb] = await Promise.all([estado(pa), estado(pb)]);
    if (ea.fim && eb.fim) { encerrado = true; break; }
    if (ea.acao !== eb.acao) break;
    await pa.p.waitForTimeout(500);
  }
  if (encerrado) break;
  if (ea.acao === eb.acao) { vezErrada++; console.log(`  turno ${turnos}: vez indefinida (A ${ea.acao}, B ${eb.acao})`); break; }
  // Enquanto os dados do outro rolam na mesa, o placar segura a vida de antes do turno (de propósito):
  // a comparação espera a encenação acabar, até o PRAZO.
  const pv = (e, voce) => e.vidas.find((v) => v.voce === voce)?.pv;
  const iguais = (x, y) => pv(x, true) === pv(y, false) && pv(x, false) === pv(y, true);
  for (let t = 0; t < PASSOS && !iguais(ea, eb); t++) { await pa.p.waitForTimeout(500); [ea, eb] = await Promise.all([estado(pa), estado(pb)]); }
  if (!iguais(ea, eb)) { placarDiferente++; console.log(`  turno ${turnos + 1}: A vê ${JSON.stringify(ea.vidas)}, B vê ${JSON.stringify(eb.vidas)}`); }
  if (ea.largura > ea.janela + 1 || eb.largura > eb.janela + 1) vazou++;
  // Uma jogada pode manter a vez, por exemplo ao oferecer Inspiração.
  if (vezAnterior !== undefined && ea.acao !== vezAnterior) trocas++;
  vezAnterior = ea.acao;
  for (const e of [ea, eb]) {
    ok(/^\d\d:\d\d:\d\d$/.test(e.tempo) && e.lado === (e.acao ? "esquerda" : "direita"),
      `turno ${turnos + 1}: prazo ${e.tempo} com destaque do lado certo`);
    ok(e.trocas === trocas, `um som por troca de vez (${e.trocas} em ${trocas})`);
  }
  const quem = ea.acao ? pa : pb;
  await quem.p.fill("#duelo-texto", "Ataco com a espada, mirando a guarda aberta.");
  await quem.p.evaluate(() => document.querySelector("#duelo-acao").requestSubmit());
  // No computador a mesa espera o toque em "Lançar o d20" (no celular os dados caem sozinhos).
  let pronto = false;
  for (let t = 0; t < PASSOS && !pronto; t++) {
    await quem.p.waitForTimeout(500);
    const lancar = quem.p.locator("button", { hasText: /^Lançar (o|os)/ }).first();
    if (await lancar.isVisible().catch(() => false)) { await lancar.click().catch(() => {}); lances++; }
    pronto = await quem.p.evaluate(() => !document.querySelector("#duelo-acao button[type=submit]")?.disabled);
  }
  ok(pronto || turnos > 0, `turno ${turnos + 1}: a jogada termina (o botão de enviar volta)`);
  await quem.p.waitForTimeout(300);
}
let [fa, fb] = [await estado(pa), await estado(pb)];
// No fim, depois da última encenação, os dois placares mostram a mesma vida e o derrotado com 0 PV.
const fimIgual = () => JSON.stringify(fa.vidas.map((v) => v.pv).sort()) === JSON.stringify(fb.vidas.map((v) => v.pv).sort()) && fa.vidas.some((v) => v.pv === "0");
for (let t = 0; t < PASSOS && !fimIgual(); t++) { await pa.p.waitForTimeout(500); [fa, fb] = [await estado(pa), await estado(pb)]; }
ok(fa.trocas === trocas && fb.trocas === trocas, "encerrar o duelo não toca o som de troca");
ok(!fa.tempo && !fb.tempo, "o prazo some no fim do duelo");
ok(fimIgual(), `no fim os dois placares batem e o derrotado está com 0 PV (A ${JSON.stringify(fa.vidas)} · B ${JSON.stringify(fb.vidas)})`);
ok(encerrado, `o duelo termina na tela dos dois (${turnos} jogadas, ${lances} toques em Lançar no computador)`);
ok(!vezErrada, "a cada turno exatamente um dos dois tem o campo de jogada");
ok(!placarDiferente, "os dois placares mostram a mesma vida em todo turno");
ok(!vazou, "nada vaza para o lado no celular nem no computador");
ok((/Vitória/.test(fa.fim) && /Derrota/.test(fb.fim)) || (/Derrota/.test(fa.fim) && /Vitória/.test(fb.fim)), `um vê Vitória e o outro Derrota (A: "${fa.fim}" · B: "${fb.fim}")`);
ok(!pa.erros.length && !pb.erros.length, `sem erro de JavaScript${pa.erros.length + pb.erros.length ? " (" + [...pa.erros, ...pb.erros].slice(0, 3).join(" | ") + ")" : ""}`);
await pa.p.screenshot({ path: `${out}/fim-A-375.png` }); await pb.p.screenshot({ path: `${out}/fim-B-1280.png` });
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
