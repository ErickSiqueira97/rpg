// Cartão 224: a queda de conexão no meio da missão não leva a jogada escrita nem a sessão.
// - Rede caída na abertura não desloga: só o 401 do servidor desloga, e o jogo tenta abrir de novo sozinho.
// - A rede cai depois de o servidor gravar o turno e a página recarrega: o reenvio da mesma jogada usa o mesmo id
//   (o servidor devolve o turno gravado, o dano não vale duas vezes), e o rascunho já jogado sai do campo.
// - O erro de rede cru do navegador ("Failed to fetch") vira uma frase do jogo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";

const require = createRequire(import.meta.url);
const conexao = require("../../static/conexao.js");
const fonte = (nome) => readFileSync(new URL(`../../static/${nome}`, import.meta.url), "utf8");

class Armazenamento {
  constructor() { this.dados = new Map(); }
  getItem(k) { return this.dados.has(k) ? this.dados.get(k) : null; }
  setItem(k, v) { this.dados.set(k, String(v)); }
  removeItem(k) { this.dados.delete(k); }
}

const online = { onLine: true };
const offline = { onLine: false };

test("queda de rede: o TypeError do fetch e do stream conta, a recusa do servidor e o prazo não", () => {
  for (const msg of ["Failed to fetch", "Load failed", "network error", "NetworkError when attempting to fetch resource.",
    "The network connection was lost.", "Error in input stream", "fetch failed"]) {
    assert.equal(conexao.ehQuedaDeRede(new TypeError(msg), online), true, msg);
  }
  const doServidor = Object.assign(new Error("Falha na requisição."), { status: 503 });
  assert.equal(conexao.ehQuedaDeRede(doServidor, offline), false);
  assert.equal(conexao.ehQuedaDeRede(new DOMException("x", "AbortError"), offline), false);
  assert.equal(conexao.ehQuedaDeRede(new DOMException("x", "TimeoutError"), offline), false);
  // Erro de código com a rede de pé não vira "a conexão caiu".
  assert.equal(conexao.ehQuedaDeRede(new TypeError("Cannot read properties of undefined"), online), false);
  // Sem rede, qualquer falha sem resposta do servidor é queda.
  assert.equal(conexao.ehQuedaDeRede(new TypeError("Cannot read properties of undefined"), offline), true);
  assert.match(conexao.MENSAGEM_QUEDA, /continua no campo/);
});

test("sessão: só o 401 desloga; rede caída e servidor fora deixam a sessão", () => {
  assert.equal(conexao.sessaoVencida(Object.assign(new Error("Sessão inválida."), { status: 401 })), true);
  assert.equal(conexao.sessaoVencida(new TypeError("Failed to fetch")), false);
  assert.equal(conexao.sessaoVencida(Object.assign(new Error("x"), { status: 502 })), false);
  assert.equal(conexao.sessaoVencida(undefined), false);
});

test("id do envio sobrevive a recarregar a página: mesma jogada, mesmo id; confirmada, id novo", () => {
  const aparelho = new Armazenamento();
  let gerados = 0;
  const gerar = () => `id-${++gerados}`;
  const primeiro = conexao.idDoEnvio(aparelho, "saga-1", "Ataco o orc", gerar);
  // "Recarregou": a memória da página sumiu, o aparelho ficou.
  const depoisDeRecarregar = conexao.idDoEnvio(aparelho, "saga-1", "Ataco o orc", gerar);
  assert.equal(depoisDeRecarregar, primeiro);
  assert.equal(gerados, 1);
  assert.notEqual(conexao.idDoEnvio(aparelho, "saga-2", "Ataco o orc", gerar), primeiro, "outra saga, outro id");
  const outraFrase = conexao.idDoEnvio(aparelho, "saga-1", "Fujo pela porta", gerar);
  assert.notEqual(outraFrase, primeiro);
  conexao.confirmarEnvio(aparelho, "saga-1");
  assert.notEqual(conexao.idDoEnvio(aparelho, "saga-1", "Fujo pela porta", gerar), outraFrase);
});

test("id do envio: armazenamento bloqueado ou estragado não quebra o envio", () => {
  const bloqueado = { getItem() { throw new Error("bloqueado"); }, setItem() { throw new Error("cheio"); }, removeItem() {} };
  assert.equal(conexao.idDoEnvio(bloqueado, "s", "x", () => "novo"), "novo");
  const estragado = new Armazenamento();
  estragado.setItem("envioAcao:s", "{não é json");
  assert.equal(conexao.idDoEnvio(estragado, "s", "x", () => "novo"), "novo");
});

test("reabrir a missão: a jogada que o servidor gravou na queda sai do campo; a que não gravou fica", () => {
  const aparelho = new Armazenamento();
  const id = conexao.idDoEnvio(aparelho, "saga-1", "Ataco o orc", () => "id-a");
  aparelho.setItem("rascunhoAcao:saga-1", "Ataco  o orc ");
  // O servidor não chegou a gravar: o rascunho e o id ficam para o reenvio.
  assert.equal(conexao.reconciliar(aparelho, "saga-1", { ultimoIdTurno: "outro" }, "rascunhoAcao:saga-1"), false);
  assert.equal(aparelho.getItem("rascunhoAcao:saga-1"), "Ataco  o orc ");
  assert.equal(conexao.idDoEnvio(aparelho, "saga-1", "Ataco o orc", () => "id-b"), id);
  // Gravou (o "done" se perdeu): o turno está no registro, o campo não volta com ele.
  assert.equal(conexao.reconciliar(aparelho, "saga-1", { ultimoIdTurno: id }, "rascunhoAcao:saga-1"), true);
  assert.equal(aparelho.getItem("rascunhoAcao:saga-1"), null);
  assert.equal(aparelho.getItem("envioAcao:saga-1"), null);
});

test("reabrir: o jogador escreveu outra coisa depois da queda, o rascunho novo fica", () => {
  const aparelho = new Armazenamento();
  const id = conexao.idDoEnvio(aparelho, "saga-1", "Ataco o orc", () => "id-a");
  aparelho.setItem("rascunhoAcao:saga-1", "Procuro uma saída");
  assert.equal(conexao.reconciliar(aparelho, "saga-1", { ultimoIdTurno: id }, "rascunhoAcao:saga-1"), true);
  assert.equal(aparelho.getItem("rascunhoAcao:saga-1"), "Procuro uma saída");
});

function janelaFalsa() {
  const ouvintes = {};
  const docOuvintes = {};
  const timers = new Map();
  let proximo = 1;
  const janela = {
    document: {
      visibilityState: "hidden",
      addEventListener: (t, fn) => { (docOuvintes[t] ||= new Set()).add(fn); },
      removeEventListener: (t, fn) => { docOuvintes[t]?.delete(fn); },
    },
    addEventListener: (t, fn) => { (ouvintes[t] ||= new Set()).add(fn); },
    removeEventListener: (t, fn) => { ouvintes[t]?.delete(fn); },
    setTimeout: (fn) => { const id = proximo++; timers.set(id, fn); return id; },
    clearTimeout: (id) => { timers.delete(id); },
  };
  return {
    janela,
    emitir: (t) => [...(ouvintes[t] || [])].forEach((fn) => fn()),
    visivel: () => { janela.document.visibilityState = "visible"; [...(docOuvintes.visibilitychange || [])].forEach((fn) => fn()); },
    correrTimers: () => { const fns = [...timers.values()]; timers.clear(); fns.forEach((fn) => fn()); },
    pendentes: () => (ouvintes.online?.size || 0) + (docOuvintes.visibilitychange?.size || 0) + timers.size,
  };
}

test("quandoVoltar: a rede voltar chama uma vez e limpa os ouvintes", () => {
  const f = janelaFalsa();
  let chamadas = 0;
  conexao.quandoVoltar(f.janela, () => { chamadas += 1; });
  f.emitir("online");
  f.emitir("online");
  f.correrTimers();
  assert.equal(chamadas, 1);
  assert.equal(f.pendentes(), 0);
});

test("quandoVoltar: aba visível ou o prazo também chamam; cancelar não chama", () => {
  const a = janelaFalsa();
  let n = 0;
  conexao.quandoVoltar(a.janela, () => { n += 1; });
  a.visivel();
  assert.equal(n, 1);
  const b = janelaFalsa();
  conexao.quandoVoltar(b.janela, () => { n += 1; }, { intervaloMs: 5000 });
  b.correrTimers();
  assert.equal(n, 2);
  const c = janelaFalsa();
  const cancelar = conexao.quandoVoltar(c.janela, () => { n += 1; });
  cancelar();
  c.emitir("online");
  assert.equal(n, 2);
  assert.equal(c.pendentes(), 0);
});

test("app.js: a abertura que falha só desloga com o 401 e tenta abrir de novo quando a conexão voltar", () => {
  const app = fonte("app.js");
  const abertura = app.slice(app.indexOf("function abrirComCarregamento()"));
  assert.match(abertura.slice(0, abertura.indexOf("\n}\n")), /abrindo\.catch\(falhouAbertura\)/);
  const falhou = app.slice(app.indexOf("function falhouAbertura(erro)"));
  const corpo = falhou.slice(0, falhou.indexOf("\n}\n"));
  const checa = corpo.indexOf("rpgConexao.sessaoVencida(erro)");
  const apaga = corpo.indexOf('localStorage.removeItem("sessao")');
  assert.ok(checa > 0 && apaga > checa, "a sessão só sai depois de conferir que venceu");
  assert.match(corpo, /rpgConexao\.quandoVoltar\(window,/);
  assert.match(corpo, /abrirJogo\(\)/);
});

test("app.js: o turno usa o id guardado no aparelho, confirma no done e traduz a queda", () => {
  const app = fonte("app.js");
  assert.match(app, /rpgConexao\.idDoEnvio\(localStorage, sagaId, texto, gerar\)/);
  assert.match(app, /if \(resultado\.ok && window\.rpgConexao\) rpgConexao\.confirmarEnvio\(localStorage, sagaDoTurno\);/);
  assert.match(app, /rpgConexao\.ehQuedaDeRede\(error\)/);
  const reabre = app.indexOf('rpgConexao.reconciliar(localStorage, saga.id, saga.mundo, "rascunhoAcao:" + saga.id)');
  assert.ok(reabre > 0 && reabre < app.indexOf("envioDeAcao.restaurarRascunho(saga.retomar"), "reconcilia antes de restaurar o rascunho");
});

test("index.html: conexao.js carrega antes do app.js, com versão", () => {
  const html = fonte("index.html");
  const modulo = html.indexOf('src="/static/conexao.js?v=');
  assert.ok(modulo > 0 && modulo < html.indexOf('src="/static/app.js?v='));
});
