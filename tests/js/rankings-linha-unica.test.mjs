// Cartão 168 (auditoria 141-A10): nos Rankings, cada fato aparece uma vez.
//  - uma aba por lista do catálogo do servidor (nem lista sem aba, nem aba sem lista);
//  - a linha do jogador aparece uma vez: a âncora "Sua linha" só existe enquanto a linha de verdade não está à
//    vista NEM um pouco, medida na faixa que o jogador enxerga (a janela menos as barras presas).
import { test } from "node:test";
import assert from "node:assert/strict";
import { criarDocumento } from "./dom-minimo.mjs";
import { abas, abasDoCatalogo, margemDaFaixa, vigiarMinhaLinha } from "../../static/rankings.js";

const CATALOGO = [
  { id: "liga", nome: "Liga Ranqueada", curto: "Liga" }, { id: "nivel", nome: "Nível e XP", curto: "Nível" },
  { id: "poder", nome: "Poder", curto: "Poder" }, { id: "conquistas", nome: "Conquistas", curto: "Conquistas" },
  { id: "bestiario", nome: "Bestiário", curto: "Bestiário" }, { id: "duelos", nome: "Duelos", curto: "Duelos" },
];

test("número de abas = número de listas do catálogo, cada uma com o seu nome", () => {
  globalThis.document = criarDocumento();
  for (const catalogo of [CATALOGO, [...CATALOGO, { id: "evento", nome: "Ranking ES", curto: "ES" }], CATALOGO.slice(0, 1)]) {
    const tabs = abas(catalogo).querySelectorAll("button");
    assert.equal(tabs.length, catalogo.length);
    assert.deepEqual(tabs.map((t) => t.id), catalogo.map((r) => "rk-aba-" + r.id));
    assert.deepEqual(tabs.map((t) => t.textContent), catalogo.map((r) => r.curto));
  }
});

test("lista repetida no catálogo ganha uma aba só; sem nome, não vira aba de id cru", () => {
  assert.deepEqual(abasDoCatalogo([...CATALOGO, CATALOGO[4]]).map(([id]) => id), CATALOGO.map((r) => r.id));
  assert.deepEqual(abasDoCatalogo([{ id: "x" }, { id: "y", nome: "Ípsilon" }]), [["y", "Ípsilon"]]);
});

test("a faixa vista é a janela menos as barras presas", () => {
  assert.equal(margemDaFaixa(640, [{ top: 572, bottom: 640 }]), "0px 0px -68px 0px");
  assert.equal(margemDaFaixa(768, [{ top: 0, bottom: 48 }]), "-48px 0px 0px 0px");
  assert.equal(margemDaFaixa(768, []), "0px 0px 0px 0px");
  assert.equal(margemDaFaixa(640, [{ top: 300, bottom: 360 }]), "0px 0px 0px 0px"); // no meio da tela não é barra
});

function cenario({ foraDoTopo = false, barra = { top: 572, bottom: 640 } } = {}) {
  const document = criarDocumento();
  const nav = document.createElement("nav");
  nav.getClientRects = () => [barra];
  nav.getBoundingClientRect = () => barra;
  document.querySelectorAll = (sel) => (sel === "#lobby .lobby-nav" ? [nav] : []);
  globalThis.document = document;
  globalThis.window = { document, innerHeight: 640 };
  globalThis.getComputedStyle = () => ({ position: "fixed" });
  const observados = [];
  globalThis.IntersectionObserver = class {
    constructor(fn, opcoes) { this.fn = fn; this.opcoes = opcoes; observados.push(this); }
    observe(alvo) { this.alvo = alvo; }
    disconnect() { this.desligado = true; }
  };
  const minha = document.createElement("li");
  const raiz = { querySelector: () => minha };
  const ancora = document.createElement("div");
  ancora.hidden = foraDoTopo ? false : true;
  vigiarMinhaLinha(raiz, ancora, { eu: { posicao: 6 }, euForaDoTopo: foraDoTopo });
  return { observados, ancora, minha };
}

test("linha do jogador única: a âncora some com qualquer pedaço da linha à vista, na faixa sem a barra", () => {
  const { observados, ancora, minha } = cenario();
  assert.equal(observados.length, 1);
  const io = observados[0];
  assert.equal(io.alvo, minha);
  assert.equal(io.opcoes.threshold, 0, "limiar 0: um pedaço da linha à vista já basta para tirar a âncora");
  assert.equal(io.opcoes.rootMargin, "0px 0px -68px 0px", "a barra de abas não conta como faixa vista");
  assert.equal(ancora.hidden, true, "começa sem âncora até o observador medir");
  // Saindo por cima com 31% da linha ainda à vista (o caso do print): o navegador diz que cruza a faixa.
  io.fn([{ isIntersecting: true, intersectionRatio: 0.31 }]);
  assert.equal(ancora.hidden, true, "linha à vista: nada de segunda cópia no pé");
  io.fn([{ isIntersecting: false, intersectionRatio: 0 }]);
  assert.equal(ancora.hidden, false, "linha fora da faixa: a âncora mostra onde o jogador está");
});

test("fora do topo 100 a âncora é a única cópia e não há observador", () => {
  const { observados, ancora } = cenario({ foraDoTopo: true });
  assert.equal(observados.length, 0);
  assert.equal(ancora.hidden, false);
});
