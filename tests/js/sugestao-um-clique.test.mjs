// Sugestão de ação (missão solo e mesa em grupo). Cartão 327 (D11): na missão solo, tocar numa ideia PREENCHE o
// campo (rascunho editável) e nunca envia sozinha. Cartão 375: na mesa em grupo também (o componente único).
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
  // Cartão 375: o solo desenha as opções pelo componente único com os eventos e extras do app.js (eventosDoSolo,
  // extrasDoSolo), recortados do arquivo real.
  const { criarDocumento } = await import("./dom-minimo.mjs");
  const mt = await import("../../static/missao-tela.js");
  const app = ler("static/app.js");
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  mt.montarTelaMissao(host, { prefixo: "" });
  const campo = host.querySelector(".mt-texto");
  campo.value = "rascunho livre";
  const enviados = [];
  let ocupado = false;
  campo.focus = () => { campo.focado = true; };
  campo.setSelectionRange = (a, b) => { campo.cursor = [a, b]; };
  const montar = new Function(
    "document", "window", "envioDeAcao", "inimigosEmCombate", "fichaAtual", "rpgConfirmar", "rpgDesfecho", "abrirFolha",
    "pedirRumo", "desmarcarTecnica", "irParaNoMapa", "abrirMapaMissao", "clicarInicio", "ativarAba", "medidorHud", "nomeCondicao",
    "semEmoji", "revelarRecompensa", "mostrarGancho",
    `${extrairFuncao(app, "function extrasDoSolo(mundo)")}${extrairFuncao(app, "function eventosDoSolo(mundo)")}\nreturn { extrasDoSolo, eventosDoSolo };`,
  );
  const solo = montar(
    { querySelector: (sel) => (sel === "#texto" ? campo : null) }, {},
    {
      enviar: () => { throw new Error("ideia não envia sozinha"); },
      preencher: (texto) => { campo.value = texto; enviados.push({ texto }); },
      ocupado: () => ocupado,
    },
    mt.inimigosEmCombate, null, async () => true, null, () => {}, () => {}, () => {}, () => {}, () => {}, () => {}, () => {}, undefined, (m, c) => c,
    (t) => t, () => {}, () => {},
  );
  const atualizarAtalhos = (mundo) => mt.desenharTelaMissao(host, mt.modeloDaMissao({ mundo, extras: solo.extrasDoSolo(mundo) }), solo.eventosDoSolo(mundo));
  const caixa = host.querySelector(".mt-opcoes");

  atualizarAtalhos({ npcs: [{ nome: "Guardião do Farol", presente: true }] });
  const botoes = caixa.querySelectorAll(".atalho");
  const falar = botoes.find((b) => b.atributos["aria-label"] === "Falar com Guardião do Farol");
  // Auditoria de UX (A13): a ideia genérica "Observar a cena" não aparece mais em toda cena.
  const observar = botoes.find((b) => b.atributos["aria-label"] === "Observar a cena");
  assert.ok(falar && !observar);

  falar.click();
  assert.deepEqual(enviados, [{ texto: "Falo com Guardião do Farol." }]);
  assert.equal(campo.value, "Falo com Guardião do Farol.");
  assert.ok(campo.focado, "o foco vai ao campo, pronto para editar");
  assert.deepEqual(campo.cursor, [campo.value.length, campo.value.length], "cursor no fim do texto");

  // Com as ideias da cena do servidor (ideiasDaCena), são elas que viram chips; um toque preenche o texto.
  atualizarAtalhos({ ideiasDaCena: [{ rotulo: "Examinar o poste riscado", nota: "o Mestre decide se há teste",
    texto: "Examino o poste riscado de perto." }] });
  const examinar = caixa.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Examinar o poste riscado");
  assert.ok(examinar);
  examinar.click();
  assert.deepEqual(enviados.at(-1), { texto: "Examino o poste riscado de perto." });
  // Sem contexto: nenhuma ideia genérica.
  atualizarAtalhos({ ideiasDaCena: [] });
  assert.equal(caixa.querySelectorAll(".atalho").length, 0);

  // "Tentar de outro jeito" (depois de falhar duas vezes): entra o molde no campo, com o espaço para escrever como.
  // Nada rola nem gasta o turno; o acao.js recusa enviar o molde sem completar (tests/js/acao.test.mjs).
  atualizarAtalhos({ opcoesRepeticao: [{ id: "outro", rotulo: "Tentar de outro jeito", texto: "Tento de outro jeito: " }] });
  const outro = caixa.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Tentar de outro jeito");
  outro.click();
  assert.equal(campo.value, "Tento de outro jeito: ");
  assert.equal(enviados.length, 3);

  // Quando o envio está ocupado, as sugestões novas nascem desabilitadas.
  ocupado = true;
  atualizarAtalhos({ npcs: [{ nome: "Guardião do Farol", presente: true }] });
  const botoesOcupados = caixa.querySelectorAll(".atalho");
  assert.ok(botoesOcupados.length && botoesOcupados.every((b) => b.disabled));
  botoesOcupados[0].click();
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

// Cartão 375: a mesa sugere e desenha pelo componente único (static/missao-tela.js), o mesmo do solo. O defeito A3 do
// inventário (na mesa a ideia enviava e marcava pronto num toque) acabou: nos dois modos a ideia é rascunho (cartão 327).
test("grupo: NPC que a narração não apresentou não vira sugestão nem entra no Diário da mesa", async () => {
  const { opcoesDaCena, diarioDaMissao } = await import("../../static/missao-tela.js");
  const npc = { nome: "Dona Ilda", presente: true, apresentado: false };
  const sala = { votacao: null };
  const rotulos = (mundo) => opcoesDaCena(mundo, { presenca: sala }).opcoes.map((i) => i.rotulo);
  const pessoas = (mundo) => diarioDaMissao(mundo).find((s) => s.id === "pessoas").itens;
  assert.ok(!rotulos({ npcs: [npc] }).includes("Falar com Dona Ilda"));
  assert.deepEqual(pessoas({ npcs: [npc] }), []);
  assert.deepEqual(pessoas({ npcs: [{ ...npc, recorrente: true }] }), ["Dona Ilda"]);
  assert.ok(rotulos({ npcs: [{ ...npc, apresentado: true }] }).includes("Falar com Dona Ilda"));
});

test("grupo: sugestão preenche o campo (não envia) e fica desabilitada enquanto narra/limite/enviando", async () => {
  const { criarDocumento } = await import("./dom-minimo.mjs");
  const mt = await import("../../static/missao-tela.js");
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  mt.montarTelaMissao(host, { prefixo: "grupo-", sala: true });
  const preenchidos = [];
  const enviados = [];
  let enviandoAgora = false;
  const estadoDoPronto = (d) => {
    if (d.limiteIa && !d.minhaAcao.pronto) return { habilitado: false, rotulo: "Marcar pronto", motivo: d.limiteIa.mensagem || "" };
    if (d.narrando) return { habilitado: false, rotulo: "Aguarde a cena", motivo: "O mestre está narrando." };
    return { habilitado: true, rotulo: "Marcar pronto", motivo: "" };
  };
  const desenhar = (extra) => {
    const d = { estado: "ativo", narrando: false, minhaAcao: { pronto: false }, jogadores: [{ nome: "Tainá", estado: "aceito", voce: true }], ...extra };
    const mundo = { vida: 10, vidaMax: 10, npcs: [{ nome: "Dona Ilda", presente: true }] };
    mt.desenharTelaMissao(host, mt.modeloDaMissao({ mundo, presenca: mt.presencaDaSala(d, { pronto: estadoDoPronto(d) }) }),
      { preencher: (t) => preenchidos.push(t), enviar: (t) => enviados.push(t), ocupado: () => enviandoAgora });
    return host.querySelectorAll(".atalho").find((b) => b.atributos["aria-label"] === "Falar com Dona Ilda");
  };

  // Estado ativo normal: tocar PREENCHE o campo; quem envia é o Pronto.
  const falar = desenhar();
  assert.ok(falar && !falar.disabled);
  falar.click();
  assert.deepEqual(preenchidos, ["Falo com Dona Ilda."]);
  assert.deepEqual(enviados, [], "a ideia é rascunho: não envia nem marca pronto");

  // Narrando: a sugestão fica desabilitada e o title diz por quê; a votação não vira ideia.
  const narrando = desenhar({ narrando: true });
  assert.equal(narrando.disabled, true);
  assert.equal(narrando.title, "O mestre está narrando.");
  narrando.click();
  assert.equal(preenchidos.length, 1, "não preenche enquanto o mestre narra");
  assert.ok(!host.querySelectorAll(".atalho").some((b) => b.atributos["aria-label"] === "Votar na decisão"));

  // Sem turnos hoje: desabilitada, com o aviso do limite.
  const limite = desenhar({ limiteIa: { mensagem: "Seus turnos de hoje acabaram." } });
  assert.equal(limite.disabled, true);
  assert.equal(limite.title, "Seus turnos de hoje acabaram.");

  // Já marcado pronto: o campo trava e a ideia espera o Desmarcar.
  assert.equal(desenhar({ minhaAcao: { pronto: true } }).disabled, true);

  // Envio em andamento: desabilita.
  enviandoAgora = true;
  assert.equal(desenhar().disabled, true);
});
