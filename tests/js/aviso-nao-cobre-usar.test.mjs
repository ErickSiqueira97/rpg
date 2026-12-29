// Ajuste de tela: o aviso rápido (toast) não pode cobrir o botão "Usar" do inventário.
// Se o aviso cair por cima de um botão de ação do item, ele vai para o lado oposto da tela.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);

function caixa(left, top, width, height) {
  return { left, top, width, height, right: left + width, bottom: top + height };
}

function montar(retanguloUsar) {
  const document = criarDocumento();
  document.addEventListener = () => {};
  // document.querySelectorAll procura a partir do body (DOM mínimo).
  document.querySelectorAll = (sel) => document.body.querySelectorAll(sel);
  globalThis.document = document;
  globalThis.window = { document };
  const retangulos = new Map();
  Elemento.prototype.getBoundingClientRect = function () { return retangulos.get(this) || caixa(0, 0, 0, 0); };
  Elemento.prototype.getClientRects = function () { return retangulos.has(this) ? [retangulos.get(this)] : []; };
  const acoes = document.createElement("div");
  acoes.className = "inv-det-acoes";
  const usar = document.createElement("button");
  usar.textContent = "Usar";
  acoes.append(usar);
  document.body.append(acoes);
  retangulos.set(usar, retanguloUsar);
  const arquivo = require.resolve("../../static/aviso.js");
  delete require.cache[arquivo];
  require(arquivo);
  const aviso = globalThis.window.rpgAviso;
  // O aviso, no lugar padrão do celular: faixa de baixo, no centro.
  aviso.mostrar("Poção usada.");
  const toast = document.getElementById("aviso-rapido");
  return { aviso, toast, retangulos };
}

test("aviso por cima do Usar vai para o lado oposto", () => {
  const { aviso, toast, retangulos } = montar(caixa(150, 700, 90, 44));
  retangulos.set(toast, caixa(40, 690, 310, 56));
  aviso.evitarBotoes();
  assert.equal(toast.dataset.lado, "oposto");
  aviso.esconder();
});

test("aviso longe do Usar fica no lugar de sempre", () => {
  const { aviso, toast, retangulos } = montar(caixa(150, 300, 90, 44));
  retangulos.set(toast, caixa(40, 690, 310, 56));
  aviso.evitarBotoes();
  assert.equal(toast.dataset.lado, undefined);
  aviso.esconder();
});

test("ao sair pelo teclado o aviso volta a expirar", () => {
  const { aviso, toast } = montar(caixa(150, 300, 90, 44));
  const original = globalThis.setTimeout;
  let expirar;
  try {
    toast.ouvintes.focusin[0]();
    globalThis.setTimeout = (fn) => { expirar = fn; };
    for (const fn of toast.ouvintes.focusout || []) fn({ relatedTarget: null });
    assert.equal(typeof expirar, "function");
    expirar();
    assert.equal(toast.hidden, true);
  } finally {
    globalThis.setTimeout = original;
    aviso.esconder();
  }
});
