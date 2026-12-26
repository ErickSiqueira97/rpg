// Hub de Técnicas no celular: a folha de detalhe (<dialog>) continua modal depois de pôr ou tirar do deck,
// o Voltar do celular fecha a folha (em vez de sair do site) e "Treinar" sem Runas suficientes explica o motivo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window, document } = montarTela(require, ["../../static/arte.js", "../../static/inventario.js", "../../static/tecnicas.js"]);

// <dialog> de mentira que imita o navegador: showModal() põe na camada de cima; tirar do DOM perde o modal.
const criar = document.createElement;
document.createElement = (tag) => {
  const el = criar(tag);
  if (String(tag).toLowerCase() !== "dialog") return el;
  el.chamadasModal = 0;
  el.modal = false;
  el.saiuDoDom = 0;
  let pai = null;
  Object.defineProperty(el, "parentNode", {
    get: () => pai,
    set: (v) => { if (pai && !v) { el.saiuDoDom += 1; el.modal = false; } pai = v; },
  });
  el.showModal = () => { el.open = true; el.setAttribute("open", ""); el.modal = true; el.chamadasModal += 1; };
  el.close = () => { if (!el.open) return; el.open = false; el.removeAttribute("open"); el.modal = false; if (el.onclose) el.onclose(); };
  return el;
};

// Histórico e eventos da janela de mentira.
function prepararJanela() {
  const pilha = [{ estado: null }];
  const ouvintes = {};
  const h = {
    get state() { return pilha[pilha.length - 1].estado; },
    pushState(estado) { pilha.push({ estado }); },
    back() { if (pilha.length > 1) pilha.pop(); (ouvintes.popstate || []).slice().forEach((fn) => fn({ type: "popstate" })); },
    tamanho: () => pilha.length,
  };
  window.history = h;
  window.addEventListener = (tipo, fn) => { (ouvintes[tipo] ||= []).push(fn); };
  window.removeEventListener = (tipo, fn) => { ouvintes[tipo] = (ouvintes[tipo] || []).filter((f) => f !== fn); };
  return { h, ouvintes, voltar: () => h.back() };
}

function tecnica(extra) {
  return Object.assign({
    id: "tinta_escudo", nome: "Escudo de Tinta", via: "grimorio", viaNome: "Grimório", circulo: 1, modo: "defesa", modoNome: "Defesa",
    dano: "", fonte: "via", efeito: "+2 CA até o seu próximo turno", custo: "2 PE", estado: "aprendida", requisito: "",
    raridade: "incomum", raridadeNome: "Incomum", naipe: "paus", tipo: "Defesa", tempo: "Reação", custoPe: 2, alcance: null,
    arte: { url: null, provisorio: "escudo", todo: true }, situacao: "feito", nivelLiberado: null, regra: null, descricao: "",
  }, extra || {});
}
function dados(extra) {
  return Object.assign({
    usaTecnicas: true, limiteDeck: 2, deck: [], nivel: 4, circuloMax: 1, viaId: "grimorio",
    tecnicas: [tecnica(), tecnica({ id: "grimorio_centelha", nome: "Centelha", naipe: "espadas", tipo: "Ataque", custoPe: 0 })],
    semPergaminho: [], trilha: null, instrutores: [], fontes: [], habilidades: [],
  }, extra || {});
}
const espera = () => new Promise((r) => setTimeout(r, 0));
function montar(d, acoes) {
  const host = document.createElement("section");
  document.body.append(host);
  window.rpgTecnicas.renderizar(host, d, acoes);
  return host;
}
const abrirFolha = (host, id) => host.querySelector("button.tec-carta[data-id=\"" + id + "\"]").click();
const folhaDe = (host) => host.querySelector("dialog.tec-folha");
const botaoDeck = (folha) => folha.querySelectorAll("button.tec-botao").find((b) => /deck/.test(b.textContent));

test("folha continua modal depois de pôr e tirar do deck várias vezes", async () => {
  prepararJanela();
  const d = dados();
  const host = montar(d, { deck: async () => {} });
  abrirFolha(host, "tinta_escudo");
  const folha = folhaDe(host);
  assert.equal(folha.modal, true, "abriu como modal");
  // Tocar no botão (como no navegador): foco e clique.
  const tocar = (b) => { b.focus(); b.click(); };
  for (let i = 0; i < 3; i += 1) {
    tocar(botaoDeck(folha));
    await espera();
    assert.equal(botaoDeck(folha).textContent, "Tirar do deck");
    tocar(botaoDeck(folha));
    await espera();
    assert.equal(botaoDeck(folha).textContent, "Pôr no deck");
  }
  assert.equal(folhaDe(host), folha, "a mesma folha, não uma recriada");
  assert.equal(folha.saiuDoDom, 0, "a folha nunca sai do DOM ao re-renderizar");
  assert.equal(folha.chamadasModal, 1);
  assert.equal(folha.modal, true, "fundo escuro e foco preso continuam");
  assert.ok(document.activeElement === botaoDeck(folha), "o foco fica no botão do deck");
  assert.ok(host.querySelector("div.tec-hub"), "o resto do hub foi redesenhado");
  assert.equal(host.children.filter((c) => c.tagName === "DIALOG").length, 1);
});

test("Voltar do celular fecha a folha e a aba Técnicas continua aberta", () => {
  const { h } = prepararJanela();
  const host = montar(dados(), {});
  const antes = h.tamanho();
  abrirFolha(host, "tinta_escudo");
  const folha = folhaDe(host);
  assert.equal(h.tamanho(), antes + 1, "abrir a folha empurra um passo no histórico");
  assert.deepEqual(h.state, { rpgTecFolha: true });
  h.back();
  assert.equal(folha.open, false, "Voltar fechou a folha");
  assert.equal(h.tamanho(), antes, "e não saiu do site");
  assert.ok(host.querySelector("div.tec-hub"));
  assert.equal(document.activeElement && document.activeElement.dataset.id, "tinta_escudo", "foco volta à carta");
});

test("fechar a folha pelo botão tira o passo do histórico", () => {
  const { h } = prepararJanela();
  const host = montar(dados(), {});
  const antes = h.tamanho();
  abrirFolha(host, "tinta_escudo");
  folhaDe(host).querySelector("button.fechar-detalhe").click();
  assert.equal(folhaDe(host).open, false);
  assert.equal(h.tamanho(), antes, "sem passo sobrando: o próximo Voltar não fica parado");
});

function comMestre(runas) {
  const d = dados({
    instrutores: [{ id: "tome_ferreiro", nome: "Tomé, o ferreiro", local: "Forja", fala: "Bata firme.", retrato: null,
      ensina: [{ id: "golpe", nome: "Golpe Firme", preco: 250, regra: "", jaTem: false }] }],
  });
  const treinos = [];
  const host = montar(d, { runas, treinar: (...a) => treinos.push(a) });
  host.querySelector("button.tec-aba[id=\"tec-aba-mestres\"]").click();
  return { host, treinos, botao: host.querySelector("button.tec-treinar"), aviso: host.querySelector(".tec-aviso-runas") };
}

// UX-3: quando nenhuma aula cabe nas Runas, um aviso só diz quanto falta; cada botão mostra só o preço.
test("Treinar com Runas a menos: botão desabilitado, um aviso só diz quanto falta e não treina", () => {
  const { botao, treinos, aviso } = comMestre(0);
  assert.equal(botao.getAttribute("aria-disabled"), "true");
  assert.equal(botao.disabled, false, "continua no Tab para o leitor de tela dizer o motivo");
  assert.equal(botao.textContent, "250 Runas");
  assert.ok(aviso, "aviso global de Runas");
  assert.match(aviso.textContent, /Faltam 250 Runas/);
  assert.match(botao.getAttribute("aria-label"), /faltam 250 Runas/);
  botao.click();
  assert.equal(treinos.length, 0);
  const parcial = comMestre(100);
  assert.match(parcial.aviso.textContent, /Faltam 150 Runas/);
});

// Cartão 200 (R1): concordância com 1 Runa ("Falta 1 Runa", nunca "Faltam 1 Runa").
test("Treinar com 1 Runa a menos: o aviso e o rótulo falado dizem falta 1 Runa", () => {
  const { botao, aviso } = comMestre(249);
  assert.match(aviso.textContent, /Falta 1 Runa para a aula mais barata/);
  assert.match(botao.getAttribute("aria-label"), /: falta 1 Runa$/);
});

test("Treinar com Runas suficientes continua igual", () => {
  const { botao, treinos, aviso } = comMestre(300);
  assert.equal(aviso, null, "com Runas, sem aviso");
  assert.equal(botao.disabled, false);
  assert.equal(botao.getAttribute("aria-disabled"), null);
  assert.equal(botao.textContent, "Treinar · 250");
  botao.click();
  assert.equal(treinos.length, 1);
});
