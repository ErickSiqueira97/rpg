// Etapa 4: mesas com textura só na mesa de verdade, peso por mesa e "Rolar para testar".
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";
import { pedidoDeExemplo, pesoExtra, PESO_EXTRA_KB } from "../../static/mesa/colecao.js";
import { momentoDoResumo } from "../../static/mesa/mesa-jogo.js";

const css = readFileSync(new URL("../../static/mesa/mesa.css", import.meta.url), "utf8");

test("textura de mesa só em regra com [data-textura] (a miniatura da loja não baixa nada)", () => {
  const regras = css.split("}").filter((r) => r.includes("/static/mesa/recursos/"));
  assert.ok(regras.length >= 5);
  for (const r of regras) assert.match(r.split("{")[0], /\[data-textura\]/, r.slice(0, 80));
});

test("peso anunciado na loja bate com o arquivo de cada mesa", () => {
  const arquivo = (nome) => Math.round(statSync(new URL(`../../static/mesa/recursos/texturas/${nome}`, import.meta.url)).size / 1000);
  const usa = (tab) => {
    const regra = css.split("}").find((r) => r.includes(`[data-textura][data-tabuleiro="${tab}"] {`));
    const m = regra && regra.match(/texturas\/([\w-]+\.jpg)/);
    return m ? arquivo(m[1]) : 0;
  };
  for (const [tab, kb] of Object.entries(PESO_EXTRA_KB.tabuleiro)) assert.ok(Math.abs(usa(tab) - kb) <= 1, `${tab}: ${usa(tab)} vs ${kb}`);
  assert.equal(pesoExtra("tabuleiro", "carta"), 0);
  assert.equal(pesoExtra("efeito", "aurea"), 0);
});

test("Rolar para testar alterna exemplo comum, crítico e falha crítica, sem mudar o formato", () => {
  assert.equal(momentoDoResumo(pedidoDeExemplo("tabuleiro", 14).resumo), null);
  assert.equal(momentoDoResumo(pedidoDeExemplo("tabuleiro", 20).resumo), "critico");
  const falha = pedidoDeExemplo("tabuleiro", 1);
  assert.equal(momentoDoResumo(falha.resumo), "falha");
  assert.equal(falha.resumo.resultado, "falha");
  assert.equal(falha.resumo.dano, undefined);
  assert.ok(!falha.grupos.some((g) => g.rotulo === "Seu dano"));
  assert.equal(pedidoDeExemplo("efeito").resumo.natural, 20);
});
