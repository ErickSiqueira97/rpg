// Auditoria de 17/12 (Fase 1d+1e): "Marcar pronto" ficava apagado enquanto a voz narrava, sem dizer por quê.
// Agora a voz não trava o botão; ele só espera enquanto o servidor narra a rodada, com o motivo no rótulo.
// static/grupo.js: estadoDoPronto(d) é pura; o teste a recorta da fonte.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/grupo.js", import.meta.url), "utf8");
const inicio = fonte.indexOf("  function estadoDoPronto(d) {");
const fim = fonte.indexOf("\n  }\n", inicio) + 4;
assert.ok(inicio > 0, "estadoDoPronto sumiu do grupo.js");
const estadoDoPronto = new Function(fonte.slice(inicio, fim) + "\nreturn estadoDoPronto;")();
const mesa = (extra) => ({ minhaAcao: { pronto: false }, narrando: false, limiteIa: null, ...extra });

test("com a voz lendo (o servidor já narrou), o pronto segue ativo", () => {
  assert.deepEqual(estadoDoPronto(mesa()), { habilitado: true, rotulo: "Marcar pronto", motivo: "" });
  assert.equal(estadoDoPronto(mesa({ minhaAcao: { pronto: true } })).rotulo, "Desmarcar pronto");
});

test("enquanto o mestre narra, o botão espera e diz por quê", () => {
  const e = estadoDoPronto(mesa({ narrando: true }));
  assert.equal(e.habilitado, false);
  assert.equal(e.rotulo, "Aguarde a cena");
  assert.match(e.motivo, /narrando a rodada.*assim que a cena chegar/);
});

test("sem turnos hoje: o botão fica apagado com o aviso do limite", () => {
  const e = estadoDoPronto(mesa({ limiteIa: { mensagem: "Você usou os 40 turnos de hoje." } }));
  assert.equal(e.habilitado, false);
  assert.equal(e.motivo, "Você usou os 40 turnos de hoje.");
});

test("a voz não mexe no formulário da mesa e o texto não trava durante a narração", () => {
  assert.doesNotMatch(fonte, /texto\.disabled = [^;]*d\.narrando/);
  const voz = readFileSync(new URL("../../static/voz.js", import.meta.url), "utf8");
  assert.doesNotMatch(voz, /grupo-pronto|grupo-acao/);
});
