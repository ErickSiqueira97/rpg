// Corrida de janelas no mapa em tela cheia (mesmo desenho do #668 em Aventuras): fechar o mapa chama history.back(), que
// só chega numa tarefa seguinte. Reabrir o mapa antes disso não pode deixar o popstate do fechamento anterior fechar o novo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela, Elemento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
Elemento.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; };
Elemento.prototype.getBBox = function () { return { x: 0, y: 0, width: 0, height: 0 }; };
Object.defineProperty(Elemento.prototype, "clientWidth", { get() { return 0; }, configurable: true });
Elemento.prototype.showModal = function () { this.open = true; };
Elemento.prototype.close = function () { this.open = false; };

const dados = () => ({ tipo: "missao", titulo: "O sinal", lugar: "Véspera", coord: { largura: 1000, altura: 600 }, leyenda: [], arestas: [],
  nos: [{ id: "entrada", tipo: "local", titulo: "Cais", subtitulo: "Cais", x: 100, y: 100, estado: "atual", objetivos: [], visitado: true }] });

// Histórico do navegador com o back() assíncrono: a travessia e o popstate chegam numa tarefa seguinte.
function carregar() {
  const tela = montarTela(require, ["../../static/mapa.js"]);
  tela.window.matchMedia = () => ({ matches: false, addEventListener() {} });
  tela.document.body.append = Elemento.prototype.append.bind(tela.document.body);
  const ouvintes = new Set();
  const passos = [{ state: null }];
  let i = 0;
  globalThis.history = {
    get state() { return passos[i].state; },
    get length() { return passos.length; },
    pushState(state) { passos.splice(i + 1); passos.push({ state }); i++; },
    back() { setTimeout(() => { if (i > 0) { i--; [...ouvintes].forEach((fn) => fn({ state: passos[i].state })); } }, 0); },
  };
  globalThis.window.addEventListener = (tipo, fn) => { if (tipo === "popstate") ouvintes.add(fn); };
  globalThis.window.removeEventListener = (tipo, fn) => { if (tipo === "popstate") ouvintes.delete(fn); };
  const voltar = () => history.back();
  const aberto = () => tela.document.body.querySelectorAll("dialog").filter((d) => d.open).length;
  return { tela, voltar, aberto, passo: () => i, passos };
}
const tarefa = () => new Promise((pronto) => setTimeout(pronto, 20));

test("fechar pelo × e reabrir na mesma tarefa: o voltar do fechamento não fecha o mapa novo", async () => {
  const { tela, voltar, aberto, passo } = carregar();
  tela.window.rpgMapa.abrir({ dados: dados() });
  await tarefa();
  assert.equal(passo(), 1);
  tela.window.rpgMapa.fechar();
  tela.window.rpgMapa.abrir({ dados: dados() });
  await tarefa();
  assert.equal(aberto(), 1, "o mapa reaberto continua aberto");
  assert.equal(passo(), 1, "um passo só do mapa no histórico");
  assert.ok(history.state && history.state.rpgMapa);
  voltar(); // o voltar do celular ainda fecha o mapa novo
  await tarefa();
  assert.equal(aberto(), 0);
  assert.equal(passo(), 0);
});

test("abrir com um mapa já aberto troca o mapa sem fechá-lo pelo voltar atrasado", async () => {
  const { tela, aberto, passo } = carregar();
  tela.window.rpgMapa.abrir({ dados: dados() });
  await tarefa();
  tela.window.rpgMapa.abrir({ dados: dados() });
  await tarefa();
  assert.equal(aberto(), 1);
  assert.equal(passo(), 1);
});

test("fechar o mapa reaberto antes de o voltar anterior chegar não volta duas vezes", async () => {
  const { tela, aberto, passo } = carregar();
  tela.window.rpgMapa.abrir({ dados: dados() });
  await tarefa();
  tela.window.rpgMapa.fechar();
  tela.window.rpgMapa.abrir({ dados: dados() });
  tela.window.rpgMapa.fechar();
  await tarefa();
  assert.equal(aberto(), 0);
  assert.equal(passo(), 0, "o histórico volta à página, não passa dela");
});

test("341: mudar a cena atualiza título, lugar e nomes acessíveis sem reabrir o mapa", async () => {
  const { tela, passo, aberto } = carregar();
  const mapa = tela.window.rpgMapa;
  mapa.abrir({ dados: dados() });
  await tarefa();
  const dialogo = tela.document.body.querySelector("dialog");
  const novo = { ...dados(), titulo: "A passagem", lugar: "Garganta Branca" };
  const inst = mapa.atualizarTelaCheia(novo);
  assert.equal(dialogo.querySelector(".mp-tela-titulo").textContent, novo.titulo);
  assert.equal(dialogo.querySelector(".mp-tela-lugar").textContent, novo.lugar);
  assert.equal(dialogo.getAttribute("aria-label"), "Mapa: A passagem");
  assert.equal(inst.svg.getAttribute("aria-label"), "Mapa: A passagem, Garganta Branca");
  assert.equal(aberto(), 1);
  assert.equal(passo(), 1);
  mapa.fechar();
  await tarefa();
  assert.equal(mapa.atualizarTelaCheia(novo), null);
});
