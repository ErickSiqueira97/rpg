// O topo com a foto do herói ativo (ordem do Erick, 21/12/2026, 22:15): o círculo do topo é o retrato
// do HERÓI ATIVO — a foto que o jogador subiu, a gravura da raça ou a inicial DO HERÓI (nunca a da
// conta) — e troca junto quando o jogador troca de herói na lista, sem recarregar a página. A linha
// "Jogando com …" saiu de Aventuras e o cartão de Treino não anuncia mais "Com <herói>".
// Em 360×640, 412×892 e 1440×900 (desktop), com três heróis na mesma conta:
//   A "Aline Topo" (humano, com foto enviada)      → o topo mostra a FOTO;
//   B "Bento Topo" (humano masculino, sem foto)    → o topo mostra a GRAVURA da raça;
//   C "Clara Topo" (humano feminino, sem foto)     → o topo mostra a gravura do OUTRO corpo.
// E uma conta sem nenhum herói → o círculo volta à inicial da CONTA. (A inicial DO HERÓI — herói sem
// foto e sem gravura — não nasce pela API: toda raça do catálogo tem gravura. Esse ramo é coberto
// pelo teste JS do ajudante, tests/js/retrato-topo.test.mjs.)
// Também confere: nome e nível do HUD acompanham cada troca; nenhum reload acontece (marca na janela);
// o menu da conta segue abrindo pelo círculo; Aventuras não tem #aventuras-heroi nem o texto "Jogando
// com"; #treino-heroi fica escondido com herói ativo.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-topo-heroi.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/topo-heroi";
const TELAS = [
  { w: 360, h: 640, rotulo: "360x640" },
  { w: 412, h: 892, rotulo: "412x892" },
  { w: 1440, h: 900, rotulo: "desktop" },
];
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const PNG_1PX = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token, bruto) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET",
    body: bruto ? corpo : corpo ? JSON.stringify(corpo) : undefined,
    headers: { ...(bruto ? { "content-type": "image/png" } : corpo ? { "content-type": "application/json" } : {}),
      ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// ------------------------------------------------------------------ semente
const usuario = "topo" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
ok(!!token, "conta criada");
async function criarHeroi(nome, extra) {
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante",
    conceito: "herói do checador do topo", atributos: ATRIBUTOS, ...extra }, token);
  ok(!!ficha.id, `herói ${nome} criado${ficha.id ? "" : " (" + (ficha.mensagem || "") + ")"}`);
  return ficha;
}
const heroiA = await criarHeroi("Aline Topo", { racaId: "humano", corpo: "masculino" });
const heroiB = await criarHeroi("Bento Topo", { racaId: "humano", corpo: "masculino" });
const heroiC = await criarHeroi("Clara Topo", { racaId: "humano", corpo: "feminino" });
const foto = await api(`/api/personagens/${heroiA.id}/retrato`, PNG_1PX, token, true);
ok(foto && foto.ficha && foto.ficha.retrato && foto.ficha.retrato.tipo === "upload",
  `foto enviada pro herói A (${foto && foto.ficha && foto.ficha.retrato ? foto.ficha.retrato.url : "sem retrato"})`);
const lista = await api("/api/personagens", null, token);
const daLista = (id) => (lista || []).find((f) => f.id === id) || {};
ok(daLista(heroiA.id).racaId === "humano" && daLista(heroiB.id).racaId === "humano", "raça dos heróis A e B é humano");
ok([heroiA, heroiB, heroiC].every((h) => !daLista(h.id).adormecido),
  "os três heróis estão ativos (o servidor precisa nascer com CHARACTERS_FREE=3)");

// ------------------------------------------------------------------ leitura do topo (roda na página)
function estadoTopo() {
  const caixa = document.querySelector("#avatar-conta");
  const imagens = [...document.querySelectorAll("#avatar-conta image")].map((i) => i.getAttribute("href") || i.dataset.href || "");
  return {
    nome: (document.querySelector("#hud-heroi-nome") || {}).textContent || "",
    nivel: (document.querySelector("#hud-heroi-nivel") || {}).textContent || "",
    comRetrato: caixa ? caixa.classList.contains("com-retrato") : false,
    texto: caixa ? caixa.textContent.trim() : "",
    foto: imagens.some((h) => h.startsWith("/api/retratos/")),
    gravura: imagens.some((h) => h.includes("/static/img/retratos/racas/humano-192")) || imagens.some((h) => h.includes("/static/img/retratos/racas/humano-384")),
    gravuraFeminina: imagens.some((h) => h.includes("/static/img/retratos/racas/humano-feminino")),
    marca: window.__marcaTopo || "",
  };
}
const ehFoto = (e) => e.comRetrato && e.foto && !e.gravura && !e.gravuraFeminina;
const ehGravura = (e) => e.comRetrato && e.gravura && !e.foto;
const ehGravuraFeminina = (e) => e.comRetrato && e.gravuraFeminina && !e.foto;

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const { w, h, rotulo } of TELAS) {
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelectorAll("#personagens .card-personagem").length >= 3, null, { timeout: 10000 });
  await p.evaluate(() => { window.__marcaTopo = "sem-reload"; });
  const trocar = async (heroi, nome) => {
    // No celular, tocar num nome abre a tela do herói e a lista some: voltar por "‹ Heróis" antes de trocar.
    const voltar = p.locator("#tela-herois[data-vista='heroi'] .hub-voltar");
    if (await voltar.isVisible().catch(() => false)) await voltar.click();
    await p.click(`#personagens .card-personagem[data-id="${heroi.id}"] .ficha-nome`);
    await p.waitForFunction((n) => (document.querySelector("#hud-heroi-nome") || {}).textContent === n, nome, { timeout: 8000 });
  };
  const esperarTopo = async (predicado, descricao) => {
    const limite = Date.now() + 8000;
    while (Date.now() < limite) {
      if (predicado(await p.evaluate(estadoTopo))) return true;
      await p.waitForTimeout(200);
    }
    console.log("      (topo não chegou ao estado esperado: " + descricao + ")");
    return false;
  };

  await trocar(heroiA, "Aline Topo");
  ok(await esperarTopo(ehFoto, "foto do herói A"), `${rotulo}: com o herói A ativo, o topo mostra a FOTO dele`);
  let e = await p.evaluate(estadoTopo);
  ok(e.nome === "Aline Topo" && /nv 1/.test(e.nivel), `${rotulo}: HUD com nome e nível do herói A (${e.nome} ${e.nivel})`);
  await p.screenshot({ path: `${out}/topo-foto-${rotulo}.png`, clip: { x: 0, y: 0, width: w, height: 90 } });

  await trocar(heroiB, "Bento Topo");
  ok(await esperarTopo(ehGravura, "gravura do herói B"), `${rotulo}: trocou pro herói B, o topo mostra a GRAVURA da raça dele`);
  e = await p.evaluate(estadoTopo);
  ok(e.nome === "Bento Topo", `${rotulo}: HUD acompanhou a troca (nome do herói B)`);

  await trocar(heroiC, "Clara Topo");
  ok(await esperarTopo(ehGravuraFeminina, "gravura feminina da herói C"), `${rotulo}: trocou pra herói C, o topo mostra a gravura do corpo DELA (humano-feminino)`);
  e = await p.evaluate(estadoTopo);
  ok(e.nome === "Clara Topo" && e.marca === "sem-reload", `${rotulo}: HUD acompanhou a troca e nenhuma troca recarregou a página`);

  await trocar(heroiA, "Aline Topo");
  ok(await esperarTopo(ehFoto, "foto do herói A de volta"), `${rotulo}: voltou pro herói A, a foto voltou junto`);

  // O menu da conta continua no círculo.
  await p.click("#menu-conta > summary");
  await p.waitForTimeout(300);
  const menu = await p.evaluate(() => {
    const m = document.querySelector("#menu-conta");
    const lista = document.querySelector(".menu-conta-lista");
    return { aberto: !!m && m.open, visivel: !!lista && lista.checkVisibility(),
      nome: (document.querySelector("#menu-conta-nome") || {}).textContent || "",
      texto: lista ? lista.textContent : "" };
  });
  ok(menu.aberto && menu.visivel && menu.nome === usuario && menu.texto.includes("Sair"),
    `${rotulo}: o menu da conta abre pelo círculo (conta ${menu.nome})`);
  await p.click("#menu-conta > summary");

  // Aventuras sem a linha "Jogando com".
  await p.click('[data-tela="aventuras"]');
  await p.waitForTimeout(1500);
  const aventuras = await p.evaluate(() => ({ elemento: !!document.querySelector("#aventuras-heroi"),
    texto: (document.querySelector("#tela-aventuras") || document.body).textContent.includes("Jogando com") }));
  ok(!aventuras.elemento && !aventuras.texto, `${rotulo}: Aventuras sem a linha "Jogando com"`);
  await p.screenshot({ path: `${out}/aventuras-sem-linha-${rotulo}.png` });

  // Treino sem anunciar o herói.
  await p.click('[data-tela="duelos"]');
  await p.waitForTimeout(1200);
  const treino = await p.evaluate(() => { const t = document.querySelector("#treino-heroi");
    return { existe: !!t, escondido: !!t && (t.hidden || !t.checkVisibility()), texto: t ? t.textContent.trim() : "" }; });
  ok(treino.existe && treino.escondido && !/Com .+/.test(treino.texto),
    `${rotulo}: o cartão de Treino não anuncia "Com <herói>" (escondido com herói ativo)`);
  await ctx.close();
}

// Conta sem nenhum herói: o círculo volta à inicial da conta (não há herói para mostrar).
{
  const usuario2 = "vazia" + Date.now().toString(36);
  const { token: token2 } = await api("/api/cadastro", { usuario: usuario2, senha: "senha-de-teste-123", termo: true });
  const ctx = await b.newContext({ viewport: { width: 412, height: 892 }, isMobile: true, hasTouch: true });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token2);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  await p.waitForTimeout(2500);
  const e = await p.evaluate(estadoTopo);
  ok(!e.comRetrato && !e.foto && e.texto === usuario2.charAt(0).toUpperCase(),
    `sem herói: o círculo mostra a inicial da conta ("${e.texto}")`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
