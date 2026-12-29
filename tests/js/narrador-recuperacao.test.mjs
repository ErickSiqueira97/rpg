// Cartão 290, parte 2 (absorve o 158): quando a tentativa que escrevia cai e o servidor tenta de novo (evento
// "troca" com "rascunho"), a tela NÃO mostra aviso como se fosse narração ("O narrador perdeu o fio e recomeça").
// Entra um estado próprio — pulso discreto + "O narrador está pensando…" — e a cena nova entra limpa no 1º token.
// Roda o código real: a função é recortada do static/app.js; o CSS é lido do static/gravura.css.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { criarDocumento } from "./dom-minimo.mjs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
const css = readFileSync(new URL("../../static/gravura.css", import.meta.url), "utf8");

function recortar(nome) {
  const inicio = fonte.indexOf("function " + nome + "(");
  assert.ok(inicio >= 0, nome + " existe no app.js");
  return fonte.slice(inicio, fonte.indexOf("\n}\n", inicio) + 2);
}

function carregar() {
  const document = criarDocumento();
  const codigo = "const TEXTO_RECUPERACAO = " + JSON.stringify("O narrador está pensando…") + ";\n" + recortar("mostrarRecuperacao");
  const mostrarRecuperacao = new Function("document", "console", codigo + "; return mostrarRecuperacao;")(document, { info() {} });
  return { document, mostrarRecuperacao };
}

function rascunhoNaTela(document) {
  const p = document.createElement("p");
  p.className = "narrador";
  p.dataset.provisorio = "true";
  p.setAttribute("aria-busy", "true");
  p.textContent = "A ponte range sob seus pés e o vento";
  return p;
}

test("o rascunho sai e entra o estado próprio: pulso + 'O narrador está pensando…'", () => {
  const { document, mostrarRecuperacao } = carregar();
  const atual = rascunhoNaTela(document);
  mostrarRecuperacao(atual);
  assert.equal(atual.className, "narrador-pensando", "nem .narrador (prosa) nem .narrando (espera comum)");
  assert.equal(atual.textContent, "O narrador está pensando…");
  const pulso = atual.children.find((n) => n.className === "pulso-narrador");
  assert.ok(pulso, "o indicador visual existe");
  assert.equal(pulso.getAttribute("aria-hidden"), "true", "o pulso é enfeite para o leitor de tela");
  assert.equal(atual.dataset.provisorio, undefined, "não herda a marca de rascunho");
  assert.equal(atual.getAttribute("aria-busy"), null);
});

test("um toque leva o pulso ao estado parado (toque pula)", () => {
  const { document, mostrarRecuperacao } = carregar();
  const atual = rascunhoNaTela(document);
  mostrarRecuperacao(atual);
  assert.equal("parado" in atual.dataset, false);
  document.dispatchEvent({ type: "pointerdown" });
  assert.equal("parado" in atual.dataset, true);
});

test("lerEventos: o rascunho descartado usa o estado novo e o aviso antigo não vai para a tela", () => {
  const ramo = fonte.slice(fonte.indexOf('event === "troca" && data.rascunho'), fonte.indexOf('} else if (event === "troca") {'));
  assert.match(ramo, /mostrarRecuperacao\(atual\)/);
  assert.doesNotMatch(ramo, /textContent\s*=/);
  assert.doesNotMatch(fonte, /textContent\s*=\s*"O narrador perdeu o fio/);
});

test("lerEventos: a cena nova entra limpa e nada promove o texto do estado a prosa", () => {
  const corpo = recortar("lerEventos");
  // 1º token da nova tentativa: o parágrafo deixa de ser status, zera e recomeça como prosa.
  assert.match(corpo, /event === "token"\) \{\s*if \(atual\.className !== "narrador"\) \{\s*atual\.className = "narrador";\s*atual\.textContent = "";/);
  // "pensando" só mexe na espera comum (.narrando), nunca no estado de recuperação.
  assert.match(corpo, /event === "pensando"\) \{[^}]*if \(atual\.className === "narrando"\)/);
  // "done" sem narrativa não vira "O narrador está pensando…" em prosa.
  assert.match(corpo, /const textoFinal = data\.narrativa \|\| \(atual\.className === "narrador" \? atual\.textContent : ""\);/);
  // "troca" com o texto final, chegando sem token depois da recuperação: vira prosa, não status.
  assert.match(corpo, /event === "troca"\) \{\s*(?:\/\/[^\n]*\n\s*)*atual\.className = "narrador";/);
});

// --- CSS: estado plano, lei da animação da casa.
function regras(seletor) {
  return [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([, s]) => s.includes(seletor)).map(([, s, corpo]) => ({ s: s.trim(), corpo }));
}

test("CSS: o estado é plano (Regra 10) — sem borda, fundo ou sombra na linha", () => {
  const linha = regras(".narrador-pensando").filter((r) => !r.s.includes(".pulso-narrador"));
  assert.ok(linha.length, "a linha tem estilo próprio");
  for (const r of linha) assert.doesNotMatch(r.corpo, /border|background|box-shadow|outline/, r.s);
});

test("CSS: o pulso anima só opacity/transform, só sem movimento reduzido, e para com o toque", () => {
  const blocoAnimado = css.match(/@media \(prefers-reduced-motion: no-preference\) \{\s*[^@]*?\.pulso-narrador[^}]*animation:[^}]*\}\s*\}/);
  assert.ok(blocoAnimado, "a animação do pulso mora dentro de prefers-reduced-motion: no-preference");
  assert.match(blocoAnimado[0], /:not\(\[data-parado\]\)/, "o toque leva ao estado parado");
  const quadros = css.match(/@keyframes pulso-narrador \{([\s\S]*?)\}\s*\}/);
  assert.ok(quadros, "@keyframes pulso-narrador existe");
  const propriedades = [...quadros[1].matchAll(/([a-z-]+)\s*:/g)].map((m) => m[1]);
  assert.ok(propriedades.length);
  for (const p of propriedades) assert.ok(["opacity", "transform"].includes(p), "só transform/opacity: " + p);
});

test("CSS: o estado não herda o '…' animado da espera comum (o texto já traz as reticências)", () => {
  assert.doesNotMatch(css, /\.narrador-pensando::after/);
});
