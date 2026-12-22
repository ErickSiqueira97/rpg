// UX5-02 (auditoria de UX de 09/12/2026): zero redundância. Em 360×740, 390×844, 1440×900 e 1920×1080,
// percorre lobby (Heróis, hub Missão, Saga, Aventuras, Duelos, Campanha, Amigos), menu da conta, sino,
// Loja (Visuais e Equipamentos), tela de jogo e duelo, e falha se:
//   - dois controles visíveis tiverem o mesmo rótulo e o mesmo destino (mesmo id de destino, href ou
//     ação; itens de coleção, como linhas de lista e cartões vizinhos do carrossel, ficam de fora);
//   - voltar algo que este PR tirou: atalhos da Home, aba Treino no hub, "Criar sala", "Atualizar",
//     dois "Perfil", dois "Feedback", "Inventário", os cartões grandes dos lutadores, "Como ganhar Runas"
//     repetido, boas-vindas com herói, "Jogar" no herói com o card de retomada, títulos que repetem a aba.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-ux5-redundancias.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-redundancias";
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
async function conta(nome) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e3);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: nome === "ux5a" ? "Taro" : "Mira", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}
// Duas contas: A tem uma missão aberta e um duelo aceito com B.
const A = await conta("ux5a");
const B = await conta("ux5b");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);

// Controles visíveis da tela: rótulo + destino. Itens de coleção (linhas de lista, cartões do carrossel
// fora do centro) repetem o rótulo de propósito, um por item, e ficam de fora.
function controles() {
  const vis = (el) => el.checkVisibility({ checkVisibilityCSS: true }) && el.getBoundingClientRect().width > 0;
  const rotulo = (el) => (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().toLowerCase();
  const destino = (el) => el.getAttribute("href") || el.getAttribute("aria-controls") || el.dataset.folhaAba || el.id || "";
  return [...document.querySelectorAll("button, a[href], summary")]
    .filter(vis)
    .filter((el) => !el.closest("li, .carrossel-item:not([data-atual]), .lobby-nav, dialog:not([open])"))
    .map((el) => ({ r: rotulo(el), d: destino(el) }))
    .filter((c) => c.r);
}
function repetidos(lista) {
  const vistos = new Map();
  const rep = [];
  lista.forEach((c) => {
    const chave = c.r + "→" + c.d;
    if (vistos.has(chave) && c.d) rep.push(c.r);
    vistos.set(chave, true);
  });
  return [...new Set(rep)];
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(2000);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }
  const tela = async (nome, js) => {
    if (js) { await p.evaluate(js); await p.waitForTimeout(900); }
    const rep = repetidos(await p.evaluate(controles));
    ok(!rep.length, `${tam} ${nome}: nenhum controle repetido com o mesmo destino${rep.length ? " (" + rep.join(", ") + ")" : ""}`);
    await p.screenshot({ path: `${out}/${nome}-${tam}.png` });
  };
  const texto = (sel) => p.evaluate((s) => [...document.querySelectorAll(s)].filter((el) => el.checkVisibility()).map((el) => el.textContent.trim()), sel);

  await tela("herois", () => document.querySelector("#tela-tab-herois").click());
  const lobby = await p.evaluate(() => ({
    atalhos: !!document.querySelector(".atalhos-home"),
    treino: !!document.querySelector("#hub-tab-treino"),
    boas: document.querySelector("#boas-vindas").checkVisibility(),
    retomada: !!document.querySelector("#pendencias .pendencia-continuar") && document.querySelector("#pendencias").checkVisibility(),
    jogarNoHeroi: [...document.querySelectorAll("#personagens .ficha-jogar")].filter((x) => x.checkVisibility()).length,
    perfis: [...document.querySelectorAll("button, a")].filter((x) => x.textContent.trim() === "Perfil" && !x.closest("dialog")).length,
    feedbacks: [...document.querySelectorAll("button, a")].filter((x) => /feedback/i.test(x.textContent) && !x.closest("dialog")).length,
    topoSair: !!document.querySelector("#lobby .topo #sair"),
    ficha: (document.querySelector("#hub-perfil") || {}).textContent,
  }));
  ok(!lobby.atalhos && !lobby.treino, `${tam} Heróis: sem atalhos Saga/Duelos/Campanha e sem aba Treino no hub`);
  // Redesenho de Heróis (19/12): sem card de retomada nem "Jogar" no herói; a missão começa em Aventuras.
  ok(!lobby.retomada && !lobby.boas, `${tam} Heróis: sem card de retomada e sem boas-vindas com herói`);
  ok(lobby.jogarNoHeroi === 0, `${tam} Heróis: nenhum "Jogar" no cartão do herói`);
  ok(lobby.perfis === 1 && lobby.feedbacks === 1 && !lobby.topoSair && lobby.ficha === "Ficha", `${tam} topo: um "Perfil" (menu), um "Feedback", Sair no menu e "Ficha" no herói (${lobby.perfis}/${lobby.feedbacks}/${lobby.ficha})`);
  await tela("menu-conta", () => { document.querySelector("#menu-conta").open = true; });
  const menu = await texto("#menu-conta .menu-conta-lista > :is(button, a)");
  ok(["Perfil", "Aparência", "Feedback", "Novidades", "Sair"].every((t) => menu.includes(t)), `${tam} menu da conta: ${menu.join(", ")}`);
  await p.evaluate(() => { document.querySelector("#menu-conta").open = false; document.querySelector("#avisos").open = true; });
  await p.waitForTimeout(300);
  const sino = await p.evaluate(() => ({ itens: document.querySelectorAll("#avisos-lista .pendencia").length, badge: document.querySelector("#avisos-contador").textContent,
    noLobby: document.querySelectorAll("#pendencias-lista .pendencia:not(.pendencia-continuar)").length }));
  ok(sino.noLobby === 0, `${tam} sino: convites e "sua vez" só no sino (${sino.itens} no sino, badge "${sino.badge}")`);
  await p.screenshot({ path: `${out}/sino-${tam}.png` });
  await p.evaluate(() => { document.querySelector("#avisos").open = false; });

  await tela("hub-missao", () => { window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true); document.querySelector("#hub-tab-missao").click(); document.querySelector("#hub-painel-missao").scrollIntoView(); });
  const missao = await p.evaluate(() => ({
    botoesNoCartao: [...document.querySelectorAll("#prep-catalogo .carta-acao")].length,
    avisos: [...document.querySelectorAll(".aviso-prova")].filter((x) => x.checkVisibility()).length,
    guildaIr: document.querySelector("#guilda-ir").checkVisibility(),
    avisoBotao: [...document.querySelectorAll(".aviso-prova")].filter((x) => x.checkVisibility()).some((x) => x.querySelector("button")),
    cta: document.querySelector("#prep-iniciar").textContent,
  }));
  // Reteste do ajuste de 10/12: o botão da Prova é o da faixa da Guilda; o aviso da Missão só remete a ele.
  ok(missao.botoesNoCartao === 0 && missao.avisos === 1 && !missao.avisoBotao && missao.guildaIr,
    `${tam} Missão: cartão só seleciona, 1 aviso da Prova (sem botão; o botão é o da faixa da Guilda), 1 CTA ("${missao.cta}")`);

  await tela("saga", () => document.querySelector("#tela-tab-saga").click());
  const sg = await p.evaluate(() => ({
    irProva: [...document.querySelectorAll("#saga-lista .carta-carrossel[data-status=bloqueada] .carta-acao")].length,
    aviso: !!document.querySelector("#tela-saga .aviso-prova"),
    titulo: document.querySelector("#sec-saga").checkVisibility() && getComputedStyle(document.querySelector("#sec-saga")).position !== "absolute",
  }));
  ok(sg.irProva === 0 && sg.aviso && !sg.titulo, `${tam} Saga: bloqueadas sem botão, aviso único da Prova, sem título repetindo a aba`);
  await tela("aventuras", () => document.querySelector("#tela-tab-aventuras").click());
  await tela("duelos", () => document.querySelector("#tela-tab-duelos").click());
  ok(await p.evaluate(() => !!document.querySelector("#tela-duelos #treino") && /Treino contra bot/.test(document.querySelector("#treino-titulo").textContent)),
    `${tam} Duelos: Treino contra bot mora aqui`);
  await tela("campanha", () => document.querySelector("#tela-tab-grupo").click());
  const camp = await p.evaluate(() => ({ criar: [...document.querySelectorAll("#tela-grupo button")].some((x) => /Criar sala/.test(x.textContent)) }));
  ok(!camp.criar, `${tam} Campanha: um verbo só ("Abrir sala"), sem "Criar sala"`);
  await tela("amigos", () => document.querySelector("#tela-tab-amigos").click());
  ok(!(await p.evaluate(() => /Tem um código de sala/.test(document.querySelector("#tela-amigos").textContent))), `${tam} Amigos: sem "Use em Campanha"`);

  await tela("loja", () => window.abrirLoja());
  await p.evaluate(() => document.querySelector("#loja-tab-equipamentos").click()); await p.waitForTimeout(900);
  const loja = await p.evaluate(() => ({ como: (document.querySelector("#loja-dialog").textContent.match(/Como ganhar Runas/g) || []).length,
    soVisuais: [...document.querySelectorAll("#loja-dialog *")].filter((el) => el.checkVisibility() && el.children.length === 0 && /nenhum número do jogo/.test(el.textContent)).length }));
  ok(loja.como === 1 && loja.soVisuais === 0, `${tam} Loja: "Como ganhar Runas" uma vez só (no "?") e nada de "só visuais" solto`);
  await p.evaluate(() => document.querySelector("#fechar-loja").click()); await p.waitForTimeout(300);

  await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(1500);
  await tela("jogo");
  const jogo = await p.evaluate(() => ({ inventario: [...document.querySelectorAll("#jogo button")].some((x) => x.checkVisibility() && x.textContent.trim() === "Inventário") }));
  ok(!jogo.inventario, `${tam} jogo: "Mochila" em tudo, nunca "Inventário"`);
  if (celular) {
    await p.evaluate(() => document.querySelector('[data-folha-aba="tab-inventario"]').click()); await p.waitForTimeout(700);
    const folha = await p.evaluate(() => ({ abas: document.querySelector("#coluna-painel [role=tablist]").checkVisibility(),
      painel: document.querySelector("#painel-inventario").checkVisibility() }));
    ok(!folha.abas && folha.painel, `${tam} jogo: a folha abre direto na Mochila, sem abas internas`);
    await p.screenshot({ path: `${out}/jogo-folha-${tam}.png` });
  }
  await p.evaluate(() => document.querySelector("#inicio").click()); await p.waitForTimeout(800);

  await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo.id); await p.waitForTimeout(1200);
  await tela("duelo");
  const dl = await p.evaluate(() => ({ cartoes: document.querySelectorAll("#duelo .lutador").length, retratos: document.querySelectorAll("#duelo-placar .placar-retrato").length,
    vs: (document.querySelector("#duelo .placar-x") || {}).textContent, atualizar: !!document.querySelector("#duelo-atualizar, #grupo-atualizar") }));
  ok(dl.cartoes === 0 && dl.retratos === 2 && dl.vs === "VS" && !dl.atualizar, `${tam} duelo: só o placar VS com 2 retratos redondos, sem "Atualizar"`);
  await p.screenshot({ path: `${out}/duelo-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
