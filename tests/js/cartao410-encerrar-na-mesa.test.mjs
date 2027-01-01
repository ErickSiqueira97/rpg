// Cartão 410: na mesa, o chip "Encerrar a missão agora" do desfecho chamava o "Encerrar para todos" (#grupo-encerrar),
// que fecha a partida SEM recompensa (e, para o convidado, abria a confirmação de uma ação que não é dele). O chip é a
// decisão final: na mesa ele escreve a frase de encerrar no campo, como toda saída (cartão 327), e vale no Agir.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { opcoesDaCena } from "../../static/missao-tela.js";

const fonte = readFileSync(new URL("../../static/grupo.js", import.meta.url), "utf8");
const inicio = fonte.indexOf("  function eventosDaTela() {");
const fim = fonte.indexOf("\n  }\n", inicio);
const eventos = fonte.slice(inicio, fim);

test("o encerrar do desfecho na mesa escreve a frase no campo e não aciona o Encerrar para todos", () => {
  assert.ok(inicio > 0, "eventosDaTela sumiu do grupo.js");
  const linha = eventos.split("\n").find((l) => /^\s+encerrar:/.test(l));
  assert.ok(linha, "o evento encerrar sumiu");
  assert.doesNotMatch(linha, /grupo-encerrar/);
  assert.match(linha, /escreverNoCampo\(window\.rpgDesfecho\.TEXTO_ENCERRAR\)/);
  // O Encerrar para todos segue no próprio botão da sala.
  assert.match(eventos, /encerrarParaTodos: \(\) => \$\("#grupo-encerrar"\)\.click\(\)/);
});

test("na sala, as saídas da decisão final e o encerrar aparecem como no solo", async () => {
  globalThis.window = globalThis.window || globalThis;
  await import("../../static/desfecho.js");
  const mundo = { objetivoStatus: "ativa", inimigos: [], decisaoFinal: { ativa: true, podeEncerrar: true,
    opcoes: [{ rotulo: "Acorrentá-lo com a própria corrente", texto: "Decido: acorrentá-lo com a própria corrente." }] } };
  const presenca = { votacao: null, pronto: { marcado: false } };
  const { opcoes } = opcoesDaCena(mundo, { desfecho: globalThis.rpgDesfecho, presenca });
  assert.deepEqual(opcoes.filter((o) => o.desfecho).map((o) => o.rotulo), ["Acorrentá-lo com a própria corrente"]);
  assert.ok(opcoes.some((o) => o.tipo === "encerrar"));
  assert.equal(globalThis.rpgDesfecho.TEXTO_ENCERRAR, "Dou por encerrada a missão e sigo com a decisão que já tomei.");
});
