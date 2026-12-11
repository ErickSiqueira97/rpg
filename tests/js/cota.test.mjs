// Reteste do #135: o chip ⌛ e a confirmação de "Preparar e iniciar" mostram o limite que acaba primeiro,
// o do plano ou o de turnos com narrador (NARRADOR_TURNOS_IA_DIA). static/cota.js.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const cota = () => montarTela(require, ["../../static/cota.js"]).window.rpgCota;

test("plano ilimitado com limite de narrador: o chip mostra usados/limite, não ∞", () => {
  const c = cota();
  const v = c.visivel({ usados: 12, limite: null, turnosIa: 12, turnosIaLimite: 40 });
  assert.deepEqual(v, { usados: 12, limite: 40, narrador: true });
  assert.equal(c.valorChip(v), "12/40");
  assert.equal(c.textoTurnos(v), "turnos com narrador hoje 12/40");
  assert.equal(c.textoConfirmacao(v), " Restam 28 de 40 turnos com narrador hoje.");
});

test("sem nenhum limite (admin, conta de teste): ∞ e nada na confirmação", () => {
  const c = cota();
  const v = c.visivel({ usados: 3, limite: null, turnosIa: null, turnosIaLimite: null });
  assert.equal(v, null);
  assert.equal(c.valorChip(v), "∞");
  assert.equal(c.textoTurnos(v), "turnos ilimitados hoje");
  assert.equal(c.textoConfirmacao(v), "");
  assert.equal(c.esgotado(v), false);
});

test("com os dois limites, mostra o de menor restante", () => {
  const c = cota();
  // Plano: restam 2 (8/10). Narrador: restam 30 (10/40). Acaba primeiro o plano.
  const plano = c.visivel({ usados: 8, limite: 10, turnosIa: 10, turnosIaLimite: 40 });
  assert.deepEqual(plano, { usados: 8, limite: 10, narrador: false });
  assert.equal(c.textoTurnos(plano), "turnos hoje 8/10");
  assert.equal(c.textoConfirmacao(plano), " Restam 2 de 10 turnos hoje.");
  // Plano: restam 50 (10/60). Narrador: restam 1 (39/40). Acaba primeiro o narrador.
  const ia = c.visivel({ usados: 10, limite: 60, turnosIa: 39, turnosIaLimite: 40 });
  assert.deepEqual(ia, { usados: 39, limite: 40, narrador: true });
  assert.equal(c.textoConfirmacao(ia), " Resta 1 de 40 turno com narrador hoje.");
  // Empate: o do narrador (o servidor confere esse primeiro).
  assert.equal(c.visivel({ usados: 5, limite: 10, turnosIa: 35, turnosIaLimite: 40 }).narrador, true);
});

test("com 0 restantes: a confirmação avisa que a abertura vai ser barrada até a meia-noite", () => {
  const c = cota();
  const v = c.visivel({ usados: 40, limite: null, turnosIa: 40, turnosIaLimite: 40 });
  assert.equal(c.esgotado(v), true);
  assert.equal(c.valorChip(v), "40/40");
  assert.equal(c.textoConfirmacao(v), " Não restam turnos com narrador hoje (0 de 40).");
  const aviso = c.textoEsgotado(v);
  assert.match(aviso, /turnos com narrador de hoje \(40 de 40\)/);
  assert.match(aviso, /barrada até a meia-noite \(horário de Brasília\)/);
});

test("depois do limite_ia (usados = limite), o chip fica limite/limite mesmo com o plano sobrando", () => {
  const c = cota();
  const v = c.visivel({ usados: 3, limite: 10, turnosIa: 40, turnosIaLimite: 40 });
  assert.equal(c.valorChip(v), "40/40");
  assert.equal(c.esgotado(v), true);
});
