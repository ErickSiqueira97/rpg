import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const ler = nome => readFileSync(new URL("../../static/" + nome, import.meta.url), "utf8");

test("Adicionar sem nome avisa, devolve o foco e não envia pedido", async () => {
  const input = ler("index.html").match(/<input id="amigos-nome"[^>]*>/)[0];
  assert.doesNotMatch(input, /\brequired\b/);
  let enviar, foco, aviso;
  let pedidos = 0;
  const campo = { focus() { foco = true; } };
  const elementos = {
    "#amigos-nome": campo,
    "#amigos-form": { addEventListener(tipo, fn) { if (tipo === "submit") enviar = fn; } },
    "#lobby": { hidden: true },
    "#tela-tab-amigos": { addEventListener() {} },
    "#amigos-ver-convites": { addEventListener() {} },
    "#campanha-rolando-voltar": { addEventListener() {} },
  };
  runInNewContext(ler("amigos.js"), {
    document: { querySelector: sel => elementos[sel], addEventListener() {} },
    window: {}, MutationObserver: class { observe() {} }, setInterval() {},
    say(texto) { aviso = texto; }, api() { pedidos++; },
  });
  for (const valor of ["", "   "]) {
    campo.value = valor;
    foco = false;
    aviso = "";
    await enviar({ preventDefault() {} });
    assert.match(aviso, /Digite o nome de usuário/);
    assert.ok(foco);
    assert.equal(pedidos, 0);
  }
});

// Cartão 325 (D9): o banner "Sua mesa em grupo está rolando" e o contador de convites vêm de /api/amigos/avisos, e a
// lista de mesas de /api/grupos (evento "rpg:mesas"). Sair da mesa pelo cartão de Aventuras só pedia a lista: o banner
// e o "Voltar para a mesa" ficavam até o reload (ou a volta de 45 s).
function saguaoDeAmigos() {
  const ouvintes = {};
  const banner = { hidden: true, dataset: {} };
  const contador = { hidden: true, textContent: "", dataset: {}, setAttribute() {} };
  const elementos = {
    "#lobby": { hidden: false },
    "#amigos-form": { addEventListener() {} }, "#tela-tab-amigos": { addEventListener() {} },
    "#amigos-ver-convites": { addEventListener() {} }, "#campanha-rolando-voltar": { addEventListener() {} },
    "#amigos-convites": { hidden: true }, "#amigos-convites-texto": { textContent: "" },
    "#campanha-rolando": banner, "#campanha-rolando-titulo": { textContent: "" }, '[data-contador="amigos"]': contador,
  };
  const respostas = []; // cada pedido de avisos espera a resposta que o teste der
  const pedidos = [];
  runInNewContext(ler("amigos.js"), {
    document: { querySelector: sel => elementos[sel] || null, addEventListener(tipo, fn) { (ouvintes[tipo] ||= []).push(fn); } },
    window: {}, MutationObserver: class { observe() {} }, setInterval() {}, location: { search: "" }, say() {},
    api(caminho) {
      pedidos.push(caminho);
      if (caminho !== "/api/amigos/avisos") return Promise.resolve({});
      return new Promise(seguir => respostas.push(seguir));
    },
  });
  const mesasChegaram = () => (ouvintes["rpg:mesas"] || []).forEach(fn => fn({ detail: { mesas: [] } }));
  const responder = async (i, d) => { respostas[i](d); await new Promise(r => setTimeout(r, 0)); };
  return { banner, contador, elementos, pedidos, respostas, mesasChegaram, responder };
}
const semNada = { pedidos: 0, convites: 0, total: 0, campanha: null };

test("cartão 325: sair da mesa em Aventuras apaga o banner da mesa rolando e o contador, sem reload", async () => {
  const s = saguaoDeAmigos();
  await s.responder(0, { pedidos: 0, convites: 2, total: 2, campanha: { id: "g1", titulo: "As Provas dos Novatos", pausada: true } });
  assert.equal(s.banner.hidden, false);
  assert.equal(s.banner.dataset.id, "g1");
  assert.equal(s.contador.textContent, "2");

  // rpgGrupo.abandonar: POST /sair e carregar(), que avisa "rpg:mesas" com a lista nova.
  s.mesasChegaram();
  assert.equal(s.pedidos.filter(c => c === "/api/amigos/avisos").length, 2, "a lista nova pede os avisos de novo");
  await s.responder(1, semNada);
  assert.equal(s.banner.hidden, true, "o banner sai na hora");
  assert.equal(s.contador.hidden, true, "o contador sai na hora");
  assert.equal(s.elementos["#amigos-convites"].hidden, true);
});

test("cartão 325: a mesa nova depois de abandonar mostra só ela no banner", async () => {
  const s = saguaoDeAmigos();
  await s.responder(0, { ...semNada, campanha: { id: "velha", titulo: "As Provas dos Novatos" } });
  s.mesasChegaram();
  await s.responder(1, semNada);
  s.mesasChegaram(); // começou outra mesa
  await s.responder(2, { ...semNada, campanha: { id: "nova", titulo: "O sinal do farol" } });
  assert.equal(s.banner.hidden, false);
  assert.equal(s.banner.dataset.id, "nova");
  assert.equal(s.elementos["#campanha-rolando-titulo"].textContent, "“O sinal do farol”");
});

test("cartão 325: a resposta de um pedido de avisos mais antigo não reacende o banner de quem já saiu", async () => {
  const s = saguaoDeAmigos();
  await s.responder(0, semNada);
  s.mesasChegaram(); // pedido 1: a volta de 45 s que saiu antes do Sair (ainda com a mesa)
  s.mesasChegaram(); // pedido 2: depois do Sair
  await s.responder(2, semNada);
  await s.responder(1, { ...semNada, campanha: { id: "g1", titulo: "As Provas dos Novatos" } });
  assert.equal(s.banner.hidden, true);
});

test("453: o link inválido sai da URL e permite abrir convites pelo nome", async () => {
  let destino, limpa, recado;
  const botao = { addEventListener(tipo, fn) { this.click = fn; } };
  const elementos = { "#lobby": { hidden: false }, "#amigos-ver-convites": botao };
  runInNewContext(ler("amigos.js"), {
    document: { querySelector: sel => elementos[sel] || { addEventListener() {} }, addEventListener() {} },
    window: {}, MutationObserver: class { observe() {} }, setInterval() {}, URL, URLSearchParams,
    location: { search: "?sala=antigo", href: "https://exemplo.test/?sala=antigo&aba=1" },
    history: { replaceState(a, b, url) { limpa = url; } },
    async api() { throw Object.assign(new Error("Link inválido"), { data: { codigo: "link" } }); },
    async rpgConfirmar(o) { recado = o.texto; return true; },
    irParaAventuras(_, vista) { destino = vista; },
  });
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(limpa, "/?aba=1");
  assert.match(recado, /convidar de novo/);
  assert.equal(destino, "andamento");
});
