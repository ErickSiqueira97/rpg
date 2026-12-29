// Anime.js Onda 2 (cartão 104): a rolagem do dado em tela cheia (static/rolagem-tela-cheia.js) e os ganchos dela na
// cena da mesa (static/mesa/mesa-jogo.js, jogarPedido). A tela cheia é a moldura da mesma sequência de passos: abre no
// lance ou, quando a cena espera o clique, já na espera com o Lançar (cartão 270); fecha no fim; o toque durante a rolagem
// é o Pular; movimento reduzido fica inline; só transform/opacity; crítico com anel e brasas, falha com peso, sem confete
// e sem loop.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// DOM mínimo com o que o palco usa: mover nós (insertBefore, nextSibling), closest, eventos e cabeça/corpo.
class No {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.parent = null;
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.style = {};
    this.hidden = false;
    this.disabled = false;
    this.textContent = "";
    this.className = "";
    this.id = "";
    this.classList = { add: (c) => { this.className += " " + c; } };
  }
  get parentNode() { return this.parent; }
  get nextSibling() {
    if (!this.parent) return null;
    const irmaos = this.parent.children;
    return irmaos[irmaos.indexOf(this) + 1] || null;
  }
  get isConnected() { let n = this; while (n.parent) n = n.parent; return n === globalThis.document.raiz; }
  addEventListener(tipo, fn, opcoes) { (this.ouvintes[tipo] ||= []).push({ fn, once: opcoes && opcoes.once }); }
  removeEventListener(tipo, fn) { this.ouvintes[tipo] = (this.ouvintes[tipo] || []).filter((o) => o.fn !== fn); }
  dispatch(tipo, extra = {}) {
    const evento = {
      type: tipo, target: this, defaultPrevented: false, propagationStopped: false,
      preventDefault() { this.defaultPrevented = true; }, stopPropagation() { this.propagationStopped = true; }, ...extra,
    };
    let alvo = this;
    while (alvo && !evento.propagationStopped) {
      const lista = alvo.ouvintes[tipo] || [];
      alvo.ouvintes[tipo] = lista.filter((o) => !o.once);
      lista.forEach((o) => o.fn(evento));
      alvo = alvo.parent;
    }
    return evento;
  }
  click() { if (!this.disabled) this.dispatch("click"); }
  _soltar(n) { if (n.parent) n.parent.children = n.parent.children.filter((c) => c !== n); n.parent = this; }
  append(...nos) { nos.forEach((n) => { this._soltar(n); this.children.push(n); }); }
  insertBefore(n, ref) {
    this._soltar(n);
    const i = ref ? this.children.indexOf(ref) : -1;
    if (i < 0) this.children.push(n); else this.children.splice(i, 0, n);
    return n;
  }
  replaceChildren(...nos) { this.children = []; this.append(...nos); }
  setAttribute(n, v) { this.atributos[n] = String(v); }
  getAttribute(n) { return this.atributos[n]; }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this); this.parent = null; }
  focus() { globalThis.document.activeElement = this; }
  scrollIntoView() {}
  contains(n) { for (; n; n = n.parent) if (n === this) return true; return false; }
  closest(sel) {
    for (let n = this; n; n = n.parent) if (sel === "dialog[open]" && n.tagName === "DIALOG" && n.open) return n;
    return null;
  }
  achar(classe) {
    for (const c of this.children) {
      if (c.className.split(" ").includes(classe)) return c;
      const dentro = c.achar(classe);
      if (dentro) return dentro;
    }
    return null;
  }
  todos(classe) {
    return this.children.flatMap((c) => [...(c.className.split(" ").includes(classe) ? [c] : []), ...c.todos(classe)]);
  }
}
const raiz = new No("html");
const head = new No("head");
const body = new No("body");
raiz.append(head, body);
globalThis.document = Object.assign(new No("#document"), {
  raiz, head, body, activeElement: null, createElement: (tag) => new No(tag),
});

let reduzido = false;
globalThis.matchMedia = (q) => ({ matches: reduzido && q.includes("reduce") });
const animacoes = [];
globalThis.window = { rpgAnimar: { sequencia: (passos, teto) => { animacoes.push({ passos, teto }); return true; } } };

const modulo = await import("../../static/rolagem-tela-cheia.js?v=2"); // a mesma URL que a mesa importa (uma instância só)
const { criarTelaCheia, destinosDasBrasas, folhaPronta, esperarFolha } = modulo;
const { jogarPedido } = await import("../../static/mesa/mesa-jogo.js");
const ler = (p) => readFileSync(new URL("../../" + p, import.meta.url), "utf-8");

const link = head.children.find((n) => n.tagName === "LINK");
const tick = () => new Promise((r) => setImmediate(r));

// Uma cena com cartão (faixa e área seguidas dos controles), como a do jogarPedido.
function cena() {
  const caixa = new No("div");
  caixa.className = "mesa-jogo";
  const faixa = new No("div");
  faixa.className = "mesa-faixa";
  const area = new No("div");
  area.className = "mesa-dados";
  const controles = new No("div");
  controles.className = "mesa-jogo-controles";
  caixa.append(faixa, area, controles);
  body.append(caixa);
  return { caixa, faixa, area, controles };
}

test("a folha do palco liga quando o módulo chega (fora da primeira tela) e, antes dela, o lance fica inline", async () => {
  assert.ok(link, "o módulo põe o <link> da folha na cabeça");
  assert.equal(link.href, "/static/rolagem-tela-cheia.css?v=2");
  const { caixa, faixa, area } = cena();
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
  assert.equal(folhaPronta(), false);
  assert.equal(tela.lance(), false, "sem a folha não há palco sem estilo");
  assert.equal(tela.espera(), false, "nem na espera");
  assert.equal(area.parent, caixa);
  assert.equal(await esperarFolha(5), false, "o teto vence: a cena não espera para sempre");
  // Cartão 270: a cena espera a folha que está a caminho (senão o Rápido, sem clique, rolava inteiro na caixa).
  const chegou = esperarFolha(60000);
  const inicio = Date.now();
  link.onload();
  assert.equal(await chegou, true);
  assert.ok(Date.now() - inicio < 1000, "resolve quando a folha chega, não no teto");
  assert.equal(folhaPronta(), true);
  assert.equal(await esperarFolha(0), true);
  caixa.remove();
});

test("abre no lance com a mesa e a faixa do próprio cartão; fecha devolvendo os dois ao lugar", () => {
  const { caixa, faixa, area, controles } = cena();
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
  animacoes.length = 0;
  assert.equal(tela.lance(), true);
  const palco = tela.palco;
  assert.equal(palco.parent, body, "o palco é uma camada da página");
  assert.equal(area.parent.className, "rtc-mesa", "a mesma área (o mesmo canvas) vai para o palco");
  assert.equal(faixa.parent, palco);
  assert.equal(palco.todos("mesa-jogo-lancar").length + palco.children.filter((n) => n.tagName === "BUTTON").length, 0,
    "sem botões na tela cheia");
  assert.equal(animacoes.length, 1, "a entrada é uma sequência só do ajudante");
  tela.lance(); // segundo lance com o palco aberto: não reabre nem reanima a entrada
  assert.equal(animacoes.length, 1);
  tela.fechar();
  assert.equal(palco.parent, null);
  assert.deepEqual(caixa.children, [faixa, area, controles], "faixa e mesa voltam antes dos controles, na ordem");
  caixa.remove();
});

test("dentro de um diálogo aberto o palco nasce no próprio diálogo (fica na camada de cima dele)", () => {
  const dialogo = new No("dialog");
  dialogo.open = true;
  body.append(dialogo);
  const { caixa, faixa, area } = cena();
  dialogo.append(caixa);
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
  tela.lance();
  assert.equal(tela.palco.parent, dialogo);
  tela.fechar();
  dialogo.remove();
});

test("toque, Enter, Espaço ou Esc no palco é o Pular da cena; com o palco fechado, nada", () => {
  const { caixa, faixa, area } = cena();
  let pulos = 0;
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar: () => { pulos += 1; } });
  tela.lance();
  tela.palco.dispatch("pointerdown");
  assert.equal(pulos, 1);
  for (const key of ["Enter", " ", "Escape"]) {
    const e = document.dispatch("keydown", { key });
    assert.equal(e.defaultPrevented, true, key);
  }
  assert.equal(pulos, 4);
  assert.equal(document.dispatch("keydown", { key: "a" }).defaultPrevented, false);
  tela.fechar();
  tela.palco.dispatch("pointerdown");
  document.dispatch("keydown", { key: "Enter" });
  assert.equal(pulos, 4);
  caixa.remove();
});

test("cartão 270/295: na espera o palco já abre com o Lançar embaixo da mesa; Enter lança, toque fora do botão e Esc não lançam", () => {
  const { caixa, faixa, area, controles } = cena();
  const lista = new No("ul");
  caixa.append(lista);
  const lancar = new No("button");
  lancar.className = "mesa-jogo-lancar";
  controles.append(lancar);
  let pulos = 0;
  let lances = 0;
  const tela = criarTelaCheia({ caixa, faixa, area, controles, aoTocar: () => { pulos += 1; }, aoConfirmar: () => { lances += 1; } });
  animacoes.length = 0;
  assert.equal(tela.espera(), true);
  const palco = tela.palco;
  assert.equal(palco.parent, body, "a espera já é na tela cheia");
  assert.equal(palco.dataset.esperando, "true");
  assert.equal(area.parent.className, "rtc-mesa");
  assert.equal(controles.parent, palco, "o Lançar do cartão vai para o palco (o mesmo nó, nenhum botão novo)");
  const ordem = palco.children.map((n) => n.className);
  assert.ok(ordem.indexOf("mesa-faixa") < ordem.indexOf("rtc-mesa") && ordem.indexOf("rtc-mesa") < ordem.indexOf("mesa-jogo-controles"),
    "faixa, mesa e o Lançar embaixo: " + ordem.join(","));
  assert.equal(animacoes.length, 1, "a entrada anima uma vez");
  lancar.dispatch("pointerdown");
  assert.equal(pulos, 0, "o toque no próprio Lançar é o clique dele (o dado rola animado), não o Pular");
  // Cartão 320: só o Lançar e seus atalhos iniciam o lance.
  palco.dispatch("pointerdown");
  area.dispatch("pointerdown");
  assert.equal(pulos, 0, "na espera, tocar na mesa ou no palco não pula");
  assert.equal(document.dispatch("keydown", { key: "Enter" }).defaultPrevented, true);
  document.dispatch("keydown", { key: " " });
  assert.equal(lances, 2, "Enter e Espaço lançam");
  assert.equal(pulos, 0, "e não pulam");
  assert.equal(document.dispatch("keydown", { key: "Escape" }).defaultPrevented, true, "Esc não vaza para fechar nada");
  assert.equal(pulos, 0, "Esc não dispara o lance");
  assert.equal(lances, 2);
  // O clique virou lance: mesmo palco, sem reabrir; o toque continua sendo o Pular, até no lugar do botão.
  assert.equal(tela.lance(), true);
  assert.equal(animacoes.length, 1, "do clique ao lance o palco não fecha nem reanima");
  assert.equal(palco.dataset.esperando, undefined);
  palco.dispatch("pointerdown");
  lancar.dispatch("pointerdown");
  assert.equal(pulos, 2);
  tela.espera(); // segundo clique da mesma cena (ex.: iniciativa e depois o ataque): continua aberto
  assert.equal(animacoes.length, 1);
  tela.fechar();
  assert.equal(palco.parent, null);
  assert.deepEqual(caixa.children, [faixa, area, controles, lista], "tudo volta ao cartão, na ordem de antes");
  assert.equal(palco.dataset.esperando, undefined);
  caixa.remove();
});

test("crítico: anel dourado centrado no dado e brasas saindo, só transform/opacity; sem confete", () => {
  const { caixa, faixa, area } = cena();
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
  tela.lance();
  animacoes.length = 0;
  assert.equal(tela.momento("critico", { posicao: { x: 0.4, y: 0.55 } }), true);
  const anel = tela.palco.achar("rtc-anel");
  assert.ok(anel);
  assert.equal(anel.style.left, "40.00%");
  assert.equal(anel.style.top, "55.00%");
  assert.equal(anel.todos("rtc-brasa").length, destinosDasBrasas().length);
  assert.equal(tela.palco.todos("rtc-confete").length, 0);
  assert.equal(tela.palco.dataset.momento, "critico");
  const [seq] = animacoes;
  const props = new Set(seq.passos.flatMap((p) => Object.keys(p.params)));
  for (const p of props) assert.ok(["opacity", "scale", "translateX", "translateY", "duration", "ease", "delay"].includes(p), p);
  assert.ok(seq.teto <= 900);
  // Sem posição da mesa: o centro.
  tela.momento("critico");
  assert.equal(tela.palco.todos("rtc-anel").length, 1, "um anel por lance: o anterior sai");
  assert.equal(tela.palco.achar("rtc-anel").style.left, "50.00%");
  tela.lance(); // o lance seguinte (o dano) limpa o momento
  assert.equal(tela.palco.todos("rtc-anel").length, 0);
  assert.equal(tela.palco.dataset.momento, undefined);
  tela.fechar();
  caixa.remove();
});

test("falha crítica: peso próprio (sombra e queda seca), sem anel nem brasas; comum: nada", () => {
  const { caixa, faixa, area } = cena();
  const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
  tela.lance();
  animacoes.length = 0;
  assert.equal(tela.momento("falha", { rapido: true }), true);
  assert.ok(tela.palco.achar("rtc-peso"));
  assert.equal(tela.palco.todos("rtc-anel").length + tela.palco.todos("rtc-brasa").length, 0);
  const passos = animacoes[0].passos;
  assert.ok(passos.some((p) => p.params.translateY && p.params.translateY.from < 0), "a mesa cai");
  assert.ok(!passos.some((p) => /back|elastic|bounce/i.test(String(p.params.ease))), "sem quique nem mola");
  assert.ok(animacoes[0].teto < 400, "no Rápido, mais curto");
  assert.equal(tela.momento(null), false);
  assert.equal(tela.momento("acerto"), false);
  tela.fechar();
  assert.equal(tela.momento("critico"), false, "palco fechado: nenhum efeito");
  caixa.remove();
});

test("sem o Anime.js o palco abre igual e o anel do crítico aparece parado (estado final do CSS)", () => {
  const ajudante = window.rpgAnimar;
  delete window.rpgAnimar;
  try {
    const { caixa, faixa, area } = cena();
    const tela = criarTelaCheia({ caixa, faixa, area, aoTocar() {} });
    assert.equal(tela.lance(), true);
    tela.momento("critico");
    assert.ok(tela.palco.achar("rtc-anel"));
    tela.fechar();
    caixa.remove();
  } finally {
    window.rpgAnimar = ajudante;
  }
});

test("movimento reduzido: não há tela cheia (a rolagem fica inline, como hoje)", () => {
  reduzido = true;
  try {
    const { caixa, faixa, area } = cena();
    assert.equal(criarTelaCheia({ caixa, faixa, area, aoTocar() {} }), null);
    caixa.remove();
  } finally {
    reduzido = false;
  }
});

// ------------------------------------------------------------------ na cena da mesa (jogarPedido)
const pedidoCritico = {
  grupos: [
    { rotulo: "Seu ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 20 }] },
    { rotulo: "Dano", quem: "jogador", dados: [{ tipo: "d6", valor: 5 }], danoConta: { final: 10, mod: 0, tipo: "cortante" } },
  ],
  resumo: { dados: [20], natural: 20, total: 25, modificadores: [{ valor: 5 }], critico: true, resultado: "sucesso", ca: 14 },
};
// Mesa falsa: cada lance espera o Pular (segurar) ou termina sozinho. Guarda onde a área estava em cada lance.
function mesaFalsa({ segurar = false } = {}) {
  const registro = { lances: [], pulou: 0, soltar: null };
  const abrirMesa = async (area) => ({
    modo: "falsa",
    lancar: () => {
      registro.lances.push(area.parent && area.parent.className);
      if (!segurar) return Promise.resolve();
      return new Promise((r) => { registro.soltar = r; });
    },
    pular: () => { registro.pulou += 1; if (registro.soltar) registro.soltar(); },
    posicao: () => ({ x: 0.5, y: 0.45 }),
    limpar: () => {},
    fechar: () => {},
  });
  return { registro, abrirMesa };
}
const PAUSAS = { passo: 0, veredito: 0, destaque: 0 };

test("na cena (cartão 270): o Normal já espera o clique na tela cheia, com o Lançar; o lance e os passos seguintes também", async () => {
  const host = new No("div");
  body.append(host);
  const { registro, abrirMesa } = mesaFalsa();
  animacoes.length = 0;
  const fim = jogarPedido(host, pedidoCritico, { abrirMesa, pausas: PAUSAS });
  await tick();
  const palco = body.achar("rtc-palco");
  assert.ok(palco, "esperando o clique, a tela cheia já está aberta (nada de mesa dentro da caixa da narração)");
  const lancar = palco.achar("mesa-jogo-lancar");
  assert.ok(lancar, "o Lançar está no palco");
  assert.equal(lancar.hidden, false, "Normal: espera o clique");
  assert.equal(host.achar("mesa-jogo-lancar"), null, "e não ficou nenhum Lançar no cartão");
  assert.equal(palco.achar("mesa-dados").parent.className, "rtc-mesa", "a mesa do jogo está no palco");
  lancar.dispatch("pointerdown");
  assert.equal(registro.lances.length, 0, "o toque no Lançar não pula: o clique dele é que lança");
  assert.equal(lancar.hidden, false);
  lancar.click();
  const caixa = await fim;
  assert.deepEqual(registro.lances, ["rtc-mesa", "rtc-mesa"], "o d20 e o dano rolaram na tela cheia");
  assert.ok(animacoes.some((a) => a.passos.some((p) => Array.isArray(p.alvos))), "o crítico animou as brasas");
  assert.equal(body.todos("rtc-palco").length, 0, "no fim o palco sai");
  assert.ok(caixa.className.includes("mesa-jogo-fim"));
  assert.ok(caixa.achar("mesa-jogo-lista").children.length >= 2, "o cartão fica com os resultados");
  host.remove();
});

for (const rotulo of ["Perícia", "Essência", "Seu ataque"]) {
  test("320: " + rotulo + " espera o botão e lança sem pular a animação", async () => {
    const host = new No("div");
    body.append(host);
    const { registro, abrirMesa } = mesaFalsa({ segurar: true });
    const pedido = { ...pedidoCritico, grupos: [{ ...pedidoCritico.grupos[0], rotulo }] };
    const fim = jogarPedido(host, pedido, { abrirMesa, pausas: PAUSAS });
    await tick();
    const palco = body.achar("rtc-palco");
    palco.dispatch("pointerdown");
    palco.achar("mesa-dados").dispatch("pointerdown");
    await tick();
    assert.equal(registro.lances.length, 0);
    assert.equal(palco.dataset.esperando, "true");
    const lancar = palco.achar("mesa-jogo-lancar");
    lancar.dispatch("pointerdown");
    lancar.click();
    await tick();
    assert.deepEqual(registro.lances, ["rtc-mesa"]);
    assert.equal(registro.pulou, 0);
    registro.soltar();
    const caixa = await fim;
    assert.equal(caixa.achar("mesa-placar-numero").textContent, "20");
    host.remove();
  });
}

test("na cena: um toque no meio da rolagem resolve todos os passos e cai no estado final (os mesmos números)", async () => {
  const host = new No("div");
  body.append(host);
  const { registro, abrirMesa } = mesaFalsa({ segurar: true });
  const fim = jogarPedido(host, pedidoCritico, { abrirMesa, ritmo: "rapido", pausas: PAUSAS });
  await tick();
  const palco = body.achar("rtc-palco");
  assert.ok(palco, "Rápido: o d20 rola sozinho, já na tela cheia");
  palco.dispatch("pointerdown");
  const caixa = await fim;
  assert.ok(registro.pulou >= 1);
  assert.equal(registro.lances.length, 2, "o dano também foi resolvido");
  assert.equal(body.todos("rtc-palco").length, 0);
  const lista = caixa.achar("mesa-jogo-lista");
  const textoDe = (n) => [n.textContent, ...n.children.map(textoDe)].join(" "); // o texto do item e o dos filhos
  const texto = lista.children.map(textoDe).join(" | ");
  assert.match(texto, /Dano/, "o passo do dano está no cartão");
  assert.equal(caixa.achar("mesa-placar-numero").textContent, "20", "o número é o do servidor");
  host.remove();
});

test("na cena: movimento reduzido e a prévia da Loja (telaCheia: false) ficam inline", async () => {
  for (const [opcoes, antes] of [[{}, () => { reduzido = true; }], [{ telaCheia: false }, () => {}]]) {
    antes();
    try {
      const host = new No("div");
      body.append(host);
      const { registro, abrirMesa } = mesaFalsa();
      await jogarPedido(host, pedidoCritico, { abrirMesa, semClique: true, pausas: PAUSAS, ...opcoes });
      assert.deepEqual(registro.lances, ["mesa-jogo", "mesa-jogo"]);
      host.remove();
    } finally {
      reduzido = false;
    }
  }
});

// ------------------------------------------------------------------ fontes
test("a folha não anima nada sozinha (sem loop, sem keyframe, sem transição) e não anima blur nem sombra", () => {
  const css = ler("static/rolagem-tela-cheia.css");
  assert.doesNotMatch(css, /@keyframes|animation\s*:|transition\s*:/);
  assert.doesNotMatch(css, /filter\s*:|blur\(/);
  assert.match(css, /\.rtc-brasa\s*\{[^}]*opacity:\s*0;/, "brasas terminam invisíveis");
  const js = ler("static/rolagem-tela-cheia.js");
  assert.doesNotMatch(js, /boxShadow|filter|blur|loop:\s*true|confete/i);
});

test("os ganchos na cena: módulo importado pela mesa, Loja opta por fora, versões sobem juntas", () => {
  const mesa = ler("static/mesa/mesa-jogo.js");
  assert.match(mesa, /from "\.\.\/rolagem-tela-cheia\.js\?v=2"/);
  assert.match(ler("static/mesa/colecao.js"), /telaCheia: false/);
  for (const nome of ["app.js", "grupo.js", "duelo-tela.js", "vida-nivel.js", "mesa/colecao.js"]) {
    assert.ok(ler("static/" + nome).includes("mesa-jogo.js?v=23"), nome);
  }
});
