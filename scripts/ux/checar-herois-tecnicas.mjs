// Redesenho de Heróis e Técnicas (19/12) no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - Heróis no computador é mestre-detalhe: a coluna dos heróis à esquerda, o herói escolhido à direita na largura que
//     sobra, os dois começando na mesma altura (o bloco "Convide um amigo" abria um vão gigante e empurrava o herói);
//   - no celular, um cartão de herói por vez, inteiro na tela, com classe, nível, vida e XP (nada some);
//   - o convite fica no fim da coluna, logo depois do bloco anterior, com o link e "Copiar link" na mesma linha;
//   - nenhum botão de missão em Heróis (Jogar, Continuar, Preparar…: a missão começa em Aventuras), nem o cartão de
//     retomada, nem o "Próximo passo", e nenhum botão repetido com o mesmo rótulo;
//   - Técnicas: no computador a busca e os filtros aparecem inteiros e o detalhe não corta o próprio botão; no celular
//     há uma seta de voltar só ("‹ Heróis") e as abas Mochila e Técnicas;
//   - nenhuma caixa dentro de caixa (regra 10) na lista, na Mochila e nas Técnicas. Caixa é um contêiner com borda
//     nos quatro lados. Não contam: os controles (botão, campo, seletor, resumo de detalhes), que são folhas; peças
//     redondas (medalhas, marcas e selos com raio de pelo menos 40% do lado menor); e traços finos de menos de 16 px
//     (barras de vida e de XP);
//   - nada vaza para o lado e não há erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   node scripts/ux/checar-herois-tecnicas.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/herois-tecnicas";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// Uma aventura começada: antes ela punha o cartão "Continuar" no topo de Heróis, que abria a missão direto.
const usuario = "herois" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
ok(Boolean(token && ficha.id && saga.id), "semente: conta, herói e uma aventura começada");

// Roda na página: caixas (borda nos quatro lados) dentro de outras caixas, a partir de cada raiz.
function caixasAninhadas(raizes) {
  const caixa = (e) => {
    if (!e.checkVisibility || !e.checkVisibility()) return false;
    const s = getComputedStyle(e);
    const lados = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(s["border" + l + "Width"]) > 0
      && s["border" + l + "Style"] !== "none" && s["border" + l + "Color"] !== "rgba(0, 0, 0, 0)");
    if (!lados) return false;
    const r = e.getBoundingClientRect();
    if (r.height < 16) return false;
    const raio = parseFloat(s.borderTopLeftRadius) || 0;
    return raio < 0.4 * Math.min(r.width, r.height);
  };
  const folha = (e) => e.matches("button, input, select, textarea, summary, label.chip-escolha");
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

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const celular = w < 1024;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem"), null, { timeout: 8000 }).catch(() => {});
  await p.waitForFunction(() => !document.querySelector("#retorno-diario").hidden, null, { timeout: 5000 }).catch(() => {});
  await p.waitForTimeout(800);
  await p.screenshot({ path: `${out}/herois-${tag}.png`, fullPage: true });

  // Nenhum botão de missão em Heróis e nenhum botão repetido.
  const botoes = await p.evaluate(() => {
    const vis = (sel) => [...document.querySelectorAll(sel)].filter((e) => e.checkVisibility());
    const rotulo = (e) => (e.getAttribute("aria-label") || e.textContent).replace(/\s+/g, " ").trim();
    const todos = vis("#tela-herois button, #pendencias button").filter((e) => !e.closest(".tecnicas-hub, #cidade-inventario"));
    const missao = todos.filter((e) => /^(jogar|continuar|preparar|iniciar|recomeçar)\b/i.test(rotulo(e))).map(rotulo);
    const contagem = {};
    todos.forEach((e) => { const r = rotulo(e); contagem[r] = (contagem[r] || 0) + 1; });
    return {
      missao,
      repetidos: Object.entries(contagem).filter(([, n]) => n > 1).map(([r]) => r),
      retomada: vis(".pendencia-continuar").length,
      proximo: Boolean(document.querySelector("#proximo-passo")),
    };
  });
  ok(!botoes.missao.length && !botoes.retomada && !botoes.proximo,
    `${tag}: Heróis sem botão de missão, sem o cartão "Continuar" e sem "Próximo passo"${botoes.missao.length ? " (" + botoes.missao.join(", ") + ")" : ""}`);
  ok(!botoes.repetidos.length, `${tag}: nenhum botão repetido em Heróis${botoes.repetidos.length ? " (" + botoes.repetidos.join(", ") + ")" : ""}`);

  // Convite no fim da coluna, logo depois do bloco anterior, com o link e "Copiar link" lado a lado.
  const convite = await p.evaluate(() => {
    const ret = document.querySelector("#retorno-diario");
    if (!ret || ret.hidden) return null;
    let ant = ret.previousElementSibling;
    while (ant && !ant.checkVisibility()) ant = ant.previousElementSibling;
    const campo = ret.querySelector(".convite-amigo input");
    const copiar = ret.querySelector(".convite-amigo button");
    return {
      naColuna: Boolean(ret.closest(".herois-fila")),
      vao: ant ? Math.round(ret.getBoundingClientRect().top - ant.getBoundingClientRect().bottom) : 0,
      linha: campo && copiar ? Math.abs(campo.getBoundingClientRect().top + campo.offsetHeight / 2 - copiar.getBoundingClientRect().top - copiar.offsetHeight / 2) : 99,
      dentro: ret.getBoundingClientRect().right <= innerWidth + 0.5,
    };
  });
  ok(convite && convite.naColuna && convite.vao <= 24 && convite.linha <= 8 && convite.dentro,
    `${tag}: convite no fim da coluna dos heróis, vão de ${convite ? convite.vao : "?"} px, link e "Copiar link" na mesma linha`);

  if (celular) {
    const cartao = await p.evaluate(() => {
      const c = document.querySelector("#personagens .card-personagem");
      const r = c.getBoundingClientRect();
      const vis = (sel) => Boolean(c.querySelector(sel) && c.querySelector(sel).checkVisibility());
      return { dentro: r.left >= -0.5 && r.right <= innerWidth + 0.5, classe: vis(".ficha-classe"), vida: vis(".ficha-vida .barra-vida"), xp: vis(".ficha-xp .barra-xp"),
        nivel: /nível \d/.test(c.textContent) };
    });
    ok(Object.values(cartao).every(Boolean), `${tag}: cartão do herói inteiro na tela, com classe, nível, vida e XP (${JSON.stringify(cartao)})`);
    await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
    await p.waitForTimeout(900);
  } else {
    const md = await p.evaluate(() => {
      const fila = document.querySelector("#tela-herois .herois-fila").getBoundingClientRect();
      const hub = document.querySelector("#hub").getBoundingClientRect();
      const tela = document.querySelector("#tela-herois").getBoundingClientRect();
      const card = document.querySelector("#personagens .card-personagem").getBoundingClientRect();
      return { lado: fila.right <= hub.left, largura: hub.width / tela.width, topo: Math.abs(hub.top - fila.top), card: card.width };
    });
    ok(md.lado && md.largura >= 0.6 && md.topo <= 48 && md.card <= 24 * 16,
      `${tag}: mestre-detalhe, heróis à esquerda e o herói à direita com ${Math.round(md.largura * 100)}% da largura, topos a ${Math.round(md.topo)} px, cartão de ${Math.round(md.card)} px`);
  }
  await p.screenshot({ path: `${out}/mochila-${tag}.png`, fullPage: true });
  const vazaMochila = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  const aninhadasLista = await p.evaluate(caixasAninhadas, ["#tela-herois .herois-fila", "#hub"]);
  ok(!aninhadasLista.length, `${tag}: nenhuma caixa dentro de caixa na lista e na Mochila${aninhadasLista.length ? " (" + aninhadasLista.slice(0, 4).join("; ") + ")" : ""}`);

  // Técnicas.
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
  await p.waitForFunction(() => document.querySelector(".tecnicas-hub .tec-carta"), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(800);
  await p.screenshot({ path: `${out}/tecnicas-${tag}.png`, fullPage: true });
  const tec = await p.evaluate(() => {
    const vis = (sel) => [...document.querySelectorAll(sel)].filter((e) => e.checkVisibility());
    const filtros = document.querySelector(".tecnicas-hub .tec-filtros");
    const caixaF = filtros ? filtros.getBoundingClientRect() : null;
    const det = document.querySelector(".tecnicas-hub .tec-col-detalhe");
    return {
      cartas: vis(".tecnicas-hub .tec-carta").length,
      setas: vis("#hub .hub-voltar, .tecnicas-hub .tec-voltar").length,
      abasHeroi: Boolean(document.querySelector("#hub > [role='tablist']")?.checkVisibility()),
      filtrosInteiros: filtros ? [...filtros.children].every((c) => c.getBoundingClientRect().right <= caixaF.right + 0.5) : false,
      detalheInteiro: !det || !det.checkVisibility() || det.scrollHeight <= det.clientHeight + 1,
    };
  });
  ok(tec.cartas > 0 && tec.abasHeroi, `${tag}: Técnicas em cartas (${tec.cartas}) com as abas Mochila e Técnicas à vista`);
  if (celular) ok(tec.setas === 1, `${tag}: uma seta de voltar só nas Técnicas (${tec.setas})`);
  else ok(tec.filtrosInteiros && tec.detalheInteiro, `${tag}: filtros inteiros e o detalhe da técnica sem corte`);
  const aninhadasTec = await p.evaluate(caixasAninhadas, ["#hub-painel-tecnicas"]);
  ok(!aninhadasTec.length, `${tag}: nenhuma caixa dentro de caixa nas Técnicas${aninhadasTec.length ? " (" + aninhadasTec.slice(0, 4).join("; ") + ")" : ""}`);
  if (celular) {
    for (const [i, nome] of [[1, "trilha"], [2, "mestres"]]) {
      await p.evaluate((i) => document.querySelectorAll(".tecnicas-hub .tec-aba")[i]?.click(), i);
      await p.waitForTimeout(500);
      await p.screenshot({ path: `${out}/tecnicas-${nome}-${tag}.png`, fullPage: true });
      const an = await p.evaluate(caixasAninhadas, ["#hub-painel-tecnicas"]);
      const vaza = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      ok(!an.length && vaza <= 0, `${tag}: aba ${nome} sem caixa dentro de caixa e sem vazar${an.length ? " (" + an.slice(0, 4).join("; ") + ")" : ""}`);
    }
  }
  const vazaTec = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  ok(vazaMochila <= 0 && vazaTec <= 0, `${tag}: nada vaza para o lado (Mochila ${vazaMochila}, Técnicas ${vazaTec})`);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
