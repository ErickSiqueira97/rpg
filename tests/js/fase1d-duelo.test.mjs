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

test("bug 12: a mesa rotula pelo efeito do motor e mostra um número só (dano, cura, PV temporários)", async () => {
  const { partesDoDano, linhaDoDano, rotuloDoEfeito } = await import(new URL("../../static/mesa/mesa-jogo.js", import.meta.url));
  const temp = { rotulo: "Seus PV temporários", dados: [{ tipo: "d4", valor: 3 }, { tipo: "d4", valor: 4 }],
    danoConta: { mod: 4, bruto: 11, final: 11, tipo: "PV temporários", efeito: "temporario" } };
  assert.equal(partesDoDano(temp).resultado, "11 PV temporários");
  assert.doesNotMatch(linhaDoDano(temp), /dano/);
  const cura = { rotulo: "Sua cura", dados: [{ tipo: "d6", valor: 2 }, { tipo: "d6", valor: 2 }],
    danoConta: { mod: 3, bruto: 7, final: 7, tipo: "PV de cura", efeito: "cura" }, pv: { antes: 5, depois: 12 } };
  assert.equal(linhaDoDano(cura), "2d6 + 3 → 7 PV de cura · PV 5 → 12");
  const golpe = { dados: [{ tipo: "d6", valor: 5 }], danoConta: { mod: 2, bruto: 7, final: 7, tipo: "cortante" } };
  assert.equal(partesDoDano(golpe).resultado, "7 de dano");
  assert.equal(rotuloDoEfeito("dano", 3), "3 de dano");
});

test("bug 13: o resumo da mesa mostra a perícia rolada e a fonte de toda vantagem e desvantagem", async () => {
  const { linhasDoResumo, linhasDosLados } = await import(new URL("../../static/mesa/mesa-jogo.js", import.meta.url));
  const r = { dados: [4, 15], modo: "desvantagem", natural: 4, total: 5, cd: 12, alvo: "CD", resultado: "falha",
    modificadores: [{ rotulo: "Intuição (Percepção)", valor: 1 }], lados: [{ lado: "desvantagem", fonte: "envenenado" }] };
  const linhas = linhasDoResumo(r);
  assert.ok(linhas.includes("Intuição (Percepção): +1"));
  assert.ok(linhas.includes("Desvantagem: envenenado"));
  assert.deepEqual(linhasDosLados({ lados: [{ lado: "vantagem", fonte: "o alvo é amigável" }, { lado: "desvantagem", fonte: "envenenado" }] }),
    ["Vantagem: o alvo é amigável", "Desvantagem: envenenado", "Vantagem e desvantagem se anulam: um d20 só"]);
});
