// Sugestão de ação (missão solo e mesa em grupo). Cartão 327 (D11): na missão solo, tocar numa ideia PREENCHE o
// campo (rascunho editável) e nunca envia sozinha. Na mesa em grupo ela ainda envia num toque (fora do cartão).
// As duas respeitam o estado de processamento e o estado desabilitado da mesa (narrando/limite).
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const ler = (rel) => fs.readFileSync(path.join(raiz, rel), "utf-8");

class ListaClasses {
  constructor() { this.set = new Set(); }
  add(...nomes) { nomes.forEach((n) => this.set.add(n)); }
  toggle(nome, forca) {
    if (forca === undefined) { if (this.set.has(nome)) this.set.delete(nome); else this.set.add(nome); return; }
    if (forca) this.set.add(nome); else this.set.delete(nome);
  }
  contains(nome) { return this.set.has(nome); }
}

class Elemento {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.classList = new ListaClasses();
    this.className = "";
    this.textContent = "";
    this.title = "";
    this.hidden = false;
    this.disabled = false;
    this.value = "";
  }
  append(...nos) { this.children.push(...nos); }
  replaceChildren(...nos) { this.children = nos; }
  setAttribute(k, v) { this.atributos[k] = String(v); }
  getAttribute(k) { return this.atributos[k]; }
  addEventListener(tipo, fn) { (this.ouvintes[tipo] ||= []).push(fn); }
  querySelector(sel) {
    if (sel === ".atalhos-lista") return this.children.find((c) => c.className === "atalhos-lista") || null;
    if (sel === ".golpes-lista") return this.children.find((c) => c.className === "golpes-lista") || null;
    if (sel === ".atalhos-viagens") return this.children.find((c) => c.className === "atalhos-viagens") || null;
    return null;
  }
  querySelectorAll(sel) {
    if (sel === ".atalho") {
      const achados = [];
      const andar = (no) => {
        if (!no || !no.children) return;
        for (const c of no.children) {
          if (String(c.className || "").split(/\s+/).includes("atalho")) achados.push(c);
          andar(c);
        }
      };
      andar(this);
      return achados;
    }
    return [];
  }
  async clicar() {
    if (this.disabled) return;
    for (const fn of this.ouvintes.click || []) await fn({ type: "click" });
  }
}

function extrairFuncao(codigo, inicio, fim = "\n}\n") {
  const i = codigo.indexOf(inicio);
  assert.ok(i >= 0, `não achei: ${inicio}`);
  const j = codigo.indexOf(fim, i);
  assert.ok(j >= 0, `não achei fim de: ${inicio}`);
  return codigo.slice(i, j + fim.length);
}

test("solo (cartão 327): ideia preenche o campo para editar e não envia", async () => {
  const app = ler("static/app.js");
  const trecho = extrairFuncao(app, "function atualizarAtalhos(mundo)");
  const caixa = new Elemento("div");
  const lista = new Elemento("div");
  lista.className = "atalhos-lista";
  caixa.append(lista);
  const caixaGolpes = new Elemento("div");
  const listaGolpes = new Elemento("div");
  listaGolpes.className = "golpes-lista";
  caixaGolpes.append(listaGolpes);
  const campo = new Elemento("textarea");
  campo.value = "rascunho livre";
  const enviados = [];
  const acoes = [];
  let ocupado = false;
  campo.focus = () => { campo.focado = true; };
  campo.setSelectionRange = (a, b) => { campo.cursor = [a, b]; };

  const doc = {
    createElement: (tag) => new Elemento(tag),
    querySelector: (sel) => (sel === "#atalhos" ? caixa : sel === "#golpes" ? caixaGolpes : sel === "#texto" ? campo : null),
  };

  const montar = new Function(
    "document", "window", "envioDeAcao", "missaoEncerrada", "inimigosEmCombate", "fichaAtual",
    "rpgPontos", "rpgConfirmar", "rpgDesfecho", "abrirFolha", "pedirRumo", "atualizarAvisoDesfecho",
    "atualizarViagens", "comArtigo",
    `${trecho}\nreturn atualizarAtalhos;`,
  );
  const atualizarAtalhos = montar(
    doc,
    {},
    {
      enviar: () => { throw new Error("ideia não envia sozinha"); },
      preencher: (texto) => { campo.value = texto; enviados.push({ texto }); },
      ocupado: () => ocupado,
    },
    () => false,
    () => [],
    null,
    { ideiaRumo: () => null },
    async () => true,
    null,
    (aba) => acoes.push({ aba }),
    () => acoes.push({ rumo: true }),
    () => {},
    () => 0,
    (i) => i.nome,
  );

  atualizarAtalhos({ npcs: [{ nome: "Guardião do Farol", presente: true }] });
  const botoes = caixa.querySelectorAll(".atalho");
  const falar = botoes.find((b) => b.atributos["aria-label"] === "Falar com Guardião do Farol");
  // Auditoria de UX (A13): a ideia genérica "Observar a cena" não aparece mais em toda cena.
  const observar = botoes.find((b) => b.atributos["aria-label"] === "Observar a cena");
  assert.ok(falar && !observar);

  await falar.clicar();
  assert.deepEqual(enviados, [{ texto: "Falo com Guardião do Farol." }]);
  assert.equal(campo.value, "Falo com Guardião do Farol.");
  assert.ok(campo.focado, "o foco vai ao campo, pronto para editar");
  assert.deepEqual(campo.cursor, [campo.value.length, campo.value.length], "cursor no fim do texto");

  // Com as ideias da cena do servidor (ideiasDaCena), são elas que viram chips; um toque preenche o texto.
  caixa.querySelector(".atalhos-lista").replaceChildren();
  atualizarAtalhos({ ideiasDaCena: [{ rotulo: "Examinar o poste riscado", nota: "o Mestre decide se há teste",
    texto: "Examino o poste riscado de perto." }] });
  const examinar = caixa.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Examinar o poste riscado");
  assert.ok(examinar);
  await examinar.clicar();
  assert.deepEqual(enviados.at(-1), { texto: "Examino o poste riscado de perto." });
  // Sem contexto: nenhuma ideia genérica.
  caixa.querySelector(".atalhos-lista").replaceChildren();
  atualizarAtalhos({ ideiasDaCena: [] });
  assert.equal(caixa.querySelectorAll(".atalho").length, 0);

  // "Tentar de outro jeito" (depois de falhar duas vezes): entra o molde no campo, com o espaço para escrever como.
  // Nada rola nem gasta o turno; o acao.js recusa enviar o molde sem completar (tests/js/acao.test.mjs).
  caixa.querySelector(".atalhos-lista").replaceChildren();
  atualizarAtalhos({ opcoesRepeticao: [{ id: "outro", rotulo: "Tentar de outro jeito", texto: "Tento de outro jeito: " }] });
  const outro = caixa.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Tentar de outro jeito");
  await outro.clicar();
  assert.equal(campo.value, "Tento de outro jeito: ");
  assert.equal(enviados.length, 3);

  // Quando o envio está ocupado, as sugestões novas nascem desabilitadas.
  ocupado = true;
  atualizarAtalhos({ npcs: [{ nome: "Guardião do Farol", presente: true }] });
  const botoesOcupados = caixa.querySelectorAll(".atalho");
  assert.ok(botoesOcupados.every((b) => b.disabled));
  await botoesOcupados[0].clicar();
  assert.equal(enviados.length, 3, "botão desabilitado não preenche");

  // Relato do Rizzo (23/12): presente para o motor, mas nunca citado na narração, não vira sugestão.
  ocupado = false;
  const rotulos = () => caixa.querySelectorAll(".atalho").map((b) => b.atributos["aria-label"]);
  const gerlo = { nome: "Gerlo Cardo, o lenhador-guia", presente: true, apresentado: false };
  atualizarAtalhos({ npcs: [gerlo] });
  assert.ok(!rotulos().some((r) => r.includes("Gerlo")), rotulos().join(" | "));
  atualizarAtalhos({ npcs: [gerlo, { nome: "Maíra", presente: true, apresentado: true }] });
  assert.ok(rotulos().includes("Falar com Maíra"), "o desconhecido não tapa quem já foi apresentado");
  atualizarAtalhos({ npcs: [{ ...gerlo, apresentado: true }] });
  assert.ok(rotulos().includes("Falar com Gerlo Cardo, o lenhador-guia"));
});

test("grupo: NPC que a narração não apresentou não vira sugestão nem entra no Diário da mesa", () => {
  const gf = ler("static/grupo-ferramentas.js");
  const fnIdeias = extrairFuncao(gf, "export function ideiasDaCena(mundo)").replace("export ", "");
  const fnDiario = extrairFuncao(gf, "function diarioDaMesa(mundo)");
  const { ideiasDaCena, diarioDaMesa } = new Function("window", `${fnIdeias}\n${fnDiario}\nreturn { ideiasDaCena, diarioDaMesa };`)({});
  const npc = { nome: "Dona Ilda", presente: true, apresentado: false };
  const rotulos = (mundo) => ideiasDaCena(mundo).map((i) => i.rotulo);
  assert.ok(!rotulos({ npcs: [npc] }).includes("Falar com Dona Ilda"));
  assert.deepEqual(diarioDaMesa({ npcs: [npc] }).pessoas, []);
  assert.deepEqual(diarioDaMesa({ npcs: [{ ...npc, recorrente: true }] }).pessoas, ["Dona Ilda"]);
  assert.ok(rotulos({ npcs: [{ ...npc, apresentado: true }] }).includes("Falar com Dona Ilda"));
});

test("grupo: sugestão envia na hora via enviarAcao e fica desabilitada enquanto narra/limite/enviando", async () => {
  const gf = ler("static/grupo-ferramentas.js");
  const fnIdeias = extrairFuncao(gf, "export function ideiasDaCena(mundo)").replace("export ", "");
  const fnDesenhar = extrairFuncao(gf, "function desenharIdeias(d)");
  const caixa = new Elemento("div");
  const lista = new Elemento("div");
  lista.className = "atalhos-lista";
  caixa.append(lista);
  const enviados = [];
  const abertas = [];
  let enviandoAgora = false;

  const el = (tag, props, filhos) => {
    const n = new Elemento(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  };
  const estadoDoPronto = (d) => {
    if (d && d.limiteIa && !(d.minhaAcao && d.minhaAcao.pronto)) {
      return { habilitado: false, rotulo: "Marcar pronto", motivo: d.limiteIa.mensagem || "" };
    }
    if (d && d.narrando) return { habilitado: false, rotulo: "Aguarde a cena", motivo: "O mestre está narrando." };
    return { habilitado: true, rotulo: "Marcar pronto", motivo: "" };
  };

  const montar = new Function(
    "$", "el", "window", "estadoDoPronto", "enviando", "enviarAcao", "escreverAcao",
    `${fnIdeias}\n${fnDesenhar}\nreturn desenharIdeias;`,
  );
  const desenharIdeias = montar(
    (sel) => (sel === "#grupo-atalhos" ? caixa : null),
    el,
    { rpgFolhaJogo: { fechar: () => {}, abrir: (aba) => abertas.push(aba) } },
    estadoDoPronto,
    () => enviandoAgora,
    (texto) => enviados.push(texto),
    () => { throw new Error("sugestão de ação não deve preencher a caixa na mesa"); },
  );

  // Estado ativo normal: clicar envia imediatamente.
  desenharIdeias({
    estado: "ativo",
    narrando: false,
    minhaAcao: { pronto: false },
    meuMundo: { vida: 10, npcs: [{ nome: "Dona Ilda", presente: true }] },
  });
  const falar = caixa.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Falar com Dona Ilda");
  assert.ok(falar && !falar.disabled);
  await falar.clicar();
  assert.deepEqual(enviados, ["Falo com Dona Ilda."]);

  // Narrando: sugestões de ação ficam desabilitadas com motivo no title. Cartão 105: a votação mora na folha própria
  // (desenharVotacao); entre as ideias não há mais o atalho "Votar na decisão".
  desenharIdeias({
    estado: "ativo",
    narrando: true,
    votacao: { meuVoto: "" },
    minhaAcao: { pronto: false },
    meuMundo: { vida: 10, npcs: [{ nome: "Dona Ilda", presente: true }] },
  });
  const btNarrando = caixa.querySelectorAll(".atalho");
  const btVoto = btNarrando.find((b) => b.atributos["aria-label"] === "Votar na decisão");
  const btAcao = btNarrando.find((b) => b.atributos["aria-label"] === "Falar com Dona Ilda");
  assert.equal(btVoto, undefined, "a votação não vira ideia: é a folha da votação");
  assert.equal(btAcao.disabled, true);
  assert.equal(btAcao.title, "O mestre está narrando.");
  await btAcao.clicar();
  assert.equal(enviados.length, 1, "não envia enquanto o mestre narra");

  // Envio em andamento: desabilita sugestões.
  enviandoAgora = true;
  desenharIdeias({
    estado: "ativo",
    narrando: false,
    minhaAcao: { pronto: false },
    // A13: sem NPC na cena não há ideia nenhuma; com Dona Ilda, o chip existe e fica desabilitado.
    meuMundo: { vida: 10, npcs: [{ nome: "Dona Ilda", presente: true }] },
  });
  assert.ok(caixa.querySelectorAll(".atalho").length > 0);
  assert.ok(caixa.querySelectorAll(".atalho").every((b) => b.disabled));

  // Limite de IA: desabilita sugestões com a mensagem do servidor.
  enviandoAgora = false;
  desenharIdeias({
    estado: "ativo",
    narrando: false,
    limiteIa: { mensagem: "Turnos esgotados hoje." },
    minhaAcao: { pronto: false },
    meuMundo: { vida: 10, npcs: [{ nome: "Dona Ilda", presente: true }] },
  });
  const btLimite = caixa.querySelectorAll(".atalho")[0];
  assert.equal(btLimite.disabled, true);
  assert.equal(btLimite.title, "Turnos esgotados hoje.");

  // Já marcado pronto: faixa escondida.
  desenharIdeias({
    estado: "ativo",
    narrando: false,
    minhaAcao: { pronto: true },
    meuMundo: { vida: 10, npcs: [] },
  });
  assert.equal(caixa.hidden, true);
});
