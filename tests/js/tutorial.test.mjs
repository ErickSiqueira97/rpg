// Tutorial da primeira missão: qual dica aparece, uma por vez, e nunca de novo depois de vista.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { proximaDica, marcarVista, pular } = require("../../static/tutorial.js");

const DICAS = ["morte", "pocao", "dado", "pv", "tecnica", "sair"].map((id) => ({ id, titulo: id, texto: id }));
const novo = () => ({ ativo: true, vistas: [], dicas: DICAS });
const mundo = (extra = {}) => ({ vida: 12, vidaMax: 12, inimigos: [], ...extra });

test("nada aparece antes de o assunto acontecer", () => {
  assert.equal(proximaDica(novo(), mundo(), { turnosFeitos: 0 }), null);
});

test("cada assunto puxa a sua dica, na ordem de prioridade", () => {
  assert.equal(proximaDica(novo(), mundo(), { teveDado: true }).id, "dado");
  assert.equal(proximaDica(novo(), mundo({ vida: 9 })).id, "pv");
  assert.equal(proximaDica(novo(), mundo({ vida: 5 })).id, "pocao");
  assert.equal(proximaDica(novo(), mundo({ vida: 0 })).id, "morte");
  assert.equal(proximaDica(novo(), mundo({ inimigos: [{ nome: "Guardião", vida: 8, vidaMax: 8, ativo: true }] })).id, "tecnica");
  assert.equal(proximaDica(novo(), mundo(), { turnosFeitos: 1 }).id, "sair");
});

test("dica vista não volta e pular desliga todas", () => {
  let t = marcarVista(novo(), "dado");
  assert.equal(proximaDica(t, mundo(), { teveDado: true }), null);
  t = pular(t);
  assert.equal(proximaDica(t, mundo({ vida: 0 })), null);
});

test("tutorial desligado (jogador que já jogou) não mostra nada", () => {
  assert.equal(proximaDica({ ativo: false, vistas: [], dicas: [] }, mundo({ vida: 0 })), null);
});
