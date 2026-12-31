// Torre Infinita (interface, PR-A): a entrada na Guilda e a subida solo num Chrome de verdade, em 360×640, 412×892 e
// 1366×768. Confere:
//   - a aba Torre está no lobby, logo depois de Aventuras, e abre sem erro de JavaScript;
//   - a novata sem rank vê o cadeado da Guilda ("Bloqueado" + o motivo do servidor) e nenhum botão de subir;
//   - SUBIDA SOLO: subir, o HUD da missão no topo (PV), o guardião na faixa do alvo, lutar até o intervalo,
//     descansar (uma vez), voltar à Guilda e continuar (a subida ficou salva), seguir, lutar, recuar pela
//     confirmação; na volta, a aba mostra o fim e a API diz que a subida acabou com o recorde do andar alcançado;
//   - em cada vista: nada rola de lado e nenhuma caixa dentro de caixa (regra 10).
// Servidor local, modo falso, banco temporário e a liga ligada:
//   DATABASE_PATH=$TMPDIR/rpg-torre/rpg.sqlite RPG_LLM_FAKE=1 PORT=8791 RPG_LIGA_INICIO=2026-12-01 \
//       CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=$TMPDIR/rpg-torre/rpg.sqlite python scripts/ux/semear_torre.py http://127.0.0.1:8791 > semente.json
//   BASE=http://127.0.0.1:8791 node scripts/ux/checar-torre.mjs semente.json [pasta-de-capturas]
// Use uma semente nova a cada rodada (ela grava subidas). Sai com código 1 se alguma conferência falhar.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = process.argv[3] || "telas-torre";
fs.mkdirSync(out, { recursive: true });
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const apiGet = async (caminho, token) => (await fetch(BASE + caminho, { headers: { authorization: "Bearer " + token } })).json();

// Caixa = borda nos quatro lados; controles (folhas) e peças redondas não contam. A mesma régua do checar-arvore.
function caixasAninhadas(sel) {
  const caixa = (e) => {
    if (!e.checkVisibility || !e.checkVisibility() || e instanceof SVGElement) return false;
    const st = getComputedStyle(e);
    const lados = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(st["border" + l + "Width"]) > 0
      && st["border" + l + "Style"] !== "none" && st["border" + l + "Color"] !== "rgba(0, 0, 0, 0)");
    if (!lados) return false;
    const r = e.getBoundingClientRect();
    return r.height >= 16 && (parseFloat(st.borderTopLeftRadius) || 0) < 0.4 * Math.min(r.width, r.height);
  };
  const folha = (e) => e.matches("button, input, select, textarea, summary, .acao-campo");
  const raiz = document.querySelector(sel);
  const achados = [];
  if (!raiz) return achados;
  raiz.querySelectorAll("*").forEach((e) => {
    if (!caixa(e) || folha(e)) return;
    for (let pai = e.parentElement; pai && pai !== raiz.parentElement; pai = pai.parentElement) {
      if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
    }
  });
  return [...new Set(achados)];
}

async function novaPagina(b, w, h, token) {
  const celular = w < 800;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("lobbyTela", "herois"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForSelector("#lobby:not([hidden])", { timeout: 45000 });
  return { ctx, p, erros };
}

async function abrirAba(p) {
  await p.click("#tela-tab-torre");
  await p.waitForSelector("#tela-torre .torre-titulo", { timeout: 45000 });
}

const semRolarDeLado = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);

async function lutarAteOIntervalo(p, tag) {
  for (let i = 0; i < 40; i++) {
    if (await p.locator("#torre .torre-escolhas").count()) return true;
    await p.locator("#torre .torre-atalhos button", { hasText: "Ataco o guardião" }).click();
    await p.waitForFunction(() => !document.querySelector("#torre[aria-busy]"), null, { timeout: 45000 });
  }
  ok(false, tag + ": a luta não chegou ao intervalo em 40 ataques");
  return false;
}

const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
try {
  // ---------- o cadeado da Guilda (novata sem rank)
  for (const [w, h] of TAMANHOS) {
    const tag = `novata ${w}x${h}`;
    const { ctx, p, erros } = await novaPagina(b, w, h, seed.novata.token);
    const ordem = await p.$$eval("#lobby .lobby-abas [role=tab]", (abas) => abas.map((a) => a.id));
    ok(ordem.indexOf("tela-tab-torre") === ordem.indexOf("tela-tab-aventuras") + 1, tag + ": aba Torre logo depois de Aventuras");
    await abrirAba(p);
    const trava = await p.locator("#tela-torre .torre-porta[data-bloqueado]").count();
    const cad = await p.locator("#tela-torre .torre-trava .carta-cadeado").count();
    const motivo = await p.locator("#tela-torre .torre-porta .torre-aviso").textContent();
    const subir = await p.locator("#tela-torre .torre-porta button").count();
    ok(trava === 1 && cad === 1 && /não tem rank/.test(motivo) && subir === 0, tag + ": cadeado da Guilda, motivo e sem botão — " + motivo);
    ok(await semRolarDeLado(p), tag + ": nada rola de lado");
    await p.screenshot({ path: path.join(out, `torre-cadeado-${w}x${h}.png`), fullPage: true });
    ok(!erros.length, tag + ": sem erro de JavaScript " + erros.join(" | "));
    await ctx.close();
  }

  // ---------- a subida solo, uma conta por tamanho
  for (const [i, [w, h]] of TAMANHOS.entries()) {
    const quem = seed.solos[i];
    const tag = `solo ${w}x${h}`;
    const { ctx, p, erros } = await novaPagina(b, w, h, quem.token);
    await abrirAba(p);
    await p.screenshot({ path: path.join(out, `torre-entrada-${w}x${h}.png`), fullPage: true });
    ok(await semRolarDeLado(p), tag + ": entrada sem rolar de lado");
    ok(!(await p.evaluate(caixasAninhadas, "#tela-torre")).length, tag + ": entrada sem caixa dentro de caixa");

    await p.locator("#tela-torre .torre-porta button.botao-selo").click();
    await p.waitForSelector("#torre:not([hidden]) .torre-acao", { timeout: 45000 });
    await p.waitForSelector("#hud-missao", { state: "visible", timeout: 45000 });
    const lobbyOculto = await p.locator("#lobby").isHidden();
    const alvo = await p.locator("#hud-contexto .hud-alvo-nome").textContent();
    const pvHud = await p.locator("#hud-missao .hud-linha-pv .hud-num").textContent();
    const pe = await p.locator("#torre .hud-pe-num").count();
    ok(lobbyOculto && alvo && /\d+\/\d+/.test(pvHud) && pe === 1, tag + `: subida em tela cheia com o HUD (PV ${pvHud}, alvo ${alvo}, PE junto da ação)`);
    await p.screenshot({ path: path.join(out, `torre-luta-${w}x${h}.png`), fullPage: true });
    ok(await semRolarDeLado(p), tag + ": luta sem rolar de lado");
    ok(!(await p.evaluate(caixasAninhadas, "#torre")).length, tag + ": luta sem caixa dentro de caixa");

    if (!(await lutarAteOIntervalo(p, tag))) { await ctx.close(); continue; }
    const titulo = await p.locator("#torre .torre-andar").textContent();
    ok(/1º andar vencido/.test(titulo), tag + ": intervalo depois do 1º andar — " + titulo);
    await p.screenshot({ path: path.join(out, `torre-intervalo-${w}x${h}.png`), fullPage: true });
    ok(!(await p.evaluate(caixasAninhadas, "#torre")).length, tag + ": intervalo sem caixa dentro de caixa");

    const descansar = p.locator("#torre .torre-escolha button", { hasText: "Descansar" });
    if (await descansar.count()) {
      await descansar.click();
      await p.waitForSelector("#torre .torre-escolha-feita", { timeout: 45000 });
      ok((await p.locator("#torre .torre-escolha button", { hasText: "Descansar" }).count()) === 0, tag + ": descanso vale uma vez por intervalo");
    } else ok(false, tag + ": sem botão Descansar no 1º intervalo");

    // Voltar ao início não encerra: a aba mostra Continuar e a subida volta no mesmo andar.
    await p.locator("#hud-missao .hud-missao-voltar").click();
    await p.waitForSelector("#lobby:not([hidden]) #tela-torre .torre-porta button", { timeout: 45000 });
    const continuar = await p.locator("#tela-torre .torre-porta button").textContent();
    ok(/Continuar a subida/.test(continuar), tag + ": voltar à Guilda guarda a subida — " + continuar);
    await p.locator("#tela-torre .torre-porta button").click();
    await p.waitForSelector("#torre:not([hidden]) .torre-escolhas", { timeout: 45000 });

    await p.locator("#torre .torre-escolha button", { hasText: "Seguir para o" }).click();
    await p.waitForSelector("#torre .torre-acao", { timeout: 45000 });
    ok(/2º andar/.test(await p.locator("#torre .torre-andar").textContent()), tag + ": seguir abre o 2º andar");
    if (!(await lutarAteOIntervalo(p, tag + " (2º)"))) { await ctx.close(); continue; }

    await p.locator("#torre .torre-escolha button", { hasText: "Recuar e guardar" }).click();
    await p.locator("#confirmar-dialogo [data-resposta=sim], dialog [data-resposta=sim]").first().click();
    await p.waitForSelector("#lobby:not([hidden]) #tela-torre .torre-fim", { timeout: 45000 });
    const fim = await p.locator("#tela-torre .torre-fim").textContent();
    const e = await apiGet("/api/torre?personagem=" + quem.personagemId, quem.token);
    ok(/Você recuou/.test(fim) && e.subida === null && e.ultima && e.ultima.recorde && e.ultima.recorde.andar === 2,
      tag + ": recuo pela confirmação; API: subida encerrada, recorde no 2º andar — " + fim);
    await p.screenshot({ path: path.join(out, `torre-fim-${w}x${h}.png`), fullPage: true });
    ok(!erros.length, tag + ": sem erro de JavaScript " + erros.join(" | "));
    await ctx.close();
  }
} finally {
  await b.close();
}
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
