// Mesa no jogo: quais lances pedem clique e o que o resumo mostra.
import { test } from "node:test";
import assert from "node:assert/strict";
import { etapas, linhasDoResumo, explicaResumo, placarDoResumo, formulaDaEtapa, somaDoResumo, valorDoGrupo, ritmoValido, textoDoPsiquico, linhaDoDano } from "../../static/mesa/mesa-jogo.js";

const ataque = [
  { rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 17 }] },
  { rotulo: "Dano", quem: "jogador", dados: [{ tipo: "d8", valor: 6 }] },
  { rotulo: "Ataque inimigo", quem: "inimigo", dados: [{ tipo: "d20", valor: 9 }] },
  { rotulo: "Dano inimigo", quem: "inimigo", dados: [{ tipo: "d6", valor: 3 }] },
  { rotulo: "Ataque inimigo", quem: "inimigo", dados: [{ tipo: "d20", valor: 12 }] },
];

test("só o d20 do jogador pede clique; dano e inimigos rolam sozinhos", () => {
  const e = etapas(ataque);
  assert.deepEqual(e.map((x) => [x.clicar, x.quem, x.dados.map((d) => d.valor)]), [
    [true, "jogador", [17]],
    [false, "jogador", [6]],
    [false, "inimigo", [9]], // sem "acao" do servidor: um passo por grupo do inimigo
    [false, "inimigo", [3]],
    [false, "inimigo", [12]],
  ]);
});

test("com 'acao' do servidor, ataque e dano do mesmo golpe inimigo viram um passo; outro golpe, outro passo", () => {
  const e = etapas([
    { rotulo: "Ataque de Goblin", quem: "inimigo", acao: "a1", dados: [{ tipo: "d20", valor: 9 }] },
    { rotulo: "Dano de Goblin", quem: "inimigo", acao: "a1", dados: [{ tipo: "d6", valor: 3 }] },
    { rotulo: "Ataque de Lobo", quem: "inimigo", acao: "a2", dados: [{ tipo: "d20", valor: 12 }] },
    { rotulo: "Dano de Lobo", quem: "inimigo", acao: "a2", dados: [{ tipo: "d4", valor: 2 }] },
  ]);
  assert.deepEqual(e.map((x) => x.grupos.map((g) => g.rotulo)), [
    ["Ataque de Goblin", "Dano de Goblin"], ["Ataque de Lobo", "Dano de Lobo"],
  ]);
});

test("cada golpe do jogador pede o seu clique; vantagem rola os dois d20 juntos", () => {
  const e = etapas([
    { rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 4 }, { tipo: "d20", valor: 15 }] },
    { rotulo: "Dano", quem: "jogador", dados: [{ tipo: "d6", valor: 2 }] },
    { rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 11 }] },
  ]);
  assert.deepEqual(e.map((x) => [x.clicar, x.dados.length]), [[true, 2], [false, 1], [true, 1]]);
});

test("perigo e poção não pedem clique", () => {
  const e = etapas([
    { rotulo: "Perigo", quem: "perigo", dados: [{ tipo: "d6", valor: 4 }] },
    { rotulo: "Poção", quem: "jogador", dados: [{ tipo: "d4", valor: 2 }, { tipo: "d4", valor: 3 }] },
  ]);
  assert.ok(e.every((x) => !x.clicar));
});

test("um lance automático nunca passa de 12 dados", () => {
  const muitos = Array.from({ length: 5 }, () => ({ rotulo: "Dano inimigo", quem: "inimigo", dados: Array.from({ length: 5 }, () => ({ tipo: "d6", valor: 1 })) }));
  assert.ok(etapas(muitos).every((x) => x.dados.length <= 12));
});

test("resumo usa só os números do motor", () => {
  const r = {
    tipo: "teste", rotulo: "Atletismo", dados: [17], modo: "normal", natural: 17, total: 22, cd: 15, alvo: "CD",
    resultado: "sucesso", critico: false,
    modificadores: [{ rotulo: "Força", valor: 3 }, { rotulo: "Proficiência", valor: 2 }],
  };
  assert.deepEqual(linhasDoResumo(r), ["D20: 17", "Força: +3", "Proficiência: +2", "Total: 22", "CD: 15", "Resultado: Sucesso"]);
  assert.deepEqual(
    linhasDoResumo({ ...r, tipo: "ataque", alvo: "CA", dados: [3, 18], modo: "vantagem", natural: 18, total: 23, critico: false, dano: 9 }),
    ["D20: 3 e 18 (vantagem) → 18", "Força: +3", "Proficiência: +2", "Total: 23", "Defesa: 15", "Resultado: Acerto", "Dano: 9"],
  );
  assert.equal(linhasDoResumo({ ...r, critico: true, alvo: "CA" }).at(-1), "Resultado: Crítico");
  assert.deepEqual(linhasDoResumo({ ...r, efeito: "cura" }), []);
  assert.deepEqual(linhasDoResumo(null), []);
});

test("placar destaca o número que decide e o veredito em palavra", () => {
  const r = { dados: [17], modo: "normal", natural: 17, total: 22, cd: 15, alvo: "CD", resultado: "sucesso", critico: false };
  // Fase 0 (dado peça única): o placar leva também a face do dado, que é o número grande.
  assert.deepEqual(placarDoResumo(r), { numero: 22, face: 17, contra: "contra CD 15", veredito: "Sucesso", tom: "sucesso", dano: "", d20: "d20 17" });
  const ataque = placarDoResumo({ ...r, alvo: "CA", resultado: "falha", total: 9, cd: 12 });
  assert.equal(ataque.veredito, "Erro");
  assert.equal(ataque.tom, "falha");
  const critico = placarDoResumo({ ...r, alvo: "CA", critico: true, dano: 14 });
  assert.equal(critico.veredito, "Crítico");
  assert.equal(critico.dano, "Dano 14");
  assert.equal(placarDoResumo({ ...r, efeito: "cura" }), null);
  assert.equal(placarDoResumo(null), null);
});

test("o resumo explica o grupo cujo d20 bate com o do motor", () => {
  const resumo = { dados: [3, 18] };
  assert.equal(explicaResumo({ dados: [{ valor: 3 }, { valor: 18 }] }, resumo), true);
  assert.equal(explicaResumo({ dados: [{ valor: 18 }] }, resumo), false);
  assert.equal(explicaResumo({ dados: [{ valor: 3 }] }, null), false);
});

test("iniciativa nunca junta num lance só: cada lado rola o seu dado, com a sua cor", () => {
  const e = etapas([
    { rotulo: "Sua iniciativa", quem: "iniciativa", lado: "jogador", dados: [{ tipo: "d20", valor: 16 }] },
    { rotulo: "Iniciativa de Lobo", quem: "iniciativa", lado: "inimigo", dados: [{ tipo: "d20", valor: 17 }] },
    { rotulo: "Iniciativa de Corvo", quem: "iniciativa", lado: "inimigo", dados: [{ tipo: "d20", valor: 3 }] },
    { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", dados: [{ tipo: "d20", valor: 12 }] },
  ]);
  assert.deepEqual(e.map((x) => [x.iniciativa, x.clicar, x.dados.map((d) => `${d.valor}:${d.lado}`)]), [
    [true, false, ["16:jogador"]],
    [true, false, ["17:inimigo"]],
    [true, false, ["3:inimigo"]],
    [false, true, ["12:jogador"]],
  ]);
});

test("fórmula do passo: modificador do motor no d20 explicado; dados agrupados nos outros", () => {
  const resumo = { dados: [17], modo: "normal", natural: 17, total: 22, modificadores: [{ valor: 3 }, { valor: 2 }] };
  const [d20] = etapas([{ rotulo: "Seu ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 17 }] }]);
  assert.equal(formulaDaEtapa(d20, resumo), "d20 + 5");
  assert.equal(formulaDaEtapa(d20, { ...resumo, modificadores: [{ valor: -1 }], total: 16 }), "d20 − 1");
  assert.equal(formulaDaEtapa(d20, null), "d20");
  const [vant] = etapas([{ rotulo: "Seu ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 4 }, { tipo: "d20", valor: 15 }] }]);
  assert.equal(formulaDaEtapa(vant, { ...resumo, dados: [4, 15], modo: "vantagem", natural: 15, total: 20 }), "2d20 (vantagem) + 5");
  const [dano] = etapas([{ rotulo: "Dano", quem: "inimigo", dados: [{ tipo: "d6", valor: 1 }, { tipo: "d6", valor: 2 }, { tipo: "d8", valor: 3 }] }]);
  assert.equal(formulaDaEtapa(dano, resumo), "2d6 + 1d8");
});

test("soma do resultado só aparece quando a conta do motor fecha", () => {
  const r = { natural: 17, dados: [17], total: 22, modificadores: [{ valor: 3 }, { valor: 2 }] };
  assert.equal(somaDoResumo(r), "17 + 5 = 22");
  assert.equal(somaDoResumo({ ...r, modificadores: [{ valor: -2 }], total: 15 }), "17 − 2 = 15");
  assert.equal(somaDoResumo({ ...r, total: 30 }), "", "não inventa conta que o motor não mandou");
  assert.equal(somaDoResumo({ ...r, efeito: "cura" }), "");
  assert.equal(somaDoResumo(null), "");
});

test("valor do grupo usa a conta do servidor quando existe", () => {
  assert.equal(valorDoGrupo({ dados: [{ valor: 4 }, { valor: 2 }] }), "4 + 2");
  assert.equal(valorDoGrupo({ dados: [{ valor: 1 }], conta: "D6 1 + modificador 2 = 3" }), "D6 1 + modificador 2 = 3");
  assert.equal(ritmoValido("rapido"), "rapido");
  assert.equal(ritmoValido("turbo"), "normal");
});

test("prévia da loja: exemplo fixo no formato do servidor, tocado pela mesma sequência", async () => {
  const { pedidoDeExemplo } = await import("../../static/mesa/colecao.js");
  const p = pedidoDeExemplo("aparencia");
  const e = etapas(p.grupos);
  assert.deepEqual(e.map((x) => [x.quem, x.iniciativa, x.clicar]), [
    ["iniciativa", true, false], ["iniciativa", true, false], ["jogador", false, true], ["jogador", false, false],
  ]);
  assert.ok(explicaResumo(e[2], p.resumo));
  assert.equal(somaDoResumo(p.resumo), "14 + 5 = 19");
  const efeito = pedidoDeExemplo("efeito");
  assert.equal(efeito.resumo.natural, 20);
  assert.equal(placarDoResumo(efeito.resumo).veredito, "Crítico");
});

test("1 natural de Rancor: o resumo e o placar mostram o dano psíquico do servidor", () => {
  const ataque = { tipo: "tecnica", dados: [1], modo: "normal", natural: 1, total: 5, cd: 12, alvo: "CA", resultado: "falha", critico: false, psiquico: 4 };
  assert.equal(textoDoPsiquico(ataque), "1 natural! -4 de dano psíquico");
  assert.equal(linhasDoResumo(ataque).at(-1), "1 natural! -4 de dano psíquico");
  assert.equal(placarDoResumo(ataque).psiquico, "1 natural! -4 de dano psíquico");
  // Utilidade, cura e vigor não têm conta de d20, mas o recuo aparece.
  const utilidade = { tipo: "tecnica", dados: [1], modo: "normal", natural: 1, efeito: "utilidade", psiquico: 6 };
  assert.deepEqual(linhasDoResumo(utilidade), ["D20: 1", "1 natural! -6 de dano psíquico"]);
  // Sem recuo, nada muda.
  assert.equal(textoDoPsiquico({ natural: 1 }), "");
  assert.equal("psiquico" in placarDoResumo({ ...ataque, psiquico: undefined }), false);
  // O dado do recuo na mesa: conta do servidor e os PV.
  const recuo = { rotulo: "Recuo de Rancor", dados: [{ tipo: "d6", valor: 4 }], danoConta: { mod: 0, bruto: 4, final: 4, tipo: "psíquico" }, pv: { antes: 20, depois: 16 } };
  assert.equal(linhaDoDano(recuo), "1d6 → 4 de dano · PV 20 → 16");
});

test("recuo de Rancor fora de combate: o texto diz que o herói fica com 1 PV", () => {
  const base = { tipo: "tecnica", dados: [1], modo: "normal", natural: 1, efeito: "utilidade" };
  assert.equal(textoDoPsiquico({ ...base, psiquico: 2, psiquicoD6: 6, psiquicoPoupado: true }), "1 natural! -2 de dano psíquico (fica com 1 PV)");
  assert.equal(textoDoPsiquico({ ...base, psiquico: 0, psiquicoD6: 4, psiquicoPoupado: true }), "1 natural! Sem dano psíquico: fora de combate o recuo não derruba");
  assert.deepEqual(linhasDoResumo({ ...base, psiquico: 0, psiquicoD6: 4, psiquicoPoupado: true }).length, 2);
});
