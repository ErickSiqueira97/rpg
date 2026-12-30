// UX-1: o rascunho do campo de ação é da missão. Sobrevive a sair pelo Início e voltar (e a
// recarregar, porque mora no armazenamento do aparelho), some só depois que o servidor confirma o
// turno e nunca aparece em outra missão.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { criarEnvioDeAcao } = require("../../static/acao.js");

class Elemento {
  constructor(doc, tag) {
    this.ownerDocument = doc; this.tagName = tag; this.children = []; this.ouvintes = {}; this.dataset = {};
    this.atributos = {}; this.hidden = false; this.disabled = false; this.value = ""; this.textContent = "";
  }
  addEventListener(tipo, fn) { (this.ouvintes[tipo] ||= []).push(fn); }
  dispatch(tipo, extra = {}) {
    const evento = { type: tipo, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, ...extra };
    (this.ouvintes[tipo] || []).forEach((fn) => fn(evento));
    return evento;
  }
  append(...nos) { this.children.push(...nos); }
  replaceChildren(...nos) { this.children = nos; }
  setAttribute(n, v) { this.atributos[n] = String(v); }
  removeAttribute(n) { delete this.atributos[n]; }
  focus() {}
}

class Armazenamento {
  constructor() { this.dados = new Map(); }
  getItem(k) { return this.dados.has(k) ? this.dados.get(k) : null; }
  setItem(k, v) { this.dados.set(k, String(v)); }
  removeItem(k) { this.dados.delete(k); }
}

function montar({ enviarTurno, armazenamento = new Armazenamento(), missao = { id: "saga-1" } } = {}) {
  const doc = { createElement: (tag) => new Elemento(doc, tag) };
  const campo = new Elemento(doc, "textarea");
  const form = new Elemento(doc, "form");
  const envio = criarEnvioDeAcao({
    form, campo, botao: new Elemento(doc, "button"), aviso: new Elemento(doc, "p"),
    enviarTurno: enviarTurno || (async () => ({ ok: true })),
    chaveRascunho: () => (missao.id ? "rascunhoAcao:" + missao.id : ""),
    armazenamento,
  });
  const digitar = (texto) => { campo.value = texto; campo.dispatch("input"); };
  return { envio, campo, form, armazenamento, missao, digitar };
}

const tick = () => new Promise((r) => setImmediate(r));

test("o que foi digitado fica salvo e volta ao reabrir a mesma missão", () => {
  const t = montar();
  t.digitar("Examino a caixa lacrada");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), "Examino a caixa lacrada");
  // Sair pelo Início e voltar (ou recarregar): o campo é refeito a partir do armazenamento.
  t.campo.value = "";
  assert.equal(t.envio.restaurarRascunho(), "Examino a caixa lacrada");
  assert.equal(t.campo.value, "Examino a caixa lacrada");
});

test("depois do turno confirmado o rascunho some; em falha ele fica", async () => {
  let ok = false;
  const t = montar({ enviarTurno: async () => ({ ok, mensagem: "Sem conexão." }) });
  t.digitar("Pergunto à Maíra sobre o farol");
  t.form.dispatch("submit");
  await tick();
  assert.equal(t.campo.value, "Pergunto à Maíra sobre o farol", "falhou: o texto continua no campo");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), "Pergunto à Maíra sobre o farol", "falhou: o rascunho continua salvo");
  ok = true;
  t.form.dispatch("submit");
  // Cartão 327: o campo limpa no envio, mas o rascunho guardado espera o turno confirmar (recarregar no meio não perde).
  assert.equal(t.campo.value, "");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), "Pergunto à Maíra sobre o farol");
  await tick();
  assert.equal(t.campo.value, "");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), null);
});

test("cada missão tem o seu rascunho: abrir outra missão não traz o texto da primeira", () => {
  const t = montar();
  t.digitar("Texto da missão 1");
  t.missao.id = "saga-2";
  assert.equal(t.envio.restaurarRascunho(), "");
  t.digitar("Texto da missão 2");
  t.missao.id = "saga-1";
  assert.equal(t.envio.restaurarRascunho(), "Texto da missão 1");
});

test("sem rascunho, a ação com dados já rolados (retomar) volta ao campo; com rascunho, vale o rascunho", () => {
  const t = montar();
  assert.equal(t.envio.restaurarRascunho("Salto sobre o vão escuro."), "Salto sobre o vão escuro.");
  t.digitar("Outra coisa");
  assert.equal(t.envio.restaurarRascunho("Salto sobre o vão escuro."), "Outra coisa");
});

test("apagar o campo apaga o rascunho; sugestão preenchida pelo código também é salva", () => {
  const t = montar();
  t.digitar("abc");
  t.digitar("   ");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), null);
  t.envio.preencher("Falo com Maíra: ");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), "Falo com Maíra: ");
});
