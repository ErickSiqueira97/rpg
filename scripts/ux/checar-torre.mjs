// Torre Infinita: a entrada na Guilda e a subida solo num Chrome de verdade, em 360×640, 412×892 e 1366×768.
// Cartão 299: a subida é o componente de missão (static/missao-tela.js) montado em #torre. Confere:
//   - a aba Torre está no lobby, logo depois de Aventuras, e abre sem erro de JavaScript;
//   - a novata sem rank vê o cadeado da Guilda ("Bloqueado" + o motivo do servidor) e nenhum botão de subir;
//   - SUBIDA SOLO: subir abre o 1º andar no componente (HUD no topo, a cena de chegada narrada, o objetivo da prova e
//     os passos como marcos); a furtividade (dois passos) traz o guardião; lutar até o intervalo; no intervalo
//     Seguir/Descansar/Recuar na Cena com o Agir travado; descansar (uma vez); voltar à Guilda e continuar; seguir
//     para o 2º andar (chegada narrada, rastro e porta); lutar; recuar pela confirmação; a API diz o recorde;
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
const SENHA = "senha-de-teste-123"; // a de scripts/ux/semear_torre.py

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

async function novaPagina(b, w, h, quem) {
  const celular = w < 800;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  // A sessão é o cookie rpg_sessao (o token no localStorage não entra mais); o termo aceito tira o diálogo da frente.
  await ctx.request.post(BASE + "/api/entrar", { data: { usuario: quem.usuario, senha: SENHA } });
  const termo = await (await ctx.request.get(BASE + "/api/termo")).json();
  if (termo && termo.versao) await ctx.request.post(BASE + "/api/eu/termo", { data: { versao: termo.versao } });
  await ctx.addInitScript(() => { localStorage.setItem("sessao", "1"); localStorage.setItem("lobbyTela", "herois"); });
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

const esperar = (p) => p.waitForFunction(() => !document.querySelector("#torre[aria-busy]"), null, { timeout: 45000 });
const noIntervalo = (p) => p.locator('#torre .mt-golpes .atalho[data-tipo="seguir"]').count();
const lugar = (p) => p.locator("#torre .mt-lugar").textContent();

// A ação escrita e o Agir do componente (o mesmo campo do solo e da mesa).
async function agir(p, texto) {
  await p.locator("#torre .mt-texto").fill(texto);
  await p.locator("#torre .mt-agir").click();
  await esperar(p);
}

// A prova antes do guardião: as frases mudam de abordagem (o motor não rerrola a mesma abordagem que falhou).
async function passarDaProva(p, frases, tag) {
  for (let i = 0; i < frases.length * 3; i++) {
    // Os golpes na Cena = o guardião está na luta (a prova acabou: passou escondido ou foi visto).
    const luta = await p.evaluate(() => document.querySelector("#torre .mt-golpes:not([hidden])") !== null);
    if (luta) return true;
    await agir(p, frases[i % frases.length]);
  }
  ok(false, tag + ": a prova do andar não trouxe o guardião");
  return false;
}

async function lutarAteOIntervalo(p, tag) {
  for (let i = 0; i < 40; i++) {
    if (await noIntervalo(p)) return true;
    await agir(p, "Ataco o guardião com a espada");
  }
  ok(false, tag + ": a luta não chegou ao intervalo em 40 ataques");
  return false;
}

const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
try {
  // ---------- o cadeado da Guilda (novata sem rank)
  for (const [w, h] of TAMANHOS) {
    const tag = `novata ${w}x${h}`;
    const { ctx, p, erros } = await novaPagina(b, w, h, seed.novata);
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
    const { ctx, p, erros } = await novaPagina(b, w, h, quem);
    await abrirAba(p);
    await p.screenshot({ path: path.join(out, `torre-entrada-${w}x${h}.png`), fullPage: true });
    ok(await semRolarDeLado(p), tag + ": entrada sem rolar de lado");
    ok(!(await p.evaluate(caixasAninhadas, "#tela-torre")).length, tag + ": entrada sem caixa dentro de caixa");

    await p.locator("#tela-torre .torre-porta button.botao-selo").click();
    await p.waitForSelector("#torre:not([hidden]) .mt-acao", { timeout: 45000 });
    await p.waitForSelector("#hud-missao", { state: "visible", timeout: 45000 });
    const lobbyOculto = await p.locator("#lobby").isHidden();
    const pvHud = await p.locator("#hud-missao .hud-linha-pv .hud-num").textContent();
    const log = await p.locator("#torre .mt-log").textContent();
    const objetivo = await p.locator("#torre .mt-objetivo").textContent();
    const marcos = await p.locator("#torre .mt-marcos li").count();
    ok(lobbyOculto && /\d+\/\d+/.test(pvHud) && /porta de pedra/.test(log) && /sem ser visto/.test(objetivo) && marcos === 3,
      tag + `: 1º andar no componente (PV ${pvHud}, chegada narrada, objetivo "${objetivo}", ${marcos} marcos)`);
    ok(/1º andar: O Salão das Sentinelas/.test(await lugar(p)), tag + ": a Cena diz o andar e a prova — " + (await lugar(p)));
    await p.screenshot({ path: path.join(out, `torre-andar1-${w}x${h}.png`), fullPage: true });
    ok(await semRolarDeLado(p), tag + ": andar 1 sem rolar de lado");
    ok(!(await p.evaluate(caixasAninhadas, "#torre")).length, tag + ": andar 1 sem caixa dentro de caixa");

    // Furtividade: dois passos (cada falha atravessa com ruído); depois o guardião entra na cena.
    if (!(await passarDaProva(p, ["Me esgueiro pelas sombras atrás das colunas", "Passo rente à parede, longe das tochas"], tag))) { await ctx.close(); continue; }
    const alvo = await p.locator("#hud-contexto .hud-alvo-nome").textContent().catch(() => "");
    ok(Boolean(alvo), tag + ": o guardião entra na faixa do alvo depois da prova — " + alvo);
    await p.screenshot({ path: path.join(out, `torre-luta-${w}x${h}.png`), fullPage: true });
    if (!(await lutarAteOIntervalo(p, tag))) { await ctx.close(); continue; }
    const agirTravado = await p.locator("#torre .mt-agir").isDisabled();
    const motivo = await p.locator("#torre .mt-motivo").textContent();
    ok(agirTravado && /siga, descanse ou recue/.test(motivo), tag + ": no intervalo o Agir trava com o motivo — " + motivo);
    await p.screenshot({ path: path.join(out, `torre-intervalo-${w}x${h}.png`), fullPage: true });
    ok(await semRolarDeLado(p), tag + ": intervalo sem rolar de lado");
    ok(!(await p.evaluate(caixasAninhadas, "#torre")).length, tag + ": intervalo sem caixa dentro de caixa");

    const descansar = p.locator("#torre .mt-golpes .atalho", { hasText: "Descansar" });
    if (await descansar.count()) {
      await descansar.click();
      await esperar(p);
      await p.waitForFunction(() => document.querySelector('#torre .mt-golpes .atalho[data-tipo="seguir"]'), null, { timeout: 45000 });
      ok((await p.locator("#torre .mt-golpes .atalho", { hasText: "Descansar" }).count()) === 0, tag + ": descanso vale uma vez por intervalo");
    } else ok(false, tag + ": sem Descansar no 1º intervalo");

    // Voltar ao início não encerra: a aba mostra Continuar e a subida volta no mesmo intervalo.
    await p.locator("#hud-missao .hud-missao-voltar").click();
    await p.waitForSelector("#lobby:not([hidden]) #tela-torre .torre-porta button", { timeout: 45000 });
    const continuar = await p.locator("#tela-torre .torre-porta button").textContent();
    ok(/Continuar a subida/.test(continuar), tag + ": voltar à Guilda guarda a subida — " + continuar);
    await p.locator("#tela-torre .torre-porta button").click();
    await p.waitForSelector('#torre:not([hidden]) .mt-golpes .atalho[data-tipo="seguir"]', { timeout: 45000 });

    await p.locator('#torre .mt-golpes .atalho[data-tipo="seguir"]').click();
    await esperar(p);
    await p.waitForFunction(() => /2º andar/.test(document.querySelector("#torre .mt-lugar").textContent), null, { timeout: 45000 });
    ok(/corredor/.test(await p.locator("#torre .mt-log").textContent()), tag + ": seguir abre o 2º andar com a chegada narrada");
    await p.screenshot({ path: path.join(out, `torre-andar2-${w}x${h}.png`), fullPage: true });
    if (!(await passarDaProva(p, ["Procuro rastros no pó", "Olho com cuidado as marcas no chão", "Examino a parede oca atrás de uma fresta"], tag + " (2º)"))) { await ctx.close(); continue; }
    if (!(await lutarAteOIntervalo(p, tag + " (2º)"))) { await ctx.close(); continue; }

    await p.locator("#torre .mt-golpes .atalho", { hasText: "Recuar e guardar" }).click();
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
