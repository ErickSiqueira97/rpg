import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
const trecho = src.slice(src.indexOf("  function tempoRestante("), src.indexOf("  function renderizarPlacar("));

test("o relógio acompanha o prazo após suspensão e pede confirmação ao vencer", () => {
  let agora = 0, proximo, consultas = 0;
  const centro = { dataset: {}, append(_, tempo) { this.tempo = tempo; } };
  const mostrar = new Function("Date", "setTimeout", "el", "agendarEspera",
    "let relogio;" + trecho + "return mostrarPrazo;")(
    { now: () => agora }, (fn) => { proximo = fn; }, () => ({ setAttribute() {} }),
    (imediato) => { assert.equal(imediato, true); consultas++; });
  mostrar(centro, { prazo: 86400, suaVez: true });
  assert.equal(centro.tempo.textContent, "24:00:00");
  agora = 86399000;
  proximo();
  assert.equal(centro.tempo.textContent, "00:00:01");
  assert.equal(consultas, 0);
  agora += 5000;
  proximo();
  assert.equal(centro.tempo.textContent, "00:00:00");
  assert.equal(consultas, 1);
  mostrar(centro, { prazo: 86400, suaVez: false });
  assert.equal(consultas, 1);
});
