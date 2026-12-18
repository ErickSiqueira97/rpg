// Fase 1d, cluster duelo e regras do motor: as regras puras da tela (custo da técnica e mesa de dados).
import { test } from "node:test";
import assert from "node:assert/strict";

const { textoDoCusto } = await import(new URL("../../static/tela-jogo.js", import.meta.url));

test("bug 6: o painel mostra o custo base e o que o herói paga, como o servidor manda", () => {
  assert.equal(textoDoCusto({ circulo: 1, custoPe: 1, custoBase: 2, custoTexto: "2 PE · você paga 1 PE (reserva marcial)" }),
    "2 PE · você paga 1 PE (reserva marcial)");
  assert.equal(textoDoCusto({ circulo: 2, custoPe: 3 }), "3 PE");
  assert.equal(textoDoCusto({ circulo: 0, custoPe: 0 }), "grátis (truque)");
});
