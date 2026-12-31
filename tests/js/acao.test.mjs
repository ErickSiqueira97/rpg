// Envio da ação no jogo: "Agir" e Enter usam a mesma função, um envio por vez, o campo limpa no
// envio (cartão 327; volta em falha) e nada sai enquanto o d20 da mesa espera o lance.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const acao = require("../../static/acao.js");
const { criarEnvioDeAcao, DADO_PENDENTE } = acao;

// DOM mínimo: só o que o envio usa.
class Elemento {
  constructor(doc, tag) {
    this.ownerDocument = doc;
    this.tagName = tag;
    this.children = [];
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.hidden = false;
    this.disabled = false;
    this.value = "";
    this.textContent = "";
  }
  addEventListener(tipo, fn) { (this.ouvintes[tipo] ||= []).push(fn); }
  dispatch(tipo, extra = {}) {
    const evento = { type: tipo, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, ...extra };
    (this.ouvintes[tipo] || []).forEach((fn) => fn(evento));
    return evento;
  }
  append(...nos) { this.children.push(...nos); }
  replaceChildren(...nos) { this.children = nos; }
  setAttribute(nome, valor) { this.atributos[nome] = String(valor); }
  removeAttribute(nome) { delete this.atributos[nome]; }
  focus() {}
  setSelectionRange(inicio, fim) { this.selectionStart = inicio; this.selectionEnd = fim; }
  get texto() { return this.children.map((c) => c.textContent).filter(Boolean).join(" "); }
}

function montar(enviarTurno, mesaPendente, extra = {}) {
  const doc = { createElement: (tag) => new Elemento(doc, tag) };
  const form = new Elemento(doc, "form");
  const campo = new Elemento(doc, "textarea");
  campo.placeholder = "O que você faz?";
  const botao = new Elemento(doc, "button");
  const comecar = new Elemento(doc, "button");
  const aviso = new Elemento(doc, "p");
  aviso.hidden = true;
  const avisoDado = new Elemento(doc, "p");
  avisoDado.hidden = true;
  const envio = criarEnvioDeAcao({ form, campo, botao, aviso, avisoDado, outros: [comecar], enviarTurno, mesaPendente, ...extra });
  // Como no navegador: clicar num botão de envio desabilitado não submete o formulário.
  const clicarAgir = () => { if (!botao.disabled) form.dispatch("submit"); };
  const apertarEnter = () => campo.dispatch("keydown", { key: "Enter", shiftKey: false });
  return { envio, form, campo, botao, comecar, aviso, avisoDado, clicarAgir, apertarEnter };
}

const tick = () => new Promise((r) => setImmediate(r));

test("teste de dado concluído, depois ação por clique em Agir: a ação entra no log", async () => {
  const log = [];
  let mesa = false;
  let lancarD20;
  const enviarTurno = async (payload) => {
    log.push({ papel: "jogador", texto: payload.texto });
    if (payload.texto === "Escalo o muro do forte.") {
      // O motor pediu um teste: o painel do d20 espera o lance.
      mesa = true;
      await new Promise((r) => { lancarD20 = r; });
      mesa = false;
    }
    log.push({ papel: "narrador", texto: "Desfecho de: " + payload.texto });
    return { ok: true };
  };
  const t = montar(enviarTurno, () => mesa);

  t.campo.value = "Escalo o muro do forte.";
  t.apertarEnter();
  await tick();
  assert.equal(mesa, true);
  assert.equal(t.botao.disabled, true);

  // Com o d20 pendente o jogador escreve e tenta agir (Enter passa pelo botão desabilitado).
  t.campo.value = "Procuro o guarda do outro lado.";
  t.apertarEnter();
  await tick();
  assert.equal(t.aviso.hidden, false);
  assert.equal(t.aviso.texto, DADO_PENDENTE);
  assert.equal(log.filter((m) => m.papel === "jogador").length, 1, "nenhuma ação nova sai com o d20 pendente");

  // O jogador lança o d20; o turno do teste termina e não apaga o que ele já escreveu.
  lancarD20();
  await tick();
  assert.equal(t.botao.disabled, false);
  assert.equal(t.campo.value, "Procuro o guarda do outro lado.");
  assert.equal(t.aviso.hidden, true);

  // Agora a ação vai pelo clique em "Agir".
  t.clicarAgir();
  await tick();
  assert.deepEqual(log.slice(-2), [
    { papel: "jogador", texto: "Procuro o guarda do outro lado." },
    { papel: "narrador", texto: "Desfecho de: Procuro o guarda do outro lado." },
  ]);
  assert.equal(t.campo.value, "", "campo limpo depois do sucesso");
});

test("clique em Agir e Enter chamam a mesma função com o mesmo payload", async () => {
  const chamadas = [];
  const t = montar(async (payload) => { chamadas.push(payload); return { ok: true }; });
  t.campo.value = "  Abro a porta.  ";
  t.clicarAgir();
  await tick();
  t.campo.value = "Abro a porta.";
  t.apertarEnter();
  await tick();
  assert.deepEqual(chamadas, [{ texto: "Abro a porta." }, { texto: "Abro a porta." }]);
});

test("envio duplo é bloqueado; o aviso acima do campo não repete o status do narrador", async () => {
  let terminar;
  let chamadas = 0;
  const t = montar(() => { chamadas += 1; return new Promise((r) => { terminar = r; }); });
  t.campo.value = "Ataco o lobo.";
  t.clicarAgir();
  assert.equal(t.botao.disabled, true);
  assert.equal(t.comecar.disabled, true);
  assert.equal(t.botao.atributos["aria-busy"], "true");
  // QA de 22/12: o status do narrador tem um lugar só (a linha de espera do lance no registro, app.js .narrando).
  // O aviso acima do campo fica calado durante o envio — antes ele empilhava um segundo "pensando".
  assert.equal(t.aviso.hidden, true);
  assert.equal(t.aviso.texto, "");
  assert.equal(acao.PENSANDO, undefined, "não há mais frase de \"pensando\" no aviso do campo");
  t.clicarAgir();
  t.apertarEnter();
  t.form.dispatch("submit");
  await tick();
  assert.equal(chamadas, 1);
  assert.equal(t.aviso.hidden, true, "o clique repetido também não acende um segundo status");
  // Cartão 327 (D11): a jogada sai do campo na hora e o placeholder diz que ela entrou.
  assert.equal(t.campo.value, "", "o campo limpa no envio, sem esperar a narração");
  assert.equal(t.campo.placeholder, "Jogada enviada.");
  terminar({ ok: true });
  await tick();
  assert.equal(t.botao.disabled, false);
  assert.equal(t.campo.value, "");
  assert.equal(t.campo.placeholder, "O que você faz?", "o placeholder volta depois do turno");
});

test("cartão 327: falha devolve a jogada ao campo, mas não apaga o que o jogador escreveu durante o turno", async () => {
  let terminar;
  const t = montar(() => new Promise((r) => { terminar = r; }));
  t.campo.value = "Empurro a porta.";
  t.clicarAgir();
  assert.equal(t.campo.value, "");
  t.campo.value = "Chamo o guarda.";
  terminar({ ok: false, mensagem: "Sem conexão." });
  await tick();
  assert.equal(t.campo.value, "Chamo o guarda.");
});

test("cartão 327: molde de ideia sem completar (termina em dois-pontos) não vira jogada", async () => {
  const chamadas = [];
  const t = montar(async (payload) => { chamadas.push(payload); return { ok: true }; });
  t.campo.value = "Tento de outro jeito: ";
  t.clicarAgir();
  await tick();
  assert.deepEqual(chamadas, [], "nada vai ao servidor: nenhuma perícia rolada, nenhum turno gasto");
  assert.equal(t.aviso.dataset.tipo, "erro");
  assert.match(t.aviso.texto, /Complete a jogada/);
  assert.equal(t.campo.value, "Tento de outro jeito: ", "o molde fica no campo para completar");
  t.campo.value = "Tento de outro jeito: mostro o selo do capitão.";
  t.clicarAgir();
  await tick();
  assert.deepEqual(chamadas, [{ texto: "Tento de outro jeito: mostro o selo do capitão." }]);
});

test("falha mantém o texto e mostra erro com Tentar de novo, que reenvia", async () => {
  const respostas = [{ ok: false, mensagem: "O narrador não respondeu." }, { ok: true }];
  const chamadas = [];
  const t = montar(async (payload) => { chamadas.push(payload); return respostas.shift(); });
  t.campo.value = "Pulo o abismo.";
  t.clicarAgir();
  await tick();
  assert.equal(t.campo.value, "Pulo o abismo.");
  assert.equal(t.aviso.hidden, false);
  assert.equal(t.aviso.dataset.tipo, "erro");
  const tentar = t.aviso.children.find((c) => c.tagName === "button");
  assert.ok(tentar, "tem botão Tentar de novo");
  assert.equal(tentar.textContent, "Tentar de novo");
  tentar.dispatch("click");
  await tick();
  assert.deepEqual(chamadas, [{ texto: "Pulo o abismo." }, { texto: "Pulo o abismo." }]);
  assert.equal(t.campo.value, "");
  assert.equal(t.aviso.hidden, true);
});

test("erro de rede (exceção) também mantém o texto e libera o botão", async () => {
  const t = montar(async () => { throw new Error("Falha de rede."); });
  t.campo.value = "Grito por ajuda.";
  t.apertarEnter();
  await tick();
  assert.equal(t.campo.value, "Grito por ajuda.");
  assert.equal(t.botao.disabled, false);
  assert.match(t.aviso.texto, /Falha de rede\./);
});

test("campo vazio não envia", async () => {
  let chamadas = 0;
  const t = montar(async () => { chamadas += 1; return { ok: true }; });
  t.campo.value = "   ";
  t.clicarAgir();
  await tick();
  assert.equal(chamadas, 0);
  assert.equal(t.aviso.dataset.tipo, "erro");
});

test("com o d20 pendente, o aviso acima do campo diz \"Role o dado para continuar\"", async () => {
  let terminar;
  const t = montar(() => new Promise((r) => { terminar = r; }));
  t.campo.value = "Salto sobre a fenda.";
  t.clicarAgir();
  assert.equal(t.aviso.hidden, true);
  t.envio.dadoPendente(true);
  assert.equal(t.avisoDado.hidden, false);
  assert.equal(t.avisoDado.textContent, "Role o dado para continuar.");
  assert.equal(DADO_PENDENTE, "Role o dado para continuar.");
  assert.equal(t.aviso.hidden, true, "não mostra dois avisos ao mesmo tempo");
  assert.equal(t.botao.disabled, true);
  t.envio.dadoPendente(false);
  assert.equal(t.avisoDado.hidden, true);
  assert.equal(t.aviso.hidden, true, "depois do lance, o aviso do campo segue calado (o status está no registro)");
  terminar({ ok: true });
  await tick();
  assert.equal(t.aviso.hidden, true);
});

test("envio direto (sugestão) trava via aoTravar, preserva o rascunho e reenvia a mesma ação se falhar", async () => {
  const travas = [];
  const chamadas = [];
  let terminar;
  let falhar = true;
  const t = montar(
    (payload) => {
      chamadas.push(payload);
      if (falhar) return new Promise((r) => { terminar = r; });
      return Promise.resolve({ ok: true });
    },
    () => false,
    { aoTravar: (sim) => travas.push(sim) },
  );
  t.campo.value = "meu rascunho";
  t.envio.enviar({ texto: "Observo o lugar com atenção." });
  // Segundo toque rápido enquanto a ação está em curso é bloqueado.
  t.envio.enviar({ texto: "Avanço com cuidado." });
  assert.deepEqual(travas, [true]);
  assert.equal(chamadas.length, 1);
  assert.equal(t.campo.value, "meu rascunho");
  terminar({ ok: false, mensagem: "Sem conexão." });
  await tick();
  assert.deepEqual(travas, [true, false]);
  assert.equal(t.campo.value, "meu rascunho", "falha no envio direto não mexe no campo");
  const tentar = t.aviso.children.find((c) => c.tagName === "button");
  assert.ok(tentar);
  falhar = false;
  tentar.dispatch("click");
  await tick();
  assert.deepEqual(chamadas, [
    { texto: "Observo o lugar com atenção." },
    { texto: "Observo o lugar com atenção." },
  ], "Tentar de novo reenvia a sugestão, não o texto do campo");
  assert.equal(t.campo.value, "meu rascunho", "sucesso do envio direto não apaga rascunho diferente");
});

const { barraDeTecnicas } = await import("../../static/tela-jogo.js");
function combate(pe = 3, alvo = "o lobo") {
  const enviados = [];
  const t = montar(async ({ texto }) => { enviados.push(texto); return { ok: true }; });
  const barra = new Elemento(t.campo.ownerDocument, "div");
  const anterior = globalThis.document;
  globalThis.document = t.campo.ownerDocument;
  try {
    const nos = [
      { nome: "Rajada", utilizavel: true, custoPe: 2, icone: "rajada.webp" },
      { nome: "Passiva", utilizavel: true, modo: "passiva" },
      { nome: "Reação", utilizavel: true, modo: "reacao" },
      { nome: "Travada", utilizavel: false },
      { nome: "Cura", modo: "cura", utilizavel: true, custoPe: 0 },
    ];
    barraDeTecnicas(barra, { dados: { nos }, arteDaCarta: (no) => Object.assign(document.createElement(no.icone ? "img" : "svg"), { src: no.icone }) },
      { pe, alvo, campo: t.campo, envio: t.envio });
    t.form.querySelector = () => barra.children.find((b) => b.atributos["aria-pressed"] === "true");
  } finally {
    globalThis.document = anterior;
  }
  return { ...t, enviados, botoes: barra.children };
}

test("348: selecionar marca sem disparar e preserva a ordem das ativas da Árvore", () => {
  const { botoes, campo, enviados } = combate();
  assert.equal(botoes.length, 2);
  assert.equal(botoes[0].children[0].src, "rajada.webp");
  botoes[0].dispatch("click");
  assert.equal(botoes[0].atributos["aria-pressed"], "true");
  assert.equal(campo.value, "Uso Rajada contra o lobo.");
  botoes[1].dispatch("click");
  assert.equal(botoes[0].atributos["aria-pressed"], "false");
  assert.equal(campo.value, "Uso Cura.");
  botoes[1].dispatch("click");
  assert.equal(campo.value, "");
  assert.deepEqual(enviados, []);
});

test("348: Agir envia a técnica selecionada uma única vez", async () => {
  const t = combate();
  t.botoes[0].dispatch("click");
  t.apertarEnter();
  assert.deepEqual(t.enviados, []);
  t.clicarAgir();
  await tick();
  assert.deepEqual(t.enviados, ["Uso Rajada contra o lobo."]);
});

for (const pe of [3, 0]) test("348: texto livre sem seleção com " + pe + " PE", async () => {
  const t = combate(pe);
  t.campo.value = "Corro até o portão.";
  if (!pe) {
    assert.equal(t.botoes[0].disabled, true);
    assert.equal(t.botoes[1].disabled, false);
    t.botoes[0].dispatch("click");
  }
  t.clicarAgir();
  await tick();
  assert.deepEqual(t.enviados, ["Corro até o portão."]);
});

test("348: fora de combate só há ícones e Agir usa a técnica sem inventar alvo", async () => {
  const t = combate(3, "");
  assert.equal(t.botoes[1].children[0].tagName, "svg");
  assert.equal(t.botoes[0].children.length, 1);
  assert.match(t.botoes[0].atributos["aria-label"], /Rajada · 2 PE/);
  t.botoes[0].dispatch("click");
  assert.deepEqual(t.enviados, []);
  t.clicarAgir();
  await tick();
  assert.deepEqual(t.enviados, ["Uso Rajada."]);
});

test("360: a seleção fica em uma linha, com o cursor após o ponto", () => {
  const { botoes, campo, enviados } = combate(3, "o\n  lobo");
  botoes[0].dispatch("click");
  assert.equal(campo.value, "Uso Rajada contra o lobo.");
  assert.equal(campo.selectionStart, campo.value.length);
  assert.equal(campo.selectionEnd, campo.value.length);
  botoes[0].dispatch("click");
  assert.equal(campo.selectionEnd, 0);
  assert.deepEqual(enviados, []);
});
