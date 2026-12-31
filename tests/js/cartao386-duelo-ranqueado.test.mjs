// Cartão 386 (auditoria 108, F10), R56: a tela do duelo ranqueado mostra a liga e os Fragmentos em jogo, não fala
// em "faixa de nível" e abre no topo (o cabeçalho era cortado pela borda de cima).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { criarDocumento } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
const html = readFileSync(new URL("../../static/index.html", import.meta.url), "utf8");
const funcao = (nome) => fonte.match(new RegExp("function " + nome + "\\([^]*?\\n  }"))[0];

function faixaDe(d, { treino = false } = {}) {
  const document = criarDocumento();
  const faixa = document.createElement("p");
  faixa.hidden = true;
  const $ = (sel) => (sel === "#duelo-liga" ? faixa : null);
  const render = new Function("document", "$", "treino", funcao("el") + "\n" + funcao("renderizarLigaEmJogo") + "\nreturn renderizarLigaEmJogo;")(
    document, $, () => treino);
  render(d);
  return faixa;
}

const EM_JOGO = { aberta: true, vale: true, liga: "recruta", posicaoNome: "Recruta da Guilda III", fragmentos: 1, fragmentosPorDivisao: 2,
  escudos: 0, vitoria: "+1 Fragmento e você sobe para Recruta da Guilda II", derrota: "o Recruta não perde Fragmento",
  texto: "Vitória: +1 Fragmento e você sobe para Recruta da Guilda II. Derrota: o Recruta não perde Fragmento." };

test("386 R56: a ranqueada em andamento mostra a posição, os Fragmentos e o que está em jogo", () => {
  const faixa = faixaDe({ tipo: "ranqueado", estado: "ativo", ligaEmJogo: EM_JOGO });
  assert.equal(faixa.hidden, false);
  assert.equal(faixa.dataset.vale, "true");
  assert.equal(faixa.querySelector(".duelo-liga-posicao").textContent, "Recruta da Guilda III · 1/2 Fragmentos");
  assert.equal(faixa.querySelector(".duelo-liga-jogo").textContent, EM_JOGO.texto);
});

test("386 R56: Lendas Vivas conta o total, e sem temporada só o aviso", () => {
  const lenda = faixaDe({ tipo: "ranqueado", estado: "ativo", ligaEmJogo: { ...EM_JOGO, posicaoNome: "Lendas Vivas", fragmentos: 1, fragmentosPorDivisao: null } });
  assert.equal(lenda.querySelector(".duelo-liga-posicao").textContent, "Lendas Vivas · 1 Fragmento");
  const fechada = faixaDe({ tipo: "ranqueado", estado: "ativo", ligaEmJogo: { aberta: false, texto: "A liga ainda não começou: este duelo conta só no ranking de Duelos." } });
  assert.equal(fechada.hidden, false);
  assert.equal(fechada.querySelector(".duelo-liga-posicao"), null);
  assert.equal(fechada.dataset.vale, "false");
});

test("386 R56: amistoso, treino e duelo encerrado não mostram a faixa", () => {
  assert.equal(faixaDe({ tipo: "amistoso", estado: "ativo", ligaEmJogo: null }).hidden, true);
  assert.equal(faixaDe({ tipo: "ranqueado", estado: "encerrado", ligaEmJogo: EM_JOGO }).hidden, true);
  assert.equal(faixaDe({ tipo: "ranqueado", estado: "ativo", ligaEmJogo: EM_JOGO }, { treino: true }).hidden, true);
});

test("386 R56: a linha da rodada não fala mais em faixa de nível", () => {
  const meta = new Function("RESULTADOS", funcao("metaDoDuelo") + "\nreturn metaDoDuelo;")({});
  assert.equal(meta({ tipo: "ranqueado", faixa: 5, rodada: 2, estado: "ativo" }), "Ranqueado · rodada 2");
  assert.doesNotMatch(fonte, /faixa de nível " \+/);
  assert.doesNotMatch(html, /ficha entra na faixa de nível/);
  assert.match(html, /<p id="duelo-meta"><\/p>\s*<p id="duelo-liga" class="duelo-liga" hidden><\/p>/);
});

test("386 R56: abrir o duelo começa no topo e o foco no log não arrasta a página", () => {
  const abrir = fonte.slice(fonte.indexOf("    modo = \"duelo\";"), fonte.indexOf("  // Cada nome é uma peça"));
  assert.match(abrir, /\$\("#duelo"\)\.hidden = false;\n\s*window\.scrollTo\(0, 0\);/);
  assert.match(abrir, /\$\("#duelo-log"\)\.focus\(\{ preventScroll: true \}\)/);
  const treino = funcao("abrirTreino");
  assert.match(treino, /window\.scrollTo\(0, 0\)/);
  assert.match(treino, /focus\(\{ preventScroll: true \}\)/);
  // A rolagem pendente da abertura rola só a crônica, sem scrollIntoView (que levava a página junto).
  const apresentar = funcao("apresentarDuelo");
  assert.match(apresentar, /rolarDentroDoLog\(host\)/);
  assert.doesNotMatch(apresentar, /scrollIntoView/);
});

test("386 R56: rolarDentroDoLog mexe só no scroll da crônica", () => {
  const log = { offsetTop: 100, scrollTop: 0, clientHeight: 200 };
  const rolar = new Function("$", funcao("rolarDentroDoLog") + "\nreturn rolarDentroDoLog;")(() => log);
  rolar({ offsetTop: 500, offsetHeight: 40 });
  assert.equal(log.scrollTop, 392);
  rolar({ offsetTop: 520, offsetHeight: 40 });  // já à vista: não mexe
  assert.equal(log.scrollTop, 392);
});
