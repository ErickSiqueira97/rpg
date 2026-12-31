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
      const linha = { params, passos: [], revertido: 0, seekEm: null, add(alvos, p, em) { this.passos.push({ alvos, params: p, em }); return this; },
        revert() { this.revertido += 1; }, seek(t) { this.seekEm = t; } };
      chamadas.push(linha);
      return linha;
    },
  };
}

// O ajudante num mundo falso. anime: motor (ou null); reduzido: prefers-reduced-motion.
function mundo({ anime = animeFalso(), reduzido = false } = {}) {
  const ouvintes = {};
  const relogio = { t: 1000000 };
  const doc = {
    hidden: false, head: n("head"),
    createElement: (tag) => new No(tag),
    createElementNS: (_ns, tag) => new No(tag),
    addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; },
  };
  const win = { anime, matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }) };
  const ctx = {
    window: win, document: doc, matchMedia: win.matchMedia, Date: { now: () => relogio.t }, CSS: { escape: (s) => s }, innerWidth: 360, innerHeight: 640,
    getComputedStyle: (el) => ({ fill: "rgb(232, 220, 196)", borderTopColor: el.classList.contains("vez") ? "rgb(168, 130, 42)" : "rgb(138, 108, 76)" }),
    setTimeout: () => 0, clearTimeout: () => {},
  };
  vm.runInNewContext(fonteAnimar, ctx);
  return { api: win.rpgAnimar, anime, relogio, tocar: () => ouvintes.pointerdown() };
}

// --- Item 5: mapa e névoa
// O SVG do mapa já desenhado com o estado (o que mapa.js entrega ao ajudante a cada desenho).
function svgDoMapa({ recem = "", visivel = true } = {}) {
  const veu = n("rect", { class: "mp-veu", mask: "url(#mp-veu-2)" });
  const marca = n("g", { class: "mp-marca" }, n("circle", { r: 12 }));
  const visitado = n("g", { class: "mp-visitado", transform: "translate(13 -13)" });
  const ponto = n("g", { class: "mp-no", "data-id": "obj-b", transform: "translate(650 300)", "data-recem": recem }, n("title", {}, "Galeria"), marca, visitado);
  const svg = n("svg", { class: "mp-svg" }, n("g", { class: "mp-camada-regiao" }, veu), n("g", { class: "mp-camada-objetivo" }, ponto));
  // Dentro da tela (à vista) ou fora dela: abaixo da dobra, como a miniatura do celular.
  svg.getBoundingClientRect = () => (visivel ? { width: 300, top: 100, bottom: 400, left: 0, right: 300 } : { width: 300, top: 700, bottom: 980, left: 0, right: 300 });
  const mapa = n("div", { class: "mp", "data-movimento": "normal" }, svg);
  mapa.raiz = true;
  return { svg, veu, ponto, marca, visitado, mapa };
}
const pt = (id, x, extra = {}) => ({ id, tipo: "objetivo", x, y: 300, icone: "objetivo", ...extra });
const MAPA = { tipo: "missao", titulo: "O labirinto" };
const antesDoMapa = { ...MAPA, nevoa: { raio: 120, clareiras: [] }, nos: [pt("entrada", 100), pt("obj-b", 650, { icone: "nevoa" }), { id: "jogador", tipo: "jogador", x: 100, y: 300 }] };
const depoisDoMapa = { ...MAPA, nevoa: { raio: 120, clareiras: [] }, nos: [pt("entrada", 100), pt("obj-b", 650), { id: "jogador", tipo: "jogador", x: 650, y: 300 }] };
// O mapa visto antes (à vista) e o desenho novo: devolve o que o ajudante respondeu ao desenho novo.
function verDepois(api, antes, depois, opcoes) {
  api.descobrir(svgDoMapa().svg, antes);
  const novo = svgDoMapa(opcoes);
  return { ...novo, animou: api.descobrir(novo.svg, depois) };
}

test("mapa: o ponto que saiu da névoa ganha a bruma que se desfaz por cima da clareira e acende", () => {
  const { api, anime } = mundo();
  const { veu, ponto, marca, visitado, animou } = verDepois(api, antesDoMapa, depoisDoMapa);
  assert.equal(animou, true);
  // A bruma vem logo depois do véu (abaixo dos pontos), com o degradê da cor do véu, sem toque e fora do leitor.
  const regiao = veu.parentNode.children;
  assert.equal(regiao[0], veu);
  const [defs, bruma] = regiao.slice(1);
  assert.equal(defs.tagName, "defs");
  assert.equal(defs.children[0].children.map((s) => s.getAttribute("stop-color")).join(), "rgb(232, 220, 196),rgb(232, 220, 196)");
  assert.deepEqual(["cx", "cy", "r", "pointer-events", "aria-hidden"].map((k) => bruma.getAttribute(k)), ["650", "300", "120", "none", "true"]);
  assert.equal(anime.chamadas.length, 1, "o primeiro desenho (o mapa visto antes) não anima");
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
  const { veu, ponto, marca } = verDepois(api, antesDoMapa, depoisDoMapa);
  tocar();
  assert.equal(anime.chamadas[0].revertido, 1);
  mesmos(veu.parentNode.children, [veu]);
  assert.ok(ponto.isConnected);
  assert.equal(marca.style.transformBox, "");
});

test("mapa: a descoberta acontece uma vez só; redesenhar depois do fim não repete", () => {
  const { api, anime, tocar } = mundo();
  verDepois(api, antesDoMapa, depoisDoMapa);
  tocar();  // a animação terminou (no toque ou sozinha)
  const outra = svgDoMapa();
  assert.equal(api.descobrir(outra.svg, depoisDoMapa), false);
  mesmos(outra.veu.parentNode.children, [outra.veu]);
  assert.equal(anime.chamadas.length, 1);
});

test("mapa: o redesenho que chega no meio (rascunho → final) continua a descoberta pelo mesmo relógio, sem recomeçar", () => {
  const { api, anime, tocar, relogio } = mundo();
  const primeiro = verDepois(api, antesDoMapa, depoisDoMapa);
  relogio.t += 180;  // o final chega 180 ms depois do rascunho
  const segundo = svgDoMapa();
  assert.equal(api.descobrir(segundo.svg, depoisDoMapa, depoisDoMapa), true, "o final redesenha: a descoberta segue no desenho novo");
  assert.equal(anime.chamadas.length, 2);
  assert.equal(anime.chamadas[0].revertido, 1, "a animação do desenho velho encerra");
  mesmos(primeiro.veu.parentNode.children, [primeiro.veu], "a bruma do desenho velho sai");
  assert.equal(segundo.veu.parentNode.children.filter((c) => c.tagName === "circle").length, 1, "a bruma segue no desenho novo");
  const linha = anime.chamadas[1];
  assert.equal(linha.seekEm, 180, "a linha do tempo nasce adiantada, de onde estava");
  assert.equal(anime.chamadas[0].seekEm, null, "a primeira começou do zero");
  mesmos(linha.passos[1].alvos, [segundo.ponto]);
  tocar();
  mesmos(segundo.veu.parentNode.children, [segundo.veu]);
  assert.equal(api.descobrir(svgDoMapa().svg, depoisDoMapa, depoisDoMapa), false, "depois do toque, nada recomeça");
});

test("mapa: fora da tela (miniatura abaixo da dobra no celular), não anima nem conta como visto; ao abrir, a descoberta acontece", () => {
  const { api, anime } = mundo();
  api.descobrir(svgDoMapa().svg, antesDoMapa);  // o jogador viu o mapa assim
  const escondido = svgDoMapa({ visivel: false });
  assert.equal(api.descobrir(escondido.svg, depoisDoMapa), false, "a miniatura guardada redesenha sem animar");
  mesmos(escondido.veu.parentNode.children, [escondido.veu]);
  const aberto = svgDoMapa();
  assert.equal(api.descobrir(aberto.svg, depoisDoMapa), true, "o mapa em tela cheia mostra o que mudou desde a última vez");
  assert.equal(anime.chamadas.length, 1);
});

test("mapa: o ajudante chega depois do primeiro desenho — a base é o estado anterior da mesma carta (mapa.js)", () => {
  const { api } = mundo();
  // Computador: o mapa ao lado foi montado antes de o ajudante baixar; no turno, o redesenho traz a base.
  const aoLado = svgDoMapa();
  assert.equal(api.descobrir(aoLado.svg, depoisDoMapa, antesDoMapa), true);
  // Celular: a miniatura guardada redesenha no turno (com a base) e não anima; ao abrir a tela cheia (sem base), anima.
  const m = mundo();
  assert.equal(m.api.descobrir(svgDoMapa({ visivel: false }).svg, depoisDoMapa, antesDoMapa), false);
  const cheia = svgDoMapa();
  assert.equal(m.api.descobrir(cheia.svg, depoisDoMapa), true, "a descoberta desde o mapa de antes do turno");
  assert.equal(cheia.veu.parentNode.children.filter((c) => c.tagName === "circle").length, 1);
  m.tocar();
  assert.equal(m.api.descobrir(svgDoMapa().svg, depoisDoMapa), false, "uma vez só");
});

test("mapa: a clareira nova da revelação também ganha a bruma, no lugar dela", () => {
  const { api } = mundo();
  const antes = { ...depoisDoMapa, nevoa: { raio: 120, clareiras: [{ x: 10, y: 20, raio: 90 }] } };
  const depois = { ...depoisDoMapa, nevoa: { raio: 120, clareiras: [{ x: 10, y: 20, raio: 90 }, { x: 500, y: 600, raio: 80 }] } };
  const { veu, animou } = verDepois(api, antes, depois);
  assert.equal(animou, true);
  const brumas = veu.parentNode.children.filter((c) => c.tagName === "circle");
  assert.deepEqual(brumas.map((b) => [b.getAttribute("cx"), b.getAttribute("r")]), [["500", "80"]]);
});

test("mapa: nada descoberto, primeiro desenho, movimento reduzido, prévia parada ou sem Anime.js: nada se mexe", () => {
  const casos = [
    ["nada novo", mundo(), (a) => verDepois(a, depoisDoMapa, depoisDoMapa)],
    ["primeiro desenho", mundo(), (a) => { const s = svgDoMapa(); return { ...s, animou: a.descobrir(s.svg, depoisDoMapa) }; }],
    ["reduzido", mundo({ reduzido: true }), (a) => verDepois(a, antesDoMapa, depoisDoMapa)],
    ["sem motor", mundo({ anime: null }), (a) => verDepois(a, antesDoMapa, depoisDoMapa)],
  ];
  for (const [nome, m, chamar] of casos) {
    const { veu, animou } = chamar(m.api);
    assert.equal(animou, false, nome);
    mesmos(veu.parentNode.children, [veu], nome);
    if (m.anime) assert.equal(m.anime.chamadas.length, 0, nome);
  }
  // A prévia de Aventuras (reduzirMovimento) não anima e não conta: a missão aberta depois compara com o que o jogador viu nela.
  const m = mundo();
  const previa = svgDoMapa();
  previa.mapa.setAttribute("data-movimento", "reduzido");
  m.api.descobrir(svgDoMapa().svg, antesDoMapa);
  assert.equal(m.api.descobrir(previa.svg, depoisDoMapa), false, "prévia parada");
  mesmos(previa.veu.parentNode.children, [previa.veu]);
  assert.equal(m.api.descobrir(svgDoMapa().svg, depoisDoMapa), true, "a prévia não gastou a descoberta");
});

test("mapa: o ponto que já pulsa pela chegada (data-recem) só acende; a escala fica com o CSS", () => {
  const { api, anime } = mundo();
  const { ponto, marca } = verDepois(api, antesDoMapa, depoisDoMapa, { recem: "aqui" });
  const passos = anime.chamadas[0].passos;
  mesmos(passos[1].alvos, [ponto]);
  assert.ok(!passos.some((p) => p.alvos.includes(marca)), "o miolo do ponto não ganha escala com o pulso do CSS ligado");
  assert.equal(marca.style.transformBox, undefined);
});

test("mapa.js: cada desenho (montar e atualizar) avisa o ajudante depois de pôr o estado novo no SVG, com o de antes", () => {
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
  const chamadas = [];
  globalThis.rpgAnimar = window.rpgAnimar = {
    descobrir(svg, dados, base) {
      const b = svg.querySelectorAll("g").find((g) => g.getAttribute("data-id") === "b");
      chamadas.push({ svg, dados, base, losango: Boolean(b.querySelector(".mp-losango")) });
    },
  };
  window.rpgMapa.montar({ alvo, dados: d1, onAcao() {} });
  window.rpgMapa.atualizar(alvo, d2);
  delete globalThis.rpgAnimar;
  assert.equal(chamadas.length, 2);
  chamadas.forEach((c) => assert.equal(c.svg, alvo.querySelector(".mp-svg")));
  assert.deepEqual(chamadas.map((c) => [c.dados === d1, c.dados === d2, c.losango]), [[true, false, true], [false, true, false]],
    "o ponto já está desenhado fora da névoa quando o ajudante é chamado");
  assert.equal(chamadas[0].base, undefined, "montar: sem base");
  assert.equal(chamadas[1].base, d1, "atualizar: a base é o desenho anterior da mesma carta");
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

test("mesa: a carta de quem a mesa espera leva a classe .vez (estado no CSS) e o ajudante vem depois do desenho", async () => {
  // Cartão 375: a faixa de presença é do componente único (static/missao-tela.js); grupo.js liga o ajudante.
  const mt = await import("../../static/missao-tela.js");
  const { criarDocumento } = await import("./dom-minimo.mjs");
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  mt.montarTelaMissao(host, { prefixo: "grupo-", sala: true });
  const jogadores = [
    { nome: "Maíra", estado: "aceito", voce: true, pronto: false, vida: 5, vidaMax: 10 },
    { nome: "Taro", estado: "aceito", pronto: true, vida: 8, vidaMax: 10 },
    { nome: "Lia", estado: "convidado", pronto: false },
    { nome: "Rui", estado: "aceito", pronto: false, limiteIa: true, vida: 8, vidaMax: 10 },
    { nome: "Ana", estado: "aceito", pronto: false, vida: 0, vidaMax: 10 },
  ];
  const ordem = [];
  const desenhar = (d) => mt.desenharTelaMissao(host, mt.modeloDaMissao({ mundo: { vida: 5, vidaMax: 10 }, presenca: mt.presencaDaSala({ estado: "ativo", jogadores, ...d }) }),
    { depoisDaPresenca: (lista) => ordem.push(lista.children.length) });
  desenhar({ narrando: false });
  const vez = host.querySelectorAll(".grupo-heroi").map((c) => c.classList.contains("vez"));
  assert.deepEqual(vez, [true, false, false, false, false], "só quem a mesa espera: aceito, sem pronto, com turnos e de pé");
  assert.deepEqual(ordem, [5], "o ajudante (rpgAnimar.vez) vem depois de as cartas estarem na lista");
  // O "Faltam" usa a mesma regra (uma fonte só para quem a mesa espera).
  assert.match(host.querySelector(".mt-faltam").textContent, /Faltam 1 de 4: você\./);
  desenhar({ narrando: true });
  assert.ok(host.querySelectorAll(".grupo-heroi").every((c) => !c.classList.contains("vez")), "narrando, a vez não é de ninguém");
  const grupo = fonteGrupo;
  assert.match(grupo, /depoisDaPresenca: \(lista\) => \{ if \(window\.rpgAnimar\) rpgAnimar\.vez\(lista\); \}/);
  const regra = cssGravura.match(/\.grupo-heroi\.vez \{([^}]*)\}/);
  assert.ok(regra, "a borda da vez é CSS: vale com movimento reduzido e sem Anime.js");
  assert.match(regra[1], /^\s*border-color: [^;]+;\s*$/, "só a cor da borda: nada de largura (layout) nem animação em loop");
  assert.ok(cssGravura.indexOf(".grupo-heroi.vez") > cssGravura.indexOf(".grupo-heroi.voce {"), "a vez vence a cor da sua carta");
});

// --- 4b: a cena da mesa em grupo se revela (pendência da Onda 3)
test("mesa em grupo: a cena nova se revela palavra a palavra no <span> da linha (cartão 322), com o texto inteiro no DOM", () => {
  const { api, anime, tocar } = mundo();
  const texto = "A porta range. Alguém respira do outro lado! Vocês esperam.";
  const linha = n("div", { class: "grupo-msg grupo-narrador" }, n("span", {}, texto));
  const log = n("div", { id: "grupo-log" }, linha);
  log.raiz = true;
  assert.equal(api.revelar(linha), true);
  assert.equal(linha.textContent, texto);
  assert.equal(anime.chamadas[0].alvos.length, 10, "dez palavras");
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
