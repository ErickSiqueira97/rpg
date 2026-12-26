// Anime.js Onda 4 (itens 5, 6 e 7 do Plano de Animação): descoberta no mapa (rpgAnimar.descobrir), luz no ramo da
// Árvore (rpgAnimar.acenderRamo), a vez na Mesa Viva (rpgAnimar.vez) e a cena da mesa em grupo se revelando
// (rpgAnimar.revelar), mais os ganchos em mapa.js, arvore.js e grupo.js. As leis: o estado do servidor já está no DOM
// antes da animação; só transform/opacity (borda/opacidade na mesa); o toque leva ao estado final e limpa o que a
// animação pôs; movimento reduzido e falta do Anime.js não mexem em nada.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import vm from "node:vm";
import { montarTela, Elemento as ElementoTela } from "./dom-minimo.mjs";

const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");
const fonteArvore = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const fonteGrupo = await readFile(new URL("../../static/grupo.js", import.meta.url), "utf8");
const cssGravura = await readFile(new URL("../../static/gravura.css", import.meta.url), "utf8");
const cssArvore = await readFile(new URL("../../static/arvore.css", import.meta.url), "utf8");

// --- DOM mínimo (SVG e cartas): atributos, filhos, texto, after/clone e seletores compostos simples.
class Texto {
  constructor(data) { this.data = data; this.nodeType = 3; this.parentNode = null; }
  get textContent() { return this.data; }
  remove() { if (this.parentNode) { const f = this.parentNode.childNodes; f.splice(f.indexOf(this), 1); this.parentNode = null; } }
  before(x) { No.prototype.before.call(this, x); }
}
class No {
  constructor(tag, atributos = {}) {
    this.tagName = tag; this.parentNode = null; this.childNodes = []; this.atr = new Map(); this.style = {}; this.dataset = {};
    this.namespaceURI = "http://www.w3.org/2000/svg"; this.raiz = false;
    Object.entries(atributos).forEach(([k, v]) => this.setAttribute(k, v));
  }
  get isConnected() { return this.raiz || Boolean(this.parentNode && this.parentNode.isConnected); }
  get children() { return this.childNodes.filter((n) => n instanceof No); }
  get attributes() { return [...this.atr.keys()].map((name) => ({ name })); }
  get classList() { const c = (this.getAttribute("class") || "").split(/\s+/).filter(Boolean); return { contains: (x) => c.includes(x) }; }
  get textContent() { return this.childNodes.map((x) => x.textContent).join(""); }
  set textContent(v) { this.childNodes = []; this.append(String(v)); }
  get nodeType() { return 1; }
  set id(v) { this.setAttribute("id", v); }
  get id() { return this.getAttribute("id") || ""; }
  setAttribute(k, v) {
    this.atr.set(k, String(v));
    if (k.startsWith("data-")) this.dataset[k.slice(5).replace(/-(\w)/g, (_, l) => l.toUpperCase())] = String(v);
  }
  getAttribute(k) { return this.atr.has(k) ? this.atr.get(k) : null; }
  hasAttribute(k) { return this.atr.has(k); }
  removeAttribute(k) { this.atr.delete(k); if (k.startsWith("data-")) delete this.dataset[k.slice(5)]; }
  append(...nos) { nos.forEach((x) => { x = typeof x === "string" ? new Texto(x) : x; x.remove(); x.parentNode = this; this.childNodes.push(x); }); return this; }
  before(x) { x = typeof x === "string" ? new Texto(x) : x; x.remove(); const f = this.parentNode.childNodes; x.parentNode = this.parentNode; f.splice(f.indexOf(this), 0, x); }
  replaceWith(x) { this.before(x); this.remove(); }
  after(...nos) {
    const pai = this.parentNode;
    let i = pai.childNodes.indexOf(this) + 1;
    nos.forEach((n) => { n.remove(); n.parentNode = pai; pai.childNodes.splice(i++, 0, n); });
  }
  remove() { if (this.parentNode) { const f = this.parentNode.childNodes; f.splice(f.indexOf(this), 1); this.parentNode = null; } }
  cloneNode() { const c = new No(this.tagName); this.atr.forEach((v, k) => c.setAttribute(k, v)); return c; }
  casa(sel) {
    return sel.split(",").map((s) => s.trim()).some((s) => {
      const m = s.match(/^([a-z]*)((?:\.[\w-]+)*)((?:\[[^\]]+\])*)$/);
      if (!m) return false;
      if (m[1] && this.tagName !== m[1]) return false;
      if (!m[2].split(".").filter(Boolean).every((c) => this.classList.contains(c))) return false;
      return (m[3].match(/\[[^\]]+\]/g) || []).every((a) => {
        const [, k, v] = a.match(/^\[([\w-]+)(?:="([^"]*)")?\]$/);
        return this.hasAttribute(k) && (v === undefined || this.getAttribute(k) === v);
      });
    });
  }
  matches(sel) {
    const [pai, , filho] = sel.split(/\s+(>)\s+/).length === 3 ? sel.split(/\s+(>)\s+/) : [null, null, sel];
    if (pai === null) return this.casa(sel);
    return this.casa(filho) && Boolean(this.parentNode && this.parentNode.casa && this.parentNode.casa(pai));
  }
  closest(sel) { for (let n = this; n instanceof No; n = n.parentNode) if (n.casa(sel)) return n; return null; }
  todos() { return this.children.flatMap((c) => [c, ...c.todos()]); }
  querySelectorAll(sel) { return this.todos().filter((n) => n.casa(sel)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  normalize() {}
}
const n = (tag, atributos, ...filhos) => new No(tag, atributos).append(...filhos);
// O ajudante roda noutro "realm" (vm): listas dele não são deepEqual às daqui; compara-se elemento por elemento.
const mesmos = (a, b, msg) => { assert.equal(a.length, b.length, msg); b.forEach((x, i) => assert.equal(a[i], x, msg)); };
const chaves = (o) => Object.keys(o).filter((k) => !["duration", "ease"].includes(k)).sort().join();

function animeFalso() {
  const chamadas = [];
  return {
    chamadas,
    animate(alvos, params) { const a = { alvos, params, revertido: 0, revert() { this.revertido += 1; } }; chamadas.push(a); return a; },
    createTimeline(params) {
      const linha = { params, passos: [], revertido: 0, add(alvos, p, em) { this.passos.push({ alvos, params: p, em }); return this; },
        revert() { this.revertido += 1; } };
      chamadas.push(linha);
      return linha;
    },
  };
}

// O ajudante num mundo falso. anime: motor (ou null); reduzido: prefers-reduced-motion.
function mundo({ anime = animeFalso(), reduzido = false } = {}) {
  const ouvintes = {};
  const doc = {
    hidden: false, head: n("head"),
    createElement: (tag) => new No(tag),
    createElementNS: (_ns, tag) => new No(tag),
    addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; },
  };
  const win = { anime, matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }) };
  const ctx = {
    window: win, document: doc, matchMedia: win.matchMedia, Date, CSS: { escape: (s) => s },
    getComputedStyle: (el) => ({ fill: "rgb(232, 220, 196)", borderTopColor: el.classList.contains("vez") ? "rgb(168, 130, 42)" : "rgb(138, 108, 76)" }),
    setTimeout: () => 0, clearTimeout: () => {},
  };
  vm.runInNewContext(fonteAnimar, ctx);
  return { api: win.rpgAnimar, anime, tocar: () => ouvintes.pointerdown() };
}

// --- Item 5: mapa e névoa
// O SVG do mapa já redesenhado com o estado novo (o que mapa.js entrega ao ajudante).
function svgDoMapa({ recem = "" } = {}) {
  const veu = n("rect", { class: "mp-veu", mask: "url(#mp-veu-2)" });
  const marca = n("g", { class: "mp-marca" }, n("circle", { r: 12 }));
  const visitado = n("g", { class: "mp-visitado", transform: "translate(13 -13)" });
  const ponto = n("g", { class: "mp-no", "data-id": "obj-b", transform: "translate(650 300)", "data-recem": recem }, n("title", {}, "Galeria"), marca, visitado);
  const svg = n("svg", { class: "mp-svg" }, n("g", { class: "mp-camada-regiao" }, veu), n("g", { class: "mp-camada-objetivo" }, ponto));
  const mapa = n("div", { class: "mp", "data-movimento": "normal" }, svg);
  mapa.raiz = true;
  return { svg, veu, ponto, marca, visitado, mapa };
}
const pt = (id, x, extra = {}) => ({ id, tipo: "objetivo", x, y: 300, icone: "objetivo", ...extra });
const antesDoMapa = { nevoa: { raio: 120, clareiras: [] }, nos: [pt("entrada", 100), pt("obj-b", 650, { icone: "nevoa" }), { id: "jogador", tipo: "jogador", x: 100, y: 300 }] };
const depoisDoMapa = { nevoa: { raio: 120, clareiras: [] }, nos: [pt("entrada", 100), pt("obj-b", 650), { id: "jogador", tipo: "jogador", x: 650, y: 300 }] };

test("mapa: o ponto que saiu da névoa ganha a bruma que se desfaz por cima da clareira e acende", () => {
  const { api, anime } = mundo();
  const { svg, veu, ponto, marca, visitado } = svgDoMapa();
  assert.equal(api.descobrir(svg, antesDoMapa, depoisDoMapa), true);
  // A bruma vem logo depois do véu (abaixo dos pontos), com o degradê da cor do véu, sem toque e fora do leitor.
  const regiao = veu.parentNode.children;
  assert.equal(regiao[0], veu);
  const [defs, bruma] = regiao.slice(1);
  assert.equal(defs.tagName, "defs");
  assert.equal(defs.children[0].children.map((s) => s.getAttribute("stop-color")).join(), "rgb(232, 220, 196),rgb(232, 220, 196)");
  assert.deepEqual(["cx", "cy", "r", "pointer-events", "aria-hidden"].map((k) => bruma.getAttribute(k)), ["650", "300", "120", "none", "true"]);
  const [linha] = anime.chamadas;
  const [nuvem, acende, escala] = linha.passos;
  mesmos(nuvem.alvos, [bruma]);
  assert.equal(chaves(nuvem.params), "opacity,scale");
  mesmos(acende.alvos, [ponto]);
  assert.equal(chaves(acende.params), "opacity");
  // A escala vai só no miolo sem transform próprio: o translate do ponto e do selo de visitado não são tocados.
  mesmos(escala.alvos, [marca]);
  assert.ok(!escala.alvos.includes(visitado) && !escala.alvos.includes(ponto));
  // A clareira de verdade (a máscara do véu) não muda: a animação é só a camada por cima.
  assert.equal(veu.getAttribute("mask"), "url(#mp-veu-2)");
});

test("mapa: o toque leva ao estado final e tira a bruma; o ponto fica como o servidor desenhou", () => {
  const { api, anime, tocar } = mundo();
  const { svg, veu, ponto, marca } = svgDoMapa();
  api.descobrir(svg, antesDoMapa, depoisDoMapa);
  tocar();
  assert.equal(anime.chamadas[0].revertido, 1);
  mesmos(veu.parentNode.children, [veu]);
  assert.ok(ponto.isConnected);
  assert.equal(marca.style.transformBox, "");
});

test("mapa: a clareira nova da revelação também ganha a bruma, no lugar dela", () => {
  const { api } = mundo();
  const { svg, veu } = svgDoMapa();
  const antes = { ...depoisDoMapa, nevoa: { raio: 120, clareiras: [{ x: 10, y: 20, raio: 90 }] } };
  const depois = { ...depoisDoMapa, nevoa: { raio: 120, clareiras: [{ x: 10, y: 20, raio: 90 }, { x: 500, y: 600, raio: 80 }] } };
  assert.equal(api.descobrir(svg, antes, depois), true);
  const brumas = veu.parentNode.children.filter((c) => c.tagName === "circle");
  assert.deepEqual(brumas.map((b) => [b.getAttribute("cx"), b.getAttribute("r")]), [["500", "80"]]);
});

test("mapa: nada descoberto, primeiro desenho, movimento reduzido, mapa parado ou sem Anime.js: nada se mexe", () => {
  const casos = [
    ["nada novo", mundo(), (a, s) => a.descobrir(s, depoisDoMapa, depoisDoMapa)],
    ["primeiro desenho", mundo(), (a, s) => a.descobrir(s, null, depoisDoMapa)],
    ["reduzido", mundo({ reduzido: true }), (a, s) => a.descobrir(s, antesDoMapa, depoisDoMapa)],
    ["sem motor", mundo({ anime: null }), (a, s) => a.descobrir(s, antesDoMapa, depoisDoMapa)],
  ];
  for (const [nome, m, chamar] of casos) {
    const { svg, veu } = svgDoMapa();
    assert.equal(chamar(m.api, svg), false, nome);
    mesmos(veu.parentNode.children, [veu], nome);
    if (m.anime) assert.equal(m.anime.chamadas.length, 0, nome);
  }
  const m = mundo();
  const { svg, mapa, veu } = svgDoMapa();
  mapa.setAttribute("data-movimento", "reduzido");
  assert.equal(m.api.descobrir(svg, antesDoMapa, depoisDoMapa), false, "mapa aberto com reduzirMovimento");
  mesmos(veu.parentNode.children, [veu]);
});

test("mapa: o ponto que já pulsa pela chegada (data-recem) só acende; a escala fica com o CSS", () => {
  const { api, anime } = mundo();
  const { svg, ponto, marca } = svgDoMapa({ recem: "aqui" });
  api.descobrir(svg, antesDoMapa, depoisDoMapa);
  const passos = anime.chamadas[0].passos;
  mesmos(passos[1].alvos, [ponto]);
  assert.ok(!passos.some((p) => p.alvos.includes(marca)), "o miolo do ponto não ganha escala com o pulso do CSS ligado");
  assert.equal(marca.style.transformBox, undefined);
});

test("mapa.js: atualizar desenha o estado novo e só depois chama o ajudante, com os dados de antes e os de agora", () => {
  const require = createRequire(import.meta.url);
  ElementoTela.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; };
  ElementoTela.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
  const { window, document } = montarTela(require, ["../../static/mapa.js"]);
  window.matchMedia = () => ({ matches: false, addEventListener() {} });
  const alvo = document.createElement("section");
  document.body.append(alvo);
  const no = (id, x, extra = {}) => ({ id, tipo: "objetivo", titulo: id, subtitulo: id, x, y: 300, estado: "pendente", icone: "objetivo", objetivos: [], ...extra });
  const d1 = { tipo: "missao", titulo: "T", lugar: "L", coord: { largura: 1000, altura: 700 }, nevoa: { raio: 120 }, arestas: [],
    nos: [no("a", 100, { visitado: true }), no("b", 650, { icone: "nevoa", titulo: "Terra incógnita 1" })] };
  const d2 = { ...d1, nos: [no("a", 100, { visitado: true }), no("b", 650, { visitado: true })] };
  window.rpgMapa.montar({ alvo, dados: d1, onAcao() {} });
  const chamadas = [];
  globalThis.rpgAnimar = window.rpgAnimar = {
    descobrir(svg, antes, agora) {
      const b = svg.querySelectorAll("g").find((g) => g.getAttribute("data-id") === "b");
      chamadas.push({ svg, antes, agora, losangoJaSaiu: !b.querySelector(".mp-losango") });
    },
  };
  window.rpgMapa.atualizar(alvo, d2);
  delete globalThis.rpgAnimar;
  assert.equal(chamadas.length, 1);
  assert.equal(chamadas[0].svg, alvo.querySelector(".mp-svg"));
  assert.equal(chamadas[0].antes, d1);
  assert.equal(chamadas[0].agora, d2);
  assert.ok(chamadas[0].losangoJaSaiu, "o ponto já está desenhado fora da névoa quando a animação começa");
});

// --- Item 6: Árvore de Habilidades
function ramo() {
  const fios = ["raiz", "meio", "no"].map((id) => n("path", { class: "arv-fio", d: "M0 0Q1 1 2 2", "data-via": "fe", "data-estado": "aceso", "data-trilha": "" }));
  const outro = n("path", { class: "arv-fio", d: "M9 9", "data-via": "aura" });
  const grupoFios = n("g", { class: "arv-fios" }, ...fios, outro);
  const selo = n("circle", { r: 20 });
  const rot = n("text", { transform: "translate(0 30)" });
  const no = n("g", { class: "arv-no", transform: "translate(300 200)", "data-estado": "aceso" }, n("title", {}, "Nó"), selo, rot);
  const mundoSvg = n("g", {}, grupoFios, n("g", { class: "arv-nos" }, no));
  mundoSvg.raiz = true;
  return { fios, outro, grupoFios, no, selo, rot };
}

test("Árvore: a luz percorre só o ramo tocado, da raiz ao nó, por cima dos fios reais, e o nó assenta", () => {
  const { api, anime } = mundo();
  const { fios, outro, grupoFios, no, selo, rot } = ramo();
  assert.equal(api.acenderRamo(fios, no), true);
  const luzes = grupoFios.children.filter((c) => c.classList.contains("arv-fio-luz"));
  assert.equal(luzes.length, 3, "uma luz por fio do ramo; o fio de outra Via não ganha luz");
  luzes.forEach((l, i) => {
    assert.equal(l.getAttribute("d"), fios[i].getAttribute("d"));
    assert.deepEqual(l.attributes.map((a) => a.name).sort(), ["aria-hidden", "class", "d"]);
  });
  // Os fios reais seguem com o estado do servidor (aceso, trilha), intocados.
  fios.forEach((f) => assert.equal(f.getAttribute("data-estado"), "aceso"));
  assert.equal(outro.getAttribute("class"), "arv-fio");
  const passos = anime.chamadas[0].passos;
  const acendendo = passos.slice(0, 3);
  mesmos(acendendo.map((p) => p.alvos[0]), luzes);
  assert.ok(acendendo[0].em < acendendo[1].em && acendendo[1].em < acendendo[2].em, "da raiz até o nó, em ordem");
  assert.equal(chaves(Object.assign({}, ...passos.map((p) => p.params))), "opacity,scale");
  const noPasso = passos.find((p) => p.alvos[0] === no);
  assert.ok(noPasso && "opacity" in noPasso.params);
  const escala = passos.find((p) => "scale" in p.params);
  mesmos(escala.alvos, [selo], "o translate do nó e do rótulo não é tocado");
  assert.ok(!escala.alvos.includes(rot));
});

test("Árvore: o toque leva ao fim e tira as luzes; reduzido e sem Anime.js não criam nada", () => {
  const m = mundo();
  const r = ramo();
  m.api.acenderRamo(r.fios, r.no);
  m.tocar();
  assert.equal(m.anime.chamadas[0].revertido, 1);
  assert.equal(r.grupoFios.children.filter((c) => c.classList.contains("arv-fio-luz")).length, 0);
  for (const op of [{ reduzido: true }, { anime: null }]) {
    const q = mundo(op);
    const s = ramo();
    assert.equal(q.api.acenderRamo(s.fios, s.no), false);
    assert.equal(s.grupoFios.children.length, 4);
  }
});

test("arvore.js: Aprender redesenha com o estado do servidor e só então acende o ramo, da raiz ao nó", () => {
  const aprender = fonteArvore.slice(fonteArvore.indexOf("  async aprender(n, mestre, botao) {"), fonteArvore.indexOf("  async concluirMestre("));
  const ordem = ["this.atualizar(r.arvore);", "this.estouro(n.id);", "this.acenderRamo(n.id);"].map((t) => aprender.indexOf(t));
  assert.ok(ordem.every((i) => i > 0) && ordem[0] < ordem[1] && ordem[1] < ordem[2], ordem.join());
  // O método do ramo, isolado: sobe os pré-requisitos e entrega os fios da raiz ao nó.
  const metodo = fonteArvore.slice(fonteArvore.indexOf("  acenderRamo(id) {"), fonteArvore.indexOf("  estouro(id) {"));
  const corpo = metodo.slice(metodo.indexOf("{") + 1, metodo.lastIndexOf("}"));
  let recebido = null;
  const self = {
    porId: { r: { id: "r" }, m: { id: "m", preRequisito: "r" }, f: { id: "f", preRequisito: "m" } },
    elFios: { r: "fio-r", m: "fio-m", f: "fio-f" }, elNos: { f: "no-f" },
  };
  const window = { rpgAnimar: { acenderRamo: (fios, no) => { recebido = [fios, no]; } } };
  new Function("window", "id", corpo).call(self, window, "f");
  assert.deepEqual(recebido, [["fio-r", "fio-m", "fio-f"], "no-f"]);
  assert.match(fonteArvore, /if \(window\.rpgPrepararAnimacao\) window\.rpgPrepararAnimacao\(\);/);
  assert.match(cssArvore, /\.arvore \.arv-fio-luz \{[^}]*pointer-events: none/);
});

// --- Item 7: Mesa Viva
function carta(nome, { vez = false, pronto = false, voce = false } = {}) {
  const c = n("div", { class: "grupo-heroi" + (voce ? " voce" : "") + (pronto ? " pronto" : "") + (vez ? " vez" : "") },
    n("p", { class: "grupo-heroi-nome" }, nome), n("p", { class: "grupo-selo" }, pronto ? "Pronto" : "Escrevendo…"));
  if (pronto) c.append(n("svg", { class: "selo-cera", "aria-hidden": "true" }));
  return c;
}
function lista(...cartas) { const l = n("div", { id: "grupo-jogadores" }, ...cartas); l.raiz = true; return l; }

test("Mesa Viva: a primeira vez não anima; quem ficou pronto perde a borda da vez com transição e o lacre surge", () => {
  const { api, anime } = mundo();
  const l = lista(carta("Maíra", { vez: true, voce: true }), carta("Taro", { vez: true }));
  assert.equal(api.vez(l), false, "ao abrir a mesa, nada se mexe");
  assert.equal(anime.chamadas.length, 0);
  // Nova resposta: Taro mandou a ação (pronto, com lacre); Maíra segue na vez. As cartas são outras (replaceChildren).
  const taro = carta("Taro", { pronto: true });
  l.childNodes = []; l.append(carta("Maíra", { vez: true, voce: true }), taro);
  assert.equal(api.vez(l), true);
  const passos = anime.chamadas[0].passos;
  assert.equal(passos.length, 2, "só a carta que mudou (Taro) e o lacre dela");
  const borda = passos.find((p) => p.alvos[0] === taro);
  assert.equal(JSON.stringify(borda.params.borderColor), JSON.stringify({ from: "rgb(168, 130, 42)" }), "a borda parte da cor da vez e vai à do CSS");
  const lacre = passos.find((p) => p.alvos[0] !== taro);
  mesmos(lacre.alvos, [taro.querySelector(".selo-cera")]);
  assert.equal(chaves(lacre.params), "opacity");
  assert.equal(chaves(Object.assign({}, ...passos.map((p) => p.params))), "borderColor,opacity", "só borda e opacidade");
});

test("Mesa Viva: a rodada nova devolve a vez (a borda acende); reduzido e sem Anime.js não animam", () => {
  const m = mundo();
  const l = lista(carta("Taro", { pronto: true }));
  m.api.vez(l);
  const taro = carta("Taro", { vez: true });
  l.childNodes = []; l.append(taro);
  assert.equal(m.api.vez(l), true);
  assert.equal(m.anime.chamadas[0].passos[0].params.borderColor.from, "rgb(138, 108, 76)");
  m.tocar();
  assert.equal(m.anime.chamadas[0].revertido, 1);
  for (const op of [{ reduzido: true }, { anime: null }]) {
    const q = mundo(op);
    const l2 = lista(carta("Taro", { pronto: true }));
    q.api.vez(l2);
    l2.childNodes = []; l2.append(carta("Taro", { vez: true }));
    assert.equal(q.api.vez(l2), false);
  }
});

test("grupo.js: a carta de quem a mesa espera leva a classe .vez (estado no CSS) e o ajudante vem depois do desenho", () => {
  const ini = fonteGrupo.indexOf("const falta = (j) =>");
  const falta = new Function("return " + fonteGrupo.slice(ini + "const falta = ".length, fonteGrupo.indexOf(";\n", ini)))();
  assert.equal(falta({ estado: "aceito", pronto: false, vida: 5 }), true);
  assert.equal(falta({ estado: "aceito", pronto: true }), false);
  assert.equal(falta({ estado: "convidado", pronto: false }), false);
  assert.equal(falta({ estado: "aceito", pronto: false, limiteIa: true }), false, "sem turnos hoje: a mesa não espera");
  assert.equal(falta({ estado: "aceito", pronto: false, vida: 0 }), false, "caído não tem vez");
  const desenho = fonteGrupo.slice(fonteGrupo.indexOf("const vez = d.estado"), fonteGrupo.indexOf("// Crônica: só acrescenta"));
  assert.match(desenho, /const vez = d\.estado === "ativo" && !d\.narrando;/, "narrando, a vez não é de ninguém");
  assert.match(desenho, /\(vez && falta\(j\) \? " vez" : ""\)/);
  assert.ok(desenho.indexOf("replaceChildren") < desenho.indexOf("rpgAnimar.vez($(\"#grupo-jogadores\"))"));
  // O "Faltam:" usa a mesma regra (uma fonte só para quem a mesa espera).
  assert.match(fonteGrupo, /d\.jogadores\.filter\(falta\)/);
  const regra = cssGravura.match(/\.grupo-heroi\.vez \{([^}]*)\}/);
  assert.ok(regra, "a borda da vez é CSS: vale com movimento reduzido e sem Anime.js");
  assert.match(regra[1], /^\s*border-color: [^;]+;\s*$/, "só a cor da borda: nada de largura (layout) nem animação em loop");
  assert.ok(cssGravura.indexOf(".grupo-heroi.vez") > cssGravura.indexOf(".grupo-heroi.voce {"), "a vez vence a cor da sua carta");
});

// --- 4b: a cena da mesa em grupo se revela (pendência da Onda 3)
test("mesa em grupo: a cena nova se revela frase a frase no <span> da linha, com o texto inteiro no DOM", () => {
  const { api, anime, tocar } = mundo();
  const texto = "A porta range. Alguém respira do outro lado! Vocês esperam.";
  const linha = n("div", { class: "grupo-msg grupo-narrador" }, n("span", {}, texto));
  const log = n("div", { id: "grupo-log" }, linha);
  log.raiz = true;
  assert.equal(api.revelar(linha), true);
  assert.equal(linha.textContent, texto);
  assert.equal(anime.chamadas[0].alvos.length, 3, "três frases");
  tocar();
  assert.equal(linha.textContent, texto);
  assert.equal(api.revelar(linha), false, "o lance revelado não reencena");
});

test("grupo.js: só a cena que chega com a mesa aberta se revela (a crônica antiga fica parada), nos dois caminhos", () => {
  assert.match(fonteGrupo, /const revelarCena = \(p\) => \{ if \(lerCenas && window\.rpgAnimar\) rpgAnimar\.revelar\(p\); \};/);
  assert.match(fonteGrupo, /\} else \{ log\.append\(p\); revelarCena\(p\); \}/);
  const encenar = fonteGrupo.slice(fonteGrupo.indexOf("function encenar("), fonteGrupo.indexOf("function desenharCombateDaMesa("));
  assert.ok(encenar.indexOf("cena.hidden = false;") < encenar.indexOf("revelarCena(cena);"), "depois dos dados, a cena aparece e se revela");
  const abrir = fonteGrupo.slice(fonteGrupo.indexOf("lerCenas = false;  // a crônica antiga"), fonteGrupo.indexOf("agendar();", fonteGrupo.indexOf("lerCenas = false;  // a crônica antiga")));
  assert.ok(abrir.indexOf("renderizar(d);") < abrir.indexOf("lerCenas = true;") && abrir.includes("rpgPrepararAnimacao()"));
});
