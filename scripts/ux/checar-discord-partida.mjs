// Cartão 146 (decisão do Erick, 24/12): o botão da call do Discord sai da partida em andamento. Em 360×640,
// 412×892 e 1366×768 confere que
//   - no saguão da mesa, anfitriã e convidada veem o Discord na linha de convites (com o DISCORD_URL do servidor);
//   - com a partida rolando, nenhuma das duas vê botão ou link do Discord na tela da mesa;
//   - o ⋯ do HUD da mesa tem a seção Mesa só com Participantes e Iniciativa completa (sem "Info da mesa");
//   - o login segue com o botão do Discord;
//   - nada vaza para o lado e não há erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-discord.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 DISCORD_URL=https://discord.gg/teste146 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-discord-partida.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/discord-partida";
const PRAZO = 45000;
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36);
let rodada = 0;
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo + rodada;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const termo = await api("/api/termo", null, token);
  if (termo && termo.versao) await api("/api/eu/termo", { versao: termo.versao }, token);
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "testa a mesa",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: ficha.id };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function pagina(quem, [w, h]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { if (t) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, quem ? quem.token : "");
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  if (quem) {
    // O lobby termina de carregar depois do rpgGrupo existir; abrir a mesa antes disso volta para o lobby.
    await p.waitForFunction(() => window.rpgGrupo && document.querySelector("#lobby")?.checkVisibility()
      && !document.querySelector("#carregando")?.checkVisibility());
    await p.waitForTimeout(1500);
  }
  return { ctx, p, erros };
}
async function abrirMesa(p, id, emJogo) {
  await p.evaluate((i) => window.rpgGrupo.abrir(i), id);
  await p.waitForFunction((j) => document.querySelector("#grupo-mesa")?.checkVisibility()
    && (j ? document.querySelector("#grupo-mesa").hasAttribute("data-em-jogo") : document.querySelector("#grupo-preparo")?.checkVisibility()), emJogo);
  await p.waitForTimeout(600);
}
const cabe = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
// Tudo o que está à vista na mesa e fala de Discord: link para o convite ou texto com a palavra.
const discordsVisiveis = (p) => p.evaluate(() => [...document.querySelectorAll("#grupo-mesa a, #grupo-mesa button, #grupo-mesa [class*=discord]")]
  .filter((e) => e.checkVisibility() && (/discord/i.test(e.getAttribute("href") || "") || /discord/i.test(e.textContent) || /discord/i.test(e.className)))
  .map((e) => e.id || e.className || e.textContent.trim()));

const URL_CONVITE = process.env.DISCORD_URL || "";
for (const tam of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = tam.join("x");
  rodada++;
  const A = await conta("luna", "Luna"), B = await conta("rita", "Rita");
  const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: A.ficha, convidados: [] }, A.token);
  await api("/api/salas/entrar", { token: sala.link }, B.token);
  await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: B.ficha }, B.token);
  const anf = await pagina(A, tam), conv = await pagina(B, tam);

  // 1) Saguão: o convite do Discord na linha de convites, para as duas.
  for (const [quem, pg] of [["anfitriã", anf], ["convidada", conv]]) {
    await abrirMesa(pg.p, sala.id, false);
    const s = await pg.p.evaluate(() => { const a = document.querySelector("#saguao-convites #saguao-discord");
      return { visivel: Boolean(a?.checkVisibility()), href: a?.getAttribute("href"), texto: a?.textContent.trim() }; });
    ok(s.visivel && s.texto === "Discord" && (!URL_CONVITE || s.href === URL_CONVITE),
      `${tag} saguão (${quem}): Discord na linha de convites (${s.href})`);
    ok(await cabe(pg.p), `${tag} saguão (${quem}): nada vaza para o lado`);
    await pg.p.screenshot({ path: `${out}/saguao-${quem === "anfitriã" ? "anfitria" : "convidada"}-${tag}.png` });
  }

  // 2) Partida em andamento: nenhum Discord, para as duas; o ⋯ sem "Info da mesa".
  const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
  ok(iniciada.estado === "ativo", `${tag}: partida começou (${iniciada.estado || iniciada.mensagem})`);
  for (const [quem, pg] of [["anfitriã", anf], ["convidada", conv]]) {
    const nome = quem === "anfitriã" ? "anfitria" : "convidada";
    await abrirMesa(pg.p, sala.id, true);
    await pg.p.waitForFunction(() => document.querySelector("#hud-missao .hud-missao-mais")?.checkVisibility());
    const achados = await discordsVisiveis(pg.p);
    ok(achados.length === 0, `${tag} partida (${quem}): sem botão da call do Discord (${achados.join(", ") || "nenhum"})`);
    ok(await cabe(pg.p), `${tag} partida (${quem}): nada vaza para o lado`);
    await pg.p.screenshot({ path: `${out}/partida-${nome}-${tag}.png` });
    await pg.p.click("#hud-missao .hud-missao-mais");
    await pg.p.waitForFunction(() => document.querySelector("#hud-menu[open]"));
    await pg.p.waitForTimeout(250);
    const menu = await pg.p.evaluate(() => ({
      mesa: [...document.querySelectorAll("#hud-menu .hud-menu-secao")].map((s) => s.querySelector("h3").textContent + ":"
        + [...s.querySelectorAll(".hud-menu-item")].map((x) => x.textContent.split(":")[0]).join(",")).find((s) => s.startsWith("Mesa:")),
      discord: /discord|info da mesa/i.test(document.querySelector("#hud-menu").textContent) }));
    ok(menu.mesa === "Mesa:Participantes,Iniciativa completa" && !menu.discord,
      `${tag} partida (${quem}): ⋯ com a seção Mesa sem "Info da mesa" (${menu.mesa})`);
    await pg.p.screenshot({ path: `${out}/menu-${nome}-${tag}.png` });
    ok(pg.erros.length === 0, `${tag} (${quem}): sem erro de JavaScript (${pg.erros.join(" | ")})`);
    await pg.ctx.close();
  }

  // 3) Login: o botão do Discord segue ao lado do WhatsApp.
  const login = await pagina(null, tam);
  await login.p.waitForFunction(() => document.querySelector("#auth")?.checkVisibility());
  const l = await login.p.evaluate(() => { const a = document.querySelector("#auth .auth-grupo-discord");
    return { visivel: Boolean(a?.checkVisibility()), href: a?.getAttribute("href") }; });
  ok(l.visivel && /^https:\/\/discord\.gg\//.test(l.href || ""), `${tag} login: botão do Discord à vista (${l.href})`);
  ok(await cabe(login.p), `${tag} login: nada vaza para o lado`);
  // No celular o botão fica abaixo da dobra: a captura rola até ele para servir de prova.
  await login.p.locator("#auth .auth-grupo-discord").scrollIntoViewIfNeeded();
  await login.p.screenshot({ path: `${out}/login-${tag}.png` });
  ok(login.erros.length === 0, `${tag} login: sem erro de JavaScript (${login.erros.join(" | ")})`);
  await login.ctx.close();
}

await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
