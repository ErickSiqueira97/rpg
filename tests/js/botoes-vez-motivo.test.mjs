// Cartão 161 (auditoria 141, B2): na vez do próprio jogador, o Agir e as ideias ficavam desabilitados sem motivo
// visível (o motivo morava só no title, que no celular não aparece), e o pronto com o campo vazio não dava retorno.
// Contrato: botão desabilitado só com o motivo VISÍVEL junto do Agir (linha .mt-motivo do componente único da missão,
// static/missao-tela.js, solo e mesa); pronto com o campo vazio responde na hora, sem ida ao servidor e sem silêncio;
// pronto barrado pelo estado (mestre narrando) responde com o motivo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { criarDocumento } from "./dom-minimo.mjs";
import { MOTIVO_ENVIANDO, desenharTelaMissao, modeloDaMissao, montarTelaMissao, presencaDaSala } from "../../static/missao-tela.js";

const require = createRequire(import.meta.url);
const ler = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");

// ---------------------------------------------------------------- solo: Agir vazio
const { criarEnvioDeAcao } = require("../../static/acao.js");

class No {
  constructor(doc, tag) {
    this.ownerDocument = doc;
    this.tagName = tag;
    this.children = [];
    this.ouvintes = {};
    this.dataset = {};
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
  setAttribute() {}
  removeAttribute() {}
  focus() { this.focado = true; }
  get texto() { return this.children.map((c) => c.textContent).filter(Boolean).join(" "); }
}

test("solo: Agir com o campo vazio responde na hora, sem enviar turno", async () => {
  const doc = { createElement: (tag) => new No(doc, tag) };
  const form = new No(doc, "form");
  const campo = new No(doc, "textarea");
  const botao = new No(doc, "button");
  const aviso = new No(doc, "p");
  aviso.hidden = true;
  let turnos = 0;
  criarEnvioDeAcao({ form, campo, botao, aviso, enviarTurno: async () => { turnos += 1; return { ok: true }; } });
  campo.value = "   ";
  form.dispatch("submit");
  assert.equal(turnos, 0, "campo vazio não pode virar turno");
  assert.equal(aviso.hidden, false, "o aviso do campo vazio tem de aparecer");
  assert.match(aviso.texto, /Escreva o que você faz/);
});

// ------------------------------------------------- mesa: pronto vazio e pronto barrado
const fonteGrupo = ler("../../static/grupo.js");
const inicio = fonteGrupo.indexOf("  let enviandoAcao = false;");
assert.ok(inicio > 0, "o bloco de envio da mesa sumiu do grupo.js");
const inicioFn = fonteGrupo.indexOf("  async function enviarAcao", inicio);
const fimFn = fonteGrupo.indexOf("\n  }\n", inicioFn) + 4;
const trecho = fonteGrupo.slice(inicio, fimFn);

function montarMesa(estadoPronto) {
  const chamadas = { api: [], say: [] };
  const partida = { querySelectorAll: () => [] };
  const elementos = { "#grupo-partida": partida, "#grupo-texto": { value: "", dataset: {} } };
  const $ = (sel) => elementos[sel] || null;
  const api = async (rota, opcoes) => { chamadas.api.push({ rota, opcoes }); return { id: "mesa-1", rodadaGeral: 1 }; };
  const say = (texto) => chamadas.say.push(texto);
  const aplicar = () => {};
  const recarregar = async () => {};
  const estadoDoPronto = () => estadoPronto;
  const mesaAtual = { id: "mesa-1", rodadaGeral: 1, minhaAcao: { pronto: false } };
  const fabrica = new Function("$", "api", "say", "aplicar", "recarregar", "estadoDoPronto", "mesaAtual", "mt", "modeloDaTela",
    trecho + "\nreturn enviarAcao;");
  const enviarAcao = fabrica($, api, say, aplicar, recarregar, estadoDoPronto, mesaAtual, null, null);
  return { enviarAcao, chamadas };
}

test("mesa: agir com o campo vazio responde na hora, sem ida ao servidor", async () => {
  const { enviarAcao, chamadas } = montarMesa({ habilitado: true, rotulo: "Agir", motivo: "" });
  await enviarAcao("   ", true, true);
  assert.equal(chamadas.api.length, 0, "pronto vazio não pode ir ao servidor para aprender o óbvio");
  assert.equal(chamadas.say.length, 1, "pronto vazio não pode ficar em silêncio");
  assert.match(chamadas.say[0], /Escreva o que seu personagem faz/);
});

test("mesa: pronto barrado porque o mestre narra responde com o motivo, sem silêncio", async () => {
  const motivo = "O mestre está narrando. Escreva a próxima ação; o botão volta quando a cena chegar.";
  const { enviarAcao, chamadas } = montarMesa({ habilitado: false, rotulo: "Aguarde a cena", motivo });
  await enviarAcao("Ataco o goblin com a espada.", true, true);
  assert.equal(chamadas.api.length, 0, "barrado pelo estado, nada vai ao servidor");
  assert.equal(chamadas.say.length, 1, "o clique barrado não pode ficar em silêncio");
  assert.match(chamadas.say[0], /narrando/);
});

test("mesa: pronto válido segue o caminho de sempre (uma ida ao servidor); desmarcar com o campo vazio também", async () => {
  const valido = montarMesa({ habilitado: true, rotulo: "Agir", motivo: "" });
  await valido.enviarAcao("Ataco o goblin com a espada.", true, true);
  assert.equal(valido.chamadas.api.length, 1);
  assert.equal(valido.chamadas.say.length, 0);
  const desmarcar = montarMesa({ habilitado: true, rotulo: "Desmarcar pronto", motivo: "" });
  await desmarcar.enviarAcao("", false, true);
  assert.equal(desmarcar.chamadas.api.length, 1, "desmarcar o pronto não depende do texto");
});

// ------------------------------------------------------- motivo visível junto do Agir
const MUNDO = {
  objetivo: "Levar a caixa ao moinho", objetivoStatus: "ativa", local: "Ponte do Vau", vida: 14, vidaMax: 20, condicoes: [],
  npcs: [{ nome: "Maíra", presente: true }], ideiasDaCena: [{ rotulo: "Falar com Maíra", texto: "Falo com Maíra." }],
};
function sala(extra = {}) {
  return {
    estado: "ativo", rodada: 3, anfitriao: true, narrando: false, minhaAcao: { texto: "", pronto: false },
    jogadores: [{ nome: "Tainá", estado: "aceito", voce: true, anfitriao: true, pronto: false, vida: 14, vidaMax: 20 },
      { nome: "Ravi", estado: "aceito", pronto: false, vida: 18, vidaMax: 18 }],
    ...extra,
  };
}
function tela(modelo, eventos = {}, ehSala = false) {
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  montarTelaMissao(host, { prefixo: ehSala ? "grupo-" : "", sala: ehSala });
  desenharTelaMissao(host, modelo, eventos);
  return host;
}
const linha = (host) => host.querySelector(".mt-motivo");

test("a linha de motivo mora no formulário da ação, com role=status, nos dois modos", () => {
  for (const ehSala of [false, true]) {
    const host = tela(modeloDaMissao({ mundo: MUNDO, presenca: ehSala ? presencaDaSala(sala()) : null }), {}, ehSala);
    const l = linha(host);
    assert.ok(l, "falta a linha .mt-motivo");
    assert.equal(l.getAttribute("role"), "status");
    assert.ok(host.querySelector(".mt-acao").querySelector(".mt-motivo"), "a linha fica junto do Agir");
    assert.equal(l.hidden, true, "com o Agir livre, a linha some");
    assert.equal(l.textContent, "");
  }
});

test("mesa: mestre narrando apaga Agir e ideias e o motivo fica escrito junto do Agir", () => {
  const d = sala({ narrando: true });
  const motivo = "O mestre está narrando. Escreva a próxima ação; o botão volta quando a cena chegar.";
  const host = tela(modeloDaMissao({ mundo: MUNDO, presenca: presencaDaSala(d, { pronto: { habilitado: false, rotulo: "Aguarde a cena", motivo } }) }), {}, true);
  assert.equal(host.querySelector(".mt-agir").disabled, true);
  assert.equal(linha(host).hidden, false);
  assert.equal(linha(host).textContent, motivo);
});

test("mesa: limite de turnos e pausa também dizem o porquê na linha", () => {
  const limite = tela(modeloDaMissao({ mundo: MUNDO, presenca: presencaDaSala(sala(), { pronto: { habilitado: false, rotulo: "Agir", motivo: "Você usou os 40 turnos de hoje." } }) }), {}, true);
  assert.equal(linha(limite).textContent, "Você usou os 40 turnos de hoje.");
  const pausa = tela(modeloDaMissao({ mundo: MUNDO, presenca: presencaDaSala(sala({ pausa: true })) }), {}, true);
  assert.equal(pausa.querySelector(".mt-agir").disabled, true);
  assert.match(linha(pausa).textContent, /pausada/);
});

test("mesa: com o pronto marcado, as ideias apagadas explicam como mudar a ação", () => {
  const host = tela(modeloDaMissao({ mundo: MUNDO, presenca: presencaDaSala(sala({ minhaAcao: { texto: "Ataco.", pronto: true } })) }), {}, true);
  assert.equal(linha(host).hidden, false);
  assert.match(linha(host).textContent, /Desmarcar pronto/);
});

test("envio em curso: solo e mesa dizem que a ação está a caminho", () => {
  const solo = tela(modeloDaMissao({ mundo: MUNDO }), { ocupado: () => true });
  assert.equal(linha(solo).textContent, MOTIVO_ENVIANDO.solo);
  const mesa = tela(modeloDaMissao({ mundo: MUNDO, presenca: presencaDaSala(sala()) }), { ocupado: () => true }, true);
  assert.equal(linha(mesa).textContent, MOTIVO_ENVIANDO.sala);
});

test("app.js e grupo.js alimentam a linha quando travam o envio", () => {
  assert.match(ler("../../static/app.js"), /telaSolo\.mostrarMotivoDaAcao\(jogoEl, sim \? telaSolo\.MOTIVO_ENVIANDO\.solo : ""\)/);
  assert.match(ler("../../static/grupo.js"), /mt\.mostrarMotivoDaAcao\(\$\("#grupo-partida"\), sim \? mt\.MOTIVO_ENVIANDO\.sala : mt\.motivoDaAcao\(modeloDaTela\)\)/);
});
