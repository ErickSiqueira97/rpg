// Árvore responsiva (QA do Erick, 22/12; docs/fases/fase-arvore-responsiva.md). Abrir Técnicas, na tela do herói e
// no painel da missão, põe a teia em TELA CHEIA; no celular, a tela trava em PAISAGEM; fechar sai e desvira.
// Mede as duas telas em três jeitos de aparelho:
//   - paisagem (geometria principal do celular): o aparelho aceita girar — o checador começa em pé (360×640,
//     412×892), toca em Técnicas, confere os pedidos de tela cheia e de "landscape" e gira a janela (640×360, 892×412);
//   - retrato (a reserva): o aparelho recusa o giro e não tem tela cheia de elemento (o iPhone) — a Árvore cobre a
//     janela em pé; depois o jogador vira o aparelho na mão e a teia acompanha;
//   - computador (1366×768): tela cheia do navegador de verdade, sem giro; sai pelo × e pelo ESC.
// Em cada vista confere: (a) o começo da Via do herói (os nós da primeira camada do tronco dele, a mesma regra do
// arvore.js) inteiro dentro do palco, nome incluso, perto do centro e fora do ×; (b) nenhum chip de filtro cortado,
// nenhuma fileira rolando de lado, cada linha centrada; (c) a teia ocupando a largura e a altura que sobram, sem vão
// abaixo dos filtros; e o ciclo inteiro: abrir → girar → mover, aproximar, buscar, carta, Aprender/Usar → fechar →
// desvirar, com a página, a aba, a folha da missão e a rolagem voltando como estavam.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 FEATURE_ARVORE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_arvore.py http://127.0.0.1:8765 ux_resp > /tmp/ux-arvore-resp.json
//   node scripts/ux/checar-arvore-responsiva.mjs /tmp/ux-arvore-resp.json [pasta-de-capturas]
// O que o Chromium do checador não prova (o giro físico da tela e a recusa real do Safari) fica como prova de
// aparelho: aqui o giro é a janela trocando de tamanho depois do pedido "landscape".
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const seed = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/ux-arvore-resp.json", "utf8"));
const out = process.argv[3] || "/tmp/telas-ci/arvore-responsiva";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const placar = {};
const ok = (c, m, grupo) => {
  if (!c) falhas++;
  if (grupo) { placar[grupo] = placar[grupo] || [0, 0]; placar[grupo][1]++; if (c) placar[grupo][0]++; }
  console.log((c ? "OK   " : "FALHA") + " " + m);
};

// O começo da Via do herói, pela mesma regra do arvore.js (troncoDoHeroi + comecoDoHeroi): os nós da primeira camada.
const H = { Authorization: "Bearer " + seed.token, "content-type": "application/json" };
const dados = await fetch(BASE + `/api/personagens/${seed.ficha}/arvore`, { headers: H }).then((r) => r.json());
const proprios = dados.troncosProprios || [];
const meu = proprios.includes(dados.viaId) ? dados.viaId : (proprios.find((t) => t !== "*") ?? proprios[0]);
const doTronco = dados.nos.filter((n) => n.tronco === meu);
const primeira = Math.min(...doTronco.map((n) => n.camada));
const RAIZES = doTronco.filter((n) => n.camada === primeira).map((n) => n.id);
const ACESOS = dados.nos.filter((n) => ["aceso", "heranca", "concedida", "suspenso", "caminho"].includes(n.estado)).map((n) => n.id + ":" + n.estado).sort();
console.log(`começo da Via do herói (${meu}, camada ${primeira}): ${RAIZES.join(", ")}`);

// Espiões: registram os pedidos de tela cheia e de orientação e repassam ao navegador. `aparelho` decide o giro:
// "gira" aceita o lock (o checador gira a janela), "iphone" não tem tela cheia de elemento e recusa o lock.
function espioes(aparelho) {
  window.__arv = [];
  const reg = (x) => window.__arv.push(x);
  if (aparelho === "iphone") {
    Object.defineProperty(Element.prototype, "requestFullscreen", { value: undefined, configurable: true });
    Object.defineProperty(Document.prototype, "fullscreenEnabled", { get: () => false, configurable: true });
  } else if (aparelho === "gira") {
    // Celular que gira: o Chromium do checador não deixa redimensionar a janela em tela cheia de verdade, então aqui a
    // tela cheia é simulada (o mesmo contrato: elemento, evento fullscreenchange, saída). A real é provada no computador.
    let atual = null;
    Object.defineProperty(Document.prototype, "fullscreenElement", { get: () => atual, configurable: true });
    Element.prototype.requestFullscreen = function () {
      reg("tela-cheia:" + (this.id || this.className));
      atual = this;
      setTimeout(() => document.dispatchEvent(new Event("fullscreenchange")), 0);
      return Promise.resolve();
    };
    Document.prototype.exitFullscreen = function () {
      reg("sair-tela-cheia");
      atual = null;
      setTimeout(() => document.dispatchEvent(new Event("fullscreenchange")), 0);
      return Promise.resolve();
    };
  } else {
    const pedir = Element.prototype.requestFullscreen;
    Element.prototype.requestFullscreen = function (o) { reg("tela-cheia:" + (this.id || this.className)); return pedir.call(this, o); };
  }
  if (aparelho !== "gira") {
    const sair = Document.prototype.exitFullscreen;
    Document.prototype.exitFullscreen = function () { reg("sair-tela-cheia"); return sair.call(this); };
  }
  if (screen.orientation) {
    screen.orientation.lock = (t) => { reg("travar:" + t); return aparelho === "gira" ? Promise.resolve() : Promise.reject(new DOMException("recusado", "NotSupportedError")); };
    screen.orientation.unlock = () => { reg("destravar"); };
  }
}

function medir([painelSel, raizes]) {
  const painel = document.querySelector(painelSel);
  const arv = painel && painel.querySelector(".arvore");
  if (!arv) return null;
  const R = (e) => e.getBoundingClientRect();
  const vw = innerWidth, vh = innerHeight;
  const p = R(arv.querySelector(".arv-palco"));
  const x = arv.querySelector(".arv-fechar");
  const xr = x && x.checkVisibility() ? R(x) : null;
  const dentro = (r) => r.left >= p.left - 0.5 && r.right <= p.right + 0.5 && r.top >= p.top - 0.5 && r.bottom <= p.bottom + 0.5;
  const cruza = (a, b) => a && b && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const nos = raizes.map((id) => {
    const g = arv.querySelector(`.arv-no[data-no="${id}"]`);
    const m = R(g.querySelector(".arv-miolo"));
    const rot = g.querySelector(".arv-rotulo");
    const rr = getComputedStyle(rot).display !== "none" ? R(rot) : null;
    return { m, rr, inteiro: dentro(m) && (!rr || dentro(rr)), sobX: cruza(m, xr) || cruza(rr, xr), rotulo: Boolean(rr) };
  });
  const cx = nos.reduce((s, n) => s + n.m.left + n.m.width / 2, 0) / nos.length;
  const cy = nos.reduce((s, n) => s + n.m.top + n.m.height / 2, 0) / nos.length;
  const desvio = Math.hypot(cx - (p.left + p.width / 2), cy - (p.top + p.height / 2)) / Math.hypot(p.width, p.height);
  // Filtros: cada chip inteiro na linha e na tela (de lado); cada linha visual centrada; nenhuma fileira rola de lado.
  const linhas = [...arv.querySelectorAll(".arv-troncos, .arv-galhos")];
  const chips = linhas.flatMap((l) => [...l.children].map((c) => ({ c, l, r: R(c), lr: R(l) })));
  const cortados = chips.filter(({ r, lr }) => r.left < -0.5 || r.right > vw + 0.5 || r.left < lr.left - 0.5 || r.right > lr.right + 0.5).length;
  const rolaDeLado = linhas.some((l) => l.scrollWidth > l.clientWidth + 1);
  let descentrado = 0;
  linhas.forEach((l) => {
    const lr = R(l);
    // Linhas visuais: chips cujo meio vertical fica a menos de 6 px um do outro.
    const porLinha = [];
    [...l.children].forEach((c) => {
      const r = R(c);
      const meio = r.top + r.height / 2;
      const linha = porLinha.find((x) => Math.abs(x.meio - meio) < 6);
      if (linha) linha.rs.push(r); else porLinha.push({ meio, rs: [r] });
    });
    porLinha.map((x) => x.rs).forEach((rs) => {
      const esq = Math.min(...rs.map((r) => r.left)) - lr.left;
      const dir = lr.right - Math.max(...rs.map((r) => r.right));
      descentrado = Math.max(descentrado, Math.abs(esq - dir));
    });
  });
  const naTela = chips.filter(({ r }) => r.top >= -0.5 && r.bottom <= vh + 0.5).length;
  // O que não está na tela tem de estar a uma rolagem (a coluna ou a Árvore rolam por dentro).
  const rolavel = (e) => { for (let a = e.parentElement; a; a = a.parentElement) { const st = getComputedStyle(a); if (/(auto|scroll)/.test(st.overflowY) && a.scrollHeight > a.clientHeight + 1) return a; } return null; };
  const inalcancaveis = chips.filter(({ c, r }) => !(r.top >= -0.5 && r.bottom <= vh + 0.5) && !rolavel(c)).length;
  // Área: a vista cobre a janela; a teia vai até a borda da direita e de baixo; o vão entre os filtros e a teia.
  const cobre = R(painel);
  const ferr = R(arv.querySelector(".arv-ferramentas"));
  const lateral = R(arv.querySelector(".arv-lateral"));
  const deLado = lateral.right <= p.left + 1 && lateral.height > 0;
  const vao = deLado ? 0 : Math.round(p.top - ferr.bottom);
  // O ×: inteiro na tela e sem cobrir nenhum controle da Árvore (busca, zoom, chips, Refazer).
  const xNaTela = Boolean(xr) && xr.left >= -0.5 && xr.top >= -0.5 && xr.right <= vw + 0.5 && xr.bottom <= vh + 0.5;
  const xCobre = xr ? [...arv.querySelectorAll(".arv-lateral button, .arv-lateral input")].filter((c) => c.checkVisibility() && cruza(R(c), xr)).map((c) => c.className || c.textContent) : [];
  const vitrine = arv.querySelector(".arv-lateral");
  // Computador: a carta acoplada à direita da teia (coluna própria); a teia + a carta vão de borda a borda.
  const carta = arv.querySelector(".arv-carta");
  const cr = carta && carta.checkVisibility() && getComputedStyle(carta).position === "static" ? R(carta) : null;
  return {
    tela: { cheia: painel.hasAttribute("data-arvore-cheia"), fullscreen: document.fullscreenElement === painel,
      cobre: Math.abs(cobre.left) < 1 && Math.abs(cobre.top) < 1 && Math.abs(cobre.width - vw) < 1 && Math.abs(cobre.height - vh) < 1 },
    comeco: { inteiros: nos.every((n) => n.inteiro), sobX: nos.some((n) => n.sobX), rotulos: nos.every((n) => n.rotulo), desvio: Math.round(desvio * 100) / 100 },
    chips: { total: chips.length, cortados, rolaDeLado, descentrado: Math.round(descentrado * 10) / 10, naTela, inalcancaveis },
    area: { deLado, l: Math.round(p.left), r: Math.round(p.right), t: Math.round(p.top), b: Math.round(p.bottom), w: Math.round(p.width), h: Math.round(p.height),
      vw, vh, vao, xNaTela, xCobre, lateral: Math.round(lateral.width), cartaAoLado: cr ? { l: Math.round(cr.left), r: Math.round(cr.right), w: Math.round(cr.width) } : null, xVisivel: Boolean(xr), rolagemLateral: vitrine ? vitrine.scrollTop : 0 },
    acesos: [...arv.querySelectorAll(".arv-no[data-no]")].filter((g) => ["aceso", "heranca", "concedida", "suspenso", "caminho"].includes(g.dataset.estado)).map((g) => g.dataset.no + ":" + g.dataset.estado).sort(),
  };
}

function conferirVista(m, tag, grupo, { principal, lateral }) {
  if (!m) { ok(false, `${tag}: a Árvore não abriu`, grupo); return; }
  const a = m.area;
  ok(m.tela.cheia && m.tela.cobre, `${tag}: a Árvore cobre a janela inteira (${a.vw}×${a.vh})`, grupo);
  ok(m.comeco.inteiros && m.comeco.rotulos && !m.comeco.sobX, `${tag}: o começo da Via (${RAIZES.length} nós, com o nome) inteiro na teia, fora do ×`, grupo);
  ok(a.xNaTela && !a.xCobre.length, `${tag}: o × de fechar à vista, sem cobrir controle nenhum${a.xCobre.length ? " (cobre " + a.xCobre.join(", ") + ")" : ""}`, grupo);
  ok(m.comeco.desvio <= 0.12, `${tag}: o começo centrado (desvio ${m.comeco.desvio} da diagonal do palco, ≤ 0,12)`, grupo);
  ok(!m.chips.cortados && !m.chips.rolaDeLado, `${tag}: nenhum chip cortado nem fileira rolando de lado (${m.chips.total} chips)`, grupo);
  ok(m.chips.descentrado <= 2, `${tag}: cada linha de chips centrada (diferença de margens ${m.chips.descentrado} px)`, grupo);
  ok(!m.chips.inalcancaveis, `${tag}: os chips fora da tela estão a uma rolagem (${m.chips.naTela}/${m.chips.total} à vista)`, grupo);
  if (lateral) {
    ok(a.deLado && a.t <= 1 && a.b >= a.vh - 1 && a.r >= a.vw - 1, `${tag}: deitado, filtros na coluna (${a.lateral} px) e a teia de cima a baixo até a borda (${a.w}×${a.h})`, grupo);
    ok(a.w >= 0.6 * a.vw, `${tag}: a teia com ≥ 60% da largura (${Math.round((100 * a.w) / a.vw)}%)`, grupo);
  } else {
    if (a.cartaAoLado) {
      ok(a.l <= 12 && a.cartaAoLado.r >= a.vw - 12 && a.cartaAoLado.l > a.r && a.w >= 0.66 * a.vw,
        `${tag}: a teia de borda a borda com a carta acoplada ao lado (teia ${a.l}..${a.r}, carta ${a.cartaAoLado.l}..${a.cartaAoLado.r} de ${a.vw}; teia ${Math.round((100 * a.w) / a.vw)}%)`, grupo);
    } else ok(a.l <= 1 && a.r >= a.vw - 1, `${tag}: a teia na largura toda (${a.l}..${a.r} de ${a.vw})`, grupo);
    ok(a.vao >= 0 && a.vao <= 16, `${tag}: sem vão entre os filtros e a teia (${a.vao} px)`, grupo);
    ok(a.b >= a.vh - 14 && a.h >= (principal ? 0.55 : 0.7) * a.vh, `${tag}: a teia até o pé da tela (${a.t}..${a.b} de ${a.vh}, ${Math.round((100 * a.h) / a.vh)}% da altura)`, grupo);
  }
}

const arrastar = (p, sel) => p.evaluate((s) => {
  const svg = document.querySelector(s + " .arv-palco svg");
  const r = svg.getBoundingClientRect();
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const ev = (tipo, id, px, py) => svg.dispatchEvent(new PointerEvent(tipo, { pointerId: id, clientX: px, clientY: py, bubbles: true, isPrimary: true }));
  const antes = document.querySelector(s + " .arv-mundo").getAttribute("transform");
  ev("pointerdown", 1, x, y); ev("pointermove", 1, x + 30, y + 10); ev("pointermove", 1, x + 70, y + 30); ev("pointerup", 1, x + 70, y + 30);
  return antes !== document.querySelector(s + " .arv-mundo").getAttribute("transform");
}, sel);
const escala = (p, sel) => p.evaluate((s) => parseFloat(/scale\(([\d.]+)/.exec(document.querySelector(s + " .arv-mundo").getAttribute("transform"))[1]), sel);

async function buscarEAbrir(p, sel, termo, nome) {
  await p.fill(`${sel} .arv-busca`, termo);
  await p.waitForTimeout(150);
  const achou = await p.evaluate(([s, n]) => {
    const b = [...document.querySelectorAll(`${s} .arv-resultados button`)].find((x) => x.querySelector("strong").textContent === n);
    if (b) b.click();
    return Boolean(b);
  }, [sel, nome]);
  await p.waitForTimeout(300);
  const carta = await p.evaluate((s) => {
    const c = document.querySelector(`${s} .arv-carta`);
    if (!c || c.dataset.vazia !== undefined || !c.checkVisibility()) return null;
    const r = c.getBoundingClientRect();
    return { texto: c.innerText, inteira: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1 };
  }, sel);
  return achou && carta;
}

// Uma tela (herói ou missão) num aparelho. Devolve nada; registra no placar do grupo.
async function rodarTela(b, { tela, aparelho, w, h, gira }) {
  const celular = aparelho !== "pc";
  const grupo = `${tela} ${aparelho === "pc" ? `computador ${w}×${h}` : aparelho === "gira" ? `paisagem ${h}×${w}` : `retrato ${w}×${h}`}`;
  const tag = grupo;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  await ctx.addInitScript(espioes, aparelho === "pc" ? "pc" : aparelho);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && window.rpgArvoreLigada, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(500);
  const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
  if (dica) await dica.click();
  const tocar = async (sel) => { if (celular) await p.tap(sel); else await p.click(sel); };
  let painelSel, abaVolta;
  if (tela === "herói") {
    if (celular) await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
    await p.waitForTimeout(400);
    painelSel = "#hub-painel-tecnicas";
  } else {
    await p.evaluate((id) => { abrirSaga(id, { retomando: true }); }, seed.saga);
    await p.waitForTimeout(1500);
    const cont = await p.$("#retomar-dialog[open] [data-retomar=continuar]");
    if (cont) { await cont.click(); await p.waitForTimeout(800); }
    painelSel = "#painel-tecnicas";
  }
  const antes = await p.evaluate((s) => ({
    rolagem: [scrollX, scrollY], aba: document.querySelector(s).closest("[role=tabpanel]") && [...document.querySelectorAll("[role=tab][aria-selected=true]")].map((t) => t.id).sort().join(","),
    folha: document.querySelector("#jogo") ? document.querySelector("#jogo").dataset.folha || "" : "", log: document.querySelectorAll("#log > *").length,
  }), painelSel);
  abaVolta = antes.aba;
  // Abrir: um toque de verdade (a tela cheia do navegador só vem de um gesto do jogador).
  if (tela === "herói") await tocar("#hub-tab-tecnicas");
  else if (celular) await tocar('.jogo-folha-botao[data-folha-aba="tab-tecnicas"]');
  else await tocar("#tab-tecnicas");
  await p.waitForFunction((s) => document.querySelectorAll(s + " .arv-no[data-no]").length > 0, painelSel, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(500);
  const pedidos = await p.evaluate(() => window.__arv.slice());
  if (aparelho === "gira") {
    ok(pedidos.some((x) => x.startsWith("tela-cheia:")) && pedidos.includes("travar:landscape") && pedidos.indexOf("travar:landscape") > pedidos.findIndex((x) => x.startsWith("tela-cheia:")),
      `${tag}: abrir pede a tela cheia e, depois dela, trava em paisagem (${pedidos.join(" → ")})`, grupo);
  } else if (aparelho === "iphone") {
    ok(!pedidos.some((x) => x.startsWith("tela-cheia:")), `${tag}: sem tela cheia de elemento (iPhone), nenhum pedido; a Árvore cobre a janela pelo CSS (${pedidos.join(" → ") || "nada"})`, grupo);
  } else {
    ok(pedidos.some((x) => x.startsWith("tela-cheia:")) && !pedidos.some((x) => x.startsWith("travar")), `${tag}: abrir pede a tela cheia, sem giro no computador (${pedidos.join(" → ")})`, grupo);
  }
  // Retrato: mede em pé. Paisagem: o aparelho girou (a janela troca de lado) e mede deitado.
  if (aparelho === "iphone") {
    const m = await p.evaluate(medir, [painelSel, RAIZES]);
    conferirVista(m, tag + " (em pé)", grupo, { principal: false, lateral: false });
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-retrato-${w}x${h}.png` });
    // O jogador vira o aparelho na mão: a teia acompanha (sem ter mexido, refaz a vista inicial no tamanho novo).
    await p.setViewportSize({ width: h, height: w });
    await p.waitForTimeout(500);
    const d = await p.evaluate(medir, [painelSel, RAIZES]);
    conferirVista(d, tag + " (virado na mão)", grupo, { principal: true, lateral: true });
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-retrato-virado-${h}x${w}.png` });
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(400);
  } else if (aparelho === "gira") {
    await p.setViewportSize({ width: h, height: w });
    await p.waitForTimeout(500);
    const m = await p.evaluate(medir, [painelSel, RAIZES]);
    conferirVista(m, tag, grupo, { principal: true, lateral: true });
    ok(m && m.tela.fullscreen, `${tag}: o painel da Árvore é o elemento em tela cheia do navegador`, grupo);
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-paisagem-${h}x${w}.png` });
  } else {
    const m = await p.evaluate(medir, [painelSel, RAIZES]);
    conferirVista(m, tag, grupo, { principal: true, lateral: false });
    ok(m && m.tela.fullscreen, `${tag}: o painel da Árvore é o elemento em tela cheia do navegador (não a coluna da página)`, grupo);
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    const duas = await p.evaluate((s) => { const l = document.querySelector(s + " .arv-troncos"); return new Set([...l.children].map((c) => Math.round(c.getBoundingClientRect().top))).size; }, painelSel);
    ok(duas <= 2, `${tag}: as Vias em até 2 linhas na tela cheia do monitor (${duas})`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-computador-${w}x${h}.png` });
  }
  // Usar a teia em tela cheia: mover, aproximar (+/−), buscar e abrir a carta.
  ok(await arrastar(p, painelSel), `${tag}: arrastar move a teia`, grupo);
  const k0 = await escala(p, painelSel);
  await p.evaluate((s) => document.querySelector(s + ' .arv-zoom[aria-label="Aproximar"]').click(), painelSel);
  const k1 = await escala(p, painelSel);
  await p.evaluate((s) => document.querySelector(s + ' .arv-zoom[aria-label="Afastar"]').click(), painelSel);
  const k2 = await escala(p, painelSel);
  ok(k1 > k0 && k2 < k1, `${tag}: + e − aproximam e afastam (${k0.toFixed(2)} → ${k1.toFixed(2)} → ${k2.toFixed(2)})`, grupo);
  const carta = await buscarEAbrir(p, painelSel, "centel", "Centelha");
  ok(carta && /Centelha/.test(carta.texto) && carta.inteira, `${tag}: a busca leva à técnica e a carta abre inteira na tela`, grupo);
  await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-carta-${aparelho}-${w}x${h}.png` });
  if (tela === "herói") {
    const refazer = await p.evaluate((s) => { const r = document.querySelector(s + " .arv-refazer"); return Boolean(r && r.checkVisibility()); }, painelSel);
    ok(refazer, `${tag}: "Refazer a Árvore" segue no cabeçalho`, grupo);
  }
  // Fechar. Herói: pelo × (e pelo ESC no computador). Missão: Usar escreve no campo e fecha a tela cheia.
  let fechouPor = "×";
  if (tela === "missão") {
    const usar = await p.$(`${painelSel} .arv-carta button:text-matches("^Usar")`);
    if (usar && !(await usar.isDisabled())) { await usar.click(); fechouPor = "Usar"; }
    else await p.evaluate((s) => document.querySelector(s + " .arv-fechar").click(), painelSel);
  } else if (aparelho === "pc") { await p.keyboard.press("Escape"); fechouPor = "ESC"; }
  else await tocar(`${painelSel} .arv-fechar`);
  await p.waitForTimeout(500);
  if (aparelho === "gira") { await p.setViewportSize({ width: w, height: h }); await p.waitForTimeout(400); }
  const depois = await p.evaluate((s) => ({
    cheia: Boolean(document.querySelector("[data-arvore-cheia]")) || document.documentElement.hasAttribute("data-arvore-aberta"),
    fullscreen: Boolean(document.fullscreenElement), rolagem: [scrollX, scrollY],
    aba: [...document.querySelectorAll("[role=tab][aria-selected=true]")].map((t) => t.id).sort().join(","),
    folha: document.querySelector("#jogo") ? document.querySelector("#jogo").dataset.folha || "" : "", log: document.querySelectorAll("#log > *").length,
    texto: document.querySelector("#texto") ? document.querySelector("#texto").value : "", jogo: Boolean(document.querySelector("#jogo") && !document.querySelector("#jogo").hidden),
    pedidos: window.__arv.slice(),
  }), painelSel);
  const saiu = aparelho === "iphone" || depois.pedidos.includes("sair-tela-cheia") || !depois.fullscreen;
  ok(!depois.cheia && !depois.fullscreen && saiu, `${tag}: fechar (${fechouPor}) sai da tela cheia (${depois.pedidos.join(" → ")})`, grupo);
  if (aparelho === "gira") ok(depois.pedidos.includes("destravar"), `${tag}: fechar destrava a orientação (desvira)`, grupo);
  if (aparelho === "iphone") ok(!depois.pedidos.includes("destravar") && !depois.pedidos.includes("sair-tela-cheia"), `${tag}: sem giro concedido, nada a destravar nem tela cheia a sair`, grupo);
  ok(depois.aba === abaVolta && Math.abs(depois.rolagem[1] - antes.rolagem[1]) <= 1 && depois.folha === antes.folha,
    `${tag}: a página volta como estava (abas ${depois.aba}, rolagem ${antes.rolagem[1]} → ${depois.rolagem[1]}, folha "${antes.folha}" → "${depois.folha}")`, grupo);
  if (tela === "missão") {
    ok(depois.jogo && depois.log === antes.log, `${tag}: a missão segue no mesmo ponto (${depois.log} linhas no log)`, grupo);
    if (fechouPor === "Usar") ok(/^Uso Centelha/.test(depois.texto), `${tag}: Usar escreveu a jogada no campo ("${depois.texto}")`, grupo);
  }
  await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-fechada-${aparelho}-${w}x${h}.png` });
  // Reabrir e sair por outro caminho: herói no computador pelo ×; celular, o voltar do navegador sai da tela cheia.
  const aindaAberta = await p.evaluate(() => Boolean(document.querySelector("[data-arvore-cheia]")));
  if (aparelho !== "iphone" && !aindaAberta) {
    if (tela === "herói") await tocar("#hub-tab-tecnicas");
    else if (celular) await tocar('.jogo-folha-botao[data-folha-aba="tab-tecnicas"]');
    else await tocar("#tab-tecnicas");
    await p.waitForTimeout(500);
    const reaberta = await p.evaluate((s) => document.fullscreenElement === document.querySelector(s), painelSel);
    if (aparelho === "pc") await p.click(`${painelSel} .arv-fechar`);
    else await p.evaluate(() => document.exitFullscreen());
    await p.waitForTimeout(500);
    const fim = await p.evaluate(() => ({ cheia: Boolean(document.querySelector("[data-arvore-cheia]")), fullscreen: Boolean(document.fullscreenElement),
      aba: [...document.querySelectorAll("[role=tab][aria-selected=true]")].map((t) => t.id).sort().join(",") }));
    ok(reaberta && !fim.cheia && !fim.fullscreen && fim.aba === abaVolta,
      `${tag}: reabre em tela cheia e sai ${aparelho === "pc" ? "pelo ×" : "pela saída do navegador (voltar do Android)"}, de volta à aba de antes`, grupo);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`, grupo);
  await ctx.close();
}

// Não roubar a tela cheia de ninguém: com a página já em tela cheia, abrir a Árvore não pede outra e fechar não sai.
async function naoRoubar(b) {
  const ctx = await b.newContext({ viewport: { width: 1366, height: 768 }, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  await ctx.addInitScript(espioes, "pc");
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  await p.goto(BASE + "/");
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && window.rpgArvoreLigada, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(500);
  // Um gesto inofensivo (a aba Mochila) põe a página inteira em tela cheia, como faria outro recurso do jogo.
  await p.evaluate(() => { document.querySelector("#hub-tab-mochila").addEventListener("click", () => document.documentElement.requestFullscreen(), { once: true }); });
  await p.click("#hub-tab-mochila");
  await p.waitForTimeout(300);
  await p.evaluate(() => { window.__arv.length = 0; });
  await p.click("#hub-tab-tecnicas");
  await p.waitForFunction(() => document.querySelectorAll("#hub-painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(300);
  const aberta = await p.evaluate(() => ({ el: document.fullscreenElement === document.documentElement, cheia: document.querySelector("#hub-painel-tecnicas").hasAttribute("data-arvore-cheia") }));
  await p.click("#hub-painel-tecnicas .arv-fechar");
  await p.waitForTimeout(300);
  const fim = await p.evaluate(() => ({ el: document.fullscreenElement === document.documentElement, pedidos: window.__arv.slice() }));
  ok(aberta.el && aberta.cheia && fim.el && !fim.pedidos.some((x) => x.startsWith("tela-cheia") || x === "sair-tela-cheia"),
    `computador: com a página já em tela cheia, a Árvore abre por cima sem pedir outra e, ao fechar, a tela cheia de antes fica (${fim.pedidos.join(" → ") || "nenhum pedido"})`, "não roubar");
  await ctx.close();
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const casos = [
  { aparelho: "gira", w: 360, h: 640 }, { aparelho: "gira", w: 412, h: 892 },
  { aparelho: "iphone", w: 360, h: 640 }, { aparelho: "iphone", w: 412, h: 892 },
  { aparelho: "pc", w: 1366, h: 768 },
];
for (const c of casos) for (const tela of ["herói", "missão"]) await rodarTela(b, { ...c, tela });
await naoRoubar(b);
await b.close();
console.log("\nPlacar por vista:");
for (const [g, [a, t]] of Object.entries(placar)) console.log(`  ${g}: ${a}/${t}`);
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
