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

test("bug 4: o golpe do Ataque Extra traz o próprio resumo e a mesa o usa", async () => {
  const { resumoDoGolpe, explicaResumo, linhasDoResumo } = await import(new URL("../../static/mesa/mesa-jogo.js", import.meta.url));
  const resumo = { dados: [7], natural: 7, total: 12, cd: 16, alvo: "CA", resultado: "falha", modificadores: [{ rotulo: "Força", valor: 5 }] };
  const etapa = { grupos: [{ rotulo: "Seu 2º ataque (Ataque Extra)", resumo }], dados: [{ tipo: "d20", valor: 7 }] };
  assert.equal(resumoDoGolpe(etapa), resumo);
  assert.ok(explicaResumo(etapa, resumo));
  assert.ok(linhasDoResumo(resumo).includes("Resultado: Erro"));
  assert.equal(resumoDoGolpe({ grupos: [{ rotulo: "Seu ataque" }] }), null);
});

test("bug 5: a conta da mesa mostra a troca da Inspiração com a diferença", async () => {
  const { linhasDoResumo } = await import(new URL("../../static/mesa/mesa-jogo.js", import.meta.url));
  const linhas = linhasDoResumo({ dados: [7], natural: 7, total: 10, cd: 12, alvo: "CD", resultado: "falha",
    modificadores: [{ rotulo: "Agilidade", valor: 3 }], inspiracao: { antes: 2, depois: 7 } });
  assert.equal(linhas[0], "D20: 2 → 7 (+5), Inspiração Heroica");
  assert.ok(linhas.includes("Total: 10"));
});
