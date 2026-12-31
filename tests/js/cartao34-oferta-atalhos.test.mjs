import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Cartão 34 (fluxo de batalha): com a oferta de Inspiração aberta, o duelo e o treino mostram só as duas respostas.
// Atacar, técnica ou Esconder por cima da oferta pediam outro d20 na mesma vez (treino) ou a faziam caducar (duelo).
const src = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
const pedaco = (de, ate) => src.slice(src.indexOf(de), src.indexOf(ate));
const atalhosDeTecnica = new Function(pedaco("  function atalhosDeTecnica(", "  window.rpgAtalhosDeTecnica") + "; return atalhosDeTecnica;")();

function rotulosDosAtalhos(eu, { emTreino = false } = {}) {
  const botoes = [];
  const lista = { replaceChildren() {}, append(botao) { botoes.push(botao.rotulo); } };
  const caixa = { hidden: true, querySelector: () => lista };
  const el = (_tag, props) => ({ ...props, setAttribute() {}, addEventListener() {}, append(span) { if (!this.rotulo) this.rotulo = span.textContent; } });
  const renderizar = new Function("$", "el", "treino", "ocupadoTreino", "jogarCarta", "atalhosDeTecnica",
    pedaco("  function renderizarAtalhosDuelo(", "  let posPartidaDoDuelo") + "; return renderizarAtalhosDuelo;")(
    () => caixa, el, () => emTreino, false, () => {}, atalhosDeTecnica);
  renderizar({ suaVez: true, estado: emTreino ? "ativa" : "ativo" }, eu, { nome: "Garran", ca: 13 });
  return botoes;
}

const TECNICAS = [{ nome: "Golpe de Brasa", contraAlvo: true, custoPe: 1 }];

for (const emTreino of [false, true]) {
  const modo = emTreino ? "treino" : "duelo";

  test(`${modo}: oferta aberta mostra só Rerrolar e Manter`, () => {
    const eu = { ofertaInspiracao: true, podeRerrolar: true, inspiracao: true, pe: 3, tecnicas: TECNICAS };
    assert.deepEqual(rotulosDosAtalhos(eu, { emTreino }), ["Rerrolar com Inspiração", "Manter o resultado"]);
  });

  test(`${modo}: sem oferta, os atalhos de ação voltam e não há Rerrolar`, () => {
    const eu = { ofertaInspiracao: false, podeRerrolar: false, inspiracao: true, pe: 3, tecnicas: TECNICAS };
    const rotulos = rotulosDosAtalhos(eu, { emTreino });
    assert.ok(rotulos.includes("Atacar Garran") && rotulos.includes("Golpe de Brasa") && rotulos.includes("Esconder-me"));
    assert.ok(!rotulos.includes("Rerrolar com Inspiração") && !rotulos.includes("Manter o resultado"));
  });
}
