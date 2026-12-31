// Árvore responsiva (QA do Erick, 22/12; docs/fases/fase-arvore-responsiva.md e docs/fases/fase-arvore-ajuste-qa.md).
// Abrir Técnicas, na tela do herói e no painel da missão, põe a teia em TELA CHEIA; no celular, a tela trava em
// PAISAGEM; fechar sai e desvira. Mede as duas telas em três jeitos de aparelho:
//   - paisagem (geometria principal do celular): o aparelho aceita girar — o checador começa em pé (360×640,
//     412×892), toca em Técnicas, confere os pedidos de tela cheia e de "landscape" e gira a janela (640×360, 892×412);
//   - retrato (a reserva): o aparelho recusa o giro e não tem tela cheia de elemento (o iPhone) — a Árvore cobre a
//     janela em pé; depois o jogador vira o aparelho na mão e a teia acompanha;
//   - computador (1366×768): tela cheia do navegador de verdade, sem giro; sai pelo × e pelo ESC.
// Em cada vista confere (ajuste do QA de 22/12; a regra da vista inicial é a do QA de 23/12 17:29): (a) CENTRAGEM
// MEDIDA — a foto do herói (o centro da teia) cai no meio do palco, a ≤ TOLERANCIA_CENTRO_PX, e o primeiro anel (os
// 11 selos: as 10 Vias e Qualquer Via) fica inteiro na teia, fora do ×, com o NOME embaixo de todos, sem um cobrir o
// outro, e o ramo da Via do herói aceso com os outros apagados (QA de 23/12 17:35); (b) a teia protagonista — o palco
// vai de borda a borda e até o pé da tela, abaixo de uma faixa fina de
// controles (≤ 60 px), sem filtro nem busca em lugar nenhum; (c) o centro é a FOTO do herói (a gravura da raça da
// semente) e os 10 selos das Vias mostram o EMBLEMA ilustrado, cada um no começo do seu galho (mais perto do centro
// que qualquer nó da Via); (d) o pergaminho fechado por padrão, aberto só no toque, escuro (fundo e texto pela
// paleta: nada de caixa clara), sem esconder o nó tocado, com o caminho até ele aceso; trocar de nó troca o conteúdo
// sem fechar; fechar pelo ×, pelo ESC e pelo toque fora; (e) o peso servido da tela (módulo, CSS, emblemas, foto);
// (f) no computador, a Árvore nunca fica embutida: se outra tela toma o lugar por código, Técnicas não fica escolhida.
// (g) os DONS do herói (item 9, caso do Wendel: "Golpe Pleno"): selos em volta da foto, mais perto do centro que os
// selos das Vias; tocar abre o mesmo pergaminho, com nome, origem, o que faz e como usar, sem Aprender nem custo; o
// botão "Dons do herói" lista todos (na missão e no herói).
// (h) o EMBLEMA de cada Via é clicável (Erick, 23/12 17:44): toque curto abre o que a Via é e faz e a reserva do herói
// na Via dele, com o selo destacado; arrastar a partir dele move a teia; "Voltar à teia" fecha; Enter também abre.
// E o ciclo inteiro: abrir → girar → mover, aproximar, pergaminho, Aprender/Usar → fechar → desvirar, com a página,
// a aba, a folha da missão e a rolagem voltando como estavam.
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

// O começo da Via do herói (os nós da primeira camada do tronco dele): os nós que o pergaminho toca.
const H = { Authorization: "Bearer " + seed.token, "content-type": "application/json" };
const dados = await fetch(BASE + `/api/personagens/${seed.ficha}/arvore`, { headers: H }).then((r) => r.json());
const proprios = dados.troncosProprios || [];
const meu = proprios.includes(dados.viaId) ? dados.viaId : (proprios.find((t) => t !== "*") ?? proprios[0]);
const doTronco = dados.nos.filter((n) => n.tronco === meu);
const primeira = Math.min(...doTronco.map((n) => n.camada));
const RAIZES = doTronco.filter((n) => n.camada === primeira).map((n) => n.id);
const ACESOS = dados.nos.filter((n) => ["aceso", "heranca", "concedida", "suspenso", "caminho"].includes(n.estado)).map((n) => n.id + ":" + n.estado).sort();
const SEGUNDO = RAIZES[1] || dados.nos.find((n) => n.preRequisito === RAIZES[0]).id;
const DONS = (dados.dons || []).map((d) => d.id);
const GOLPE = (dados.dons || []).find((d) => d.id === "golpe_carregado");
if (!GOLPE) { console.log("FALHA a semente não tem o dom Golpe Pleno (scripts/ux/semear_arvore.py)"); process.exit(1); }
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

// A vista inicial centra o herói pela conta exata (arvore.js: centrarEm(0, 0, k)); a folga é só o arredondamento do
// transform (0,1 px) e o meio-pixel do traço do aro.
const TOLERANCIA_CENTRO_PX = 2;

function medir([painelSel]) {
  const painel = document.querySelector(painelSel);
  const arv = painel && painel.querySelector(".arvore");
  if (!arv) return null;
  const R = (e) => e.getBoundingClientRect();
  const vw = innerWidth, vh = innerHeight;
  const p = R(arv.querySelector(".arv-palco"));
  const cab = R(arv.querySelector(".arv-cabeca"));
  const x = arv.querySelector(".arv-fechar");
  const xr = x && x.checkVisibility() ? R(x) : null;
  const dentro = (r) => r.left >= p.left - 0.5 && r.right <= p.right + 0.5 && r.top >= p.top - 0.5 && r.bottom <= p.bottom + 0.5;
  const cruza = (a, b) => a && b && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const meio = (r) => ({ x: r.left + r.width / 2, y: r.top + r.height / 2 });
  // O primeiro anel: cada selo (10 Vias e Qualquer Via) inteiro no palco, com o NOME embaixo de todos (QA de 23/12
  // 17:35): à vista, inteiro, embaixo do próprio selo, sem cobrir outro nome nem o selo do vizinho.
  const gselos = [...arv.querySelectorAll(".arv-via-selo")];
  const aros = gselos.map((g) => R(g.querySelector(".arv-via-aro")));
  const nomes = gselos.map((g) => { const t = g.querySelector(".arv-via-nome"); return t && t.checkVisibility() && t.textContent.trim() ? R(t) : null; });
  const nomesRuins = [];
  gselos.forEach((g, i) => {
    const n = nomes[i];
    const via = g.dataset.via || "energia";
    if (!n || !dentro(n) || n.top < aros[i].bottom - 1) { nomesRuins.push(via + " (sem nome inteiro embaixo)"); return; }
    gselos.forEach((_, j) => {
      if (j !== i && (cruza(n, aros[j]) || (j > i && cruza(n, nomes[j])))) nomesRuins.push(via + " × " + (gselos[j].dataset.via || "energia"));
    });
  });
  // O ramo da Via do herói aceso e os outros apagados (QA de 23/12 17:35): a opacidade de verdade de cada nó.
  const op = (g) => Number(getComputedStyle(g).opacity);
  const acesos = ["aceso", "heranca", "concedida", "suspenso"];
  const todos = [...arv.querySelectorAll(".arv-no[data-no]")];
  const doRamo = todos.filter((g) => g.dataset.via === arv.dataset.ramo).map(op);
  const deFora = todos.filter((g) => g.dataset.via !== arv.dataset.ramo && !acesos.includes(g.dataset.estado)).map(op);
  // Controles da faixa: inteiros na tela, sem se cobrirem; nenhum filtro nem busca em lugar nenhum.
  const controles = [...arv.querySelectorAll(".arv-cabeca button, .arv-cabeca .arv-numeros > div, .arv-zoom, .arv-dons-botao, .arv-legenda")].filter((c) => c.checkVisibility());
  const foraDaTela = controles.filter((c) => { const r = R(c); return r.left < -0.5 || r.top < -0.5 || r.right > vw + 0.5 || r.bottom > vh + 0.5; }).length;
  let sobrepostos = 0;
  controles.forEach((a, i) => controles.slice(i + 1).forEach((b) => { if (cruza(R(a), R(b))) sobrepostos++; }));
  const filtros = arv.querySelectorAll(".arv-chip, .arv-busca, .arv-troncos, .arv-galhos, .arv-resultados, input").length;
  // A foto do centro e os selos das Vias (emblema carregado; mais perto do centro que qualquer nó do seu galho).
  const med = arv.querySelector(".arv-medalhao");
  const mc = meio(R(med.querySelector(".arv-medalhao-aro")));
  // O meio da foto do herói contra o meio do palco, em px.
  const dx = mc.x - (p.left + p.width / 2), dy = mc.y - (p.top + p.height / 2);
  const dist = (a) => Math.hypot(a.x - mc.x, a.y - mc.y);
  const selos = [...arv.querySelectorAll(".arv-via-selo")].map((g) => {
    const via = g.dataset.via;
    const ds = dist(meio(R(g.querySelector(".arv-via-aro"))));
    const doGalho = [...arv.querySelectorAll(".arv-no[data-no]")].filter((n) => n.dataset.via === via).map((n) => dist(meio(R(n.querySelector(".arv-miolo")))));
    const img = g.querySelector("image.arv-via-emblema");
    return { via, emblema: g.dataset.emblema, href: img ? img.getAttribute("href") : "", noComeco: doGalho.length > 0 && ds < Math.min(...doGalho) };
  });
  const raioVias = Math.min(...[...arv.querySelectorAll(".arv-via-selo .arv-via-aro")].map((a) => dist(meio(R(a)))));
  const dons = [...arv.querySelectorAll(".arv-dom[data-dom]")].map((g) => ({ id: g.dataset.dom, perto: dist(meio(R(g.querySelector(".arv-dom-fundo")))) < raioVias }));
  const db = arv.querySelector(".arv-dons-botao");
  const carta = arv.querySelector(".arv-carta");
  return {
    dons: { ids: dons.map((d) => d.id).sort(), perto: dons.every((d) => d.perto), botao: Boolean(db && db.checkVisibility()) },
    tela: { cheia: painel.hasAttribute("data-arvore-cheia"), fullscreen: document.fullscreenElement === painel,
      cobre: (() => { const c = R(painel); return Math.abs(c.left) < 1 && Math.abs(c.top) < 1 && Math.abs(c.width - vw) < 1 && Math.abs(c.height - vh) < 1; })() },
    centro: { dx: Math.round(dx * 10) / 10, dy: Math.round(dy * 10) / 10, erro: Math.hypot(dx, dy) },
    anel: { selos: aros.length, inteiros: aros.every(dentro), nomesRuins, sobX: aros.some((r) => cruza(r, xr)) },
    ramo: { via: arv.dataset.ramo ?? null, nDoRamo: doRamo.length, minDoRamo: Math.min(...doRamo), nDeFora: deFora.length, maxDeFora: Math.max(...deFora) },
    area: { l: Math.round(p.left), r: Math.round(p.right), t: Math.round(p.top), b: Math.round(p.bottom), w: Math.round(p.width), h: Math.round(p.height), vw, vh,
      faixa: Math.round(cab.height), faixaTopo: Math.round(cab.top), xNaTela: Boolean(xr) && xr.left >= -0.5 && xr.top >= -0.5 && xr.right <= vw + 0.5 && xr.bottom <= vh + 0.5 },
    controles: { total: controles.length, foraDaTela, sobrepostos, filtros },
    foto: { estado: med.dataset.foto, href: (med.querySelector("image") || { getAttribute: () => "" }).getAttribute("href"), centro: dist({ x: mc.x, y: mc.y }) },
    selos,
    carta: { fechada: carta.hasAttribute("data-vazia"), visivel: getComputedStyle(carta).visibility !== "hidden" && getComputedStyle(carta).opacity !== "0" },
    acesos: [...arv.querySelectorAll(".arv-no[data-no]")].filter((g) => ["aceso", "heranca", "concedida", "suspenso", "caminho"].includes(g.dataset.estado)).map((g) => g.dataset.no + ":" + g.dataset.estado).sort(),
  };
}

function conferirVista(m, tag, grupo) {
  if (!m) { ok(false, `${tag}: a Árvore não abriu`, grupo); return; }
  const a = m.area;
  ok(m.tela.cheia && m.tela.cobre, `${tag}: a Árvore cobre a janela inteira (${a.vw}×${a.vh})`, grupo);
  ok(m.centro.erro <= TOLERANCIA_CENTRO_PX,
    `${tag}: CENTRADA — a foto do herói a ${m.centro.dx} px, ${m.centro.dy} px do meio do palco ${a.w}×${a.h} (≤ ${TOLERANCIA_CENTRO_PX} px)`, grupo);
  ok(m.anel.selos === 11 && m.anel.inteiros && !m.anel.sobX, `${tag}: o primeiro anel (os 11 selos: 10 Vias e Qualquer Via) inteiro na teia, fora do ×`, grupo);
  ok(!m.anel.nomesRuins.length, `${tag}: o nome embaixo de TODOS os ${m.anel.selos} selos, inteiro, sem cobrir outro nome nem outro selo${m.anel.nomesRuins.length ? " (" + m.anel.nomesRuins.join("; ") + ")" : ""}`, grupo);
  ok(m.ramo.via === meu && m.ramo.nDoRamo > 0 && m.ramo.minDoRamo >= 0.8 && m.ramo.nDeFora > 0 && m.ramo.maxDeFora <= 0.35,
    `${tag}: o ramo da Via do herói (${m.ramo.via}) aceso — ${m.ramo.nDoRamo} nós com opacidade ≥ ${m.ramo.minDoRamo} — e os outros apagados (${m.ramo.nDeFora} nós, ≤ ${m.ramo.maxDeFora})`, grupo);
  ok(a.faixa <= 60 && a.faixaTopo <= 1 && a.t >= a.faixaTopo + a.faixa - 1 && a.t <= a.faixa + 2,
    `${tag}: controles numa faixa fina no topo (${a.faixa} px) e a teia logo abaixo (${a.t} px)`, grupo);
  ok(a.l <= 1 && a.r >= a.vw - 1 && a.b >= a.vh - 1, `${tag}: a teia de borda a borda e até o pé da tela (${a.l}..${a.r} × ${a.t}..${a.b} de ${a.vw}×${a.vh})`, grupo);
  ok(a.xNaTela && !m.controles.foraDaTela && !m.controles.sobrepostos,
    `${tag}: o × e os ${m.controles.total} controles inteiros na tela, sem um cobrir o outro`, grupo);
  ok(!m.controles.filtros, `${tag}: sem filtro de Via, de galho nem busca (${m.controles.filtros})`, grupo);
  ok(m.carta.fechada && !m.carta.visivel, `${tag}: sem toque, nenhum pergaminho aberto — a teia é a tela toda`, grupo);
  ok(m.foto.estado === "imagem" && /\/static\/img\/retratos\/racas\/.+\.webp/.test(m.foto.href || ""),
    `${tag}: o centro é a foto do herói (${m.foto.estado}: ${(m.foto.href || "").split("?")[0]})`, grupo);
  const comEmblema = m.selos.filter((s) => s.emblema === "imagem" && /\/static\/img\/vias\/.+-256\.webp/.test(s.href));
  const qualquer = m.selos.find((s) => s.via === "*");
  ok(m.selos.length === 11 && comEmblema.length === 10 && qualquer && qualquer.emblema === "reserva",
    `${tag}: as 10 Vias com o emblema ilustrado à vista (${comEmblema.length}/10) e Qualquer Via com o selo desenhado (não tem emblema)`, grupo);
  ok(m.dons.ids.join() === [...DONS].sort().join() && m.dons.perto && m.dons.botao,
    `${tag}: os ${DONS.length} dons do herói em volta da foto (mais perto que os selos das Vias) e o botão "Dons do herói" à vista`, grupo);
  const foraDoComeco = m.selos.filter((s) => !s.noComeco).map((s) => s.via || "energia");
  ok(!foraDoComeco.length, `${tag}: cada selo no começo do seu galho, perto do centro${foraDoComeco.length ? " (fora: " + foraDoComeco.join(", ") + ")" : ""}`, grupo);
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

// Toque de verdade (dedo no celular, clique no computador) no meio de um nó.
async function tocarNo(p, sel, id, celular) {
  const r = await p.evaluate(([s, i]) => {
    const g = document.querySelector(`${s} .arv-no[data-no="${i}"] .arv-miolo`);
    if (!g) return null;
    const b = g.getBoundingClientRect();
    return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
  }, [sel, id]);
  if (!r) return false;
  if (celular) await p.touchscreen.tap(r.x, r.y); else await p.mouse.click(r.x, r.y);
  await p.waitForTimeout(450);
  return true;
}
// Um ponto vazio da teia (nem nó, nem portão, nem selo, nem controle, nem o pergaminho) para o "toque fora".
const pontoVazio = (p, sel) => p.evaluate((s) => {
  const arv = document.querySelector(s + " .arvore");
  const pr = arv.querySelector(".arv-palco").getBoundingClientRect();
  // Vazio com folga: o toque do Chromium "gruda" no alvo clicável a até ~uma ponta de dedo do ponto (touch adjustment),
  // então o ponto e um anel de 24 px em volta dele têm de cair fora de nó, portão, dom, selo e foto.
  const vazioEm = (x, y) => {
    const e = document.elementFromPoint(x, y);
    return e && arv.contains(e) && e.closest("svg") && !e.closest("[data-no], [data-mestre], [data-dom], .arv-via-selo, .arv-medalhao") ? e : null;
  };
  const FOLGA = 24;
  const volta = [[FOLGA, 0], [-FOLGA, 0], [0, FOLGA], [0, -FOLGA], [FOLGA, FOLGA], [-FOLGA, FOLGA], [FOLGA, -FOLGA], [-FOLGA, -FOLGA]];
  for (let yy = pr.top + 30; yy < pr.bottom - 20; yy += 17) {
    for (let xx = pr.left + 70; xx < pr.right - 70; xx += 19) {
      const e = vazioEm(xx, yy);
      if (e && volta.every(([dx, dy]) => vazioEm(xx + dx, yy + dy))) return { x: xx, y: yy, alvo: e.getAttribute("class") || e.tagName };
    }
  }
  return null;
}, sel);
// O pergaminho: aberto, inteiro na tela, escuro (fundo e texto pela paleta), sem cobrir o nó tocado.
const lerPergaminho = (p, sel, id) => p.evaluate(([s, i]) => {
  const arv = document.querySelector(s + " .arvore");
  const c = arv.querySelector(".arv-carta");
  const papel = c.querySelector(".arv-papel");
  const st = getComputedStyle(c);
  const aberto = !c.hasAttribute("data-vazia") && st.visibility !== "hidden" && Number(st.opacity) > 0.5;
  const r = c.getBoundingClientRect();
  const lum = (r, g, b) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const cores = (txt) => {
    const out = [];
    for (const m of txt.matchAll(/rgba?\(([\d.]+),?\s*([\d.]+),?\s*([\d.]+)(?:[,/]\s*([\d.]+))?\)/g)) if (m[4] === undefined || Number(m[4]) > 0.4) out.push(lum(+m[1], +m[2], +m[3]));
    for (const m of txt.matchAll(/color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: \/ ([\d.]+))?\)/g)) if (m[4] === undefined || Number(m[4]) > 0.4) out.push(lum(255 * m[1], 255 * m[2], 255 * m[3]));
    return out;
  };
  const ps = getComputedStyle(papel);
  const fundo = [...cores(ps.backgroundImage), ...cores(ps.backgroundColor)];
  const texto = cores(ps.color);
  const no = i && (i.startsWith("dom:") ? arv.querySelector(`.arv-dom[data-dom="${i.slice(4)}"] .arv-dom-fundo`)
    : i.startsWith("via:") ? arv.querySelector(`.arv-via-selo[data-via="${i.slice(4)}"] .arv-via-aro`) : arv.querySelector(`.arv-no[data-no="${i}"] .arv-miolo`));
  const nr = no && no.getBoundingClientRect();
  const cobreNo = Boolean(nr && aberto && nr.left + nr.width / 2 > r.left && nr.left + nr.width / 2 < r.right && nr.top + nr.height / 2 > r.top && nr.top + nr.height / 2 < r.bottom);
  const pr = arv.querySelector(".arv-palco").getBoundingClientRect();
  const noNaTela = Boolean(nr && nr.left >= pr.left && nr.right <= pr.right && nr.top >= pr.top && nr.bottom <= pr.bottom);
  const g = i && (i.startsWith("dom:") ? arv.querySelector(`.arv-dom[data-dom="${i.slice(4)}"]`)
    : i.startsWith("via:") ? arv.querySelector(`.arv-via-selo[data-via="${i.slice(4)}"]`) : arv.querySelector(`.arv-no[data-no="${i}"]`));
  return {
    aberto, texto: papel.innerText, inteiro: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1,
    fundoMax: fundo.length ? Math.max(...fundo) : 1, nCores: fundo.length, textoLum: texto.length ? texto[0] : 0,
    cobreNo, noNaTela, selecionado: Boolean(g && g.hasAttribute("data-selecionado")),
    trilha: arv.querySelectorAll(".arv-fio[data-trilha]").length, seloAceso: Boolean(arv.querySelector(".arv-via-selo[data-trilha]")),
    botoes: [...c.querySelectorAll(".arv-carta-acoes button, .arv-aprender, .arv-acender")].length,
    lado: r.width < pr.width * 0.75 ? "lateral" : "baixo", cheia: document.querySelector(s).hasAttribute("data-arvore-cheia"),
    // Cartão 187: papel vazio abaixo do último bloco (a carta esticada de cima a baixo); com o papel rolando, 0.
    vazio: papel.lastElementChild ? Math.round(papel.getBoundingClientRect().bottom - parseFloat(ps.paddingBottom) - papel.lastElementChild.getBoundingClientRect().bottom) : 0,
  };
}, [sel, id]);

// O pergaminho inteiro numa vista: tocar abre; trocar de nó troca sem fechar; × / ESC / toque fora recolhem.
async function conferirPergaminho(p, sel, tag, grupo, celular, { primeiro, segundo }) {
  ok(await tocarNo(p, sel, primeiro, celular), `${tag}: tocar no nó "${primeiro}"`, grupo);
  const a = await lerPergaminho(p, sel, primeiro);
  ok(a.aberto && a.inteiro && a.selecionado, `${tag}: o toque desenrola o pergaminho (${a.lado}) inteiro na tela, com o nó aceso`, grupo);
  ok(a.vazio <= 2, `${tag}: o pergaminho tem a altura do conteúdo, sem papel vazio embaixo (${a.vazio} px)`, grupo);
  ok(a.nCores > 0 && a.fundoMax < 0.2 && a.textoLum > 0.6,
    `${tag}: o pergaminho segue a paleta escura — fundo com luminância ≤ ${a.fundoMax.toFixed(2)} (< 0,20), texto claro ${a.textoLum.toFixed(2)} (> 0,60)`, grupo);
  ok(!a.cobreNo && a.noNaTela, `${tag}: o nó tocado fica à vista, fora do pergaminho`, grupo);
  ok(a.trilha >= 1 && a.seloAceso, `${tag}: o caminho até o nó acende (${a.trilha} fio(s) e o selo da Via)`, grupo);
  ok(/Custo/.test(a.texto) && /Círculo/.test(a.texto) && /·/.test(a.texto), `${tag}: o pergaminho diz a Via · galho · camada, o custo e o círculo`, grupo);
  // Trocar de nó com o pergaminho aberto: o conteúdo troca e ele não fecha no meio.
  await p.evaluate((s) => {
    const c = document.querySelector(s + " .arv-carta");
    window.__fechou = 0;
    window.__obsCarta = new MutationObserver(() => { if (c.hasAttribute("data-vazia")) window.__fechou++; });
    window.__obsCarta.observe(c, { attributes: true, attributeFilter: ["data-vazia"] });
  }, sel);
  await tocarNo(p, sel, segundo, celular);
  const b = await lerPergaminho(p, sel, segundo);
  const fechou = await p.evaluate(() => { window.__obsCarta.disconnect(); return window.__fechou; });
  ok(b.aberto && !fechou && b.texto !== a.texto && b.selecionado && !b.cobreNo, `${tag}: tocar em outro nó troca o conteúdo sem fechar o pergaminho`, grupo);
  await p.screenshot({ path: `${out}/${sel === "#hub-painel-tecnicas" ? "heroi" : "missao"}-pergaminho-${tag.replace(/[^\w×]+/g, "-")}.png` });
  // Fechar pelo × do pergaminho.
  await p.evaluate((s) => document.querySelector(s + " .arv-carta-fechar").click(), sel);
  await p.waitForTimeout(350);
  const c1 = await lerPergaminho(p, sel, null);
  ok(!c1.aberto && c1.cheia, `${tag}: o × do pergaminho recolhe só ele (a Árvore segue aberta)`, grupo);
  // ESC: recolhe o pergaminho e não fecha a Árvore.
  await tocarNo(p, sel, primeiro, celular);
  await p.keyboard.press("Escape");
  await p.waitForTimeout(350);
  const c2 = await lerPergaminho(p, sel, null);
  ok(!c2.aberto && c2.cheia, `${tag}: ESC recolhe o pergaminho e a Árvore segue aberta`, grupo);
  // Toque fora (num ponto vazio da teia).
  await tocarNo(p, sel, primeiro, celular);
  const vazio = await pontoVazio(p, sel);
  if (vazio) { if (celular) await p.touchscreen.tap(vazio.x, vazio.y); else await p.mouse.click(vazio.x, vazio.y); }
  await p.waitForTimeout(350);
  const c3 = await lerPergaminho(p, sel, null);
  ok(Boolean(vazio) && !c3.aberto && c3.cheia, `${tag}: tocar fora de um nó recolhe o pergaminho (${vazio ? `${Math.round(vazio.x)},${Math.round(vazio.y)} em ${vazio.alvo}` : "sem ponto vazio"}; aberto ${c3.aberto})`, grupo);
}

// O emblema da Via é clicável e explica a Via (Erick, 23/12 17:44): toque curto abre o pergaminho escuro com o nome, o
// que a Via é e faz (o texto do catálogo que o servidor manda) e, na Via do herói, a reserva dele; o selo fica destacado;
// "Voltar à teia" fecha. Arrastar começando no emblema move a teia e não abre nada. Qualquer Via abre com a regra dela.
const meioDoSelo = (p, sel, via) => p.evaluate(([s, v]) => {
  const b = document.querySelector(`${s} .arv-via-selo[data-via="${v}"] .arv-via-aro`).getBoundingClientRect();
  return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
}, [sel, via]);
async function conferirVia(p, sel, tag, grupo, celular) {
  const sobre = dados.vias[meu];
  // Arrasto que começa no emblema: a teia anda e o pergaminho segue fechado.
  const a = await meioDoSelo(p, sel, meu);
  const antes = await p.evaluate((s) => document.querySelector(s + " .arv-mundo").getAttribute("transform"), sel);
  await p.evaluate(([s, x, y]) => {
    const svg = document.querySelector(s + " .arv-palco svg");
    const alvo = document.elementFromPoint(x, y);
    const ev = (tipo, px, py) => alvo.dispatchEvent(new PointerEvent(tipo, { pointerId: 7, clientX: px, clientY: py, bubbles: true, isPrimary: true }));
    ev("pointerdown", x, y); ev("pointermove", x + 20, y + 8); ev("pointermove", x + 60, y + 24); svg.dispatchEvent(new PointerEvent("pointerup", { pointerId: 7, clientX: x + 60, clientY: y + 24, bubbles: true }));
  }, [sel, a.x, a.y]);
  await p.waitForTimeout(300);
  const arr = await lerPergaminho(p, sel, "via:" + meu);
  const depois = await p.evaluate((s) => document.querySelector(s + " .arv-mundo").getAttribute("transform"), sel);
  ok(antes !== depois && !arr.aberto && !arr.selecionado, `${tag}: arrastar a partir do emblema move a teia e não abre o pergaminho`, grupo);
  // Toque curto de verdade no emblema da Via do herói.
  const b = await meioDoSelo(p, sel, meu);
  if (celular) await p.touchscreen.tap(b.x, b.y); else await p.mouse.click(b.x, b.y);
  await p.waitForTimeout(500);
  const v = await lerPergaminho(p, sel, "via:" + meu);
  const nome = dados.progresso.find((x) => x.tronco === meu).nome;
  ok(v.aberto && v.inteiro && v.selecionado && v.texto.includes(nome) && v.texto.includes(sobre.sabor) && v.texto.includes(sobre.regra) && v.texto.includes(sobre.custo),
    `${tag}: tocar no emblema de ${nome} abre o que a Via é e faz (o texto do catálogo), com o selo destacado`, grupo);
  ok(!dados.reserva || (/Sua reserva/.test(v.texto) && v.texto.includes(dados.reserva.nome)), `${tag}: o painel da Via do herói diz a reserva dele (${dados.reserva ? dados.reserva.nome : "sem reserva"})`, grupo);
  ok(v.fundoMax < 0.2 && v.textoLum > 0.6 && !v.cobreNo && v.noNaTela, `${tag}: o painel da Via no pergaminho escuro, sem cobrir o emblema`, grupo);
  await p.screenshot({ path: `${out}/${sel === "#hub-painel-tecnicas" ? "heroi" : "missao"}-via-${tag.replace(/[^\w×]+/g, "-")}.png` });
  // Voltar à teia: fecha e tira o destaque.
  if (celular) await p.tap(`${sel} .arv-via-voltar`); else await p.click(`${sel} .arv-via-voltar`);
  await p.waitForTimeout(400);
  const f = await lerPergaminho(p, sel, "via:" + meu);
  ok(!f.aberto && !f.selecionado && f.cheia, `${tag}: "Voltar à teia" fecha o painel da Via e a Árvore segue aberta`, grupo);
  // Qualquer Via pelo teclado (Enter no selo): abre com a regra do motor, sem inventar descrição.
  await p.evaluate((s) => { const g = document.querySelector(s + ' .arv-via-selo[data-via="*"]'); g.focus(); g.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); }, sel);
  await p.waitForTimeout(450);
  const q = await lerPergaminho(p, sel, "via:*");
  ok(q.aberto && q.selecionado && q.texto.includes("Qualquer Via") && q.texto.includes(dados.vias["*"].regra), `${tag}: Enter no selo de Qualquer Via abre a regra dela`, grupo);
  await p.evaluate((s) => document.querySelector(s + " .arv-carta-fechar").click(), sel);
  await p.waitForTimeout(350);
}

// Os dons do herói (item 9): o botão lista todos; o selo do Golpe Pleno abre o pergaminho dele (Enter, como um nó).
async function conferirDons(p, sel, tag, grupo, celular) {
  if (celular) await p.tap(`${sel} .arv-dons-botao`); else await p.click(`${sel} .arv-dons-botao`);
  await p.waitForTimeout(450);
  const l = await lerPergaminho(p, sel, null);
  ok(l.aberto && l.inteiro && DONS.length && (dados.dons || []).every((d) => l.texto.includes(d.nome)) && l.texto.includes(GOLPE.regra) && l.texto.includes(GOLPE.comoUsar) && !l.botoes,
    `${tag}: "Dons do herói" desenrola a lista (${DONS.length}), com o Golpe Pleno, o que faz e como usar, sem botão de aprender`, grupo);
  ok(l.fundoMax < 0.2 && l.textoLum > 0.6, `${tag}: a lista dos dons no mesmo pergaminho escuro`, grupo);
  await p.evaluate((s) => { const g = document.querySelector(s + ' .arv-dom[data-dom="golpe_carregado"]'); g.focus(); g.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); }, sel);
  await p.waitForTimeout(500);
  const d = await lerPergaminho(p, sel, "dom:golpe_carregado");
  ok(d.aberto && d.selecionado && /Golpe Pleno/.test(d.texto) && d.texto.includes(GOLPE.regra) && /Como usar/.test(d.texto) && /Dom de classe/.test(d.texto) && /sem custo/.test(d.texto) && !d.botoes && !/Aprender ·|Usar ·/.test(d.texto),
    `${tag}: o selo do Golpe Pleno abre o pergaminho dele — origem, o que faz, como usar, sem Aprender nem custo`, grupo);
  ok(!d.cobreNo && d.noNaTela, `${tag}: o selo do dom fica à vista, fora do pergaminho`, grupo);
  await p.screenshot({ path: `${out}/${sel === "#hub-painel-tecnicas" ? "heroi" : "missao"}-dom-${tag.replace(/[^\w×]+/g, "-")}.png` });
  await p.evaluate((s) => document.querySelector(s + " .arv-carta-fechar").click(), sel);
  await p.waitForTimeout(350);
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
    const m = await p.evaluate(medir, [painelSel]);
    conferirVista(m, tag + " (em pé)", grupo);
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-retrato-${w}x${h}.png` });
    // O jogador vira o aparelho na mão: a teia acompanha (sem ter mexido, refaz a vista inicial no tamanho novo).
    await p.setViewportSize({ width: h, height: w });
    await p.waitForTimeout(500);
    const d = await p.evaluate(medir, [painelSel]);
    conferirVista(d, tag + " (virado na mão)", grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-retrato-virado-${h}x${w}.png` });
    await p.setViewportSize({ width: w, height: h });
    await p.waitForTimeout(400);
  } else if (aparelho === "gira") {
    await p.setViewportSize({ width: h, height: w });
    await p.waitForTimeout(500);
    const m = await p.evaluate(medir, [painelSel]);
    conferirVista(m, tag, grupo);
    ok(m && m.tela.fullscreen, `${tag}: o painel da Árvore é o elemento em tela cheia do navegador`, grupo);
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-paisagem-${h}x${w}.png` });
  } else {
    const m = await p.evaluate(medir, [painelSel]);
    conferirVista(m, tag, grupo);
    ok(m && m.tela.fullscreen, `${tag}: o painel da Árvore é o elemento em tela cheia do navegador (não a coluna da página)`, grupo);
    ok(m && m.acesos.join() === ACESOS.join(), `${tag}: o que o herói já tem segue aceso igual (${m && m.acesos.length} nós)`, grupo);
    // O peso servido para abrir a Árvore: o módulo, o CSS, os 10 emblemas (WebP do jogo, nunca o PNG cru) e a foto.
    const peso = await p.evaluate(() => {
      const da = performance.getEntriesByType("resource").filter((r) => /\/static\/(arvore\.(js|css)|img\/vias\/|img\/retratos\/)/.test(r.name));
      const tam = (r) => r.encodedBodySize || r.transferSize || 0;
      const vias = da.filter((r) => /img\/vias\//.test(r.name));
      return { total: da.reduce((s, r) => s + tam(r), 0), vias: vias.reduce((s, r) => s + tam(r), 0), nVias: vias.length,
        maiorVia: Math.max(0, ...vias.map(tam)), png: da.some((r) => /\.png/.test(r.name)) };
    });
    ok(peso.nVias === 10 && !peso.png && peso.maiorVia <= 16384 && peso.vias <= 160 * 1024 && peso.total <= 320 * 1024,
      `${tag}: peso servido da Árvore ${Math.round(peso.total / 1024)} KB (≤ 320), emblemas ${peso.nVias} × WebP = ${Math.round(peso.vias / 1024)} KB (≤ 160; o maior ${Math.round(peso.maiorVia / 1024)} KB)`, grupo);
    await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-computador-${w}x${h}.png` });
  }
  // O pergaminho, na vista que acabou de abrir (a de pé, no iPhone).
  await conferirPergaminho(p, painelSel, tag, grupo, celular, { primeiro: RAIZES[0], segundo: SEGUNDO });
  await conferirDons(p, painelSel, tag, grupo, celular);
  await conferirVia(p, painelSel, tag, grupo, celular);
  // Usar a teia em tela cheia: mover e aproximar (+/−) — sem filtro nem busca, a navegação é esta.
  ok(await arrastar(p, painelSel), `${tag}: arrastar move a teia`, grupo);
  const k0 = await escala(p, painelSel);
  await p.evaluate((s) => document.querySelector(s + ' .arv-zoom[aria-label="Aproximar"]').click(), painelSel);
  const k1 = await escala(p, painelSel);
  await p.evaluate((s) => document.querySelector(s + ' .arv-zoom[aria-label="Afastar"]').click(), painelSel);
  const k2 = await escala(p, painelSel);
  ok(k1 > k0 && k2 < k1, `${tag}: + e − aproximam e afastam (${k0.toFixed(2)} → ${k1.toFixed(2)} → ${k2.toFixed(2)})`, grupo);
  // A Centelha pelo teclado (Enter no nó): o pergaminho abre com ela, onde quer que a vista esteja.
  await p.evaluate((s) => { const g = document.querySelector(s + ' .arv-no[data-no="grimorio_centelha"]'); g.focus(); g.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })); }, painelSel);
  await p.waitForTimeout(450);
  const carta = await lerPergaminho(p, painelSel, "grimorio_centelha");
  ok(carta.aberto && /Centelha/.test(carta.texto) && carta.inteiro && !carta.cobreNo, `${tag}: Enter num nó abre o pergaminho dele, inteiro, sem cobrir o nó`, grupo);
  await p.screenshot({ path: `${out}/${tela === "herói" ? "heroi" : "missao"}-carta-${aparelho}-${w}x${h}.png` });
  if (tela === "herói") {
    const refazer = await p.evaluate((s) => { const r = document.querySelector(s + " .arv-refazer"); return Boolean(r && r.checkVisibility()); }, painelSel);
    ok(refazer, `${tag}: "Refazer" segue na faixa de controles`, grupo);
  }
  // Fechar. Herói: pelo × (e pelo ESC no computador). Missão: Usar escreve no campo e fecha a tela cheia.
  let fechouPor = "×";
  if (tela === "missão") {
    const usar = await p.$(`${painelSel} .arv-carta button:text-matches("^Usar")`);
    if (usar && !(await usar.isDisabled())) { await usar.click(); fechouPor = "Usar"; }
    else await p.evaluate((s) => document.querySelector(s + " .arv-fechar").click(), painelSel);
  } else if (aparelho === "pc") {
    // Com o pergaminho aberto, o 1º ESC recolhe só ele (a Árvore fica); o 2º fecha a tela cheia.
    await p.keyboard.press("Escape");
    await p.waitForTimeout(350);
    const meio = await lerPergaminho(p, painelSel, null);
    ok(!meio.aberto && meio.cheia, `${tag}: o 1º ESC recolhe o pergaminho e a Árvore segue em tela cheia`, grupo);
    await p.keyboard.press("Escape");
    fechouPor = "2º ESC";
  }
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

// Item de conferência do QA (print 2 do Erick, 22/12): no computador, Heróis→Técnicas apareceu EMBUTIDA na página.
// Dois caminhos levavam a isso: (1) outra tela tomou o lugar por código com a Árvore aberta (o vigia fechava a tela
// cheia, mas Técnicas ficava escolhida por baixo — na volta, a teia estava embutida); (2) o jogador tocou em Técnicas
// antes do /api/saude ligar a Árvore. Nos dois, a Árvore tem de estar em tela cheia ou fora de vista, nunca embutida.
async function semEmbutir(b) {
  const grupo = "computador: nunca embutida";
  const estado = (p) => p.evaluate(() => {
    const painel = document.querySelector("#hub-painel-tecnicas");
    const visivel = painel.checkVisibility();
    return { visivel, cheia: painel.hasAttribute("data-arvore-cheia"), aba: document.querySelector("#hub-tab-tecnicas").getAttribute("aria-selected"),
      teia: Boolean(painel.querySelector(".arvore")), aberta: document.documentElement.hasAttribute("data-arvore-aberta") };
  });
  const abrirContexto = async (atrasarSaude) => {
    const ctx = await b.newContext({ viewport: { width: 1366, height: 768 }, reducedMotion: "reduce" });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (atrasarSaude) await ctx.route(/\/api\/saude$/, async (r) => { await new Promise((ok) => setTimeout(ok, 2500)); await r.continue(); });
    await ctx.addInitScript((tk) => { localStorage.setItem("token", tk); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
    await ctx.addInitScript(espioes, "pc");
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/");
    await p.waitForFunction(() => document.querySelector("#personagens .card-personagem"), null, { timeout: 10000 }).catch(() => {});
    return { ctx, p };
  };
  // (1) Outra tela toma o lugar por código com a Árvore aberta; na volta a Heróis, nada embutido.
  {
    const { ctx, p } = await abrirContexto(false);
    await p.waitForFunction(() => window.rpgArvoreLigada, null, { timeout: 10000 }).catch(() => {});
    await p.waitForTimeout(400);
    const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
    if (dica) await dica.click();
    await p.click("#hub-tab-tecnicas");
    await p.waitForFunction(() => document.querySelectorAll("#hub-painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: 10000 }).catch(() => {});
    await p.waitForTimeout(300);
    const aberta = await estado(p);
    await p.evaluate(() => window.irParaTela("aventuras"));
    await p.waitForTimeout(400);
    const fora = await estado(p);
    await p.evaluate(() => window.irParaTela("herois"));
    await p.waitForTimeout(400);
    const volta = await estado(p);
    ok(aberta.cheia && !fora.cheia && !fora.aberta && !(volta.visivel && !volta.cheia) && volta.aba === "false",
      `outra tela por código com a Árvore aberta: ela sai de cena e, de volta a Heróis, Técnicas não fica escolhida nem embutida (aba ${volta.aba}, à vista ${volta.visivel}, cheia ${volta.cheia})`, grupo);
    await ctx.close();
  }
  // (2) Técnicas tocada antes de a Árvore ligar: quando liga, cobre a janela.
  {
    const { ctx, p } = await abrirContexto(true);
    const dica = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular");
    if (dica) await dica.click();
    const cedo = await p.evaluate(() => !window.rpgArvoreLigada);
    await p.click("#hub-tab-tecnicas");
    await p.waitForFunction(() => window.rpgArvoreLigada && document.querySelectorAll("#hub-painel-tecnicas .arv-no[data-no]").length > 0, null, { timeout: 12000 }).catch(() => {});
    await p.waitForTimeout(400);
    const e = await estado(p);
    await p.screenshot({ path: `${out}/heroi-computador-tecnicas-antes-da-flag.png` });
    ok(cedo && e.teia && e.cheia && e.aberta, `Técnicas tocada antes do /api/saude ligar a Árvore: ao ligar, a teia cobre a janela (cedo ${cedo}, cheia ${e.cheia})`, grupo);
    await ctx.close();
  }
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const casos = [
  { aparelho: "gira", w: 360, h: 640 }, { aparelho: "gira", w: 412, h: 892 },
  { aparelho: "iphone", w: 360, h: 640 }, { aparelho: "iphone", w: 412, h: 892 },
  { aparelho: "pc", w: 1366, h: 768 },
];
for (const c of casos) for (const tela of ["herói", "missão"]) await rodarTela(b, { ...c, tela });
await naoRoubar(b);
await semEmbutir(b);
await b.close();
console.log("\nPlacar por vista:");
for (const [g, [a, t]] of Object.entries(placar)) console.log(`  ${g}: ${a}/${t}`);
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
