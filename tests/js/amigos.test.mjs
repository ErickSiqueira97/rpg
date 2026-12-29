import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const ler = nome => readFileSync(new URL("../../static/" + nome, import.meta.url), "utf8");

test("Adicionar sem nome avisa, devolve o foco e não envia pedido", async () => {
  const input = ler("index.html").match(/<input id="amigos-nome"[^>]*>/)[0];
  assert.doesNotMatch(input, /\brequired\b/);
  let enviar, foco, aviso;
  let pedidos = 0;
  const campo = { focus() { foco = true; } };
  const elementos = {
    "#amigos-nome": campo,
    "#amigos-form": { addEventListener(tipo, fn) { if (tipo === "submit") enviar = fn; } },
    "#lobby": { hidden: true },
    "#tela-tab-amigos": { addEventListener() {} },
    "#amigos-ver-convites": { addEventListener() {} },
    "#campanha-rolando-voltar": { addEventListener() {} },
  };
  runInNewContext(ler("amigos.js"), {
    document: { querySelector: sel => elementos[sel], addEventListener() {} },
    window: {}, MutationObserver: class { observe() {} }, setInterval() {},
    say(texto) { aviso = texto; }, api() { pedidos++; },
  });
  for (const valor of ["", "   "]) {
    campo.value = valor;
    foco = false;
    aviso = "";
    await enviar({ preventDefault() {} });
    assert.match(aviso, /Digite o nome de usuário/);
    assert.ok(foco);
    assert.equal(pedidos, 0);
  }
});
