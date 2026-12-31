// Loja, Parte 2 (QA do Erick no celular, 22/12): abas compactas e cartões de Diamantes.
// Abre a Loja de verdade em 360×640, 412×892 e 1366×768, vai à aba Diamantes e confere:
//   1. celular: as abas em no máximo 2 linhas e o bloco com até 120 px (antes: 3 linhas, 167 px), rótulos inteiros,
//      fonte >= 13 px e alvo de toque >= 44 px; computador: abas numa linha (Parte 1 não regride);
//   2. sem linha dobrada: nenhum cartão do topo da aba (Pro, Pacote Inicial) com borda + anel interno (box-shadow inset);
//   3. os 4 pacotes: arte com >= 110 px de lado (2,5× os 44 de antes; 112 no 360 com 2 colunas), cantos arredondados (border-radius >= 8 px), respiro em volta
//      (>= 12 px até a borda do cartão), ordem imagem → nome → "N Diamantes" → botão;
//      cartão 388 (Auditoria 108, R46): sem conta de vendedor no cartão; só o maior pacote tem o selo "15% a menos",
//      dentro do cartão e sem cobrir o nome, e nunca "bônus";
//   7. (cartão 388, R48) na aba Equipamentos, o rótulo "Só o que minha classe usa" tem >= 44 px de altura e o toque no
//      texto do rótulo (longe da caixinha) marca a caixinha;
//   4. o botão é o preço ("R$ 11,90"), sem "Comprar" no cartão, e é ele que compra: o clique leva ao passo do Pix;
//   5. simetria: botões-preço alinhados em cada linha de cartões e a quantidade numa linha só;
//   6. sem transbordo lateral e sem erro de página.
// Uso: NODE_PATH=/tmp/pw/node_modules BASE=http://127.0.0.1:8765 node scripts/ux/checar-loja-diamantes.mjs /tmp/telas-loja-diamantes
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-loja-diamantes";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
const nota = (m) => console.log("  ..    " + m);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

// Cartão 388 (R46): a 4ª coluna é o selo de desconto, só no maior pacote (conta pinada em test_cartao204_diamantes).
const PACOTES = [["Punhado", "100", "R$ 4,90", ""], ["Bolsa", "250", "R$ 11,90", ""],
  ["Baú", "550", "R$ 24,90", ""], ["Tesouro", "1.200", "R$ 49,90", "15% a menos"]];

function medir() {
  const d = document.querySelector("#loja-dialog");
  const abas = d.querySelector(".loja-abas");
  const ra = abas.getBoundingClientRect();
  const botoes = [...abas.querySelectorAll('[role="tab"]')].filter((b) => b.checkVisibility());
  const topos = new Set(botoes.map((b) => Math.round(b.getBoundingClientRect().top)));
  const quebrados = botoes.filter((b) => { const l = b.querySelector(".aba-rotulo") || b; return l.getClientRects().length > 1 || l.scrollWidth > l.clientWidth + 1; }).map((b) => b.textContent.trim());
  const menorToque = Math.min(...botoes.map((b) => b.getBoundingClientRect().height));
  const temBorda = (s) => ["Top", "Right", "Bottom", "Left"].some((l) => s["border" + l + "Style"] !== "none" && parseFloat(s["border" + l + "Width"]) > 0);
  const dobrados = [...d.querySelectorAll(".dia-destaques > *, .dia-destino")].filter((e) => e.checkVisibility())
    .filter((e) => { const s = getComputedStyle(e); return temBorda(s) && /inset/.test(s.boxShadow); }).map((e) => e.className);
  const cartoes = [...d.querySelectorAll(".dia-pacotes > .dia-pacote")].map((li) => {
    const rl = li.getBoundingClientRect();
    const img = li.querySelector("img");
    const ri = img ? img.getBoundingClientRect() : { width: 0, height: 0, left: 0, right: 0, top: 0 };
    const btn = li.querySelector("button");
    const ordem = [...li.children].map((c) => c.tagName === "IMG" ? "img" : c.tagName === "BUTTON" ? "botao" : c.classList.contains("dia-nome") ? "nome" : c.classList.contains("dia-qtd") ? "qtd" : c.classList.contains("dia-desconto") ? "selo" : c.className || c.tagName);
    return {
      nome: (li.querySelector(".dia-nome") || {}).textContent || "", qtd: (li.querySelector(".dia-qtd") || {}).textContent || "",
      selo: ((li.querySelector(".dia-desconto") || {}).textContent || "").replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim(),
      seloDentro: (() => { const s = li.querySelector(".dia-desconto"); if (!s) return true; const r = s.getBoundingClientRect(); const n = li.querySelector(".dia-nome").getBoundingClientRect();
        return r.left >= rl.left && r.right <= rl.right && r.top >= rl.top && (r.bottom <= n.top || r.top >= n.bottom); })(),
      conta: /a cada 100|abaixo do/.test(li.textContent),
      botao: btn ? btn.textContent.replace(/\u00a0/g, " ").trim() : "", botaoDesligado: btn ? btn.disabled : true, temComprar: /Comprar/i.test(li.textContent),
      arte: { w: Math.round(ri.width), h: Math.round(ri.height), raio: img ? parseFloat(getComputedStyle(img).borderTopLeftRadius) : 0,
        carregada: img ? img.complete && img.naturalWidth > 0 : false, src: img ? img.getAttribute("src") : "", natural: img ? img.naturalWidth : 0 },
      respiro: Math.round(Math.min(ri.left - rl.left, rl.right - ri.right, ri.top - rl.top)),
      cartaoRaio: parseFloat(getComputedStyle(li).borderTopLeftRadius), largura: Math.round(rl.width), topo: Math.round(rl.top), ordem,
      qtdLinhas: (() => { const q = li.querySelector(".dia-qtd"); if (!q) return 0; const r = document.createRange(); r.selectNodeContents(q); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size; })(),
      botaoTopo: btn ? Math.round(btn.getBoundingClientRect().top) : -1,
    };
  });
  const colunas = new Set(cartoes.map((c) => c.topo)).size;
  const dr = d.getBoundingClientRect();
  return { vw: innerWidth, docW: document.documentElement.scrollWidth, dialogo: { left: Math.round(dr.left), right: Math.round(dr.right) },
    abas: { n: botoes.length, linhas: topos.size, altura: Math.round(ra.height), quebrados, rola: abas.scrollWidth > abas.clientWidth + 1,
      fonte: botoes[0] ? parseFloat(getComputedStyle(botoes[0]).fontSize) : 0, menorToque: Math.round(menorToque) },
    dobrados, cartoes, linhasDeCartoes: colunas };
}

const usuario = "diam" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
if (!token || !ficha.id) { console.error("semente falhou", ficha); process.exit(2); }

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const resumo = {};
for (const [w, h] of [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const movel = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  const termo = p.locator("dialog.termo[open] button", { hasText: "Li e aceito" });
  if (await termo.count()) { await termo.click(); await p.waitForTimeout(500); }
  await p.evaluate(() => document.querySelector("#abrir-loja")?.click());
  await p.waitForSelector("#loja-dialog[open]");
  await p.waitForTimeout(1000);
  // Cartão 388 (R48): o rótulo inteiro da caixinha "Só o que minha classe usa" é o alvo, com 44 px.
  await p.evaluate(() => document.getElementById("loja-tab-equipamentos")?.click());
  const filtro = p.locator("#loja-dialog .loja-minha-classe");
  if (await filtro.waitFor({ state: "visible", timeout: 8000 }).then(() => true, () => false)) {
    await filtro.scrollIntoViewIfNeeded();
    const rf = await filtro.boundingBox();
    const caixa = await filtro.locator("input").boundingBox();
    const antes = await filtro.locator("input").isChecked();
    // Toca no fim do texto, longe da caixinha.
    await p.mouse.click(rf.x + rf.width - 6, rf.y + rf.height / 2);
    await p.waitForTimeout(300);
    const depois = await filtro.locator("input").isChecked();
    ok(rf.height >= 44 && caixa.width >= 20, `${tag}: "Só o que minha classe usa" com ${Math.round(rf.height)}px de alvo e caixinha de ${Math.round(caixa.width)}px`);
    ok(depois !== antes, `${tag}: tocar no texto do rótulo marca a caixinha`);
    if (depois !== antes) { await filtro.locator("input").click(); await p.waitForTimeout(300); }
  } else ok(false, `${tag}: filtro "Só o que minha classe usa" não apareceu na aba Equipamentos`);
  await p.evaluate(() => document.getElementById("loja-tab-diamantes")?.click());
  await p.waitForSelector("#loja-dialog .dia-pacote img");
  await p.waitForTimeout(900);
  const m = await p.evaluate(medir);
  resumo[tag] = m;
  await p.screenshot({ path: `${out}/dia-${tag}.png` });
  await p.locator("#loja-dialog .dia-pacotes").scrollIntoViewIfNeeded();
  await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/dia-pacotes-${tag}.png` });

  if (movel) {
    ok(m.abas.linhas <= 2 && m.abas.altura <= 120, `${tag}: ${m.abas.n} abas em ${m.abas.linhas} linha(s), bloco de ${m.abas.altura}px (teto 120; antes 167)`);
    ok(m.abas.quebrados.length === 0 && !m.abas.rola, `${tag}: rótulos das abas inteiros, sem rolar` + (m.abas.quebrados.length ? " → " + m.abas.quebrados.join(", ") : ""));
    ok(m.abas.fonte >= 13 && m.abas.menorToque >= 44, `${tag}: abas legíveis (${m.abas.fonte}px) e tocáveis (${m.abas.menorToque}px de altura)`);
  } else {
    ok(m.abas.linhas === 1 && !m.abas.rola && m.abas.quebrados.length === 0, `${tag}: ${m.abas.n} abas numa linha (Parte 1 não regride)`);
  }
  ok(m.dobrados.length === 0, `${tag}: sem linha dobrada nos cartões do topo` + (m.dobrados.length ? " → " + m.dobrados.join(", ") : ""));
  ok(m.cartoes.length === 4, `${tag}: 4 cartões de pacote (${m.cartoes.length})`);
  for (const [i, [nome, qtd, preco, vantagem]] of PACOTES.entries()) {
    const c = m.cartoes[i];
    if (!c) continue;
    ok(c.nome.includes(nome) && c.qtd === `${qtd} Diamantes`, `${tag} ${nome}: nome e "${qtd} Diamantes" (${c.nome} / ${c.qtd})`);
    ok(c.botao === preco && !c.temComprar, `${tag} ${nome}: o botão é o preço "${c.botao}", sem "Comprar"`);
    ok(c.ordem.join(">") === (vantagem ? "img>nome>qtd>selo>botao" : "img>nome>qtd>botao"), `${tag} ${nome}: ordem ${c.ordem.join(" > ")}`);
    ok(c.selo === vantagem && !c.conta && !/b[oô]nus/i.test(c.selo), `${tag} ${nome}: só Diamantes e preço, selo "${c.selo}" (sem conta de vendedor)`);
    ok(c.seloDentro, `${tag} ${nome}: o selo fica dentro do cartão e não cobre o nome`);
    ok(c.arte.carregada && c.arte.w >= 110 && c.arte.w === c.arte.h, `${tag} ${nome}: arte ${c.arte.w}×${c.arte.h}px (mín. 110 = 2,5× os 44 de antes), carregada (${c.arte.natural}px natural)`);
    ok(c.arte.raio >= 8, `${tag} ${nome}: arte com cantos arredondados (${c.arte.raio}px)`);
    ok(c.respiro >= 12, `${tag} ${nome}: respiro de ${c.respiro}px entre a arte e a borda do cartão`);
  }
  const porLinha = {};
  m.cartoes.forEach((c) => (porLinha[c.topo] ||= new Set()).add(c.botaoTopo));
  ok(Object.values(porLinha).every((s) => s.size === 1), `${tag}: botões-preço alinhados em cada linha de cartões`);
  ok(m.cartoes.every((c) => c.qtdLinhas === 1), `${tag}: quantidade numa linha só (${m.cartoes.map((c) => c.qtdLinhas).join("/")})`);
  ok(m.docW <= m.vw && m.dialogo.left >= 0 && m.dialogo.right <= m.vw, `${tag}: sem transbordo lateral (doc ${m.docW}/${m.vw})`);
  nota(`${tag}: cartões ${m.cartoes.map((c) => c.largura).join("/")}px em ${m.linhasDeCartoes} linha(s); arte ${m.cartoes[0]?.arte.w}px`);

  // O botão-preço compra: mesmo fluxo de antes (escolher → passo do Pix com o pacote escolhido).
  const bolsa = p.locator("#loja-dialog .dia-pacote", { hasText: "Bolsa" }).locator("button");
  if (await bolsa.isEnabled()) {
    await bolsa.click();
    await p.waitForTimeout(700);
    const passo = await p.evaluate(() => (document.querySelector("#loja-dialog .dia") || {}).textContent || "").then((t) => t.replace(/\u00a0/g, " "));
    await p.screenshot({ path: `${out}/dia-compra-${tag}.png` });
    ok(/Bolsa/.test(passo) && /11,90/.test(passo),`${tag}: o botão "R$ 11,90" abre a compra da Bolsa`);
  } else {
    nota(`${tag}: loja de Diamantes fechada neste servidor (botões desligados com motivo) — clique não testado`);
  }
  ok(erros.length === 0, `${tag}: sem erro de página` + (erros.length ? " → " + erros.slice(0, 2).join(" | ") : ""));
  await ctx.close();
}
await b.close();
fs.writeFileSync(path.join(out, "medidas.json"), JSON.stringify(resumo, null, 1));
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo");
process.exit(falhas ? 1 : 0);
