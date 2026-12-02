// Mesa no jogo: quais lances pedem clique e o que o resumo mostra.
import { test } from "node:test";
import assert from "node:assert/strict";
import { etapas, linhasDoResumo, explicaResumo, placarDoResumo } from "../../static/mesa/mesa-jogo.js";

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
    [false, "inimigo", [9, 3, 12]], // inimigos seguidos rolam juntos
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
    ["D20: 3 e 18 (vantagem) → 18", "Força: +3", "Proficiência: +2", "Total: 23", "CA: 15", "Resultado: Acerto", "Dano: 9"],
  );
  assert.equal(linhasDoResumo({ ...r, critico: true, alvo: "CA" }).at(-1), "Resultado: Crítico");
  assert.deepEqual(linhasDoResumo({ ...r, efeito: "cura" }), []);
  assert.deepEqual(linhasDoResumo(null), []);
});

test("placar destaca o número que decide e o veredito em palavra", () => {
  const r = { dados: [17], modo: "normal", natural: 17, total: 22, cd: 15, alvo: "CD", resultado: "sucesso", critico: false };
  assert.deepEqual(placarDoResumo(r), { numero: 22, contra: "contra CD 15", veredito: "Sucesso", tom: "sucesso", dano: "", d20: "d20 17" });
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
