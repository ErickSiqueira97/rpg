// Ajustes do topo e das notificações (22/12/2026, QA do Erick jogando no computador — "ainda não está 100%").
// Em 360×640, 412×892 e 1366×768 (o avatar também em 1709×927, o tamanho do print dele), prova:
//   1. o topo NÃO tem botão de moedas nem chip de turnos (#abrir-loja, #hud-diamantes, #hud-runas e
//      #hud-turnos fora do documento) — os saldos moram no título da Loja e os turnos no menu da conta;
//   2. o avatar do topo aparece inteiro (círculo completo dentro da tela) e o nome do herói nasce AO LADO,
//      sem sobrepor — com a gravura do herói e com FOTO enviada (600×800);
//   3. não há linha sob as abas do lobby: border-bottom zerada em .lobby-nav e em .lobby-abas;
//   4. a área de detalhes de Heróis nasce limpa: sem o aviso "Escolha um espaço…" e sem borda tracejada;
//      ao escolher um espaço do personagem, o conteúdo aparece;
//   5. a notificação do jogo (say) nasce no canto inferior DIREITO (data-canto="direita", a constante
//      STATUS_CANTO do app.js) e some sozinha em ~5 s.
// E os itens do print de Rankings (22/12 01:32), na mesma passada:
//   R1. a Guilda NÃO é um cartão irmão quase vazio: é uma faixa dentro do cartão Minha posição
//       (.rk-minha .rk-guilda existe; .rk-lado > .rk-guilda, não);
//   R2. o "Licença SRD" do canto inferior direito não tem filete acima (border-top do rodapé = 0);
//   R3. sob a navegação principal, Rankings não tem linha nem vão morto: o vão até o conteúdo é o
//       ritmo das outras abas (≤ 20 px no computador).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-topo-ajustes.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
import zlib from "node:zlib";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/topo-ajustes-checagem";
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
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
function pngSolido(w, h, [r, g, b]) {
  const linha = Buffer.alloc(1 + w * 3);
  for (let x = 0; x < w; x++) { linha[1 + x * 3] = r; linha[2 + x * 3] = g; linha[3 + x * 3] = b; }
  const bruto = Buffer.concat(Array.from({ length: h }, () => linha));
  const chunk = (tipo, dados) => {
    const len = Buffer.alloc(4); len.writeUInt32BE(dados.length);
    const crcBuf = Buffer.concat([Buffer.from(tipo), dados]);
    let crc = 0xffffffff;
    for (const byte of crcBuf) { crc ^= byte; for (let k = 0; k < 8; k++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1)); }
    const crcOut = Buffer.alloc(4); crcOut.writeUInt32BE((crc ^ 0xffffffff) >>> 0);
    return Buffer.concat([len, Buffer.from(tipo), dados, crcOut]);
  };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(bruto)), chunk("IEND", Buffer.alloc(0))]);
}

const usuario = "topo" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const heroi = await api("/api/personagens", { nome: "Guerreiro do Despertar", origem: "Porto de Véspera", arquetipo: "Errante",
  conceito: "checagem do topo", atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, token);
ok(!!heroi.id, `herói criado (${heroi.id ? "ok" : heroi.mensagem || "?"})`);
const foto = await api(`/api/personagens/${heroi.id}/retrato`, pngSolido(600, 800, [90, 60, 40]), token, true);
ok(!!(foto && foto.ficha && foto.ficha.retrato), "foto do herói enviada (retrato 600×800)");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
async function abrirPagina(w, h) {
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(9000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => { const el = document.querySelector("#lobby"); return el && !el.hidden; }, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(900);
  return { ctx, p };
}

// ---------------------------------------------------------- itens 1–4 por tamanho
for (const { w, h } of [{ w: 360, h: 640 }, { w: 412, h: 892 }, { w: 1366, h: 768 }]) {
  const tag = `${w}×${h}`;
  const { ctx, p } = await abrirPagina(w, h);
  const topo = await p.evaluate(() => {
    const rect = (el) => el ? el.getBoundingClientRect() : null;
    const avatar = rect(document.querySelector("#avatar-conta"));
    const nome = rect(document.querySelector("#hud-heroi-nome"));
    const nav = document.querySelector("#lobby .lobby-nav");
    const abas = document.querySelector("#lobby .lobby-abas");
    return {
      moedas: ["#abrir-loja", "#hud-diamantes", "#hud-runas", "#hud-runas-chip", "#hud-turnos", "#hud-turnos-valor"]
        .filter((s) => document.querySelector(s)),
      turnosNoMenu: (document.querySelector("#menu-conta-plano")?.textContent || "").trim().length > 0,
      avatar: avatar && { l: avatar.left, r: avatar.right, t: avatar.top, b: avatar.bottom, w: avatar.width, h: avatar.height },
      nome: nome && { l: nome.left, r: nome.right },
      navBorda: nav ? getComputedStyle(nav).borderBottomWidth : "?",
      abasBorda: abas ? getComputedStyle(abas).borderBottomWidth : "?",
      vw: innerWidth,
    };
  });
  ok(topo.moedas.length === 0, `${tag} item 1: topo sem moedas e sem chip de turnos${topo.moedas.length ? " (achou: " + topo.moedas.join(", ") + ")" : ""}`);
  ok(topo.turnosNoMenu, `${tag} item 1: turnos do dia no menu da conta`);
  ok(topo.avatar && topo.avatar.l >= 0 && topo.avatar.r <= topo.vw && Math.abs(topo.avatar.w - topo.avatar.h) <= 1,
    `${tag} item 2: avatar inteiro na tela (x ${topo.avatar ? Math.round(topo.avatar.l) : "?"}–${topo.avatar ? Math.round(topo.avatar.r) : "?"} de ${topo.vw})`);
  ok(topo.avatar && topo.nome && topo.nome.l >= topo.avatar.r - 0.5,
    `${tag} item 2: nome ao lado do avatar, sem sobrepor (nome começa em ${topo.nome ? Math.round(topo.nome.l) : "?"}, avatar termina em ${topo.avatar ? Math.round(topo.avatar.r) : "?"})`);
  ok(topo.navBorda === "0px" && topo.abasBorda === "0px",
    `${tag} item 3: sem linha sob as abas (nav ${topo.navBorda}, abas ${topo.abasBorda})`);
  await p.screenshot({ path: `${out}/topo-${w}.png`, clip: { x: 0, y: 0, width: w, height: Math.min(h, 220) } });

  // Item 4: abrir o herói (a Mochila é a primeira aba do hub) e medir a área de detalhes.
  await p.evaluate(() => document.querySelector("#personagens .card-personagem")?.click());
  await p.waitForFunction(() => document.querySelector(".inv-detalhes"), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(500);
  const vazio = await p.evaluate(() => {
    const painel = document.querySelector(".inv-detalhes");
    if (!painel) return null;
    const cs = getComputedStyle(painel);
    return { vazio: painel.dataset.vazio === "true", texto: (painel.textContent || "").trim(),
      bordaEstilo: cs.borderStyle, bordaLargura: cs.borderTopWidth,
      dica: [...painel.querySelectorAll(".inv-dica")].map((d) => d.textContent) };
  });
  ok(!!vazio, `${tag} item 4: área de detalhes presente`);
  if (vazio) {
    ok(vazio.vazio && vazio.texto === "" && !vazio.dica.length,
      `${tag} item 4: detalhes nascem limpos, sem o aviso permanente${vazio.texto ? " (texto: \"" + vazio.texto.slice(0, 60) + "\")" : ""}`);
    ok(vazio.bordaLargura === "0px" || vazio.bordaEstilo === "none",
      `${tag} item 4: sem caixa tracejada (borda ${vazio.bordaEstilo} ${vazio.bordaLargura})`);
  }
  await p.evaluate(() => document.querySelector(".inv-espaco")?.click());
  await p.waitForTimeout(600);
  const cheio = await p.evaluate(() => {
    const painel = document.querySelector(".inv-detalhes");
    return painel ? { vazio: painel.dataset.vazio === "true", texto: (painel.textContent || "").trim() } : null;
  });
  ok(!!cheio && !cheio.vazio && cheio.texto.length > 0,
    `${tag} item 4: ao escolher um espaço, o conteúdo aparece ("${cheio ? cheio.texto.slice(0, 40) : ""}…")`);
  await p.screenshot({ path: `${out}/herois-${w}.png` });

  // ---------------------------------------------------------- itens de Rankings (print de 01:32)
  await p.evaluate(() => document.querySelector("#tela-tab-rankings")?.click());
  await p.waitForFunction(() => document.querySelector("#tela-rankings .rk"), null, { timeout: 9000 }).catch(() => {});
  await p.waitForTimeout(900);
  const rk = await p.evaluate(() => {
    const nav = document.querySelector("#lobby .lobby-nav");
    const raiz = document.querySelector("#tela-rankings .rk");
    const guilda = document.querySelector(".rk-guilda");
    const rodape = document.querySelector("body > footer");
    return {
      guildaDentro: !!document.querySelector(".rk-minha .rk-guilda"),
      guildaFora: !!document.querySelector(".rk-lado > .rk-guilda"),
      guildaTexto: guilda ? (guilda.textContent || "").trim() : "",
      rodapeBorda: rodape ? getComputedStyle(rodape).borderTopWidth : "?",
      gap: nav && raiz ? Math.round(raiz.getBoundingClientRect().top - nav.getBoundingClientRect().bottom) : null,
    };
  });
  ok(rk.guildaDentro && !rk.guildaFora, `${tag} rankings 1: a Guilda é faixa dentro de Minha posição, não cartão irmão`);
  ok(rk.guildaTexto.includes("Guilda"), `${tag} rankings 1: a faixa mostra o rank ou o próximo passo ("${rk.guildaTexto.slice(0, 50)}")`);
  ok(rk.rodapeBorda === "0px", `${tag} rankings 2: Licença SRD sem filete acima (border-top do rodapé = ${rk.rodapeBorda})`);
  if (w >= 768) ok(rk.gap != null && rk.gap >= 0 && rk.gap <= 20, `${tag} rankings 3: sem vão morto sob a navegação (${rk.gap} px, o ritmo das outras abas)`);
  await p.screenshot({ path: `${out}/rankings-${w}.png` });
  await ctx.close();
}

// ---------------------------------------------------------- item 2 com foto, no tamanho do print
for (const { w, h } of [{ w: 1366, h: 768 }, { w: 1709, h: 927 }]) {
  const tag = `${w}×${h} (foto)`;
  const { ctx, p } = await abrirPagina(w, h);
  await p.waitForFunction(() => document.querySelector("#avatar-conta")?.classList.contains("com-retrato"), null, { timeout: 8000 }).catch(() => {});
  const m = await p.evaluate(() => {
    const avatar = document.querySelector("#avatar-conta")?.getBoundingClientRect();
    const nome = document.querySelector("#hud-heroi-nome")?.getBoundingClientRect();
    return { avatar: avatar && { l: avatar.left, r: avatar.right, w: avatar.width, h: avatar.height },
      nomeL: nome ? nome.left : null, vw: innerWidth,
      comRetrato: document.querySelector("#avatar-conta")?.classList.contains("com-retrato") };
  });
  ok(m.comRetrato === true, `${tag} item 2: avatar do topo usa a foto enviada`);
  ok(m.avatar && m.avatar.l >= 0 && m.avatar.r <= m.vw && Math.abs(m.avatar.w - m.avatar.h) <= 1,
    `${tag} item 2: círculo da foto inteiro (x ${m.avatar ? Math.round(m.avatar.l) : "?"}–${m.avatar ? Math.round(m.avatar.r) : "?"} de ${m.vw})`);
  ok(m.avatar && m.nomeL != null && m.nomeL >= m.avatar.r - 0.5,
    `${tag} item 2: nome ao lado da foto, sem sobrepor (nome em ${m.nomeL != null ? Math.round(m.nomeL) : "?"}, círculo termina em ${m.avatar ? Math.round(m.avatar.r) : "?"})`);
  await ctx.close();
}

// ---------------------------------------------------------- item 5: a notificação (fluxo real do "Sair")
{
  const { ctx, p } = await abrirPagina(1366, 768);
  await p.evaluate(() => { document.querySelector("#menu-conta").open = true; document.querySelector("#sair").click(); });
  await p.waitForFunction(() => (document.querySelector("#status")?.textContent || "").length > 0, null, { timeout: 6000 }).catch(() => {});
  const medir = () => p.evaluate(() => {
    const el = document.querySelector("#status");
    const r = el.getBoundingClientRect();
    return { texto: el.textContent, canto: el.dataset.canto, visivel: el.checkVisibility() && r.width > 0,
      r: r.right, b: r.bottom, vw: innerWidth, vh: innerHeight, pos: getComputedStyle(el).position };
  });
  const nasceu = await medir();
  ok(nasceu.texto.length > 0 && nasceu.visivel && nasceu.pos === "fixed",
    `item 5: a notificação nasce visível e fixa ("${nasceu.texto}")`);
  ok(nasceu.canto === "direita" && nasceu.vw - nasceu.r >= 8 && nasceu.vw - nasceu.r <= 24,
    `item 5: canto inferior DIREITO (data-canto="${nasceu.canto}", ${Math.round(nasceu.vw - nasceu.r)} px da borda direita)`);
  ok(nasceu.vh - nasceu.b >= 8 && nasceu.vh - nasceu.b <= 24,
    `item 5: encostada embaixo (${Math.round(nasceu.vh - nasceu.b)} px da borda inferior)`);
  await p.screenshot({ path: `${out}/notificacao-1366.png` });
  await p.waitForTimeout(2400);
  const meio = await medir();
  ok(meio.texto.length > 0, "item 5: aos ~2,4 s ela ainda está lá (some aos 5 s, não antes)");
  await p.waitForTimeout(3300);
  const fim = await medir();
  ok(fim.texto === "" && !fim.visivel, `item 5: sumiu sozinha depois de 5 s (texto="${fim.texto}")`);
  await ctx.close();
}

await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
