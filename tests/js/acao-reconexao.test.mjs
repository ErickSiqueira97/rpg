// Cartão 224: a queda de conexão no meio da missão não perde nem duplica a ação. O servidor é o juiz (aplica um turno
// por idTurno, app/narrator.py: ultimoIdTurno); o cliente guarda o envio pendente (texto + id) junto do rascunho, no
// aparelho, e na volta da rede concilia pela leitura da saga em vez de reenviar às cegas.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { criarEnvioDeAcao, ehQuedaDeRede, QUEDA } = require("../../static/acao.js");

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
  get length() { return this.dados.size; }
  key(i) { return [...this.dados.keys()][i] ?? null; }
  getItem(k) { return this.dados.has(k) ? this.dados.get(k) : null; }
  setItem(k, v) { this.dados.set(k, String(v)); }
  removeItem(k) { this.dados.delete(k); }
}

const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const textoDoAviso = (aviso) => aviso.children.map((n) => n.textContent).join(" ");
const botaoDoAviso = (aviso) => aviso.children.find((n) => n.tagName === "button");

// O juiz: um turno por id, como o narrador (o mesmo id de novo devolve o turno gravado, sem rolar nem cobrar).
// rede: "ok" | "lenta" | "cai_antes" (o pedido nunca chega) | "cai_depois" (aplica e a resposta se perde).
function servidor() {
  const s = { turnos: [], ultimoIdTurno: "", rede: "ok", pedidos: [] };
  s.enviarTurno = async (payload) => {
    s.pedidos.push(payload);
    const rede = s.rede;
    if (rede === "lenta") await espera(30);
    if (rede === "cai_antes") throw new TypeError("Failed to fetch");
    const repetido = Boolean(payload.idTurno) && payload.idTurno === s.ultimoIdTurno;
    if (!repetido) {
      s.turnos.push(payload.texto);
      if (payload.idTurno) s.ultimoIdTurno = payload.idTurno;
    }
    if (rede === "cai_depois") throw new TypeError("Failed to fetch");
    return { ok: true, repetido };
  };
  return s;
}

let seq = 0;
function montar({ juiz = servidor(), armazenamento = new Armazenamento(), missao = { id: "saga-1" }, aoCair } = {}) {
  const doc = { createElement: (tag) => new Elemento(doc, tag) };
  const campo = new Elemento(doc, "textarea");
  const form = new Elemento(doc, "form");
  const aviso = new Elemento(doc, "p");
  const quedas = [];
  // Como o app.js: a queda de rede vira { ok: false, queda: true } (o enviarTurno troca a mensagem do navegador).
  const enviarTurno = async (payload) => {
    try { return await juiz.enviarTurno(payload); }
    catch (erro) { if (ehQuedaDeRede(erro)) return { ok: false, queda: true }; throw erro; }
  };
  const envio = criarEnvioDeAcao({
    form, campo, botao: new Elemento(doc, "button"), aviso, enviarTurno,
    chaveRascunho: () => (missao.id ? "rascunhoAcao:" + missao.id : ""),
    armazenamento,
    novoId: () => "id-" + (++seq),
    aoCair: aoCair || ((resultado) => quedas.push(resultado)),
  });
  const digitar = (texto) => { campo.value = texto; campo.dispatch("input"); };
  return { envio, campo, form, aviso, armazenamento, missao, digitar, juiz, quedas };
}

test("a mensagem crua do navegador não chega ao jogador: a queda vira texto do jogo", async () => {
  for (const crua of ["Failed to fetch", "Load failed", "NetworkError when attempting to fetch resource.", "network error"]) {
    assert.ok(ehQuedaDeRede(new TypeError(crua)), crua);
  }
  assert.ok(!ehQuedaDeRede(new TypeError("x is undefined")), "defeito de código não se disfarça de queda");
  assert.ok(ehQuedaDeRede(new TypeError("x is undefined"), false), "sem rede (navigator.onLine falso) é queda");
  const timeout = new Error("signal timed out"); timeout.name = "TimeoutError";
  assert.ok(ehQuedaDeRede(timeout));
  assert.ok(!ehQuedaDeRede(Object.assign(new Error("Saga não encontrada."), { status: 404 })));

  const t = montar();
  t.juiz.rede = "cai_antes";
  t.digitar("Escalo a muralha do forte");
  assert.equal(await t.envio.enviarDoCampo(), false);
  assert.equal(textoDoAviso(t.aviso), QUEDA);
  assert.ok(!/fetch|failed|network/i.test(textoDoAviso(t.aviso)));
  assert.equal(t.campo.value, "Escalo a muralha do forte", "o texto digitado fica no campo");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), "Escalo a muralha do forte");
  assert.equal(t.quedas.length, 1, "a queda pede a conciliação (uma vez)");
});

test("digitar → cair depois do servidor aplicar → recarregar a aba → o mesmo id: 0 duplicadas", async () => {
  const juiz = servidor();
  const armazenamento = new Armazenamento();
  const a = montar({ juiz, armazenamento });
  a.digitar("Ataco o capataz com a espada");
  juiz.rede = "cai_depois";
  assert.equal(await a.envio.enviarDoCampo(), false);
  assert.deepEqual(juiz.turnos, ["Ataco o capataz com a espada"], "o servidor aplicou uma vez");
  const id = juiz.pedidos[0].idTurno;
  assert.ok(id, "o envio do campo leva idTurno");

  // A aba morre (celular sem rede) e volta: memória nova, mesmo aparelho.
  juiz.rede = "ok";
  const b = montar({ juiz, armazenamento });
  assert.equal(b.envio.restaurarRascunho(), "Ataco o capataz com a espada", "o texto volta");
  assert.equal(b.envio.pendente().id, id, "o envio pendente sobrevive à recarga");
  // Mesmo sem conciliar, reenviar a frase usa o MESMO id: o juiz devolve o turno gravado.
  assert.equal(await b.envio.enviarDoCampo(), true);
  assert.equal(juiz.pedidos[1].idTurno, id);
  assert.deepEqual(juiz.turnos, ["Ataco o capataz com a espada"], "nenhum turno a mais");
  assert.equal(b.campo.value, "");
  assert.equal(b.envio.pendente(), null);
  assert.equal(armazenamento.getItem("rascunhoAcao:saga-1"), null);
});

test("conciliar na volta: chegou → campo e rascunho limpos; não chegou → texto fica com Enviar de novo", async () => {
  const juiz = servidor();
  const t = montar({ juiz });
  t.digitar("Abro o baú de ferro");
  juiz.rede = "cai_depois";
  await t.envio.enviarDoCampo();
  assert.equal(t.envio.conciliar(juiz.ultimoIdTurno), "chegou");
  assert.equal(t.campo.value, "");
  assert.equal(t.armazenamento.getItem("rascunhoAcao:saga-1"), null);
  assert.equal(t.envio.pendente(), null);
  assert.equal(t.envio.conciliar(juiz.ultimoIdTurno), "nada", "conciliar de novo não mexe em nada");

  t.digitar("Fecho o baú e escuto");
  juiz.rede = "cai_antes";
  await t.envio.enviarDoCampo();
  assert.equal(t.envio.conciliar(juiz.ultimoIdTurno), "nao_chegou");
  assert.equal(t.campo.value, "Fecho o baú e escuto");
  t.envio.naoChegou();
  const reenviar = botaoDoAviso(t.aviso);
  assert.equal(reenviar.textContent, "Enviar de novo");
  juiz.rede = "lenta";
  reenviar.dispatch("click");
  await espera(60);
  assert.deepEqual(juiz.turnos, ["Abro o baú de ferro", "Fecho o baú e escuto"], "cada ação uma vez só");
  assert.equal(juiz.pedidos.at(-1).idTurno, juiz.pedidos.at(-2).idTurno, "o reenvio usa o id do envio que caiu");
  assert.equal(t.campo.value, "");
});

test("rede lenta com cortes seguidos: o jogador insiste e cada ação vale uma vez", async () => {
  const juiz = servidor();
  const t = montar({ juiz });
  const acoes = ["Corro até a ponte", "Corto a corda", "Salto para a margem"];
  const quedas = ["cai_antes", "cai_depois", "lenta", "cai_depois", "cai_antes", "lenta", "cai_depois"];
  let i = 0;
  for (const acao of acoes) {
    t.digitar(acao);
    for (;;) {
      juiz.rede = quedas[i++ % quedas.length];
      if (await t.envio.enviarDoCampo()) break;
      // Entre um corte e outro, a volta da rede às vezes concilia antes do clique (e às vezes não).
      if (i % 2 && t.envio.conciliar(juiz.ultimoIdTurno) === "chegou") break;
    }
  }
  assert.deepEqual(juiz.turnos, acoes, "0 perdidas, 0 duplicadas, na ordem");
  assert.equal(t.campo.value, "");
});

test("enquanto a ação está no ar, outro Enter não sai (nem com a rede lenta)", async () => {
  const juiz = servidor();
  juiz.rede = "lenta";
  const t = montar({ juiz });
  t.digitar("Bato à porta da torre");
  const primeiro = t.envio.enviarDoCampo();
  t.campo.dispatch("keydown", { key: "Enter" });
  t.form.dispatch("submit");
  assert.equal(await primeiro, true);
  assert.equal(juiz.pedidos.length, 1);
});

test("o servidor ainda narra a ação que caiu (ocupado): não vira erro, vira conciliação", async () => {
  const t = montar({ juiz: { enviarTurno: async () => ({ ok: false, codigo: "ocupado", emAndamento: true, mensagem: "Você já tem um turno em andamento." }) } });
  t.digitar("Grito pelo vigia");
  assert.equal(await t.envio.enviarDoCampo(), false);
  assert.equal(t.quedas.length, 1);
  assert.equal(t.quedas[0].codigo, "ocupado");
  assert.equal(t.campo.value, "Grito pelo vigia");
  assert.ok(!botaoDoAviso(t.aviso), "nada de Tentar de novo enquanto o juiz ainda narra");
});

test("a abertura não leva id; sugestão e chip levam (o juiz precisa reconhecer o reenvio)", async () => {
  const juiz = servidor();
  const t = montar({ juiz });
  await t.envio.enviar({ abertura: true });
  assert.equal(juiz.pedidos[0].idTurno, undefined);
  await t.envio.enviar({ texto: "Ataco o lobo" });
  assert.ok(juiz.pedidos[1].idTurno);
});

test("o envio pendente é da missão: outra missão não herda id nem texto, e sair da conta apaga tudo", async () => {
  const juiz = servidor();
  const t = montar({ juiz });
  t.digitar("Ação da missão 1");
  juiz.rede = "cai_antes";
  await t.envio.enviarDoCampo();
  const id1 = juiz.pedidos[0].idTurno;
  t.missao.id = "saga-2";
  assert.equal(t.envio.pendente(), null);
  assert.equal(t.envio.restaurarRascunho(), "");
  assert.equal(t.envio.conciliar(id1), "nada", "o id da missão 1 não concilia a missão 2");
  t.digitar("Ação da missão 1");
  juiz.rede = "ok";
  await t.envio.enviarDoCampo();
  assert.notEqual(juiz.pedidos[1].idTurno, id1, "mesma frase em outra missão é outro envio");
  t.missao.id = "saga-1";
  assert.equal(t.envio.pendente().id, id1);

  t.armazenamento.setItem("lobbyTela", "aventuras");
  t.envio.esquecerTudo();
  assert.deepEqual([...t.armazenamento.dados.keys()], ["lobbyTela"], "logout leva rascunhos e envios, e só eles");
});

test("texto editado depois da queda é outra ação: id novo, e a conciliação não apaga o texto novo", async () => {
  const juiz = servidor();
  const t = montar({ juiz });
  t.digitar("Empurro a carroça");
  juiz.rede = "cai_depois";
  await t.envio.enviarDoCampo();
  t.digitar("Empurro a carroça morro abaixo");
  assert.equal(t.envio.conciliar(juiz.ultimoIdTurno), "chegou");
  assert.equal(t.campo.value, "Empurro a carroça morro abaixo", "o que foi escrito depois fica");
  juiz.rede = "ok";
  await t.envio.enviarDoCampo();
  assert.deepEqual(juiz.turnos, ["Empurro a carroça", "Empurro a carroça morro abaixo"]);
});
