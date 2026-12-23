// UX5-01 (auditoria de UX de 09/12/2026): confere num Chrome de verdade, em 360×740, 390×844, 1440×900 e 1920×1080:
//   1. Saga e Aventuras vazias (conta sem herói): arte + frase + "Criar herói", que abre a criação.
//   2. Campanha com herói sem rank: nenhum cartão "Disponível" com "Abrir sala" que o servidor recusaria;
//      o Corvo-Marinho fica "Bloqueada", com cadeado e "Rank E exigido"; um aviso único no topo traz "Ir à Prova".
//   3. A linha de status não vaza: a mensagem da Campanha some ao trocar de aba e ao abrir a missão.
//   4. Aventuras vazia com herói: "Ver missões" abre Herói → Missão.
//   5. Loja → Visuais sem Diamantes: o botão é "Faltam N ◆" desligado; o Pro não promete "turnos sem teto".
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-ux5-bugs.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-bugs";
const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const conta = async (prefixo) => (await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123" })).token;
const heroi = (token) => api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 768;
  const abrir = async (token) => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1800);
    return { ctx, p };
  };
  const aba = (p, nome) => p.evaluate((n) => document.querySelector("#tela-tab-" + n).click(), nome).then(() => p.waitForTimeout(500));
  const vazio = (p, id) => p.evaluate((id) => { const c = document.querySelector(id); const b = c && c.querySelector("button");
    return { visivel: !!c && c.checkVisibility(), texto: c ? c.querySelector(".vazio-cta-texto").textContent : "", botao: b ? b.textContent : "",
      arte: !!(c && c.querySelector("img")) }; }, id);

  // 1. Conta sem herói.
  {
    const { ctx, p } = await abrir(await conta("u5v"));
    await aba(p, "saga");
    const s = await vazio(p, "#saga-vazia");
    ok(s.visivel && s.arte && s.texto === "Crie seu herói para começar a Saga." && s.botao === "Criar herói", `${tam} Saga sem herói: arte + "${s.texto}" + "${s.botao}"`);
    await p.screenshot({ path: `${out}/saga-vazia-${tam}.png` });
    await aba(p, "aventuras");
    const a = await vazio(p, "#aventuras-vazio");
    ok(a.visivel && a.arte && a.texto === "Nenhuma aventura ainda." && a.botao === "Criar herói", `${tam} Aventuras sem herói: "${a.texto}" + "${a.botao}"`);
    await p.screenshot({ path: `${out}/aventuras-vazia-${tam}.png` });
    await p.evaluate(() => document.querySelector("#aventuras-vazio button").click()); await p.waitForTimeout(600);
    ok(await p.evaluate(() => document.querySelector("#ficha-dialog, dialog[open]") && !!document.querySelector("dialog[open]")), `${tam} "Criar herói" abre a criação`);
    await ctx.close();
  }

  // 2–5. Conta com herói sem rank (criado já na Guilda).
  const token = await conta("u5h");
  await heroi(token);
  const { ctx, p } = await abrir(token);
  await aba(p, "aventuras");
  const a = await vazio(p, "#aventuras-vazio");
  ok(a.visivel && a.botao === "Ver missões", `${tam} Aventuras vazia com herói: "${a.botao}"`);
  await p.evaluate(() => document.querySelector("#aventuras-vazio button").click()); await p.waitForTimeout(800);
  ok(await p.evaluate(() => document.querySelector("#hub-painel-missao").checkVisibility()), `${tam} "Ver missões" abre Herói → Missão`);

  await aba(p, "grupo");
  await p.waitForSelector("#grupo-catalogo .carta-carrossel");
  const cartas = await p.evaluate(() => [...document.querySelectorAll("#grupo-catalogo .carta-carrossel")].map((c) => ({
    titulo: c.querySelector(".carta-titulo").textContent, status: c.dataset.status,
    botoes: [...c.querySelectorAll(".carta-acoes button")].map((x) => x.textContent),
    trava: (c.querySelector(".carta-trava-titulo") || {}).textContent || "", cadeado: !!c.querySelector(".carta-cadeado") })));
  ok(cartas.length > 0 && cartas.every((c) => c.status === "bloqueada" && !c.botoes.includes("Abrir sala")),
    `${tam} Campanha sem rank: ${cartas.length} cartões, todos bloqueados e sem "Abrir sala"`);
  const corvo = cartas.find((c) => /Corvo-Marinho/.test(c.titulo));
  ok(corvo && corvo.cadeado && corvo.trava === "Rank E exigido" && !corvo.botoes.includes("Ir à Prova"),
    `${tam} Corvo-Marinho: ${corvo && corvo.trava} · ${corvo && corvo.botoes.join(" + ")}`);
  // Reteste 10/12: um aviso só no topo, como na Missão.
  const aviso = await p.evaluate(() => { const a = document.querySelector("#tela-grupo .aviso-prova[data-de='grupo-catalogo']");
    return a && a.checkVisibility() ? { texto: a.querySelector("p").textContent, botao: a.querySelector("button").textContent } : null; });
  ok(aviso && /^Faça a Prova da Guilda para liberar \d+ campanhas?\.$/.test(aviso.texto) && aviso.botao === "Ir à Prova",
    `${tam} Campanha: aviso único "${aviso && aviso.texto}" + "${aviso && aviso.botao}"`);
  // Leva o Corvo-Marinho ao centro (bolinha) e tira o print.
  await p.evaluate((t) => { const itens = [...document.querySelectorAll("#grupo-catalogo .carrossel-item")];
    const i = itens.findIndex((it) => it.querySelector(".carta-titulo").textContent === t);
    const bol = document.querySelectorAll("#grupo-catalogo .carrossel-bolinha")[i]; if (bol) bol.click(); }, corvo ? corvo.titulo : "");
  await p.waitForTimeout(900);
  await p.evaluate(() => document.querySelector("#grupo-catalogo").scrollIntoView({ block: "start" }));
  await p.screenshot({ path: `${out}/campanha-bloqueada-${tam}.png` });

  // 3. Status: nasce na Campanha, some ao ir para Duelos.
  await p.evaluate(() => say("Esta missão pede rank E da Guilda do Arremate."));
  await aba(p, "duelos");
  ok(await p.evaluate(() => document.querySelector("#status").textContent === ""), `${tam} status da Campanha some ao abrir Duelos`);
  await p.evaluate(() => say("Mensagem da aba Duelos."));
  await p.waitForTimeout(100);
  ok(await p.evaluate(() => document.querySelector("#status").textContent === "Mensagem da aba Duelos."), `${tam} status da própria aba continua`);
  await aba(p, "grupo");

  // "Ir à Prova" do aviso abre Herói → Missão no cartão da Prova.
  await p.evaluate(() => document.querySelector("#tela-grupo .aviso-prova[data-de='grupo-catalogo'] button").click());
  await p.waitForSelector("#prep-catalogo .carrossel-item[data-atual]");
  await p.waitForTimeout(700);
  const prova = await p.evaluate(() => document.querySelector("#prep-catalogo .carrossel-item[data-atual] .carta-titulo").textContent);
  ok(prova === "A Prova da Guilda", `${tam} "Ir à Prova" da Campanha abre: ${prova}`);

  // 5. Loja: Visuais sem saldo e o texto do Pro.
  await p.evaluate(() => window.abrirLoja()); await p.waitForTimeout(1500);
  const lj = await p.evaluate(() => {
    const faltam = [...document.querySelectorAll("#mesa-encaixes .loja-faltam")];
    const ativos = [...document.querySelectorAll("#mesa-encaixes .loja-cartao-comprar")].filter((x) => !x.disabled && /^Comprar/.test(x.textContent));
    return { n: faltam.length, certos: faltam.every((x) => x.disabled && /^Faltam \d+ ◆$/.test(x.textContent)), ativos: ativos.length, exemplo: faltam[0] ? faltam[0].textContent : "" };
  });
  ok(lj.n > 0 && lj.certos && lj.ativos === 0, `${tam} Loja Visuais com 0 Diamantes: ${lj.n} botões "${lj.exemplo}" desligados, ${lj.ativos} "Comprar" ativos`);
  await p.screenshot({ path: `${out}/loja-visuais-${tam}.png` });
  await p.evaluate(() => document.querySelector("#loja-tab-diamantes").click()); await p.waitForTimeout(1200);
  const pro = await p.evaluate(() => (document.querySelector(".dia-pro") || {}).textContent || "");
  ok(pro && !/sem teto/i.test(pro) && /vale igual para todos os planos/.test(pro), `${tam} Pro: sem "turnos sem teto", com o limite real`);
  await p.screenshot({ path: `${out}/loja-pro-${tam}.png` });
  await p.evaluate(() => document.querySelector("#fechar-loja").click()); await p.waitForTimeout(300);

  // 3b. Status some ao entrar numa missão (tela de jogo).
  await aba(p, "grupo");
  await p.evaluate(() => say("Mensagem do lobby."));
  const ficha = (await api("/api/personagens", null, token))[0] || (await api("/api/personagens", null, token)).personagens?.[0];
  const sg = await api("/api/sagas", { personagemId: ficha.id }, token);
  await p.evaluate((id) => abrirSaga(id), sg.id); await p.waitForTimeout(1500);
  ok(await p.evaluate(() => !document.querySelector("#jogo").hidden && document.querySelector("#status").textContent === ""), `${tam} status do lobby some na tela da missão`);
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
