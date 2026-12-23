// Árvore de Habilidades (Lote A1, PR4) — a teia com a flag ligada, em 360×640, 412×892 e 1366×768. Confere:
//   - a aba Técnicas do herói abre a TEIA (209 nós em SVG, medalhão, portões dos Mestres) e não a lista-deck;
//   - cabeçalho com saldo de pontos e PE; o progresso de cada Via no selo dela (desde o QA de 22/12, sem filtros);
//   - ESPAÇAMENTO (aceite do Erick, 21/12): nenhum nó visual encosta em outro na tela e, no zoom de abertura, a área
//     de toque de cada nó tem pelo menos 44 px; os rótulos à vista não se sobrepõem;
//   - SELOS: nenhum nó desenhado repete o selo de outro (fonte única: app/arvore_selos.json → static/arvore.js);
//   - tocar num nó abre a carta (nome, efeito, custo de PE, estado e o que falta, itemizado), legível e inteira;
//   - "Acender o caminho" faz os nós que faltam pulsarem; Aprender acende o nó sem recarregar a página;
//   - A14: o caminho de herança é tracejado, sem a gravura, e a carta diz que não é técnica utilizável; a herança
//     suspensa diz "você já sabe, falta fôlego";
//   - arrastar move, pinça e roda aproximam; sem busca nem filtro por Via ou galho (decisão do Erick, 22/12: o jogador
//     navega arrastando e aproximando) — os nós se abrem pelo toque ou pelo teclado (Enter);
//   - na missão, o painel Técnicas é a MESMA teia em modo uso: nó aceso → Usar (custo de PE) escreve no campo; nó
//     apagado é só leitura; a lista do deck não aparece;
//   - nenhuma caixa dentro de caixa (regra 10), nada vaza para o lado e nenhum erro de JavaScript;
//   - PR4b, no fim (360×640): "Refazer a Árvore" recusa em missão sem mudar nada; fora dela, a confirmação mostra a
//     prévia, o 1º é grátis, o saldo volta cheio sem recarregar, heranças ficam e o próximo cobra Runas.
// Servidor local, modo falso, banco temporário e a flag LIGADA:
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 FEATURE_ARVORE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 > /tmp/ux-arvore.json
//   node scripts/ux/checar-arvore.mjs /tmp/ux-arvore.json [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/ux-arvore.json", "utf8"));
const out = process.argv[3] || "/tmp/telas-ci/arvore";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

// Mesma régua do checar-herois-tecnicas: caixa = borda nos quatro lados; controles e peças redondas não contam.
function caixasAninhadas(raizes) {
  const caixa = (e) => {
    if (!e.checkVisibility || !e.checkVisibility()) return false;
    if (e instanceof SVGElement) return false;
    const st = getComputedStyle(e);
    const lados = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(st["border" + l + "Width"]) > 0
      && st["border" + l + "Style"] !== "none" && st["border" + l + "Color"] !== "rgba(0, 0, 0, 0)");
    if (!lados) return false;
    const r = e.getBoundingClientRect();
    if (r.height < 16) return false;
    const raio = parseFloat(st.borderTopLeftRadius) || 0;
    return raio < 0.4 * Math.min(r.width, r.height);
  };
  const folha = (e) => e.matches("button, input, select, textarea, summary");
  const achados = [];
  for (const sel of raizes) {
    const raiz = document.querySelector(sel);
    if (!raiz) continue;
    raiz.querySelectorAll("*").forEach((e) => {
      if (!caixa(e) || folha(e)) return;
      for (let pai = e.parentElement; pai && pai !== raiz.parentElement; pai = pai.parentElement) {
        if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
      }
    });
  }
  return [...new Set(achados)];
}

// Na página: os nós desenhados (centro e raio na tela), os que estão dentro do palco e as sobreposições.
function medirTeia(raizSel) {
  const raiz = document.querySelector(raizSel);
  const palco = raiz.querySelector(".arv-palco").getBoundingClientRect();
  const nos = [...raiz.querySelectorAll(".arv-no[data-no]")].map((g) => {
    const m = g.querySelector(".arv-miolo").getBoundingClientRect();
    const t = g.querySelector(".arv-toque").getBoundingClientRect();
    const rot = g.querySelector(".arv-rotulo");
    const rr = rot && getComputedStyle(rot).display !== "none" ? rot.getBoundingClientRect() : null;
    return { id: g.dataset.no, estado: g.dataset.estado, x: m.x + m.width / 2, y: m.y + m.height / 2, r: m.width / 2, toque: t.width,
      rotulo: rr && rr.width ? { l: rr.left, r: rr.right, t: rr.top, b: rr.bottom } : null,
      // A marca do nó: o ícone pintado (fase-icones-tecnicas-arvore), quando há, ou o selo desenhado; nunca as duas.
      icone: g.querySelector(".arv-icone") ? g.querySelector(".arv-icone").getAttribute("href").split("?")[0] : "",
      temSelo: Boolean(g.querySelector(".arv-selo")),
      selo: (g.querySelector(".arv-icone") ? "icone:" + g.querySelector(".arv-icone").getAttribute("href").split("?")[0]
        : (g.querySelector(".arv-selo") ? g.querySelector(".arv-selo").innerHTML : "")) + "|" + (g.querySelector(".arv-moldura") || {}).getAttribute?.("d") };
  });
  const dentro = nos.filter((n) => n.x > palco.left && n.x < palco.right && n.y > palco.top && n.y < palco.bottom);
  let colados = 0;
  let menor = Infinity;
  for (let i = 0; i < nos.length; i++) for (let j = i + 1; j < nos.length; j++) {
    const a = nos[i], b = nos[j];
    const d = Math.hypot(a.x - b.x, a.y - b.y);
    const folga = d - a.r - b.r;
    menor = Math.min(menor, folga);
    if (folga < 2) colados++;
  }
  let rotulos = 0;
  const comRotulo = dentro.filter((n) => n.rotulo);
  for (let i = 0; i < comRotulo.length; i++) for (let j = i + 1; j < comRotulo.length; j++) {
    const a = comRotulo[i].rotulo, b = comRotulo[j].rotulo;
    if (a.l < b.r - 1 && b.l < a.r - 1 && a.t < b.b - 1 && b.t < a.b - 1) rotulos++;
  }
  const comSelo = nos.filter((n) => n.estado !== "caminho");
  return { total: nos.length, dentro: dentro.length, colados, menorFolga: Math.round(menor), rotulosSobrepostos: rotulos,
    toqueMin: Math.min(...dentro.map((n) => n.toque)), selosUnicos: new Set(comSelo.map((n) => n.selo)).size, comSelo: comSelo.length,
    comIcone: comSelo.filter((n) => n.icone).map((n) => n.icone), ambos: comSelo.filter((n) => n.icone && n.temSelo).length,
    semMarca: comSelo.filter((n) => !n.icone && !n.temSelo).length,
    caminhoComIcone: nos.filter((n) => n.estado === "caminho" && n.icone).length,
    palco: { l: palco.left, t: palco.top, w: palco.width, h: palco.height } };
}

async function tocarNo(p, raizSel, id, toque) {
  const pos = await p.evaluate(([sel, no]) => {
    document.querySelector(`${sel} .arv-palco`).scrollIntoView({ block: "center" });
    const g = document.querySelector(`${sel} .arv-no[data-no="${no}"] .arv-miolo`);
    if (!g) return null;
    const r = g.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  }, [raizSel, id]);
  if (!pos) return false;
  if (toque) await p.touchscreen.tap(pos.x, pos.y); else await p.mouse.click(pos.x, pos.y);
  await p.waitForTimeout(250);
  return true;
}

// Sem busca (QA de 22/12): o nó abre pelo teclado (foco + Enter), e a câmera desliza para ele não ficar atrás do pergaminho.
async function abrirNo(p, raizSel, id) {
  await p.evaluate(([sel, no]) => {
    const g = document.querySelector(`${sel} .arv-no[data-no="${no}"]`);
    if (!g) return;
    g.focus();
    g.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  }, [raizSel, id]);
  await p.waitForTimeout(300);
}

const cartaTexto = (p, raizSel) => p.evaluate((sel) => {
  const c = document.querySelector(`${sel} .arv-carta`);
  if (!c || c.dataset.vazia !== undefined) return null;
  const r = c.getBoundingClientRect();
  const fonte = Math.min(...[...c.querySelectorAll("p, li, h3, dd, dt")].filter((e) => e.textContent.trim()).map((e) => parseFloat(getComputedStyle(e).fontSize)));
  return { texto: c.innerText, w: r.width, h: r.height, top: r.top, bottom: r.bottom, left: r.left, right: r.right, fonte,
    botoes: [...c.querySelectorAll("button")].map((b) => ({ t: b.textContent.trim(), off: b.disabled, h: b.getBoundingClientRect().height })) };
}, raizSel);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const celular = w < 1024;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem"), null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(600);
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  // A teia só baixa quando a aba abre (fora da primeira tela).
  const antes = await p.evaluate(() => performance.getEntriesByType("resource").some((r) => r.name.includes("/static/arvore.js")));
  ok(!antes, `${tag}: arvore.js não vem na primeira tela`);
  if (celular) await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
  await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
  await p.waitForFunction(() => document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length > 0, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(500);
  const R = "#tecnicas-hub";
  await p.evaluate(() => document.querySelector("#tecnicas-hub .arvore").scrollIntoView({ block: "start" }));
  await p.waitForTimeout(200);
  const base = await p.evaluate(() => ({
    nos: document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length,
    portoes: document.querySelectorAll("#tecnicas-hub .arv-portao").length,
    medalhao: Boolean(document.querySelector("#tecnicas-hub .arv-medalhao")),
    deck: document.querySelectorAll("#tecnicas-hub .tec-carta, #tecnicas-hub .tec-mao").length,
    numeros: [...document.querySelectorAll("#tecnicas-hub .arv-numeros [data-numero]")].map((e) => e.dataset.numero + ":" + e.innerText.replace(/\s+/g, " ").trim()),
    troncos: document.querySelectorAll("#tecnicas-hub .arv-via-selo[data-via]").length,
    progresso: (document.querySelector('#tecnicas-hub .arv-via-selo[data-via="grimorio"]') || { getAttribute: () => "" }).getAttribute("aria-label") || "",
    filtros: document.querySelectorAll("#tecnicas-hub :is(.arv-chip, .arv-busca, .arv-troncos, .arv-galhos, .arv-resultados, input)").length,
    carregado: performance.getEntriesByType("resource").some((r) => r.name.includes("/static/arvore.js")),
  }));
  ok(base.nos === 209 && base.medalhao && base.portoes === 3, `${tag}: teia com 209 nós, a foto do herói no centro e 3 portões de Mestre (${base.nos}, ${base.portoes})`);
  ok(base.deck === 0, `${tag}: a lista-deck não aparece com a flag ligada`);
  ok(base.carregado, `${tag}: arvore.js baixou ao abrir a aba`);
  ok(base.numeros.some((n) => /^saldo:.*\d+\/\d+/.test(n)) && base.numeros.some((n) => /^pe:.*\d+\/\d+/.test(n)),
    `${tag}: cabeçalho com saldo e PE (${base.numeros.join(" · ")})`);
  // 11 selos desde o QA de 23/12 17:35: as 10 Vias e Qualquer Via (que ganhou selo, nome e painel como as outras).
  ok(base.troncos === 11 && /\d+ de \d+ acesos/.test(base.progresso), `${tag}: o progresso de cada Via no selo dela, os 11 (Grimório: ${base.progresso})`);
  ok(base.filtros === 0, `${tag}: sem busca nem filtro por Via ou galho (${base.filtros})`);

  const m = await p.evaluate(medirTeia, R);
  ok(m.colados === 0, `${tag}: nenhum nó encosta em outro (folga mínima ${m.menorFolga} px entre nós)`);
  ok(m.dentro >= 4 && m.toqueMin >= 44, `${tag}: no zoom de abertura, ${m.dentro} nós à vista com toque ≥ 44 px (menor ${Math.round(m.toqueMin)} px)`);
  ok(m.rotulosSobrepostos === 0, `${tag}: rótulos à vista sem sobreposição`);
  // Antes dos ícones pintados: "≥ 200 selos desenhados, nenhum repetido". Agora a marca de cada nó é o ícone OU o selo
  // (nunca as duas, nunca nenhuma), e o conjunto continua sem repetição.
  ok(m.selosUnicos === m.comSelo && m.comSelo >= 200 && m.ambos === 0 && m.semMarca === 0,
    `${tag}: ${m.selosUnicos} marcas (ícone ou selo), nenhuma repetida (${m.comSelo} nós; ${m.comIcone.length} com ícone)`);
  ok(m.comIcone.length >= 80 && m.caminhoComIcone === 0, `${tag}: ${m.comIcone.length} nós com ícone pintado; caminho de herança segue sem gravura`);
  const icones = await p.evaluate(async (urls) => {
    const r = await Promise.all(urls.map((u) => fetch(u).then((x) => x.ok && /image\/webp/.test(x.headers.get("content-type") || ""))));
    return r.filter(Boolean).length;
  }, m.comIcone);
  ok(icones === m.comIcone.length, `${tag}: todo ícone da teia carrega (${icones}/${m.comIcone.length} image/webp)`);
  await p.screenshot({ path: `${out}/arvore-${tag}.png` });

  // Carta de um nó disponível (Enter → câmera vai até ele → toque real no nó).
  await abrirNo(p, R, "grimorio_vida_falsa");
  await p.evaluate(() => document.querySelector("#tecnicas-hub .arv-carta-fechar")?.click());
  await p.waitForTimeout(150);
  ok(await tocarNo(p, R, "grimorio_vida_falsa", celular), `${tag}: tocar no nó (pointer real)`);
  let carta = await cartaTexto(p, R);
  ok(carta && /Vida Falsa/.test(carta.texto) && /Custo/.test(carta.texto) && /Pronta para aprender|Aceso/.test(carta.texto),
    `${tag}: a carta abre com nome, custo e estado`);
  ok(carta && carta.fonte >= 12 && carta.left >= -1 && carta.right <= w + 1 && carta.bottom <= h + 1, `${tag}: carta legível (fonte ≥ ${carta && Math.round(carta.fonte)} px) e inteira na tela`);
  const arte = await p.evaluate(() => {
    const img = document.querySelector("#tecnicas-hub .arv-carta .arv-carta-arte img");
    const r = img && img.getBoundingClientRect();
    return img ? { ok: img.complete && img.naturalWidth === 256, src: img.getAttribute("src"), lado: Math.round(r.width) } : null;
  });
  ok(arte && arte.ok && /grimorio_vida_falsa\.webp/.test(arte.src) && arte.lado >= 72,
    `${tag}: a carta mostra o ícone grande da técnica (${arte ? arte.lado + " px" : "sem imagem"})`);
  await p.screenshot({ path: `${out}/arvore-carta-${tag}.png` });

  // Travado: o que falta, itemizado.
  const travado = await p.evaluate(() => [...document.querySelectorAll('#tecnicas-hub .arv-no[data-estado="travado"]')].map((g) => g.dataset.no).find((id) => id.startsWith("grimorio_")));
  if (travado) {
    const nome = await p.evaluate((id) => document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"] .arv-rotulo`).textContent, travado);
    await p.evaluate(([id]) => {
      const g = document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"]`);
      g.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    }, [travado]);
    await p.waitForTimeout(200);
    carta = await cartaTexto(p, R);
    ok(carta && /O que falta/.test(carta.texto) && /(Ponto|Caminho|Atributo|Camada|Mestre|Taxa)/i.test(carta.texto), `${tag}: nó travado (${nome}) diz o que falta, itemizado`);
    const acender = await p.$(`${R} .arv-carta button:text("Acender o caminho")`);
    if (acender) {
      await acender.click();
      await p.waitForTimeout(600);
      const pulsam = await p.evaluate(() => document.querySelectorAll("#tecnicas-hub .arv-no[data-falta]").length);
      ok(pulsam >= 1, `${tag}: "Acender o caminho" mostra ${pulsam} nó(s) faltante(s) pulsando`);
      await p.screenshot({ path: `${out}/arvore-caminho-${tag}.png` });
    }
  }

  // A14 e suspensão.
  await abrirNo(p, R, "grimorio_raio_gelo");
  carta = await cartaTexto(p, R);
  const a14 = await p.evaluate(() => {
    const g = document.querySelector('#tecnicas-hub .arv-no[data-no="grimorio_raio_gelo"]');
    return { estado: g.dataset.estado, tracejado: getComputedStyle(g.querySelector(".arv-miolo")).strokeDasharray, semGravura: !g.querySelector(".arv-selo use") };
  });
  ok(a14.estado === "caminho" && a14.tracejado !== "none" && a14.semGravura && carta && /não é técnica utilizável/.test(carta.texto),
    `${tag}: A14 — caminho de herança tracejado, sem gravura, e a carta avisa`);
  const nomeSusp = await p.evaluate((id) => document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"] .arv-rotulo`).textContent, seed.suspenso);
  await p.evaluate((id) => document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"]`).dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })), seed.suspenso);
  await p.waitForTimeout(200);
  carta = await cartaTexto(p, R);
  ok(carta && /falta fôlego/i.test(carta.texto), `${tag}: herança suspensa (${nomeSusp}) mostra o motivo do motor`);

  // Pan, roda/pinça.
  const cam0 = await p.evaluate(() => document.querySelector("#tecnicas-hub .arv-mundo").getAttribute("transform"));
  const palco = m.palco;
  const cx = palco.l + palco.w / 2, cy = palco.t + palco.h / 2;
  await p.evaluate(([x, y]) => {
    const svg = document.querySelector("#tecnicas-hub .arv-palco svg");
    const ev = (tipo, id, px, py) => svg.dispatchEvent(new PointerEvent(tipo, { pointerId: id, clientX: px, clientY: py, bubbles: true, isPrimary: id === 1 }));
    ev("pointerdown", 1, x, y); ev("pointermove", 1, x + 30, y + 10); ev("pointermove", 1, x + 80, y + 40); ev("pointerup", 1, x + 80, y + 40);
  }, [cx, cy]);
  const cam1 = await p.evaluate(() => document.querySelector("#tecnicas-hub .arv-mundo").getAttribute("transform"));
  ok(cam1 !== cam0, `${tag}: arrastar move a teia`);
  await p.evaluate(([x, y]) => {
    const svg = document.querySelector("#tecnicas-hub .arv-palco svg");
    const ev = (tipo, id, px, py) => svg.dispatchEvent(new PointerEvent(tipo, { pointerId: id, clientX: px, clientY: py, bubbles: true }));
    ev("pointerdown", 1, x - 40, y); ev("pointerdown", 2, x + 40, y);
    ev("pointermove", 1, x - 60, y); ev("pointermove", 2, x + 60, y); ev("pointermove", 1, x - 90, y); ev("pointermove", 2, x + 90, y);
    ev("pointerup", 1, x - 90, y); ev("pointerup", 2, x + 90, y);
  }, [cx, cy]);
  const k = (t) => parseFloat(/scale\(([\d.]+)/.exec(t)[1]);
  const cam2 = await p.evaluate(() => document.querySelector("#tecnicas-hub .arv-mundo").getAttribute("transform"));
  ok(k(cam2) > k(cam1), `${tag}: pinça aproxima (${k(cam1).toFixed(2)} → ${k(cam2).toFixed(2)})`);


  // Aprender sem recarregar (só na primeira resolução: a semente é uma só e o nó fica aceso).
  if (tag === "360x640") {
    await p.evaluate(() => { window.__semRecarregar = 1; });
    const alvo = await p.evaluate(() => {
      const g = [...document.querySelectorAll('#tecnicas-hub .arv-no[data-estado="disponivel"]')].find((x) => x.dataset.via === "grimorio");
      return g ? { id: g.dataset.no, nome: [...g.querySelectorAll(".arv-rotulo tspan")].map((t) => t.textContent).join(" ") } : null;
    });
    ok(Boolean(alvo), `${tag}: há nó disponível na Via do herói${alvo ? " (" + alvo.nome + ")" : ""}`);
    if (alvo) await abrirNo(p, R, alvo.id);
    const botao = alvo && await p.$(`${R} .arv-carta .arv-aprender`);
    ok(Boolean(botao), `${tag}: carta do nó disponível tem Aprender`);
    if (botao) {
      await botao.click();
      await p.waitForFunction((id) => document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"]`)?.dataset.estado === "aceso", alvo.id, { timeout: 5000 }).catch(() => {});
      const depois = await p.evaluate((id) => ({ estado: document.querySelector(`#tecnicas-hub .arv-no[data-no="${id}"]`).dataset.estado,
        mesma: window.__semRecarregar === 1, saldo: document.querySelector('#tecnicas-hub [data-numero="saldo"]').innerText }), alvo.id);
      ok(depois.estado === "aceso" && depois.mesma, `${tag}: Aprender acende o nó sem recarregar a página (saldo ${depois.saldo.replace(/\s+/g, " ")})`);
    }
  }

  const geral = await p.evaluate(caixasAninhadas, ["#tecnicas-hub"]);
  ok(!geral.length, `${tag}: nenhuma caixa dentro de caixa na teia${geral.length ? " (" + geral.join(", ") + ")" : ""}`);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: nada vaza para o lado`);

  // Modo uso na missão: a mesma teia; aceso → Usar escreve no campo; apagado → só leitura.
  await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga);
  await p.waitForTimeout(1500);
  const cont = await p.$("#retomar-dialog[open] [data-retomar=continuar]");
  if (cont) { await cont.click(); await p.waitForTimeout(800); }
  if (celular) await p.click('.jogo-folha-botao[data-folha-aba="tab-tecnicas"]').catch(() => {});
  else await p.click("#tab-tecnicas").catch(() => {});
  await p.waitForFunction(() => document.querySelectorAll("#painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(500);
  const M = "#painel-tecnicas";
  const uso = await p.evaluate(() => ({ modo: document.querySelector("#painel-tecnicas .arvore")?.dataset.modo, lista: document.querySelectorAll("#painel-tecnicas .tj-tecnicas-lista").length,
    nos: document.querySelectorAll("#painel-tecnicas .arv-no[data-no]").length, pe: document.querySelector('#painel-tecnicas [data-numero="pe"]')?.innerText || "" }));
  ok(uso.modo === "usar" && uso.nos === 209 && uso.lista === 0, `${tag}: na missão, Técnicas abre a mesma teia em modo uso, sem a lista-deck (PE ${uso.pe.replace(/\s+/g, " ")})`);
  await p.screenshot({ path: `${out}/arvore-missao-${tag}.png` });
  if (uso.nos) {
    await abrirNo(p, M, "grimorio_centelha");
    carta = await cartaTexto(p, M);
    const usar = carta && carta.botoes.find((x) => /^Usar/.test(x.t));
    ok(Boolean(usar) && usar.h >= 44, `${tag}: nó aceso na missão tem "${usar ? usar.t : "Usar"}" com o custo de PE`);
    if (usar && !usar.off) {
      await p.click(`${M} .arv-carta button:text("${usar.t}")`);
      await p.waitForTimeout(300);
      const texto = await p.inputValue("#texto");
      ok(/^Uso Centelha/.test(texto), `${tag}: Usar escreve a técnica no campo ("${texto}")`);
      await p.fill("#texto", "");
      // Usar fecha a Árvore em tela cheia (para o campo ficar à vista, também no computador): reabre para seguir.
      if (celular) await p.click('.jogo-folha-botao[data-folha-aba="tab-tecnicas"]').catch(() => {});
      else await p.click("#tab-tecnicas").catch(() => {});
      await p.waitForTimeout(300);
    }
    await abrirNo(p, M, "grimorio_bola_brasa");
    carta = await cartaTexto(p, M);
    ok(carta && /só leitura/.test(carta.texto) && !carta.botoes.some((x) => /Aprender|Usar/.test(x.t)), `${tag}: nó apagado na missão é só leitura`);
    await p.screenshot({ path: `${out}/arvore-missao-carta-${tag}.png` });
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}

// PR4b — respec mínimo (360×640, no fim porque abandona a missão semeada).
{
  const H = { Authorization: "Bearer " + seed.token, "content-type": "application/json" };
  const api = (u, corpo) => fetch(BASE + u, { method: corpo ? "POST" : "GET", headers: H, body: corpo ? JSON.stringify(corpo) : undefined }).then((r) => r.json());
  const abrirHub = async () => {
    const ctx = await b.newContext({ viewport: { width: 360, height: 640 }, reducedMotion: "reduce", isMobile: true, hasTouch: true });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    const erros = [];
    p.on("pageerror", (e) => erros.push(e.message));
    await p.goto(BASE + "/");
    await p.waitForFunction(() => document.querySelector("#personagens .card-personagem"), null, { timeout: 10000 }).catch(() => {});
    await p.waitForTimeout(600);
    const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
    if (dica) await dica.click();
    await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
    await p.waitForTimeout(400);
    await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
    await p.waitForFunction(() => document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length > 0, null, { timeout: 10000 }).catch(() => {});
    await p.evaluate(() => document.querySelector("#tecnicas-hub .arvore").scrollIntoView({ block: "start" }));
    await p.waitForTimeout(300);
    return { ctx, p, erros };
  };
  const saldo = (p) => p.evaluate(() => document.querySelector("#tecnicas-hub .arv-numeros b").textContent.replace(/\s+/g, " "));
  let { ctx, p, erros } = await abrirHub();
  const antes = await saldo(p);
  const botao = await p.$("#tecnicas-hub .arv-refazer");
  ok(botao && (await botao.boundingBox()).height >= 44, `respec: botão "Refazer a Árvore" no cabeçalho, toque ≥ 44`);
  if (botao) await botao.click();
  await p.waitForTimeout(800);
  ok(/só fora da missão/.test(await p.evaluate(() => document.body.innerText)) && !(await p.$("dialog.confirmar[open]")),
    "respec: em missão recusa com o motivo, sem abrir confirmação");
  ok((await saldo(p)) === antes, `respec: em missão o saldo fica (${antes})`);
  await p.screenshot({ path: `${out}/respec-em-missao-360x640.png` });
  await ctx.close();
  const abandono = await api(`/api/sagas/${seed.saga}/abandonar`, {});
  ok(abandono && !abandono.erro, "respec: missão abandonada pela rota de sempre");
  ({ ctx, p, erros } = await abrirHub());
  await p.click("#tecnicas-hub .arv-refazer");
  await p.waitForTimeout(600);
  const dialogo = await p.evaluate(() => { const d = document.querySelector("dialog.confirmar[open]"); return d && d.innerText; });
  ok(dialogo && /Voltam \d+ ponto/.test(dialogo) && /Apagam:/.test(dialogo) && /Deixam de valer/.test(dialogo) && /grátis/.test(dialogo),
    "respec: a confirmação mostra a prévia (pontos, nós que apagam, Mestre, 1º grátis)");
  await p.screenshot({ path: `${out}/respec-previa-360x640.png` });
  await p.click('dialog.confirmar [data-resposta="sim"]');
  await p.waitForTimeout(1200);
  const depois = await saldo(p);
  ok(/^(\d+)\/\1$/.test(depois) && depois !== antes, `respec: saldo volta cheio sem recarregar (${antes} → ${depois})`);
  await p.screenshot({ path: `${out}/respec-feito-360x640.png` });
  const estado = await api(`/api/personagens/${seed.ficha}/arvore`);
  const estados = Object.fromEntries(estado.nos.map((n) => [n.id, n.estado]));
  ok(estados.grimorio_sopro_geada === "heranca" && estados.grimorio_raio_gelo === "caminho" && estados[seed.suspenso] === "suspenso",
    "respec: herança, caminho de herança e herança suspensa ficam");
  const previa = await api(`/api/personagens/${seed.ficha}/arvore/respec/previa`, {});
  ok(previa.respecsFeitos === 1 && previa.custo === 150, `respec: o próximo cobra Runas do rank C (${previa.custo})`);
  ok(!erros.length, `respec: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
