// Cabeçalho da tela do duelo (relato do Samuel, 22/12): o título "KONG × FAUSTO LÚMEN" saía empilhado, uma letra por
// linha, espremido entre "Início" e os botões. Abre um duelo de verdade em 360×640, 412×892 e 1366×768 e troca só os
// nomes na resposta da API (o do relato, um curto contra um longo, dois no limite de 40 letras e palavra sem espaço).
// Confere: título em linha própria com a largura do cabeçalho, uma linha só, inteiro quando cabe, e com reticências em
// cada nome comprido quando não cabe (o "×" e os dois lados sempre à vista).
//   DATABASE_PATH=/tmp/rpg-cabecalho.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-duelo-cabecalho.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/duelo-cabecalho";
fs.mkdirSync(out, { recursive: true });
// Espera pela condição, não pelo relógio (fase checadores-espera), só no nascimento da página: prazo generoso que só
// pesa quando algo está errado; estourado, o roteiro segue e a asserção de sempre decide.
const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
const montado = () => Boolean(window.rpgDuelos) && document.querySelector("#lobby")?.hidden === false;
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(prefixo, heroi) {
  const usuario = prefixo + Date.now().toString(36).slice(-5);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "duela pelo farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}

const CASOS = [
  { id: "relato", nomes: ["KONG", "FAUSTO LÚMEN"], inteiro: true },
  { id: "curto-longo", nomes: ["KONG", "Fausto Lúmen da Casa Ponteiro do Poente"] },
  { id: "longos", nomes: ["Maria Aparecida dos Ventos do Horto Velho", "Fausto Lúmen da Casa Ponteiro do Poente"] },
  { id: "sem-espaco", nomes: ["W".repeat(40), "M".repeat(40)], cortado: true },
];
const VISTAS = [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]];

const A = await conta("cabA", "Kong");
const B = await conta("cabB", "Fausto");
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);
ok(Boolean(duelo.id), "duelo aberto entre as duas contas");

function medir() {
  const caixa = (e) => { const r = e.getBoundingClientRect(); return { x: r.left, d: r.right, y: r.top, b: r.bottom, l: r.width, h: r.height }; };
  const topo = document.querySelector("#duelo .topo");
  const h1 = document.querySelector("#duelo-titulo");
  const estilo = getComputedStyle(h1);
  // Texto medido solto, na mesma fonte: a largura que o título pede para caber inteiro.
  const largo = (texto) => { const s = document.createElement("span"); s.textContent = texto; s.style.cssText = `position:absolute;white-space:nowrap;visibility:hidden;font:${estilo.font};letter-spacing:${estilo.letterSpacing};text-transform:${estilo.textTransform}`; document.body.append(s); const l = s.getBoundingClientRect().width; s.remove(); return l; };
  const nomes = [...h1.querySelectorAll(".duelo-titulo-nome")].map((n) => ({ ...caixa(n), texto: n.textContent, pede: largo(n.textContent),
    corta: n.scrollWidth > n.clientWidth, reticencias: getComputedStyle(n).textOverflow === "ellipsis" && getComputedStyle(n).overflowX === "hidden" }));
  const vs = h1.querySelector(".duelo-titulo-vs");
  return { topo: caixa(topo), h1: caixa(h1), texto: h1.textContent, pede: largo(h1.textContent), linha: parseFloat(estilo.lineHeight) || parseFloat(estilo.fontSize) * 1.2,
    nomes, vs: vs && caixa(vs), vaza: document.documentElement.scrollWidth - innerWidth,
    linhaBotoes: ["#duelo-voltar", "#duelo-voz-alternar", "#duelo .ao-vivo", "#duelo-ficha"].map((s) => caixa(document.querySelector(s))),
    meta: caixa(document.querySelector("#duelo-meta")) };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all(VISTAS.map(async ([w, h]) => {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768, deviceScaleFactor: 2 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  let caso = CASOS[0];
  await p.route(`**/api/duelos/${duelo.id}`, async (rota) => {
    // A tela do duelo consulta o confronto sozinha: uma consulta pode estar no meio quando a página fecha (sob carga, aconteceu).
    try {
      const r = await rota.fetch();
      const d = await r.json();
      d.tipo = "ranqueado"; d.faixa = d.faixa || "1–4";
      d.lutadores.forEach((f, i) => { f.nome = caso.nomes[i]; });
      await rota.fulfill({ response: r, json: d });
    } catch { /* página fechada no meio da consulta: nada a trocar */ }
  });
  // Sem esperar o "load" (todas as artes); pronto é o jogo montado, com o lobby à mostra e o módulo dos duelos ligado.
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO }); await esperar(p, montado);
  for (caso of CASOS) {
    await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo.id);
    await p.waitForFunction((n) => document.querySelector("#duelo-titulo").textContent.includes(n), caso.nomes[1]);
    await p.evaluate(() => { scrollTo(0, 0); return document.fonts.ready; });
    const m = await p.evaluate(medir);
    const tag = `${w}×${h} ${caso.id}:`;
    ok(m.texto === caso.nomes.join(" × "), `${tag} o título guarda os dois nomes inteiros no texto`);
    ok(m.h1.l >= m.topo.l * 0.95, `${tag} título com a largura do cabeçalho (${Math.round(m.h1.l)} de ${Math.round(m.topo.l)} px)`);
    ok(m.h1.h <= m.linha * 1.5, `${tag} título numa linha só (${Math.round(m.h1.h)} px de altura, linha de ${Math.round(m.linha)})`);
    ok(m.linhaBotoes.every((q) => q.b <= m.h1.y + 1 || q.y >= m.h1.b - 1), `${tag} nenhum botão divide a linha com o título`);
    const meios = m.linhaBotoes.map((q) => (q.y + q.b) / 2);
    ok(Math.max(...meios) - Math.min(...meios) <= 2, `${tag} os botões ficam juntos numa linha`);
    ok(Math.abs(m.linhaBotoes[0].x - m.topo.x) <= 2 && Math.abs(m.linhaBotoes[3].d - m.topo.d) <= 2, `${tag} "Início" encosta à esquerda e "Ficha" à direita`);
    ok(m.meta.y >= m.h1.b - 1, `${tag} a linha do modo e da rodada vem logo abaixo do título`);
    ok(m.vaza <= 0, `${tag} nada vaza para o lado`);
    const cabe = m.pede <= m.h1.l;
    if (caso.inteiro) ok(cabe && m.nomes.length === 2 && m.nomes.every((n) => !n.corta && n.l >= n.pede - 1), `${tag} legível por inteiro (o texto pede ${Math.round(m.pede)} px)`);
    if (caso.cortado) ok(m.nomes.length === 2 && m.nomes.every((n) => n.corta), `${tag} os dois nomes encurtam`);
    ok(m.nomes.length === 2 && m.nomes.every((n) => (n.corta ? n.reticencias : n.l >= n.pede - 1)), `${tag} nome cortado sempre com reticências`);
    // O "×" e os dois lados à vista: nenhum nome vira coluna de uma letra, e só encurta quem passa da metade da linha.
    ok(m.vs && m.vs.x >= m.h1.x && m.vs.d <= m.h1.d && m.nomes.every((n) => n.l >= Math.min(n.pede - 1, m.h1.l * 0.35)), `${tag} o "×" e os dois nomes à vista (${m.nomes.map((n) => Math.round(n.l)).join(" e ")} px)`);
    // A captura é prova, não asserção: as 5 vistas em dobro de pixels disputam a máquina, então ela tem o PRAZO.
    await p.screenshot({ path: `${out}/${w}x${h}-${caso.id}.png`, timeout: PRAZO });
  }
  ok(!erros.length, `${w}×${h}: sem erro de JavaScript ${erros.slice(0, 2).join(" | ")}`);
  await p.unrouteAll({ behavior: "ignoreErrors" });
  await ctx.close();
}));
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
