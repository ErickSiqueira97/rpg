// Fase 0 (Plano Master, 19/12) — o dado como peça única.
// Playtest de 19/12: cada resultado aparecia 3 vezes (a faixa do passo, o destaque sobre a mesa e o
// cartão, mais a linha "Resultado do motor" no registro), o número grande era o total (ambíguo) e a
// animação travou 2 vezes. Agora: a face do dado é o número grande, o total fica ao lado sem se
// repetir, o resultado aparece num lugar por vez e a animação tem teto.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

globalThis.document = criarDocumento();
// O painel rola até o botão e mede o HUD: no Node não há layout, então isso não faz nada.
Elemento.prototype.scrollIntoView ??= function () {};
Elemento.prototype.getBoundingClientRect ??= () => ({ top: 0, bottom: 0, height: 0, width: 0 });
const { jogarPedido, placarDoResumo, placarDoInimigo, detalheDoResumo, somaAoLado, comTeto } = await import("../../static/mesa/mesa-jogo.js");

const ataque = {
  grupos: [
    { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", dados: [{ tipo: "d20", valor: 14 }] },
    { rotulo: "Ataque de Goblin", quem: "inimigo", lado: "inimigo", acao: "g", dados: [{ tipo: "d20", valor: 9 }], ataque: { usado: 9, mod: 3, total: 12, ca: 14, resultado: "erro" } },
  ],
  resumo: {
    tipo: "ataque", dados: [14], modo: "normal", natural: 14, total: 19, cd: 15, alvo: "CA", resultado: "sucesso", critico: false, dano: 9,
    modificadores: [{ rotulo: "Força", valor: 3 }, { rotulo: "Proficiência", valor: 2 }],
  },
};

const textos = (no) => no.children.map((c) => c.textContent);
const visivel = (item) => !item.className.split(/\s+/).includes("mesa-placar-espera");

test("o número grande é a face do dado; o total fica ao lado, uma vez", () => {
  const p = placarDoResumo(ataque.resumo);
  assert.equal(p.face, 14);
  assert.equal(p.numero, 19);
  assert.equal(somaAoLado(p, "14 + 5 = 19"), "14 + 5 = 19");
  // Sem a conta fechada, o total aparece como total (nunca recalculado aqui).
  assert.equal(somaAoLado(p, ""), "Total 19");
  // Sem modificador, a face já é o total: nada ao lado.
  assert.equal(somaAoLado({ face: 12, numero: 12 }, "12"), "");
  assert.equal(placarDoInimigo(ataque.grupos[1]).face, 9);
});

test("o cartão não repete o resultado: só de onde vem o bônus", () => {
  assert.equal(detalheDoResumo(ataque.resumo), "Força +3 · Proficiência +2");
  assert.equal(detalheDoResumo({ ...ataque.resumo, dados: [3, 14], modo: "vantagem" }), "d20 3 e 14 (vantagem) · Força +3 · Proficiência +2");
  for (const repetido of ["Total", "CA", "Resultado", "19"]) assert.ok(!detalheDoResumo(ataque.resumo).includes(repetido), repetido);
  assert.equal(detalheDoResumo({ ...ataque.resumo, efeito: "cura" }), "");
});

test("durante o lance o resultado aparece num lugar só; no fim, só no cartão", async () => {
  const host = document.createElement("div");
  const vistas = [];
  let area = null;
  const conferir = () => {
    const caixa = host.querySelector(".mesa-jogo");
    const destaque = area && area.querySelector(".mesa-destaque");
    const itens = caixa.querySelector(".mesa-jogo-lista").children.filter((c) => c.className.includes("mesa-jogo-placar-item"));
    const faixa = caixa.querySelector(".mesa-faixa");
    vistas.push({
      destaque: destaque ? textos(destaque) : null,
      // O item do resultado que está no destaque é o último do cartão: ele espera fora da vista.
      ultimoVisivel: itens.length ? visivel(itens.at(-1)) : false,
      faixa: faixa ? faixa.textContent : "",
    });
  };
  const abrirMesa = async (a) => { area = a; return { modo: "falsa", lancar: async () => {}, pular: () => {}, limpar: () => {}, fechar: () => {} }; };
  // pausas > 0: o destaque fica à vista por um instante, e conferimos a tela nesse instante.
  const espiar = setInterval(conferir, 1);
  try {
    await jogarPedido(host, ataque, { abrirMesa, semClique: true, ritmo: "rapido", pausas: { passo: 15, veredito: 0, destaque: 15 } });
  } finally {
    clearInterval(espiar);
  }
  const comDestaque = vistas.filter((v) => v.destaque);
  assert.ok(comDestaque.length, "o destaque apareceu");
  for (const v of comDestaque) {
    // Destaque à vista: o item do cartão com o mesmo resultado não aparece, e a faixa não repete o total.
    assert.equal(v.ultimoVisivel, false, JSON.stringify(v));
    assert.ok(!/→/.test(v.faixa), `faixa repetiu o resultado: ${v.faixa}`);
  }
  const meu = comDestaque.find((v) => v.destaque[0] === "14");
  assert.ok(meu, "o seu destaque abre com a face 14");
  assert.deepEqual(meu.destaque.slice(0, 4), ["14", "14 + 5 = 19", "contra a defesa 15", "Acerto"]);
  // Fim da cena: a mesa sai e os dois itens ficam no cartão, visíveis, com a face grande.
  const itens = host.querySelector(".mesa-jogo-lista").children.filter((c) => c.className.includes("mesa-jogo-placar-item"));
  assert.equal(itens.length, 2);
  assert.ok(itens.every(visivel));
  assert.equal(itens[0].querySelector(".mesa-placar-numero").textContent, "14");
  assert.equal(itens[0].querySelector(".mesa-placar-conta").textContent, "Força +3 · Proficiência +2");
  assert.equal(itens[1].querySelector(".mesa-placar-numero").textContent, "9");
  // "Lançar o d20" não fica à vista depois do lance.
  assert.equal(host.querySelector(".mesa-jogo-lancar"), null);
});

// Cartão 330 (playtest do Quati, 29/12): "Teste de Atletismo" aparecia duas vezes no cartão final, no título e no
// rótulo do seu resultado logo abaixo. O título fica; o rótulo de quem rolou só aparece quando é outro (o inimigo).
test("o cartão final diz o nome do teste uma vez só", async () => {
  const abrirMesa = async () => ({ modo: "falsa", lancar: async () => {}, pular: () => {}, limpar: () => {}, fechar: () => {} });
  const contar = (no, texto) => (no.children.length ? no.children.reduce((s, c) => s + contar(c, texto), 0) : Number(no.textContent === texto));
  const teste = {
    grupos: [{ rotulo: "Teste de Atletismo", quem: "jogador", lado: "jogador", dados: [{ tipo: "d20", valor: 12 }] }],
    resumo: { tipo: "teste", dados: [12], modo: "normal", natural: 12, total: 15, cd: 13, resultado: "sucesso", modificadores: [{ rotulo: "Força", valor: 3 }] },
  };
  const host = document.createElement("div");
  await jogarPedido(host, teste, { abrirMesa, semClique: true, ritmo: "rapido", pausas: { passo: 0, veredito: 0, destaque: 0 } });
  assert.equal(contar(host, "Teste de Atletismo"), 1);
  // Com o ataque do inimigo depois, o rótulo dele continua (é outro nome); o seu ("Seu ataque") vai só no título.
  const host2 = document.createElement("div");
  await jogarPedido(host2, ataque, { abrirMesa, semClique: true, ritmo: "rapido", pausas: { passo: 0, veredito: 0, destaque: 0 } });
  assert.equal(contar(host2, "Seu ataque"), 1);
  assert.equal(contar(host2, "Ataque de Goblin"), 1);
});

test("a animação nunca prende: passado o teto, o lance é encerrado como no Pular", async () => {
  let pulou = 0;
  const preso = new Promise(() => {});
  const t0 = Date.now();
  assert.equal(await comTeto(preso, () => { pulou += 1; }, 30), true);
  assert.equal(pulou, 1);
  assert.ok(Date.now() - t0 < 2000);
  assert.equal(await comTeto(Promise.resolve(), () => { pulou += 1; }, 30), false);
  assert.equal(pulou, 1);
});

test("a linha do motor da sua rolagem sai do registro quando a mesa já mostrou", () => {
  const app = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
  const ini = app.indexOf("const LINHA_ATAQUE");
  const rx = eval(app.slice(app.indexOf("=", ini) + 1, app.indexOf(";\n", ini)));
  assert.ok(rx.test("⚔️ Ataque: 14 + 5 = 19 vs CA 15 — acerto · dano 1d8 + 3 = 9 cortante"));
  assert.ok(rx.test("⚔️ 2º ataque: 3 + 5 = 8 vs CA 15 — erro"));
  assert.ok(rx.test("⚔️ Ataque: 20 natural — crítico · dano 2d8 + 3 = 14 cortante"));
  assert.ok(!rx.test("⚔️ Você inicia o combate contra Goblin."));
  assert.match(app, /resumo\.tipo === "teste" \|\| resumo\.tipo === "ataque"/);
});

test("a mesa no turno não é caixa dentro de caixa", () => {
  const css = readFileSync(new URL("../../static/mesa/mesa.css", import.meta.url), "utf8");
  const bloco = css.slice(css.indexOf(".mesa-jogo {"), css.indexOf("}", css.indexOf(".mesa-jogo {")));
  assert.match(bloco, /border: 0;/);
  assert.match(bloco, /background: none;/);
  const selo = css.slice(css.indexOf(".mesa-destaque-selo {"), css.indexOf("}", css.indexOf(".mesa-destaque-selo {")));
  assert.match(selo, /border: 0;/);
});
