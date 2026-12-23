import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Fase 1d: um atalho por técnica do deck, com o nome; vigor vale para você, ataque mira o oponente.
const src = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
const ini = src.indexOf("  function atalhosDeTecnica(");
const fim = src.indexOf("  window.rpgAtalhosDeTecnica");
const atalhosDeTecnica = new Function(src.slice(ini, fim) + "; return atalhosDeTecnica;")();

test("Pele de Ferro vira 'Uso Pele de Ferro.' e ataque mira o oponente", () => {
  const eu = { pe: 2, tecnicas: [
    { nome: "Pele de Ferro", contraAlvo: false, custoPe: 1 },
    { nome: "Golpe de Brasa", contraAlvo: true, custoPe: 1 },
  ] };
  const [a, b] = atalhosDeTecnica(eu, "Bruna");
  assert.equal(a.texto, "Uso Pele de Ferro.");
  assert.equal(b.texto, "Uso Golpe de Brasa contra Bruna.");
});

test("sem PE suficiente o atalho fica indisponível", () => {
  const [a] = atalhosDeTecnica({ pe: 0, tecnicas: [{ nome: "Pele de Ferro", custoPe: 1 }] }, "Bruna");
  assert.equal(a.indisponivel, true);
});

test("oferta aberta no duelo só permite rerrolar ou manter o resultado", () => {
  const trecho = src.slice(src.indexOf("  function renderizarAtalhosDuelo("), src.indexOf("  let posPartidaDoDuelo"));
  const botoes = [];
  const lista = { replaceChildren() {}, append(botao) { botoes.push(botao.rotulo); } };
  const el = (_, props) => ({ ...props, append(span) { this.rotulo = span.textContent; }, addEventListener() {} });
  const renderizar = new Function("$", "el", "treino", "atalhosDeTecnica", trecho + "; return renderizarAtalhosDuelo;")(
    () => ({ querySelector: () => lista }), el, () => false, atalhosDeTecnica);
  renderizar({ suaVez: true, estado: "ativo" }, { ofertaInspiracao: true, podeRerrolar: true }, { nome: "Bruna" });
  assert.deepEqual(botoes, ["Rerrolar com Inspiração", "Manter o resultado"]);
});
