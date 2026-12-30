// Cartão 337: a janela de detalhe de Aventuras (um <dialog> só, reaproveitado) não pode ser fechada por um fechamento
// anterior. Dois atrasos do navegador faziam isso, e o CI (painéis) caía em PRs que nem tocavam em Aventuras:
//   1) o evento "close" do <dialog> chega numa tarefa depois do close(); com a janela reaberta nesse meio, o ouvinte
//      fechava a nova;
//   2) o history.back() do fechamento escolhe o alvo (a página) na hora da chamada e o popstate chega depois; com a nova
//      janela já empilhada, esse popstate a fechava.
// O trecho da janela sai do próprio aventuras.js e roda aqui com um navegador de mentira que tem esses dois atrasos.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
const inicio = fonte.indexOf("let janela = null;");
const fim = fonte.indexOf("\n", fonte.indexOf("function saindo()"));
assert.ok(inicio > 0 && fim > inicio, "trecho da janela não achado em aventuras.js");
const trecho = fonte.slice(inicio, fim);

const tarefa = (ms = 30) => new Promise((pronto) => setTimeout(pronto, ms));

function carregar() {
  const document = criarDocumento();
  document.querySelectorAll = () => [];
  const tela = new Elemento(document, "section");
  document.body.append(tela);
  // O <dialog> como no Chromium: close() fecha já e o evento "close" vem numa tarefa seguinte.
  Elemento.prototype.showModal = function () { this.open = true; };
  Elemento.prototype.close = function () { this.open = false; setTimeout(() => this.dispatch("close"), 0); };
  Elemento.prototype.focus = function () { this.ownerDocument.activeElement = this; };
  Elemento.prototype.contains = function (n) { return n === this || this._descendentes().includes(n); };

  // Histórico como no Chromium: back() fixa o alvo na chamada; a travessia e o popstate chegam depois.
  const passos = [{ state: null }];
  let i = 0;
  const ouvintes = [];
  const history = {
    get state() { return passos[i].state; },
    pushState(state) { passos.splice(i + 1); passos.push({ state }); i++; },
    back() { const alvo = Math.max(0, i - 1); setTimeout(() => { i = alvo; [...ouvintes].forEach((o) => { if (o.once) ouvintes.splice(ouvintes.indexOf(o), 1); o.fn({ state: passos[i].state }); }); }, 10); },
  };
  const window = {
    history,
    rpgCota: { esgotado: () => false },
    addEventListener(tipo, fn, op) { if (tipo === "popstate") ouvintes.push({ fn, once: Boolean(op && op.once) }); },
    removeEventListener(tipo, fn) { if (tipo === "popstate") { const k = ouvintes.findIndex((o) => o.fn === fn); if (k >= 0) ouvintes.splice(k, 1); } },
  };
  const itens = ["farol-de-vespera", "cicatriz-do-multiverso"].map((id) => ({ id, titulo: id, rank: "E", status: "disponivel", mapas: [] }));
  const no = (tag, classe, texto) => { const e = document.createElement(tag); if (classe) e.className = classe; if (texto != null) e.textContent = texto; return e; };
  const botao = (classe, texto, aoClicar) => { const b = no("button", classe, texto); b.addEventListener("click", aoClicar); return b; };
  const $ = (sel) => (sel === "#tela-aventuras" || sel === "#lobby" ? tela : null);
  const api = new Function(
    "window", "history", "document", "MutationObserver", "$", "no", "botao", "itens",
    `let aberto = null; const cotaTurnosHoje = 0, rpgMapa = { destruir() {} };
     const vistaAtual = () => "jogar", conteudos = () => itens, daVista = (_v, t) => t, buscarMapas = async () => null;
     const detalhe = () => ({ corpo: [], acao: [] });
     ${trecho}
     return { abrirDetalhe, fecharDetalhe, dialogo: () => janela && janela.dialogo, aberto: () => aberto };`,
  )(window, history, document, class { observe() {} }, $, no, botao, itens);
  const voltarDoCelular = () => history.back();
  return { ...api, history, passo: () => i, voltarDoCelular };
}

test("fechar pelo × e abrir outra na mesma tarefa: os atrasos do fechamento anterior não fecham a nova", async () => {
  const t = carregar();
  await t.abrirDetalhe("farol-de-vespera");
  await tarefa();
  assert.equal(t.passo(), 1);
  t.dialogo().querySelector(".fechar-x").click();
  await t.abrirDetalhe("cicatriz-do-multiverso");
  await tarefa();
  assert.equal(t.dialogo().open, true, "a janela nova continua aberta");
  assert.equal(t.aberto(), "cicatriz-do-multiverso");
  assert.equal(t.dialogo().dataset.conteudo, "cicatriz-do-multiverso");
  assert.equal(t.passo(), 1, "um passo só da janela no histórico");
  assert.equal(t.history.state && t.history.state.rpgAventura, "cicatriz-do-multiverso");
  t.voltarDoCelular(); // o voltar do celular ainda fecha a janela nova
  await tarefa();
  assert.equal(t.dialogo().open, false);
  assert.equal(t.aberto(), null);
  assert.equal(t.passo(), 0);
});

test("Esc e abrir outra na mesma tarefa: a nova fica aberta", async () => {
  const t = carregar();
  await t.abrirDetalhe("farol-de-vespera");
  await tarefa();
  t.dialogo().dispatch("cancel");
  await t.abrirDetalhe("cicatriz-do-multiverso");
  await tarefa();
  assert.equal(t.dialogo().open, true);
  assert.equal(t.aberto(), "cicatriz-do-multiverso");
  assert.equal(t.passo(), 1);
});

test("fechar a nova antes de o voltar anterior chegar não volta duas vezes", async () => {
  const t = carregar();
  await t.abrirDetalhe("farol-de-vespera");
  await tarefa();
  t.fecharDetalhe();
  await t.abrirDetalhe("cicatriz-do-multiverso");
  t.fecharDetalhe();
  await tarefa();
  assert.equal(t.dialogo().open, false);
  assert.equal(t.aberto(), null);
  assert.equal(t.passo(), 0, "o histórico volta à página e não passa dela");
});

test("o fechamento de sempre segue igual: × fecha e desfaz o passo; o voltar do celular fecha", async () => {
  const t = carregar();
  await t.abrirDetalhe("farol-de-vespera");
  await tarefa();
  t.dialogo().querySelector(".fechar-x").click();
  await tarefa();
  assert.equal(t.dialogo().open, false);
  assert.equal(t.passo(), 0);
  await t.abrirDetalhe("farol-de-vespera");
  await tarefa();
  assert.equal(t.passo(), 1);
  t.voltarDoCelular();
  await tarefa();
  assert.equal(t.dialogo().open, false);
  assert.equal(t.passo(), 0);
});
