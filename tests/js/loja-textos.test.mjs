// Cartão 200 (F2 da varredura da Loja): textos com plural de verdade, testados com 0, 1 e 2.
// R1: "Falta 1 Runa" / "Faltam 2 Runas" no botão de compra; R4: a contagem é uma frase só.
// Cartão 200 (F5): R3, a lista inteira sem "Mostrar mais" nem "Mais filtros"; R7, aba com poucos itens em cartão largo.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window, document } = montarTela(require, ["../../static/inventario.js", "../../static/loja.js"]);
const loja = window.rpgLoja;
// A explicação das moedas mora no index.html (#loja-explica-runas), fora deste DOM mínimo.
document.querySelector = () => null;

function oferta(id, preco, extra = {}) {
  return { id, nome: id, preco, aba: "equipamentos", genero: "espadas", raridade: "comum", permitido: true,
    ficha: { categoria: "arma", nome: id, raridade: "comum" }, ...extra };
}
function vitrine(ofertas) {
  return { secoes: [{ ofertas }], generos: [{ id: "espadas", nome: "Espadas" }], conjuntos: [] };
}
function abrir(ofertas, runas) {
  const host = document.createElement("section");
  loja.renderizar(host, { vitrine: vitrine(ofertas), runas, aba: "equipamentos", aoComprar() {} });
  return host;
}
function botaoDeCompra(preco, runas) {
  const host = abrir([oferta("adaga", preco)], runas);
  host.querySelector(".loja-celula").click();
  return host.querySelector(".inv-det-acoes button");
}

test("botão de compra: falta 1 Runa, faltam 2 Runas e, com saldo, o preço", () => {
  const um = botaoDeCompra(10, 9);
  assert.equal(um.textContent, "Falta 1 Runa");
  assert.equal(um.getAttribute("aria-label"), "Comprar Adaga: falta 1 Runa");
  const dois = botaoDeCompra(10, 8);
  assert.equal(dois.textContent, "Faltam 2 Runas");
  assert.equal(dois.getAttribute("aria-label"), "Comprar Adaga: faltam 2 Runas");
  const zero = botaoDeCompra(10, 10);
  assert.equal(zero.textContent, "Comprar por 10 Runas");
  assert.equal(zero.disabled, false);
});

test("contagem: sem filtro, uma frase com o total à venda (0, 1 e 2 itens)", () => {
  const contagem = (ofertas) => abrir(ofertas, 0).querySelector(".loja-contagem").textContent;
  assert.equal(contagem([oferta("adaga", 5)]), "1 item à venda.");
  assert.equal(contagem([oferta("adaga", 5), oferta("clava", 2)]), "2 itens à venda.");
  assert.equal(contagem([]), "Nenhum item com esses filtros.");
});

test("contagem: só o filtro de classe (ligado por padrão) fala da classe, não de filtros", () => {
  const fora = (id) => oferta(id, 5, { permitido: false });
  const contagem = (ofertas) => abrir(ofertas, 0).querySelector(".loja-contagem").textContent;
  assert.equal(contagem([oferta("adaga", 5), fora("montante"), fora("alabarda")]), "1 de 3 itens serve para a sua classe.");
  assert.equal(contagem([oferta("adaga", 5), oferta("clava", 2), fora("montante")]), "2 de 3 itens servem para a sua classe.");
  const texto = abrir([oferta("adaga", 5), fora("montante")], 0).textContent;
  assert.doesNotMatch(texto, /esses filtros|nesta aba/);
});

const muitas = (n) => Array.from({ length: n }, (_, i) => oferta("item" + String(i).padStart(3, "0"), i + 1));

test("lista inteira: 30 itens, 30 cartões, sem botão de mais nem filtro escondido", () => {
  const host = abrir(muitas(30), 0);
  assert.equal(host.querySelectorAll(".loja-celula").length, 30);
  assert.equal(host.querySelector(".loja-mais"), null);
  assert.equal(host.querySelector("details"), null);
  assert.doesNotMatch(host.textContent, /Mostrar mais|Mais filtros/);
  // "Só o que minha classe usa" e o conjunto ficam à vista, junto da busca.
  assert.ok(host.querySelector(".loja-minha-classe input"));
  assert.ok(host.querySelector("select.loja-conjunto"));
  assert.ok(host.querySelector(".inv-busca"));
});

test("aba com até 6 itens: sem busca nem ordem, cartão largo com a descrição", () => {
  const casa = { id: "casa", servicoId: "casa", nome: "Casa", preco: 100, aba: "servicos", genero: "", raridade: "",
    descricao: "Um teto próprio no porto." };
  const host = document.createElement("section");
  loja.renderizar(host, { vitrine: vitrine([casa]), runas: 0, aba: "servicos", aoComprar() {} });
  assert.equal(host.querySelector(".inv-busca"), null);
  assert.equal(host.querySelector(".inv-ordem"), null);
  assert.ok(host.querySelector("ul.loja-grade-larga"));
  assert.equal(host.querySelector(".loja-celula-desc").textContent, "Um teto próprio no porto.");
  const sete = abrir(muitas(7), 0);
  assert.ok(sete.querySelector(".inv-busca"));
  assert.equal(sete.querySelector("ul.loja-grade-larga"), null);
});
