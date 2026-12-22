// UX-1: viajar pelo mapa da missão em 1 toque. O mesmo botão aparece no card do ponto e no mapa
// em tela cheia: "Ir para cá" (ponto já visitado) e "Seguir para cá" (o próximo objetivo).
// Pontos sem viagem (pendentes) não ganham botão. (O "Ver como lista" saiu em 21/12.)
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela, Elemento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

// O mapa mede a carta e os rótulos; aqui tudo mede 0 (não há layout), o que basta para os botões.
Elemento.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; };
Elemento.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
Object.defineProperty(Elemento.prototype, "clientWidth", { get() { return 0; }, configurable: true });

function dadosDaMissao() {
  const no = (id, tipo, titulo, estado, acao, extra = {}) => ({ id, tipo, titulo, subtitulo: titulo, x: 100, y: 100, estado, acao, objetivos: [], ...extra });
  return {
    tipo: "missao", titulo: "O sinal do farol", lugar: "Porto de Véspera",
    coord: { largura: 1000, altura: 600 }, leyenda: [], arestas: [],
    nos: [
      no("entrada", "local", "Cais de Véspera", "concluido", { tipo: "irPara", id: "entrada", texto: "Volto para Cais de Véspera." }, { visitado: true }),
      no("obj-causaDescoberta", "objetivo", "Investigar o farol", "disponivel", { tipo: "seguir", id: "obj-causaDescoberta", texto: "Sigo para Escadaria do farol." }),
      no("obj-guardiaoDerrotado", "objetivo", "Passar pelo Guardião", "pendente", { tipo: "detalhe", id: "obj-guardiaoDerrotado" }),
    ],
  };
}

function carregar() {
  const tela = montarTela(require, ["../../static/mapa.js"]);
  tela.window.matchMedia = () => ({ matches: false, addEventListener() {} });
  globalThis.history = { state: null, pushState() {}, back() {} };
  globalThis.window.addEventListener = () => {};
  globalThis.window.removeEventListener = () => {};
  return tela;
}

function botoesDeViagem(raiz) {
  return raiz.querySelectorAll("button").filter((b) => b.dataset.acao === "irPara" || b.dataset.acao === "seguir");
}

function selecionarNo(alvo, id) {
  const g = alvo.querySelectorAll("g").find((n) => (n.dataset.id || n.getAttribute("data-id")) === id && n.getAttribute("role") === "button");
  assert.ok(g, "ponto " + id + " desenhado");
  g.dispatch("click", { stopPropagation() {} });
}

test("card do ponto: 'Seguir para cá' no próximo objetivo e 'Ir para cá' no visitado, com a ação do ponto", () => {
  const { window, document } = carregar();
  const alvo = document.createElement("section");
  document.body.append(alvo);
  const acoes = [];
  window.rpgMapa.montar({ alvo, dados: dadosDaMissao(), onAcao: (acao) => acoes.push(acao) });

  selecionarNo(alvo, "obj-causaDescoberta");
  const seguir = alvo.querySelector(".mp-painel button[data-acao=\"seguir\"]");
  assert.ok(seguir, "card do próximo objetivo tem o botão");
  assert.equal(seguir.textContent, "Seguir para cá");
  seguir.click();
  assert.deepEqual(acoes.at(-1), { tipo: "seguir", id: "obj-causaDescoberta", texto: "Sigo para Escadaria do farol." });

  selecionarNo(alvo, "obj-causaDescoberta"); // fecha
  selecionarNo(alvo, "entrada");
  const ir = alvo.querySelector(".mp-painel button[data-acao=\"irPara\"]");
  assert.ok(ir, "card do ponto visitado tem 'Ir para cá'");
  assert.equal(ir.textContent, "Ir para cá");
  ir.click();
  assert.equal(acoes.at(-1).tipo, "irPara");

  selecionarNo(alvo, "entrada");
  selecionarNo(alvo, "obj-guardiaoDerrotado");
  assert.equal(botoesDeViagem(alvo.querySelector(".mp-painel")).length, 0, "objetivo pendente não ganha viagem");
});

test("painel sem X próprio; Esc e toque no fundo fecham o painel, não o mapa", () => {
  const { window, document } = carregar();
  const alvo = document.createElement("section");
  document.body.append(alvo);
  window.rpgMapa.montar({ alvo, dados: dadosDaMissao(), onAcao: () => {} });
  const painel = alvo.querySelector(".mp-painel");
  const svg = alvo.querySelector(".mp-svg");
  selecionarNo(alvo, "obj-causaDescoberta");
  assert.equal(painel.dataset.vazio, "false");
  assert.equal(alvo.querySelector(".mp-fechar"), null, "o painel não tem X: o único X é o de fechar o mapa");
  svg.dispatch("keydown", { key: "Escape", preventDefault() {} });
  assert.equal(painel.dataset.vazio, "true", "Esc fecha o painel");
  selecionarNo(alvo, "obj-causaDescoberta");
  assert.equal(painel.dataset.vazio, "false");
  svg.setPointerCapture = () => {};
  svg.dispatch("pointerdown", { clientX: 10, clientY: 10 });
  svg.dispatch("pointerup", { clientX: 11, clientY: 10 });
  assert.equal(painel.dataset.vazio, "true", "toque seco no fundo fecha o painel");
});

test("um caminho só pra tela cheia: o expandir do cluster, quando quem monta oferece", () => {
  const { window, document } = carregar();
  const alvo = document.createElement("section");
  document.body.append(alvo);
  let abriu = 0;
  window.rpgMapa.montar({ alvo, dados: dadosDaMissao(), onAcao: () => {}, onTelaCheia: () => abriu++ });
  const expandir = alvo.querySelector(".mp-expandir");
  assert.ok(expandir, "com onTelaCheia, o cluster tem o botão de tela cheia");
  assert.equal(alvo.querySelector(".mp-enquadrar"), null, "e o 'Enquadrar' não divide o lugar com ele");
  expandir.click();
  assert.equal(abriu, 1);
  const alvo2 = document.createElement("section");
  document.body.append(alvo2);
  window.rpgMapa.montar({ alvo: alvo2, dados: dadosDaMissao(), onAcao: () => {} });
  assert.ok(alvo2.querySelector(".mp-enquadrar"), "sem a oferta, o cluster mantém o 'Enquadrar'");
  assert.equal(alvo2.querySelector(".mp-expandir"), null);
});

test("sem 'Ver como lista': a tela do mapa é só mapa (Erick, 21/12)", () => {
  const { window, document } = carregar();
  const alvo = document.createElement("section");
  document.body.append(alvo);
  window.rpgMapa.montar({ alvo, dados: dadosDaMissao(), onAcao: () => {} });
  assert.equal(alvo.querySelector(".mp-lista"), null);
  assert.equal(alvo.querySelector(".mp-detalhes"), null);
});

test("tela cheia: o mesmo card com 'Ir para cá' e 'Seguir para cá'", () => {
  const { window, document } = carregar();
  document.body.append = Elemento.prototype.append.bind(document.body);
  Elemento.prototype.showModal = function () { this.open = true; };
  Elemento.prototype.close = function () { this.open = false; };
  const acoes = [];
  window.rpgMapa.abrir({ dados: dadosDaMissao(), onAcao: (acao) => acoes.push(acao) });
  const dialogo = document.body.querySelector("dialog");
  assert.ok(dialogo && dialogo.open, "mapa em tela cheia aberto");
  const corpo = dialogo.querySelector(".mp-tela-corpo");
  selecionarNo(corpo, "obj-causaDescoberta");
  const seguir = corpo.querySelector(".mp-painel button[data-acao=\"seguir\"]");
  assert.ok(seguir, "tela cheia tem 'Seguir para cá'");
  seguir.click();
  assert.equal(acoes.at(-1).tipo, "seguir");
  assert.equal(corpo.querySelector(".mp-lista"), null, "tela cheia também não tem lista");
  window.rpgMapa.fechar();
});
