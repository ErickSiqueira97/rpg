// Ditado da ação (cartão 211): o microfone no lugar do "?". O texto falado cai no campo para conferir e nunca sai
// sozinho; com texto no campo, acrescenta no fim; sem a API, nem botão; microfone negado vira aviso curto.
import { test } from "node:test";
import assert from "node:assert/strict";
import { montar, juntar, reconhecedorDoNavegador, AVISOS, OUVINDO } from "../../static/ditado.js";

class Evento { constructor(tipo) { this.type = tipo; } }

function no(doc, tag) {
  return {
    ownerDocument: doc, tagName: tag, atributos: {}, ouvintes: {}, irmaoAntes: null,
    setAttribute(n, v) { this.atributos[n] = String(v); },
    getAttribute(n) { return this.atributos[n] ?? null; },
    addEventListener(t, fn) { (this.ouvintes[t] ||= []).push(fn); },
    dispatchEvent(e) { (this.ouvintes[e.type] || []).forEach((fn) => fn(e)); return true; },
    click() { this.dispatchEvent(new Evento("click")); },
    before(outro) { this.irmaoAntes = outro; },
  };
}

// Dublê do SpeechRecognition: guarda a última instância para o teste falar por ela.
function dubleReconhecimento() {
  const registro = { ultima: null, criadas: 0 };
  class Reconhecimento {
    constructor() { registro.ultima = this; registro.criadas += 1; this.ativo = false; }
    start() { this.ativo = true; }
    stop() { this.ativo = false; this.onend && this.onend(); }
    abort() { this.ativo = false; this.onerror && this.onerror({ error: "aborted" }); this.onend && this.onend(); }
    falar(...partes) { this.onresult && this.onresult({ results: partes.map((t) => [{ transcript: t }]) }); }
  }
  return { Reconhecimento, registro };
}

function montarTela(valor = "") {
  const doc = { createElement: (tag) => no(doc, tag), defaultView: { Event: Evento } };
  const form = no(doc, "form");
  const campo = Object.assign(no(doc, "textarea"), { value: valor, maxLength: 1500, placeholder: "O que você faz?", form });
  const agir = no(doc, "button");
  const avisos = [];
  const envios = [];
  form.addEventListener("submit", () => envios.push(campo.value));
  const { Reconhecimento, registro } = dubleReconhecimento();
  const ditado = montar((texto, tipo) => avisos.push([texto, tipo || ""]), { campo, antesDe: agir, Reconhecimento });
  return { campo, agir, form, avisos, envios, registro, ditado };
}

test("sem a Web Speech API o botão não existe", () => {
  assert.equal(reconhecedorDoNavegador({}), null);
  const doc = { createElement: () => assert.fail("não cria botão") };
  const campo = { ownerDocument: doc };
  const agir = { before: () => assert.fail("não insere nada") };
  assert.equal(montar(() => {}, { campo, antesDe: agir, Reconhecimento: null }), null);
});

test("usa a API do navegador, com ou sem o prefixo webkit", () => {
  const A = class {};
  const B = class {};
  assert.equal(reconhecedorDoNavegador({ webkitSpeechRecognition: A }), A);
  assert.equal(reconhecedorDoNavegador({ SpeechRecognition: B, webkitSpeechRecognition: A }), B);
});

test("o microfone entra antes do Agir, com nome acessível e ícone em traço (sem emoji)", () => {
  const { agir, ditado } = montarTela();
  assert.equal(agir.irmaoAntes, ditado.botao);
  assert.equal(ditado.botao.type, "button");
  assert.equal(ditado.botao.className, "acao-ditar");
  assert.equal(ditado.botao.getAttribute("aria-label"), "Ditar a ação");
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "false");
  assert.match(ditado.botao.innerHTML, /^<svg [^>]*aria-hidden="true"/);
  assert.doesNotMatch(ditado.botao.innerHTML, /\p{Extended_Pictographic}/u);
});

test("ditar põe o texto no campo em pt-BR e não envia; o Agir continua sendo o envio", () => {
  const { campo, ditado, registro, envios } = montarTela();
  let inputs = 0;
  campo.addEventListener("input", () => { inputs += 1; });
  ditado.botao.click();
  const rec = registro.ultima;
  assert.equal(rec.lang, "pt-BR");
  assert.equal(rec.ativo, true);
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "true");
  assert.equal(campo.placeholder, OUVINDO);
  rec.falar("pergunto à maíra");
  rec.falar("pergunto à maíra", " sobre a caixa");
  assert.equal(campo.value, "Pergunto à maíra sobre a caixa");
  assert.ok(inputs >= 2, "o rascunho da missão acompanha pelo evento input");
  rec.stop();
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "false");
  assert.equal(campo.placeholder, "O que você faz?");
  assert.deepEqual(envios, [], "nada foi enviado");
});

test("com texto já no campo, o ditado acrescenta no fim sem apagar", () => {
  const { campo, ditado, registro } = montarTela("Saco a espada");
  ditado.botao.click();
  registro.ultima.falar("e avanço devagar");
  assert.equal(campo.value, "Saco a espada e avanço devagar");
  registro.ultima.stop();
  ditado.botao.click();
  registro.ultima.falar("grito por ajuda");
  assert.equal(campo.value, "Saco a espada e avanço devagar grito por ajuda");
});

test("juntar: espaço entre as partes, maiúscula em começo de frase e o limite do campo", () => {
  assert.equal(juntar("", "abro a porta", 1500), "Abro a porta");
  assert.equal(juntar("Abro a porta.", "entro", 1500), "Abro a porta. Entro");
  assert.equal(juntar("Abro a porta ", "e entro", 1500), "Abro a porta e entro");
  assert.equal(juntar("Abro", "", 1500), "Abro");
  assert.equal(juntar("abcd", "efgh", 6), "abcd e");
});

test("tocar de novo para de ouvir", () => {
  const { ditado, registro } = montarTela();
  ditado.botao.click();
  assert.equal(ditado.ouvindo(), true);
  ditado.botao.click();
  assert.equal(registro.ultima.ativo, false);
  assert.equal(ditado.ouvindo(), false);
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "false");
});

test("Agir com o microfone aberto descarta o resto da fala, sem aviso", () => {
  const { campo, form, ditado, registro, avisos } = montarTela();
  ditado.botao.click();
  const rec = registro.ultima;
  rec.falar("corro");
  form.dispatchEvent(new Evento("submit"));
  assert.equal(rec.ativo, false);
  campo.value = "";
  rec.falar("corro para a porta");
  assert.equal(campo.value, "", "fala atrasada não reescreve o campo depois do envio");
  assert.deepEqual(avisos.filter(([t]) => t), []);
});

test("microfone negado: aviso curto de jogador e o campo segue para digitar", () => {
  const { campo, ditado, registro, avisos } = montarTela("Abro");
  ditado.botao.click();
  registro.ultima.onerror({ error: "not-allowed" });
  registro.ultima.onend();
  assert.deepEqual(avisos.at(-1), [AVISOS["not-allowed"], "erro"]);
  assert.ok(AVISOS["not-allowed"].length <= 90);
  assert.doesNotMatch(AVISOS["not-allowed"], /permission|error|API|motor/i);
  assert.equal(campo.value, "Abro");
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "false");
  assert.equal(campo.placeholder, "O que você faz?");
});

test("falha ao começar (start lança) vira aviso, sem travar", () => {
  const doc = { createElement: (tag) => no(doc, tag), defaultView: { Event: Evento } };
  const campo = Object.assign(no(doc, "textarea"), { value: "", maxLength: 1500, placeholder: "O que você faz?" });
  const avisos = [];
  class Quebrado { start() { throw new Error("InvalidStateError"); } }
  const ditado = montar((t, tipo) => avisos.push([t, tipo]), { campo, antesDe: no(doc, "button"), Reconhecimento: Quebrado });
  ditado.botao.click();
  assert.equal(avisos.length, 1);
  assert.equal(avisos[0][1], "erro");
  assert.equal(ditado.ouvindo(), false);
  assert.equal(ditado.botao.getAttribute("aria-pressed"), "false");
});
