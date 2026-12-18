// Fase 1d, bug 9: o catálogo de técnicas mostra o custo base (círculo 1 = 2 PE, círculo 2 = 3 PE) e, quando o herói
// paga outro valor, "você paga 1 PE (reserva marcial)"; técnicas de outras Vias aparecem numa seção cinza.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window, document } = montarTela(require, ["../../static/arte.js", "../../static/inventario.js", "../../static/tecnicas.js"]);
const { carta, detalhe, rotuloAria } = window.rpgTecnicas.pecas;

const regra = { atributo: "agilidade", atributoNome: "Agilidade", mod: 1, prof: 2, rolagem: "ataque", bonusAtaque: 3, cd: null,
  dados: { qtd: 3, lados: 6 }, fixo: 0, somaMod: true, media: 11, alvos: 1, dano: "energia" };
function tecnica(extra) {
  return Object.assign({
    id: "energia_explosao", nome: "Explosão de Energia", via: "", viaNome: "Energia", circulo: 1, modo: "ataque", modoNome: "Ataque",
    dano: "energia", fonte: "via", efeito: "", custo: "2 PE (marcial: 1 PE)", estado: "aprendida", requisito: "",
    raridade: "incomum", raridadeNome: "Incomum", naipe: "espadas", tipo: "Ataque", tempo: "Ação",
    custoBase: 2, custoPe: 1, custoTexto: "você paga 1 PE (reserva marcial)", alcance: null,
    arte: { url: null, provisorio: "espada", todo: true }, situacao: "feito", nivelLiberado: null, regra, descricao: "",
  }, extra || {});
}
const lanca = tecnica({ id: "fe_lanca_luz", nome: "Lança de Luz", via: "fe", viaNome: "Fé", estado: "outra_via", situacao: "bloqueado",
  requisito: "Técnica de outra Via.", dano: "radiante" });
function dados() {
  return { usaTecnicas: true, limiteDeck: 2, deck: [], nivel: 1, circuloMax: 1, viaId: "", tecnicas: [tecnica()], semPergaminho: [],
    outrasVias: [lanca], trilha: null, instrutores: [], fontes: [], habilidades: [] };
}
const ctx = { abrir() {}, aprender() {}, por() {}, tirar() {} };

test("a carta mostra o custo base na cera e o leitor de tela ouve o que o herói paga", () => {
  const d = dados();
  const c = carta(d.tecnicas[0], d, { sel: null }, () => {});
  const cera = c.querySelector("span.tec-cera");
  assert.equal(cera.textContent, "2PE");
  assert.equal(cera.title, "Custo 2 PE; você paga 1 PE (reserva marcial)");
  assert.equal(rotuloAria(d.tecnicas[0], d), "Explosão de Energia, ataque, custo 2 PE, você paga 1 PE (reserva marcial), aprendida");
});

test("o detalhe diz o custo base e o que o herói paga", () => {
  const d = dados();
  const caixa = detalhe(d.tecnicas[0], d, ctx, false);
  const custo = caixa.querySelectorAll("div").find((x) => x.querySelector("dt") && x.querySelector("dt").textContent === "Custo");
  assert.equal(custo.querySelector("dd").textContent, "2 PE; você paga 1 PE (reserva marcial)");
  // Quem paga o custo base: só o número.
  const plena = detalhe(tecnica({ custoPe: 2, custoTexto: "" }), d, ctx, false);
  const c2 = plena.querySelectorAll("div").find((x) => x.querySelector("dt") && x.querySelector("dt").textContent === "Custo");
  assert.equal(c2.querySelector("dd").textContent, "2 PE");
});

test("Lança de Luz aparece em Outras Vias, cinza e marcada, e a busca acha pelo nome", () => {
  const host = document.createElement("section");
  document.body.append(host);
  window.rpgTecnicas.renderizar(host, dados(), {});
  const outras = host.querySelector("details.tec-outras");
  assert.ok(outras && !outras.hidden);
  assert.equal(outras.querySelector("summary").textContent, "Outras Vias (1)");
  assert.equal(outras.querySelector("div.tec-grade").style.filter, "grayscale(1)");
  const c = outras.querySelector("button.tec-carta");
  assert.equal(c.dataset.id, "fe_lanca_luz");
  assert.match(c.getAttribute("aria-label"), /outra via/);
  // A busca pelo nome abre a seção; a da sua Via não tem nada com esse nome.
  const campo = host.querySelector("input.tec-busca-campo");
  campo.value = "lança";
  campo.dispatch("input");
  const depois = host.querySelector("details.tec-outras");
  assert.equal(depois.open, true);
  assert.equal(depois.querySelectorAll("button.tec-carta").length, 1);
  assert.match(host.querySelector("div.tec-grade").textContent, /veja em Outras Vias/);
});

test("o detalhe da técnica de outra Via diz o motivo e não deixa aprender nem pôr no deck", () => {
  const d = dados();
  const caixa = detalhe(lanca, d, ctx, false);
  assert.match(caixa.textContent, /Técnica de outra Via\./);
  const botoes = caixa.querySelectorAll("button.tec-botao");
  assert.ok(botoes.length >= 2 && botoes.every((b) => b.disabled || b.hidden));
});
