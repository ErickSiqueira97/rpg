// Fase 1d, bugs 10 e 11: detalhe do pergaminho com custo e aviso de Via (loja e mochila usam o mesmo corpo),
// armas de fogo novas na loja e no boneco.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window } = montarTela(require, ["../../static/inventario.js", "../../static/loja.js"]);
const P = window.rpgInventario.pecas;
window.document.querySelector = (sel) => window.document.body.querySelector(sel); // a loja procura o "?" das moedas

test("bug 10: o detalhe do pergaminho mostra o custo e avisa a Via incompatível antes de estudar", () => {
  const aviso = "Esta técnica é da Via Fôlego Interior, e a Via do seu herói é outra: estudar gasta o pergaminho, mas a técnica não pode ser aprendida.";
  const partes = P.corpoItem({ nome: "Pergaminho: Dragão do Trovão", descricao: "Estudar revela a técnica.", avisoTecnica: aviso,
    atributos: [{ rotulo: "Ensina", valor: "Dragão do Trovão" }, { rotulo: "Custo", valor: "2 PE por uso; você paga 1 PE (reserva marcial)" }] }, []);
  const avisoNo = partes.find((p) => p.className === "inv-aviso");
  assert.equal(avisoNo.textContent, aviso);
  const dl = partes.find((p) => p.tagName === "DL");
  assert.match(dl.textContent, /Custo2 PE por uso; você paga 1 PE \(reserva marcial\)/);
  // Sem aviso (da própria Via): nada a mais.
  assert.ok(!P.corpoItem({ nome: "x", atributos: [] }, []).some((p) => p.className === "inv-aviso"));
});

const oferta = (extra) => Object.assign({ id: "o1", nome: "uma espada curta", aba: "equipamentos", preco: 10, raridade: "comum",
  raridadeNome: "Comum", genero: "", secao: "arsenal", ficha: { id: "espada_curta", slot: "arma", categoria: "arma", atributos: [] } }, extra);
const PISTOLA = oferta({ id: "o2", nome: "uma pistola", preco: 250, permitido: false, motivo: "A sua classe não usa armas marciais.", novo: true,
  ficha: { id: "pistola", slot: "distancia", categoria: "arma", forma: "arma_fogo", atributos: [] } });
const ARCO = oferta({ id: "o3", nome: "um arco longo", permitido: false, ficha: { id: "arco_longo", slot: "distancia", categoria: "arma", atributos: [] } });

test("bug 11: pistola e mosquete aparecem com o filtro da classe, com selo Novo e marcados como fora da classe", () => {
  const host = window.document.createElement("section");
  window.document.body.append(host);
  window.rpgLoja.renderizar(host, { aba: "equipamentos", runas: 300, personagem: "Ana",
    vitrine: { secoes: [{ id: "arsenal", nome: "Arsenal", ofertas: [oferta(), PISTOLA, ARCO] }], conjuntos: [] } });
  const celulas = host.querySelectorAll("button.loja-celula");
  assert.deepEqual(celulas.map((c) => c.dataset.oferta).sort(), ["o1", "o2"]); // o arco (fora da classe, sem novidade) segue escondido
  const pistola = celulas.find((c) => c.dataset.oferta === "o2");
  assert.equal(pistola.querySelector("span.inv-novo").textContent, "Novo");
  assert.ok(pistola.querySelector("span.inv-selo-nao"));
  assert.match(pistola.getAttribute("aria-label"), /sua classe não usa, novo$/);
});

test("bug 11: a arma de fogo tem ícone e desenho próprios (não a besta)", () => {
  const item = { id: "pistola", nome: "uma pistola", slot: "distancia", forma: "arma_fogo" };
  assert.equal(P.iconeDoItem(item), "arma_fogo");
  assert.equal(P.iconeDoItem({ id: "mosquete", slot: "distancia", forma: "arma_fogo" }), "arma_fogo");
  const fig = P.figuraDoItem(item, 64);
  assert.equal(fig.querySelector("use").getAttribute("href"), "#inv-ico-arma_fogo");
  // No boneco (vitruviano em SVG), a camada da distância desenha a arma de fogo, e o mosquete é mais longo.
  const host = window.document.createElement("section");
  window.document.body.append(host);
  const desenhar = (peca) => {
    window.rpgInventario.renderizar(host, { inventario: { espacos: [{ slot: "distancia", nome: "Distância", item: peca }], mochila: [], corpo: "masculino" } });
    return host.querySelector("svg.inv-figura").querySelectorAll("g").find((g) => g.getAttribute("data-camada") === "distancia");
  };
  const curta = desenhar(item);
  const longa = desenhar({ id: "mosquete", nome: "um mosquete", slot: "distancia", forma: "arma_fogo", duasMaos: true });
  const caminhos = (g) => g.querySelectorAll("path").map((p) => p.getAttribute("d")).join(" ");
  assert.match(caminhos(curta), /M138 185 L170 185/);
  assert.match(caminhos(longa), /L196 187/);
  assert.ok(!/Q176 191 166 210/.test(caminhos(curta)), "não desenha o arco da besta");
});
