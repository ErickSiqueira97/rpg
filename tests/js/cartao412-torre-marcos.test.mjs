// Cartão 412 (QA): Torre com queda sem recompensa, marcos sem pagamento e PV travado.
// A regra da escada não mudou (marco paga uma vez por temporada; a queda leva a metade, arredondada para cima):
// o que mudou é a tela dizer ao jogador o que ainda paga e por que a subida saiu sem Runas.
import test from "node:test";
import assert from "node:assert/strict";

const { textos } = await import("../../static/torre.js");
const { marcosDoHeroi, semRisco, resumoFim } = textos;

const escada = (estados) => [5, 10, 15, 20].map((andar, i) => ({ andar, runas: [25, 50, 75, 100][i], estado: estados[i] || "livre" }));

test("a entrada diz o que o herói já recebeu, o que perdeu e o que ainda paga", () => {
  assert.equal(marcosDoHeroi(escada([]), "Lia"), "");
  assert.equal(marcosDoHeroi(escada(["pago", "perdido"]), "Lia"),
    "Nesta temporada, Lia já recebeu o 5º e perdeu o 10º numa queda. Ainda pagam: 15º (75 Runas), 20º (100 Runas).");
  assert.equal(marcosDoHeroi(escada(["pago", "pago", "pago", "perdido"]), "Lia"),
    "Nesta temporada, Lia já recebeu o 5º, 10º e 15º e perdeu o 20º numa queda. Nenhum marco paga mais nesta temporada: a subida vale pelo recorde.");
});

test("o intervalo sem marco em risco diz qual é o próximo que paga", () => {
  const s = { andar: 7, intervalo: { seguir: { andar: 7 } }, marcosTemporada: escada(["pago"]) };
  assert.equal(semRisco(s), "Nenhum marco em risco ainda. O próximo que paga é o 10º andar (50 Runas).");
  assert.equal(semRisco({ ...s, marcosTemporada: escada(["pago", "pago", "perdido", "pago"]) }),
    "Nenhum marco em risco: os desta temporada já foram pagos ou perdidos.");
});

test("o fim sem Runas diz que o marco já tinha sido pago, e a queda não promete PV travado", () => {
  const recuo = { motivo: "recuo", estado: "recuou", marcos: { liquidado: [], perdido: [] }, runas: 0,
    recorde: { andar: 7 }, anteriores: [{ andar: 5, runas: 25, estado: "pago" }] };
  assert.equal(resumoFim(recuo, true), "Recorde no 7º andar · o 5º já tinha sido pago nesta temporada.");
  const queda = { motivo: "queda", estado: "caido", marcos: { liquidado: [], perdido: [5] }, runas: 0,
    recorde: { andar: 8 }, anteriores: [] };
  assert.equal(resumoFim(queda, true), "Recorde no 8º andar · perdeu 5º andar · saiu com 1 PV da Torre (fora dela a vida volta cheia).");
});

test("455: a queda discrimina perdas anteriores, andar de saída e crédito real", () => {
  const texto = resumoFim({ motivo: "queda", andarSaida: 20, runas: 0, anteriores: [{ andar: 5, estado: "perdido" }] });
  assert.match(texto, /outra subida nesta temporada: 5º/);
  assert.match(texto, /queda no 20º andar · crédito desta subida: 0 Runas/);
  assert.match(texto, /vencer o andar/);
});
